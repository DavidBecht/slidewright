"""verlauf.py -- Schnappschuesse der folien.js, damit nichts verloren geht.

Harte Regel 7: Jede Aenderung ist umkehrbar. In VS Code besorgt das Strg+Z;
im eigenen Fenster gibt es das nicht, und sobald ein Modell schreibt,
braucht es ohnehin mehr als ein Rueckgaengig - naemlich die Frage "was hat
es eigentlich geaendert".

Beides steht hier: **vor** jedem Schreiben wird der alte Stand weggelegt,
und zu jedem weggelegten Stand laesst sich der Unterschied zum jetzigen
anzeigen.

Geschnappschusst wird bei *jedem* Schreiben, nicht nur bei denen eines
Modells. Das kostet nichts und gibt dem lokalen Gehaeuse ein Rueckgaengig,
das es nie hatte.

Zurueckgenommen wird nicht hier: Ein Schnappschuss liefert nur seinen Text,
geschrieben wird er ueber denselben Weg wie alles andere - mit
Klammerpruefung und Nebendatei. Es gibt genau einen Schreibweg.
"""

import difflib
import io
import os
import re
import time

import ablage as A

ORDNER = os.path.join(".slidewright", "verlauf")
MAX = 40
MARKE = re.compile(r"^\d{8}-\d{6}-\d{3}(-[a-z]+)?$")


def verzeichnis(vortragsordner):
    return os.path.join(vortragsordner, ORDNER)


def _pfad(vortragsordner, marke):
    """Pfad zu einem Schnappschuss. Wirft bei einer erfundenen Marke.

    Die Marke kommt aus dem Browser. Sie wird deshalb gegen ein Muster
    geprueft und nicht nur auf ".." - was nicht genau so aussieht, wie wir
    es selbst erzeugen, gibt es nicht.
    """
    if not MARKE.match(marke or ""):
        raise ValueError("Unzulaessige Marke.")
    return os.path.join(verzeichnis(vortragsordner), marke + ".js")


def jetzige(vortragsordner):
    """Der aktuelle Inhalt der folien.js, oder ''."""
    try:
        with io.open(os.path.join(vortragsordner, "folien.js"),
                     encoding="utf-8", newline="") as f:
            return f.read()
    except OSError:
        return ""


def liste(vortragsordner):
    """Alle Schnappschuesse, neueste zuerst."""
    ordner = verzeichnis(vortragsordner)
    aus = []
    try:
        namen = os.listdir(ordner)
    except OSError:
        return aus
    for name in namen:
        # Daneben die Staende von kern/ (7c): <marke>-kern.json, zurueck
        # ueber ablage.kern_zurueck, nicht ueber folien.js
        if name.endswith("-kern.json"):
            marke, art = name[:-5], "kern"
        elif name.endswith("-css.css"):
            # Stand von eigen.css vor einem Anhang (28.11., sicherheits-pruefer M2)
            marke, art = name[:-4], "css"
        elif name.endswith("-thema.css"):
            # Stand der Gestaltungsvorlage (thema.css) vor einer Aenderung
            marke, art = name[:-4], "thema"
        elif name.endswith("-blatt.txt"):
            # Stand von blatt.js vor einer Aenderung (sicherheits-pruefer 0.8.0, N3)
            marke, art = name[:-4], "blatt"
        elif name.endswith(".js"):
            marke, art = name[:-3], "folien"
        else:
            continue
        if not MARKE.match(marke):
            continue
        voll = os.path.join(ordner, name)
        try:
            groesse = os.path.getsize(voll)
        except OSError:
            continue
        teile = marke.split("-")
        aus.append({
            "marke": marke,
            "zeit": "%s-%s-%s %s:%s:%s" % (
                teile[0][0:4], teile[0][4:6], teile[0][6:8],
                teile[1][0:2], teile[1][2:4], teile[1][4:6]),
            "grund": teile[3] if len(teile) > 3 else "",
            "bytes": groesse,
            "art": art,
            "datei": name,
        })
    aus.sort(key=lambda e: e["marke"], reverse=True)
    return aus


def schnappschuss(vortragsordner, grund="hand"):
    """Legt den jetzigen Stand weg. Liefert die Marke oder None.

    None heisst: Es gab nichts wegzulegen, oder der neueste Schnappschuss
    ist schon derselbe Text. Zweimal dasselbe aufzuheben macht die Liste
    unlesbar und hilft niemandem.
    """
    text = jetzige(vortragsordner)
    if not text:
        return None

    vorhandene = [e for e in liste(vortragsordner) if e["art"] == "folien"]
    if vorhandene:
        try:
            if lesen(vortragsordner, vorhandene[0]["marke"]) == text:
                return None
        except (OSError, ValueError):
            pass

    grund = (re.sub(r"[^a-z]", "", (grund or "hand").lower()) or "hand")[:20]
    if grund in ("kern", "css", "thema"):
        grund = "hand"            # "-kern"/"-css" heissen: ein Stand von kern/ bzw. eigen.css
    jetzt = time.localtime()
    marke = "%s-%03d-%s" % (time.strftime("%Y%m%d-%H%M%S", jetzt),
                            int((time.time() % 1) * 1000), grund)
    A.schreiben(vortragsordner, ORDNER.replace(os.sep, "/") + "/" + marke + ".js", text)
    aufraeumen(vortragsordner)
    return marke


def lesen(vortragsordner, marke):
    with io.open(_pfad(vortragsordner, marke), encoding="utf-8", newline="") as f:
        return f.read()


def unterschied(vortragsordner, marke):
    """Was sich seit diesem Schnappschuss geaendert hat, als Zeilenliste.

    Einheitliches Format, wie `diff -u` es liefert - damit kann die
    Oberflaeche es zeilenweise einfaerben, ohne etwas zu verstehen.
    """
    alt = lesen(vortragsordner, marke).splitlines(keepends=True)
    neu = jetzige(vortragsordner).splitlines(keepends=True)
    zeilen = list(difflib.unified_diff(
        alt, neu, fromfile=marke, tofile="jetzt", n=3))
    return [z.rstrip("\n") for z in zeilen]


def aufraeumen(vortragsordner, behalten=MAX):
    """Nur die juengsten behalten. Ein Verlauf ohne Ende ist kein Verlauf."""
    alle = liste(vortragsordner)
    for e in alle[behalten:]:
        try:
            A.entfernen(vortragsordner, ORDNER.replace(os.sep, "/") + "/" + e["datei"])
        except (OSError, A.AblageFehler):
            pass
    return len(alle) - len(alle[behalten:])
