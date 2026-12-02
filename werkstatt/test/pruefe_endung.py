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
    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
