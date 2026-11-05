"""pruefe.py -- Prueft werkstatt/kern/folien_quelle.js, ohne Node.

Auf diesem Rechner gibt es kein Node. Der Prueflauf geht deshalb durch den
Browser: headless Chrome laedt test.html, das Ergebnis landet im DOM, und
--dump-dom holt es zurueck.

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


def main():
    dateien = [os.path.join(WURZEL, "vorlage", "folien.js")]
    dateien += [os.path.abspath(p) for p in sys.argv[1:]]

    fehlend = [d for d in dateien if not os.path.isfile(d)]
    if fehlend:
        sys.exit("[test] Nicht gefunden: " + ", ".join(fehlend))

    adresse = (datei_url(os.path.join(HIER, "test.html")) + "?dateien=" +
               urllib.parse.quote("|".join(datei_url(d) for d in dateien), safe="|"))

    with tempfile.TemporaryDirectory(prefix="slidewright-test-") as profil:
        ergebnis = subprocess.run([
            browser_finden(),
            "--headless=new", "--disable-gpu",
            # fetch() auf file:// braucht das, sonst blockt die Same-Origin-Regel
            "--allow-file-access-from-files",
            "--virtual-time-budget=10000",
            "--user-data-dir=" + profil,
            "--dump-dom", adresse,
        ], capture_output=True, text=True, encoding="utf-8", errors="replace")

    dom = ergebnis.stdout or ""
    # Genau das Element suchen, nicht die Erwaehnung im Kommentar der Seite
    marke = '<pre id="ergebnis">'
    stelle = dom.rfind(marke)
    if stelle < 0:
        sys.exit("[test] Der Pruefstand hat nichts geliefert.\n"
                 + (ergebnis.stderr or "")[:800])

    roh = dom[stelle + len(marke):].split("</pre>", 1)[0]
    text = html.unescape(roh)
    print(text)
    return 0 if text.startswith("ERGEBNIS: alle") else 1


if __name__ == "__main__":
    sys.exit(main())
