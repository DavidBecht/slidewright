"""pruefe_thema.py -- Die Gestaltungsvorlagen (18. Dezember 2026).

    python werkstatt/test/pruefe_thema.py [--bilder <ordner>]

- Form und Kontrast jeder thema.css (host/lokal/thema.py): Schrift mindestens
  4,5:1 auf jeder Flaeche, auf der sie steht, Regler und Knopfrand 3:1.
- Die Musterfolien gibt es in beiden Sprachen gleich gebaut.
- Ein neuer Vortrag bekommt eine Kopie; ohne Vorlage ist er wie vorher.
- Im Browser: jede Vorlage mit jeder Musterfolie ohne Befund, und in keinem
  Bauteil bleibt eine Farbe von kern/ uebrig (gelesen mit getComputedStyle,
  nicht am Attribut).
- Der Export nimmt die Vorlage mit.

Kein Netz, kein Modell. Rueckgabewert 0, wenn alles besteht.
"""
import base64
import io
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))
sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
import ablage as A                                            # noqa: E402
import einzeldatei as E                                       # noqa: E402
import mit_kern                                               # noqa: E402
import thema as TH                                            # noqa: E402
from cdp import Browser                                       # noqa: E402

FEHLER = []


def pruefe(name, gut, zusatz=""):
    print(("OK   " if gut else "FEHL ") + name + ("" if gut else "  -> " + str(zusatz)[:700]))
    if not gut:
        FEHLER.append(name)


def lesen(*teile):
    with io.open(os.path.join(*teile), encoding="utf-8", newline="") as f:
        return f.read()


def schreiben(text, *teile):
    with io.open(os.path.join(*teile), "w", encoding="utf-8", newline="") as f:
        f.write(text)


def adresse(ordner, anhang=""):
    return "file:" + urllib.request.pathname2url(os.path.join(ordner, "index.html")) + anhang


# Jede sichtbare Farbe auf den Folien, mit dem Element, an dem sie haengt
FARBEN_JS = """JSON.stringify((function () {
  var aus = {};
  document.querySelectorAll('.folie, .folie *').forEach(function (e) {
    var s = getComputedStyle(e);
    ['color', 'fill', 'stroke', 'backgroundColor', 'borderTopColor'].forEach(function (n) {
      if (s[n] && !aus[s[n]]) aus[s[n]] = e.tagName + '.' + (e.getAttribute('class') || '') + ' ' + n;
    });
  });
  return aus;
})())"""


def rgb(h):
    return "rgb(%d, %d, %d)" % tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def alte_farben(name):
    """Die Farben aus kern/, die in dieser Vorlage nicht vorkommen duerfen."""
    kern = TH.werte(lesen(WURZEL, "kern", "stil.css"))
    neu = {w.lower() for w in TH.werte(TH.css(name)).values()}
    namen = ("papier", "leise", "linie", "primaer", "primaer-weich", "gut", "gut-weich", "schlecht",
             "schlecht-weich", "warn", "warn-weich", "nacht", "nacht-leise", "nacht-akzent")
    alt = {kern[n].lower() for n in namen} | {"#ddd8f2", "#3a3650"}
    if name == "tafel":
        # Auch das Weiss eines nackten Formularfelds (select) faellt so auf
        alt |= {"#ffffff", "#15131f"}          # dunkel: auch Weiss und Schwarz sind uebrig geblieben
    return {rgb(h): h for h in alt - neu}


