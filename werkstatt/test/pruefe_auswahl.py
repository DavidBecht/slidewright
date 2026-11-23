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
            b.warte("document.querySelectorAll('#folienliste li').length > 0", 20)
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

            gleich("keine Ausnahme in der Werkstatt", b.ausnahmen, [])
    finally:
        dienst.kill()
        welt.weg()

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler
                          else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
