"""pruefe_verlauf.py -- Prueft host/lokal/verlauf.py.

    python host/lokal/pruefe_verlauf.py

Reines Python in einem Wegwerfordner.
"""

import io
import os
import shutil
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verlauf as V                                          # noqa: E402

fehler = 0


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s%s" % (name, ("  -> " + str(zusatz)) if zusatz else ""))


def wirft(name, fn):
    try:
        fn()
    except Exception:
        pruefe(name, True)
        return
    pruefe(name, False, "es wurde nichts geworfen")


def setze(ordner, text):
    with io.open(os.path.join(ordner, "folien.js"), "w",
                 encoding="utf-8", newline="") as f:
        f.write(text)


def main():
    arbeit = tempfile.mkdtemp(prefix="slidewright-verlauf-")
    try:
        v = os.path.join(arbeit, "vortrag")
        os.makedirs(v)
        io.open(os.path.join(v, "index.html"), "w").write("<html></html>")

        print("== Nichts da")
        pruefe("ohne folien.js kein Schnappschuss",
               V.schnappschuss(v) is None)
        pruefe("leere Liste", V.liste(v) == [])

        print("")
        print("== Wegleggen")
        setze(v, "folien.push({ titel: 'eins' });\n")
        m1 = V.schnappschuss(v, "hand")
        pruefe("erster Schnappschuss entsteht", bool(m1), m1)
        pruefe("er taucht in der Liste auf", len(V.liste(v)) == 1, V.liste(v))
        pruefe("er traegt den Grund", V.liste(v)[0]["grund"] == "hand",
               V.liste(v)[0])
        pruefe("er traegt eine lesbare Zeit",
               len(V.liste(v)[0]["zeit"]) == 19, V.liste(v)[0]["zeit"])
        pruefe("sein Inhalt stimmt",
               V.lesen(v, m1) == "folien.push({ titel: 'eins' });\n")

        pruefe("derselbe Text wird nicht zweimal weggelegt",
               V.schnappschuss(v) is None)

        time.sleep(0.01)
        setze(v, "folien.push({ titel: 'zwei' });\n")
        m2 = V.schnappschuss(v, "ki")
        pruefe("geaenderter Text wird weggelegt", bool(m2))
        pruefe("jetzt sind es zwei", len(V.liste(v)) == 2)
        pruefe("der neueste steht vorn", V.liste(v)[0]["marke"] == m2,
               [e["marke"] for e in V.liste(v)])

        print("")
        print("== Unterschied")
        setze(v, "folien.push({ titel: 'drei' });\n")
        d = V.unterschied(v, m2)
        pruefe("Unterschied ist nicht leer", len(d) > 0)
        pruefe("die alte Zeile steht mit Minus da",
               any(z.startswith("-") and "zwei" in z for z in d), d)
        pruefe("die neue mit Plus",
               any(z.startswith("+") and "drei" in z for z in d), d)
        pruefe("gegen sich selbst gibt es keinen Unterschied",
               V.unterschied(v, V.schnappschuss(v, "hand")) == [])

        print("")
        print("== Erfundene Marken")
        for schlecht in ("../../geheim", "..", "", "beliebig", "20261106",
                         "20261106-143215-123/../x"):
            wirft("weist ab: " + repr(schlecht),
                  lambda s=schlecht: V.lesen(v, s))

        print("")
        print("== Aufraeumen")
        letztes = None
        for i in range(V.MAX + 6):
            letztes = "folien.push({ titel: 'n%d' });\n" % i
            setze(v, letztes)
            V.schnappschuss(v)
            time.sleep(0.002)
        pruefe("es bleiben hoechstens MAX",
               len(V.liste(v)) <= V.MAX, len(V.liste(v)))
        pruefe("und zwar die juengsten",
               V.lesen(v, V.liste(v)[0]["marke"]) == letztes,
               V.lesen(v, V.liste(v)[0]["marke"]))

        print("")
        print("== Wo es liegt")
        pruefe("unter .slidewright/verlauf",
               V.verzeichnis(v).endswith(os.path.join(".slidewright", "verlauf")),
               V.verzeichnis(v))
        pruefe("und nicht neben der folien.js",
               not any(n.endswith(".js") and n != "folien.js"
                       for n in os.listdir(v)), os.listdir(v))
    finally:
        shutil.rmtree(arbeit, ignore_errors=True)

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler
                          else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
