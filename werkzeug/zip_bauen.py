"""zip_bauen.py -- Slidewright als portabler Ordner fuer Windows (ein Zip).

    python werkzeug/zip_bauen.py --holen     # einmal: Python und Pakete laden, Sperre schreiben
    python werkzeug/zip_bauen.py             # bauen, ohne Netz, aus dem eingecheckten Stand
    python werkzeug/zip_bauen.py --pruefen   # bauen und das Ergebnis ausgepackt starten

Heraus kommt dist/Slidewright-<version>-win64.zip:

    Slidewright/
      Slidewright.cmd      startet python\\pythonw.exe host\\lokal\\werkstatt.py
      python/              Python embeddable (PSF) samt anthropic und Abhaengigkeiten
      host/ werkstatt/ kern/ vorlage/ docs/
      LICENSE  DRITTE-LIZENZEN.txt  gebuendelt.json

Auspacken, Slidewright.cmd doppelklicken - kein Python auf dem Rechner noetig,
keine Installation, keine Adminrechte, laeuft vom Stick. Warum so und nicht
PyInstaller: siehe CLAUDE.md, "Ausgeliefert wird ein portabler Ordner".

Gebaut wird aus dem **eingecheckten** Stand (git), nicht aus der Arbeitskopie:
Was nicht committet ist, kommt nicht hinein. Python und Pakete kommen aus
.bau/ und muessen zu den Pruefsummen in werkzeug/zip_bauen.sperre passen;
der Bau selbst braucht kein Netz. Das Zip ist reproduzierbar (feste
Zeitstempel, sortiert).

Nur Standardbibliothek. --holen braucht Netz und pip.
"""

import argparse
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import zipfile

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
BAU = os.path.join(WURZEL, ".bau")
DIST = os.path.join(WURZEL, "dist")
SPERRE = os.path.join(HIER, "zip_bauen.sperre")
PAKETE = ["anthropic", "pypdf"]        # pypdf: nur host/lokal/auszug.py
ZEIT = (2026, 1, 1, 0, 0, 0)           # fester Zeitstempel im Zip
PFAD_MAX = 120                        # Zeichen je Pfad im Zip (Explorer: 260 samt Ziel)
DATEIEN_MAX = 300                     # vorher 3552 - fast alles aus anthropic

# Was aus dem Repository mitgeht - und was nie
MIT = ("host/lokal/", "werkstatt/ui/", "werkstatt/kern/", "werkstatt/ki/", "werkstatt/vorlagen/", "werkstatt/themen/", "werkstatt/texte/", "werkstatt/fremd/",
       "kern/", "vorlage/",
       "galerie/", "docs/vortrag-bauen.md", "LICENSE", "README.md")
NIE = re.compile(r"(^|/)(pruefe_[^/]*|\.[^/]*|werkstatt\.json|__pycache__)(/|$)")


def melden(text):
    print("[zip] " + text)


def sha256(pfad):
    h = hashlib.sha256()
    with open(pfad, "rb") as f:
        for stueck in iter(lambda: f.read(1 << 20), b""):
            h.update(stueck)
    return h.hexdigest()


# ------------------------------------------------------------------ holen

def neuestes_python():
    """Die neueste Python-Fassung mit Embeddable-Paket (keine Vorabversion)."""
    liste = urllib.request.urlopen("https://www.python.org/ftp/python/", timeout=30).read().decode()
    fassungen = sorted({tuple(map(int, m)) for m in re.findall(r'href="(\d+)\.(\d+)\.(\d+)/"', liste)},
                       reverse=True)
    for v in fassungen:
        text = ".".join(map(str, v))
        datei = "python-%s-embed-amd64.zip" % text
        ordner = urllib.request.urlopen("https://www.python.org/ftp/python/%s/" % text, timeout=30).read().decode()
        if ('href="%s"' % datei) in ordner:
            return text, "https://www.python.org/ftp/python/%s/%s" % (text, datei), datei
    raise SystemExit("[zip] Kein Embeddable-Python gefunden.")


