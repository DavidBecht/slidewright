"""pruefe_update.py -- Neue Fassungen: Signatur, Laden, Tauschen, Neustart.

    python host/lokal/pruefe_update.py

1. ed25519.py gegen die Testvektoren aus RFC 8032 (7.1).
2. update.nachsehen und update.laden gegen einen lokalen Release-Dienst mit
   einem Pruefschluessel: neuer, gleicher, Entwurf; jede Faelschung
   (anderes Zip, andere Fassung, falscher Schluessel, Pfad nach draussen,
   Weiterleitung zu einem fremden Rechner) wird abgelehnt.
3. update_helfer.py in einem Temp-Ordner: tauschen; Ordner gesperrt ->
   zurueck, nichts verloren; neue Fassung fehlt -> nichts getauscht.
4. Ganz echt, wenn dist/Slidewright-<VERSION>-win64.zip da ist: das Zip
   ausgepackt als „installiert“, eine 0.99.0 daraus, signiert; die
   installierte Werkstatt sieht sie, laedt sie, spielt sie ein, endet - und
   die neue laeuft danach aus demselben Ordner (instanz.json), der alte
   Ordner wird weggeraeumt.

Kein Netz, nur 127.0.0.1. Rueckgabewert 0, wenn alles besteht.
"""

import hashlib
import http.server
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, HIER)
import ed25519 as E                                              # noqa: E402
import update as UP                                              # noqa: E402

fehler = 0


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s  -> %s" % (name, str(zusatz)[:300]))


def rfc():
    print("== Ed25519 (RFC 8032, 7.1)")
    faelle = [("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
               "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", b"",
               "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"),
              ("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
               "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c", bytes([0x72]),
               "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"),
              ("c5aa8df43f9f837bedb7442f31dcb7b166d38535076f094b85ce3a2e0b4458f7",
               "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025", bytes.fromhex("af82"),
               "6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac18ff9b538d16f290ae67f760984dc6594a7c15e9716ed28dc027beceea1ec40a")]
    for i, (g, o, m, s) in enumerate(faelle, 1):
        g, o, s = bytes.fromhex(g), bytes.fromhex(o), bytes.fromhex(s)
        pruefe("Test %d: oeffentlicher Schluessel, Signatur, Pruefung" % i,
               E.oeffentlich(g) == o and E.signieren(g, m) == s and E.pruefen(o, m, s))
        pruefe("Test %d: ein Bit anders - abgelehnt" % i,
               not E.pruefen(o, m + b"x", s) and not E.pruefen(o, m, s[:-1] + bytes([s[-1] ^ 1])))
    eins = int.to_bytes(1, 32, "little")                       # die Identitaet (0, 1)
    pruefe("Schluessel kleiner Ordnung: nie gueltig (N11)",
           not E.pruefen(eins, b"beliebig", eins + bytes(32)))
    pruefe("Muell als Schluessel oder Signatur: False, keine Ausnahme",
           not E.pruefen(b"\xff" * 32, b"", b"\x00" * 64) and not E.pruefen(b"", b"", b""))
    pruefe("der Schluessel in update.py ist 32 Bytes hex",
           re.fullmatch(r"[0-9a-f]{64}", UP.OEFFENTLICHER_SCHLUESSEL) is not None)


def zip_bauen(pfad, version, mehr=None):
    with zipfile.ZipFile(pfad, "w") as z:
        for p in UP.PFLICHT:
            z.writestr(p, "VERSION = \"%s\"\n" % version if p.endswith("werkstatt.py") else "x")
        for n, inhalt in (mehr or {}).items():
            z.writestr(n, inhalt)


def sig_schreiben(pfad, geheim, datei=None, version=None, sha=None):
    datei = datei or os.path.basename(pfad)
    version = version or re.search(r"(\d+\.\d+\.\d+)", datei).group(1)
    sha = sha or hashlib.sha256(open(pfad, "rb").read()).hexdigest()
    with open(pfad + ".sig", "w") as f:
        json.dump({"format": UP.SIG_FORMAT, "datei": datei, "version": version, "sha256": sha,
                   "signatur": E.signieren(geheim, UP.signatur_text(datei, version, sha)).hex()}, f)


