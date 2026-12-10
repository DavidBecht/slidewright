"""pruefe_bauteile.py -- Die Bauteilbibliothek (kern/bauteile.js) im Browser.

    python werkstatt/test/pruefe_bauteile.py

Fahrplan 7. Geprueft wird, was ein Bauteil verspricht:

- die Galerie laeuft unter ?pruefen ohne Befund und ohne Ausnahme;
- jeder Schritt ist rein: frisch aufgeschlagen sieht er genauso aus
  (DOM und Bild) wie nach Vorlauf bis zum Ende und zurueck;
- der Druck (?druck) zeigt den letzten Stand;
- zwei Bauteile auf einer Folie stoeren sich nicht, ein Klick auf die
  Bedienung (echte Mausereignisse) blaettert nicht weiter;
- falsche Optionen zeichnen einen Befund und melden ihn, statt die Seite
  weiss zu lassen; ein Bauteil ohne start/schritt wird gemeldet;
- keine einzige Anfrage ausser an die eigenen Dateien;
- statisch: Lizenzzeile, keine id, kein document., kein Netz, kein Zufall.

Die Optionen an ihren Raendern prueft werkstatt/test/test.html.
Kein Netz, kein Modell. Rueckgabewert 0, wenn alles besteht.
"""

import json
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.parse
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))
from cdp import Browser                                       # noqa: E402
sys.path.insert(0, HIER)
import png_lesen as PNG                                       # noqa: E402

BAUTEILE = os.path.join(WURZEL, "kern", "bauteile.js")
GALERIE = os.path.join(WURZEL, "galerie")

fehler = 0


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s  -> %s" % (name, str(zusatz)[:400]))


ZAEHLER = [0]


def url(pfad, frage="", anker=""):
    # Ein Zaehler in der Adresse: Aendert sich nur der Anker, laedt Chrome
    # die Seite nicht neu - und der Schritt kaeme aus dem alten Zustand
    ZAEHLER[0] += 1
    frage = (frage + "&" if frage else "?") + "n=%d" % ZAEHLER[0]
    return urllib.parse.urljoin("file:", urllib.request.pathname2url(os.path.abspath(pfad))) + \
        frage + anker


def laden(b, adresse):
    b.oeffnen(adresse)
    b.warte("window.VORTRAG && document.querySelector('.folie.aktiv')", 15)
    # Erst wenn die Schriften stehen - sonst vergleicht das Bild Ersatzschrift
    # mit der richtigen (die Galerie laedt Webschriften, display=swap)
    b.js("Promise.race([document.fonts.ready, new Promise(function (r) { setTimeout(r, 5000); })])"
         ".then(function () { return 1; })")
    b.ruhe(0.3)


def prueffehler(b):
    return b.js("(document.getElementById('prueffehler') || {}).textContent || ''")


def stand(b, folie):
    """Was die Bauteile einer Folie zeigen - ohne die Uebergangsklassen."""
    return b.js("""(function () {
      var s = document.querySelectorAll('.folie')[%d];
      return Array.prototype.map.call(s.querySelectorAll('[data-bauteil]'), function (w) {
        return w.innerHTML;
      }).join('\\n----\\n');
    })()""" % (folie - 1))


def bild(b, folie):
    """Das Bild der Bauteile einer Folie - nur ihr Ausschnitt: Uhr, Balken
    und Steuerung gehoeren nicht zum Versprechen „Schritte sind rein“."""
    import base64
    r = b.js("""(function () {
      var w = document.querySelectorAll('.folie')[%d].querySelector('[data-bauteil]').getBoundingClientRect();
      return { x: w.left, y: w.top, width: w.width, height: w.height, scale: 1 };
    })()""" % (folie - 1))
    return base64.b64decode(b.ruf("Page.captureScreenshot", format="png", clip=r)["data"])


def gehe(b, folie, schritt):
    b.js("window.VORTRAG.zeige(%d, %s)" % (folie - 1, json.dumps(schritt)))
    b.ruhe(0.7)                       # data-ab blendet mit Uebergang ein


# ------------------------------------------------------------- statisch

def statisch():
    print("== Statisch: kern/bauteile.js")
    text = open(BAUTEILE, encoding="utf-8").read()
    pruefe("Lizenzzeile im Kopf", "MIT-Lizenz" in text.split("*/", 1)[0])
    teile = re.findall(r"/\* bauteil:(\w+) \*/(.*?)/\* /bauteil:\1 \*/", text, re.S)
    pruefe("jedes Bauteil steht zwischen seinen Markern", [n for n, _ in teile] == ["automat", "zeitstrahl", "latenz", "klassen", "gitterwelt", "netz", "qlernen", "backprop", "bitfeld", "pipeline", "speicherkarte", "sql"],
           [n for n, _ in teile])
    for name, code in teile:
        pruefe(name + ": vergibt keine id",
               not re.search(r"""\bid\s*=\s*\\?['"]|\.id\s*=(?!=)|setAttribute\(\s*['"]id""", code))
        pruefe(name + ": fragt nie document ab", not re.search(r"\bdocument\.(querySelector|getElement)", code))
        pruefe(name + ": keine Zeitsteuerung (Schritte nur aus n)",
               not re.search(r"\b(setTimeout|setInterval|requestAnimationFrame)\b", code))
    # Der Export laesst unbenutzte Bloecke weg (29. November 2026) - also
    # darf kein Block eine Funktion eines anderen benutzen, ausser er nennt
    # ihn mit „braucht:“
    defs = {}
    for name, code in teile:
        for m in re.finditer(r"^  (?:function (\w+)|var (\w+)\s*=)", code, re.M):
            defs[m.group(1) or m.group(2)] = name
    for name, code in teile:
        b = re.match(r"\s*/\* braucht: ([\w, ]+) \*/", code)
        erlaubt = set(x.strip() for x in b.group(1).split(",")) if b else set()
        roh = re.sub(r"'(?:[^'\\\n]|\\.)*'|//[^\n]*|/\*.*?\*/", "''", code, flags=re.S)
        fremd = sorted(d for d, wo in defs.items()
                       if wo != name and wo not in erlaubt and re.search(r"\b" + re.escape(d) + r"\b", roh))
        fremd += ["DEF." + m for m in re.findall(r"DEF\.(\w+)", roh) if m != name and m not in erlaubt]
        pruefe(name + ": benutzt nur Gemeinsames und was es mit braucht: nennt", not fremd, fremd)
    ohne_kommentare = re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S)
    for verboten in ("fetch(", "XMLHttpRequest", "WebSocket", "Math.random", "eval(", "new Function",
                     "sendBeacon", "localStorage", "import("):
        pruefe("kein " + verboten, verboten not in ohne_kommentare)


# ------------------------------------------------------- Testvortrag

TEST_INDEX = """<!doctype html>
<html lang="de"><head><meta charset="utf-8"><title>Bauteile-Pruefung</title>
<link rel="stylesheet" href="../kern/stil.css"></head><body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
  <marker id="spitze-p" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#4b3fd4"/></marker>
  <marker id="spitze-s" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#6a6680"/></marker>
</defs></svg>
<div id="rahmen"><div id="buehne"><div id="balken"></div>
<div id="steuerung"><button id="b-uebersicht">O</button><button id="b-notizen">N</button>
<button id="b-nochmal">R</button><button id="b-zurueck">Z</button><button id="b-weiter">W</button></div>
<div id="minikarte"></div><div id="marke"></div></div></div>
<div id="uhr"></div><div id="notizen"></div><div id="uebersicht"><div id="liste"></div></div>
<script>
(function () {
  var q = location.search;
  ['../kern/helfer.js', '../kern/bauteile.js', 'folien.js', '../kern/vortrag.js']
    .forEach(function (d) { document.write('<script src="' + d + q + '"><\\/script>'); });
})();
</script></body></html>
"""

AUTOMAT = """{ zustaende: [{ id: 'A', start: true, ende: true }, { id: 'B' }],
          uebergaenge: [{ von: 'A', zeichen: '1', nach: 'B' }, { von: 'B', zeichen: '1', nach: 'A' }],
          eingabe: '11' }"""

TEST_FOLIEN = """(function () {
  var folien = [];
  // 1: zwei Bauteile auf einer Folie
  folien.push({ titel: 'Zwei',
    inhalt: function () { return '<div class="spalten"><div>' + BAUTEIL.automat(%(a)s) +
      '</div><div>' + BAUTEIL.automat(%(a)s) + '</div></div>'; },
    start: BAUTEIL.start, schritt: BAUTEIL.schritt });
  // 2: eigene Stufe davor, Bauteil ab Klick 2, eigene Funktionen
  folien.push({ titel: 'Versetzt',
    inhalt: function () { var o = %(a)s; o.ab = 2;
      return '<p data-ab="1">vorher</p>' + BAUTEIL.automat(o); },
    start: function (el) { return BAUTEIL.start(el); },
    schritt: function (el, n) { BAUTEIL.schritt(el, n); } });
  // 3: falsche Optionen
  folien.push({ titel: 'Falsch',
    inhalt: function () { return BAUTEIL.automat({ zustaende: [{ id: 'A' }], uebergaenge: [], eingabe: 'x',
      farbe: '#ff0000' }); },
    start: BAUTEIL.start, schritt: BAUTEIL.schritt });
  // 4: nicht verdrahtet
  folien.push({ titel: 'Lose', inhalt: function () { return BAUTEIL.automat(%(a)s); } });
  // 5: als Zeichenkette schon beim Laden von folien.js gebaut
  folien.push({ titel: 'Frueh', inhalt: BAUTEIL.automat(%(a)s),
    start: BAUTEIL.start, schritt: BAUTEIL.schritt });
  // 6: Zeitstrahl mit falschem Beleg
  folien.push({ titel: 'Beleg',
    inhalt: function () { return BAUTEIL.zeitstrahl({ ereignisse: [{ zeit: 1, titel: 'a' }, { zeit: 4, titel: 'b' }],
      belege: [{ von: 'a', bis: 'b', abstand: 2 }] }); },
    start: BAUTEIL.start, schritt: BAUTEIL.schritt });
  window.FOLIEN = folien;
})();
""" % {"a": AUTOMAT}


def testvortrag(tmp, folien=TEST_FOLIEN):
    shutil.copytree(os.path.join(WURZEL, "kern"), os.path.join(tmp, "kern"))
    v = os.path.join(tmp, "t")
    os.makedirs(v)
    with open(os.path.join(v, "index.html"), "w", encoding="utf-8") as f:
        f.write(TEST_INDEX)
    with open(os.path.join(v, "folien.js"), "w", encoding="utf-8") as f:
        f.write(folien)
    return os.path.join(v, "index.html")


def mitte(b, ausdruck):
    return b.js("(function(){var r=(%s).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];})()"
                % ausdruck)


def klick(b, x, y):
    for art in ("mouseMoved", "mousePressed", "mouseReleased"):
        b.ruf("Input.dispatchMouseEvent", type=art, x=x, y=y, button="left",
              buttons=0 if art == "mouseReleased" else 1, clickCount=1)


# ------------------------------------------------------------- Galerie

