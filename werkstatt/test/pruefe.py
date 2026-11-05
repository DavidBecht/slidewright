"""pruefe.py -- Prueft die Werkstatt, ohne Node.

Auf diesem Rechner gibt es kein Node. Der Prueflauf geht deshalb durch den
Browser: headless Chrome laedt die Pruefseite, das Ergebnis landet im DOM,
und --dump-dom holt es zurueck.

Zwei Seiten werden geprueft:

    test.html   folien_quelle.js und H.markdown() - ohne Vortrag
    fern.html   das Nachrichtenprotokoll von kern/vortrag.js, mit der
                Vorlage in einem iframe und einem echten Mauszeiger darin

    python werkstatt/test/pruefe.py                 # Vorlage
    python werkstatt/test/pruefe.py <weitere.js>    # zusaetzliche Dateien

Rueckgabewert 0, wenn alles besteht.
"""

import html
import os
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))

BROWSER = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.join(os.environ.get("LOCALAPPDATA", ""),
                 r"Google\Chrome\Application\chrome.exe"),
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)


def browser_finden():
    pfad = os.environ.get("VORTRAG_BROWSER")
    if pfad and os.path.isfile(pfad):
        return pfad
    for p in BROWSER:
        if p and os.path.isfile(p):
            return p
    sys.exit("[test] Weder Chrome noch Edge gefunden.")


def datei_url(pfad):
    return urllib.parse.urljoin("file:", urllib.request.pathname2url(os.path.abspath(pfad)))


def seite_laufen(adresse, zeit=10000):
    """Laedt eine Pruefseite und holt <pre id="ergebnis"> zurueck."""
    with tempfile.TemporaryDirectory(prefix="slidewright-test-") as profil:
        ergebnis = subprocess.run([
            browser_finden(),
            "--headless=new", "--disable-gpu",
            # fetch() und der Zugriff in den iframe brauchen das, sonst
            # blockt die Same-Origin-Regel auf file://
            "--allow-file-access-from-files",
            "--virtual-time-budget=%d" % zeit,
            "--user-data-dir=" + profil,
            "--dump-dom", adresse,
        ], capture_output=True, text=True, encoding="utf-8", errors="replace")

    dom = ergebnis.stdout or ""
    # Genau das Element suchen, nicht die Erwaehnung im Kommentar der Seite
    marke = '<pre id="ergebnis">'
    stelle = dom.rfind(marke)
    if stelle < 0:
        return None, (ergebnis.stderr or "")[:800]
    return html.unescape(dom[stelle + len(marke):].split("</pre>", 1)[0]), None


def main():
    dateien = [os.path.join(WURZEL, "vorlage", "folien.js")]
    dateien += [os.path.abspath(p) for p in sys.argv[1:]]

    fehlend = [d for d in dateien if not os.path.isfile(d)]
    if fehlend:
        sys.exit("[test] Nicht gefunden: " + ", ".join(fehlend))

    seiten = [
        ("Parser und Markdown",
         datei_url(os.path.join(HIER, "test.html")) + "?dateien=" +
         urllib.parse.quote("|".join(datei_url(d) for d in dateien), safe="|")),
        ("Fernsteuerung", datei_url(os.path.join(HIER, "fern.html"))),
    ]

    schlecht = 0
    for titel, adresse in seiten:
        text, grund = seite_laufen(adresse)
        if text is None:
            print("[test] %s: der Pruefstand hat nichts geliefert.\n%s" % (titel, grund))
            schlecht += 1
            continue
        print(text)
        print("")
        if not text.startswith("ERGEBNIS: alle"):
            schlecht += 1
    return 1 if schlecht else 0


if __name__ == "__main__":
    sys.exit(main())