def ohne_browser(projekt):
    print("== Form und Kontrast")
    for name in TH.NAMEN:
        text = TH.css(name)
        pruefe(name + ": Form", TH.form_pruefen(text) == [], TH.form_pruefen(text))
        pruefe(name + ": lesbar", TH.zu_schwach(text) == [], TH.zu_schwach(text))
        pruefe(name + ": die Kopfzeile nennt den Namen", text.startswith("/* slidewright:thema 1 %s */\n" % name))
    gut = TH.css("tafel")
    for was, kaputt in (("ein @import", gut + "@import 'x';"), ("url()", gut + ".a { background: url(x) }"),
                        ("position", gut + ".a { position: fixed }"), ("top", gut + ".a { top: 0 }"),
                        ("zwei :root", gut + ":root { --papier: #000000; }"), ("eine Farbe fehlt", gut.replace("--lead: #d5d6ca;", "")),
                        ("kurzer Farbwert", gut.replace("#1d2521", "#123")), ("unbekannter Name", gut.replace("--radius:", "--rund:")),
                        ("</style>", gut + "</style>"), ("kein Kopf", gut[5:]), ("zu gross", gut + " " * TH.GROESSE)):
        pruefe("Form: %s wird beanstandet" % was, TH.form_pruefen(kaputt) != [])
    pruefe("Form: margin-top ist erlaubt", TH.form_pruefen(gut + ".a { margin-top: 1px }") == [])
    pruefe("Kontrast: Schwarz auf Weiss 21, gleich 1",
           (round(TH.kontrast("#000000", "#ffffff"), 2), TH.kontrast("#4b3fd4", "#4b3fd4")) == (21.0, 1.0))
    pruefe("Kontrast: zu blass faellt auf", TH.zu_schwach(gut.replace("--leise: #b6bdb1", "--leise: #5b625c")) != [])
    for n in ("", "nacht", "../skript", "skript.css", None, 7, ["tafel"]):
        try:
            TH.css(n)
            pruefe("Name %r abgelehnt" % (n,), False)
        except TH.ThemaFehler:
            pruefe("Name %r abgelehnt" % (n,), True)

    print("== Aendern (Scheibe 3)")
    w1 = lambda n, w: [{"name": n, "wert": w}]
    neu, f = TH.anwenden(gut, w1("primaer", "#aaddff") + w1("--knopf-radius", "20px"), "")
    pruefe("zwei Werte: genau diese zwei Zeilen anders", f == [] and
           [(a, b) for a, b in zip(gut.split("\n"), neu.split("\n")) if a != b] ==
           [("  --primaer: #86cdf5;", "  --primaer: #aaddff;"), ("  --knopf-radius: 6px;", "  --knopf-radius: 20px;")], f)
    neu, f = TH.anwenden(TH.css("slidewright"), w1("nacht-karte", "#222044"), "")
    pruefe("ein Wert, der noch fehlt, kommt dazu", f == [] and TH.werte(neu)["nacht-karte"] == "#222044"
           and TH.werte(neu)["code-reg"] == "#8fd4ff" and TH.form_pruefen(neu) == [], f)
    neu, f = TH.anwenden(gut, [], ".titelfolie .lead { margin-top: 10px; }")
    pruefe("derselbe Selektor ersetzt, nichts doppelt", f == [] and neu.count(".titelfolie .lead") == 1 and "margin-top: 10px" in neu
           and "margin-top: 36px" not in neu, f)
    neu, f = TH.anwenden(gut, [], ":where(.folie) button { padding: 12px 24px; color: var(--knopf-tinte); }")
    pruefe("ein Selektor, der schon dasteht (Knoepfe), geht", f == [] and "padding: 12px 24px" in neu, f)
    neu, f = TH.anwenden(gut, [], ".folie h1 { letter-spacing: 0; }\n.karte { padding: 10px; }")
    pruefe("neue Regeln aus Klassen und Ueberschrift", f == [] and neu.endswith("{ padding: 10px; }\n"), f)
    for schrift in ("Georgia, serif", '"Segoe UI", Arial, sans-serif', "monospace"):
        pruefe("Schrift %s" % schrift, TH.anwenden(gut, w1("serifenlos", schrift), "")[1] == [])
    for radius, ok in (("0px", True), ("40px", True), ("41px", False), ("-1px", False), ("5", False), ("1em", False)):
        pruefe("Radius %s: %s" % (radius, "ja" if ok else "nein"), (TH.anwenden(gut, w1("radius", radius), "")[1] == []) == ok)
    for was, werte, regeln in (
            ("unbekannter Name", w1("farbe", "#000000"), ""), ("thema selbst", w1("thema", "0"), ""),
            ("Name mit Klammer", w1("a} b", "#000000"), ""), ("kurze Farbe", w1("gut", "#abc"), ""),
            ("Ausbruch im Wert", w1("gut", "#000000; } body { x: y"), ""), ("Ausbruch in der Schrift", w1("fest", 'x"; } a { b: c, serif'), ""),
            ("url in der Schrift", w1("fest", "url(x), serif"), ""), ("Schrift ohne allgemeine am Ende", w1("fest", "Comic"), ""),
            ("zweimal derselbe", w1("gut", "#000000") * 2, ""), ("kein Objekt", ["x"], ""), ("Zahl als Wert", [{"name": "gut", "wert": 7}], ""),
            ("werte keine Liste", "x", ""), ("regeln kein Text", [], 3), ("leer", [], "  "), ("zu viele", w1("gut", "#000000") * 61, ""),
            (":root in regeln", [], ":root { --papier: red; }"), ("Element allein", [], "body { margin: 0; }"),
            ("Stern", [], "* { margin: 0; }"), ("id", [], "#buehne { margin: 0; }"), ("url", [], ".a { background: url(x); }"),
            ("position", [], ".a { position: fixed; }"), ("top", [], ".a { top: 0; }"), ("eigene Farbe", [], ".a { color: #ff0000; }"),
            ("@media", [], "@media print { .a { margin: 0; } }"), ("!important", [], ".a { margin: 0 !important; }"),
            ("Kommentar", [], ".a { margin: 0; } /* x */"), ("</style>", [], ".a { margin: 0; }</style>"),
            ("Bidi", [], ".a { margin: 0; }" + chr(0x202E)), ("unlesbar", w1("tinte", "#1d2521"), ""), ("zu lang", [], ".a { margin: 0; }" * 2000)):
        neu, f = TH.anwenden(gut, werte, regeln)
        pruefe("abgelehnt mit Satz: " + was, neu is None and len(f) >= 1 and all(isinstance(x, str) and x for x in f), f)
    pruefe("schwach, aber lesbar: geht, mit Hinweis", TH.anwenden(gut, w1("leise", "#5b625c"), "")[1] == []
           and TH.zu_schwach(TH.anwenden(gut, w1("leise", "#5b625c"), "")[0]) != [])
    print("== Was der sicherheits-pruefer fand (Scheibe 3)")
    adr = '"http://127.0.0.1:9/x.png"'
    for was, dazu in (("Escape in url", ".a { background: \\75rl(%s) }" % adr), ("Escape in image-set", ".a { background: \\69mage-set(%s 1x) }" % adr),
                      ("Escape in @import", "@\\69mport %s;" % adr),
                      ("Kommentar in einer Zeichenkette", '.a{content:"/*"} .b{background:url(%s)} .c{content:"*/"}' % adr),
                      ("url nach einer offenen Zeichenkette", '.a{content:"\n" /*\n} .b{background:url(x)} /* */'),
                      ("URL gross", ".a { background: URL (x) }"), ("src()", ".a { background: src(x) }")):
        pruefe("laedt nach: " + was, TH.form_pruefen(gut + dazu) != [] and bool(TH.LAEDT.search(dazu)), TH.form_pruefen(gut + dazu))
    for was, dazu in ((":ROOT", ":ROOT { color: red; }"), (":root in einer Liste", ":root, .q { color: red; }"),
                      ("Wert in einer anderen Regel", ".folie { --papier: #000000; }"), ("Wert in html", "html { --papier : #000000; }")):
        pruefe("zweite Stelle fuer Werte: " + was, TH.form_pruefen(gut + dazu) != [])
    nurtext = "/* slidewright:thema 1 x */\n.z::after { content: \":root { --thema: 1; }\"; }"
    pruefe(":root nur in einer Zeichenkette: ein Satz, kein Absturz",
           TH.form_pruefen(nurtext) != [] and TH.anwenden(nurtext, w1("gut", "#000000"), "")[0] is None)
    kom = gut.replace("  --primaer: #86cdf5;", "  /* frueher:\n  --primaer: #111111;\n  */\n  --primaer: #86cdf5;")
    neu, f = TH.anwenden(kom, w1("primaer", "#aaddff"), "")
    pruefe("ein Wert im Kommentar bleibt, der echte aendert sich", f == [] and "--primaer: #111111;" in neu and
           TH.werte(neu)["primaer"] == "#aaddff", f)
    ohne = re.sub(r";\s*\}", "\n}", gut, count=1)
    letzter = list(TH.werte(ohne))[-1]
    for n, wert in ((letzter, "#ffffff"), ("schatten", "none"), ("nacht-karte", "#333333")):
        neu, f = TH.anwenden(ohne, w1(n, wert), "")
        pruefe("letzter Wert ohne Semikolon, gesetzt wird --%s" % n, f == [] and TH.werte(neu)[n] == wert and
               len(TH.werte(neu)) == len(TH.werte(gut)), f)
    ohne_karte = re.sub(r"  --nacht-karte:[^;]*;\n", "", ohne)
    neu, f = TH.anwenden(ohne_karte, w1("nacht-karte", "#333333"), "")
    pruefe("... und ein fehlender kommt richtig dazu", f == [] and TH.werte(neu)["nacht-karte"] == "#333333" and
           TH.werte(neu)[letzter] == TH.werte(gut)[letzter], f)
    pruefe("auch Laengen und Schriften haben eine Form", TH.form_pruefen(gut.replace("--radius: 6px", "--radius: 9in")) != []
           and TH.form_pruefen(gut.replace("--schatten: none", "--schatten: 0 0 9999px 9999px #000000")) != [])
    import time
    for was, fn in (("ein Selektor aus 190 Klassen", lambda: TH.anwenden(gut, [], ".a" * 190 + "! { margin: 0; }")),
                    ("80 solche Regeln", lambda: TH.anwenden(gut, [], (".a" * 110 + "~ { margin: 0; } ") * 80)),
                    ("13 000 offene Kommentare", lambda: TH.form_pruefen((gut + "/* " * 13000)[:TH.GROESSE])),
                    ("240 KB offene Kommentare im Selektor", lambda: TH.CSS._selektor("/* " * 80000)),
                    ("40 000 Anfuehrungszeichen", lambda: TH.CSS.ohne_kommentare('"\n' * 40000))):
        t0 = time.perf_counter()
        fn()
        pruefe("schnell: " + was, time.perf_counter() - t0 < 1.5, "%.1f s" % (time.perf_counter() - t0))
    t0 = time.perf_counter()
    TH.anwenden(gut, w1("fest", "a, " * 99), "." + "a" * 399 + "{}" + (".a .b" * 80 + " { margin: 0 } ") * 40)
    pruefe("praeparierte Eingaben bleiben schnell", time.perf_counter() - t0 < 2)

    print("== Musterfolien")
    de, en = TH.muster("de"), TH.muster("en")
    klassen = lambda t: re.findall(r"class=\"([^\"]*)\"|klasse: '([^']*)'", t)
    pruefe("deutsch und englisch gleich gebaut", klassen(de) == klassen(en) and de.count("folien.push(") == en.count("folien.push(") == 7)
    pruefe("unbekannte Sprache: deutsch", TH.muster("fr") == de)
    js = lesen(WURZEL, "werkstatt", "ui", "werkstatt.js")
    pruefe("die Auswahl blaettert durch genau so viele", "var MUSTERFOLIEN = 7;" in js)

    print("== Ein neuer Vortrag mit Vorlage")
    thema = {"css": TH.css("skript"), "muster": de}
    o = A.neuer_vortrag("vortraege/mit", WURZEL, projekt, titel="Mit", thema=thema)
    ohne = A.neuer_vortrag("vortraege/ohne", WURZEL, projekt, titel="Ohne")
    seite, alt = lesen(o, "index.html"), lesen(ohne, "index.html").replace("\r\n", "\n")
    i = [seite.find(x) for x in ("kern/stil.css", 'href="thema.css"', 'href="eigen.css"')]
    pruefe("thema.css zwischen stil.css und eigen.css", -1 not in i and i == sorted(i), i)
    pruefe("... ohne Webschriften", "googleapis" not in seite and "gstatic" not in seite)
    rest = [z for z in alt.split("\n") if "fonts.g" not in z]
    pruefe("... sonst Zeile fuer Zeile dieselbe Seite", [z for z in seite.split("\n") if "thema.css" not in z] == rest)
    pruefe("... thema.css und Muster sind Kopien", lesen(o, "thema.css") == thema["css"] and A.muster_lesen(o) == de)
    pruefe("ohne Vorlage: kein thema.css, kein Muster",
           not os.path.exists(os.path.join(ohne, "thema.css")) and A.muster_lesen(ohne) == "" and "thema.css" not in alt)
    for was, s in (("schon eingehaengt", seite), ("ohne eigen.css", alt.replace("eigen.css", "x.css")),
                   ("eigen.css zweimal", alt.replace(A._EIGEN_LINK, A._EIGEN_LINK * 2))):
        try:
            A.thema_einhaengen(s)
            pruefe("einhaengen: %s abgelehnt" % was, False)
        except A.AblageFehler:
            pruefe("einhaengen: %s abgelehnt" % was, True)
    schreiben("x" * (A.MUSTER_GROESSE + 1), ohne, "gross.js")
    os.makedirs(os.path.join(ohne, ".slidewright"), exist_ok=True)
    shutil.move(os.path.join(ohne, "gross.js"), os.path.join(ohne, ".slidewright", "muster.js"))
    try:
        A.muster_lesen(ohne)
        pruefe("zu grosses Muster abgelehnt", False)
    except A.AblageFehler:
        pruefe("zu grosses Muster abgelehnt", True)


