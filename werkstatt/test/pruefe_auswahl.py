"""pruefe_auswahl.py -- Element waehlen und Text aendern, durch die echte Oberflaeche.

    python werkstatt/test/pruefe_auswahl.py

Eine Wegwerfkopie mit einer eigens gebauten Folie: eine Tabelle, deren
Zeilen aus einem Array entstehen (der Fehler vom 23. November 2026 - es kam
nur ein Wort an), ein Text, der zweimal dasteht, ein berechneter Text, und
ein Absatz mit Apostroph und Entitaet. Gewaehlt wird in der Vorschau, geaendert
in den Feldern rechts, geprueft wird die Datei auf der Platte.

Kein Netz, kein Modell. Rueckgabewert 0, wenn alles besteht.
"""

import io
import os
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import pruefe_ki_oberflaeche as P                             # noqa: E402
from cdp import Browser                                       # noqa: E402

fehler = 0


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s  -> %s" % (name, str(zusatz)[:300]))


def gleich(name, ist, soll):
    pruefe(name, ist == soll, "%r statt %r" % (ist, soll))


FOLIEN = r"""(function () {
  'use strict';
  var folien = [];
  folien.push({
    titel: 'Tabelle',
    inhalt: function () {
      var zeilen = [
        ['Am Beamer', 'Pixelbilder', 'SVG, beliebig scharf'],
        ['Doppelt', 'Doppelt', 'Einzeln hier']
      ];
      return '<div class="vergleichstabelle">' + zeilen.map(function (z, i) {
        return '<div class="vzeile" data-ab="0" id="z' + i + '"><b>' + z[0] + '</b>' +
          '<span>' + z[1] + '</span><span>' + z[2] + '</span></div>';
      }).join('') + '</div>' +
        '<p id="rechnung" data-ab="0">Summe ' + (1 + 2) + ' Stück</p>' +
        '<p id="ganz">Hans\' Hut &amp; Mantel</p>';
    },
    notizen: 'Zum Pruefen.'
  });
  // Entfernen und Verschieben (28. November 2026): so, wie das Modell baut
  folien.push({
    titel: 'Struktur',
    lead: 'Ein Lead zum Leeren',
    inhalt: function () {
      return '<div class="spalten zwei"><div id="links">' +
        '<div class="merkzeile" id="m1">Eins</div>' +
        '<div class="merkzeile" id="m2">Zwei</div>' +
        '<div class="merkzeile" id="m3">Drei</div>' +
        '</div><div id="rechts">' +
        '<div class="merkzeile" id="r1">Rechts oben</div>' +
        ['Aus dem Code'].map(function (t) { return '<div class="merkzeile" id="gen">' + t + '</div>'; }).join('') +
        '</div></div>';
    },
    notizen: 'Zum Pruefen.'
  });
  window.FOLIEN = folien;
})();
"""


def waehlen(b, id_):
    """In der Vorschau auf ein Element klicken - im Wahlmodus."""
    b.js("document.getElementById('b-wahl').classList.contains('an') || "
         "document.body.classList.contains('wahlan') || "
         "document.getElementById('b-wahl').click()")
    b.ruhe(0.3)
    b.js_rahmen("document.getElementById('%s').dispatchEvent("
                "new MouseEvent('click', {bubbles: true, cancelable: true}))" % id_)
    b.ruhe(0.5)


def felder(b):
    return b.js("Array.prototype.map.call(document.querySelectorAll('#auswahlstuecke textarea'),"
                "function (f) { return [f.value, f.readOnly, "
                "(f.parentNode.querySelector('.warumgesperrt') || {}).textContent || '']; })")


def tippen(b, sel, wert):
    b.js("var f=document.querySelector(%r); f.focus(); f.value=%s;"
         "f.dispatchEvent(new Event('input', {bubbles: true}))" % (sel, json_text(wert)))


def json_text(s):
    import json
    return json.dumps(s)


