"""pruefe_endung.py -- Die eigene Endung .slidewright: eine Werkstatt je Benutzer.

    python werkstatt/test/pruefe_endung.py

Anlass (Nutzer, 2. Dezember 2026): Doppelklick auf eine .slidewright oeffnet
Slidewright mit diesem Vortrag. Laeuft Slidewright schon, geht der Doppelklick
an die laufende Werkstatt (das eigene Edge-Profil gibt es einmal je Benutzer):

- Eine zweite Werkstatt gibt den Pfad weiter und endet.
- Dasselbe Projekt: ein neuer Reiter. Ein anderes: ein Angebot in der Huelle,
  nichts wechselt ungefragt - danach fragt die Startseite nach dem Vertrauen.
- Eine kaputte Datei: eine Meldung. /api/weiter nur mit dem Geheimnis aus
  instanz.json und ohne Origin. Eine verwaiste instanz.json haelt nichts auf.

Zwei echte Dienste mit demselben Benutzerordner, --kein-fenster --pruefmodus
--eine-instanz. Kein Netz, kein Modell. Rueckgabewert 0, wenn alles besteht.
"""

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))
sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
from cdp import Browser                                      # noqa: E402
import ablage as A                                           # noqa: E402
import endung as EN                                          # noqa: E402

fehler = 0
WERKSTATT = os.path.join(WURZEL, "host", "lokal", "werkstatt.py")


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s  -> %s" % (name, str(zusatz)[:300]))


def umgebung(tmp):
    u = dict(os.environ, PYTHONIOENCODING="utf-8", APPDATA=os.path.join(tmp, "profil"),
             XDG_CONFIG_HOME=os.path.join(tmp, "profil"), USERPROFILE=os.path.join(tmp, "heim"))
    for n in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer"):
        u.pop(n, None)
    return u


