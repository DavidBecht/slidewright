"""seite_bauen.py -- Die Projektseite (GitHub Pages) zusammensetzen.

    python werkzeug/seite_bauen.py [-o _site]

Was darin steht:
- seite/: Startseite, Doku-Seite, Stil (von Hand, ohne Netz)
- galerie.html: jedes Bauteil auf einer Folie, als eine Datei exportiert -
  zum Ausprobieren im Browser, ohne Slidewright
- beispiel.html: die Vorlage als eine Datei
- die Doku als Markdown, gesetzt mit werkstatt/ui/markdown.js

Nur Standardbibliothek; dieselbe Funktion wie *Veroeffentlichen*.
"""

import argparse
import os
import shutil
import stat
import subprocess
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)


def _schreibbar_und_nochmal(funktion, pfad, _fehler):
    """Fuer rmtree: Schreibschutz (OneDrive, frueherer Bau) weg, noch einmal."""
    os.chmod(pfad, stat.S_IWRITE)
    funktion(pfad)


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("-o", "--ziel", default=os.path.join(WURZEL, "_site"))
    ziel = os.path.abspath(a.parse_args().ziel)
    if os.path.isdir(ziel):
        shutil.rmtree(ziel, onexc=_schreibbar_und_nochmal)
    shutil.copytree(os.path.join(WURZEL, "seite"), ziel, copy_function=shutil.copyfile)
    # Die Doku liegt wie im Repository (docs/..., CHANGELOG.md): So stimmen
    # die Bilder (docs/bilder/) auf der Seite wie auf GitHub
    os.makedirs(os.path.join(ziel, "docs"))
    for quelle, name in ((os.path.join("docs", "vortrag-bauen.md"), os.path.join("docs", "vortrag-bauen.md")),
                         (os.path.join("docs", "erste-schritte.md"), os.path.join("docs", "erste-schritte.md")),
                         ("CHANGELOG.md", "CHANGELOG.md"),
                         (os.path.join("werkstatt", "ui", "markdown.js"), "markdown.js")):
        shutil.copyfile(os.path.join(WURZEL, quelle), os.path.join(ziel, name))
    bilder = os.path.join(WURZEL, "docs", "bilder")
    if os.path.isdir(bilder):
        # Datei fuer Datei: copytree uebernaehme den Schreibschutz, den
        # OneDrive auf Ordner setzt - der naechste Bau scheiterte am Loeschen
        os.makedirs(os.path.join(ziel, "docs", "bilder"))
        for n in sorted(os.listdir(bilder)):
            if n.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                shutil.copyfile(os.path.join(bilder, n), os.path.join(ziel, "docs", "bilder", n))
    for ordner, name in (("galerie", "galerie.html"), ("vorlage", "beispiel.html")):
        r = subprocess.run([sys.executable, os.path.join(WURZEL, "host", "lokal", "einzeldatei.py"),
                            os.path.join(WURZEL, ordner), "-o", os.path.join(ziel, name)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            sys.exit("[seite] %s nicht exportiert:\n%s" % (ordner, (r.stderr or r.stdout)[-1500:]))
    open(os.path.join(ziel, ".nojekyll"), "w").close()
    print("[seite] " + ziel)
    for ordner, _, namen in sorted(os.walk(ziel)):
        for n in sorted(namen):
            p = os.path.join(ordner, n)
            print("  %-34s %8d" % (os.path.relpath(p, ziel).replace(os.sep, "/"), os.path.getsize(p)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
