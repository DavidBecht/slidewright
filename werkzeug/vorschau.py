"""vorschau.py -- Rendert Folien als Bild und prueft sie automatisch.

Das Werkzeug, das einer Claude-Instanz Augen gibt: headless Chrome auf die
Datei, kein Server, kein Browser-Gefummel.

Verwendung:
    python werkzeug/vorschau.py mein-vortrag --pruefen   # alle Folien pruefen
    python werkzeug/vorschau.py mein-vortrag 14          # Folie 14 als PNG
    python werkzeug/vorschau.py mein-vortrag 14 -s 3     # im Aufbauschritt 3
    python werkzeug/vorschau.py mein-vortrag             # alle Folien als PNG

Geprueft wird, was im Code unsichtbar ist und am Beamer auffaellt:
  * Folien, deren Inhalt unten aus der Buehne laeuft (haeufigster Fehler)
  * Folien, die gar nichts anzeigen - meist ein Fehler in start()
  * Folien ohne Sprechzettel oder ohne Materialangabe

Gemessen wird im Browser, siehe pruefbefund() in kern/vortrag.js.
Rueckgabewert von --pruefen ist 1, wenn es etwas zu beanstanden gibt.
"""

import argparse
import html
import json
import os
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

# Die Vortragsordner liegen eine Ebene ueber diesem Skript
WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BROWSER = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.join(os.environ.get("LOCALAPPDATA", ""),
                 r"Google\Chrome\Application\chrome.exe"),
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)


def abbruch(text):
    sys.stdout.flush()
    print("[vorschau] " + text, file=sys.stderr)
    sys.exit(2)


def browser_finden():
    pfad = os.environ.get("VORTRAG_BROWSER")
    if pfad and os.path.isfile(pfad):
        return pfad
    for p in BROWSER:
        if p and os.path.isfile(p):
            return p
    abbruch("Weder Chrome noch Edge gefunden. Pfad in VORTRAG_BROWSER setzen.")


def adresse(vortrag, anhang=""):
    import mit_kern
    quelle = os.path.join(mit_kern.ordner_zum_oeffnen(os.path.join(WURZEL, vortrag)), "index.html")
    if not os.path.isfile(quelle):
        abbruch(f"{quelle} gibt es nicht.")
    # Umlaute und Leerzeichen im Pfad muessen in die Adresse kodiert werden
    return urllib.parse.urljoin("file:", urllib.request.pathname2url(quelle)) + anhang


def chrome(browser, args):
    with tempfile.TemporaryDirectory(prefix="slidewright-") as profil:
        return subprocess.run(
            [browser, "--headless=new", "--disable-gpu",
             "--run-all-compositor-stages-before-draw",
             "--virtual-time-budget=10000",
             "--user-data-dir=" + profil] + args,
            capture_output=True, text=True, encoding="utf-8", errors="replace")


def befunde_holen(browser, vortrag):
    """Laedt die Seite mit ?pruefen und liest den Befund aus dem DOM."""
    ergebnis = chrome(browser, ["--dump-dom", adresse(vortrag, "?druck&pruefen")])
    dom = ergebnis.stdout or ""
    marke = 'id="pruefbefund"'
    # Neuere Engines schreiben Laufzeitfehler als #prueffehler in die Seite
    fehler = []
    if 'id="prueffehler"' in dom:
        roh = dom.split('id="prueffehler"', 1)[1].split(">", 1)[1].split("</pre>", 1)[0]
        fehler = [z for z in html.unescape(roh).splitlines() if z.strip()]
        # Unter file:// verraet Chrome keine Einzelheiten aus Skriptdateien
        fehler = [z + ("  (Einzelheiten zeigt die Werkstatt, die Seite "
                       "ueber http laedt)" if z.startswith("Script error") else "")
                  for z in fehler]
    if marke not in dom:
        if fehler:
            abbruch("Die Seite bricht beim Aufbau ab:\n      " + "\n      ".join(fehler))
        abbruch("Kein Pruefbefund in der Seite.\n"
                "      Bindet die index.html ../kern/vortrag.js ein?\n"
                + (ergebnis.stderr or "").strip()[:500])
    # <pre id="pruefbefund" style="display: none;">[ ... ]</pre>
    roh = dom.split(marke, 1)[1].split(">", 1)[1].split("</pre>", 1)[0]
    return json.loads(html.unescape(roh)), fehler