def main():
    welt = P.Welt()
    with io.open(welt.quelle, "w", encoding="utf-8", newline="") as f:
        f.write(FOLIEN)
    dienst, adresse = P.dienst_starten(welt)
    try:
        with Browser() as b:
            b.oeffnen(adresse)
            b.warte("document.querySelectorAll('#folienliste li').length > 0", 60)   # erster Aufruf: auf dem Laeufer von GitHub einmal ueber 20 s
            b.warte_rahmen("document.getElementById('z0')", 20)
            b.ruhe(0.8)

            print("== Eine Tabellenzeile aus einem Array")
            waehlen(b, "z0")
            b.warte("document.querySelectorAll('#auswahlstuecke textarea').length > 0", 10)
            f = felder(b)
            gleich("ein Feld je Zelle, in Lesereihenfolge",
                   [x[0] for x in f], ["Am Beamer", "Pixelbilder", "SVG, beliebig scharf"])
            gleich("alle drei aenderbar", [x[1] for x in f], [False, False, False])
            # Sichtbar ist, was Platz einnimmt - hidden allein beweist nichts,
            # eine CSS-Regel mit display kann es ueberstimmen
            pruefe("der Text steht nicht noch einmal gesperrt darueber",
                   b.js("document.getElementById('auswahltext').offsetHeight === 0"))
            bild = os.path.join(tempfile.gettempdir(), "slidewright-auswahl-tabelle.png")
            b.bild(bild)
            print("     Bild: " + bild)
            pruefe("Beschriftung zaehlt mit",
                   b.js("document.querySelector('#auswahlstuecke label').textContent") == "Text 1 von 3")
            pruefe("'Text bearbeiten' an der Auswahl ist frei",
                   b.js("!document.getElementById('b-wahl-text').disabled"))

            vorher = welt.text()
            tippen(b, "#auswahlstueck-1", "Rastergrafik")
            b.ruhe(2)
            nachher = welt.text()
            gleich("nur diese Zelle ist geaendert",
                   nachher, vorher.replace("'Pixelbilder'", "'Rastergrafik'"))
            verlauf = os.path.join(welt.vortrag, ".slidewright", "verlauf")
            pruefe("vorher ein Schnappschuss",
                   os.path.isdir(verlauf) and len(os.listdir(verlauf)) >= 1)
            b.warte_rahmen("document.body.textContent.indexOf('Rastergrafik') >= 0", 10)
            pruefe("die Vorschau zeigt den neuen Text", True)
            pruefe("die Felder bleiben nach dem Neuladen stehen",
                   b.js("document.getElementById('auswahlstueck-1') && "
                        "document.getElementById('auswahlstueck-1').value") == "Rastergrafik")

            print("== Schnell von Feld zu Feld")
            vorher = welt.text()
            tippen(b, "#auswahlstueck-0", "Am Projektor")
            tippen(b, "#auswahlstueck-2", "SVG, immer scharf")
            b.ruhe(2.5)
            nachher = welt.text()
            gleich("beide Aenderungen sind geschrieben",
                   nachher, vorher.replace("'Am Beamer'", "'Am Projektor'")
                                  .replace("'SVG, beliebig scharf'", "'SVG, immer scharf'"))

            print("== Grenzen")
            vorher = welt.text()
            tippen(b, "#auswahlstueck-0", "   ")
            b.ruhe(1.5)
            gleich("leer wird nicht geschrieben", welt.text(), vorher)
            tippen(b, "#auswahlstueck-0", "Am Projektor")
            b.ruhe(1.2)
            tippen(b, "#auswahlstueck-0", "Zeile\nmit Umbruch")
            b.ruhe(1.5)
            pruefe("ein Zeilenumbruch sprengt die Zeichenkette nicht",
                   "'Zeile mit Umbruch'" in welt.text(), welt.text()[:400])
            tippen(b, "#auswahlstueck-0", "O'Brien \\ \"Zitat\"")
            b.ruhe(1.5)
            pruefe("Apostroph, Backslash und Anfuehrungszeichen werden maskiert",
                   "'O\\'Brien \\\\ \"Zitat\"'" in welt.text(), welt.text()[:500])
            b.warte_rahmen("document.body.textContent.indexOf('O\\'Brien') >= 0", 10)
            pruefe("... und die Folie laeuft weiter", True)

            print("== Was nicht eindeutig ist, steht gesperrt da")
            waehlen(b, "z1")
            b.warte("document.querySelectorAll('#auswahlstuecke textarea').length === 2", 10)
            f = felder(b)
            gleich("doppelter Text nur einmal, dazu die eindeutige Zelle",
                   [x[0] for x in f], ["Doppelt", "Einzeln hier"])
            gleich("Doppelt gesperrt, die andere frei", [x[1] for x in f], [True, False])
            pruefe("der Grund nennt die Anzahl", "2-mal" in f[0][2], f[0][2])

            waehlen(b, "rechnung")
            b.warte("document.querySelectorAll('#auswahlstuecke textarea').length === 1 && "
                    "document.querySelector('#auswahlstuecke textarea').value.indexOf('Summe') === 0", 10)
            f = felder(b)
            pruefe("ein berechneter Text: gesperrt mit Grund",
                   f[0][1] and "berechnet" in f[0][2], f)
            pruefe("'Text bearbeiten' ist dann aus",
                   b.js("document.getElementById('b-wahl-text').disabled"))
            pruefe("der Hinweis verweist auf die KI",
                   "KI" in b.js("document.getElementById('auswahlgrund').textContent"))

            print("== Ein Absatz, der als Ganzes im Quelltext steht")
            waehlen(b, "ganz")
            b.warte("!document.getElementById('auswahlfeld').hidden", 10)
            gleich("ein Feld mit dem ganzen Inhalt",
                   b.js("document.getElementById('auswahltextfeld').value"), "Hans' Hut &amp; Mantel")
            pruefe("keine Stueckfelder daneben",
                   b.js("document.getElementById('auswahlstuecke').offsetHeight === 0"))
            pruefe("und die Beschreibung nicht doppelt",
                   b.js("document.getElementById('auswahltext').offsetHeight === 0"))
            bild = os.path.join(tempfile.gettempdir(), "slidewright-auswahl.png")
            b.bild(bild)
            print("     Bild: " + bild)
            vorher = welt.text()
            tippen(b, "#auswahltextfeld", "Anns Hut &amp; <span class=\"gut\">Mantel</span>")
            b.ruhe(2)
            gleich("mit Auszeichnung geschrieben",
                   welt.text(), vorher.replace("Hans\\' Hut &amp; Mantel",
                                               "Anns Hut &amp; <span class=\"gut\">Mantel</span>"))

            print("== Entfernen und Verschieben (28. November 2026)")
            b.js("document.querySelectorAll('#folienliste li')[1].click()")
            b.warte_rahmen("document.getElementById('m1') && document.querySelector('.folie.aktiv #m1')", 20)
            b.ruhe(0.8)

            def zeilen():
                t = welt.text()
                return [z.strip() for z in t.split("\n") if "merkzeile" in z or "lead:" in z]

            def knopf(id_):
                return b.js("(function(){var k=document.getElementById('%s');"
                            "return [k.disabled, k.title, k.offsetHeight > 0];})()" % id_)

            waehlen(b, "m2")
            b.warte("!document.getElementById('wahlleiste').hidden", 10)
            pruefe("die Auswahlleiste hat nach vorn, nach hinten und Entfernen",
                   all(knopf(k)[2] for k in ("b-wahl-hoch", "b-wahl-runter", "b-wahl-weg")))
            b.bild(os.path.join(tempfile.gettempdir(), "slidewright-auswahl-struktur.png"))
            print("     Bild: " + os.path.join(tempfile.gettempdir(), "slidewright-auswahl-struktur.png"))
            pruefe("... und alle drei sind frei", not any(knopf(k)[0] for k in ("b-wahl-hoch", "b-wahl-runter", "b-wahl-weg")),
                   [knopf(k) for k in ("b-wahl-hoch", "b-wahl-runter", "b-wahl-weg")])
            vorher = welt.text()
            b.js("document.getElementById('b-wahl-hoch').click()")
            b.warte("!document.getElementById('speicherstand') || true", 2)
            b.ruhe(2)
            z = zeilen()
            pruefe("nach vorn: Zwei steht jetzt vor Eins, als eigene Zeile",
                   z.index("'<div class=\"merkzeile\" id=\"m2\">Zwei</div>' +") <
                   z.index("'<div class=\"merkzeile\" id=\"m1\">Eins</div>' +"), z)
            pruefe("... sonst Byte fuer Byte gleich (nur zwei Zeilen getauscht)",
                   sorted(vorher.split("\n")) == sorted(welt.text().split("\n")))
            b.warte_rahmen("document.querySelector('.folie.aktiv #m1')", 20)
            b.ruhe(1)

            waehlen(b, "gen")
            b.warte("!document.getElementById('wahlleiste').hidden", 10)
            weg = knopf("b-wahl-weg")
            pruefe("ein Element aus dem Code: Entfernen gesperrt, mit Grund", weg[0] and "Code" in weg[1], weg)

            waehlen(b, "m1")
            b.warte("!document.getElementById('wahlleiste').hidden", 10)
            vorher = welt.text()
            b.js("document.getElementById('b-wahl-weg').click()")
            b.ruhe(0.5)
            pruefe("der erste Klick fragt nur - und nennt woertlich, was wegfiele", welt.text() == vorher and
                   "Entfernen?" in b.js("document.getElementById('b-wahl-weg').textContent") and
                   "„Eins“" in b.js("document.getElementById('meldung').textContent"),
                   b.js("document.getElementById('meldung').textContent"))
            b.js("document.getElementById('b-wahl-weg').click()")
            b.ruhe(2)
            pruefe("der zweite entfernt die Zeile ganz", "id=\"m1\"" not in welt.text() and
                   len(welt.text().split("\n")) == len(vorher.split("\n")) - 1, zeilen())
            b.warte_rahmen("document.querySelector('.folie.aktiv #m2') && !document.querySelector('.folie.aktiv #m1')", 20)
            b.ruhe(1)

            # Ziehen mit echten Mausereignissen: Drei in die rechte Spalte, unter „Rechts oben“
            waehlen(b, "m3")
            b.warte("!document.getElementById('wahlleiste').hidden", 10)

            def mitte(id_, dy=0.5):
                r = b.js("document.getElementById('vorschau').getBoundingClientRect().toJSON()")
                i = b.js_rahmen("(function(){var r=document.querySelector('.folie.aktiv #%s').getBoundingClientRect();"
                                "return [r.left, r.top, r.width, r.height];})()" % id_)
                s_ = r["width"] / 1280
                return r["left"] + (i[0] + i[2] / 2) * s_, r["top"] + (i[1] + i[3] * dy) * s_

            vorher = welt.text()
            # Aus der Mitte heraus wird nicht gezogen - nur am Rand (28.11.)
            xm, ym = mitte("m3")
            x1, y1 = mitte("r1", 0.85)
            for art, x, y, knoepfe in (("mouseMoved", xm, ym, 0), ("mousePressed", xm, ym, 1)):
                b.ruf("Input.dispatchMouseEvent", type=art, x=x, y=y, button="left", buttons=knoepfe, clickCount=1)
            pruefe("in der Mitte: kein Griff, kein Verschiebe-Zeiger",
                   b.js_rahmen("!document.body.classList.contains('sw-rand')"))
            for k in range(1, 9):
                b.ruf("Input.dispatchMouseEvent", type="mouseMoved", x=xm + (x1 - xm) * k / 8,
                      y=ym + (y1 - ym) * k / 8, button="left", buttons=1)
                b.ruhe(0.05)
            b.ruf("Input.dispatchMouseEvent", type="mouseReleased", x=x1, y=y1, button="left", buttons=0, clickCount=1)
            b.ruhe(0.8)
            pruefe("... und aus der Mitte gezogen: keine Frage, nichts geschrieben",
                   (b.js("document.getElementById('ziehfrage').hidden"), welt.text() == vorher), (True, True))
            waehlen(b, "m3")
            b.warte("!document.getElementById('wahlleiste').hidden", 10)
            r_ = b.js("document.getElementById('vorschau').getBoundingClientRect().toJSON()")
            i_ = b.js_rahmen("(function(){var r=document.querySelector('.folie.aktiv #m3').getBoundingClientRect();"
                             "return [r.left, r.top, r.width, r.height];})()")
            s_ = r_["width"] / 1280
            x0 = r_["left"] + (i_[0] + i_[2] / 2) * s_          # Mitte der Oberkante, knapp darueber
            y0 = r_["top"] + i_[1] * s_ - 3
            b.ruf("Input.dispatchMouseEvent", type="mouseMoved", x=x0, y=y0, button="none", buttons=0)
            b.ruhe(0.3)
            pruefe("am Rand: er leuchtet, der Zeiger wird zum Verschiebe-Symbol",
                   b.js_rahmen("document.body.classList.contains('sw-rand') && "
                               "!!document.querySelector('.folie.aktiv #m3.sw-griff') && "
                               "getComputedStyle(document.querySelector('.folie.aktiv #m3')).cursor === 'move'"))
            for art, x, y, knoepfe in (("mouseMoved", x0, y0, 0), ("mousePressed", x0, y0, 1)):
                b.ruf("Input.dispatchMouseEvent", type=art, x=x, y=y, button="left", buttons=knoepfe, clickCount=1)
            for k in range(1, 9):
                b.ruf("Input.dispatchMouseEvent", type="mouseMoved", x=x0 + (x1 - x0) * k / 8,
                      y=y0 + (y1 - y0) * k / 8, button="left", buttons=1)
                b.ruhe(0.05)
            pruefe("beim Ziehen zeigt ein Strich, wo es landet",
                   b.js_rahmen("!!document.querySelector('.folie.aktiv #r1.sw-ziel-nach')"))
            b.ruf("Input.dispatchMouseEvent", type="mouseReleased", x=x1, y=y1, button="left", buttons=0, clickCount=1)
            b.warte("!document.getElementById('ziehfrage').hidden", 10)
            b.ruhe(1)
            pruefe("losgelassen: erst eine Frage im Werkstattfenster, noch nichts geschrieben",
                   welt.text() == vorher and "„Drei“ hinter „Rechts oben“" in b.js("document.getElementById('ziehtext').textContent"),
                   b.js("document.getElementById('ziehtext').textContent"))
            b.js("document.getElementById('b-zieh-ja').click()")
            b.ruhe(2.5)
            t = welt.text()
            pruefe("gezogen: Drei steht jetzt rechts, hinter „Rechts oben“",
                   t.index("id=\"r1\"") < t.index("id=\"m3\"") < t.index("['Aus dem Code']"), zeilen())
            pruefe("... und links nicht mehr", t.index("id=\"m3\"") > t.index("</div><div id=\"rechts\">"))
            b.warte_rahmen("document.querySelector('.folie.aktiv #m3')", 20)
            b.ruhe(1)

            # sicherheits-pruefer, 0.6.7, M2: Eine Folie schickt selbst „ziehen“
            vorher = welt.text()
            falsch = ("parent.postMessage({sw: 'ziehen', folie: 2, wo: 'davor',"
                      " von: {tag: 'div', text: 'Drei', index: 0, anzahl: 1},"
                      " nach: {tag: 'div', text: 'Zwei', index: 0, anzahl: 1}}, '*')")
            b.js("document.getElementById('b-wahl').classList.contains('an') && document.getElementById('b-wahl').click()")
            b.ruhe(0.3)
            b.js_rahmen(falsch)
            b.ruhe(1.5)
            pruefe("eine Folie schickt „ziehen“ ohne Wahlmodus: nichts, keine Frage",
                   welt.text() == vorher and b.js("document.getElementById('ziehfrage').hidden"))
            waehlen(b, "m2")
            b.warte("!document.getElementById('wahlleiste').hidden", 10)
            b.js_rahmen(falsch)
            b.ruhe(1.5)
            pruefe("... mit Wahlmodus: nur die Frage, geschrieben wird nichts",
                   welt.text() == vorher and not b.js("document.getElementById('ziehfrage').hidden"))
            b.js("document.getElementById('b-zieh-nein').click()")
            b.ruhe(1)
            pruefe("... Abbrechen: die Frage geht, die Datei bleibt",
                   welt.text() == vorher and b.js("document.getElementById('ziehfrage').hidden"))
            pruefe("ganz vorn: nach vorn gesperrt, mit Grund",
                   knopf("b-wahl-hoch")[0] and "Ende" in knopf("b-wahl-hoch")[1], knopf("b-wahl-hoch"))

            b.js_rahmen("document.querySelector('.folie.aktiv p.lead').id = 'derlead'")
            waehlen(b, "derlead")
            b.warte("!document.getElementById('wahlleiste').hidden", 10)
            pruefe("der Lead: entfernen geht (das Feld wird leer), verschieben nicht",
                   not knopf("b-wahl-weg")[0] and knopf("b-wahl-hoch")[0], (knopf("b-wahl-weg"), knopf("b-wahl-hoch")))
            b.js("document.getElementById('b-wahl-weg').click(); document.getElementById('b-wahl-weg').click()")
            b.ruhe(2)
            pruefe("... und der Lead ist leer", "lead: ''" in welt.text(), zeilen())

            b.ruhe(8.5)
            pruefe("ein Vortrag mit kern/ meldet nie 'ohne Fernsteuerung'",
                   "Fernsteuerung" not in b.js("document.getElementById('schrittanzeige').textContent") and
                   "kern/vortrag.js" not in b.js("document.getElementById('b-wahl').title"))
            gleich("keine Ausnahme in der Werkstatt", b.ausnahmen, [])
    finally:
        dienst.kill()
        welt.weg()

    ohne_fernsteuerung()

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler
                          else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0



