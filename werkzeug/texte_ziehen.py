"""texte_ziehen.py -- Texte aus einer HTML-Seite der Werkstatt ziehen (einmalig, fuer die Sprachen).

    python werkzeug/texte_ziehen.py werkstatt/ui/index.html [--schreiben]

Jeder Text bekommt einen Namen: data-t (Text), data-t-html (Text mit
<em>, <code> …), data-t-title / -placeholder / -aria-label (Attribute).
Der deutsche Text bleibt im HTML stehen - die eingefrorenen Gehaeuse lesen
diese Datei - und kommt zusaetzlich nach werkstatt/texte/de.js. Ohne
--schreiben nur anzeigen.

Steht ein Text neben einem Element mit id (<h2>Vortraege <span id=…>),
wird er in <span data-t> gefasst, damit das Ersetzen die id nicht trifft.
"""

import html
import html.parser
import io
import json
import os
import re
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
INLINE = {"em", "strong", "code", "kbd", "b", "i", "br", "small"}
UEBERSPRINGEN = {"script", "style", "svg", "iframe", "template", "pre", "head"}
ATTRIBUTE = ("title", "placeholder", "aria-label")


class Knoten:
    def __init__(self, tag, attrs, start, start_ende, eltern):
        self.tag, self.attrs, self.start, self.start_ende, self.eltern = tag, dict(attrs), start, start_ende, eltern
        self.kinder = []           # Knoten oder (text, von, bis)
        self.ende = None           # Anfang des End-Tags


class Leser(html.parser.HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.text = text
        self.zeilen = [0]
        for m in re.finditer("\n", text):
            self.zeilen.append(m.end())
        self.wurzel = Knoten("#", [], 0, 0, None)
        self.jetzt = self.wurzel

    def pos(self):
        z, s = self.getpos()
        return self.zeilen[z - 1] + s

    def handle_starttag(self, tag, attrs):
        p = self.pos()
        roh = self.get_starttag_text()
        k = Knoten(tag, attrs, p, p + len(roh), self.jetzt)
        self.jetzt.kinder.append(k)
        if tag not in ("br", "input", "meta", "link", "img", "hr"):
            self.jetzt = k

    def handle_startendtag(self, tag, attrs):
        p = self.pos()
        roh = self.get_starttag_text()
        self.jetzt.kinder.append(Knoten(tag, attrs, p, p + len(roh), self.jetzt))

    def handle_endtag(self, tag):
        k = self.jetzt
        while k is not self.wurzel and k.tag != tag:
            k = k.eltern
        if k is self.wurzel:
            return
        k.ende = self.pos()
        self.jetzt = k.eltern

    def handle_data(self, data):
        p = self.pos()
        self.jetzt.kinder.append((data, p, p + len(data)))

    def handle_entityref(self, name):
        p = self.pos()
        self.jetzt.kinder.append(("&%s;" % name, p, p + len(name) + 2))

    def handle_charref(self, name):
        p = self.pos()
        self.jetzt.kinder.append(("&#%s;" % name, p, p + len(name) + 3))


def hat_text(s):
    return bool(re.search(r"[A-Za-zÄÖÜäöüß]", html.unescape(s)))


def nur_inline(k):
    for c in k.kinder:
        if isinstance(c, Knoten):
            if c.tag not in INLINE or "id" in c.attrs or not nur_inline(c):
                return False
    return True


def text_von(k):
    return "".join(c[0] if isinstance(c, tuple) else "" for c in k.kinder)


def ziehen(text, seite):
    lauf = Leser(text)
    lauf.feed(text)
    edits = []                 # (pos, einfuegen)  oder (von, bis, ersetzen)
    texte = {}
    namen_genutzt = {}

    def name_fuer(k, art):
        basis = None
        x = k
        while x is not None and x.tag != "#":
            if "id" in x.attrs:
                basis = x.attrs["id"] if x is k else x.attrs["id"] + "." + k.tag
                break
            x = x.eltern
        basis = (seite + "." + (basis or k.tag)) + ("" if art == "t" else "." + art)
        n = namen_genutzt.get(basis, 0) + 1
        namen_genutzt[basis] = n
        return basis if n == 1 else "%s.%d" % (basis, n)

    def attr_einfuegen(k, name, wert):
        # vor dem schliessenden > des Start-Tags
        e = k.start_ende - 1
        if text[e - 1] == "/":
            e -= 1
        edits.append((e, ' %s="%s"' % (name, wert)))

    def gehen(k):
        if k.tag in UEBERSPRINGEN or "data-t" in k.attrs or "data-t-html" in k.attrs or "data-t-roh" in k.attrs:
            return
        for a in ATTRIBUTE:
            if a in k.attrs and hat_text(k.attrs[a] or "") and k.tag != "#":
                n = name_fuer(k, a)
                texte[n] = html.unescape(k.attrs[a])
                attr_einfuegen(k, "data-t-" + a, n)
        elemente = [c for c in k.kinder if isinstance(c, Knoten)]
        textteile = [c for c in k.kinder if isinstance(c, tuple) and hat_text(c[0])]
        if k.tag != "#" and textteile and nur_inline(k) and k.ende is not None:
            roh = text[k.start_ende:k.ende]
            n = name_fuer(k, "t")
            if elemente:
                texte[n] = {"html": " ".join(roh.split())}
                attr_einfuegen(k, "data-t-html", n)
            else:
                texte[n] = " ".join(html.unescape(roh).split())
                attr_einfuegen(k, "data-t", n)
            return
        for c in k.kinder:
            if isinstance(c, Knoten):
                gehen(c)
            elif hat_text(c[0]) and k.tag != "#":
                t, von, bis = c
                vorne = len(t) - len(t.lstrip())
                hinten = len(t.rstrip())
                n = name_fuer(k, "t")
                texte[n] = " ".join(html.unescape(t.strip()).split())
                edits.append((von + vorne, von + hinten,
                              '<span data-t="%s">%s</span>' % (n, t[vorne:hinten])))
    gehen(lauf.wurzel)
    # von hinten nach vorn anwenden
    def schluessel(e):
        return e[0]
    neu = text
    for e in sorted(edits, key=schluessel, reverse=True):
        if len(e) == 2:
            neu = neu[:e[0]] + e[1] + neu[e[0]:]
        else:
            neu = neu[:e[0]] + e[2] + neu[e[1]:]
    return neu, texte


def main():
    datei = sys.argv[1]
    seite = os.path.splitext(os.path.basename(datei))[0]
    seite = {"index": "w", "huelle": "h"}.get(seite, seite)
    text = io.open(datei, encoding="utf-8", newline="").read()
    neu, texte = ziehen(text, seite)
    print(json.dumps(texte, ensure_ascii=False, indent=1)[:3000])
    print("%d Texte" % len(texte))
    if "--schreiben" in sys.argv:
        io.open(datei, "w", encoding="utf-8", newline="").write(neu)
        ziel = os.path.join(WURZEL, "werkstatt", "texte", seite + ".de.json")
        os.makedirs(os.path.dirname(ziel), exist_ok=True)
        io.open(ziel, "w", encoding="utf-8").write(json.dumps(texte, ensure_ascii=False, indent=1))
        print("geschrieben: " + ziel)


if __name__ == "__main__":
    main()
