"""werkstatt_bild.py -- Die Werkstatt-Oberflaeche als Bild, ohne Fenster.

Gegenstueck zu vorschau.py: Das dort sieht Folien an, das hier die
Werkstatt selbst. Startet das lokale Gehaeuse ohne Fenster, liest Adresse
und Token aus dessen Ausgabe, nimmt die Oberflaeche mit headless Chrome
auf und beendet den Dienst wieder. Dazu die Konsolenfehler der Seite -
eine weisse Werkstatt ohne Meldung soll hier nicht durchrutschen.

Verwendung:
    python werkzeug/werkstatt_bild.py                    # vorlage, 1600x950
    python werkzeug/werkstatt_bild.py mein-vortrag           # anderer Vortrag
    python werkzeug/werkstatt_bild.py -g 1280x760        # andere Fenstergroesse
    python werkzeug/werkstatt_bild.py -g 1600x950 -g 1100x700   # mehrere
    python werkzeug/werkstatt_bild.py -o C:/tmp          # Zielordner
    python werkzeug/werkstatt_bild.py --start            # ohne Projekt: die Startseite

Rueckgabewert 1, wenn die Seite Konsolenfehler hatte, 2 bei Abbruch.
"""

import argparse
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vorschau import WURZEL, browser_finden, chrome  # noqa: E402

DIENST = os.path.join(WURZEL, "host", "lokal", "werkstatt.py")
ADRESSE = re.compile(r"\[werkstatt\] (http://127\.0\.0\.1:\d+/\S+)")


def abbruch(text):
    sys.stdout.flush()
    print("[werkstatt_bild] " + text, file=sys.stderr)
    sys.exit(2)


def dienst_starten(vortrag):
    """Startet den Dienst und gibt (Prozess, Adresse) zurueck. vortrag None:
    ohne Projekt, die Startseite."""
    p = subprocess.Popen(
        [sys.executable, "-u", DIENST] + ([vortrag] if vortrag else []) + ["--kein-fenster"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
        text=True, encoding="utf-8", errors="replace", cwd=WURZEL)

    zeilen = queue.Queue()
    threading.Thread(target=lambda: [zeilen.put(z) for z in p.stdout],
                     daemon=True).start()

    gelesen = []
    frist = time.time() + 20
    while time.time() < frist:
        try:
            z = zeilen.get(timeout=0.5)
        except queue.Empty:
            if p.poll() is not None:
                break
            continue
        gelesen.append(z.rstrip())
        m = ADRESSE.search(z)
        if m:
            return p, m.group(1)
    p.kill()
    abbruch("Der Dienst hat keine Adresse genannt:\n   " + "\n   ".join(gelesen))


def konsolenfehler(stderr):
    """Alles, was die Seite in die Konsole geschrieben hat.

    Chrome protokolliert jede Stufe als INFO:CONSOLE - console.error ist von
    console.log nicht zu unterscheiden. Also wird alles gemeldet; die
    Werkstatt schreibt im Normalfall nichts in die Konsole."""
    funde = []
    for z in stderr.splitlines():
        m = re.search(r":CONSOLE[^\]]*\]\s*(.*)", z)
        if not m:
            continue
        text = m.group(1).strip()
        # Chromes eigene Ratschlaege zum DOM sind keine Fehler der Seite
        if text.startswith('"[DOM]'):
            continue
        # Das Token des Dienstes steht in jeder Quelladresse - nie ausgeben
        funde.append(re.sub(r"([?&]t=)[^&\s]+", r"\1…", text))
    return funde


def main():
    a = argparse.ArgumentParser(description="Werkstatt-Oberflaeche als PNG.")
    a.add_argument("vortrag", nargs="?", default="vorlage")
    a.add_argument("-g", "--groesse", action="append",
                   help="Fenstergroesse BREITExHOEHE, mehrfach moeglich (Vorgabe 1600x950)")
    a.add_argument("-o", "--ziel", default=os.path.join(tempfile.gettempdir(), "slidewright-werkstatt"))
    a.add_argument("--start", action="store_true", help="ohne Projekt starten: die Startseite")
    args = a.parse_args()
    if args.start:
        args.vortrag = None

    groessen = args.groesse or ["1600x950"]
    for g in groessen:
        if not re.fullmatch(r"\d{3,4}x\d{3,4}", g):
            abbruch("Groesse als BREITExHOEHE, z.B. 1600x950 - nicht " + g)

    os.makedirs(args.ziel, exist_ok=True)
    browser = browser_finden()
    prozess, adresse = dienst_starten(args.vortrag)
    # Das Token steht in der Adresse - es wird nicht ausgegeben
    print("[werkstatt_bild] Dienst laeuft fuer " + (args.vortrag or "die Startseite"))

    fehler = []
    try:
        for g in groessen:
            b, h = g.split("x")
            # Ein Pfad als Argument (ein Projekt irgendwo): nur sein Name
            name = os.path.basename(os.path.normpath(args.vortrag)) if args.vortrag else "start"
            datei = os.path.join(args.ziel, "werkstatt_%s_%s.png" % (name, g))
            r = chrome(browser, ["--hide-scrollbars", "--window-size=%s,%s" % (b, h),
                                 "--enable-logging=stderr", "--v=0",
                                 "--screenshot=" + datei, adresse])
            if not os.path.isfile(datei):
                abbruch("Kein Bild entstanden fuer " + g + ":\n" + r.stderr[-800:])
            print("[werkstatt_bild] " + datei)
            fehler += konsolenfehler(r.stderr)
    finally:
        prozess.kill()
        prozess.wait(timeout=5)

    if fehler:
        print("[werkstatt_bild] Konsole:")
        for f in dict.fromkeys(fehler):
            print("   " + f)
        sys.exit(1)
    print("[werkstatt_bild] Konsole sauber.")


if __name__ == "__main__":
    main()