def pruefen(browser, vortrag):
    befunde, fehler = befunde_holen(browser, vortrag)
    treffer = 0
    for f in fehler:
        treffer += 1
        print("[vorschau] Fehler beim Aufbau: " + f)
    for b in befunde:
        hinweise = []
        if b["leer"]:
            hinweise.append("zeigt nichts an")
        if b["ueberstand"] > 0:
            hinweise.append("laeuft %d px aus der Buehne" % b["ueberstand"])
        if b.get("ueberKopf", 0) > 0:
            hinweise.append("ragt %d px in Titel/Lead" % b["ueberKopf"])
        if b.get("ueberFuss", 0) > 0:
            hinweise.append("ragt %d px in die Fusszeile" % b["ueberFuss"])
        if b.get("ueberRand", 0) > 0:
            hinweise.append("ragt %d px in den unteren Rand (Foliennummer, Steuerung)" % b["ueberRand"])
        if b["ohneNotizen"]:
            hinweise.append("kein Sprechzettel")
        if b["ohneMaterial"]:
            hinweise.append("keine Materialangabe")
        if hinweise:
            treffer += 1
            print("[vorschau] Folie %2d  %-32s  %s"
                  % (b["nr"], b["titel"][:32], " \u00b7 ".join(hinweise)))

    if treffer:
        print(f"[vorschau] {treffer} von {len(befunde)} Folien mit Befund.")
    else:
        print(f"[vorschau] {len(befunde)} Folien geprueft, nichts zu beanstanden.")
    return treffer


def bild(browser, vortrag, folie, schritt, ziel_dir):
    """Eine Folie als PNG. folie ist einsbasiert wie die Anzeige.

    Ohne schritt: der Endstand, alle Schritte sichtbar (#N.99 - die Engine
    nimmt den letzten). Frueher ?druck auf Schritt 0: Das setzte nur die
    Bauteile auf ihren Endstand, alles mit data-ab blieb am Bildschirm
    unsichtbar (nur @media print zeigt es) - ein Mischbild, in dem z. B. die
    Code-Zeilen neben einem UML-Diagramm fehlten (28. November 2026). Mit
    schritt ohne ?druck - druckVorbereiten() stellt sonst auch die gezeigte
    Folie auf ihren letzten Schritt, und -s 3 sah aus wie -s 6."""
    marke = "#%d.%s" % (folie, str(schritt) if schritt is not None else "99")
    frage = ""
    # Nur der Ordnername: Ein absoluter Pfad oder ../.. als vortrag liess
    # os.path.join das Ziel verwerfen - die Bilder landeten neben dem
    # Vortrag, im Ordner des Nutzers (27. November 2026)
    name = os.path.basename(os.path.normpath(vortrag)) or "vortrag"
    ziel = os.path.abspath(os.path.join(ziel_dir, f"{name}_folie{folie:02d}.png"))
    ergebnis = chrome(browser, [
        "--window-size=1280,720",
        "--hide-scrollbars",
        "--screenshot=" + ziel,
        adresse(vortrag, frage + marke),
    ])
    if not os.path.isfile(ziel):
        abbruch(f"Folie {folie} liess sich nicht rendern.\n"
                + (ergebnis.stderr or "").strip())
    print(f"[vorschau] Folie {folie:2d} -> {ziel}")
    return ziel


def main():
    parser = argparse.ArgumentParser(description="Folien rendern und pruefen.")
    parser.add_argument("vortrag", help="Ordnername, z.B. mein-vortrag")
    parser.add_argument("folie", nargs="?", type=int,
                        help="Foliennummer wie in der Anzeige. Ohne Angabe alle.")
    parser.add_argument("-s", "--schritt", type=int, default=None,
                        help="Aufbauschritt innerhalb der Folie")
    parser.add_argument("-o", "--ziel", default=None, help="Ordner fuer die Bilder")
    parser.add_argument("--pruefen", action="store_true",
                        help="nur pruefen, keine Bilder")
    a = parser.parse_args()
    # Die Windows-Konsole (cp1252) kennt nicht jedes Zeichen eines Folientitels
    # (etwa „ⁿ“) - lieber ein ? in der Ausgabe als ein Absturz mitten im Pruefen
    for strom in (sys.stdout, sys.stderr):
        try:
            strom.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass

    browser = browser_finden()
    vortrag = a.vortrag.rstrip("/\\")

    if a.pruefen:
        sys.exit(1 if pruefen(browser, vortrag) else 0)

    ziel_dir = a.ziel or os.path.join(tempfile.gettempdir(), "slidewright-vorschau")
    os.makedirs(ziel_dir, exist_ok=True)

    if a.folie:
        bild(browser, vortrag, a.folie, a.schritt, ziel_dir)
    else:
        # Wie viele es sind, weiss nur die Seite selbst
        anzahl = len(befunde_holen(browser, vortrag)[0])
        print(f"[vorschau] {anzahl} Folien, das dauert einen Moment.")
        for nr in range(1, anzahl + 1):
            bild(browser, vortrag, nr, None, ziel_dir)


if __name__ == "__main__":
    main()