class Dienst:
    """Ein lokaler „GitHub“: /latest gibt das Release, /dateien/* die Anlagen."""

    def __init__(self, ordner):
        self.ordner, self.release = ordner, {}
        dienst = self

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/latest":
                    roh = json.dumps(dienst.release).encode()
                elif self.path.startswith("/weg"):
                    self.send_response(302)
                    self.send_header("Location", "http://example.com/boese.zip")
                    self.end_headers()
                    return
                else:
                    p = os.path.join(dienst.ordner, os.path.basename(self.path))
                    if not os.path.isfile(p):
                        self.send_error(404)
                        return
                    roh = open(p, "rb").read()
                self.send_response(200)
                self.send_header("Content-Length", str(len(roh)))
                self.end_headers()
                self.wfile.write(roh)

            def log_message(self, *a):
                pass
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]

    def anbieten(self, version, datei=None, sig=True, zip_url=None):
        datei = datei or "Slidewright-%s-win64.zip" % version
        anlagen = [{"name": datei, "browser_download_url": zip_url or self.url + "/dateien/" + datei}]
        if sig:
            anlagen.append({"name": datei + ".sig", "browser_download_url": self.url + "/dateien/" + datei + ".sig"})
        self.release = {"tag_name": "v" + version, "html_url": "https://github.com/x/y/releases/v" + version,
                        "draft": False, "prerelease": False, "assets": anlagen}


