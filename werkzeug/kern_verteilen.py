"""kern_verteilen.py -- kern/ in Vortraege kopieren, die eine eigene Kopie haben.

    python werkzeug/kern_verteilen.py <ziel> [<ziel> …]
    python werkzeug/kern_verteilen.py --pruefen <ziel> …

Manche Vortraege liegen ausserhalb dieses Projekts und tragen ihre eigene
Kopie der Engine - der ISA-Vortrag zum Beispiel in einem Ordner
`gemeinsam` neben sich. Das ist in Ordnung: So bleibt ein Vortrag fuer
sich lauffaehig, auch ohne Slidewright daneben.

Nur veraltet so eine Kopie, und zwar unbemerkt. Ein neuer Befehl in der
Fernsteuerung fehlt dann einfach, und in der Werkstatt steht an der
Stelle nichts statt einer Fehlermeldung. Dieses Skript zieht die Kopien
nach und sagt, welche abgewichen waren.

`--pruefen` schreibt nichts und meldet nur, was abweicht - fuer den
Prueflauf vor einem Release.
"""

import argparse
import filecmp
import os
import shutil
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
KERN = os.path.join(WURZEL, "kern")
DATEIEN = ("stil.css", "vortrag.js", "helfer.js", "bauteile.js")


def main():
    p = argparse.ArgumentParser(description="kern/ in Kopien nachziehen.")
    p.add_argument("ziele", nargs="+",
                   help="Ordner mit einer Kopie (z.B. …/vortraege/gemeinsam)")
    p.add_argument("--pruefen", action="store_true",
                   help="nichts schreiben, nur Abweichungen melden")
    a = p.parse_args()

    abweichend = 0
    for ziel in a.ziele:
        if not os.path.isdir(ziel):
            print("[kern] gibt es nicht: " + ziel)
            abweichend += 1
            continue
        for name in DATEIEN:
            quelle = os.path.join(KERN, name)
            kopie = os.path.join(ziel, name)
            if os.path.isfile(kopie) and filecmp.cmp(quelle, kopie, shallow=False):
                continue
            abweichend += 1
            if a.pruefen:
                print("[kern] weicht ab: " + kopie)
            else:
                shutil.copy2(quelle, kopie)
                print("[kern] nachgezogen: " + kopie)

    if not abweichend:
        print("[kern] alle Kopien sind auf dem Stand von kern/.")
    elif a.pruefen:
        print("[kern] %d Datei(en) weichen ab. Ohne --pruefen werden sie "
              "nachgezogen." % abweichend)
    return 1 if (a.pruefen and abweichend) else 0


if __name__ == "__main__":
    sys.exit(main())