# Ein Vortrag mit eigener, aelterer Ablaufsteuerung (wie der RL-Vortrag der
# 4HIF, 30. November 2026): Er spricht kein postMessage. Vorher passierte
# beim Klicken auf "Element waehlen" einfach nichts.
EIGENE_SEITE = """<!doctype html><html lang="de"><head><meta charset="utf-8"></head>
<body><div id="buehne"></div>
<script src="folien.js"></script><script src="bilder.js"></script></body></html>
"""
EIGENE_ABLAUF = """(function () {
  var b = document.getElementById('buehne');
  window.FOLIEN.forEach(function (f) {
    var s = document.createElement('section');
    s.innerHTML = '<h1 id="eigentitel">' + f.titel + '</h1>';
    b.appendChild(s);
  });
})();
"""


def ohne_fernsteuerung():
    print("== Vortrag ohne kern/vortrag.js")
    welt = P.Welt()
    for name, text in (("index.html", EIGENE_SEITE), ("bilder.js", EIGENE_ABLAUF), ("folien.js", FOLIEN)):
        with io.open(os.path.join(welt.vortrag, name), "w", encoding="utf-8", newline="") as f:
            f.write(text)
    dienst, adresse = P.dienst_starten(welt)
    try:
        with Browser() as b:
            b.oeffnen(adresse)
            b.warte("document.querySelectorAll('#folienliste li').length > 0", 60)   # erster Aufruf: auf dem Laeufer von GitHub einmal ueber 20 s
            b.warte_rahmen("document.getElementById('eigentitel')", 20)
            b.warte("/ohne Fernsteuerung/.test(document.getElementById('schrittanzeige').textContent)", 15)
            pruefe("die Meldung sagt, warum", "kern/vortrag.js" in b.js("document.getElementById('meldung').textContent"))
            pruefe("der Knopf sagt es im Tooltip", "kern/vortrag.js" in b.js("document.getElementById('b-wahl').title"))
            b.js("document.getElementById('meldung').className = ''; document.getElementById('b-wahl').click()")
            pruefe("Element waehlen schaltet nicht ins Leere",
                   not b.js("document.getElementById('b-wahl').classList.contains('an')"))
            pruefe("... und sagt es noch einmal",
                   "kern/vortrag.js" in b.js("document.getElementById('meldung').textContent"))
            gleich("keine Ausnahme in der Werkstatt", b.ausnahmen, [])
    finally:
        dienst.kill()
        welt.weg()
    # Gegenprobe: ein Vortrag mit kern/vortrag.js meldet es nie (der Lauf
    # oben in main() hat 'Element waehlen' benutzt; hier nur die Anzeige)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