def holen():
    os.makedirs(BAU, exist_ok=True)
    version, url, datei = neuestes_python()
    kurz = ".".join(version.split(".")[:2])
    melden("Python %s" % version)
    ziel = os.path.join(BAU, datei)
    if not os.path.isfile(ziel):
        with urllib.request.urlopen(url, timeout=120) as a, open(ziel + ".teil", "wb") as f:
            shutil.copyfileobj(a, f)
        os.replace(ziel + ".teil", ziel)
    raeder = os.path.join(BAU, "wheels-" + kurz)
    shutil.rmtree(raeder, ignore_errors=True)
    r = subprocess.run([sys.executable, "-m", "pip", "download", "--quiet", "--only-binary=:all:",
                        "--platform", "win_amd64", "--python-version", kurz, "--implementation", "cp",
                        "-d", raeder] + PAKETE, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("[zip] Fuer Python %s gibt es nicht alle Pakete fertig:\n%s"
                         % (kurz, (r.stderr or r.stdout)[-1500:]))
    sperre = {"python": {"version": version, "url": url, "datei": datei, "sha256": sha256(ziel)},
              "wheels_ordner": os.path.basename(raeder),
              "wheels": [{"datei": n, "sha256": sha256(os.path.join(raeder, n))}
                         for n in sorted(os.listdir(raeder))]}
    with open(SPERRE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(sperre, f, indent=2)
        f.write("\n")
    melden("%d Pakete, Sperre geschrieben: %s" % (len(sperre["wheels"]), os.path.relpath(SPERRE, WURZEL)))


# ------------------------------------------------------------------ bauen

def eingecheckt():
    """Die Dateien aus dem eingecheckten Stand: {pfad: bytes}."""
    r = subprocess.run(["git", "ls-files", "-z"], cwd=WURZEL, capture_output=True)
    if r.returncode != 0:
        raise SystemExit("[zip] Kein git - gebaut wird nur aus dem eingecheckten Stand.")
    aus = {}
    for pfad in sorted(p for p in r.stdout.decode("utf-8").split("\0") if p):
        if not pfad.startswith(MIT) or NIE.search(pfad):
            continue
        inhalt = subprocess.run(["git", "show", "HEAD:" + pfad], cwd=WURZEL, capture_output=True)
        if inhalt.returncode == 0:
            aus[pfad] = inhalt.stdout
    return aus


def lizenzen(python_zip, raeder, programm=None):
    """DRITTE-LIZENZEN.txt: Python (PSF), jedes Paket und jede fremde
    Bibliothek unter werkstatt/fremd/ (pdf.js, Apache-2.0) mit Lizenztext."""
    teile = ["Slidewright steht unter MIT (siehe LICENSE). Mitgeliefert werden:\n"]
    for pfad in sorted(programm or {}):
        m = re.match(r"^werkstatt/fremd/([^/]+)/LICENSE$", pfad)
        if m:
            teile.append("=" * 72 + "\n" + m.group(1) + " (werkstatt/fremd/" + m.group(1) + "/)\n" + "=" * 72 + "\n"
                         + programm[pfad].decode("utf-8", "replace"))
    with zipfile.ZipFile(python_zip) as z:
        name = next((n for n in z.namelist() if n.upper() == "LICENSE.TXT"), None)
        if name:
            teile.append("=" * 72 + "\nPython (embeddable) - PSF License\n" + "=" * 72 + "\n"
                         + z.read(name).decode("utf-8", "replace"))
    for rad in sorted(os.listdir(raeder)):
        with zipfile.ZipFile(os.path.join(raeder, rad)) as z:
            texte = [n for n in z.namelist()
                     if re.search(r"\.dist-info/(licenses/)?(LICEN[CS]E|COPYING|NOTICE)[^/]*$", n, re.I)]
            meta = next((n for n in z.namelist() if n.endswith(".dist-info/METADATA")), None)
            art = ""
            if meta:
                m = re.search(r"^License(-Expression)?: (.+)$", z.read(meta).decode("utf-8", "replace"), re.M)
                art = m.group(2).strip() if m else ""
            teile.append("=" * 72 + "\n" + rad + (" - " + art if art else "") + "\n" + "=" * 72 + "\n"
                         + "\n".join(z.read(t).decode("utf-8", "replace") for t in texte))
    return "\n\n".join(teile)


def _laden(url, ziel, pruefsumme):
    """Laedt url nach ziel - und behaelt es nur, wenn die Pruefsumme stimmt."""
    if os.path.isfile(ziel) and sha256(ziel) == pruefsumme:
        return
    if not url.startswith("https://"):
        raise SystemExit("[zip] Nur https: %s" % url)
    with urllib.request.urlopen(url, timeout=180) as a, open(ziel + ".teil", "wb") as f:
        shutil.copyfileobj(a, f)
    if sha256(ziel + ".teil") != pruefsumme:
        os.remove(ziel + ".teil")
        raise SystemExit("[zip] %s passt nicht zur Sperre - nichts gebaut." % os.path.basename(ziel))
    os.replace(ziel + ".teil", ziel)


def nach_sperre():
    """Genau die Dateien der eingecheckten Sperre laden (fuer den Release-Bau in
    CI): Python von python.org, jedes Wheel ueber die JSON-Schnittstelle von PyPI
    beim Dateinamen. Jede Pruefsumme muss stimmen - keine neue Sperre."""
    sperre = json.load(open(SPERRE, encoding="utf-8"))
    os.makedirs(BAU, exist_ok=True)
    py = sperre["python"]
    melden("Python %s nach Sperre" % py["version"])
    _laden(py["url"], os.path.join(BAU, py["datei"]), py["sha256"])
    raeder = os.path.join(BAU, sperre["wheels_ordner"])
    os.makedirs(raeder, exist_ok=True)
    for w in sperre["wheels"]:
        name, version = w["datei"].split("-")[:2]
        with urllib.request.urlopen("https://pypi.org/pypi/%s/%s/json" % (name, version), timeout=60) as a:
            info = json.load(a)
        treffer = [u for u in info.get("urls", []) if u.get("filename") == w["datei"]]
        if not treffer or treffer[0].get("digests", {}).get("sha256") != w["sha256"]:
            raise SystemExit("[zip] %s gibt es auf PyPI nicht mit dieser Pruefsumme." % w["datei"])
        _laden(treffer[0]["url"], os.path.join(raeder, w["datei"]), w["sha256"])
    melden("%d Pakete nach Sperre geladen" % len(sperre["wheels"]))


def bauen():
    if not os.path.isfile(SPERRE):
        raise SystemExit("[zip] Keine Sperre - einmal mit --holen laden.")
    sperre = json.load(open(SPERRE, encoding="utf-8"))
    py = sperre["python"]
    python_zip = os.path.join(BAU, py["datei"])
    raeder = os.path.join(BAU, sperre["wheels_ordner"])
    # Alles muss zu den Pruefsummen passen - sonst baut hier nichts
    if not os.path.isfile(python_zip) or sha256(python_zip) != py["sha256"]:
        raise SystemExit("[zip] %s fehlt oder passt nicht zur Sperre - --holen." % py["datei"])
    for w in sperre["wheels"]:
        p = os.path.join(raeder, w["datei"])
        if not os.path.isfile(p) or sha256(p) != w["sha256"]:
            raise SystemExit("[zip] %s fehlt oder passt nicht zur Sperre - --holen." % w["datei"])

    sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
    import werkstatt as W                                      # nur fuer VERSION
    version = W.VERSION
    dateien = {}                                               # pfad im Zip -> bytes
    programm = eingecheckt()
    for pfad, inhalt in programm.items():
        dateien["Slidewright/" + pfad] = inhalt

    # Python embeddable, plus site-packages
    with zipfile.ZipFile(python_zip) as z:
        for n in z.namelist():
            if not n.endswith("/"):
                dateien["Slidewright/python/" + n] = z.read(n)
    pth = [n for n in dateien if re.match(r"Slidewright/python/python\d+\._pth$", n)]
    if len(pth) != 1:
        raise SystemExit("[zip] Keine ._pth-Datei im Embeddable-Python gefunden.")
    zeilen = dateien[pth[0]].decode("utf-8").splitlines()
    dateien[pth[0]] = ("\r\n".join(zeilen + ["pakete.zip", "Lib\\site-packages"]) + "\r\n").encode("utf-8")
    # Reine Python-Pakete gebuendelt in python/pakete.zip (zipimport, Standard):
    # anthropic allein bringt ueber 3000 Dateien mit, Pfade bis 160 Zeichen -
    # der Explorer scheiterte am Auspacken (260 Zeichen), und der erste Start
    # dauerte 38 s, weil der Virenscanner jede Datei prueft. Pakete mit
    # Erweiterungsmodulen (.pyd: pydantic_core, jiter) laedt Python nicht aus
    # einem Zip - die bleiben als Ordner in Lib/site-packages.
    gebuendelt = {}
    for rad in sorted(os.listdir(raeder)):
        with zipfile.ZipFile(os.path.join(raeder, rad)) as z:
            namen = [n for n in z.namelist() if not n.endswith("/") and "__pycache__" not in n]
            binaer = any(n.lower().endswith((".pyd", ".dll", ".so")) for n in namen)
            for n in namen:
                if binaer:
                    dateien["Slidewright/python/Lib/site-packages/" + n] = z.read(n)
                else:
                    gebuendelt[n] = z.read(n)
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(gebuendelt):
            info = zipfile.ZipInfo(name, ZEIT)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, gebuendelt[name])
    dateien["Slidewright/python/pakete.zip"] = puffer.getvalue()

    dateien["Slidewright/Slidewright.cmd"] = (
        "@echo off\r\n"
        "rem Slidewright starten - ohne installiertes Python, aus diesem Ordner.\r\n"
        "start \"\" \"%~dp0python\\pythonw.exe\" -B \"%~dp0host\\lokal\\werkstatt.py\" %*\r\n").encode("ascii")
    dateien["Slidewright/DRITTE-LIZENZEN.txt"] = lizenzen(python_zip, raeder, programm).encode("utf-8")
    dateien["Slidewright/gebuendelt.json"] = json.dumps(
        {"slidewright": version, "python": py["version"],
         "commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=WURZEL,
                                  capture_output=True, text=True).stdout.strip()},
        indent=2).encode("utf-8")

    os.makedirs(DIST, exist_ok=True)
    ziel = os.path.join(DIST, "Slidewright-%s-win64.zip" % version)
    with zipfile.ZipFile(ziel + ".teil", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(dateien):
            info = zipfile.ZipInfo(name, ZEIT)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, dateien[name])
    os.replace(ziel + ".teil", ziel)
    melden("%s (%.1f MB, %d Dateien, Python %s)"
           % (os.path.relpath(ziel, WURZEL), os.path.getsize(ziel) / 1e6, len(dateien), py["version"]))
    return ziel