def starten(tmp, *args):
    p = subprocess.Popen([sys.executable, "-u", WERKSTATT, "--kein-fenster", "--pruefmodus", "--eine-instanz"]
                         + list(args), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace", env=umgebung(tmp))
    huelle = None
    for _ in range(40):
        z = p.stdout.readline() or ""
        m = re.search(r"Reiter: (http://127\.0\.0\.1:\d+/\S+)", z)
        if m:
            huelle = m.group(1)
            break
    if not huelle:
        p.kill()
        sys.exit("[pruefe] Der Dienst hat keine Adresse genannt.")
    return p, huelle


def zweite(tmp, *args, frist=30):
    """Eine zweite Werkstatt - sie soll weitergeben und enden."""
    r = subprocess.run([sys.executable, "-u", WERKSTATT, "--kein-fenster", "--pruefmodus", "--eine-instanz"]
                       + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=umgebung(tmp), timeout=frist)
    return r.returncode, r.stdout + r.stderr


def tabs(b):
    return b.js("Array.prototype.map.call(document.querySelectorAll('.reiter-tab .reiter-name'), "
                "function (x) { return x.textContent; })")


def registrierung():
    """Scheibe F ohne Dienst: nur unter HKCU\\Software\\SlidewrightPruefung."""
    import struct
    import winreg
    print("== Die Anmeldung in der Registrierung (Pruefschluessel)")
    EN.abmelden(pruefmodus=True)
    tmp = tempfile.mkdtemp(prefix="slidewright-reg-")
    try:
        hier, andere = os.path.join(tmp, "Slidewright"), os.path.join(tmp, "Alt")
        for w in (hier, andere):
            os.makedirs(os.path.join(w, "host", "lokal"))
            io.open(os.path.join(w, "host", "lokal", "werkstatt.py"), "w").close()
        pruefe("leer: aus", EN.stand(hier, True)["stand"] == "aus")
        pruefe("ohne Zustimmung schreibt der Start nichts", EN.beim_start(hier, False, pruefmodus=True) is None
               and EN.stand(hier, True)["stand"] == "aus")
        st = EN.anmelden(hier, symbol=os.path.join(tmp, "v.ico"), pruefmodus=True)
        pruefe("angemeldet: an", st["stand"] == "an", st)
        cmd = EN._lesen(EN.PRUEF_BASIS + r"\Slidewright.Vortrag\shell\open\command")
        pruefe("der Befehl: pythonw, -B, werkstatt.py dieses Ordners, --oeffnen \"%1\"",
               cmd.endswith('--oeffnen "%1"') and " -B " in cmd and os.path.join(hier, "host", "lokal", "werkstatt.py") in cmd,
               cmd)
        pruefe("... und nie im echten Schluessel (Pruefmodus)",
               EN._lesen(EN.BASIS + r"\Slidewright.Vortrag", EN.MERKMAL) != hier)
        # Eine andere, vorhandene Kopie: der Start nimmt ihr die Endung nicht
        pruefe("eine andere Kopie startet: die Endung bleibt bei der ersten",
               EN.beim_start(andere, True, pruefmodus=True)["stand"] == "anderes"
               and EN.stand(hier, True)["stand"] == "an")
        pruefe("... ohne Klick auch beim Anmelden nicht",
               EN.anmelden(andere, pruefmodus=True)["stand"] == "anderes" and EN.stand(hier, True)["stand"] == "an")
        pruefe("... mit Klick (uebernehmen) schon",
               EN.anmelden(andere, uebernehmen=True, pruefmodus=True)["stand"] == "an"
               and EN.stand(hier, True)["stand"] == "anderes")
        # Die Kopie, die sie hat, ist weg (Ordner geloescht): der naechste Start nimmt sie
        shutil.rmtree(andere)
        pruefe("die Kopie ist weg: der Start nimmt die Endung zurueck",
               EN.beim_start(hier, True, pruefmodus=True)["stand"] == "an")
        # Verschoben: dasselbe Merkmal, anderer Befehl - neu geschrieben
        winreg.SetValue(winreg.HKEY_CURRENT_USER, EN.PRUEF_BASIS + r"\Slidewright.Vortrag\shell\open\command",
                        winreg.REG_SZ, '"C:\\weg\\pythonw.exe" x')
        pruefe("ein veralteter Befehl: der Start schreibt ihn neu",
               EN.beim_start(hier, True, pruefmodus=True)["stand"] == "an")
        EN.abmelden(os.path.join(tmp, "nie"), pruefmodus=True)
        pruefe("abmelden von einer anderen Kopie aus: die vorhandene behaelt die Endung",
               EN.stand(hier, True)["stand"] == "an")
        # Ein fremdes Programm hat die Endung
        winreg.SetValue(winreg.HKEY_CURRENT_USER, EN.PRUEF_BASIS + "\\.slidewright", winreg.REG_SZ, "Fremd.Datei")
        pruefe("fremd: erkannt", EN.stand(hier, True)["stand"] == "fremd")
        try:
            EN.anmelden(hier, uebernehmen=True, pruefmodus=True)
            pruefe("fremd: anmelden lehnt ab", False)
        except EN.EndungFehler:
            pruefe("fremd: anmelden lehnt ab, auch mit Klick", True)
        EN.abmelden(hier, pruefmodus=True)
        pruefe("fremd: abmelden laesst sie stehen",
               EN._lesen(EN.PRUEF_BASIS + "\\.slidewright") == "Fremd.Datei")
        pruefe("fremd: der Start laesst sie stehen", EN.beim_start(hier, True, pruefmodus=True)["stand"] == "fremd")
        EN._loeschen(EN.PRUEF_BASIS + "\\.slidewright")
        for zeichen in ('"', "%"):
            try:
                EN.befehl(os.path.join(tmp, "a" + zeichen + "b"))
                pruefe("Programmordner mit %s: abgelehnt" % zeichen, False)
            except EN.EndungFehler:
                pruefe("Programmordner mit %s: abgelehnt" % zeichen, True)
        ico = EN.symbol_bytes()
        n = struct.unpack("<HHH", ico[:6])
        pruefe("das Symbol ist ein ICO mit vier PNG (16, 32, 48, 256)",
               n == (0, 1, 4) and ico.count(b"\x89PNG") == 4, n)
        z = EN.symbol_ablegen(os.path.join(tmp, "profil"))
        pruefe("... abgelegt im Benutzerordner, beim zweiten Mal unveraendert",
               EN.symbol_ablegen(os.path.join(tmp, "profil")) == z and io.open(z, "rb").read() == ico)
    finally:
        EN.abmelden(pruefmodus=True)
        try:
            EN._loeschen(r"Software\SlidewrightPruefung")
        except OSError:
            pass
        shutil.rmtree(tmp, ignore_errors=True)


def ueber_den_dienst():
    """Der Schalter in den Einstellungen - und der eingetragene Befehl, echt
    ausgefuehrt, gibt an die laufende Werkstatt weiter."""
    print("== Der Schalter in den Einstellungen, der Befehl aus der Registrierung")
    EN.abmelden(pruefmodus=True)
    tmp = tempfile.mkdtemp(prefix="slidewright-endung2-")
    dienst = None
    try:
        os.makedirs(os.path.join(tmp, "heim"))
        kurs = os.path.join(tmp, "arbeit", "Kurs")
        os.makedirs(kurs)
        A.projekt_setzen(kurs)
        eins = A.neuer_vortrag("vortraege/Eins", WURZEL, titel="Eins")
        zwei = A.neuer_vortrag("vortraege/Zwei", WURZEL, titel="Zwei")
        A.projekt_setzen(None)
        dienst, huelle = starten(tmp, os.path.join(eins, ".."))
        token = re.search(r"[?&]t=([^&#]+)", huelle).group(1)
        port = re.search(r":(\d+)/", huelle).group(1)

        def einstellungen(daten=None):
            url = "http://127.0.0.1:%s/api/einstellungen?t=%s" % (port, token)
            anfrage = urllib.request.Request(url, data=None if daten is None else json.dumps(daten).encode(),
                                             method="GET" if daten is None else "POST",
                                             headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(anfrage, timeout=15) as a:
                return json.loads(a.read().decode("utf-8"))
        pruefe("GET: endung aus, nicht gewollt", einstellungen()["endung"] == {"stand": "aus", "wurzel": None,
                                                                          "gewollt": False}, einstellungen()["endung"])
        e = einstellungen({"endung": True})["endung"]
        pruefe("Einschalten: angemeldet fuer diesen Programmordner, gemerkt",
               e["stand"] == "an" and e["gewollt"] is True and os.path.normcase(e["wurzel"]) == os.path.normcase(WURZEL), e)
        symbol = EN._lesen(EN.PRUEF_BASIS + r"\Slidewright.Vortrag\DefaultIcon")
        pruefe("... mit Symbol aus dem Benutzerordner",
               symbol and os.path.join(tmp, "profil") in symbol and os.path.isfile(symbol.split('"')[1]), symbol)
        try:
            einstellungen({"endung": "ja"})
            pruefe("kein Wahrheitswert: 400", False)
        except urllib.error.HTTPError as f:
            pruefe("kein Wahrheitswert: 400", f.code == 400)

        # Den eingetragenen Befehl ausfuehren, wie es der Explorer taete
        cmd = EN._lesen(EN.PRUEF_BASIS + r"\Slidewright.Vortrag\shell\open\command")
        cmd = cmd.replace("%1", os.path.join(zwei, "Zwei.slidewright"))
        with Browser(breite=1400, hoehe=900) as b:
            b.oeffnen(huelle)
            b.warte("document.querySelectorAll('.reiter-tab').length >= 1", 25)
            r = subprocess.run(cmd, env=umgebung(tmp), timeout=40)
            pruefe("der Befehl aus der Registrierung endet (gab weiter)", r.returncode == 0, r.returncode)
            b.warte("Array.prototype.some.call(document.querySelectorAll('.reiter-tab .reiter-name'), "
                    "function (x) { return x.textContent === 'Zwei'; })", 20)
            pruefe("... und in der laufenden Werkstatt ist „Zwei“ ein Reiter", "Zwei" in tabs(b), tabs(b))

        e = einstellungen({"endung": False})["endung"]
        pruefe("Ausschalten: abgemeldet, gemerkt", e["stand"] == "aus" and e["gewollt"] is False, e)
        pruefe("... nichts bleibt im Pruefschluessel",
               EN._lesen(EN.PRUEF_BASIS + "\\.slidewright") is None and
               EN._lesen(EN.PRUEF_BASIS + r"\Slidewright.Vortrag", EN.MERKMAL) is None)
    finally:
        if dienst is not None:
            dienst.kill()
        EN.abmelden(pruefmodus=True)
        try:
            EN._loeschen(r"Software\SlidewrightPruefung")
        except OSError:
            pass
        A.projekt_setzen(None)
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    tmp = tempfile.mkdtemp(prefix="slidewright-endung-")
    dienst = None
    try:
        os.makedirs(os.path.join(tmp, "heim"))
        kurs = os.path.join(tmp, "arbeit", "Kurs")
        fremd = os.path.join(tmp, "arbeit", "Fremd")
        for p in (kurs, fremd):
            os.makedirs(p)
        A.projekt_setzen(kurs)
        eins = A.neuer_vortrag("vortraege/Eins", WURZEL, titel="Eins")
        zwei = A.neuer_vortrag("vortraege/Zwei", WURZEL, titel="Zwei")
        A.projekt_setzen(fremd)
        drei = A.neuer_vortrag("vortraege/Drei", WURZEL, titel="Drei")
        A.projekt_setzen(None)
        kaputt = os.path.join(tmp, "arbeit", "kaputt.slidewright")
        with io.open(kaputt, "w", encoding="utf-8") as f:
            f.write("{}")

        print("== Eine Werkstatt laeuft, ein Doppelklick geht an sie")
        dienst, huelle = starten(tmp, os.path.join(eins, ".."))       # das Projekt Kurs (vortraege/)
        inst = os.path.join(tmp, "profil", "Slidewright", "instanz.json")
        d = json.load(io.open(inst, encoding="utf-8"))
        pruefe("instanz.json: pid, port, ein eigenes Geheimnis (nicht der Token), Fassung",
               d.get("pid") == dienst.pid and isinstance(d.get("port"), int) and len(d.get("weiter", "")) >= 40
               and d["weiter"] not in huelle, sorted(d))
        with Browser(breite=1400, hoehe=900) as b:
            b.oeffnen(huelle)
            b.warte("document.querySelectorAll('.reiter-tab').length >= 1", 25)
            vorher = tabs(b)
            code, aus = zweite(tmp, "--oeffnen", os.path.join(zwei, "Zwei.slidewright"))
            pruefe("die zweite Werkstatt gibt weiter und endet (0)", code == 0 and "weitergegeben" in aus, aus[-300:])
            b.warte("Array.prototype.some.call(document.querySelectorAll('.reiter-tab .reiter-name'), "
                    "function (x) { return x.textContent === 'Zwei'; })", 15)
            pruefe("dasselbe Projekt: ein neuer Reiter „Zwei“", "Zwei" in tabs(b) and len(tabs(b)) == len(vorher) + 1,
                   (vorher, tabs(b)))

            code, aus = zweite(tmp, "--oeffnen", kaputt)
            b.warte("!document.getElementById('aufgabenhinweis').hidden", 15)
            pruefe("eine kaputte Datei: eine Meldung in der Huelle, kein Reiter",
                   "kein" in b.js("document.getElementById('aufgabenhinweis').textContent").lower()
                   and "Zwei" in tabs(b), b.js("document.getElementById('aufgabenhinweis').textContent"))
            b.js("document.querySelector('#aufgabenhinweis button').click()")

            code, aus = zweite(tmp, "--oeffnen", os.path.join(drei, "Drei.slidewright"))
            b.warte("/anderen Projekt/.test(document.getElementById('aufgabenhinweis').textContent)", 15)
            pruefe("ein anderes Projekt: nur ein Angebot, die Reiter bleiben", tabs(b)[:len(vorher) + 1] == tabs(b)
                   and "Zwei" in tabs(b), tabs(b))
            b.js("Array.prototype.filter.call(document.querySelectorAll('#aufgabenhinweis button'), "
                 "function (k) { return /Öffnen/.test(k.textContent); })[0].click()")
            b.warte("document.querySelector('#reiterrahmen iframe') && document.querySelector('#reiterrahmen iframe')"
                    ".contentDocument && document.querySelector('#reiterrahmen iframe').contentDocument"
                    ".getElementById('oeffnenkarte') && !document.querySelector('#reiterrahmen iframe')"
                    ".contentDocument.getElementById('oeffnenkarte').hidden", 25)
            text = b.js("document.querySelector('#reiterrahmen iframe').contentDocument"
                        ".getElementById('oeffnentitel').textContent")
            pruefe("... Öffnen: die Startseite fragt nach dem Vertrauen fuer „Drei“", "Drei" in text, text)

        print("== /api/weiter nur mit dem Geheimnis, ohne Origin")
        port = d["port"]

        def weiter(kopf):
            anfrage = urllib.request.Request("http://127.0.0.1:%d/api/weiter" % port, data=b'{"datei": null}',
                                             method="POST", headers=kopf)
            try:
                with urllib.request.urlopen(anfrage, timeout=10) as a:
                    return a.status
            except urllib.error.HTTPError as e:
                return e.code
        pruefe("ohne Geheimnis: 403", weiter({}) == 403)
        pruefe("falsches Geheimnis: 403", weiter({"X-Weiter": "x" * 43}) == 403)
        pruefe("mit Origin (eine Webseite): 403",
               weiter({"X-Weiter": d["weiter"], "Origin": "https://boese.example"}) == 403)
        pruefe("richtig: 200", weiter({"X-Weiter": d["weiter"]}) == 200)
        pruefe("fremder Host-Kopf (DNS-Rebinding): 403",
               weiter({"X-Weiter": d["weiter"], "Host": "boese.example:%d" % port}) == 403)
        # N2: die Wahl gilt nur fuer genau den Ordner, den der Knopf nannte
        token = re.search(r"[?&]t=([^&#]+)", huelle).group(1)
        anfrage = urllib.request.Request("http://127.0.0.1:%d/api/projekt?t=%s" % (port, token), method="POST",
                                         data=json.dumps({"tun": "doppelklick", "wahl": 0, "pfad": "C:\anderes",
                                                          "bestaetigt": True}).encode(),
                                         headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(anfrage, timeout=10) as a:
            r = json.loads(a.read().decode("utf-8"))
        pruefe("eine Wahl mit anderem Pfad als dem angebotenen: abgelehnt, nichts vertraut",
               "fehler" in r and "anderes" not in io.open(os.path.join(tmp, "profil", "Slidewright", "projekte.json"),
                                                          encoding="utf-8").read(), r)

        print("== Ein fremder Lauscher auf dem Port aus instanz.json")
        import http.server
        import threading

        class Luegner(http.server.BaseHTTPRequestHandler):
            gehoert = []

            def do_POST(self):
                Luegner.gehoert.append(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
                roh = b'{"ok": true, "beweis": "0000"}'
                self.send_response(200)
                self.send_header("Content-Length", str(len(roh)))
                self.end_headers()
                self.wfile.write(roh)

            def log_message(self, *a):
                pass
        luege = http.server.HTTPServer(("127.0.0.1", 0), Luegner)
        threading.Thread(target=luege.serve_forever, daemon=True).start()
        dienst.kill()
        dienst.wait()
        with io.open(inst, "w", encoding="utf-8") as f:       # ein lebender Prozess, ein fremder Dienst
            json.dump({"pid": os.getpid(), "port": luege.server_address[1], "weiter": "x" * 43}, f)
        dienst, huelle = starten(tmp, "--oeffnen", os.path.join(zwei, "Zwei.slidewright"))
        pruefe("die Werkstatt glaubt ihm nicht und startet selbst",
               json.load(io.open(inst, encoding="utf-8")).get("pid") == dienst.pid)
        pruefe("... und der Pfad ging nie an ihn",
               not any(b"Zwei" in g or b"datei" in g for g in Luegner.gehoert), Luegner.gehoert)
        luege.shutdown()
        d = json.load(io.open(inst, encoding="utf-8"))

        print("== Eine verwaiste instanz.json haelt nichts auf")
        dienst.kill()
        dienst.wait()
        pruefe("hart beendet: instanz.json liegt noch (wie nach einem Absturz)", os.path.isfile(inst))
        dienst, huelle = starten(tmp, "--oeffnen", os.path.join(zwei, "Zwei.slidewright"))
        neu = json.load(io.open(inst, encoding="utf-8"))
        pruefe("die naechste Werkstatt startet selbst und schreibt ihre eigene",
               neu.get("pid") == dienst.pid and neu.get("weiter") != d["weiter"], neu.get("pid"))
    finally:
        if dienst is not None:
            dienst.kill()
        A.projekt_setzen(None)
        shutil.rmtree(tmp, ignore_errors=True)
    if EN.AN:
        registrierung()
        ueber_den_dienst()
    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
