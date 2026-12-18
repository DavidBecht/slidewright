"""mit_kern.py -- Ein Vortrag ohne eigenes kern/ fuer Werkzeuge, die file:// oeffnen.

Seit 2. Dezember 2026 hat ein neuer Vortrag kein eigenes kern/ mehr; er
laeuft mit dem kern/ der Werkstatt. vorschau.py und pdf_erzeugen.py oeffnen
die index.html aber per file:// - ohne kern/ saehen sie nur den Hinweis
„Das ist ein Slidewright-Vortrag zum Bearbeiten“. Fuer sie legt diese Datei
eine Wegwerfkopie an: der Vortragsordner (ohne Punktordner) plus das kern/
der Werkstatt. Der Vortrag selbst bleibt unberuehrt.
"""

import atexit
import os
import re
import shutil
import tempfile

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KERN = os.path.join(WURZEL, "kern")
_KOPIEN = {}


def braucht_kern(ordner):
    """Laedt die index.html 'kern/…' aus ihrem Ordner, der aber keines hat?"""
    if os.path.lexists(os.path.join(ordner, "kern")):
        return False
    try:
        with open(os.path.join(ordner, "index.html"), encoding="utf-8", errors="replace") as f:
            seite = f.read(1_000_000)
    except OSError:
        return False
    return bool(re.search(r"""['"]kern/helfer\.js""", seite))


def ordner_zum_oeffnen(ordner):
    """Der Ordner, dessen index.html sich per file:// oeffnen laesst: der
    Vortrag selbst, oder eine Wegwerfkopie mit dem kern/ der Werkstatt."""
    ordner = os.path.abspath(ordner)
    if not braucht_kern(ordner):
        return ordner
    if ordner in _KOPIEN:
        return _KOPIEN[ordner]
    tmp = tempfile.mkdtemp(prefix="slidewright-mitkern-")
    ziel = os.path.join(tmp, os.path.basename(ordner))
    # Nur die Dateien eines Vortrags, nie Verweise - eine Wurzel-Ablage hat
    # daneben Unterlagen, die nicht in %TEMP% gehoeren (sicherheits-pruefer 0.12.0, N8)
    os.makedirs(ziel)
    for name in ("index.html", "folien.js", "bilder.js", "eigen.css", "thema.css", "blatt.js", "blatt.html"):
        quelle = os.path.join(ordner, name)
        if os.path.isfile(quelle) and not os.path.islink(quelle):
            shutil.copyfile(quelle, os.path.join(ziel, name))
    shutil.copytree(KERN, os.path.join(ziel, "kern"), ignore=shutil.ignore_patterns(".*", "__pycache__"))
    _KOPIEN[ordner] = ziel
    atexit.register(shutil.rmtree, tmp, True)
    return ziel
