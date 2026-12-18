"""pruefe_kern_kompat.py -- kern/ bleibt rueckwaertskompatibel.

    python werkstatt/test/pruefe_kern_kompat.py                 # pruefen
    python werkstatt/test/pruefe_kern_kompat.py --aktualisieren # nach einer hoeheren kern-fassung

Anlass (Nutzer, 2. Dezember 2026): Ein Vortrag bekommt eine eigene Endung
und braucht kein eigenes kern/ mehr - er laeuft mit dem der Werkstatt. Das
geht nur, wenn kern/ nie etwas wegnimmt, worauf ein Vortrag baut. Diese
Pruefung haelt die oeffentliche Flaeche gegen werkstatt/test/kompat/flaeche.json:

- window.H (Schluessel), jedes BAUTEIL mit seinen Optionen (BAUTEIL.flaeche),
  die Felder von blatt.js (BLATT.flaeche), die Felder eines Folienobjekts,
  die vortrag.js liest, und die CSS-Klassen aus stil.css und arbeitsblatt.css.
- Die Namen, die eine Gestaltungsvorlage setzen darf (--papier, --radius …).
- Faellt etwas weg: rot. Kommt etwas dazu, muss die kern-fassung im Kopf von
  kern/vortrag.js hoeher sein als in flaeche.json - dann mit --aktualisieren
  die Flaeche neu schreiben (das geht nur, wenn nichts wegfiel).

Kein Netz, kein Modell. Rueckgabewert 0, wenn alles besteht.
"""

import io
import json
import os
import re
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))
from cdp import Browser                                      # noqa: E402

KERN = os.path.join(WURZEL, "kern")
DATEI = os.path.join(HIER, "kompat", "flaeche.json")
FASSUNG = re.compile(r"kern-fassung:\s*(\d+)")

SEITE = """<!doctype html><html><head><meta charset="utf-8"></head><body>
<script src="%(k)s/helfer.js"></script><script src="%(k)s/bauteile.js"></script>
<script src="%(k)s/arbeitsblatt.js"></script></body></html>"""


def kern_fassung(kern=KERN):
    with io.open(os.path.join(kern, "vortrag.js"), encoding="utf-8") as f:
        m = FASSUNG.search(f.read(4000))
    return int(m.group(1)) if m else 0


def css_klassen(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"url\([^)]*\)", "", text)
    # Nur in Selektoren (vor einer {), nicht in Werten
    klassen = set()
    for teil in re.findall(r"([^{}]+)\{", text):
        klassen.update(re.findall(r"\.([A-Za-z_][\w-]*)", teil))
    return sorted(klassen)


def thema_namen():
    """Jede CSS-Variable, die kern/ liest oder setzt - eine thema.css in einem
    Vortrag baut darauf (kern-fassung 5)."""
    namen = set()
    for n in ("stil.css", "bauteile.js"):
        with io.open(os.path.join(KERN, n), encoding="utf-8") as f:
            text = re.sub(r"/\*.*?\*/", "", f.read(), flags=re.S)
        namen.update(re.findall(r"(--[a-z][a-z-]*)\s*[:,)]", text))
    return sorted(namen)


def folien_felder(text):
    """Was vortrag.js an einem Folienobjekt liest (f.xyz)."""
    return sorted(set(re.findall(r"\bf\.([A-Za-z_]\w*)", text)) - {"length"})


def befund_felder(text):
    """Die Schluessel des Pruefbefunds (pruefbefund() in vortrag.js): Werkstatt,
    vorschau.py und das Modell lesen sie - ein Umbenennen waere ein Bruch
    (Architekt, 10. Dezember 2026)."""
    i = text.find("function pruefbefund()")
    i = text.find("return {", i)
    j = text.find("};", i)
    if i < 0 or j < 0:
        return []
    return sorted(set(re.findall(r"^\s*([A-Za-z_]\w*):", text[i + 8:j], re.M)))


