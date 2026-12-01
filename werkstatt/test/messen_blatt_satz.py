"""messen_blatt_satz.py -- Vorhandene Arbeitsblaetter neu setzen und zaehlen.

    python werkstatt/test/messen_blatt_satz.py <blatt.js> [<blatt.js> ...]

Ohne Modell, ohne Netz: Setzt jedes Blatt mit dem kern/ der Werkstatt
(Loesungsfassung) und gibt den Befund aus - Seiten, Fuellung je Seite,
Schrift unter 7 pt, Ueberlauf, und je Abbildung, ob sie an der Hoehen- oder
an der Breitengrenze haengt. Fuer Schritt 3 der Messreihe (1. Dezember
2026): vorher/nachher am selben Material, deterministisch.
"""

import json
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))
sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
from cdp import Browser                                      # noqa: E402
import ablage as A                                           # noqa: E402

SEITE = """<!doctype html><html lang="de"><head><meta charset="utf-8">
<link rel="stylesheet" href="%(k)s/arbeitsblatt.css"></head><body><main id="blatt"></main>
<script src="%(k)s/helfer.js"></script><script src="%(k)s/bauteile.js"></script>
<script src="%(k)s/arbeitsblatt.js"></script></body></html>"""

MESSEN = r"""(function () {
  var w = document.getElementById('blatt');
  var b = BLATT.rendern(w, %s, { loesung: true });
  var abb = Array.prototype.map.call(w.querySelectorAll('.bl-abbildung'), function (a) {
    var svg = a.querySelector('svg'); if (!svg) return null;
    var r = svg.getBoundingClientRect(), klein = Infinity;
    Array.prototype.forEach.call(a.querySelectorAll('svg text'), function (t) {
      var q = t.getBoundingClientRect(); if (q.height > 0 && (t.textContent || '').trim()) klein = Math.min(klein, q.height); });
    return { pt: Math.round(klein / 1.25 * 0.75 * 10) / 10, breite: Math.round(r.width), platz: a.clientWidth,
             hoehe_mm: Math.round(r.height / 3.78) };
  });
  return JSON.stringify({ seiten: b.seiten, fuellung: b.fuellung, schriftKlein: b.schriftKlein,
                          ueberlauf: b.ueberlauf, fehler: b.fehler, abbildungen: abb });
})()"""


def main():
    dateien = sys.argv[1:]
    if not dateien:
        print(__doc__)
        return 1
    seite = os.path.join(WURZEL, "werkstatt", "test", "_satz.html")
    with open(seite, "w", encoding="utf-8") as f:
        f.write(SEITE % {"k": "../../kern"})
    try:
        with Browser(breite=900, hoehe=1200) as b:
            b.oeffnen("file:///" + seite.replace("\\", "/"))
            b.ruhe(1)
            for d in dateien:
                obj = A.blatt_text_pruefen(open(d, encoding="utf-8").read())
                erg = json.loads(b.js(MESSEN % json.dumps(obj, ensure_ascii=False)))
                print(os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(d)))) or d)
                print("   " + json.dumps(erg, ensure_ascii=False))
    finally:
        os.remove(seite)
    return 0


if __name__ == "__main__":
    sys.exit(main())
