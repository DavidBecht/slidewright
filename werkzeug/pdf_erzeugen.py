"""pdf_erzeugen.py -- Druckt einen Slidewright-Vortrag als PDF, ohne Browser.

Dasselbe Ergebnis wie Strg+P im Browser, nur ohne Dialog und damit
wiederholbar. Eine Folie pro Seite, 1280 x 720 Pixel (960 x 540 pt), alle
Aufbauschritte eingeblendet, ohne Bedienknoepfe und Sprechzettel.

Verwendung:
    python werkzeug/pdf_erzeugen.py                 # alle Vortraege
    python werkzeug/pdf_erzeugen.py mein-vortrag        # nur diesen
    python werkzeug/pdf_erzeugen.py mein-vortrag -o ..  # PDF woanders ablegen

Das PDF landet standardmaessig im Ordner des Vortrags: mein-vortrag/mein-vortrag.pdf

Der Anhang ?druck an der Adresse laesst vortrag.js jede Folie einmal
vollstaendig aufbauen. Ohne ihn waeren die Folien leer, die ihren Inhalt erst
beim Aufschlagen erzeugen - der Befehls-Baukasten zum Beispiel. Im Browser
erledigt das beforeprint; beim Drucken aus der Kommandozeile kommt dieses
Ereignis nicht zuverlaessig an.
"""

import argparse
import os
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

# Die Vortragsordner liegen eine Ebene ueber diesem Skript
WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Reihenfolge = Suchreihenfolge. Edge tut es auch, er ist derselbe Unterbau.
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
    print("[pdf] " + text, file=sys.stderr)
    sys.exit(1)


def browser_finden():
    pfad = os.environ.get("VORTRAG_BROWSER")
    if pfad:
        if not os.path.isfile(pfad):
            abbruch(f"VORTRAG_BROWSER zeigt auf nichts: {pfad}")
        return pfad
    for p in BROWSER:
        if p and os.path.isfile(p):
            return p
    abbruch("Weder Chrome noch Edge gefunden.\n"
            "      Pfad notfalls in VORTRAG_BROWSER setzen.")


def vortraege_finden():
    """Jeder Unterordner mit einer index.html ist ein Vortrag."""
    namen = []
    for name in sorted(os.listdir(WURZEL)):
        if name == "kern":
            continue
        if os.path.isfile(os.path.join(WURZEL, name, "index.html")):
            namen.append(name)
    return namen


def drucken(browser, name, ziel_dir):
    import mit_kern
    quelle = os.path.join(mit_kern.ordner_zum_oeffnen(os.path.join(WURZEL, name)), "index.html")
    ziel = os.path.abspath(os.path.join(ziel_dir, name + ".pdf"))

    # Umlaute und Leerzeichen im Pfad muessen in die Adresse hinein kodiert
    # werden - der Ordner heisst "vorträge" und liegt unter "OneDrive - HTL...".
    adresse = urllib.parse.urljoin("file:", urllib.request.pathname2url(quelle))
    adresse += "?druck"

    with tempfile.TemporaryDirectory(prefix="vortrag-pdf-") as profil:
        ergebnis = subprocess.run([
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            "--run-all-compositor-stages-before-draw",
            # Zeit fuer Schriften und den Aufbau aller Folien
            "--virtual-time-budget=10000",
            # Ohne eigenes Profil stolpert Chrome ueber eine laufende Sitzung
            "--user-data-dir=" + profil,
            "--print-to-pdf=" + ziel,
            adresse,
        ], capture_output=True, text=True, encoding="utf-8", errors="replace")

    if ergebnis.returncode != 0 or not os.path.isfile(ziel):
        abbruch(f"{name}: Drucken fehlgeschlagen.\n" + (ergebnis.stderr or "").strip())
    mb = os.path.getsize(ziel) / 1_048_576
    print(f"[pdf] {name}  ->  {ziel}  ({mb:.1f} MB)")


def main():
    parser = argparse.ArgumentParser(description="Vortraege als PDF drucken.")
    parser.add_argument("vortrag", nargs="*",
                        help="Ordnername, z.B. mein-vortrag. Ohne Angabe alle.")
    parser.add_argument("-o", "--ziel", default=None,
                        help="Ordner fuer die PDFs (Standard: der des Vortrags)")
    argumente = parser.parse_args()

    vorhanden = vortraege_finden()
    if not vorhanden:
        abbruch("Kein Vortrag gefunden (kein Unterordner mit index.html).")

    gewaehlt = argumente.vortrag or vorhanden
    for name in gewaehlt:
        if name.rstrip("/\\") not in vorhanden:
            abbruch(f"Unbekannter Vortrag '{name}'. Vorhanden: "
                    + ", ".join(vorhanden))

    browser = browser_finden()
    for name in gewaehlt:
        name = name.rstrip("/\\")
        ziel_dir = argumente.ziel or os.path.join(WURZEL, name)
        os.makedirs(ziel_dir, exist_ok=True)
        drucken(browser, name, ziel_dir)


if __name__ == "__main__":
    main()