def im_browser(projekt, bilder):
    print("== Im Browser: jede Vorlage, jede Musterfolie, jedes Bauteil")
    bauteile = ("(function () {\n  var folien = [];\n  BAUTEIL.beschreibungen().forEach(function (b) {\n"
                "    folien.push(new Function('return (' + BAUTEIL.beispiel(b.name) + ');')());\n  });\n"
                "  window.FOLIEN = folien;\n})();\n")
    with Browser(zusatz=["--proxy-server=http://127.0.0.1:9", "--allow-file-access-from-files"]) as b:
        for name in TH.NAMEN:
            w = TH.werte(TH.css(name))
            alt = alte_farben(name)
            for art, text in (("muster-de", TH.muster("de")), ("muster-en", TH.muster("en")), ("bauteile", bauteile)):
                v = A.neuer_vortrag("vortraege/%s-%s" % (name, art), WURZEL, projekt, titel="T",
                                    thema={"css": TH.css(name), "muster": TH.muster("de")})
                schreiben(text, v, "folien.js")
                ordner = mit_kern.ordner_zum_oeffnen(v)
                b.oeffnen(adresse(ordner, "?druck&pruefen"))
                b.warte("document.getElementById('pruefbefund')", 20)
                befunde = json.loads(b.js("document.getElementById('pruefbefund').textContent"))
                schlecht = [(x["nr"], k, x[k]) for x in befunde
                            for k in ("leer", "ueberstand", "ueberKopf", "ueberFuss", "ueberRand") if x.get(k)]
                pruefe("%s, %s: %d Folien ohne Befund" % (name, art, len(befunde)),
                       len(befunde) >= 7 and not schlecht and not b.js("!!document.getElementById('prueffehler')"),
                       schlecht or b.js("(document.getElementById('prueffehler') || {}).textContent"))
                if art == "muster-de":
                    f = json.loads(b.js("JSON.stringify(H.F)"))
                    pruefe("... H.F kommt aus der Vorlage",
                           (f["primaer"], f["linie"], f["nachtAkzent"], f["gutWeich"]) ==
                           (w["primaer"], w["linie"], w["nacht-akzent"], w["gut-weich"]), f)
                    links = json.loads(b.js("(function () { var t = document.querySelector('.titelfolie .riesig')"
                                            ".getBoundingClientRect(), b = document.getElementById('buehne').getBoundingClientRect();"
                                            " return JSON.stringify([t.left - b.left, b.right - t.right]); })()"))
                    mittig = abs(links[0] - links[1]) < 5
                    pruefe("... die Titelfolie steht " + ("links" if name == "skript" else "mittig"),
                           mittig == (name != "skript"), links)
                uebrig = {alt[c]: wo for c, wo in json.loads(b.js(FARBEN_JS)).items() if c in alt}
                pruefe("... keine Farbe von kern/ uebrig", uebrig == {}, uebrig)
                if bilder:
                    for nr in range(1, len(befunde) + 1):
                        b.oeffnen(adresse(ordner, "?x=%d#%d.99" % (nr, nr)))
                        b.warte("document.querySelector('.folie.aktiv')", 20)
                        b.ruhe(0.7)
                        b.ruf("Emulation.setDeviceMetricsOverride", width=1280, height=720, deviceScaleFactor=1, mobile=False)
                        with open(os.path.join(bilder, "%s-%s-%02d.png" % (name, art, nr)), "wb") as d:
                            d.write(base64.b64decode(b.ruf("Page.captureScreenshot", format="png")["data"]))
                        b.ruf("Emulation.clearDeviceMetricsOverride")

        print("== Export und Altbestand")
        v = os.path.join(projekt, "vortraege", "tafel-muster-de")
        html = E.bauen(v)["html"]
        i = [html.find(x) for x in ("Feste Buehne", "slidewright:thema 1 tafel", "window.H = (function")]
        pruefe("die Vorlage steht in der einen Datei, nach stil.css und vor helfer.js", -1 not in i and i == sorted(i), i)
        ziel = os.path.join(projekt, "tafel.html")
        schreiben(html, ziel)
        b.oeffnen("file:" + urllib.request.pathname2url(ziel))
        b.warte("document.querySelector('.folie.aktiv')", 20)
        pruefe("... und wirkt dort genauso", b.js("H.F.primaer") == TH.werte(TH.css("tafel"))["primaer"])
        ohne = A.neuer_vortrag("vortraege/alt", WURZEL, projekt, titel="Alt")
        # Ein Vortrag, der :root in seiner eigen.css aendert, behaelt die Farben der Zeichnungen
        schreiben(":root { --primaer: #ff0000; --linie: #00ff00; }\n", ohne, "eigen.css")
        b.oeffnen(adresse(mit_kern.ordner_zum_oeffnen(ohne)))
        b.warte("document.querySelector('.folie.aktiv')", 20)
        pruefe("ohne --thema bleibt H.F, wie es war",
               b.js("H.F.primaer + H.F.linie + H.weich(H.F.gut)") == "#4b3fd4#ddd8f2#e2f4ee", b.js("H.F.primaer + H.F.linie"))


def main():
    bilder = sys.argv[sys.argv.index("--bilder") + 1] if "--bilder" in sys.argv else None
    if bilder:
        os.makedirs(bilder, exist_ok=True)
    projekt = tempfile.mkdtemp(prefix="sw-thema-")
    try:
        ohne_browser(projekt)
        im_browser(projekt, bilder)
    finally:
        shutil.rmtree(projekt, ignore_errors=True)
    print("\nERGEBNIS: " + ("alle Pruefungen bestanden" if not FEHLER else "%d fehlgeschlagen" % len(FEHLER)))
    return 1 if FEHLER else 0


if __name__ == "__main__":
    sys.exit(main())