def galerie(b):
    print("")
    print("== Galerie unter ?pruefen")
    b.netz_mitschreiben()
    laden(b, url(os.path.join(GALERIE, "index.html"), "?pruefen"))
    b.warte("document.getElementById('pruefbefund')", 10)
    b.ruhe(0.5)
    pruefe("kein prueffehler", prueffehler(b) == "", prueffehler(b))
    befund = json.loads(b.js("document.getElementById('pruefbefund').textContent"))
    pruefe("zehn Folien, keine laeuft unten heraus",
           len(befund) == 10 and all(x["ueberstand"] == 0 and not x["leer"] for x in befund), befund)
    pruefe("... und keine ragt in Titel oder Fusszeile",
           all(x.get("ueberKopf") == 0 and x.get("ueberFuss") == 0 for x in befund), befund)
    pruefe("Schritte zaehlt das Bauteil selbst (3 Zeichen, 5 Ereignisse, 4 und 6 Zeitpunkte, 6 Nachrichten, "
           "netz 2 Schichten + Fehler, backprop 7, gitterwelt 7, qlernen 4 Staende)",
           [x["schritte"] for x in befund[1:]] == [3, 5, 4, 6, 6, 3, 7, 7, 4], [x["schritte"] for x in befund])
    pruefe("keine Ausnahme", not b.ausnahmen, b.ausnahmen)
    fremd = [a for a in b.anfragen if not a.startswith(("file:", "data:"))
             and "fonts.googleapis.com" not in a and "fonts.gstatic.com" not in a]
    pruefe("keine Anfrage ausser den eigenen Dateien (Webschriften stehen in der index.html)", not fremd, fremd)

    print("")
    print("== Schritte sind rein: frisch wie nach Vorlauf und zurueck")
    for folie, n in ((2, 3), (3, 5), (4, 4), (5, 6), (6, 6), (7, 3), (8, 7), (9, 7), (10, 4)):
        for k in range(n + 1):
            laden(b, url(os.path.join(GALERIE, "index.html"), "", "#%d.%d" % (folie, k)))
            b.ruhe(0.6)
            frisch, frisch_bild = stand(b, folie), bild(b, folie)
            gehe(b, folie, "ende")
            gehe(b, folie, k)
            pruefe("Folie %d, Schritt %d: DOM gleich" % (folie, k), stand(b, folie) == frisch)
            # Kantenglaettung weicht zwischen zwei Aufnahmen leicht ab (gemessen:
            # 0,06 % der Pixel, selten einer um mehr als 40). Erlaubt: hoechstens
            # 0,05 % ueber 40 (rund 140 Pixel) - schon ein falsch leuchtender
            # Zustandskreis aendert rund 900 Pixel um mehr als 100
            weg = PNG.abweichung(frisch_bild, bild(b, folie), 40)
            pruefe("Folie %d, Schritt %d: Bild gleich" % (folie, k), weg <= 0.0005, "%.4f %% der Pixel" % (weg * 100))
    laden(b, url(os.path.join(GALERIE, "index.html"), "", "#2.0"))
    pruefe("Schritt 0: noch kein Urteil, der Start leuchtet",
           b.js("document.querySelectorAll('.folie')[1].querySelector('[data-bt-teil=urteil]').textContent") == "")
    gehe(b, 2, 3)
    pruefe("letzter Schritt: angenommen (110 = 6)",
           b.js("document.querySelectorAll('.folie')[1].querySelector('[data-bt-teil=urteil]').textContent")
           == "angenommen")

    print("")
    print("== Druck zeigt den letzten Stand")
    laden(b, url(os.path.join(GALERIE, "index.html"), "?druck"))
    urteile = b.js("Array.prototype.map.call(document.querySelectorAll('[data-bt-teil=urteil]'),"
                   "function(u){return u.textContent;})")
    pruefe("jede Folie im Endstand", urteile == ["angenommen", "sauber geschlossen"], urteile)
    abstaende = b.js("Array.prototype.map.call(document.querySelectorAll('[data-bt-teil=abstand]'),"
                     "function(u){return u.textContent;})")
    pruefe("Zeitstrahl im Druck: alle Ereignisse, Abstand zum vorigen (Einzahl bei 1)",
           abstaende == ["seit „Python 3.0“: 12 Jahre", "seit „Reiter“: 1 Tag"], abstaende)
    unsichtbar = b.js("document.querySelectorAll('.bauteil-zeitstrahl g[opacity=\"0\"]').length")
    pruefe("... kein Ereignis verborgen", unsichtbar == 0, unsichtbar)
    f6 = "document.querySelectorAll('.folie')[5]"
    pruefe("Latenz im Druck: alle Schritte, die Summe gerechnet",
           b.js(f6 + ".querySelector('[data-bt-teil=summe]').textContent") == "gesamt 60 ms = 3 × RTT" and
           b.js(f6 + ".querySelectorAll('[data-bt-teil=pfeile] line').length") == 6,
           b.js(f6 + ".querySelector('[data-bt-teil=summe]').textContent"))
    pruefe("... und sagt, was angenommen ist - im Bild, nicht in der Bedienung",
           b.js(f6 + ".querySelector('[data-bt-teil=annahme]').textContent") ==
           "RTT 20 ms · angenommen — Quelle: Ablauf: RFC 9293 §3.5, RFC 9846 §2 (TLS 1.3)" and
           b.js("getComputedStyle(%s.querySelector('[data-bt-teil=annahme]')).visibility" % f6) == "visible",
           b.js(f6 + ".querySelector('[data-bt-teil=annahme]').textContent"))

    print("")
    print("== Latenz: Schritte, Regler, Haken, Tastatur")
    laden(b, url(os.path.join(GALERIE, "index.html"), "", "#6.0"))
    summe = lambda: b.js(f6 + ".querySelector('[data-bt-teil=summe]').textContent")
    regler = f6 + ".querySelector('input[type=range]')"
    pruefe("Schritt 0: noch keine Nachricht", summe() == "" and
           b.js(f6 + ".querySelectorAll('[data-bt-teil=pfeile] line').length") == 0, summe())
    gehe(b, 6, 2)
    pruefe("Schritt 2: bis hier 1 RTT, gerechnet", summe() == "bis hier 20 ms = 1 × RTT", summe())
    pruefe("... der Text nennt den Schritt und seine Dauer",
           b.js(f6 + ".querySelector('[data-bt-teil=text]').textContent") ==
           "SYN-ACK · Server → Browser · 10 ms (0,5 × RTT)",
           b.js(f6 + ".querySelector('[data-bt-teil=text]').textContent"))
    vorher = b.js("location.hash")
    # Echte Maus auf den Regler: ein Druck auf eine Stelle der Leiste setzt den Wert
    r = b.js("(function(){var e=%s.getBoundingClientRect();return [e.left,e.top+e.height/2,e.width];})()" % regler)
    x, y = r[0] + r[2] * 0.5, r[1]
    b.ruf("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y)
    b.ruf("Input.dispatchMouseEvent", type="mousePressed", x=x, y=y, button="left", buttons=1, clickCount=1)
    b.ruf("Input.dispatchMouseEvent", type="mouseMoved", x=x + r[2] * 0.1, y=y, button="left", buttons=1)
    b.ruf("Input.dispatchMouseEvent", type="mouseReleased", x=x + r[2] * 0.1, y=y, button="left", buttons=0, clickCount=1)
    b.ruhe(0.4)
    wert = int(b.js(regler + ".value"))
    pruefe("gezogen: der Wert steht irgendwo in der Mitte", 120 < wert < 240, wert)
    pruefe("... der ganze Ablauf, Summe = 3 × Wert", summe() == "gesamt %d ms = 3 × RTT" % (3 * wert), (wert, summe()))
    pruefe("... beschriftet als eingestellt",
           b.js(f6 + ".querySelector('[data-bt-teil=annahme]').textContent").startswith("RTT %d ms · eingestellt" % wert))
    pruefe("... und es wurde nicht weitergeblaettert", b.js("location.hash") == vorher, b.js("location.hash"))
    for art in ("keyDown", "keyUp"):
        b.ruf("Input.dispatchKeyEvent", type=art, key="ArrowRight", code="ArrowRight", windowsVirtualKeyCode=39)
    b.ruhe(0.3)
    pruefe("Pfeiltaste auf dem Regler: ein Schritt mehr, die Folie bleibt",
           int(b.js(regler + ".value")) == wert + 1 and b.js("location.hash") == vorher,
           (b.js(regler + ".value"), b.js("location.hash")))
    x, y = mitte(b, f6 + ".querySelector('input[type=checkbox]')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("Haken weg: Verbindung wiederverwenden, 1 RTT", summe() == "gesamt %d ms = 1 × RTT" % (wert + 1), summe())
    pruefe("... nur noch zwei Pfeile", b.js(f6 + ".querySelectorAll('[data-bt-teil=pfeile] line').length") == 2)
    gehe(b, 5, 0)
    gehe(b, 6, 2)
    pruefe("weg und zurueck: wieder der Stand der Folie",
           int(b.js(regler + ".value")) == 20 and b.js(f6 + ".querySelector('input[type=checkbox]').checked") and
           summe() == "bis hier 20 ms = 1 × RTT", (b.js(regler + ".value"), summe()))
    x, y = mitte(b, f6 + ".querySelector('input[type=checkbox]')")
    klick(b, x, y)
    b.ruhe(0.3)
    x, y = mitte(b, f6 + ".querySelector('.bt-bedienung button')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("zuruecksetzen: Haken wieder da, Schritt 2", summe() == "bis hier 20 ms = 1 × RTT" and
           b.js(f6 + ".querySelector('input[type=checkbox]').checked"), summe())

    print("")
    print("== Zeitstrahl: Schritte und Bedienung")
    laden(b, url(os.path.join(GALERIE, "index.html"), "", "#4.0"))
    f4 = "document.querySelectorAll('.folie')[3]"
    sichtbar = lambda: b.js("Array.prototype.filter.call(%s.querySelectorAll('[data-bt-teil^=e]'),"
                            "function(g){return g.getAttribute('opacity')==='1';}).length" % f4)
    abstand = lambda: b.js(f4 + ".querySelector('[data-bt-teil=abstand]').textContent")
    pruefe("Schritt 0: nur die Achse", sichtbar() == 0 and abstand() == "", (sichtbar(), abstand()))
    gehe(b, 4, 1)
    pruefe("Schritt 1: ein Ereignis, noch kein Abstand", sichtbar() == 1 and abstand() == "", (sichtbar(), abstand()))
    gehe(b, 4, 2)
    pruefe("Schritt 2: Abstand zum vorigen, gerechnet (2000 - 1994)",
           abstand() == "seit „Python 1.0“: 6 Jahre", abstand())
    pruefe("... und der Text des neuen Ereignisses",
           "List Comprehensions" in b.js(f4 + ".querySelector('[data-bt-teil=text]').textContent"))
    vorher = b.js("location.hash")
    for i in (0, 2):
        x, y = mitte(b, f4 + ".querySelector('[data-bt-teil=e%d] [data-bt-punkt]')" % i)
        klick(b, x, y)
        b.ruhe(0.3)
    pruefe("zwei angeklickt: Abstand 1994 bis 2008", abstand() == "Abstand: 14 Jahre", abstand())
    pruefe("... mit Klammer und Zahl in der Zeichnung",
           b.js(f4 + ".querySelector('[data-bt-teil=spanne] text').textContent") == "14 Jahre")
    pruefe("... alle Ereignisse sichtbar", sichtbar() == 4, sichtbar())
    pruefe("... und es wurde nicht weitergeblaettert", b.js("location.hash") == vorher, b.js("location.hash"))
    x, y = mitte(b, f4 + ".querySelector('[data-bt-teil=e3] [data-bt-punkt]')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("ein drittes: das erste faellt heraus (2008 bis 2020)", abstand() == "Abstand: 12 Jahre", abstand())
    b.js(f4 + ".querySelector('[data-bt-teil=e2]').dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true}))")
    b.ruhe(0.2)
    pruefe("mit der Tastatur abwaehlen: ein Ereignis, kein Abstand",
           abstand() == "" and "Ende von Python 2" in b.js(f4 + ".querySelector('[data-bt-teil=text]').textContent"),
           abstand())
    x, y = mitte(b, f4 + ".querySelector('.bt-bedienung button')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("zuruecksetzen: wieder Schritt 2", sichtbar() == 2 and abstand() == "seit „Python 1.0“: 6 Jahre",
           (sichtbar(), abstand()))


def testfolien(b, tmp):
    adresse = testvortrag(tmp)
    print("")
    print("== Zwei Bauteile, Bedienung, Befunde")
    b.anfragen[:] = []
    laden(b, url(adresse, "?pruefen", "#1"))
    b.warte("document.getElementById('pruefbefund')", 10)
    b.ruhe(0.4)
    fehlerliste = prueffehler(b)
    pruefe("falsche Optionen werden gemeldet",
           "Bauteil automat: automat: unbekannte Option „farbe“" in fehlerliste, fehlerliste)
    pruefe("ohne start/schritt: als nicht verdrahtet gemeldet, mit Folie",
           "auf Folie 4: nicht verdrahtet" in fehlerliste, fehlerliste)
    pruefe("ein falscher Beleg im Zeitstrahl wird nachgerechnet und gemeldet",
           "Beleg „a“ bis „b“: erwartet 2, aus den Zeitpunkten sind es 3" in fehlerliste, fehlerliste)
    pruefe("genau diese drei Meldungen", len([z for z in fehlerliste.splitlines() if z.strip()]) == 3,
           fehlerliste)
    pruefe("keine Ausnahme", not b.ausnahmen, b.ausnahmen)
    fremd = [a for a in b.anfragen if not a.startswith(("file:", "data:"))]
    pruefe("null Anfragen ausser den eigenen Dateien", not fremd, fremd)
    befund = json.loads(b.js("document.getElementById('pruefbefund').textContent"))
    pruefe("Folie 2: eigene Stufe plus zwei Zeichen = 3 Schritte", befund[1]["schritte"] == 3, befund[1])
    pruefe("Folie 3: Befund-Kasten statt leerer Folie",
           not befund[2]["leer"] and b.js("!!document.querySelectorAll('.folie')[2].querySelector('.bt-befund')"))
    pruefe("Folie 5: beim Laden gebaut, laeuft trotzdem", befund[4]["schritte"] == 2)
    ids = b.js("Array.prototype.map.call(document.querySelectorAll('.bauteil [id]'), function(e){return e.id;})")
    pruefe("kein Bauteil vergibt eine id", ids == [], ids)

    laden(b, url(adresse, "", "#1.0"))
    vorher = b.js("location.hash")
    knopf = "document.querySelectorAll('.folie')[0].querySelectorAll('.bt-bedienung')[0].querySelectorAll('button')[0]"
    x, y = mitte(b, knopf)
    klick(b, x, y)
    b.ruhe(0.4)
    baender = b.js("Array.prototype.map.call(document.querySelectorAll('.folie')[0].querySelectorAll("
                   "'[data-bt-teil=band]'), function(e){return e.querySelectorAll('.bt-zeichen').length;})")
    pruefe("Klick haengt ein Zeichen an - nur im eigenen Bauteil", baender == [3, 2], baender)
    pruefe("... und blaettert nicht weiter", b.js("location.hash") == vorher, b.js("location.hash"))
    urteil = b.js("document.querySelectorAll('.folie')[0].querySelectorAll('[data-bt-teil=urteil]')[0].textContent")
    pruefe("... und zeigt gleich den ganzen Lauf (111: abgelehnt)", urteil == "abgelehnt", urteil)
    gehe(b, 2, 0)
    gehe(b, 1, 0)
    baender = b.js("Array.prototype.map.call(document.querySelectorAll('.folie')[0].querySelectorAll("
                   "'[data-bt-teil=band]'), function(e){return e.querySelectorAll('.bt-zeichen').length;})")
    pruefe("neu aufgeschlagen: wieder die Eingabe der Folie", baender == [2, 2], baender)
    pruefe("verlassene Folie: Bedienung abgebaut",
           b.js("document.querySelectorAll('.folie')[1].querySelector('.bt-bedienung').children.length") == 0)

    print("")
    print("== Versetzte Stufen (ab)")
    for k, soll in ((0, 0), (1, 0), (2, 1), (3, 2)):
        laden(b, url(adresse, "", "#2.%d" % k))
        gelesen = b.js("document.querySelectorAll('.folie')[1].querySelectorAll('.bt-zeichen.gelesen').length")
        pruefe("Klick %d: %d Zeichen gelesen" % (k, soll), gelesen == soll, gelesen)


def export(b, tmp):
    """Die Galerie als eine Datei (Veroeffentlichen): laeuft allein, ohne Netz."""
    print("")
    print("== Die Galerie als eine Datei")
    sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
    import einzeldatei as E
    erg = E.bauen(GALERIE)
    pruefe("bauteile.js ist eingebettet", "../kern/bauteile.js" in erg["eingebettet"], erg["eingebettet"])
    ziel = os.path.join(tmp, "allein")
    os.makedirs(ziel)
    datei = os.path.join(ziel, "galerie.html")
    with open(datei, "w", encoding="utf-8", newline="") as f:
        f.write(erg["html"])
    b.anfragen[:] = []
    laden(b, url(datei, "?pruefen"))
    b.warte("document.getElementById('pruefbefund')", 10)
    pruefe("laeuft allein ohne Befund", prueffehler(b) == "", prueffehler(b))
    fremd = [a for a in b.anfragen if not a.startswith(("file:", "data:"))]
    pruefe("und fragt niemanden im Netz", not fremd, fremd)
    laden(b, url(datei, "?druck"))
    urteile = b.js("Array.prototype.map.call(document.querySelectorAll('[data-bt-teil=urteil]'),"
                   "function(u){return u.textContent;})")
    pruefe("im Druck der Endstand", urteile == ["angenommen", "sauber geschlossen"], urteile)


def export_je_bauteil(b, tmp):
    """Jedes Bauteil allein in einem Vortrag, exportiert: Der Export laesst
    alle anderen Bloecke weg - laeuft es dann noch, mit Bedienung und Druck?"""
    print("")
    print("== Export laesst unbenutzte Bauteile weg - jedes laeuft allein")
    sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
    import einzeldatei as E
    namen = re.findall(r"/\* bauteil:(\w+) \*/", open(BAUTEILE, encoding="utf-8").read())
    braucht = dict(re.findall(r"/\* bauteil:(\w+) \*/\n\s*/\* braucht: (\w+) \*/", open(BAUTEILE, encoding="utf-8").read()))
    # Die Beispiele aus der vollen Bibliothek - eine gekuerzte kennt sie nicht
    voll = os.path.join(tmp, "voll")
    os.makedirs(voll)
    laden(b, url(testvortrag(voll), ""))
    beispiele = {n: b.js("BAUTEIL.beispiel(%s)" % json.dumps(n)) for n in namen}
    for name in namen:
        ort = os.path.join(tmp, "allein-" + name)
        os.makedirs(ort)
        seite = testvortrag(ort, "(function () { window.FOLIEN = [new Function('return ' + %s)()]; })();"
                            % json.dumps(beispiele[name]))
        erg = E.bauen(os.path.dirname(seite))
        drin = sorted(set(namen) - set(erg["weggelassen"]))
        pruefe(name + ": nur es selbst und was es braucht", drin == sorted({name} | ({braucht[name]} if name in braucht else set())),
               drin)
        datei = os.path.join(ort, name + ".html")
        with open(datei, "w", encoding="utf-8", newline="") as f:
            f.write(erg["html"])
        b.ausnahmen[:] = []
        laden(b, url(datei, "?pruefen"))
        b.warte("document.getElementById('pruefbefund')", 10)
        pruefe(name + ": laeuft allein ohne Befund und Ausnahme", prueffehler(b) == "" and not b.ausnahmen and
               # gezeichnet: ein SVG - oder, bei sql, eine Tabelle
               b.js("!!document.querySelector('.bauteil-%s svg, .bauteil-%s table')" % (name, name)),
               (prueffehler(b), b.ausnahmen))
        schritte = json.loads(b.js("document.getElementById('pruefbefund').textContent"))[0]["schritte"]
        gehe(b, 1, schritte)
        knoepfe = b.js("document.querySelectorAll('.bauteil-%s .bt-bedienung button').length" % name)
        if knoepfe:
            b.js("document.querySelector('.bauteil-%s .bt-bedienung button').click()" % name)
            b.ruhe(0.2)
        pruefe(name + ": bis zum letzten Schritt und ein Knopf, ohne Ausnahme", not b.ausnahmen, b.ausnahmen)


KLASSEN_FOLIEN = r"""(function () {
  var folien = [];
  var CHARAKTER = ['skinparam classAttributeIconSize 0', 'scale 0.8', '@startuml',
    'abstract class Charakter {', '    + Name<+get>: string', '    + Gesundheit<+get>: int', '    - geheim: int',
    '    + Angreifen(gegner: Charakter, schaden: int)', '    + Heilen(punkte: int)', '}',
    'class Krieger {', '    - ruestungspunkte: int', '    + Decken()', '}',
    'class Heiler {', '    - heilungspunkte: int', '    + Heilen(punkte: int)', '}',
    'Charakter <|-- Krieger', 'Charakter <|-- Heiler', '@enduml'].join('\n');
  var INTERFACES = ['abstract Character {', '  + Move()', '  + {abstract} SpecialAction()', '}',
    'interface IFlyable {', '  + Fly()', '}',
    'class Mage extends Character, IFlyable {', '  + SpecialAction()', '  + Fly()', '}',
    'class Fisch implements IFlyable {', '  + Schwimmen()', '}'].join('\n');
  // 1: die Charakter-Hierarchie aus dem Skriptum, Klick fuer Klick
  folien.push({ titel: 'Charakter', inhalt: function () { return BAUTEIL.klassen({ plantuml: CHARAKTER,
    belege: [{ klasse: 'Heiler', hat: 'Gesundheit', erwartet: true }, { klasse: 'Krieger', hat: 'geheim', erwartet: false },
             { klasse: 'Krieger', erbtVon: 'Charakter', erwartet: true }] }); },
    start: BAUTEIL.start, schritt: BAUTEIL.schritt, fuss: 'Quelle' });
  // 2: Interfaces, alles auf einmal
  folien.push({ titel: 'Interfaces', inhalt: function () { return BAUTEIL.klassen({ plantuml: INTERFACES, aufbau: false }); },
    start: BAUTEIL.start, schritt: BAUTEIL.schritt, fuss: 'Quelle' });
  // 3: falscher Beleg
  folien.push({ titel: 'Beleg', inhalt: function () { return BAUTEIL.klassen({ plantuml: CHARAKTER,
    belege: [{ klasse: 'Krieger', hat: 'Heilen()', erwartet: false }] }); },
    start: BAUTEIL.start, schritt: BAUTEIL.schritt });
  window.FOLIEN = folien;
})();
"""


def klassen(b, tmp):
    print("")
    print("== BAUTEIL.klassen (UML aus PlantUML, 27. November 2026)")
    ort = os.path.join(tmp, "klassen")
    os.makedirs(ort)
    seite = testvortrag(ort, KLASSEN_FOLIEN)
    laden(b, url(seite, "?pruefen", "#1"))
    b.warte("document.getElementById('pruefbefund')", 10)
    b.ruhe(0.4)
    fehlerliste = prueffehler(b)
    pruefe("der falsche Beleg wird nachgerechnet: Krieger erbt Heilen() (oeffentlich)",
           "Beleg „Krieger hat Heilen()“: erwartet nein, laut Diagramm ja" in fehlerliste, fehlerliste)
    pruefe("... und sonst keine Meldung", len([z for z in fehlerliste.splitlines() if z.strip()]) == 1, fehlerliste)
    bf = json.loads(b.js("document.getElementById('pruefbefund').textContent"))
    pruefe("Schritte: eine Klasse je Klick, die erste steht schon (3 Klassen = 2 Klicks)", bf[0]["schritte"] == 2, bf[0])
    pruefe("aufbau: false - keine Schritte", bf[1]["schritte"] == 0, bf[1])
    # kern-fassung 3 (5. Dezember 2026): ein Bauteil zaehlt als bedienbar - auch ohne Schritte
    pruefe("ein Bauteil ist bedienbar (Pruefbefund)", bf[0].get("bedienbar", 0) >= 1 and bf[1].get("bedienbar", 0) >= 1,
           [bf[0].get("bedienbar"), bf[1].get("bedienbar")])
    pruefe("passt auf die Buehne und ragt nirgends hinein",
           all(x["ueberstand"] == 0 and x["ueberKopf"] == 0 and x["ueberFuss"] == 0 for x in bf[:2]), bf[:2])
    pruefe("kein Bauteil vergibt eine id",
           b.js("document.querySelectorAll('.bauteil-klassen [id]').length") == 0)

    # Lesen und Pruefen ohne Zeichnen: was ist ein Befund, was nicht
    def p(text, extra=""):
        return b.js("BAUTEIL.pruefen('klassen', Object.assign({plantuml: %s}, %s))"
                    % (json.dumps(text), extra or "{}"))
    pruefe("ein Diagramm aus dem Skriptum geht durch",
           p("@startuml\nclass A {\n  + x: int\n  --\n  + f()\n}\nclass B extends A\nnote right\n  Text\nend note\n@enduml") == [])
    pruefe("Unbekanntes mit Zeilennummer", p("class A {\n}\npackage foo") == ["Zeile 3: „package foo“ wird nicht unterstützt"],
           p("class A {\n}\npackage foo"))
    pruefe("Beziehung zu einer Klasse, die es nicht gibt",
           p("class A {\n}\nA <|-- B") == ["Zeile 3: Klasse „B“ ist nirgends als class/interface angelegt"],
           p("class A {\n}\nA <|-- B"))
    pruefe("Vererbung im Kreis",
           p("class A extends B\nclass B extends A") == ["Vererbung im Kreis: A → B → A"],
           p("class A extends B\nclass B extends A"))
    pruefe("doppelte Klasse", "Zeile 2: Klasse „A“ steht doppelt" in p("class A\nclass A"), p("class A\nclass A"))
    pruefe("offene Klammer", p("class A {\n  + x: int") == ["Klasse „A“: die schließende } fehlt"],
           p("class A {\n  + x: int"))
    neun = "\n".join("class K%d" % i for i in range(9))
    pruefe("mehr als 8 Klassen", p(neun) == ["höchstens 8 Klassen (sind 9) - auf zwei Folien aufteilen"], p(neun))
    acht = "\n".join("class K%d" % i for i in range(8))
    pruefe("genau 8 Klassen gehen", p(acht) == [], p(acht))
    pfeile = 'class A\nclass B\nA <|.. B\nB ..|> A\nA "1" *-- "0..*" B : hat\nA o-- B\nA --> B\nA ..> B\nA -- B'
    pruefe("Pfeile: <|.. ..|> *-- o-- --> ..> -- mit Vielfachheit und Text", p(pfeile) == [], p(pfeile))
    pruefe("ein unbekannter Pfeil ist ein Befund", p("class A\nclass B\nA <=> B") != [], p("class A\nclass B\nA <=> B"))
    pruefe("Belege: hat ueber zwei Stufen, mit Klammern",
           p("class A {\n + f()\n}\nclass B extends A\nclass C extends B",
             "{belege: [{klasse: 'C', hat: 'f()', erwartet: true}, {klasse: 'C', erbtVon: 'A', erwartet: true}]}") == [])
    pruefe("Belege: genau eines von hat und erbtVon",
           p("class A", "{belege: [{klasse: 'A', erwartet: true}]}") == ["Beleg zu „A“: genau eines von hat und erbtVon"])
    pruefe("Belege: privat geerbt heisst nicht hat",
           p("class A {\n - x: int\n}\nclass B extends A", "{belege: [{klasse: 'B', hat: 'x', erwartet: false}]}") == [])
    # sicherheits-pruefer, 0.6.6: KL_BEZ brauchte fuer 4000 Wortzeichen 112 s
    lang = b.js("(function(){var t=Date.now(); var f=BAUTEIL.pruefen('klassen', {plantuml: 'class A {\\n}\\n' +"
                " 'a'.repeat(3980) + '!'}); return [Date.now()-t, f];})()")
    pruefe("eine boesartig lange Zeile: Befund in unter 200 ms, kein Haengen",
           lang[0] < 200 and lang[1] == ["Zeile 3: länger als 200 Zeichen"], lang)
    knapp = b.js("(function(){var t=Date.now(); var f=BAUTEIL.pruefen('klassen', {plantuml: 'class A {\\n}\\n' +"
                 " 'a'.repeat(199) + '!'}); return [Date.now()-t, f];})()")
    pruefe("... genau an der Grenze (200 Zeichen): ein normaler Befund, schnell",
           knapp[0] < 200 and knapp[1] == ["Zeile 3: „" + "a" * 38 + " …“ wird nicht unterstützt"], knapp)
    proto = b.js("(function(){var o = JSON.parse('{\"plantuml\": \"class A\", \"__proto__\": {\"__kl\": 1}}');"
                 " return [BAUTEIL.pruefen('klassen', o), /<img/.test(BAUTEIL.klassen(o))];})()")
    pruefe("ein eigener Schluessel __proto__ ist eine unbekannte Option, kein Prototyp",
           proto[0] == ["klassen: unbekannte Option „__proto__“"] and not proto[1], proto)
    pruefe("constructor und toString gelten nicht als bekannte Option",
           b.js("BAUTEIL.pruefen('zeitstrahl', {ereignisse: [{zeit: 1, titel: 'a'}, {zeit: 2, titel: 'b'}],"
                " constructor: 1, toString: 2}).length") == 2)
    pruefe("Namen wie toString gelten nicht als Klasse",
           p("class A\nA <|-- toString") == ["Zeile 2: Klasse „toString“ ist nirgends als class/interface angelegt"],
           p("class A\nA <|-- toString"))

    print("")
    print("== klassen: Mitglied fuer Mitglied, Trennstriche (28. November 2026)")
    # Eine einzelne Klasse hatte keinen einzigen Klick - der Nutzer sah „nur
    # ein Bild“ und bekam auf Nachfrage immer wieder dasselbe
    zeig = b.js(r"""(function () {
      var d = document.createElement('div');
      document.querySelectorAll('.folie')[0].appendChild(d);
      var uml = ['class A {', ' + x: int', ' + y: int', ' --', ' + A()', ' --', ' + f()', '}',
                 'class B extends A {', ' + g()', '}'].join('\n');
      d.innerHTML = BAUTEIL.klassen({ plantuml: uml, aufdecken: 'mitglieder' });
      var w = d.querySelector('[data-bauteil]');
      var marken = d.querySelectorAll('.bt-marke').length;
      function stand(n) {
        BAUTEIL.schritt(d, n);
        return Array.prototype.map.call(w.querySelectorAll('[data-bt-teil^=c]'), function (g) {
          return g.getAttribute('opacity') + ':' + Array.prototype.filter.call(g.querySelectorAll('[data-bt-glied]'),
            function (t) { return t.getAttribute('opacity') !== '0'; }).length;
        }).join(' ');
      }
      var aus = { marken: marken, s0: stand(0), s2: stand(2), s4: stand(4), s5: stand(5), s6: stand(6),
                  zurueck2: stand(2),
                  linien: w.querySelector('[data-bt-teil=c0]').querySelectorAll('line').length,
                  einzeln: (function () {
                    var e = document.createElement('div');
                    e.innerHTML = BAUTEIL.klassen({ plantuml: 'class C {\n + a: int\n + b()\n}', aufdecken: 'mitglieder' });
                    return e.querySelectorAll('.bt-marke').length; })() };
      d.remove();
      return aus;
    })()""")
    pruefe("mitglieder: ein Klick je Mitglied plus einer je weiterer Klasse (4 + 1 + 1 = 6)", zeig["marken"] == 6, zeig)
    pruefe("... eine einzelne Klasse mit zwei Mitgliedern: zwei Klicks (vorher keiner)", zeig["einzeln"] == 2, zeig)
    pruefe("Schritt 0: die erste Klasse leer, die zweite noch nicht", zeig["s0"] == "1:0 0:0", zeig)
    pruefe("Schritt 2: zwei Mitglieder", zeig["s2"] == "1:2 0:0", zeig)
    pruefe("Schritt 4: alle vier, die zweite Klasse noch nicht", zeig["s4"] == "1:4 0:0", zeig)
    pruefe("Schritt 5: der Kasten der zweiten Klasse, leer", zeig["s5"] == "1:4 1:0", zeig)
    pruefe("Schritt 6: alles", zeig["s6"] == "1:4 1:1", zeig)
    pruefe("zurueck auf 2: wie frisch", zeig["zurueck2"] == "1:2 0:0", zeig)
    pruefe("zwei Trennstriche im Text: unter dem Namen plus zwei Linien", zeig["linien"] == 3, zeig)

    print("")
    print("== klassen: Schritte rein, Bedienung")
    sichtbar = ("Array.prototype.map.call(document.querySelectorAll('.folie')[0].querySelectorAll('[data-bt-teil^=c]'),"
                " function (g) { return g.getAttribute('opacity'); }).join()")
    laden(b, url(seite, "", "#1.0"))
    pruefe("Schritt 0: nur die Basisklasse", b.js(sichtbar) == "1,0,0", b.js(sichtbar))
    laden(b, url(seite, "", "#1.1"))
    frisch = stand(b, 1)
    pruefe("Schritt 1: dazu die erste Unterklasse", b.js(sichtbar) == "1,1,0", b.js(sichtbar))
    gehe(b, 1, 2)
    gehe(b, 1, 1)
    pruefe("Schritt 1 nach vor und zurueck wie frisch", stand(b, 1) == frisch)
    laden(b, url(seite, "", "#1.2"))
    vorher = b.js("location.hash")
    unterkante = "Math.round(document.querySelectorAll('.folie')[0].querySelector('.bauteil').getBoundingClientRect().bottom)"
    unten0 = b.js(unterkante)
    heiler = "document.querySelectorAll('.folie')[0].querySelector('[data-bt-teil=c2]')"
    x, y = mitte(b, heiler)
    klick(b, x, y)
    b.ruhe(0.4)
    textwahl = "document.querySelectorAll('.folie')[%d].querySelector('[data-bt-teil=text]').textContent"
    text = b.js(textwahl % 0)
    pruefe("Heiler angeklickt: geerbt, ueberschrieben, privat - gerechnet aus dem Diagramm",
           "geerbt: Name, Gesundheit, Angreifen()" in text and "überschreibt: Heilen() aus Charakter" in text and
           "nicht zugreifbar: geheim" in text, text)
    pruefe("... und blaettert nicht weiter", b.js("location.hash") == vorher, b.js("location.hash"))
    # Der Text darunter wurde vier Zeilen laenger und schob die Bedienung aus
    # der Buehne - jetzt hat er eine feste Hoehe
    pruefe("... und nichts springt: das Bauteil bleibt gleich hoch", b.js(unterkante) == unten0, (unten0, b.js(unterkante)))
    pruefe("... Krieger tritt zurueck",
           b.js("document.querySelectorAll('.folie')[0].querySelector('[data-bt-teil=c1]').getAttribute('opacity')") == "0.3")
    haken = "document.querySelectorAll('.folie')[0].querySelector('[data-bt-aussen]')"
    x, y = mitte(b, haken)
    klick(b, x, y)
    b.ruhe(0.4)
    text = b.js(textwahl % 0)
    pruefe("von aussen: privat ist weg aus den Listen und wird genannt",
           "von außen nicht sichtbar: heilungspunkte" in text and "eigen: heilungspunkte" not in text, text)
    blass = b.js("document.querySelectorAll('.folie')[0].querySelector('[data-bt-teil=c2] [data-bt-glied=\"0\"]')"
                 ".getAttribute('opacity')")
    pruefe("... und das private Feld verblasst im Kasten", blass == "0.18", blass)
    gehe(b, 2, 0)
    gehe(b, 1, 2)
    pruefe("neu aufgeschlagen: keine Wahl, kein Haken mehr",
           b.js("document.querySelectorAll('.folie')[0].querySelector('[data-bt-teil=c1]').getAttribute('opacity')") == "1"
           and not b.js(haken + ".checked"))
    gehe(b, 2, 0)
    mage = "document.querySelectorAll('.folie')[1].querySelector('[data-bt-teil=c2]')"
    x, y = mitte(b, mage)
    klick(b, x, y)
    b.ruhe(0.4)
    text = b.js(textwahl % 1)
    pruefe("Mage: erbt, implementiert, ueberschreibt die abstrakte Methode, erfuellt Fly() aus dem Interface",
           "erbt von Character" in text and "implementiert IFlyable" in text and
           "überschreibt: SpecialAction() aus Character" in text and
           "erfüllt das Interface: Fly() aus IFlyable" in text and "eigen:" not in text, text)
    fisch = "document.querySelectorAll('.folie')[1].querySelector('[data-bt-teil=c3]')"
    x, y = mitte(b, fisch)
    klick(b, x, y)
    b.ruhe(0.4)
    text = b.js(textwahl % 1)
    pruefe("Fisch erfuellt das Interface nicht: das wird gezeigt",
           "fehlt - das Interface verlangt es: Fly() aus IFlyable" in text, text)
    gestrichelt = b.js("Array.prototype.map.call(document.querySelectorAll('.folie')[1].querySelectorAll("
                       "'[data-bt-teil^=r] [data-bt-linie]'), function (l) {"
                       " return l.getAttribute('stroke-dasharray') || '-'; }).join()")
    pruefe("Klasse extends Interface: gestrichelt (Realisierung), Klasse extends Klasse: durchgezogen",
           gestrichelt == "-,7 5,7 5", gestrichelt)
    pruefe("keine Ausnahme", not b.ausnahmen, b.ausnahmen)


UEBERLAPP_FOLIEN = r"""(function () {
  var folien = [];
  function kasten(h) { return '<div style="height:' + h + 'px;width:400px;background:#ccd"></div>'; }
  // 1: passt
  folien.push({ titel: 'Passt', lead: 'Eine Zeile', inhalt: '<div class="buehnenbild">' + kasten(200) + '</div>', fuss: 'Quelle' });
  // 2: mittig und zu hoch - quillt nach oben und unten, die Buehne verlaesst es nicht
  folien.push({ titel: 'Zu hoch', lead: 'Eine Zeile', inhalt: '<div class="buehnenbild">' + kasten(560) + '</div>', fuss: 'Quelle' });
  // 3: Titelfolie mit .lead im Inhalt - der gehoert zum Inhalt, kein Befund
  folien.push({ klasse: 'nacht mitte', kicker: 'K', inhalt: '<p class="riesig">Gross</p><p class="lead" data-ab="1">Satz</p>' });
  // 4: erst ab Schritt 2 sichtbar und dann zu hoch - gemessen wird mit allen Schritten
  folien.push({ titel: 'Spaeter', inhalt: '<div class="buehnenbild"><div class="ruhig" data-ab="2">' + kasten(560) + '</div></div>', fuss: 'Quelle' });
  // 5: ohne Fusszeile und ohne Kopf: nichts zu messen
  folien.push({ inhalt: '<div class="buehnenbild">' + kasten(300) + '</div>' });
  // 6 (kern-fassung 4): der Anlass - Inhalt drueckt die Fusszeile in den unteren
  // Rand (Marke, Steuerung), ohne sie zu beruehren, und verlaesst die Buehne nicht
  // (der Kasten schrumpft nicht - wie Tabelle und Karten im Anlass; ein
  // schrumpfbarer gibt in der Flex-Spalte nach, und die Fusszeile bleibt oben)
  folien.push({ akt: 'Teil', titel: 'Rand', inhalt: '<div style="height:545px;flex-shrink:0;width:400px;background:#ccd"></div>', fuss: 'Quelle: lang genug' });
  // 7: endet deutlich ueber dem Rand
  folien.push({ akt: 'Teil', titel: 'Knapp', inhalt: kasten(400), fuss: 'Quelle' });
  // 8: ein Element, das erst ab Schritt 3 kommt, endet 2 px ueber dem Rand
  // (Inhalt ab 114, Innenkante 656) - die 12 px, um die es vorher verschoben
  // ist, zaehlen nicht (sonst 10)
  folien.push({ titel: 'Verschoben', inhalt: '<div data-ab="3">' + kasten(540) + '</div>' });
  // 9: mittige Titelfolie mit langer Marke
  folien.push({ klasse: 'nacht mitte', akt: 'Ein sehr langer Teilname fuer die Marke unten links',
                inhalt: '<p class="riesig">Gross</p>' });
  // 10: ein Bauteil mit Bedienzeile (Knoepfe aus start()) - gemessen wird sie mit
  folien.push(new Function('return ' + BAUTEIL.beispiel('sql'))());
  window.FOLIEN = folien;
})();
"""


def ueberlappung(b, tmp):
    print("")
    print("== Pruefbefund: Inhalt ragt in Titel oder Fusszeile (27. November 2026)")
    ort = os.path.join(tmp, "ueberlapp")
    os.makedirs(ort)
    seite = testvortrag(ort, UEBERLAPP_FOLIEN)
    laden(b, url(seite, "?pruefen"))
    b.warte("document.getElementById('pruefbefund')", 10)
    bf = json.loads(b.js("document.getElementById('pruefbefund').textContent"))
    pruefe("zehn Folien im Befund", len(bf) == 10, bf)
    if len(bf) != 10:
        return
    pruefe("der Anlass: Fusszeile im unteren Rand - gemeldet, obwohl sie nichts beruehrt und nichts ueberlaeuft",
           bf[5]["ueberRand"] > 20 and bf[5]["ueberFuss"] == 0 and bf[5]["ueberstand"] == 0, bf[5])
    pruefe("deutlich ueber dem Rand: 0", bf[6]["ueberRand"] == 0, bf[6])
    pruefe("die Verschiebung eines spaeteren Schritts zaehlt nicht (2 px ueber dem Rand: 0)", bf[7]["ueberRand"] == 0, bf[7])
    pruefe("mittige Titelfolie mit langer Marke: 0", bf[8]["ueberRand"] == 0, bf[8])
    pruefe("ein alter Befund bekommt das neue Feld dazu, keiner faellt weg",
           all(k in bf[0] for k in ("ueberstand", "ueberKopf", "ueberFuss", "ueberRand", "bedienbar")), bf[0])
    # Die Bedienzeile eines Bauteils baut erst start() auf: Gemessen wird die
    # Folie wie in der Praesentation - gleich, welche Folie beim Laden gezeigt war
    laden(b, url(seite, "?pruefen", "#10"))
    b.warte("document.getElementById('pruefbefund')", 10)
    bf10 = json.loads(b.js("document.getElementById('pruefbefund').textContent"))[9]
    pruefe("Bauteil-Folie: derselbe Befund, ob sie beim Laden gezeigt war oder nicht",
           all(bf[9][k] == bf10[k] for k in ("ueberstand", "ueberFuss", "ueberRand", "bedienbar")), (bf[9], bf10))
    pruefe("passt: kein Befund", bf[0]["ueberKopf"] == 0 and bf[0]["ueberFuss"] == 0, bf[0])
    pruefe("zu hoch: ragt in den Kopf UND in die Fusszeile",
           bf[1]["ueberKopf"] > 20 and bf[1]["ueberFuss"] > 20, bf[1])
    pruefe("... und scrollHeight allein haette es nicht gesehen", bf[1]["ueberstand"] == 0, bf[1])
    pruefe("Titelfolie mit .lead im Inhalt: kein Fehlalarm",
           bf[2]["ueberKopf"] == 0 and bf[2]["ueberFuss"] == 0, bf[2])
    pruefe("unsichtbar bis Schritt 2 zaehlt mit", bf[3]["ueberKopf"] > 0 or bf[3]["ueberFuss"] > 0, bf[3])
    pruefe("ohne Kopf und Fuss: nichts gemessen", bf[4]["ueberKopf"] == 0 and bf[4]["ueberFuss"] == 0, bf[4])


LERNEN_FOLIEN = r"""(function () {
  var folien = [];
  function bsp(name) { return new Function('return ' + BAUTEIL.beispiel(name))(); }
  // 1, 2: die Beispiele, wie sie das Modell sieht
  folien.push(bsp('gitterwelt'));
  folien.push(bsp('netz'));
  // 3: Gitterwelt mit falschem Wert und falschem Ausgang
  folien.push({ titel: 'GW-Beleg', inhalt: function () { return BAUTEIL.gitterwelt({ karte: ['S.G'],
    felder: [{ zeichen: 'G', belohnung: 1 }], belege: [{ zeile: 1, spalte: 1, wert: 0.5 }, { endetIn: 'G' }] }); },
    start: BAUTEIL.start, schritt: BAUTEIL.schritt });
  // 4: Netz mit falschem Beleg
  folien.push({ titel: 'NZ-Beleg', inhalt: function () { return BAUTEIL.netz({ schichten: [1, 1],
    eingabe: [2], gewichte: [[[3]]], belege: [{ wert: 5 }] }); },
    start: BAUTEIL.start, schritt: BAUTEIL.schritt });
  window.FOLIEN = folien;
})();
"""


def lernen(b, tmp):
    print("")
    print("== gitterwelt und netz (29. November 2026)")
    ort = os.path.join(tmp, "lernen")
    os.makedirs(ort)
    seite = testvortrag(ort, LERNEN_FOLIEN)
    laden(b, url(seite, "?pruefen", "#1"))
    b.warte("document.getElementById('pruefbefund')", 10)
    b.ruhe(0.4)
    meldungen = [z for z in prueffehler(b).splitlines() if z.strip()]
    pruefe("die Beispiele gehen durch, nur die zwei falschen Belege melden sich",
           len(meldungen) == 2 and "gitterwelt" in meldungen[0] and "netz" in meldungen[1], meldungen)
    pruefe("gitterwelt: der falsche Wert wird nachgerechnet",
           "erwartet 0,50, gerechnet 0,90" in meldungen[0], meldungen[:1])
    pruefe("netz: die falsche Ausgabe wird nachgerechnet", "erwartet 5,00, gerechnet 6,00" in "".join(meldungen[1:]),
           meldungen[1:])
    bf = json.loads(b.js("document.getElementById('pruefbefund').textContent"))
    pruefe("Schritte: 6 Runden + Ergebnis; 2 Schichten + Fehler", [bf[0]["schritte"], bf[1]["schritte"]] == [7, 3],
           bf[:2])
    pruefe("beide passen auf die Buehne und ragen nirgends hinein",
           all(x["ueberstand"] == 0 and x["ueberKopf"] == 0 and x["ueberFuss"] == 0 for x in bf[:2]), bf[:2])
    pruefe("kein Bauteil vergibt eine id",
           b.js("document.querySelectorAll('.bauteil-gitterwelt [id], .bauteil-netz [id]').length") == 0)

    def p(name, o):
        return b.js("BAUTEIL.pruefen(%s, %s)" % (json.dumps(name), o))
    gw = "{karte: %s, felder: [{zeichen: 'G', belohnung: 1}]}"
    pruefe("gitterwelt: Zeilen verschieden lang", p("gitterwelt", gw % "['S.G', '..']") ==
           ["Zeile 2 hat 2 Zeichen, Zeile 1 hat 3"], p("gitterwelt", gw % "['S.G', '..']"))
    pruefe("gitterwelt: kein Start / zwei Starts",
           p("gitterwelt", gw % "['..G', '...']") == ["die Karte braucht genau ein S (Start), hat 0"] and
           p("gitterwelt", gw % "['S.G', 'S..']") == ["die Karte braucht genau ein S (Start), hat 2"])
    pruefe("gitterwelt: Buchstabe ohne Feld, Feld ohne Buchstabe",
           p("gitterwelt", gw % "['S.X', '...']") == ["„X“ steht in der Karte, aber nicht in felder",
                                                      "Feld „G“ kommt in der Karte nicht vor"],
           p("gitterwelt", gw % "['S.X', '...']"))
    pruefe("gitterwelt: S als Feld ist ein Schemafehler", p("gitterwelt",
           "{karte: ['S.G'], felder: [{zeichen: 'S', belohnung: 1}]}") != [])
    pruefe("gitterwelt: genau an den Grenzen (8 x 10) geht",
           p("gitterwelt", gw % json.dumps(["S........G"] + [".........."] * 7)) == [])
    pruefe("gitterwelt: eine Zeile mehr nicht",
           p("gitterwelt", gw % json.dumps(["S........G"] + [".........."] * 8)) != [])
    pruefe("gitterwelt: ein Beleg auf eine Wand",
           p("gitterwelt", "{karte: ['S#G'], felder: [{zeichen: 'G', belohnung: 1}], belege: [{zeile: 1, spalte: 2, wert: 0}]}")
           == ["Beleg 1: Zeile 1, Spalte 2 ist eine Wand oder ein Endfeld - es hat keinen Wert"])
    pruefe("gitterwelt: ein eingeschlossener Start laeuft im Kreis - das sagt der Beleg",
           "läuft im Kreis" in str(p("gitterwelt", "{karte: ['S#G'], felder: [{zeichen: 'G', belohnung: 1}],"
                                                    " belege: [{endetIn: 'G'}]}")))
    # Das Labyrinth aus dem gamma-Labor des RL-Vortrags (4HIF): dort steht
    # im Kopf „γ = 0,9: Start γ^7 ≈ 0,48“ und „γ = 1: Überall 1,00“
    rl = ("{karte: ['S..#.', '.#...', '.#.#.', '...#.', '#...G'], felder: [{zeichen: 'G', belohnung: 1}],"
          " belege: [{zeile: 1, spalte: 1, wert: 0.48}, {zeile: 1, spalte: 1, wert: 1, gamma: 1},"
          " {zeile: 5, spalte: 2, wert: 1, gamma: 1}, {endetIn: 'G'}]}")
    pruefe("das Labyrinth des gamma-Labors: dieselben Zahlen wie dort gemessen", p("gitterwelt", rl) == [],
           p("gitterwelt", rl))
    pruefe("gitterwelt: γ = 1 mit Belohnung ohne Ende wird nie stabil - Beleg sagt das, statt zu rechnen",
           p("gitterwelt", "{karte: ['S.G'], felder: [{zeichen: 'G', belohnung: 1, ende: false}], gamma: 1,"
                           " belege: [{zeile: 1, spalte: 1, wert: 5}]}") ==
           ["Beleg 1: bei γ = 1,00 werden die Werte nicht stabil - nichts nachzurechnen"])
    pruefe("netz: Eingaben passen nicht zur ersten Schicht",
           p("netz", "{schichten: [2, 1], eingabe: [1]}") == ["eingabe hat 1 Zahlen, die erste Schicht 2 Neuronen"])
    pruefe("netz: Gewichte in falscher Form",
           p("netz", "{schichten: [2, 1], eingabe: [1, 1], gewichte: [[[1]]]}") ==
           ["gewichte[0][0] braucht 2 Zahlen (Neuronen der Schicht 1)"])
    pruefe("netz: ziel und bias in falscher Laenge",
           p("netz", "{schichten: [2, 1], eingabe: [1, 1], ziel: [1, 2], bias: [[0, 0]]}") ==
           ["bias[0] braucht 1 Zahlen", "ziel braucht 1 Zahlen (eine je Ausgabe)"])
    pruefe("netz: 5 Neuronen gehen, 6 nicht",
           p("netz", "{schichten: [5, 1], eingabe: [1, 1, 1, 1, 1]}") == [] and
           p("netz", "{schichten: [6, 1], eingabe: [1, 1, 1, 1, 1, 1]}") != [])
    klein = b.js("(function(){var d=document.createElement('div'); document.querySelectorAll('.folie')[3].appendChild(d);"
                 " d.innerHTML=BAUTEIL.netz({schichten:[1,1], eingabe:[1], gewichte:[[[0.98]]], ziel:[1], regler:false});"
                 " BAUTEIL.schritt(d, 2); var t=d.querySelector('[data-bt-teil=ausgabe]').textContent; d.remove(); return t;})()")
    pruefe("netz: ein kleiner Fehler steht nicht als 0,00 da", "Fehler 0,00040" in klein, klein)
    pruefe("netz: ein Beleg auf eine Ausgabe, die es nicht gibt",
           p("netz", "{schichten: [1, 1], eingabe: [1], belege: [{ausgabe: 2, wert: 1}]}") ==
           ["Beleg 1: Ausgabe 2 gibt es nicht"])

    print("")
    print("== gitterwelt: Runden, Ergebnis, Regler, Feld anklicken")
    w1 = "document.querySelectorAll('.folie')[0]"
    wert = lambda r, c: b.js(w1 + ".querySelector('[data-bt-teil=f%d_%d] [data-bt-wert]').textContent" % (r, c))
    text = lambda f: b.js("document.querySelectorAll('.folie')[%d].querySelector('[data-bt-teil=text]').textContent" % f)
    laden(b, url(seite, "", "#1.0"))
    pruefe("Schritt 0: noch keine Werte", wert(2, 0) == "" and wert(1, 0) == "", (wert(2, 0), wert(1, 0)))
    laden(b, url(seite, "", "#1.1"))
    pruefe("Runde 1: nur das Feld neben „klein“ hat einen Wert",
           (wert(1, 0), wert(2, 0), wert(3, 4)) == ("0,40", "0,00", "1,00"), (wert(1, 0), wert(2, 0), wert(3, 4)))
    frisch = stand(b, 1)
    gehe(b, 1, 4)
    gehe(b, 1, 1)
    pruefe("Runde 1 nach vor und zurueck wie frisch", stand(b, 1) == frisch)
    laden(b, url(seite, "", "#1.7"))
    pruefe("Ergebnis: Start hat 0,9^5 = 0,59, der Weg fuehrt zur grossen Belohnung",
           wert(2, 0) == "0,59" and "„groß“ in 6 Schritten" in text(0), (wert(2, 0), text(0)))
    pruefe("... mit Pfeilen", b.js(w1 + ".querySelector('[data-bt-teil=f2_0] [data-bt-pfeil]').textContent") == "↓")
    vorher = b.js("location.hash")
    b.js("(function(){var r=" + w1 + ".querySelector('[data-bt-teil=regler]'); r.value='0.6';"
         " r.dispatchEvent(new Event('input', {bubbles: true}));})()")
    b.ruhe(0.2)
    pruefe("Regler auf γ = 0,6: der Weg fuehrt zur kleinen, 0,6 · 0,4 = 0,24",
           wert(2, 0) == "0,24" and "„klein“ in 2 Schritten" in text(0), (wert(2, 0), text(0)))
    x, y = mitte(b, w1 + ".querySelector('[data-bt-teil=f2_0]')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("Start angeklickt: vier Q-Werte und die Rechnung des besten Schritts",
           "↑ 0,24" in text(0) and "bester Schritt ↑: 0,00 + 0,60 · 0,40 = 0,24" in text(0), text(0))
    pruefe("... und blaettert nicht weiter", b.js("location.hash") == vorher, b.js("location.hash"))

    print("")
    print("== netz: Schicht fuer Schicht, Neuron anklicken, Aktivierung")
    w2 = "document.querySelectorAll('.folie')[1]"
    nwert = lambda k, m: b.js(w2 + ".querySelector('[data-bt-teil=n%d_%d] [data-bt-wert]').textContent" % (k, m))
    ausgabe = lambda: b.js(w2 + ".querySelector('[data-bt-teil=ausgabe]').textContent")
    laden(b, url(seite, "", "#2.0"))
    pruefe("Schritt 0: nur die Eingaben", (nwert(0, 0), nwert(1, 0), nwert(2, 0)) == ("1,00", "", ""))
    laden(b, url(seite, "", "#2.1"))
    pruefe("Schritt 1: die verdeckte Schicht, ReLU schneidet −0,30 ab",
           [nwert(1, j) for j in range(3)] == ["0,60", "0,00", "0,55"] and nwert(2, 0) == "",
           [nwert(1, j) for j in range(3)])
    laden(b, url(seite, "", "#2.3"))
    pruefe("Schritt 3: Ausgabe 0,98 und der Fehler gegen das Ziel",
           "ŷ = 0,98" in ausgabe() and "Fehler 0,27" in ausgabe() and "(0,98 − 1,50)²" in text(1), (ausgabe(), text(1)))
    x, y = mitte(b, w2 + ".querySelector('[data-bt-teil=n1_1]')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("Neuron angeklickt: seine Summe und die Aktivierung",
           "z = −0,60 · 1,00 + 0,40 · 0,50 + 0,10 = −0,30" in text(1) and "ReLU(−0,30) = 0,00" in text(1), text(1))
    b.js("(function(){var s=" + w2 + ".querySelector('[data-bt-teil=aktivierung]'); s.value='tanh';"
         " s.dispatchEvent(new Event('change', {bubbles: true}));})()")
    b.ruhe(0.2)
    pruefe("auf tanh umgestellt: das mittlere Neuron rechnet mit, Ausgabe 1,09",
           nwert(1, 1) == "−0,29" and "ŷ = 1,09" in ausgabe(), (nwert(1, 1), ausgabe()))
    b.js("(function(){var r=" + w2 + ".querySelector('[data-bt-teil=eingabe0]'); r.value='-1';"
         " r.dispatchEvent(new Event('input', {bubbles: true}));})()")
    b.ruhe(0.2)
    pruefe("Eingabe x1 auf −1 gezogen: neu gerechnet", nwert(0, 0) == "−1,00", nwert(0, 0))
    gehe(b, 1, 0)
    gehe(b, 2, 1)
    pruefe("neu aufgeschlagen: der Stand der Folie, keine Wahl",
           nwert(0, 0) == "1,00" and nwert(1, 1) == "0,00" and nwert(2, 0) == "", (nwert(0, 0), nwert(1, 1)))
    pruefe("keine Ausnahme", not b.ausnahmen, b.ausnahmen)


LERNEN2_FOLIEN = r"""(function () {
  var folien = [];
  function bsp(name) { return new Function('return ' + BAUTEIL.beispiel(name))(); }
  folien.push(bsp('qlernen'));
  folien.push(bsp('backprop'));
  // 3: qlernen mit falschem Ausgang, 4: backprop mit falschem Fehler
  folien.push({ titel: 'QL-Beleg', inhalt: function () { return BAUTEIL.qlernen({ karte: ['S.G'],
    felder: [{ zeichen: 'G', belohnung: 1 }], zeigen: [1], belege: [{ endetIn: 'G' }] }); },
    start: BAUTEIL.start, schritt: BAUTEIL.schritt });
  folien.push({ titel: 'BP-Beleg', inhalt: function () { return BAUTEIL.backprop({ schichten: [1, 1],
    daten: [{ eingabe: [1], ziel: [1] }], gewichte: [[[1]]], ausgabeAktivierung: 'linear', belege: [{ fehler: 0.5 }] }); },
    start: BAUTEIL.start, schritt: BAUTEIL.schritt });
  window.FOLIEN = folien;
})();
"""


def lernen2(b, tmp):
    print("")
    print("== qlernen und backprop (29. November 2026)")
    ort = os.path.join(tmp, "lernen2")
    os.makedirs(ort)
    seite = testvortrag(ort, LERNEN2_FOLIEN)
    laden(b, url(seite, "?pruefen", "#1"))
    b.warte("document.getElementById('pruefbefund')", 10)
    b.ruhe(0.4)
    meldungen = [z for z in prueffehler(b).splitlines() if z.strip()]
    pruefe("die Beispiele gehen durch, nur die zwei falschen Belege melden sich",
           len(meldungen) == 2 and "qlernen" in meldungen[0] and "backprop" in meldungen[1], meldungen)
    pruefe("qlernen: nach einer Episode ist der Weg noch nicht gelernt",
           "gelernt nirgends (noch alles 0)" in "".join(meldungen[:1]), meldungen[:1])
    pruefe("backprop: der falsche Fehler wird nachgerechnet", "erwartet 0,500, gerechnet 0" in "".join(meldungen[1:]),
           meldungen[1:])
    bf = json.loads(b.js("document.getElementById('pruefbefund').textContent"))
    pruefe("Schritte: 4 Staende; 2 vor + Fehler + 2 rueck + neu + Epochen", [bf[0]["schritte"], bf[1]["schritte"]] == [4, 7],
           bf[:2])
    pruefe("beide passen auf die Buehne und ragen nirgends hinein",
           all(x["ueberstand"] == 0 and x["ueberKopf"] == 0 and x["ueberFuss"] == 0 for x in bf[:2]), bf[:2])
    pruefe("kein Bauteil vergibt eine id",
           b.js("document.querySelectorAll('.bauteil-qlernen [id], .bauteil-backprop [id]').length") == 0)

    def p(name, o):
        return b.js("BAUTEIL.pruefen(%s, %s)" % (json.dumps(name), o))
    pruefe("qlernen: dieselbe Kartenpruefung wie gitterwelt",
           p("qlernen", "{karte: ['S.X'], felder: [{zeichen: 'G', belohnung: 1}]}") ==
           ["„X“ steht in der Karte, aber nicht in felder", "Feld „G“ kommt in der Karte nicht vor"])
    pruefe("qlernen: zeigen muss aufsteigen",
           p("qlernen", "{karte: ['S.G'], felder: [{zeichen: 'G', belohnung: 1}], zeigen: [5, 5]}") ==
           ["zeigen muss aufsteigen: 5, 5"])
    pruefe("qlernen: 2000 Episoden gehen, 2001 nicht",
           p("qlernen", "{karte: ['S.G'], felder: [{zeichen: 'G', belohnung: 1}], zeigen: [2000]}") == [] and
           p("qlernen", "{karte: ['S.G'], felder: [{zeichen: 'G', belohnung: 1}], zeigen: [2001]}") != [])
    pruefe("qlernen: dieselbe Saat, zweimal gezeichnet, ist derselbe Lauf",
           b.js("(function(){var o={karte:['S...','.#.F','...G'],felder:[{zeichen:'G',belohnung:1},{zeichen:'F',belohnung:-1}],"
                "zeigen:[30],saat:7,regler:false}; var f=document.querySelectorAll('.folie')[2];"
                " var a=document.createElement('div'), c=document.createElement('div'); f.appendChild(a); f.appendChild(c);"
                " a.innerHTML=BAUTEIL.qlernen(o); c.innerHTML=BAUTEIL.qlernen(JSON.parse(JSON.stringify(o)));"
                " BAUTEIL.schritt(a,1); BAUTEIL.schritt(c,1);"
                " var x=a.querySelector('svg').innerHTML===c.querySelector('svg').innerHTML; a.remove(); c.remove(); return x;})()"))
    pruefe("backprop: Paare passen nicht zu den Schichten",
           p("backprop", "{schichten: [2, 1], daten: [{eingabe: [1], ziel: [1, 2]}]}") ==
           ["daten[0].eingabe hat 1 Zahlen, die erste Schicht 2 Neuronen",
            "daten[0].ziel hat 2 Zahlen, die Ausgabe 1 Neuronen"],
           p("backprop", "{schichten: [2, 1], daten: [{eingabe: [1], ziel: [1, 2]}]}"))
    pruefe("backprop: Gewichte in falscher Form wie bei netz",
           p("backprop", "{schichten: [2, 1], daten: [{eingabe: [1, 1], ziel: [1]}], gewichte: [[[1]]]}") ==
           ["gewichte[0][0] braucht 2 Zahlen (Neuronen der Schicht 1)"])
    pruefe("backprop: 4 Neuronen gehen, 5 nicht",
           p("backprop", "{schichten: [4, 1], daten: [{eingabe: [1, 1, 1, 1], ziel: [1]}]}") == [] and
           p("backprop", "{schichten: [5, 1], daten: [{eingabe: [1, 1, 1, 1, 1], ziel: [1]}]}") != [])
    pruefe("backprop: ein Gewicht, das es nicht gibt",
           p("backprop", "{schichten: [1, 1], daten: [{eingabe: [1], ziel: [1]}], belege: [{gewicht: [1, 0, 0], wert: 1}]}") ==
           ["Beleg 1: das Gewicht [1, 0, 0] gibt es nicht"])

    print("")
    print("== qlernen: Episoden, Saat, Feld anklicken, Regler")
    w1 = "document.querySelectorAll('.folie')[0]"
    text = lambda f: b.js("document.querySelectorAll('.folie')[%d].querySelector('[data-bt-teil=text]').textContent" % f)
    wert = lambda r, c: b.js(w1 + ".querySelector('[data-bt-teil=f%d_%d] [data-bt-wert]').textContent" % (r, c))
    laden(b, url(seite, "", "#1.0"))
    pruefe("Schritt 0: alles 0, keine Werte", wert(0, 0) == "" and "kennt die Welt nicht" in text(0), text(0))
    laden(b, url(seite, "", "#1.2"))
    frisch = stand(b, 1)
    pruefe("Schritt 2: nach 10 Episoden", "Nach 10 Episoden" in text(0), text(0))
    gehe(b, 1, 4)
    gehe(b, 1, 2)
    pruefe("nach vor und zurueck derselbe Stand (feste Saat)", stand(b, 1) == frisch)
    laden(b, url(seite, "", "#1.2"))
    pruefe("... auch nach neuem Laden", stand(b, 1) == frisch)
    laden(b, url(seite, "", "#1.4"))
    pruefe("Schritt 4: 200 Episoden, der gierige Weg fuehrt zum Ziel",
           "Nach 200 Episoden" in text(0) and "zu „Ziel“" in text(0), text(0))
    pruefe("... die Lernkurve ist gezeichnet",
           b.js(w1 + ".querySelector('[data-bt-teil=kurve]').getAttribute('points').split(' ').length") > 20)
    vorher = b.js("location.hash")
    x, y = mitte(b, w1 + ".querySelector('[data-bt-teil=plus10]')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("+10: 210 Episoden, und es blaettert nicht weiter",
           "Nach 210 Episoden" in text(0) and b.js("location.hash") == vorher, (text(0), b.js("location.hash")))
    x, y = mitte(b, w1 + ".querySelector('[data-bt-teil=f0_0]')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("Start angeklickt: vier Q-Werte, Besuche, die Regel", "-mal besucht" in text(0) and "Q ← Q + α" in text(0)
           and text(0).count("·") >= 4, text(0))
    b.js("(function(){var r=" + w1 + ".querySelector('[data-bt-teil=regler-eps]'); r.value='0';"
         " r.dispatchEvent(new Event('input', {bubbles: true}));})()")
    b.ruhe(0.3)
    pruefe("ε auf 0: neu gelernt, angezeigt", "ε = 0,00" in b.js(w1 + ".querySelector('[data-bt-teil=werte]').textContent"))
    gehe(b, 2, 0)
    gehe(b, 1, 2)
    pruefe("neu aufgeschlagen: der Stand der Folie", stand(b, 1) == frisch)

    print("")
    print("== backprop: vorwaerts, Fehler, rueckwaerts, neue Gewichte, Epochen")
    w2 = "document.querySelectorAll('.folie')[1]"
    nwert = lambda k, m: b.js(w2 + ".querySelector('[data-bt-teil=n%d_%d] [data-bt-wert]').textContent" % (k, m))
    delta = lambda k, m: b.js(w2 + ".querySelector('[data-bt-teil=n%d_%d] [data-bt-delta]').textContent" % (k, m))
    ausgabe = lambda: b.js(w2 + ".querySelector('[data-bt-teil=ausgabe]').textContent")
    laden(b, url(seite, "", "#2.0"))
    pruefe("Schritt 0: nur die Eingaben", (nwert(0, 0), nwert(1, 0), nwert(2, 0)) == ("0,050", "", ""),
           (nwert(0, 0), nwert(1, 0), nwert(2, 0)))
    laden(b, url(seite, "", "#2.1"))
    pruefe("Schritt 1: verdeckt 0,593 und 0,597", (nwert(1, 0), nwert(1, 1), nwert(2, 0)) == ("0,593", "0,597", ""),
           (nwert(1, 0), nwert(1, 1)))
    laden(b, url(seite, "", "#2.3"))
    pruefe("Schritt 3: Ausgaben 0,751 und 0,773, Fehler 0,298",
           (nwert(2, 0), nwert(2, 1)) == ("0,751", "0,773") and ausgabe() == "Fehler 0,298", (nwert(2, 0), ausgabe()))
    pruefe("... noch kein δ", delta(2, 0) == "" and delta(1, 0) == "")
    laden(b, url(seite, "", "#2.4"))
    pruefe("Schritt 4: δ an der Ausgabe", (delta(2, 0), delta(2, 1), delta(1, 0)) == ("δ 0,138", "δ −0,038", ""),
           (delta(2, 0), delta(2, 1), delta(1, 0)))
    laden(b, url(seite, "", "#2.5"))
    pruefe("Schritt 5: δ der verdeckten Schicht", delta(1, 0) == "δ 0,009", delta(1, 0))
    x, y = mitte(b, w2 + ".querySelector('[data-bt-teil=n1_0]')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("verdecktes Neuron angeklickt: δ aus den Gewichten dahinter",
           "Σ w · δ dahinter" in text(1) and "0,400 · 0,138 + 0,500 · −0,038" in text(1) and "= 0,009" in text(1), text(1))
    laden(b, url(seite, "", "#2.6"))
    x, y = mitte(b, w2 + ".querySelector('[data-bt-teil=n2_0] [data-bt-punkt]')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("Schritt 6, Ausgabe angeklickt: das neue Gewicht 0,359",
           "0,400 − 0,5 · 0,138 · 0,593 = 0,359" in text(1), text(1))
    laden(b, url(seite, "", "#2.7"))
    pruefe("Schritt 7: nach 1000 Epochen, Fehler kleiner, Kurve sichtbar",
           "Nach 1000 Epochen" in text(1) and "0,298 →" in text(1) and
           b.js(w2 + ".querySelector('[data-bt-teil=kurvenbild]').style.display") == "", text(1))
    x, y = mitte(b, w2 + ".querySelector('[data-bt-teil=plus100]')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("+100: 1100 Epochen", "Nach 1100 Epochen" in text(1), text(1))
    gehe(b, 1, 0)
    gehe(b, 2, 6)
    pruefe("Schritt 6 neu aufgeschlagen: neue Gewichte, keine Epochen",
           "Fehler 0,298 →" in text(1) and "Epochen" not in text(1), text(1))
    pruefe("keine Ausnahme", not b.ausnahmen, b.ausnahmen)


MC_FOLIEN = r"""(function () {
  var folien = [];
  function bsp(name) { return new Function('return ' + BAUTEIL.beispiel(name))(); }
  folien.push(bsp('bitfeld'));
  folien.push(bsp('pipeline'));
  folien.push(bsp('speicherkarte'));
  // 4: Pipeline mit einem Bus (Von Neumann), zwei Stufen wie der AVR
  folien.push({ titel: 'Ein Bus', inhalt: function () { return BAUTEIL.pipeline({
    stufen: [{ kurz: 'F', name: 'Fetch', bus: true }, { kurz: 'E', name: 'Execute', daten: true }],
    befehle: [{ name: 'ldi' }, { name: 'lds', speicher: true }, { name: 'add' }, { name: 'sts', speicher: true }, { name: 'inc' }],
    busse: 1, belege: [{ takte: 8 }, { takte: 6, busse: 2 }] }); },
    start: BAUTEIL.start, schritt: BAUTEIL.schritt });
  // 5: falsche Belege
  folien.push({ titel: 'Belege', inhalt: function () { return '<div class="spalten"><div>' +
    BAUTEIL.bitfeld({ muster: '1100 kkkk kkkk kkkk', felder: [{ zeichen: 'k', name: 'k', wert: -1, zweier: true }],
      belege: [{ hex: 'CFFE' }] }) + '</div><div>' +
    BAUTEIL.speicherkarte({ bereiche: [{ von: 0, bis: 31, name: 'Register' }, { von: 32, bis: 95, name: 'I/O' }],
      belege: [{ adresse: 40, bereich: 'Register' }] }) + '</div></div>'; },
    start: BAUTEIL.start, schritt: BAUTEIL.schritt });
  window.FOLIEN = folien;
})();
"""


def megacard(b, tmp):
    print("")
    print("== bitfeld, pipeline, speicherkarte (29. November 2026)")
    ort = os.path.join(tmp, "megacard")
    os.makedirs(ort)
    seite = testvortrag(ort, MC_FOLIEN)
    laden(b, url(seite, "?pruefen", "#1"))
    b.warte("document.getElementById('pruefbefund')", 10)
    b.ruhe(0.4)
    meldungen = [z for z in prueffehler(b).splitlines() if z.strip()]
    pruefe("die Beispiele und der Bus gehen durch, nur die zwei falschen Belege melden sich",
           len(meldungen) == 2 and "bitfeld" in meldungen[0] and "speicherkarte" in meldungen[1], meldungen)
    pruefe("bitfeld: das falsche Wort wird nachkodiert", "erwartet 0xCFFE, kodiert 0xCFFF" in "".join(meldungen[:1]), meldungen[:1])
    pruefe("speicherkarte: falscher Bereich", "liegt in „I/O“" in "".join(meldungen[1:]), meldungen[1:])
    bf = json.loads(b.js("document.getElementById('pruefbefund').textContent"))
    pruefe("Schritte: 2 Felder + Wort; 9 Takte; 3 Bereiche + Marke; 8 Takte mit Warten",
           [x["schritte"] for x in bf[:4]] == [3, 9, 4, 8], [x["schritte"] for x in bf[:4]])
    pruefe("alle passen auf die Buehne und ragen nirgends hinein",
           all(x["ueberstand"] == 0 and x["ueberKopf"] == 0 and x["ueberFuss"] == 0 for x in bf[:5]), bf[:5])
    pruefe("kein Bauteil vergibt eine id",
           b.js("document.querySelectorAll('.bauteil-bitfeld [id], .bauteil-pipeline [id], .bauteil-speicherkarte [id]').length") == 0)

    def p(name, o):
        return b.js("BAUTEIL.pruefen(%s, %s)" % (json.dumps(name), o))
    pruefe("bitfeld: die Befehle aus dem ISA-Vortrag (avr-gcc) kodieren richtig",
           p("bitfeld", "{muster: '1110 KKKK dddd KKKK', felder: [{zeichen: 'd', name: 'Rd', wert: 16, versatz: 16},"
                        " {zeichen: 'K', name: 'K', wert: 42}], belege: [{hex: 'E20A'}]}") == [] and
           p("bitfeld", "{muster: '1001 1010 AAAA Abbb', felder: [{zeichen: 'A', name: 'A', wert: 18},"
                        " {zeichen: 'b', name: 'b', wert: 3}], belege: [{hex: '9A93'}]}") == [] and
           p("bitfeld", "{muster: '1011 0AAd dddd AAAA', felder: [{zeichen: 'd', name: 'Rd', wert: 5},"
                        " {zeichen: 'A', name: 'A', wert: 22}], belege: [{hex: '0xB256'}]}") == [])
    pruefe("bitfeld: LDI mit R15 passt nicht (versatz 16)",
           p("bitfeld", "{muster: '1110 KKKK dddd KKKK', felder: [{zeichen: 'd', name: 'Rd', wert: 15, versatz: 16},"
                        " {zeichen: 'K', name: 'K', wert: 42}]}") == ["Rd = 15 passt nicht in 4 Bit (mit versatz 16): erlaubt 16 bis 31"])
    pruefe("bitfeld: Buchstabe ohne Feld, Feld ohne Buchstabe",
           p("bitfeld", "{muster: '0000 11rd dddd rrrr', felder: [{zeichen: 'd', name: 'Rd', wert: 1}, {zeichen: 'x', name: 'X', wert: 1}]}") ==
           ["Feld „x“ kommt im Muster nicht vor", "„r“ steht im Muster, aber nicht in felder"])
    pruefe("bitfeld: 32 Bit gehen, 33 nicht",
           p("bitfeld", "{muster: '%s', felder: [{zeichen: 'a', name: 'a', wert: 1}]}" % ("a" * 32)) == [] and
           p("bitfeld", "{muster: '%s', felder: [{zeichen: 'a', name: 'a', wert: 1}]}" % ("a" * 33)) != [])
    pruefe("bitfeld: Beleg mit fremdem Feld",
           p("bitfeld", "{muster: '00aa', felder: [{zeichen: 'a', name: 'a', wert: 1}], belege: [{werte: {z: 1}, hex: '1'}]}") ==
           ["Beleg 1: kein Feld „z“"])
    pruefe("pipeline: speicher ohne daten-Stufe",
           p("pipeline", "{stufen: [{kurz: 'F'}], befehle: [{name: 'a', speicher: true}]}") ==
           ["ein Befehl hat speicher, aber keine Stufe hat daten"])
    pruefe("pipeline: 10 Befehle gehen, 11 nicht",
           p("pipeline", "{befehle: 10}") == [] and p("pipeline", "{befehle: 11}") != [])
    pruefe("pipeline: ohne Pipeline 10 x 6 = 60 Takte gehen, die Grenze",
           p("pipeline", "{befehle: 10, pipeline: false, stufen: [{kurz: 'A'}, {kurz: 'B'}, {kurz: 'C'}, {kurz: 'D'}, {kurz: 'E'}, {kurz: 'G'}]}") == [])
    pruefe("speicherkarte: Ueberlappung, Name ausserhalb, adresse ausserhalb",
           p("speicherkarte", "{bereiche: [{von: 0, bis: 31, name: 'R'}, {von: 20, bis: 40, name: 'X'}]}") ==
           ["Bereich „X“ überlappt den davor oder steht nicht aufsteigend"] and
           p("speicherkarte", "{bereiche: [{von: 0, bis: 31, name: 'R'}], namen: [{adresse: 99, name: 'Q'}], adresse: 50}") ==
           ["adresse 50 liegt in keinem Bereich", "„Q“ (99) liegt in keinem Bereich"])
    pruefe("speicherkarte: zu wenige Hex-Stellen",
           p("speicherkarte", "{bereiche: [{von: 0, bis: 256, name: 'R'}], stellen: 2}") ==
           ["die Adressen brauchen mehr als 2 Hex-Stellen"])

    print("")
    print("== bitfeld: Felder, Wort, Regler, Bit anklicken")
    w1 = "document.querySelectorAll('.folie')[0]"
    text = lambda f: b.js("document.querySelectorAll('.folie')[%d].querySelector('[data-bt-teil=text]').textContent" % f)
    bit = lambda i: b.js(w1 + ".querySelector('[data-bt-teil=b%d] [data-bt-wert]').textContent" % i)
    wort = lambda: b.js(w1 + ".querySelector('[data-bt-teil=wort]').textContent")
    laden(b, url(seite, "", "#1.0"))
    pruefe("Schritt 0: feste Bits, Buchstaben fuer die Felder",
           [bit(i) for i in range(8)] == list("000011rd") and wort() == "", [bit(i) for i in range(8)])
    laden(b, url(seite, "", "#1.1"))
    pruefe("Schritt 1: Rd = 17 steht in den d-Bits, r noch Buchstabe",
           bit(7) == "1" and bit(8) == "0" and bit(11) == "1" and bit(6) == "r" and "Rd = 17" in text(0), text(0))
    frisch = stand(b, 1)
    gehe(b, 1, 3)
    gehe(b, 1, 1)
    pruefe("nach vor und zurueck wie frisch", stand(b, 1) == frisch)
    laden(b, url(seite, "", "#1.3"))
    pruefe("Schritt 3: das ganze Wort 0x0F12 und die Zeile", wort().startswith("0x0F12") and
           "0000 1111 0001 0010" in wort() and
           b.js(w1 + ".querySelector('[data-bt-teil=asm]').textContent") == "ADD R17, R18", wort())
    vorher = b.js("location.hash")
    x, y = mitte(b, w1 + ".querySelector('[data-bt-teil=b6] [data-bt-kasten]')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("Bit 9 angeklickt: gehoert zu Rr, das zerrissene Feld", "Bit 9 gehört zu Rr = 18" in text(0) and
           "5 Bit: 10010" in text(0) and b.js("location.hash") == vorher, text(0))
    b.js("(function(){var r=" + w1 + ".querySelector('[data-bt-teil=regler-d]'); r.value='0';"
         " r.dispatchEvent(new Event('input', {bubbles: true}));})()")
    b.ruhe(0.2)
    pruefe("Regler Rd auf 0: 0x0E02 (das hohe Bit von Rr bleibt), ADD R0, R18", wort().startswith("0x0E02") and
           b.js(w1 + ".querySelector('[data-bt-teil=asm]').textContent") == "ADD R0, R18", wort())

    print("")
    print("== pipeline: Takt fuer Takt, ohne Pipeline, ein Bus")
    w2 = "document.querySelectorAll('.folie')[1]"
    takte = lambda f: b.js("document.querySelectorAll('.folie')[%d].querySelector('[data-bt-teil=takte]').textContent" % f)
    kaesten = lambda f: b.js("document.querySelectorAll('.folie')[%d].querySelectorAll('[data-bt-teil=gitter] rect').length" % f)
    laden(b, url(seite, "", "#2.0"))
    pruefe("Schritt 0: leer, die Stufen genannt", kaesten(1) == 0 and "Fetch" in text(1), text(1))
    laden(b, url(seite, "", "#2.5"))
    pruefe("Takt 5: 1+2+3+4+5 = 15 Kaesten", kaesten(1) == 15 and takte(1) == "Takt 5", (kaesten(1), takte(1)))
    frisch = stand(b, 2)
    gehe(b, 2, 9)
    gehe(b, 2, 5)
    pruefe("nach vor und zurueck wie frisch", stand(b, 2) == frisch)
    laden(b, url(seite, "", "#2.9"))
    pruefe("Takt 9: fertig, k + n − 1 = 9, ohne 25", takte(1) == "9 Takte" and "5 + 5 − 1 = 9" in text(1) and
           "Ohne: n · k = 25" in text(1), text(1))
    x, y = mitte(b, w2 + ".querySelector('[data-bt-teil=modus]')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("auf ohne Pipeline geschaltet: 25 Takte, 25 Kaesten", takte(1) == "25 Takte" and kaesten(1) == 25,
           (takte(1), kaesten(1)))
    b.js("(function(){var r=" + w2 + ".querySelector('[data-bt-teil=regler]'); r.value='2';"
         " r.dispatchEvent(new Event('input', {bubbles: true}));})()")
    b.ruhe(0.2)
    pruefe("Regler n = 2: 10 Takte ohne Pipeline", takte(1) == "10 Takte", takte(1))
    laden(b, url(seite, "", "#4.8"))
    pruefe("ein Bus: 8 statt 6 Takte, 2 Takte Warten", takte(3) == "8 Takte" and "2 Takte Warten" in text(3), text(3))
    x, y = mitte(b, "document.querySelectorAll('.folie')[3].querySelector('[data-bt-teil=busse]')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("zwei Busse: 6 Takte, kein Warten", takte(3) == "6 Takte" and "Warten" not in text(3), text(3))

    print("")
    print("== speicherkarte: Bereiche, Marke, Regler, Bereich anklicken")
    w3 = "document.querySelectorAll('.folie')[2]"
    laden(b, url(seite, "", "#3.1"))
    pruefe("Schritt 1: der erste Bereich mit Groesse", "Register" in text(2) and "32 Adressen" in text(2) and
           b.js(w3 + ".querySelector('[data-bt-teil=marke]').style.display") == "none", text(2))
    laden(b, url(seite, "", "#3.4"))
    pruefe("Schritt 4: Marke auf PORTB, I/O-Adresse 0x18, 1 Takt",
           "0x0038" in text(2) and "I/O-Adresse 0x18" in text(2) and "PORTB" in text(2) and takte(2) == "1 Takt (IN/OUT)", text(2))
    x, y = mitte(b, w3 + ".querySelector('[data-bt-teil=bereich2] [data-bt-kasten]')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("SRAM angeklickt: Marke an seinem Anfang, 2 Takte", "0x0060" in text(2) and takte(2) == "2 Takte", text(2))
    x, y = mitte(b, w3 + ".querySelector('[data-bt-teil=minus]')")
    klick(b, x, y)
    b.ruhe(0.3)
    pruefe("−1: 0x005F ist SREG", "0x005F" in text(2) and "SREG" in text(2), text(2))
    pruefe("keine Ausnahme", not b.ausnahmen, b.ausnahmen)


def main():
    statisch()
    tmp = tempfile.mkdtemp(prefix="slidewright-bauteile-")
    try:
        with Browser(breite=1280, hoehe=720) as b:
            galerie(b)
            ueberlappung(b, tmp)
            klassen(b, tmp)
            lernen(b, tmp)
            lernen2(b, tmp)
            megacard(b, tmp)
            testfolien(b, tmp)
            export(b, tmp)
            export_je_bauteil(b, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if fehler == 0 else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
