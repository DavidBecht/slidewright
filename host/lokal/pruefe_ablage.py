"""pruefe_ablage.py -- Der Schreibwaechter: geschrieben wird nur in Vortraegen.

    python host/lokal/pruefe_ablage.py

Ein Projekt mit skript/, uebungen/ und zwei Vortraegen in einem
Wegwerfordner. Geprueft wird, dass nur folien.js, README.md und
.slidewright/ einer Ablage beschrieben werden - auf keinem Weg etwas in
skript/, nicht ueber eine Junction, nicht mit ../, nicht mit einem Namen,
den Windows anders versteht. Dazu "Neuer Vortrag in ...", das Finden der
Vortraege im Projekt und eine statische Suche: Kein Modul ausser ablage.py
schreibt in ein Projekt.

Reines Python, kein Browser, kein Netz.
"""

import io
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, HIER)

FEHLER = []


def kern_kopie(vortrag):
    """Ein eigenes kern/ wie im Altbestand (seit 2. Dezember 2026 legt
    neuer_vortrag keines mehr an) - ohne den Schreibschutz von OneDrive."""
    ziel = os.path.join(vortrag, "kern")
    shutil.copytree(os.path.join(WURZEL, "kern"), ziel, ignore=shutil.ignore_patterns(".*", "__pycache__"))
    for wurzel, _, dateien in os.walk(ziel):
        for n in [wurzel] + [os.path.join(wurzel, d) for d in dateien]:
            os.chmod(n, stat.S_IREAD | stat.S_IWRITE | (stat.S_IEXEC if n == wurzel else 0))


def pruefe(name, ok, zusatz=""):
    print("%s %-62s %s" % ("OK  " if ok else "FEHL", name, "" if ok else "-> " + str(zusatz)[:160]))
    if not ok:
        FEHLER.append(name)


def schreiben(pfad, inhalt):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with io.open(pfad, "w", encoding="utf-8") as f:
        f.write(inhalt)


def junction(link, ziel):
    if os.name != "nt":
        try:
            os.symlink(ziel, link)
            return True
        except OSError:
            return False
    r = subprocess.run(["cmd", "/c", "mklink", "/J", link, ziel], capture_output=True)
    return r.returncode == 0