def laden_und_faelschen():
    print("== Nachsehen und Laden gegen einen lokalen Release-Dienst")
    tmp = tempfile.mkdtemp(prefix="slidewright-upd-")
    try:
        anlagen = os.path.join(tmp, "anlagen")
        os.makedirs(anlagen)
        d = Dienst(anlagen)
        geheim = E.neuer_schluessel()
        zugang = UP.Zugang(quelle=d.url + "/latest", schluessel=E.oeffentlich(geheim).hex(), lokal_erlaubt=True)
        z = os.path.join(anlagen, "Slidewright-0.99.0-win64.zip")
        zip_bauen(z, "0.99.0")
        sig_schreiben(z, geheim)
        d.anbieten("0.99.0")
        info = UP.nachsehen("0.12.0", zugang)
        pruefe("neuere Fassung: neu", info["neu"] and info["version"] == "0.99.0" and info["zip"] and info["sig"], info)
        pruefe("gleiche Fassung: nicht neu", not UP.nachsehen("0.99.0", zugang)["neu"])
        pruefe("aeltere im Netz: nicht neu", not UP.nachsehen("1.0.0", zugang)["neu"])
        d.release["draft"] = True
        pruefe("Entwurf: nicht neu", not UP.nachsehen("0.12.0", zugang)["neu"])
        d.anbieten("0.99.0")
        ordner = os.path.join(tmp, "update")
        pfad, sha = UP.laden(info, ordner, zugang)
        pruefe("laden gibt die signierte Pruefsumme mit", sha == UP.datei_sha(pfad))
        pruefe("laden: Signatur und Pruefsumme passen, Zip liegt im Update-Ordner",
               os.path.isfile(pfad) and os.path.dirname(pfad) == ordner)

        def abgelehnt(name, info_, zugang_=zugang, muster=""):
            try:
                UP.laden(info_, ordner, zugang_)
                pruefe(name, False, "nicht abgelehnt")
            except UP.UpdateFehler as e:
                pruefe(name, muster.lower() in str(e).lower(), e)
            pruefe("... und nichts Halbes bleibt liegen",
                   not any(n.endswith(".teil") for n in os.listdir(ordner)))
        os.remove(pfad)
        # Faelschungen
        zip_bauen(z, "0.99.0", {"Slidewright/boese.txt": "anders"})          # Zip getauscht, Signatur alt
        abgelehnt("ein anderes Zip als signiert", info, muster="passt nicht")
        pruefe("... das falsche Zip bleibt nicht liegen", not os.path.exists(os.path.join(ordner, os.path.basename(z))))
        zip_bauen(z, "0.99.0")
        sig_schreiben(z, E.neuer_schluessel())
        abgelehnt("signiert mit einem fremden Schluessel", info, muster="ungueltig")
        sig_schreiben(z, geheim, version="0.98.0")
        abgelehnt("Signatur fuer eine andere Fassung", info, muster="gehoert nicht")
        zip_bauen(z, "0.99.0", {"Slidewright/../draussen.txt": "x"})
        sig_schreiben(z, geheim)
        abgelehnt("ein Pfad nach draussen im Zip", info, muster="unerwarteten Pfad")
        zb = os.path.join(anlagen, "Slidewright-0.99.0-win64.zip")
        with zipfile.ZipFile(zb, "w") as zz:
            zz.writestr("Slidewright/nur.txt", "x")
        sig_schreiben(zb, geheim)
        abgelehnt("ein Zip ohne die portable Form", info, muster="fehlt")
        zip_bauen(z, "0.98.0")                                      # altes Zip, als 0.99.0 signiert (N4)
        sig_schreiben(z, geheim, version="0.99.0")
        abgelehnt("im Zip steht eine andere Fassung als signiert", info, muster="andere Fassung")
        abgelehnt("ohne Signatur", dict(info, sig=None), muster="signiert")
        abgelehnt("Weiterleitung zu einem fremden Rechner", dict(info, sig=d.url + "/weg"), muster="Adresse")
        abgelehnt("kein https (ausser im Pruefmodus 127.0.0.1)", info, UP.Zugang(
            quelle=d.url + "/latest", schluessel=zugang.schluessel), muster="Adresse")
        d.server.shutdown()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def helfer():
    print("== update_helfer.py: tauschen, zurueck, nichts verlieren")
    tmp = tempfile.mkdtemp(prefix="slidewright-helfer-")
    try:
        def aufbauen(name):
            w = os.path.join(tmp, name)
            for ordner, inhalt in ((w, "alt"), (w + ".neu", "neu")):
                os.makedirs(os.path.join(ordner, "host", "lokal"))
                with open(os.path.join(ordner, "host", "lokal", "werkstatt.py"), "w") as f:
                    f.write(inhalt)
            return w
        tot = subprocess.Popen([sys.executable, "-c", "pass"])
        tot.wait()

        def laufen(w, *mehr):
            log = os.path.join(tmp, "helfer.log")
            r = subprocess.run([sys.executable, os.path.join(HIER, "update_helfer.py"), "--pid", str(tot.pid),
                                "--wurzel", w, "--neu", w + ".neu", "--log", log, "--nicht-starten",
                                "--versuche", "2"] + list(mehr), timeout=60)
            return r.returncode, open(log, encoding="utf-8").read() if os.path.exists(log) else ""
        w = aufbauen("A")
        code, log = laufen(w)
        inhalt = open(os.path.join(w, "host", "lokal", "werkstatt.py")).read()
        pruefe("getauscht: der Ordner hat die neue Fassung, die alte liegt in .alt",
               code == 0 and inhalt == "neu" and os.path.isdir(w + ".alt") and not os.path.exists(w + ".neu"), log)
        pruefe("alt_wegraeumen: nur genau <Ordner>.alt", not UP.alt_wegraeumen(os.path.join(tmp, "B.alt"), w)
               and UP.alt_wegraeumen(w + ".alt", w) and not os.path.exists(w + ".alt"))
        if os.name == "nt":
            w = aufbauen("C")
            gesperrt = open(os.path.join(w, "host", "lokal", "werkstatt.py"))   # haelt den Ordner fest
            try:
                code, log = laufen(w)
            finally:
                gesperrt.close()
            pruefe("Ordner gesperrt: nichts getauscht, die alte Fassung bleibt ganz",
                   code == 1 and open(os.path.join(w, "host", "lokal", "werkstatt.py")).read() == "alt"
                   and os.path.isdir(w + ".neu"), log[-300:])
        w = aufbauen("E")
        os.makedirs(w + ".alt")                                     # etwas Fremdes gleichen Namens (N5)
        open(os.path.join(w + ".alt", "meins.txt"), "w").close()
        code, log = laufen(w)
        pruefe("ein fremdes <Ordner>.alt: nicht geloescht, nichts getauscht",
               code == 1 and os.path.isfile(os.path.join(w + ".alt", "meins.txt"))
               and open(os.path.join(w, "host", "lokal", "werkstatt.py")).read() == "alt", log[-200:])
        w = aufbauen("F")
        code, log = laufen(w)
        open(os.path.join(w + ".alt", "eigenes.docx"), "w").close()  # jemand legte etwas hinein (N6)
        pruefe("alt_wegraeumen laesst .alt stehen, wenn etwas Eigenes darin liegt",
               not UP.alt_wegraeumen(w + ".alt", w) and os.path.isfile(os.path.join(w + ".alt", "eigenes.docx")))
        if os.name == "nt":
            w = aufbauen("G")
            shutil.rmtree(w + ".neu")
            ziel = os.path.join(tmp, "fremdziel")
            os.makedirs(os.path.join(ziel, "host", "lokal"))
            open(os.path.join(ziel, "host", "lokal", "werkstatt.py"), "w").close()
            subprocess.run(["cmd", "/c", "mklink", "/J", w + ".neu", ziel], capture_output=True)
            code, log = laufen(w)
            pruefe("<Ordner>.neu als Junction: der Helfer setzt sie nicht ein (N1)",
                   code == 1 and open(os.path.join(w, "host", "lokal", "werkstatt.py")).read() == "alt", log[-200:])
            os.makedirs(os.path.join(w, "python"))                  # sieht portabel aus
            open(os.path.join(w, "python", "pythonw.exe"), "w").close()
            zz = os.path.join(tmp, "Slidewright-0.99.0-win64.zip")
            zip_bauen(zz, "0.99.0")
            try:
                UP.einspielen(zz, w, 1, "0.99.0")
                pruefe("einspielen: eine Junction .neu wird abgelehnt (N1)", False)
            except UP.UpdateFehler as e:
                pruefe("einspielen: eine Junction .neu wird abgelehnt (N1)", "Verweis" in str(e), e)
            os.rmdir(w + ".neu")
        w = aufbauen("D")
        shutil.rmtree(w + ".neu")
        code, log = laufen(w)
        pruefe("neue Fassung fehlt: nichts getauscht",
               code == 1 and open(os.path.join(w, "host", "lokal", "werkstatt.py")).read() == "alt")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def echt():
    """Das echte Zip: einspielen, beenden, tauschen, neu starten."""
    sys.path.insert(0, HIER)
    version = re.search(r'^VERSION = "(.+)"', open(os.path.join(HIER, "werkstatt.py"), encoding="utf-8").read(),
                        re.M).group(1)
    quelle = os.path.join(WURZEL, "dist", "Slidewright-%s-win64.zip" % version)
    print("== Ganz echt: %s einspielen und neu starten" % os.path.basename(quelle))
    if os.name != "nt" or not os.path.isfile(quelle):
        print("SKIP kein gebautes Zip dieser Fassung (werkzeug/zip_bauen.py) - Teil 4 entfaellt")
        return
    tmp = tempfile.mkdtemp(prefix="slidewright-echt-")
    dienst = neu_pid = None
    try:
        with zipfile.ZipFile(quelle) as z:
            z.extractall(os.path.join(tmp, "programm"))
        installiert = os.path.join(tmp, "programm", "Slidewright")
        # Die „neue“ Fassung: dasselbe Zip, nur mit VERSION 0.99.0
        anlagen = os.path.join(tmp, "anlagen")
        os.makedirs(anlagen)
        neu_zip = os.path.join(anlagen, "Slidewright-0.99.0-win64.zip")
        with zipfile.ZipFile(quelle) as alt, zipfile.ZipFile(neu_zip, "w", zipfile.ZIP_DEFLATED) as neu:
            for e in alt.infolist():
                roh = alt.read(e)
                if e.filename == "Slidewright/host/lokal/werkstatt.py":
                    roh = roh.replace(('VERSION = "%s"' % version).encode(), b'VERSION = "0.99.0"')
                neu.writestr(e, roh)
        geheim = E.neuer_schluessel()
        sig_schreiben(neu_zip, geheim)
        d = Dienst(anlagen)
        d.anbieten("0.99.0")
        profil = os.path.join(tmp, "profil")
        umgebung = dict(os.environ, APPDATA=profil, LOCALAPPDATA=os.path.join(tmp, "lokal"),
                        SW_PRUEF_UPDATE_QUELLE=d.url + "/latest", SW_PRUEF_UPDATE_SCHLUESSEL=E.oeffentlich(geheim).hex())
        for n in [k for k in umgebung if k.startswith("PYTHON")]:
            umgebung.pop(n)
        py = os.path.join(installiert, "python", "python.exe")
        dienst = subprocess.Popen([py, "-B", "-u", os.path.join(installiert, "host", "lokal", "werkstatt.py"),
                                   "--kein-fenster", "--pruefmodus", "--eine-instanz"], cwd=tmp, env=umgebung,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                  errors="replace")
        adresse = None
        for _ in range(40):
            m = re.search(r"(http://127\.0\.0\.1:\d+)/werkstatt/ui/index\.html\?t=([^&\s]+)", dienst.stdout.readline())
            if m:
                adresse = m.groups()
                break
        threading.Thread(target=dienst.stdout.read, daemon=True).start()

        def api(daten=None):
            anfrage = urllib.request.Request("%s/api/update?t=%s" % adresse, method="GET" if daten is None else "POST",
                                             data=None if daten is None else json.dumps(daten).encode(),
                                             headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(anfrage, timeout=20) as a:
                return json.loads(a.read().decode("utf-8"))
        u = {}
        for _ in range(40):
            u = api()
            if u.get("phase") not in ("pruefe", "aus"):
                break
            time.sleep(0.5)
        pruefe("die installierte Werkstatt sieht 0.99.0 und darf einspielen",
               u.get("phase") == "neu" and u.get("version") == "0.99.0" and u.get("kann") is None, u)
        api({"tun": "laden"})
        for _ in range(120):
            u = api()
            if u.get("phase") != "laedt":
                break
            time.sleep(0.5)
        pruefe("geladen und geprueft: bereit", u.get("phase") == "bereit", u)
        u = api({"tun": "einspielen"})
        pruefe("einspielen: startet", u.get("phase") == "startet" and not u.get("fehler"), u)
        try:
            dienst.wait(timeout=20)
            pruefe("die alte Werkstatt endet", True)
        except subprocess.TimeoutExpired:
            pruefe("die alte Werkstatt endet", False)
        inst = os.path.join(profil, "Slidewright", "instanz.json")
        neu_info = {}
        for _ in range(120):
            try:
                neu_info = json.load(open(inst, encoding="utf-8"))
                if neu_info.get("version") == "0.99.0":
                    break
            except (OSError, ValueError):
                pass
            time.sleep(0.5)
        neu_pid = neu_info.get("pid")
        time.sleep(5)                       # ein Absturz nach dem Schreiben von instanz.json zaehlt mit
        sys.path.insert(0, HIER)
        import werkstatt as W
        pruefe("die neue Fassung laeuft (instanz.json: 0.99.0, der Prozess lebt)",
               neu_info.get("version") == "0.99.0" and W.prozess_lebt(neu_pid), neu_info)
        pruefe("... aus demselben Ordner",
               '"0.99.0"' in open(os.path.join(installiert, "host", "lokal", "werkstatt.py"), encoding="utf-8").read())
        for _ in range(120):
            if not os.path.exists(installiert + ".alt"):
                break
            time.sleep(0.5)
        rest = []
        for w, _o, dd in os.walk(installiert + ".alt"):
            rest += [os.path.relpath(os.path.join(w, x), installiert + ".alt") for x in dd]
        pruefe("... und raeumt den alten Ordner weg", not os.path.exists(installiert + ".alt")
               and not os.path.exists(installiert + ".neu"), rest[:10])
        log = os.path.join(tmp, "lokal", "Slidewright", "update", "helfer.log")
        pruefe("der Helfer hat protokolliert", os.path.isfile(log) and "Getauscht" in open(log, encoding="utf-8").read())
        d.server.shutdown()
    finally:
        if dienst is not None and dienst.poll() is None:
            dienst.kill()
        if neu_pid:
            subprocess.run(["taskkill", "/PID", str(neu_pid), "/T", "/F"], capture_output=True)
        time.sleep(1)
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    rfc()
    laden_und_faelschen()
    helfer()
    echt()
    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
