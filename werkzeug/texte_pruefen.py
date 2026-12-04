"""texte_pruefen.py -- Die Sprachen der Oberflaeche pruefen.

    python werkzeug/texte_pruefen.py

werkstatt/texte/de.js und en.js: je TEXTE_SETZEN('<sprache>', { … }) mit
reinem JSON dazwischen. Geprueft wird:
- beide Dateien sind gueltig, en hat keinen Namen, den de nicht kennt;
- jedes data-t / data-t-html / data-t-title / -placeholder / -aria-label in
  index.html und huelle.html steht in de.js, und der Text im HTML ist genau
  der in de.js (das HTML behaelt Deutsch fuer die eingefrorenen Gehaeuse);
- jedes T('name') im Code steht in de.js;
- Platzhalter {x} und HTML-Marken sind in beiden Sprachen dieselben.
Danach: wie viele Namen noch keine englische Fassung haben (kein Fehler -
es gilt dann Deutsch).

Rueckgabewert 0: alles stimmt.
"""

import html
import io
import json
import os
import re
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
TEXTE = os.path.join(WURZEL, "werkstatt", "texte")
SEITEN = [os.path.join(WURZEL, "werkstatt", "ui", n) for n in ("index.html", "huelle.html")]
CODE = [os.path.join(WURZEL, "werkstatt", "ui", n) for n in ("werkstatt.js", "huelle.js")]
KOPF = re.compile(r"^TEXTE_SETZEN\('([a-z]{2})', (\{.*\})\);\s*$", re.S)


def laden(sprache):
    roh = io.open(os.path.join(TEXTE, sprache + ".js"), encoding="utf-8").read()
    rumpf = re.sub(r"^/\*.*?\*/\s*", "", roh, flags=re.S)
    m = KOPF.match(rumpf)
    if not m or m.group(1) != sprache:
        raise ValueError("%s.js: erwartet TEXTE_SETZEN('%s', {…});" % (sprache, sprache))
    return json.loads(m.group(2))


def schreiben(sprache, werte, kopf):
    io.open(os.path.join(TEXTE, sprache + ".js"), "w", encoding="utf-8", newline="\n").write(
        kopf + "TEXTE_SETZEN('%s', %s);\n" % (sprache, json.dumps(werte, ensure_ascii=False, indent=1)))


def aus_html():
    """{name: text} aus den Seiten - wie texte.js sie liest."""
    aus = {}
    for p in SEITEN:
        t = io.open(p, encoding="utf-8").read()
        for m in re.finditer(r"<([a-z0-9]+)\b([^>]*)>", t):
            tag, attrs = m.group(1), m.group(2)
            a = dict((k, v) for k, v in re.findall(r'([\w-]+)="([^"]*)"', attrs))
            for art in ("title", "placeholder", "aria-label"):
                if "data-t-" + art in a:
                    aus[a["data-t-" + art]] = html.unescape(a.get(art, ""))
            for art in ("data-t", "data-t-html"):
                if art in a:
                    ende = t.find("</%s>" % tag, m.end())
                    innen = " ".join(t[m.end():ende].split())
                    aus[a[art]] = {"html": innen} if art == "data-t-html" else html.unescape(innen)
    return aus


def im_code():
    namen = set()
    for p in CODE:
        for m in re.finditer(r"\bT(?:\.html)?\('([a-z0-9_.-]+)'", io.open(p, encoding="utf-8").read()):
            namen.add(m.group(1))
    return namen


def teile(w):
    if isinstance(w, dict):
        w = " ".join(str(v) for v in w.values())
    return sorted(re.findall(r"\{[a-z_][a-z0-9_]*\}", w, re.I)), re.findall(r"</?[a-z]+", w)


def main():
    fehler = []
    try:
        de, en = laden("de"), laden("en")
    except (OSError, ValueError) as e:
        print("FEHL " + str(e))
        return 1
    for n, w in aus_html().items():
        if n not in de:
            fehler.append("im HTML, nicht in de.js: " + n)
        elif de[n] != w:
            fehler.append("HTML und de.js verschieden: %s\n     HTML:  %s\n     de.js: %s" % (n, w, de[n]))
    for n in sorted(im_code() - set(de)):
        # T('w.js.x.' + k): ein Anfang, zu dem es Namen geben muss
        if n.endswith(".") and any(k.startswith(n) for k in de):
            continue
        fehler.append("T('%s') im Code, nicht in de.js" % n)
    for n in sorted(set(en) - set(de)):
        fehler.append("nur in en.js: " + n)
    for n in sorted(set(en) & set(de)):
        if teile(de[n]) != teile(en[n]):
            fehler.append("Platzhalter oder Marken verschieden: %s" % n)
        if type(de[n]) is not type(en[n]):
            fehler.append("Art verschieden (Text/html/Mehrzahl): %s" % n)
    for f in fehler:
        print("FEHL " + f)
    # Noch fest im Code: Zeichenketten mit deutschen Saetzen, die (noch) nicht
    # ueber T() laufen - eine Zahl zum Abarbeiten, kein Fehler
    fest = 0
    for p in CODE:
        t = io.open(p, encoding="utf-8").read()
        t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)
        t = re.sub(r"^\s*//.*$", "", t, flags=re.M)
        fest += len([z for z in re.findall(r"'((?:[^'\
]|\.)*)'", t)
                     if re.search(r"[A-Za-zäöüÄÖÜß]{3,} [a-zäöüß]{2,}", z)])
    print("[texte] noch fest im Code (werkstatt.js, huelle.js): etwa %d deutsche Zeichenketten" % fest)
    offen = sorted(set(de) - set(en))
    print("[texte] de %d, en %d, noch ohne Englisch %d" % (len(de), len(en), len(offen)))
    for n in offen[:20]:
        print("   offen: " + n)
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