def main():
    import ablage as A
    tmp = tempfile.mkdtemp(prefix="slidewright-ablage-")
    projekt = os.path.join(tmp, "Rechnerarchitektur")
    try:
        schreiben(os.path.join(projekt, "skript", "kapitel3.md"), "# Pipelining\n")
        schreiben(os.path.join(projekt, "uebungen", "u4.md"), "Takte zaehlen\n")
        for v in ("vortraege/pipelining", "alt/cache"):
            schreiben(os.path.join(projekt, *v.split("/"), "index.html"), "<html></html>")
            schreiben(os.path.join(projekt, *v.split("/"), "folien.js"), "folien.push({});\n")
        pip = os.path.join(projekt, "vortraege", "pipelining")
        A.projekt_setzen(projekt)

        def abgelehnt(name, fn, enthaelt=""):
            try:
                fn()
                pruefe(name, False, "geschrieben")
            except A.AblageFehler as e:
                pruefe(name, enthaelt in str(e), str(e))

        print("== Was geschrieben werden darf")
        A.schreiben(pip, "folien.js", "folien.push({ titel: 'neu' });\n")
        pruefe("folien.js der Ablage", "neu" in io.open(os.path.join(pip, "folien.js"), encoding="utf-8").read())
        A.schreiben(pip, "README.md", "# Quellen\n")
        A.schreiben(pip, ".slidewright/chat.json", "{}")
        A.schreiben(pip, ".slidewright/verlauf/20261124-120000-123-hand.js", "x")
        A.schreiben(pip, ".slidewright/bau/b1.json", "{}")
        pruefe("README, Chat, Schnappschuss, Bauentwurf",
               all(os.path.isfile(os.path.join(pip, *r.split("/"))) for r in
                   ("README.md", ".slidewright/chat.json", ".slidewright/verlauf/20261124-120000-123-hand.js",
                    ".slidewright/bau/b1.json")))
        pruefe("keine .neu liegen geblieben",
               not any(n.endswith(".neu") for _, _, ns in os.walk(pip) for n in ns))
        A.entfernen(pip, ".slidewright/verlauf/20261124-120000-123-hand.js")
        pruefe("ein Schnappschuss laesst sich entfernen",
               not os.path.exists(os.path.join(pip, ".slidewright", "verlauf", "20261124-120000-123-hand.js")))
        abgelehnt("folien.js laesst sich nicht entfernen", lambda: A.entfernen(pip, "folien.js"), "entfernt")

        print("== Veroeffentlichen neben die index.html (29. November 2026)")
        marke = A.VEROEFFENTLICHT_MARKE.decode("ascii")
        seite = "<!doctype html>\n" + marke + " Erzeugt aus pipelining/index.html. -->\n<p>x</p>"
        pruefe("der Name ist <Ordner>.html", A.veroeffentlichen(pip, seite) == "pipelining.html")
        pruefe("die Datei liegt neben der index.html",
               io.open(os.path.join(pip, "pipelining.html"), encoding="utf-8").read() == seite)
        A.veroeffentlichen(pip, seite.replace("<p>x</p>", "<p>y</p>"))
        pruefe("eine eigene, aeltere Datei wird ersetzt",
               "<p>y</p>" in io.open(os.path.join(pip, "pipelining.html"), encoding="utf-8").read())
        abgelehnt("ohne Marke wird nichts geschrieben", lambda: A.veroeffentlichen(pip, "<p>fremd</p>"), "keine")
        abgelehnt("Marke erst weit hinten zaehlt nicht",
                  lambda: A.veroeffentlichen(pip, "x" * 700 + marke), "keine")
        schreiben(os.path.join(pip, "pipelining.html"), "<p>meine eigene Seite</p>")
        abgelehnt("eine fremde Datei mit diesem Namen bleibt", lambda: A.veroeffentlichen(pip, seite), "eigene")
        pruefe("... und ist unveraendert",
               io.open(os.path.join(pip, "pipelining.html"), encoding="utf-8").read() == "<p>meine eigene Seite</p>")
        os.remove(os.path.join(pip, "pipelining.html"))
        abgelehnt("zu gross", lambda: A.veroeffentlichen(pip, seite + "x" * A.VEROEFFENTLICHT_MAX), "gross")
        # Das Arbeitsblatt als PDF (30. November 2026)
        pdf = b"%PDF-1.7\n1 0 obj\n%%EOF" + A.PDF_MARKE
        pruefe("PDF: <Ordner>-arbeitsblatt.pdf", A.veroeffentlichen_pdf(pip, pdf, "-arbeitsblatt") == "pipelining-arbeitsblatt.pdf")
        pruefe("PDF: die eigene wird ersetzt", A.veroeffentlichen_pdf(pip, pdf + b"", "-arbeitsblatt") == "pipelining-arbeitsblatt.pdf")
        abgelehnt("PDF: ohne Marke nichts", lambda: A.veroeffentlichen_pdf(pip, b"%PDF-1.7\n%%EOF", "-loesung"), "kein PDF")
        abgelehnt("PDF: kein PDF", lambda: A.veroeffentlichen_pdf(pip, b"<html>" + A.PDF_MARKE, "-loesung"), "kein PDF")
        abgelehnt("PDF: nur die zwei Namen", lambda: A.veroeffentlichen_pdf(pip, pdf, ""), "Namen")
        abgelehnt("PDF: kein Text", lambda: A.veroeffentlichen_pdf(pip, pdf.decode("latin-1"), "-loesung"), "kein PDF")
        schreiben(os.path.join(pip, "pipelining-loesung.pdf"), "%PDF-1.4 eigene")
        abgelehnt("PDF: eine fremde Datei mit diesem Namen bleibt",
                  lambda: A.veroeffentlichen_pdf(pip, pdf, "-loesung"), "eigene")
        os.remove(os.path.join(pip, "pipelining-loesung.pdf"))
        os.remove(os.path.join(pip, "pipelining-arbeitsblatt.pdf"))
        abgelehnt("nicht ausserhalb eines Vortrags",
                  lambda: A.veroeffentlichen(os.path.join(projekt, "skript"), seite), "kein Vortrag")
        idx = os.path.join(projekt, "alt", "index")
        schreiben(os.path.join(idx, "index.html"), "<html></html>")
        schreiben(os.path.join(idx, "folien.js"), "folien.push({});\n")
        abgelehnt("ein Vortrag namens index ueberschreibt nie die index.html",
                  lambda: A.veroeffentlichen(idx, seite), "taugt nicht")
        pruefe("... die index.html ist unveraendert",
               io.open(os.path.join(idx, "index.html"), encoding="utf-8").read() == "<html></html>")
        shutil.rmtree(idx)
        if os.name == "nt":
            ziel = os.path.join(tmp, "fremd.html")
            schreiben(ziel, marke + " fremd")
            try:
                os.link(ziel, os.path.join(pip, "pipelining.html"))
                abgelehnt("ein Hardlink mit diesem Namen wird nicht durchgeschrieben",
                          lambda: A.veroeffentlichen(pip, seite), "Hardlink")
                pruefe("... das Ziel des Hardlinks ist unveraendert",
                       io.open(ziel, encoding="utf-8").read() == marke + " fremd")
                os.remove(os.path.join(pip, "pipelining.html"))
            except OSError as e:
                print("     (Hardlink nicht pruefbar: %s)" % e)
        pruefe("keine .neu liegen geblieben (Veroeffentlichen)",
               not any(n.endswith(".neu") for _, _, ns in os.walk(pip) for n in ns))

        print("== Was nie geschrieben wird")
        # eigen.css ist seit 28.11. ein Ziel (neue Klassen, nur ueber
        # werkstatt._css_anhaengen) - Schreibweisen daneben bleiben zu
        for rel in ("index.html", "EIGEN.CSS ", "eigen.css.", "eigen.css:zone", "kern/stil.css", "kern/vortrag.js", "../skript/kapitel3.md", "werkstatt.json",
                    "README.MD", "folien.js ", "folien.js.", "folien.js:zone", ".slidewright/verlauf/x.js",
                    ".slidewright/../folien.js", "folien.js/../index.html", "", None, 3,
                    ".slidewright/bau/../../index.html", "/folien.js", "sub/folien.js"):
            abgelehnt("Ziel %r" % (rel,), lambda r=rel: A.schreiben(pip, r, "x"), "")
        abgelehnt("skript/ ist keine Ablage", lambda: A.schreiben(os.path.join(projekt, "skript"), "folien.js", "x"),
                  "kein Vortrag")
        pruefe("... und dort ist nichts entstanden", sorted(os.listdir(os.path.join(projekt, "skript"))) == ["kapitel3.md"])
        abgelehnt("eine Ablage ausserhalb des Projekts",
                  lambda: A.schreiben(os.path.join(tmp, "anderswo"), "folien.js", "x"), "nicht im Projekt")
        abgelehnt("eine Ablage mit ../ aus dem Projekt hinaus",
                  lambda: A.schreiben(os.path.join(pip, "..", "..", ".."), "folien.js", "x"), "nicht im Projekt")
        abgelehnt("NUL im Pfad", lambda: A.schreiben(pip + "\x00", "folien.js", "x"), "")
        abgelehnt("die Projektwurzel ist hier kein Vortrag", lambda: A.schreiben(projekt, "folien.js", "x"), "kein Vortrag")

        print("== Verweise")
        draussen = os.path.join(tmp, "draussen")
        schreiben(os.path.join(draussen, "index.html"), "<html></html>")
        schreiben(os.path.join(draussen, "folien.js"), "ORIGINAL")
        if junction(os.path.join(projekt, "vortraege", "fremd"), draussen):
            abgelehnt("eine Junction als Ablage, nach draussen",
                      lambda: A.schreiben(os.path.join(projekt, "vortraege", "fremd"), "folien.js", "x"), "")
            pruefe("... draussen unveraendert", io.open(os.path.join(draussen, "folien.js")).read() == "ORIGINAL")
            pruefe("eine Junction ist ein Verweis", A.ist_verweis(os.path.join(projekt, "vortraege", "fremd")))
        if junction(os.path.join(projekt, "spiegel"), os.path.join(projekt, "vortraege")):
            abgelehnt("eine Junction im Pfad, nach drinnen",
                      lambda: A.schreiben(os.path.join(projekt, "spiegel", "pipelining"), "folien.js", "x"), "Verweis")
        if junction(os.path.join(pip, ".slidewright", "bau2"), os.path.join(projekt, "skript")):
            os.rmdir(os.path.join(pip, ".slidewright", "bau2"))
        # .slidewright selbst als Junction auf skript/
        cache = os.path.join(projekt, "alt", "cache")
        if junction(os.path.join(cache, ".slidewright"), os.path.join(projekt, "skript")):
            abgelehnt(".slidewright als Junction auf skript/",
                      lambda: A.schreiben(cache, ".slidewright/chat.json", "x"), "Verweis")
            pruefe("... in skript/ nichts entstanden", sorted(os.listdir(os.path.join(projekt, "skript"))) == ["kapitel3.md"])
            os.rmdir(os.path.join(cache, ".slidewright"))
        pruefe("ein gewoehnlicher Ordner ist kein Verweis", not A.ist_verweis(os.path.join(projekt, "skript")))
        # Hardlink auf eine Unterlage als folien.js: ersetzt, nicht durchgeschrieben
        hart = os.path.join(projekt, "alt", "cache", "folien.js")
        os.remove(hart)
        try:
            os.link(os.path.join(projekt, "uebungen", "u4.md"), hart)
            A.schreiben(cache, "folien.js", "folien.push({});\n")
            pruefe("folien.js als Hardlink auf eine Unterlage: die Unterlage bleibt",
                   io.open(os.path.join(projekt, "uebungen", "u4.md")).read() == "Takte zaehlen\n")
        except OSError:
            schreiben(hart, "folien.push({});\n")
            print("     (Hardlink nicht anlegbar - uebersprungen)")

        print("== Ohne Projekt (Altbestand: Vortragsordner direkt geoeffnet)")
        A.projekt_setzen(None)
        A.schreiben(pip, "folien.js", "folien.push({ titel: 'allein' });\n")
        pruefe("die Ablage ist ihr eigenes Projekt",
               "allein" in io.open(os.path.join(pip, "folien.js"), encoding="utf-8").read())
        abgelehnt("... und nichts daneben", lambda: A.schreiben(os.path.join(projekt, "skript"), "folien.js", "x"), "")
        A.projekt_setzen(projekt)

        print("== Neuer Vortrag in ...")
        neu = A.neuer_vortrag("vortraege/cache", WURZEL)
        # Seit 2. Dezember 2026 ohne eigenes kern/: er laeuft mit dem der Werkstatt
        pruefe("angelegt, ohne eigenes kern/, die index.html laedt kern/ (aus der Werkstatt)",
               A.ist_vortrag(neu) and not os.path.lexists(os.path.join(neu, "kern"))
               and "'kern/helfer.js'" in io.open(os.path.join(neu, "index.html"), encoding="utf-8").read()
               and "../kern/" not in io.open(os.path.join(neu, "index.html"), encoding="utf-8").read())
        pruefe("... ohne_kern, Stand 'werkstatt' (nichts zu aktualisieren)",
               (A.ohne_kern(neu), A.kern_lage(neu, WURZEL)), (True, ("werkstatt", [])))
        pruefe("... die Hinweisseite steht in der index.html (ohne Slidewright sichtbar)",
               'id="ohne-slidewright"' in io.open(os.path.join(neu, "index.html"), encoding="utf-8").read())
        pruefe("... ein Arbeitsblatt bekommt die Seite mit dem kern/ der Werkstatt",
               "'kern/arbeitsblatt.js'" in A.blatt_seite(neu, WURZEL))
        pruefe("ohne werkstatt.json und .slidewright der Vorlage",
               not os.path.exists(os.path.join(neu, "werkstatt.json"))
               and not os.path.exists(os.path.join(neu, ".slidewright")))
        A.schreiben(neu, "folien.js", "x")
        pruefe("... und beschreibbar", True)
        abgelehnt("gibt es schon", lambda: A.neuer_vortrag("vortraege/cache", WURZEL), "schon")
        zwischen = A.neuer_vortrag("neu/ganz/x", WURZEL)
        pruefe("fehlende Zwischenordner entstehen mit", A.ist_vortrag(zwischen))
        pruefe("... auch dort ohne eigenes kern/", not os.path.lexists(os.path.join(zwischen, "kern")))
        shutil.rmtree(os.path.join(projekt, "neu"))
        schreiben(os.path.join(projekt, "eine_datei"), "x")
        abgelehnt("eine Datei als Zwischenordner", lambda: A.neuer_vortrag("eine_datei/x", WURZEL), "Datei")
        abgelehnt("in einem Vortrag", lambda: A.neuer_vortrag("vortraege/pipelining/innen", WURZEL), "selbst ein Vortrag")
        for name in ("..", "../x", ".versteckt", "NUL", "con.txt", "kern", "a‮b", "x.", "x ", " x",
                     "a:b", "a*b", "", "a" * 81):
            abgelehnt("Name %r" % name, lambda n=name: A.neuer_vortrag("vortraege/" + n, WURZEL), "")
        abgelehnt("zu tief", lambda: A.neuer_vortrag("a/b/c/d/e", WURZEL), "tief")
        if junction(os.path.join(projekt, "hinaus"), draussen):
            abgelehnt("ueber eine Junction nach draussen", lambda: A.neuer_vortrag("hinaus/neu", WURZEL), "Verweis")
            pruefe("... draussen nichts entstanden", not os.path.exists(os.path.join(draussen, "neu")))
        A.projekt_setzen(None)
        abgelehnt("ohne Projekt", lambda: A.neuer_vortrag("x", WURZEL), "Kein Projekt")
        A.projekt_setzen(projekt)
        pruefe("ein Name mit Umlaut und Leerzeichen geht", A.name_taugt("Übung 4 – Pipeline"))

        print("== Neuer Ordner im Projekt (28. November 2026, sicherheits-pruefer 0.6.9 N4)")
        o = A.ordner_anlegen("unterlagen/kapitel4")
        pruefe("ein leerer Ordner, fehlende davor entstehen mit",
               os.path.isdir(o) and not os.listdir(o) and os.path.isdir(os.path.join(projekt, "unterlagen")))
        abgelehnt("gibt es schon", lambda: A.ordner_anlegen("unterlagen/kapitel4"), "schon")
        abgelehnt("eine Datei als Zwischenordner", lambda: A.ordner_anlegen("eine_datei/x"), "Datei")
        abgelehnt("in einem Vortrag", lambda: A.ordner_anlegen("vortraege/pipelining/material"), "Vortrag")
        abgelehnt("tief in einem Vortrag", lambda: A.ordner_anlegen("vortraege/pipelining/a/b"), "Vortrag")
        for name in ("..", "../x", ".versteckt", "NUL", "con.txt", "kern", "KERN", "a\u202eb", "a\u200bb", "x.",
                     "x ", "a:b", "a*b", "", "a" * 81, "C:\\x", "\\\\host\\share", "/abs"):
            abgelehnt("Name %r" % name, lambda n=name: A.ordner_anlegen("unterlagen/" + n), "")
        abgelehnt("absolut", lambda: A.ordner_anlegen("C:/Windows/x"), "")
        abgelehnt("zu tief", lambda: A.ordner_anlegen("a/b/c/d/e"), "tief")
        pruefe("Tiefe 4 geht noch", os.path.isdir(A.ordner_anlegen("t1/t2/t3/t4")))
        if os.path.isdir(os.path.join(projekt, "hinaus")):
            abgelehnt("ueber eine Junction nach draussen", lambda: A.ordner_anlegen("hinaus/neu2"), "Verweis")
            pruefe("... draussen nichts entstanden", not os.path.exists(os.path.join(draussen, "neu2")))
        A.projekt_setzen(None)
        abgelehnt("ohne Projekt", lambda: A.ordner_anlegen("x"), "Kein Projekt")
        A.projekt_setzen(projekt)
        pruefe("draussen nie etwas angelegt", not os.path.exists(os.path.join(os.path.dirname(projekt), "x")))

        print("== Vortraege im Projekt finden")
        funde = [f["rel"] for f in A.vortraege_finden(projekt)]
        pruefe("gefunden: alle drei, nicht skript/ und nicht der Verweis",
               funde == ["alt/cache", "vortraege/cache", "vortraege/pipelining"], funde)
        schreiben(os.path.join(projekt, "index.html"), "<html></html>")
        schreiben(os.path.join(projekt, "folien.js"), "folien.push({});\n")
        funde = A.vortraege_finden(projekt)
        pruefe("die Wurzel als Vortrag: rel leer, dazu die anderen",
               funde[0]["rel"] == "" and len(funde) == 4, funde)
        A.schreiben(projekt, "folien.js", "x")
        pruefe("die Wurzel-Ablage ist beschreibbar", io.open(os.path.join(projekt, "folien.js")).read() == "x")
        neu2 = A.neuer_vortrag("uebungen/vortrag", WURZEL)
        pruefe("in einer Wurzel-Ablage darf ein weiterer Vortrag entstehen", A.ist_vortrag(neu2))
        schreiben(os.path.join(projekt, "tief", "a", "b", "c", "d", "index.html"), "x")
        schreiben(os.path.join(projekt, "tief", "a", "b", "c", "d", "folien.js"), "x")
        pruefe("tiefer als vier Ebenen wird nicht gesucht",
               "tief/a/b/c/d" not in [f["rel"] for f in A.vortraege_finden(projekt)])
        schreiben(os.path.join(projekt, "vortraege", "pipelining", "innen", "index.html"), "x")
        schreiben(os.path.join(projekt, "vortraege", "pipelining", "innen", "folien.js"), "x")
        pruefe("ein Vortrag in einem Vortrag wird nicht gefunden",
               "vortraege/pipelining/innen" not in [f["rel"] for f in A.vortraege_finden(projekt)])

        print("== Befunde des sicherheits-pruefer (6a)")
        # HOCH: ein Projekt, das den Programmordner enthaelt
        programm = os.path.join(projekt, "Slidewright")
        for d in ("vorlage", "werkstatt"):
            os.makedirs(os.path.join(programm, d))
        schreiben(os.path.join(programm, "vorlage", "index.html"), "<html></html>")
        schreiben(os.path.join(programm, "vorlage", "folien.js"), "ORIGINAL")
        A.sperren_setzen([programm])
        pruefe("der Programmordner im Projekt: sein Vortrag wird nicht gefunden",
               not any(f["rel"].startswith("Slidewright") for f in A.vortraege_finden(projekt)))
        abgelehnt("... und nicht beschrieben",
                  lambda: A.schreiben(os.path.join(programm, "vorlage"), "folien.js", "x"), "Programm")
        abgelehnt("... und darin entsteht kein Vortrag",
                  lambda: A.neuer_vortrag("Slidewright/werkstatt/neu", WURZEL), "Programm")
        pruefe("... die Datei ist unveraendert",
               io.open(os.path.join(programm, "vorlage", "folien.js")).read() == "ORIGINAL")
        A.sperren_setzen([])
        shutil.rmtree(programm)
        # MITTEL: eine vorhandene .neu als Hardlink auf eine fremde Datei
        fremd = os.path.join(tmp, "fremd.txt")
        schreiben(fremd, "FREMD")
        try:
            os.link(fremd, os.path.join(pip, "folien.js.neu"))
            A.schreiben(pip, "folien.js", "folien.push({});\n")
            pruefe("eine vorhandene folien.js.neu (Hardlink): die fremde Datei bleibt",
                   io.open(fremd).read() == "FREMD")
            os.remove(os.path.join(pip, "folien.js.neu"))
        except OSError:
            print("     (Hardlink nicht anlegbar - uebersprungen)")
        pruefe("keine Nebendatei bleibt liegen",
               not [n for n in os.listdir(pip) if n.endswith(".neu")], os.listdir(pip))
        # NIEDRIG: zu lang, 8.3-Name - und nichts bleibt halb liegen
        vorher = sorted(os.listdir(projekt))
        abgelehnt("ein Pfad, der fuer Windows zu lang wird",
                  lambda: A.neuer_vortrag("/".join(["L" * 70] * 4), WURZEL), "zu lang")
        abgelehnt("ein 8.3-Kurzname (VORTRA~1)", lambda: A.neuer_vortrag("VORTRA~1/neu", WURZEL), "")
        pruefe("... und davon ist nichts liegen geblieben", sorted(os.listdir(projekt)) == vorher,
               sorted(os.listdir(projekt)))

        print("== kern/ aktualisieren (7c)")
        import json
        import stat

        def lies(p):
            with open(p, "rb") as f:
                return f.read()

        def altern(rel):
            """Ein neuer Vortrag, kuenstlich so alt wie einer aus 5a - mit eigenem
            kern/ (das haben neue seit 2. Dezember 2026 nicht mehr)."""
            o = A.neuer_vortrag(rel, WURZEL)
            kern_kopie(o)
            with open(os.path.join(o, "kern", "helfer.js"), "ab") as f:
                f.write(b"\n// alte Fassung\n")
            os.remove(os.path.join(o, "kern", "bauteile.js"))
            i = lies(os.path.join(o, "index.html")).replace(b"'kern/bauteile.js', ", b"")
            with open(os.path.join(o, "index.html"), "wb") as f:
                f.write(i)
            return o, i
        alt1, index_alt = altern("vortraege/alt1")
        pruefe("ein gealterter Vortrag ist veraltet", A.kern_stand(alt1, WURZEL) == "veraltet")
        plan = A.kern_plan(alt1, WURZEL)
        pruefe("der Plan: helfer.js anders, bauteile.js fehlt, die Ladezeile kommt dazu",
               plan["art"] == "eigen" and sorted(plan["dateien"]) == ["bauteile.js", "helfer.js"] and
               "'kern/helfer.js', 'kern/bauteile.js', " in plan["index"], plan["dateien"])
        pruefe("planen schreibt nichts", lies(os.path.join(alt1, "index.html")) == index_alt and
               not os.path.exists(os.path.join(alt1, "kern", "bauteile.js")))
        # Der Schreibschutz aus OneDrive-Kopien darf nicht stoeren
        os.chmod(os.path.join(alt1, "kern", "helfer.js"), stat.S_IREAD)
        geschrieben = A.kern_aktualisieren(alt1, WURZEL, "20261126-120000-000")
        pruefe("geschrieben: genau die zwei Dateien und die index.html",
               sorted(geschrieben) == ["index.html", "kern/bauteile.js", "kern/helfer.js"], geschrieben)
        pruefe("kern/ ist danach Byte fuer Byte das der Werkstatt",
               all(lies(os.path.join(alt1, "kern", n)) == lies(os.path.join(WURZEL, "kern", n))
                   for n in A.KERN_DATEIEN))
        neu_index = lies(os.path.join(alt1, "index.html"))
        pruefe("die index.html hat genau die eine Ladezeile mehr",
               neu_index.replace(b"'kern/bauteile.js', ", b"", 1) == index_alt, neu_index[-400:])
        schnapp = os.path.join(alt1, ".slidewright", "verlauf", "20261126-120000-000-kern.json")
        import base64
        alt_stand = json.load(io.open(schnapp, encoding="utf-8"))
        pruefe("der alte Stand liegt im Verlauf, Byte fuer Byte (alte helfer.js, keine bauteile.js, alte index.html)",
               base64.b64decode(alt_stand["alt"]["kern/helfer.js"]).endswith(b"// alte Fassung\n") and
               alt_stand["alt"]["kern/bauteile.js"] is None and
               base64.b64decode(alt_stand["alt"]["index.html"]) == index_alt)
        pruefe("danach aktuell, ein zweites Mal schreibt nichts",
               A.kern_stand(alt1, WURZEL) == "aktuell" and
               A.kern_aktualisieren(alt1, WURZEL, "20261126-120001-000") == [] and
               not os.path.exists(os.path.join(alt1, ".slidewright", "verlauf", "20261126-120001-000-kern.json")))
        pruefe("folien.js bleibt unberuehrt", lies(os.path.join(alt1, "folien.js")) ==
               lies(os.path.join(WURZEL, "vorlage", "folien.js")))

        # Nur Zeilenenden anders: gilt nicht als aelter
        alt2 = A.neuer_vortrag("vortraege/alt2", WURZEL)
        kern_kopie(alt2)   # Altbestand mit eigenem kern/
        h = os.path.join(alt2, "kern", "stil.css")
        roh = lies(h)
        with open(h, "wb") as f:
            f.write(roh.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        pruefe("nur CRLF statt LF: aktuell", A.kern_stand(alt2, WURZEL) == "aktuell")

        # Altbestand mit ../kern/: nur die Ladezeile, nie ../kern/ selbst
        wurzel_alt = os.path.join(tmp, "altbestand")
        os.makedirs(os.path.join(wurzel_alt, "kern"))
        for n in A.KERN_DATEIEN[:3]:
            shutil.copyfile(os.path.join(WURZEL, "kern", n), os.path.join(wurzel_alt, "kern", n))
        v_alt = os.path.join(wurzel_alt, "v")
        os.makedirs(v_alt)
        i_alt = lies(os.path.join(WURZEL, "vorlage", "index.html")).replace(b"'../kern/bauteile.js', ", b"")
        with open(os.path.join(v_alt, "index.html"), "wb") as f:
            f.write(i_alt)
        with open(os.path.join(v_alt, "folien.js"), "wb") as f:
            f.write(b"folien.push({});\n")
        A.projekt_setzen(None)
        try:
            # Ein fremdes ../kern/ ohne bauteile.js: die Ladezeile zeigte
            # beim Doppelklick und im Export ins Leere (sicherheits-pruefer, 7c)
            pruefe("../kern/ ohne bauteile.js daneben: unbekannt", A.kern_stand(v_alt, WURZEL) == "unbekannt")
            abgelehnt("... und abgelehnt", lambda: A.kern_aktualisieren(v_alt, WURZEL, "20261126-120002-000"),
                      "keine bauteile.js")
            pruefe("... die index.html unberuehrt", lies(os.path.join(v_alt, "index.html")) == i_alt)
            shutil.copyfile(os.path.join(WURZEL, "kern", "bauteile.js"),
                            os.path.join(wurzel_alt, "kern", "bauteile.js"))
            vor = {n: lies(os.path.join(wurzel_alt, "kern", n)) for n in os.listdir(os.path.join(wurzel_alt, "kern"))}
            pruefe("../kern/: nur die Ladezeile", A.kern_aktualisieren(v_alt, WURZEL, "20261126-120002-000") ==
                   ["index.html"] and b"'../kern/helfer.js', '../kern/bauteile.js', " in lies(os.path.join(v_alt, "index.html")))
            pruefe("... ../kern/ wird nie beschrieben",
                   {n: lies(os.path.join(wurzel_alt, "kern", n)) for n in os.listdir(os.path.join(wurzel_alt, "kern"))} == vor)
        finally:
            A.projekt_setzen(projekt)

        def mit_index(rel, ersetzen):
            o = A.neuer_vortrag(rel, WURZEL)
            kern_kopie(o)   # Altbestand
            p = os.path.join(o, "index.html")
            i = ersetzen(lies(p))
            with open(p, "wb") as f:
                f.write(i)
            return o
        lader = re.search(rb"<script>\s*\(function.*?</script>", lies(os.path.join(alt1, "index.html")), re.S).group(0)
        o = mit_index("vortraege/zwei", lambda i: i.replace(b"</body>", lader + b"</body>"))
        abgelehnt("zwei Lader: abgelehnt", lambda: A.kern_aktualisieren(o, WURZEL, "20261126-120003-000"),
                  "nicht wie die Vorlage")
        o = mit_index("vortraege/kommentar", lambda i: i.replace(b"</body>", b"<!--" + lader + b"--></body>"))
        abgelehnt("ein zweiter Lader im Kommentar: abgelehnt",
                  lambda: A.kern_aktualisieren(o, WURZEL, "20261126-120004-000"), "nicht wie die Vorlage")
        o = mit_index("vortraege/src", lambda i: i.replace(b"</body>", b"<script src=\"x.js\"></script></body>"))
        abgelehnt("ein weiteres <script src>: abgelehnt",
                  lambda: A.kern_aktualisieren(o, WURZEL, "20261126-120005-000"), "weitere Skripte")
        o = mit_index("vortraege/inline", lambda i: i.replace(
            b"</body>", b"<script>document.write('<scr'+'ipt src=x.js></scr'+'ipt>')</script></body>"))
        abgelehnt("ein weiteres Skript, das selbst nachlaedt: abgelehnt",
                  lambda: A.kern_aktualisieren(o, WURZEL, "20261126-120005-001"), "weitere Skripte")
        # Attrappe: der Lader der Vorlage in einer textarea, der echte laedt anders
        for huelle in (b"textarea hidden", b"template", b"noscript"):
            name = huelle.split()[0].decode()

            def attrappe(i, huelle=huelle, name=name):
                echt = re.search(rb"<script>\s*\(function.*?</script>", i, re.S).group(0)
                return i.replace(echt, b"<" + huelle + b">" + echt.replace(b"'kern/bauteile.js', ", b"") +
                                 b"</" + name.encode() + b"><script>['kern/helfer.js','folien.js'].forEach("
                                 b"function(d){document.write('<script src=\"'+d+'\"><\\/script>')})</script>")
            o = mit_index("vortraege/attrappe-" + name, attrappe)
            pruefe("ein Lader in <%s> als Attrappe: unbekannt, nicht aktuell" % name,
                   A.kern_stand(o, WURZEL) == "unbekannt", A.kern_stand(o, WURZEL))
        o = mit_index("vortraege/fremd-bt", lambda i: i.replace(b"'kern/bauteile.js'", b"'lib/bauteile.js'"))
        abgelehnt("bauteile.js von woanders: abgelehnt",
                  lambda: A.kern_aktualisieren(o, WURZEL, "20261126-120006-000"), "von woanders")
        o = mit_index("vortraege/ohne-helfer", lambda i: i.replace(b"'kern/helfer.js', ", b""))
        abgelehnt("ohne helfer.js: abgelehnt", lambda: A.kern_aktualisieren(o, WURZEL, "20261126-120007-000"),
                  "helfer.js")
        o = mit_index("vortraege/doppelt", lambda i: i.replace(b"'kern/bauteile.js', ", b"").replace(
            b"'kern/helfer.js', ", b"\"kern/helfer.js\", "))
        A.kern_aktualisieren(o, WURZEL, "20261126-120008-000")
        pruefe("doppelte Anfuehrungszeichen: in derselben Schreibweise ergaenzt",
               b"\"kern/helfer.js\", \"kern/bauteile.js\", " in lies(os.path.join(o, "index.html")))
        pruefe("... und jeder abgelehnte Fall blieb unberuehrt (kein Schnappschuss)",
               not os.path.exists(os.path.join(projekt, "vortraege", "src", ".slidewright")))

        # Verweise und Hardlinks: abgelehnt, bevor etwas geschrieben ist
        o, _ = altern("vortraege/hart")
        geheim = os.path.join(tmp, "geheim.txt")
        schreiben(geheim, "GEHEIM")
        os.remove(os.path.join(o, "kern", "helfer.js"))
        os.link(geheim, os.path.join(o, "kern", "helfer.js"))
        abgelehnt("kern/helfer.js als Hardlink: abgelehnt", lambda: A.kern_aktualisieren(o, WURZEL, "20261126-120009-000"),
                  "Hardlink")
        pruefe("... die fremde Datei unveraendert, kein Schnappschuss",
               io.open(geheim, encoding="utf-8").read() == "GEHEIM" and not os.path.exists(os.path.join(o, ".slidewright")))
        o, _ = altern("vortraege/verweis")
        draussen_kern = os.path.join(tmp, "draussen-kern")
        shutil.copytree(os.path.join(o, "kern"), draussen_kern)
        shutil.rmtree(os.path.join(o, "kern"))
        if junction(os.path.join(o, "kern"), draussen_kern):
            abgelehnt("kern/ als Junction nach draussen: abgelehnt",
                      lambda: A.kern_aktualisieren(o, WURZEL, "20261126-120010-000"), "kern/")
            pruefe("... draussen nichts geschrieben", not os.path.exists(os.path.join(draussen_kern, "bauteile.js")))
        abgelehnt("schreiben() erreicht kern/ weiterhin nicht",
                  lambda: A.schreiben(alt1, "kern/helfer.js", "x"), "schreibt die Werkstatt nicht")
        abgelehnt("... und die index.html auch nicht", lambda: A.schreiben(alt1, "index.html", "x"),
                  "schreibt die Werkstatt nicht")
        abgelehnt("eine Marke mit Pfad: abgelehnt",
                  lambda: A.kern_aktualisieren(alt1, WURZEL, "../../x"), "Marke")
        abgelehnt("ein Ordner, der kein Vortrag ist: abgelehnt",
                  lambda: A.kern_aktualisieren(os.path.join(projekt, "skript"), WURZEL, "20261126-120011-000"),
                  "kein Vortrag")

        # index.html als Hardlink: abgelehnt, die andere Datei bleibt
        o, _ = altern("vortraege/hart-index")
        fremd = os.path.join(tmp, "fremd.html")
        shutil.copyfile(os.path.join(o, "index.html"), fremd)
        os.remove(os.path.join(o, "index.html"))
        os.link(fremd, os.path.join(o, "index.html"))
        abgelehnt("index.html als Hardlink: abgelehnt",
                  lambda: A.kern_aktualisieren(o, WURZEL, "20261126-120012-000"), "Hardlink")

        # BOM und CRLF in der index.html: bleiben, nur der Einschub kommt dazu
        o, i = altern("vortraege/bom")
        i_bom = b"\xef\xbb\xbf" + i.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        with open(os.path.join(o, "index.html"), "wb") as f:
            f.write(i_bom)
        A.kern_aktualisieren(o, WURZEL, "20261126-120013-000")
        pruefe("BOM und CRLF: genau der Einschub, sonst byte-gleich",
               lies(os.path.join(o, "index.html")).replace(b"'kern/bauteile.js', ", b"", 1) == i_bom)

        # Laufzeit: der Lader-Ausdruck lief quadratisch (900 KB: 75 s)
        import time as _zeit
        for name, fuell in (("lader", b"<script>(function(){var q=location.search;["),
                            ("kommentar", b"<!--"), ("script", b"<script ")):
            o = mit_index("vortraege/lang-" + name, lambda i, fuell=fuell: i.replace(
                b"</body>", fuell * (950_000 // len(fuell)) + b"</body>"))
            t0 = _zeit.time()
            stand = A.kern_stand(o, WURZEL)
            dauer = _zeit.time() - t0
            pruefe("fast 1 MB voller „%s“ ohne Ende: unter 3 s (%.2f s)" % (fuell.decode()[:12], dauer),
                   dauer < 3 and stand != "veraltet", stand)

        # Abbruch mittendrin: alles zurueck, keine Nebendatei, Satz ohne Pfad
        o, i = altern("vortraege/abbruch")
        vorher = {n: lies(os.path.join(o, "kern", n)) for n in os.listdir(os.path.join(o, "kern"))}
        echt_replace = A.os.replace

        def scheitert(von, nach):
            if nach.endswith("helfer.js"):
                raise PermissionError(13, "Zugriff verweigert", nach)
            return echt_replace(von, nach)
        A.os.replace = scheitert
        try:
            abgelehnt("helfer.js ist geoeffnet: abgelehnt, mit Satz", lambda: A.kern_aktualisieren(
                o, WURZEL, "20261126-120014-000"), "nichts geaendert")
        finally:
            A.os.replace = echt_replace
        pruefe("... kern/ und index.html wie vorher, keine Nebendatei",
               {n: lies(os.path.join(o, "kern", n)) for n in os.listdir(os.path.join(o, "kern"))} == vorher
               and lies(os.path.join(o, "index.html")) == i, sorted(os.listdir(os.path.join(o, "kern"))))
        pruefe("... und weiter veraltet", A.kern_stand(o, WURZEL) == "veraltet")

        # Zwischen Planen und Schreiben geaendert: nichts geschrieben
        plan = A.kern_plan(o, WURZEL)
        with open(os.path.join(o, "index.html"), "ab") as f:
            f.write(b"<!-- eben von Hand -->")
        abgelehnt("index.html seit dem Planen geaendert: abgelehnt",
                  lambda: A._satz_ersetzen(o, plan["neu"], plan["alt"]), "seit eben")
        pruefe("... kern/ unberuehrt, keine Nebendatei",
               {n: lies(os.path.join(o, "kern", n)) for n in os.listdir(os.path.join(o, "kern"))} == vorher)

        # Zuruecknehmen: Byte fuer Byte, auch Bytes, die kein UTF-8 sind
        o, i = altern("vortraege/zurueck")
        with open(os.path.join(o, "kern", "stil.css"), "ab") as f:
            f.write(b"/* Gr\xfc\xdfe in Latin-1 */\n")
        vorher = {n: lies(os.path.join(o, "kern", n)) for n in os.listdir(os.path.join(o, "kern"))}
        A.kern_aktualisieren(o, WURZEL, "20261126-120015-000")
        import verlauf as V
        eintraege = [e for e in V.liste(o) if e["art"] == "kern"]
        pruefe("der Stand von kern/ steht in der Verlaufsliste",
               [e["marke"] for e in eintraege] == ["20261126-120015-000-kern"], V.liste(o))
        vergleich = dict(A.kern_vergleich(o, "20261126-120015-000"))
        pruefe("der Vergleich nennt, was ein Zuruecknehmen aendert",
               vergleich == {"index.html": "anders", "kern/stil.css": "anders", "kern/helfer.js": "anders",
                             "kern/bauteile.js": "fehlte", "kern/vortrag.js": "gleich",
                             "kern/arbeitsblatt.js": "gleich", "kern/arbeitsblatt.css": "gleich"}, vergleich)
        geaendert = A.kern_zurueck(o, "20261126-120015-000", "20261126-120016-000")
        pruefe("zurueckgenommen: kern/ und index.html Byte fuer Byte wie vorher, bauteile.js wieder weg",
               {n: lies(os.path.join(o, "kern", n)) for n in os.listdir(os.path.join(o, "kern"))} == vorher
               and lies(os.path.join(o, "index.html")) == i
               and sorted(geaendert) == ["index.html", "kern/bauteile.js", "kern/helfer.js", "kern/stil.css"],
               geaendert)
        pruefe("... das Zuruecknehmen ist selbst wieder ein Stand im Verlauf",
               os.path.isfile(os.path.join(o, ".slidewright", "verlauf", "20261126-120016-000-kern.json"))
               and A.kern_zurueck(o, "20261126-120016-000", "20261126-120017-000") != []
               and A.kern_stand(o, WURZEL) == "aktuell")
        # Ein untergeschobener Stand (.slidewright reist mit): nur die festen Ziele
        for name, alt in (("fremdes Ziel", {"index.html": "", "../x.js": None}),
                          ("kein base64", {"index.html": "!!"}),
                          ("ohne index.html", {"kern/helfer.js": None})):
            A.schreiben(o, ".slidewright/verlauf/20261126-120018-000-kern.json",
                        json.dumps({"fassung": 2, "art": "eigen", "alt": alt}))
            abgelehnt("untergeschobener Stand (%s): abgelehnt" % name,
                      lambda: A.kern_zurueck(o, "20261126-120018-000", "20261126-120019-000"), "nicht lesbar")
        pruefe("... nichts ausserhalb geschrieben", not os.path.exists(os.path.join(os.path.dirname(o), "x.js")))
        abgelehnt("eine Marke mit Pfad beim Zuruecknehmen: abgelehnt",
                  lambda: A.kern_zurueck(o, "../../x", "20261126-120020-000"), "Marke")
        pruefe("ein Grund „kern“ macht keinen Stand von kern/ vor",
               not (V.schnappschuss(o, "kern") or "").endswith("-kern"))

        print("== Die eigene Endung: <Ordner>.slidewright (2. Dezember 2026)")
        import json as _j
        dv = A.neuer_vortrag("vortraege/Endung", WURZEL, titel="E")
        dpf = os.path.join(dv, "Endung.slidewright")
        d0 = _j.loads(io.open(dpf, encoding="utf-8").read())
        pruefe("ein neuer Vortrag hat Endung.slidewright: Format 1, kern-fassung der Werkstatt, sonst nichts",
               d0 == {"slidewright": "vortrag", "format": 1, "kern": A.kern_fassung()} and A.kern_fassung() >= 2, d0)
        pruefe("... er passt zu dieser Werkstatt", A.dokument_passt(dv) is None)
        for name, inhalt in (("hoehere kern-fassung", {"slidewright": "vortrag", "format": 1, "kern": 999}),
                             ("hoeheres Format", {"slidewright": "vortrag", "format": 2, "kern": 1})):
            schreiben(dpf, _j.dumps(inhalt))
            pruefe("aus einem neueren Slidewright (%s): wird nicht geoeffnet, mit Satz" % name,
                   "neueres Slidewright" in (A.dokument_passt(dv) or "") or
                   "neueren Slidewright" in (A.dokument_passt(dv) or ""), A.dokument_passt(dv))
        A.schreiben(dv, "folien.js", "folien.push({ titel: 'x' });\n")
        pruefe("Speichern senkt die Mindestfassung nie", _j.loads(io.open(dpf, encoding="utf-8").read())["kern"] == 1
               or _j.loads(io.open(dpf, encoding="utf-8").read())["kern"] >= A.kern_fassung())
        schreiben(dpf, _j.dumps({"slidewright": "vortrag", "format": 1, "kern": 1}))
        A.schreiben(dv, "folien.js", "folien.push({ titel: 'y' });\n")
        pruefe("Speichern hebt eine niedrigere auf die eigene an",
               _j.loads(io.open(dpf, encoding="utf-8").read())["kern"] == A.kern_fassung())
        for name, roh in (("kein JSON", "hallo"), ("fremdes JSON", '{"a": 1}'), ("__proto__", '{"slidewright": "vortrag", '
                          '"format": 1, "kern": 1, "__proto__": {}}'), ("zu gross", '{"slidewright": "vortrag", "x": "'
                          + "a" * 5000 + '", "format": 1, "kern": 1}'), ("kern als Text", '{"slidewright": "vortrag", '
                          '"format": 1, "kern": "2"}')):
            schreiben(dpf, roh)
            abgelehnt("eine fremde .slidewright (%s) bleibt" % name, lambda: A.dokument_schreiben(dv), "eigene")
            pruefe("... unveraendert, und Speichern laeuft trotzdem (%s)" % name,
                   (A.schreiben(dv, "folien.js", "x") and io.open(dpf, encoding="utf-8").read() == roh))
            pruefe("... eine fremde Datei sperrt das Oeffnen nicht (%s)" % name, A.dokument_passt(dv) is None)
        os.remove(dpf)
        A.schreiben(dv, "chat.json" if False else ".slidewright/chat.json", "{}")
        pruefe("blosses Speichern des Chats legt keine .slidewright an (nur folien.js, blatt.js, README.md)",
               not os.path.exists(dpf))
        A.schreiben(dv, "README.md", "# x\n")
        pruefe("... das README schon", os.path.isfile(dpf))

        print("== Neuer Vortrag mit Titelfolie (27. November 2026)")
        o = A.neuer_vortrag("vortraege/leer", WURZEL, titel="Pipe <b>lining</b> \"3A\" ' \\ ‮</script>")
        t = io.open(os.path.join(o, "folien.js"), encoding="utf-8").read()
        pruefe("eine Titelfolie mit der Marke, nicht die Beispiele der Vorlage",
               A.ist_leer(t) and t.count("folien.push(") == 1 and "Pipe" in t)
        pruefe("... der Titel maskiert: kein HTML, kein </script>, kein Bidi",
               "<b>" not in t and "</script>" not in t and "‮" not in t and "&lt;b&gt;" in t, t[-400:])
        pruefe("... und wie jeder neue Vortrag ohne eigenes kern/ (laeuft mit dem der Werkstatt)",
               not os.path.lexists(os.path.join(o, "kern")) and A.kern_stand(o, WURZEL) == "werkstatt")
        o2 = A.neuer_vortrag("vortraege/ohne-titel", WURZEL, titel="")
        pruefe("leerer Titel: „Neuer Vortrag“", "Neuer Vortrag" in io.open(os.path.join(o2, "folien.js"),
                                                                           encoding="utf-8").read())
        for titel, soll in (("a b c", '"a b c"'), ("a\x85b", '"ab"'), ("   ", '"Neuer Vortrag"'),
                            ("\t x \n y ", '"x y"'), ("x" * 81, '"' + "x" * 80 + '"'), ("ä😀", '"ä😀"')):
            t = A.leere_folien(titel)
            pruefe("Titel %r -> %s" % (titel[:12], soll[:20]), ("' + %s + '" % soll) in t and
                   " " not in t and " " not in t and "\x85" not in t, t[t.find("inhalt"):][:90])
        pruefe("ohne titel wie bisher: die Beispiele der Vorlage",
               not A.ist_leer(io.open(os.path.join(alt1, "folien.js"), encoding="utf-8").read()))
        A.schreiben(o, ".slidewright/quellen.json", "[]")
        pruefe("quellen.json darf geschrieben werden", os.path.isfile(os.path.join(o, ".slidewright", "quellen.json")))
        abgelehnt("... aber nicht daneben", lambda: A.schreiben(o, ".slidewright/quellen2.json", "[]"),
                  "schreibt die Werkstatt nicht")

        print("== In den Papierkorb (12. Dezember 2026)")
        korb = os.path.join(tmp, "korb")
        os.makedirs(korb)
        A.PRUEF_PAPIERKORB = korb
        schreiben(os.path.join(projekt, "alt2", "a.md"), "a")
        schreiben(os.path.join(projekt, "alt2", "tief", "b.md"), "b")
        schreiben(os.path.join(projekt, "alt2", "langer-dateiname.txt"), "c")
        schreiben(os.path.join(projekt, ".git", "config"), "x")
        schreiben(os.path.join(tmp, "draussen2", "wichtig.txt"), "bleibt")
        offen = ["vortraege/pipelining"]

        def weg(rel, o=offen):
            was = A.papierkorb_pruefen(rel, projekt, o)
            A.in_den_papierkorb(was)
            return was
        was = A.papierkorb_pruefen("alt2", projekt, offen)
        pruefe("die Rueckfrage zaehlt die Dateien und loescht nichts", was["ordner"] and was["dateien"] == 3 and
               not was["vortrag"] and os.path.isfile(os.path.join(projekt, "alt2", "a.md")), was)
        for rel, grund in (("", "Kein Pfad"), (".", "nicht"), ("..", "nicht"), ("../draussen2", "nicht"),
                           ("alt2/../skript", "nicht"), ("alt2/", "nicht"), ("alt2//a.md", "nicht"),
                           ("alt2\\a.md", "Kein Pfad"), ("ALT2", "gibt es nicht"), ("alt2/a.md ", "nicht"),
                           ("alt2/a.md.", "nicht"), ("alt2/a.md::$DATA", "nicht"),
                           ("alt2/LANGER~1.TXT", "gibt es nicht"), (".git", "nicht"), (".git/config", "nicht"),
                           ("vortraege/pipelining/kern", "nicht"), (tmp.replace("\\", "/"), "nicht"), (None, "Kein Pfad")):
            abgelehnt("Papierkorb %r: abgelehnt" % (rel,), lambda: weg(rel), grund)
        for rel in ("vortraege/pipelining", "vortraege", "vortraege/pipelining/folien.js",
                    "vortraege/pipelining/index.html"):
            abgelehnt("offener Vortrag: %s bleibt" % rel, lambda: weg(rel), "Reiter schließen")
        abgelehnt("Wurzel-Ablage: folien.js des Projekts bleibt", lambda: weg("folien.js", [""])
                  if os.path.exists(os.path.join(projekt, "folien.js")) else
                  (schreiben(os.path.join(projekt, "folien.js"), "x"), weg("folien.js", [""])), "Reiter schließen")
        if junction(os.path.join(projekt, "alt2", "hinaus"), os.path.join(tmp, "draussen2")):
            abgelehnt("eine Junction wird nicht geloescht", lambda: weg("alt2/hinaus"), "Verknüpfung")
            abgelehnt("... und nicht hindurch", lambda: weg("alt2/hinaus/wichtig.txt"), "Verknüpfung")
            pruefe("... ihr Ziel zaehlt in der Rueckfrage nicht mit",
                   A.papierkorb_pruefen("alt2", projekt, offen)["dateien"] == 3)
            os.rmdir(os.path.join(projekt, "alt2", "hinaus"))
        A.sperren_setzen([os.path.join(projekt, "alt2", "tief")])
        abgelehnt("ein Ordner, in dem das Programm liegt", lambda: weg("alt2"), "Programm")
        abgelehnt("... und das Programm selbst", lambda: weg("alt2/tief"), "Programm")
        A.sperren_setzen([])
        if os.name == "nt":
            # Ein Name, den nur die Vorsilbe anlegen kann: geloescht wuerde sein Nachbar (N1)
            vor = "\\\\?\\"
            io.open(vor + os.path.join(projekt, "alt2", "a.md."), "w").close()
            abgelehnt("„a.md.“ gibt es wirklich - trotzdem abgelehnt", lambda: weg("alt2/a.md."), "nicht")
            os.remove(vor + os.path.join(projekt, "alt2", "a.md."))
            lang = vor + os.path.join(projekt, "lang", *["x" * 60] * 5)
            os.makedirs(lang)
            io.open(os.path.join(lang, "tief.txt"), "w").close()
            pruefe("zu lange Pfade zaehlen mit", A.papierkorb_pruefen("lang", projekt, offen)["dateien"] == 1)
            shutil.rmtree(vor + os.path.join(projekt, "lang"))
            pruefe("ob der Papierkorb abgeschaltet ist, laesst sich lesen",
                   A._papierkorb_aus(os.path.splitdrive(projekt)[0]) is False)
        schreiben(os.path.join(projekt, "alt", ".git", "config"), "x")
        was = A.papierkorb_pruefen("alt", projekt, offen)
        pruefe("die Rueckfrage nennt Vortraege und versteckte Ordner darin",
               was["vortraege"] == 1 and was["versteckt"] and not was["vortrag"], was)
        pruefe("bis hierher ist nichts geloescht", not os.listdir(korb) and
               os.path.isfile(os.path.join(tmp, "draussen2", "wichtig.txt")))
        weg("alt2/a.md")
        weg("alt2")
        pruefe("Datei und Ordner sind weg, beides liegt im Papierkorb",
               not os.path.exists(os.path.join(projekt, "alt2")) and len(os.listdir(korb)) == 2, os.listdir(korb))
        pruefe("ein Vortrag, der nicht offen ist, geht", weg("alt/cache")["vortrag"] and
               not os.path.exists(os.path.join(projekt, "alt", "cache")))
        A.PRUEF_PAPIERKORB = None
        if os.name == "nt":
            # Einmal echt: der Papierkorb von Windows - und danach genau diesen
            # Eintrag wieder heraus, sonst laege von jedem Lauf einer dort
            name = os.path.basename(tmp) + "-ä.txt"
            schreiben(os.path.join(projekt, name), "echt")
            weg(name)
            laufwerk = os.path.splitdrive(projekt)[0] + "\\$Recycle.Bin"
            funde = []
            for sid in os.listdir(laufwerk):
                try:
                    for n in os.listdir(os.path.join(laufwerk, sid)):
                        p = os.path.join(laufwerk, sid, n)
                        if n.startswith("$I") and name.encode("utf-16-le") in io.open(p, "rb").read(4096):
                            funde.append(p)
                except OSError:
                    continue
            pruefe("echt: weg aus dem Projekt, wiederherstellbar im Papierkorb von Windows",
                   not os.path.exists(os.path.join(projekt, name)) and len(funde) == 1, funde)
            for p in funde:
                r = os.path.join(os.path.dirname(p), "$R" + os.path.basename(p)[2:])
                pruefe("... mit seinem Inhalt", io.open(r, encoding="utf-8").read() == "echt")
                os.remove(r)
                os.remove(p)

        print("== Kein anderes Modul schreibt in ein Projekt")
        # Ueber den Syntaxbaum, nicht ueber ein Muster: "open(os.path.join(a, b), "w")"
        # endete fuer den regulaeren Ausdruck an der ersten Klammer
        import ast

        def schreibt_hier(baum):
            stellen = []
            for k in ast.walk(baum):
                if not isinstance(k, ast.Call):
                    continue
                f = k.func
                name = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")
                if name in ("open", "fdopen"):
                    modus = k.args[1] if len(k.args) > 1 else next(
                        (kw.value for kw in k.keywords if kw.arg == "mode"), None)
                    if modus is None:
                        continue                       # Vorgabe "r"
                    if isinstance(modus, ast.Constant) and isinstance(modus.value, str) and \
                            not set(modus.value) & set("wax+"):
                        continue
                    stellen.append(k.lineno)
                elif name in ("replace", "rename", "remove", "unlink", "rmdir", "rmtree", "makedirs", "mkdir",
                              "copyfile", "copy", "copy2", "copytree", "move", "link", "symlink",
                              "write_text", "write_bytes", "mkstemp", "chmod"):
                    # str.replace ist kein Dateizugriff - replace zaehlt nur als os.replace
                    if name == "replace" and not (isinstance(f, ast.Attribute) and
                                                  isinstance(f.value, ast.Name) and f.value.id == "os"):
                        continue
                    stellen.append(k.lineno)
            return sorted(stellen)

        erlaubt = {"ablage.py",
                   # schreiben nur in eigene Wegwerf- oder Benutzerordner
                   "schluessel.py", "ki_abo.py", "ki_codex.py", "ki_agy.py", "agy_wache.py", "probelauf.py", "lesen_mcp.py", "dialog.py", "einzeldatei.py",
                   "projekte.py",
                   # das Update: nur LOCALAPPDATA\Slidewright\update, %TEMP% und <Programm>.neu/.alt
                   # neben dem Programmordner - nie in ein Projekt (0.13.0)
                   "update.py", "update_helfer.py"}
        funde = []
        for n in sorted(os.listdir(HIER)):
            if not n.endswith(".py") or n.startswith("pruefe_") or n in erlaubt:
                continue
            quelle = io.open(os.path.join(HIER, n), encoding="utf-8").read()
            zeilen = quelle.splitlines()
            for nr in schreibt_hier(ast.parse(quelle)):
                if "# ablage: kein Projekt" not in zeilen[nr - 1]:
                    funde.append("%s:%d" % (n, nr))
        pruefe("Schreibaufrufe nur in ablage.py (und Benutzerordner)", not funde, funde)
        probe = ast.parse('with open(os.path.join(o, "folien.js"), "w") as f: pass\n'
                          'open(p, "r+")\nopen(p, m)\nopen(p, mode="wb")\nopen(p)\nopen(p, "rb")\n'
                          'pathlib.Path(p).write_text("x")\nshutil.move(a, b)\nos.makedirs(d)\n"a".replace("a", "b")\n')
        pruefe("die Pruefung erkennt, was der Ausdruck uebersah, und laesst Lesen durch",
               schreibt_hier(probe) == [1, 2, 3, 4, 7, 8, 9], schreibt_hier(probe))
    finally:
        A.projekt_setzen(None)
        shutil.rmtree(tmp, ignore_errors=True)
    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not FEHLER else "%d fehlgeschlagen" % len(FEHLER)))
    return 1 if FEHLER else 0


if __name__ == "__main__":
    sys.exit(main())