# ---------------------------------------------------------------- pruefen

def pruefen(zipdatei):
    """Auspacken, ohne installiertes Python starten, die Werkstatt fragen."""
    import urllib.error
    tmp = tempfile.mkdtemp(prefix="slidewright-zip-")
    fehler = []
    try:
        with zipfile.ZipFile(zipdatei) as z:
            namen = [n for n in z.namelist() if not n.endswith("/")]
            z.extractall(tmp)
        # Der Explorer packt nach …\Downloads\<Zipname>\ aus, Windows erlaubt
        # 260 Zeichen: 120 im Zip lassen fuer den Ort davor genug Platz
        laengster = max(namen, key=len)
        melden("Dateien: %d, laengster Pfad: %d Zeichen (%s)" % (len(namen), len(laengster), laengster))
        if len(laengster) > PFAD_MAX:
            fehler.append("Pfad mit %d Zeichen im Zip (hoechstens %d): %s" % (len(laengster), PFAD_MAX, laengster))
        if len(namen) > DATEIEN_MAX:
            fehler.append("%d Dateien im Zip (hoechstens %d) - liegt ein Paket nicht in pakete.zip?"
                          % (len(namen), DATEIEN_MAX))
        programm = os.path.join(tmp, "Slidewright")
        vorher = {p: sha256(os.path.join(d, p)) for d, _, fs in os.walk(programm) for p in fs}
        py = os.path.join(programm, "python", "python.exe")
        profil = os.path.join(tmp, "profil")
        heim = os.path.join(tmp, "heim")
        os.makedirs(heim)
        # Kein fremdes Python darf mitreden: leerer PATH, kein PYTHONPATH
        umgebung = {k: v for k, v in os.environ.items()
                    if not k.upper().startswith(("PYTHON", "COVERAGE", "VIRTUAL_ENV", "CONDA"))}
        umgebung.update(PATH=os.environ.get("SystemRoot", r"C:\Windows") + r"\System32",
                        APPDATA=profil, USERPROFILE=heim, PYTHONIOENCODING="utf-8")
        p = subprocess.Popen([py, "-u", os.path.join(programm, "host", "lokal", "werkstatt.py"),
                              "--kein-fenster"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace", env=umgebung, cwd=tmp)
        adresse = None
        gelesen = []
        for _ in range(40):
            z = p.stdout.readline()
            gelesen.append(z.rstrip())
            m = re.search(r"(http://127\.0\.0\.1:\d+/werkstatt/ui/index\.html\S*)", z or "")
            if m:
                adresse = m.group(1)
                break
        try:
            if not adresse:
                fehler.append("die Werkstatt startet nicht:\n   " + "\n   ".join(gelesen[-10:]))
                return fehler
            basis = adresse.split("/werkstatt/")[0]
            token = re.search(r"[?&]t=([^&]+)", adresse).group(1)

            def holen_(pfad, daten=None):
                req = urllib.request.Request(basis + pfad, data=daten,
                                             headers={"Content-Type": "application/json"} if daten else {})
                try:
                    with urllib.request.urlopen(req, timeout=30) as a:
                        return a.status, a.read()
                except urllib.error.HTTPError as e:
                    return e.code, b""
            code, _ = holen_("/werkstatt/ui/index.html")
            melden("Oberflaeche: %s" % code)
            if code != 200:
                fehler.append("die Oberflaeche kommt nicht (%s)" % code)
            # Die Texte der Oberflaeche (4. Dezember 2026): fehlen sie im Zip,
            # stehen ueberall Namen statt Texte
            for sp in ("de", "en"):
                code, roh = holen_("/werkstatt/texte/%s.js" % sp)
                if code != 200 or b"TEXTE_SETZEN('" + sp.encode() not in roh:
                    fehler.append("die Texte %s.js kommen nicht (%s)" % (sp, code))
            melden("Texte der Oberflaeche: de und en")
            code, roh = holen_("/api/ki?t=" + token)
            ki = json.loads(roh) if code == 200 else {}
            melden("anthropic im Paket: %s (%s)" % (ki.get("paket"), ki.get("paketversion")))
            if not ki.get("paket"):
                fehler.append("das Paket anthropic laesst sich im gebuendelten Python nicht laden")
            arbeit = os.path.join(tmp, "arbeit")
            os.makedirs(arbeit)
            code, roh = holen_("/api/projekt?t=" + token,
                               json.dumps({"tun": "neu", "name": "Probe", "eltern": arbeit}).encode())
            antwort = json.loads(roh) if code == 200 else {}
            melden("Neues Projekt: %s" % ("ok" if antwort.get("adresse") else antwort))
            if not antwort.get("adresse") or not os.path.isdir(os.path.join(arbeit, "Probe")):
                fehler.append("ein neues Projekt laesst sich nicht anlegen: %s" % antwort)
            # 6a: Das Projekt ist ein leerer Ordner, der Vortrag entsteht darin
            code, roh = holen_("/api/projekt?t=" + token,
                               json.dumps({"tun": "vortrag_neu", "rel": "vortraege/Erster", "thema": "tafel"}).encode())
            antwort = json.loads(roh) if code == 200 else {}
            neu = os.path.join(arbeit, "Probe", "vortraege", "Erster")
            melden("Neuer Vortrag im Projekt: %s" % ("ok" if antwort.get("adresse") else antwort))
            # Seit 0.12.0 ohne eigenes kern/, mit <Name>.slidewright - das kern/
            # kommt aus dem Programm, ueber die Vorschau
            if not os.path.isfile(os.path.join(neu, "thema.css")):
                fehler.append("die Gestaltungsvorlage fehlt im neuen Vortrag")
            if "vortrag=" not in (antwort.get("adresse") or "") or \
                    os.path.exists(os.path.join(neu, "kern")) or \
                    not os.path.isfile(os.path.join(neu, "Erster.slidewright")):
                fehler.append("ein neuer Vortrag laesst sich nicht anlegen: %s" % antwort)
            else:
                v = urllib.parse.parse_qs(urllib.parse.urlparse(antwort["adresse"]).query).get("v", [""])[0]
                try:
                    with urllib.request.urlopen(v.replace("index.html", "kern/vortrag.js"), timeout=20) as a:
                        kern_da = b"kern-fassung" in a.read()
                except (OSError, ValueError):
                    kern_da = False
                melden("kern/ fuer den Vortrag aus dem Programm: %s" % ("ok" if kern_da else "fehlt"))
                if not kern_da:
                    fehler.append("die Vorschau liefert dem neuen Vortrag kein kern/ aus dem Programm")
            # Die Lesewerkzeuge (5b): startet der MCP-Server mit dem
            # gebuendelten Python, und antwortet er?
            mcp_projekt = neu
            # ... und liest es ein PDF und ein Word-Dokument (pypdf aus pakete.zip,
            # ein eigener Prozess - beides nur hier wirklich zu sehen)?
            sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
            import pruefe_auszug as PA
            unterlagen = os.path.join(tmp, "unterlagen")
            os.makedirs(unterlagen)
            with open(os.path.join(unterlagen, "a.pdf"), "wb") as f:
                f.write(PA.pdf_bytes(["Text im PDF"]))
            with open(os.path.join(unterlagen, "b.docx"), "wb") as f:
                f.write(PA.word_bytes(PA.absatz("Text im Word")))
            dok = subprocess.run(
                [py, os.path.join(programm, "host", "lokal", "lesen_mcp.py"), "--projekt", unterlagen,
                 "--protokoll", os.path.join(tmp, "dok.jsonl")],
                input="\n".join(json.dumps({"jsonrpc": "2.0", "id": i, "method": "tools/call",
                                            "params": {"name": "lesen", "arguments": {"pfad": n}}})
                                for i, n in enumerate(("a.pdf", "b.docx"))) + "\n",
                capture_output=True, text=True, encoding="utf-8", env=umgebung, timeout=120)
            gut = "Text im PDF" in dok.stdout and "Text im Word" in dok.stdout
            melden("PDF und Word im Paket: %s" % ("ok" if gut else (dok.stdout + dok.stderr)[-300:]))
            if not gut:
                fehler.append("das gebuendelte Python liest kein PDF oder Word")
            mcp = subprocess.run(
                [py, os.path.join(programm, "host", "lokal", "lesen_mcp.py"), "--projekt", mcp_projekt,
                 "--protokoll", os.path.join(tmp, "mcp.jsonl")],
                input="\n".join(json.dumps(m) for m in (
                    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                    {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                     "params": {"name": "liste", "arguments": {"pfad": ""}}})) + "\n",
                capture_output=True, text=True, encoding="utf-8", env=umgebung, timeout=60)
            antworten = [json.loads(z) for z in mcp.stdout.splitlines() if z.strip()]
            liste = ((antworten[1].get("result") or {}).get("content") or [{}])[0].get("text", "") \
                if len(antworten) > 1 else ""
            melden("Lesewerkzeuge (MCP) im Paket: %s" % ("ok" if "folien.js" in liste else mcp.stderr[-300:]))
            if "folien.js" not in liste:
                fehler.append("der MCP-Server der Lesewerkzeuge laeuft im Paket nicht")
            vorlage = os.path.join(programm, "vorlage")
            code, roh = holen_("/api/projekt?t=" + token,
                               json.dumps({"tun": "oeffnen", "pfad": vorlage}).encode())
            antwort = json.loads(roh) if code == 200 else {}
            melden("Vorlage im Programm oeffnen: %s" % (antwort.get("fehler") or antwort))
            if "Programm" not in (antwort.get("fehler") or ""):
                fehler.append("die Vorlage im Programm liess sich als Projekt oeffnen")
        finally:
            p.kill()
            p.wait()
        nachher = {p_: sha256(os.path.join(d, p_)) for d, _, fs in os.walk(programm) for p_ in fs}
        neu = sorted(set(nachher) - set(vorher))
        geaendert = sorted(k for k in vorher if k in nachher and nachher[k] != vorher[k])
        melden("Programmordner danach: %d neu, %d geaendert" % (len(neu), len(geaendert)))
        if neu or geaendert:
            fehler.append("in den Programmordner wurde geschrieben: %s" % (neu + geaendert)[:10])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return fehler


def main():
    a = argparse.ArgumentParser(description="Slidewright als portabler Ordner (Zip).")
    a.add_argument("--holen", action="store_true", help="Python und Pakete laden, Sperre schreiben")
    a.add_argument("--pruefen", action="store_true", help="nach dem Bau ausgepackt starten und fragen")
    a.add_argument("--nach-sperre", action="store_true",
                   help="genau die Dateien der Sperre laden (Pruefsummen), keine neue Sperre - fuer CI")
    args = a.parse_args()
    if args.holen:
        holen()
    elif args.nach_sperre:
        nach_sperre()
    ziel = bauen()
    if args.pruefen:
        fehler = pruefen(ziel)
        print("")
        print("ERGEBNIS: " + ("das Zip laeuft" if not fehler else "\n  - ".join(["Befunde:"] + fehler)))
        return 1 if fehler else 0
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