def flaeche_jetzt():
    pfad = os.path.join(tempfile.mkdtemp(prefix="sw-kompat-"), "seite.html")
    with io.open(pfad, "w", encoding="utf-8") as f:
        f.write(SEITE % {"k": "file:///" + KERN.replace("\\", "/")})
    with Browser(breite=800, hoehe=600) as b:
        b.oeffnen("file:///" + pfad.replace("\\", "/"))
        b.warte("window.H && window.BAUTEIL && window.BLATT", 15)
        js = json.loads(b.js("JSON.stringify({ H: Object.keys(window.H).sort(), "
                             "BAUTEIL: BAUTEIL.flaeche(), BLATT: BLATT.flaeche() })"))
    with io.open(os.path.join(KERN, "vortrag.js"), encoding="utf-8") as f:
        vortrag = f.read()
    js["folie"] = folien_felder(vortrag)
    js["befund"] = befund_felder(vortrag)
    css = []
    for n in ("stil.css", "arbeitsblatt.css"):
        with io.open(os.path.join(KERN, n), encoding="utf-8") as f:
            css += css_klassen(f.read())
    js["css"] = sorted(set(css))
    js["thema"] = thema_namen()
    return js


def eintraege(fl):
    """Die Flaeche als Menge von Pfaden: „BAUTEIL/klassen/plantuml“ …"""
    aus = set()

    def gehen(x, pfad):
        if isinstance(x, dict):
            for k, v in x.items():
                gehen(v, pfad + [k])
        elif isinstance(x, list):
            for v in x:
                aus.add("/".join(pfad + [str(v)]))
        else:
            aus.add("/".join(pfad + [str(x)]))
    gehen(fl, [])
    return aus


def vergleichen(alt, neu):
    """(weg, dazu) als sortierte Listen."""
    a, n = eintraege(alt), eintraege(neu)
    return sorted(a - n), sorted(n - a)


def main():
    fassung = kern_fassung()
    jetzt = flaeche_jetzt()
    if not os.path.isfile(DATEI):
        print("[kompat] Es gibt noch keine flaeche.json - mit --aktualisieren anlegen.")
        if "--aktualisieren" not in sys.argv:
            return 1
        alt = None
    else:
        with io.open(DATEI, encoding="utf-8") as f:
            alt = json.load(f)
    fehler = []
    if alt is not None:
        weg, dazu = vergleichen(alt["flaeche"], jetzt)
        for e in weg:
            fehler.append("weggefallen: " + e)
        if fassung < alt["kern"]:
            fehler.append("kern-fassung %d ist kleiner als in flaeche.json (%d)" % (fassung, alt["kern"]))
        if dazu and fassung == alt["kern"]:
            fehler.append("neu, aber kern-fassung nicht erhoeht (%d): %s" % (fassung, ", ".join(dazu[:12])))
        if dazu and fassung > alt["kern"] and "--aktualisieren" not in sys.argv:
            fehler.append("kern-fassung %d > %d: flaeche.json mit --aktualisieren neu schreiben" % (fassung, alt["kern"]))
        print("[kompat] kern-fassung %d, Flaeche %d Eintraege, %d weg, %d neu"
              % (fassung, len(eintraege(jetzt)), len(weg), len(dazu)))
    if "--aktualisieren" in sys.argv:
        if any(f.startswith("weggefallen") for f in fehler):
            for f in fehler:
                print("FEHL " + f)
            print("[kompat] Nicht aktualisiert: Es fiele etwas weg.")
            return 1
        os.makedirs(os.path.dirname(DATEI), exist_ok=True)
        with io.open(DATEI, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"kern": fassung, "flaeche": jetzt}, f, ensure_ascii=False, indent=1, sort_keys=True)
            f.write("\n")
        print("[kompat] flaeche.json geschrieben (kern-fassung %d)." % fassung)
        return 0
    for f in fehler:
        print("FEHL " + f)
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % len(fehler)))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
