"""pruefe_blatt.py -- Arbeitsblaetter (29. November 2026).

    python werkstatt/test/pruefe_blatt.py

Drei Teile, Urteil nach Rueckgabewert:

1. Ohne Browser: die Form von blatt.js (nur JSON zwischen den Klammern),
   die Schuelerfassung (jede Loesung weg), blatt.html anlegen, der Export.
2. Im Browser: kern/arbeitsblatt.js setzt ein Blatt auf A4 - beide
   Fassungen mit denselben Umbruechen, Befunde fuer Ueberlauf und eine zu
   lange Loesung, Text bleibt Text, keine Anfrage ins Netz; die
   veroeffentlichte Schuelerfassung enthaelt keine einzige Loesung.
3. Die Werkstatt: Ansicht oeffnen, im Chat ein Blatt bestellen (nachgebautes
   SDK), Karte, Uebernehmen bis auf die Platte, Veroeffentlichen.
"""

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.parse

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))
sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
sys.path.insert(0, HIER)

from cdp import Browser          # noqa: E402
import ablage as A               # noqa: E402
import einzeldatei as E          # noqa: E402

fehler = 0


def pruefe(name, ok, zusatz=""):
    global fehler
    if not ok:
        fehler += 1
    print("%s %-70s %s" % ("OK  " if ok else "FEHL", name, "" if ok else "-> " + str(zusatz)[:220]))


def url(pfad, frage="", anker=""):
    return "file:///" + pfad.replace("\\", "/").replace(" ", "%20") + frage + anker


# Ein Blatt wie die echten (Arbeitsblatt_04_Interrupts): jede Aufgabenart einmal
BLATT = {
    "fassung": 1,
    "kopf": {"kicker": "Mikroelektronik · Skript 04", "titel": "Interrupts & ISR",
             "untertitel": "Reagieren statt dauernd fragen"},
    "lernziele": ["Ich weiß, was ein **Interrupt** ist.", "Ich schreibe eine ISR.", "Ich nutze `volatile` richtig."],
    "wichtig": "Ein Interrupt unterbricht das Hauptprogramm bei einem Ereignis. `sei()` erlaubt, `cli()` sperrt.",
    "aufgaben": [
        {"typ": "tabelle", "titel": "Begriffe", "sozialform": "einzel", "minuten": 7, "quellen": ["Folie 2"],
         "kopf": ["Begriff", "Bedeutung"],
         "zeilen": [["**ISR**", "[[Interrupt Service Routine]]"], ["I-Bit", "[[globale Freigabe]]"]]},
        {"typ": "reihenfolge", "titel": "Ablauf eines Interrupts", "sozialform": "partner", "minuten": 5,
         "quellen": ["Folie 3"], "schritte": ["ISR läuft", "Ereignis tritt ein", "Rücksprung", "Sprung über den Vektor"],
         "loesung": [3, 1, 4, 2]},
        {"typ": "luecken", "titel": "Code ergänzen", "sozialform": "einzel", "minuten": 6, "quellen": ["Folie 4"],
         "als": "code", "text": "[[volatile]] uint8_t zaehler;\nISR(INT0_vect) { zaehler++; }\nint main(void) { [[sei]](); }",
         "woerter": ["volatile", "sei", "cli"]},
        {"typ": "auswahl", "titel": "Richtig oder falsch?", "sozialform": "einzel", "minuten": 3, "quellen": ["Folie 2"],
         "mehrere": True, "optionen": [{"text": "Eine ISR hat keine Parameter.", "loesung": True},
                                        {"text": "cli() erlaubt Interrupts.", "loesung": False}]},
        {"typ": "frage", "titel": "Nachdenken", "sozialform": "gruppe", "minuten": 8, "quellen": ["Folie 5"],
         "teile": [{"text": "Warum muss zaehler volatile sein?", "zeilen": 3,
                    "loesung": "Sonst darf der Compiler den Wert in einem Register halten und sieht die Änderung der ISR nie."},
                   {"text": "Die Vektor-Tabelle liegt im [[Flash]].", "zeilen": 0, "loesung": ""}]}
    ],
    "mitnehmen": ["Interrupt statt Polling: die CPU fragt nicht dauernd."]
}
# Fassung 2 (29. November 2026): Teile, Bauteile, Code, Zuordnen, Kaesten - das OOP-Blatt, wie es sein soll
UML = "abstract class Charakter {\n  + Name : string\n  + Gesundheit : int\n  + {abstract} Angreifen(ziel : Charakter)\n}\nclass Krieger {\n  - ruestung : int\n  + Angreifen(ziel : Charakter)\n}\nCharakter <|-- Krieger"
BLATT2 = {
    "fassung": 2,
    "kopf": {"kicker": "POS · OOP", "titel": "Vererbung in C#", "untertitel": "Vom UML zum Code"},
    "lernziele": ["Ich lese ein Klassendiagramm.", "Ich übersetze UML in C#.", "Ich unterscheide geerbt und eigen."],
    "kaesten": [{"art": "wichtig", "text": "**Dreieck** = ist ein. Die Unterklasse erbt alles Öffentliche."}],
    "aufgaben": [
        {"titel": "Vom Diagramm zum Code", "sozialform": "einzel", "minuten": 12, "quellen": ["Folie 4"],
         "anleitung": "Sieh dir das Diagramm an und ergänze den Code.",
         "teile": [
             {"typ": "abbildung", "bauteil": "klassen", "optionen": {"plantuml": UML}, "unter": "Charakter und Krieger"},
             {"typ": "code", "sprache": "cs", "woerter": ["abstract", "override", ":"],
              "text": "public [[abstract]] class Charakter\n{\n    public string Name { get; set; }  // Name\n    public abstract void Angreifen(Charakter ziel);\n}\n\npublic class Krieger [[:]] Charakter\n{\n    private int ruestung = 10;\n    public [[override]] void Angreifen(Charakter ziel) { }\n}"},
             {"typ": "frage", "text": "Warum ist Charakter abstrakt?", "zeilen": 2,
              "loesung": "Weil es keinen Charakter an sich gibt - nur Krieger, Heiler …"}]},
        {"titel": "Begriffe zuordnen", "sozialform": "partner", "minuten": 6, "quellen": ["Folie 2"],
         "teile": [
             {"typ": "zuordnen", "links": ["abstract", "override", "private"],
              "rechts": ["nur in der eigenen Klasse sichtbar", "ersetzt eine geerbte Methode", "kann nicht instanziert werden",
                         "statisch"], "loesung": [2, 1, 0]},
             {"typ": "kasten", "art": "tipp", "text": "Ein Ablenker rechts bleibt übrig."}]},
        {"titel": "Der Automat entscheidet", "sozialform": "einzel", "minuten": 5, "quellen": ["Folie 6"],
         "teile": [
             {"typ": "abbildung", "bauteil": "automat", "zeigen": 0, "loesung": {"zeigen": "ende"},
              "optionen": {"zustaende": [{"id": "A", "start": True, "ende": True}, {"id": "B"}],
                           "uebergaenge": [{"von": "A", "zeichen": "1", "nach": "B"}, {"von": "B", "zeichen": "1", "nach": "A"}],
                           "eingabe": "11"}},
             {"typ": "auswahl", "mehrere": False, "optionen": [{"text": "angenommen", "loesung": True},
                                                               {"text": "abgelehnt", "loesung": False}]}]}
    ],
    "mitnehmen": ["Erst das Diagramm lesen, dann coden."],
    "selbst": True
}
LOESUNGEN = ["Interrupt Service Routine", "globale Freigabe", "volatile]]", "Sonst darf der Compiler", "Flash"]


def teil_ohne_browser(tmp):
    print("== blatt.js: Form, Schuelerfassung, Anlegen, Export")
    t = A.blatt_text(BLATT)
    pruefe("die kanonische Form wird angenommen", A.blatt_text_pruefen(t) == BLATT)
    for name, boese in [
        ("Code nach dem Objekt", t.replace("});", "}); alert(1);")),
        ("Code statt JSON", "/* slidewright:blatt 1 */\nBLATT.setze((function(){return {}})());\n"),
        ("zwei Aufrufe", t + "BLATT.setze({});\n"),
        ("ohne Kopf", t.replace("/* slidewright:blatt 1 */\n", "")),
        ("Kopf mit anderer Fassung", t.replace("blatt 1", "blatt 2")),
        ("ein Array statt Objekt", "/* slidewright:blatt 1 */\nBLATT.setze([]);\n"),
        ("JSON mit Kommentar", t.replace('"fassung": 1', '"fassung": 1 /* x */')),
        ("zu gross", "/* slidewright:blatt 1 */\nBLATT.setze({\"x\": \"" + "a" * A.BLATT_GROESSE + "\"});\n"),
    ]:
        try:
            A.blatt_text_pruefen(boese)
            pruefe("abgelehnt: " + name, False, "angenommen")
        except A.AblageFehler:
            pruefe("abgelehnt: " + name, True)
    for name, boese in [
        ("__proto__ oben", t.replace('"fassung": 1', '"__proto__": {"wichtig": "Antwort B"}, "fassung": 1')),
        ("__proto__ in einer Aufgabe", t.replace('"typ": "tabelle"', '"__proto__": {"anleitung": "x"}, "typ": "tabelle"')),
    ]:
        try:
            A.blatt_text_pruefen(boese)
            pruefe("abgelehnt (sicherheits-pruefer 0.8.0, M1): " + name, False, "angenommen")
        except A.AblageFehler:
            pruefe("abgelehnt (sicherheits-pruefer 0.8.0, M1): " + name, True)
    pruefe("CRLF und kein Zeilenende am Schluss gehen",
           A.blatt_text_pruefen(t.replace("\n", "\r\n")) == BLATT and A.blatt_text_pruefen(t.rstrip("\n")) == BLATT)
    s = A.ohne_loesung(BLATT)
    roh = json.dumps(s, ensure_ascii=False)
    pruefe("Schuelerfassung: kein Feld loesung mehr", '"loesung"' not in roh)
    pruefe("Schuelerfassung: keine einzige Loesung im Text",
           not any(x.replace("]]", "") in roh for x in LOESUNGEN if x not in ("volatile]]",)) and "[[volatile]]" not in roh, roh[:300])
    pruefe("Schuelerfassung: Luecken behalten ihre Laenge",
           "[[" + "_" * len("Interrupt Service Routine") + "]]" in roh and "[[____]]" in roh.replace("[[_____]]", ""))
    pruefe("... und die Wortkastenwoerter bleiben (sie sind keine Loesung)", '"volatile", "sei", "cli"' in roh)

    projekt = os.path.join(tmp, "projekt")
    shutil.copytree(os.path.join(WURZEL, "kern"), os.path.join(projekt, "kern"))
    v = os.path.join(projekt, "vortraege", "isr")
    os.makedirs(v)
    shutil.copyfile(os.path.join(WURZEL, "vorlage", "folien.js"), os.path.join(v, "folien.js"))
    with io.open(os.path.join(WURZEL, "vorlage", "index.html"), encoding="utf-8") as f:
        index = f.read().replace("'../kern/", "'kern/").replace('"../kern/', '"kern/')
    with io.open(os.path.join(v, "index.html"), "w", encoding="utf-8") as f:
        f.write(index)
    shutil.copytree(os.path.join(WURZEL, "kern"), os.path.join(v, "kern"))
    A.projekt_setzen(projekt)
    pruefe("blatt.html wird angelegt", A.blatt_anlegen(v, WURZEL) is True)
    html = io.open(os.path.join(v, "blatt.html"), encoding="utf-8").read()
    pruefe("... und laedt kern/ so wie die index.html", "'kern/arbeitsblatt.js'" in html and "../kern/" not in html)
    with io.open(os.path.join(v, "blatt.html"), "w", encoding="utf-8") as f:
        f.write(html + "<!-- eigene Aenderung -->")
    pruefe("eine vorhandene blatt.html bleibt", A.blatt_anlegen(v, WURZEL) is False and
           "eigene Aenderung" in io.open(os.path.join(v, "blatt.html"), encoding="utf-8").read())
    # Die erste Vorlage (0.8.x, ohne Bauteile) wird ersetzt - byte-genau, auch mit CRLF
    # (als Datei, nicht ueber git show: CI checkt flach aus, und die Historie wurde umgeschrieben)
    with open(os.path.join(WURZEL, "werkstatt", "test", "kompat", "blatt_alt.html"), "rb") as f:
        alt = f.read().replace(b"'../kern/", b"'kern/")
    assert alt, "werkstatt/test/kompat/blatt_alt.html fehlt"
    for name, inhalt in (("LF", alt), ("CRLF", alt.replace(b"\n", b"\r\n"))):
        with open(os.path.join(v, "blatt.html"), "wb") as f:
            f.write(inhalt)
        pruefe("die alte Vorlage (" + name + ") wird durch die neue ersetzt", A.blatt_anlegen(v, WURZEL) is True and
               "kern/bauteile.js" in io.open(os.path.join(v, "blatt.html"), encoding="utf-8").read())
    with io.open(os.path.join(v, "blatt.html"), "w", encoding="utf-8") as f:
        f.write(html + "<!-- eigene Aenderung -->")
    # sicherheits-pruefer 0.9.0, N2: ohne bauteile.js im kern/ ein Satz statt einer weissen Seite
    os.rename(os.path.join(v, "kern", "bauteile.js"), os.path.join(v, "kern", "bauteile.weg"))
    try:
        A.blatt_seite(v, WURZEL)
        pruefe("veraltetes kern/: blatt_seite sagt es", False)
    except A.AblageFehler as e:
        pruefe("veraltetes kern/: blatt_seite sagt es", "kern/ aktualisieren" in str(e), str(e))
    os.rename(os.path.join(v, "kern", "bauteile.weg"), os.path.join(v, "kern", "bauteile.js"))
    A.schreiben(v, "blatt.js", t)
    pruefe("blatt.js darf geschrieben werden", os.path.isfile(os.path.join(v, "blatt.js")))
    A.schreiben(v, ".slidewright/verlauf/20261129-120000-000-blatt.txt", t)
    for rel in ("blatt.html", "blatt.json", "Blatt.js", ".slidewright/verlauf/x-blatt.txt"):
        try:
            A.schreiben(v, rel, "x")
            pruefe("nicht schreibbar: " + rel, False, "geschrieben")
        except A.AblageFehler:
            pruefe("nicht schreibbar: " + rel, True)
    pruefe("kern/ aktualisieren nimmt die zwei Blatt-Dateien mit",
           "arbeitsblatt.js" in A.KERN_DATEIEN and "arbeitsblatt.css" in A.KERN_DATEIEN)
    for zusatz in ("-arbeitsblatt", "-loesung"):
        pruefe("Name " + zusatz, A.veroeffentlicht_name(v, zusatz) == "isr" + zusatz + ".html")
    try:
        A.veroeffentlicht_name(v, "-x")
        pruefe("ein fremder Zusatz wird abgelehnt", False)
    except A.AblageFehler:
        pruefe("ein fremder Zusatz wird abgelehnt", True)
    e = E.bauen(v, "blatt.html", {"blatt.js": A.blatt_text(A.ohne_loesung(BLATT))}, "isr-arbeitsblatt.html")
    pruefe("Export der Schuelerfassung: eingebettet, mit Marke", e["name"] == "isr-arbeitsblatt.html" and
           E.MARKE in e["html"][:600] and "kern/arbeitsblatt.js" in e["eingebettet"], e["eingebettet"])
    daten = e["html"].split("/* blatt.js */", 1)[-1].split("</script>", 1)[0]
    pruefe("... ohne eine einzige Loesung", "BLATT.setze(" in daten and not any(x in e["html"] for x in
           ("Interrupt Service Routine", "globale Freigabe", "Sonst darf der Compiler", "[[Flash]]")) and
           '"loesung"' not in daten, daten[:200])
    # Eine blatt.html, die blatt.js anders laedt: Die Schuelerfassung wird nie
    # aus ihr gebaut, und ein ersetzen, das nicht greift, ist ein Fehler (M2)
    for name, seite in [("./blatt.js", A.blatt_seite(v, WURZEL).replace("'blatt.js'", "'./blatt.js'")),
                        ("Blatt.js", A.blatt_seite(v, WURZEL).replace("'blatt.js'", "'Blatt.js'"))]:
        try:
            E.bauen(v, "blatt.html", {"blatt.js": A.blatt_text(A.ohne_loesung(BLATT))}, seite_text=seite)
            pruefe("ersetzen greift nicht (" + name + "): abgelehnt", False, "gebaut")
        except E.ExportFehler:
            pruefe("ersetzen greift nicht (" + name + "): abgelehnt", True)
    lang = dict(BLATT, wichtig="x")
    lang = json.loads(json.dumps(lang))
    lang["aufgaben"][0]["zeilen"][0][1] = "[[" + "a" * 401 + "]]"
    pruefe("eine Luecke ueber 400 Zeichen gilt als offen (sicherheits-pruefer 0.8.2, N1)",
           A.offene_luecke(lang).startswith("[[aaa") and A.offene_luecke(BLATT) == "")
    pruefe("die Seite fuer das Blatt kommt aus der Vorlage, kern/ wie die index.html",
           "'kern/arbeitsblatt.js', 'blatt.js'" in A.blatt_seite(v, WURZEL))
    pruefe("die Loesungswoerter fuer die Gegenprobe", set(A.loesungen(BLATT)) >=
           {"Interrupt Service Routine", "globale Freigabe", "volatile", "sei", "Flash"} and
           "____" not in "".join(A.loesungen(A.ohne_loesung(BLATT))))
    os.makedirs(os.path.join(os.path.dirname(v), "blatt"))
    for d in ("index.html", "folien.js"):
        shutil.copyfile(os.path.join(v, d), os.path.join(os.path.dirname(v), "blatt", d))
    try:
        A.veroeffentlicht_name(os.path.join(os.path.dirname(v), "blatt"))
        pruefe("ein Vortrag namens blatt veroeffentlicht nie als blatt.html (N2)", False)
    except A.AblageFehler:
        pruefe("ein Vortrag namens blatt veroeffentlicht nie als blatt.html (N2)", True)
    shutil.rmtree(os.path.join(os.path.dirname(v), "blatt"))
    return v


SEITE_TEST = """<!doctype html><html lang="de"><head><meta charset="utf-8">
<link rel="stylesheet" href="kern/arbeitsblatt.css"></head><body><main id="blatt"></main>
<script src="kern/arbeitsblatt.js"></script></body></html>"""


def teil_im_browser(tmp, v):
    print("")
    print("== Gesetzt im Browser: A4, zwei Fassungen, Befunde")
    with Browser(breite=1100, hoehe=900) as b:
        b.netz_mitschreiben()
        seite = os.path.join(v, "blatt.html")
        b.oeffnen(url(seite, "?pruefen"))
        b.warte("document.getElementById('pruefbefund')", 15)
        bf = json.loads(b.js("document.getElementById('pruefbefund').textContent"))
        pruefe("Schuelerfassung: gesetzt, ohne Befund", bf["seiten"] >= 1 and not bf["fehler"] and not bf["ueberlauf"], bf)
        pruefe("... keine Loesung sichtbar, keine im DOM",
               b.js("document.querySelectorAll('.bl-sol').length") == 0 and
               "Interrupt Service Routine" not in b.js("document.body.innerHTML"))
        pruefe("... die Quelle steht unsichtbar (gleiche Hoehe wie in der Loesung)",
               b.js("getComputedStyle(document.querySelector('.bl-quelle')).visibility") == "hidden")
        umbruch = b.js("Array.prototype.map.call(document.querySelectorAll('.bl-seite'), function (s) {"
                       " return Array.prototype.map.call(s.querySelectorAll('.bl-aufgabe'), function (a) { return a.dataset.nr; }).join(','); })")
        hoehen = b.js("Array.prototype.map.call(document.querySelectorAll('.bl-aufgabe'), function (a) { return a.offsetHeight; })")
        b.oeffnen(url(seite, "?pruefen&neu", "#loesung"))
        b.warte("document.getElementById('pruefbefund')", 15)
        bf2 = json.loads(b.js("document.getElementById('pruefbefund').textContent"))
        pruefe("Loesung: gesetzt, Stempel, Loesungen in Rot", bf2["seiten"] == bf["seiten"] and
               b.js("!!document.querySelector('.bl-stempel')") and b.js("document.querySelectorAll('.bl-sol').length") >= 6, bf2)
        pruefe("... dieselben Umbrueche wie das Blatt",
               b.js("Array.prototype.map.call(document.querySelectorAll('.bl-seite'), function (s) {"
                    " return Array.prototype.map.call(s.querySelectorAll('.bl-aufgabe'), function (a) { return a.dataset.nr; }).join(','); })")
               == umbruch, umbruch)
        pruefe("... und jede Aufgabe gleich hoch",
               b.js("Array.prototype.map.call(document.querySelectorAll('.bl-aufgabe'), function (a) { return a.offsetHeight; })")
               == hoehen, hoehen)
        pruefe("... Reihenfolge, Ankreuzen, Quelle: alles da",
               "3" in b.js("document.querySelector('.bl-reihe .bl-sol').textContent") and
               b.js("document.querySelectorAll('.bl-box.bl-an').length") == 1 and
               b.js("getComputedStyle(document.querySelector('.bl-quelle')).visibility") == "visible")
        fremd = [u for u in b.anfragen if not u.startswith(("file:", "data:"))]
        pruefe("keine Anfrage ins Netz", not fremd, fremd)
        pruefe("A4: 210 mm breit", abs(b.js("document.querySelector('.bl-seite').getBoundingClientRect().width") - 793.7) < 2)

        # Grenzen und Befunde, mit dem Renderer allein
        test = os.path.join(tmp, "test.html")
        shutil.copytree(os.path.join(WURZEL, "kern"), os.path.join(tmp, "kern"))
        with io.open(test, "w", encoding="utf-8") as f:
            f.write(SEITE_TEST)
        b.oeffnen(url(test))
        b.warte("window.BLATT", 10)
        b.js("window.GUT = " + json.dumps(BLATT))

        def p(aenderung):
            return b.js("(function(){var b = JSON.parse(JSON.stringify(GUT)); %s; return BLATT.pruefen(b);})()" % aenderung)
        pruefe("das Beispiel ist fehlerfrei", p("") == [], p(""))
        faelle = [
            ("Loesung im Titel einer Aufgabe ([[ ]] verboten)", "b.aufgaben[0].titel = 'Begriffe [[ISR]]'", "nur in Tabellenzellen"),
            ("Loesung in der Anleitung", "b.aufgaben[0].anleitung = 'Tipp: [[ISR]]'", "nur in Tabellenzellen"),
            ("Tabelle ohne Luecke", "b.aufgaben[0].zeilen = [['a', 'b']]", "keine Lücke"),
            ("Zeile mit zu wenig Zellen", "b.aufgaben[0].zeilen.push(['nur eine'])", "braucht 2 Zellen"),
            ("[[ offen", "b.aufgaben[2].text = '[[volatile x'", "[[ ohne ]]"),
            ("Reihenfolge schon sortiert", "b.aufgaben[1].loesung = [1, 2, 3, 4]", "schon in der richtigen"),
            ("Reihenfolge keine Permutation", "b.aufgaben[1].loesung = [1, 1, 2, 3]", "genau einmal"),
            ("Auswahl ohne richtige", "b.aufgaben[3].optionen[0].loesung = false", "keine Option ist richtig"),
            ("Auswahl: eine, aber zwei richtig", "b.aufgaben[3].mehrere = false; b.aufgaben[3].optionen[1].loesung = true", "mehrere ist false"),
            ("Aufgabe ohne Quelle (Regel 5)", "b.aufgaben[0].quellen = []", "Regel 5"),
            ("unbekannter Typ", "b.aufgaben[0].typ = 'zeichnen'", "typ muss"),
            ("unbekanntes Feld", "b.aufgaben[0].farbe = 'rot'", "unbekanntes Feld"),
            ("Frage ohne Zeilen und ohne Luecke", "b.aufgaben[4].teile[1].text = 'Wo?'", "braucht der Text eine Lücke"),
            ("Luecke ohne Loesung", "b.aufgaben[2].text = 'x [[]] y'", "ohne Lösung"),
            ("minuten 0", "b.aufgaben[0].minuten = 0", "minuten ist eine ganze Zahl"),
            ("keine Aufgabe", "b.aufgaben = []", "mindestens eine"),
            ("Reihenfolge mit einem Schritt", "b.aufgaben[1].schritte = ['a']; b.aufgaben[1].loesung = [1]", "mindestens zwei"),
            ("Auswahl mit einer Option", "b.aufgaben[3].optionen = [b.aufgaben[3].optionen[0]]", "mindestens zwei"),
            ("__proto__ als Feld (M1)", "b = JSON.parse(JSON.stringify(b).replace('{', '{\"__proto__\": {\"wichtig\": \"B\"}, '))",
             "unbekanntes Feld „__proto__“"),
            ("constructor als Feld (M1)", "b.constructor = 'Loesung'", "unbekanntes Feld „constructor“"),
            ("toString in einer Aufgabe (M1)", "b.aufgaben[0].toString = 'x'", "unbekanntes Feld „toString“"),
        ]
        for name, aenderung, erwartet in faelle:
            f = p(aenderung)
            pruefe("Befund: " + name, any(erwartet in x for x in f), f)
        # Keine Laengen- und Mengengrenzen mehr (Nutzer, 29. November 2026)
        frei = p("b.aufgaben[0].titel = new Array(300).join('x'); b.aufgaben[0].kopf = ['a','b','c','d','e','f','g'];"
                 " b.aufgaben[0].kopf[1] = new Array(200).join('k'); b.aufgaben[0].zeilen = [];"
                 " for (var i = 0; i < 20; i++) b.aufgaben[0].zeilen.push(['x', '[[y]]', 'c', 'd', 'e', 'f', 'g']);"
                 " b.lernziele = ['a', 'b', 'c', 'd', 'e']; b.mitnehmen = new Array(9).join('m,').split(',');"
                 " b.aufgaben[4].teile[0].zeilen = 30; b.aufgaben[4].teile[0].loesung = new Array(2000).join('l');"
                 " b.aufgaben[2].woerter = new Array(40).join('w,').split(',').slice(0, 30);"
                 " while (b.aufgaben.length < 15) b.aufgaben.push(JSON.parse(JSON.stringify(b.aufgaben[3])))")
        pruefe("lange Titel, viele Spalten, Zeilen, Lernziele, Aufgaben: keine Grenze", frei == [], frei)
        pruefe("ein langer Fragetext und eine lange Anleitung gehen (keine 400 mehr)",
               p("b.aufgaben[4].teile[0].text = new Array(1500).join('x'); b.aufgaben[4].anleitung = new Array(1200).join('y')") == [])
        pruefe("die Beschreibung fuers Modell nennt keine Grenzen und verbietet Strich-Diagramme",
               "≤" not in b.js("BLATT.beschreibung()") and "NIE ein Diagramm aus Strichen" in b.js("BLATT.beschreibung()"))
        import time as _t
        t0 = _t.time()
        lang = p("b.aufgaben[4].teile[0].text = new Array(29000).join('[')")
        pruefe("29 000 offene [ in einem Fragetext: Befund, schnell (sicherheits-pruefer 0.8.1, N3)",
               any("[[ ohne ]]" in x for x in lang) and _t.time() - t0 < 1.0, (_t.time() - t0, lang[:1]))
        pruefe("12 Aufgaben gehen", p("while (b.aufgaben.length < 12) b.aufgaben.push(b.aufgaben[0])") == [])
        frei = b.js("(function(){var w=document.getElementById('blatt'); var b=JSON.parse(JSON.stringify(GUT));"
                    " b.kopf.titel='<script>BOESE=1<\\/script><img src=x onerror=\"BOESE=2\">';"
                    " b.aufgaben[0].zeilen[0][0]='<b onclick=x>**fett**</b> `code`';"
                    " var r=BLATT.rendern(w,b,{loesung:true});"
                    " return [w.querySelectorAll('script,img,[onclick]').length, !!window.BOESE,"
                    " w.querySelector('.bl-tabelle td').innerHTML];})()")
        b.ruhe(0.3)
        pruefe("Text bleibt Text: kein Skript, kein Bild, kein Handler", frei[0] == 0 and not frei[1] and
               not b.js("!!window.BOESE"), frei)
        pruefe("... nur **fett** und `code` werden Auszeichnung", "<b>fett</b>" in frei[2] and "<code>code</code>" in frei[2],
               frei[2])
        gross = b.js("(function(){var w=document.getElementById('blatt'); var b=JSON.parse(JSON.stringify(GUT));"
                     " b.aufgaben[0].typ='luecken'; b.aufgaben[0].als='code'; delete b.aufgaben[0].kopf; delete b.aufgaben[0].zeilen;"
                     " b.aufgaben[0].text='[[volatile]] ' + new Array(130).join('x\\n');"
                     " return BLATT.rendern(w,b,{loesung:false});})()")
        pruefe("Befund: eine Aufgabe groesser als eine Seite", 1 in gross["ueberlauf"], gross)
        lang = b.js("(function(){var w=document.getElementById('blatt'); var b=JSON.parse(JSON.stringify(GUT));"
                    " b.aufgaben[4].teile[0].zeilen=1; b.aufgaben[4].teile[0].loesung=new Array(60).join('lang ');"
                    " return BLATT.rendern(w,b,{loesung:true});})()")
        pruefe("Befund: die Loesung passt nicht in ihre Zeilen", 5 in lang["zuViel"], lang)
        viele = b.js("(function(){var w=document.getElementById('blatt'); var b=JSON.parse(JSON.stringify(GUT));"
                     " b.aufgaben.forEach(function(a){a.neueSeite=true;}); return BLATT.rendern(w,b,{loesung:false});})()")
        pruefe("neueSeite bricht um", viele["seiten"] >= 5, viele)
        pruefe("mehr als 4 Seiten: kein Befund mehr", not viele["fehler"], viele)
        oh = b.js("JSON.stringify(BLATT.ohneLoesung(GUT))")
        b.js("var s = document.createElement('script'); s.src = '" +
             url(os.path.join(WURZEL, "werkstatt", "kern", "folien_quelle.js")) + "'; s.async = false; document.head.appendChild(s);"
             "var s2 = document.createElement('script'); s2.src = '" +
             url(os.path.join(WURZEL, "werkstatt", "ki", "ki.js")) + "'; s2.async = false; document.head.appendChild(s2);")
        b.warte("window.KI && KI.zeilenDiff", 10)
        import time as _t
        t0 = _t.time()
        gross = b.js("(function(){var a=[];for(var i=0;i<16000;i++)a.push('zeile '+i);var alt=a.join('\\n');"
                     "a[8000]='geaendert';var d=KI.zeilenDiff(alt,a.join('\\n'));"
                     "return [d.length, d.filter(function(z){return z.art!==' ';}).map(function(z){return z.art+z.text;})];})()")
        pruefe("Zeilendiff: 16 000 Zeilen, eine geaendert - schnell und genau (sicherheits-pruefer 0.8.2, M1)",
               _t.time() - t0 < 2 and gross[0] == 16001 and gross[1] == ["-zeile 8000", "+geaendert"], (_t.time() - t0, gross[1][:4]))
        ganz = b.js("(function(){var a=[],b=[];for(var i=0;i<3000;i++){a.push('a'+i);b.push('b'+i);}"
                    "var d=KI.zeilenDiff(a.join('\\n'),b.join('\\n'));return [d.length, d[0].art, d[d.length-1].art];})()")
        pruefe("Zeilendiff: zu gross fuer die Tabelle - alles weg, alles neu", ganz == [6000, "-", "+"], ganz)
        pruefe("BLATT.ohneLoesung (JS) wie ohne_loesung (Python)",
               json.loads(oh) == A.ohne_loesung(BLATT), oh[:200])
        pruefe("die Schuelerfassung laesst sich setzen (fehlende Loesungen mit Absicht)",
               b.js("BLATT.pruefen(BLATT.ohneLoesung(GUT), true).length") == 0 and
               b.js("BLATT.pruefen(BLATT.ohneLoesung(GUT)).length") > 0)
        pruefe("keine Ausnahme", not b.ausnahmen, b.ausnahmen)

        teil_v2(b, tmp, v)

        # Die veroeffentlichten Dateien, allein in einem leeren Ordner
        allein = os.path.join(tmp, "allein")
        os.makedirs(allein)
        for zusatz, inhalt in (("-arbeitsblatt", A.blatt_text(A.ohne_loesung(BLATT))),
                               ("-loesung", A.blatt_text(BLATT) + "BLATT.loesungZeigen();\n")):
            e = E.bauen(v, "blatt.html", {"blatt.js": inhalt})
            with io.open(os.path.join(allein, "isr" + zusatz + ".html"), "w", encoding="utf-8") as f:
                f.write(e["html"])
        b.anfragen[:] = []
        b.oeffnen(url(os.path.join(allein, "isr-arbeitsblatt.html")))
        b.warte("document.querySelector('.bl-seite')", 10)
        pruefe("veroeffentlicht, Schuelerfassung: laeuft allein, ohne Loesung",
               b.js("document.querySelectorAll('.bl-sol').length") == 0 and
               "Interrupt Service Routine" not in b.js("document.documentElement.outerHTML"))
        b.oeffnen(url(os.path.join(allein, "isr-loesung.html")))
        b.warte("document.querySelector('.bl-seite')", 10)
        pruefe("veroeffentlicht, Loesung: zeigt sie ohne #loesung",
               b.js("document.querySelectorAll('.bl-sol').length") >= 6 and b.js("!!document.querySelector('.bl-stempel')"))
        fremd = [u for u in b.anfragen if not u.startswith(("file:", "data:"))]
        pruefe("... und fragt niemanden im Netz", not fremd, fremd)


SEITE_V2 = """<!doctype html><html lang="de"><head><meta charset="utf-8">
<link rel="stylesheet" href="kern/arbeitsblatt.css"></head><body><main id="blatt"></main>
<script src="kern/helfer.js"></script><script src="kern/bauteile.js"></script>
<script src="kern/arbeitsblatt.js"></script></body></html>"""


def teil_v2(b, tmp, v):
    print("")
    print("== Fassung 2: Teile, Bauteile, Code, Zuordnen, Kaesten")
    test = os.path.join(tmp, "test2.html")
    with io.open(test, "w", encoding="utf-8") as f:
        f.write(SEITE_V2)
    b.oeffnen(url(test))
    b.warte("window.BLATT && window.BAUTEIL", 10)
    b.js("window.V2 = " + json.dumps(BLATT2))
    pruefe("das Beispiel der Fassung 2 ist fehlerfrei", b.js("BLATT.pruefen(V2)") == [], b.js("BLATT.pruefen(V2)"))

    def p(aenderung):
        return b.js("(function(){var b = JSON.parse(JSON.stringify(V2)); %s; return BLATT.pruefen(b);})()" % aenderung)
    faelle = [
        ("ASCII-UML im Code", "b.aufgaben[0].teile[1].text = '+-----+\\n| A   |\\n+-----+\\n  /_\\\\\\n'", "Zeichnung aus Strichen"),
        ("Bauteil, das nicht auf Papier taugt", "b.aufgaben[0].teile[0].bauteil = 'qlernen'", "bauteil ist eines von"),
        ("Bauteil mit falschen Optionen", "b.aufgaben[0].teile[0].optionen = {plantuml: 'class A {'}", "klassen:"),
        ("Loesung einer Abbildung mit anderen Optionen", "b.aufgaben[2].teile[0].loesung = {optionen: {}}", "nur { \"zeigen\""),
        ("[[ ]] in den Optionen einer Abbildung", "b.aufgaben[0].teile[0].optionen.plantuml = 'class [[A]]'", "[[ ]] gibt es nur"),
        ("zuordnen: Stelle ausserhalb", "b.aufgaben[1].teile[0].loesung = [0, 1, 7]", "die Stelle (ab 0)"),
        ("zuordnen: zu wenige links", "b.aufgaben[1].teile[0].links = ['a']", "mindestens zwei"),
        ("Kasten mit Loesung", "b.aufgaben[1].teile[1].text = 'die Antwort ist [[B]]'", "[[ ]] gibt es nur"),
        ("unbekannte Sprache", "b.aufgaben[0].teile[1].sprache = 'cobol'", "sprache ist eine von"),
        ("Aufgabe ohne Teile", "b.aufgaben[1].teile = []", "mindestens einer"),
        ("unbekannter Teil", "b.aufgaben[1].teile[0].typ = 'malen'", "typ muss"),
    ]
    for name, aenderung, erwartet in faelle:
        f = p(aenderung)
        pruefe("Befund v2: " + name, any(erwartet in x for x in f), f)
    pruefe("v1 wird zu v2: dieselben Aufgaben, frage-Teile einzeln, wichtig als Kasten",
           b.js("(function(){var v=BLATT.aufV2(%s); return [v.fassung, v.aufgaben.length, v.aufgaben[4].teile.length, "
                "v.kaesten[0].art, v.aufgaben[2].teile[0].typ];})()" % json.dumps(BLATT)) == [2, 5, 2, "wichtig", "code"])
    oh = b.js("JSON.stringify(BLATT.ohneLoesung(V2))")
    pruefe("Schuelerfassung v2: kein loesung, Abbildung ohne Loesungsstand, keine Luecke gefuellt",
           '"loesung"' not in oh and "[[abstract]]" not in oh and json.loads(oh) == A.ohne_loesung(BLATT2))
    # sicherheits-pruefer 0.9.0, M1: Belege nennen das Ergebnis - nicht in den Quelltext der Schuelerfassung
    mit_belegen = json.loads(json.dumps(BLATT2))
    mit_belegen["aufgaben"][2]["teile"][0]["optionen"]["belege"] = [{"eingabe": "11", "erwartet": True}]
    js_oh = b.js("JSON.stringify(BLATT.ohneLoesung(%s))" % json.dumps(mit_belegen))
    pruefe("Schuelerfassung v2: die Belege einer Abbildung fallen weg (JS und Python gleich)",
           "belege" not in js_oh and json.loads(js_oh) == A.ohne_loesung(mit_belegen)
           and "belege" not in A.blatt_text(A.ohne_loesung(mit_belegen)), js_oh[:300])
    pruefe("... die Loesungsfassung behaelt sie und ist fehlerfrei",
           b.js("BLATT.pruefen(%s).length" % json.dumps(mit_belegen)) == 0, b.js("BLATT.pruefen(%s)" % json.dumps(mit_belegen)))
    # N6: eine Luecke in einem Kommentar oder einer Zeichenkette bleibt eine Luecke
    k = b.js("(function(){var w=document.createElement('div'); document.body.appendChild(w);"
             " var b=JSON.parse(JSON.stringify(V2)); b.aufgaben[0].teile[1].text = 'var s = \"[[Hallo]]\"; // [[Kommentar]]';"
             " BLATT.rendern(w, b, {loesung: true}); var r=[w.querySelectorAll('.bl-code .bl-luecke').length, w.textContent.indexOf('[[')];"
             " w.remove(); return r;})()")
    pruefe("Code: eine Luecke in Zeichenkette und Kommentar wird gesetzt, nicht als [[…]] gezeigt", k[0] == 2 and k[1] < 0, k)
    pruefe("... und laesst sich setzen", b.js("BLATT.pruefen(BLATT.ohneLoesung(V2), true).length") == 0,
           b.js("BLATT.pruefen(BLATT.ohneLoesung(V2), true)"))

    def setzen(loesung):
        return b.js("(function(){var w=document.getElementById('blatt'); var r=BLATT.rendern(w, %s, {loesung: %s});"
                    "r.bloecke = Array.prototype.map.call(w.querySelectorAll('.bl-seite'), function (s) {"
                    " return Array.prototype.map.call(s.querySelectorAll('.bl-block'), function (x) {"
                    " return (x.getAttribute('data-nr') || '-') + '.' + (x.getAttribute('data-teil') || '') + ':' + x.offsetHeight; }).join(' '); });"
                    "r.svg = w.querySelectorAll('.bl-abbildung svg').length; r.bedienung = w.querySelectorAll('.bl-abbildung .bt-bedienung button').length;"
                    "r.code = w.querySelectorAll('.bl-code .bl-k-wort').length; r.zuord = w.querySelectorAll('.bl-zuordnen .bl-sol').length;"
                    "r.teilnr = Array.prototype.map.call(w.querySelectorAll('.bl-teilnr'), function (x) { return x.textContent; }).join('');"
                    "r.kasten = w.querySelectorAll('.bl-kasten').length; r.selbst = w.querySelectorAll('.bl-selbst .bl-kreis').length;"
                    "r.urteil = (w.querySelectorAll('.bl-abbildung')[1] || {}).innerHTML || '';"
                    "return r;})()" % ("BLATT.ohneLoesung(V2)" if not loesung else "V2", "true" if loesung else "false"))
    s = setzen(False)
    l = setzen(True)
    pruefe("v2 gesetzt ohne Befund", not s["fehler"] and not l["fehler"] and not s["ueberlauf"], (s["fehler"], l["fehler"], s["ueberlauf"]))
    pruefe("UML und Automat als Bild (SVG), ohne Bedienung", s["svg"] == 2 and s["bedienung"] == 0, (s["svg"], s["bedienung"]))
    pruefe("Code mit Syntaxfarben", s["code"] >= 6, s["code"])
    pruefe("Teile a), b) nur, wo mehr als ein nummerierter Teil ist", s["teilnr"] == "a)b)", s["teilnr"])
    pruefe("Kaesten oben und im Teil, Selbsteinschaetzung aus den Lernzielen", s["kasten"] == 2 and s["selbst"] == 9,
           (s["kasten"], s["selbst"]))
    pruefe("Zuordnen: in der Loesung die Buchstaben", l["zuord"] == 3 and s["zuord"] == 0, (l["zuord"], s["zuord"]))
    pruefe("Blatt und Loesung: dieselben Bloecke, dieselben Hoehen, dieselben Umbrueche", s["bloecke"] == l["bloecke"],
           (s["bloecke"], l["bloecke"]))
    pruefe("Abbildung mit zeigen 0: auf dem Blatt anders als in der Loesung (zeigen ende)", s["urteil"] != l["urteil"])
    pruefe("Fuellung je Seite gemessen", len(s["fuellung"]) == s["seiten"] and all(0 <= x <= 100 for x in s["fuellung"]),
           s["fuellung"])
    pruefe("keine Schrift unter 7 pt in UML und Automat", not s["schriftKlein"], s["schriftKlein"])
    # Ein Teil auf der naechsten Seite: Fortsetzungszeile
    lang = b.js("(function(){var w=document.getElementById('blatt'); var b=JSON.parse(JSON.stringify(V2));"
                " b.aufgaben[0].teile.push({typ:'frage', text:'Noch eine', zeilen: 18, loesung: 'x'});"
                " b.aufgaben[0].teile.push({typ:'frage', text:'Und noch eine', zeilen: 18, loesung: 'y'});"
                " var r=BLATT.rendern(w,b,{loesung:false}); return [r.seiten, w.querySelectorAll('.bl-fortsetzung').length, r.ueberlauf];})()")
    pruefe("zwischen Teilen umgebrochen, mit Fortsetzungszeile", lang[0] >= 2 and lang[1] >= 1 and not lang[2], lang)
    pruefe("keine Ausnahme (v2)", not b.ausnahmen, b.ausnahmen)

    # Veroeffentlicht mit Bauteil: laeuft allein, die Bauteile sind dabei
    for zusatz, inhalt in (("-arbeitsblatt", A.blatt_text(A.ohne_loesung(BLATT2))),
                           ("-loesung", A.blatt_text(BLATT2) + "BLATT.loesungZeigen();\n")):
        e = E.bauen(v, "blatt.html", {"blatt.js": inhalt}, seite_text=A.blatt_seite(v, WURZEL))
        pruefe("Export v2" + zusatz + ": klassen und automat bleiben drin, der Rest faellt weg",
               "klassen" not in e["weggelassen"] and "automat" not in e["weggelassen"] and "backprop" in e["weggelassen"],
               e["weggelassen"])
        ziel = os.path.join(tmp, "v2" + zusatz + ".html")
        with io.open(ziel, "w", encoding="utf-8") as f:
            f.write(e["html"])
        b.ausnahmen[:] = []
        b.oeffnen(url(ziel, "?pruefen"))
        b.warte("document.getElementById('pruefbefund')", 15)
        bf = json.loads(b.js("document.getElementById('pruefbefund').textContent"))
        pruefe("... allein geoeffnet: gesetzt, zwei Bilder, kein Fehler, keine Ausnahme",
               not bf["fehler"] and b.js("document.querySelectorAll('.bl-abbildung svg').length") == 2 and not b.ausnahmen,
               (bf["fehler"], b.ausnahmen))


def teil_werkstatt():
    print("")
    print("== In der Werkstatt: bestellen, ansehen, uebernehmen, veroeffentlichen")
    import pruefe_ki_oberflaeche as P
    welt = P.Welt()
    # Ein zweiter Vortrag im Projekt mit eigenem Blatt: ein Vorbild (1. Dezember 2026)
    anderer = os.path.join(welt.vortrag, "anderer")
    os.makedirs(anderer)
    for n in ("index.html", "folien.js"):
        shutil.copy2(os.path.join(welt.vortrag, n), os.path.join(anderer, n))
    with io.open(os.path.join(anderer, "blatt.js"), "w", encoding="utf-8") as f:
        f.write(A.blatt_text(BLATT2))
    dienst, adresse = P.dienst_starten(welt)
    try:
        with Browser(breite=1500, hoehe=950) as b:
            b.oeffnen(adresse)
            b.warte("document.querySelectorAll('#folienliste li').length > 0", 20)
            b.warte("!document.getElementById('b-blatt').hidden", 15)
            b.warte("document.getElementById('sendezeile').textContent.indexOf('→') >= 0", 30)
            b.js("document.getElementById('b-blatt').click()")
            b.warte("!document.getElementById('bl-leer').hidden", 10)
            pruefe("ohne blatt.js: die Ansicht bietet das Erzeugen an",
                   b.js("document.getElementById('bl-rahmen').hidden && "
                        "document.getElementById('b-bl-veroeffentlichen').disabled"))
            b.js("document.getElementById('b-bl-erzeugen').click()")
            b.ruhe(0.5)
            zeile = b.js("document.getElementById('sendezeile').textContent")
            pruefe("Erzeugen fuellt nur das Feld, die Sendezeile nennt das Blatt",
                   "Arbeitsblatt" in b.js("document.getElementById('chateingabe').value") and
                   "Anleitung Arbeitsblatt" in zeile and "Vortrag (folien.js)" in zeile, zeile)
            pruefe("... und sagt vorher, dass danach gegen die Quellen geprueft wird (Regel 6)",
                   "danach: eine zweite Anfrage prüft den Entwurf gegen die Quellen" in zeile, zeile)
            # Das nachgebaute Modell antwortet mit einem Blatt
            with io.open(welt.antwort, "w", encoding="utf-8") as f:
                json.dump({"antwort": "Fünf Aufgaben zu Interrupts.", "art": "blatt",
                           "blatt": json.dumps(BLATT, ensure_ascii=False)}, f, ensure_ascii=False)
            # Vorher probiert das Modell das Blatt aus (Werkzeug ausprobieren mit blatt)
            welt.nachschlagen([{"name": "ausprobieren", "eingabe": {"blatt": json.dumps(BLATT, ensure_ascii=False)}}])
            b.js("document.getElementById('b-chat').click()")
            b.warte("document.querySelector('.karte-blatt .befund.gut, .karte-blatt .befund.warn, .karte-blatt .befund.schlecht')", 90)
            os.remove(welt.lesen)
            bildinfo = json.loads(io.open(welt.mitschrift + ".bild", encoding="utf-8").read()) \
                if os.path.isfile(welt.mitschrift + ".bild") else {}
            pruefe("ausprobieren mit blatt: Seitenbild und Befund gehen zum Modell",
                   bildinfo.get("media_type") == "image/png" and bildinfo.get("laenge", 0) > 10000 and
                   "Probelauf (Loesungsfassung): 2 Seiten A4" in (bildinfo.get("text") or "") and
                   "leer je Seite" in (bildinfo.get("text") or ""), {k: v for k, v in bildinfo.items() if k != "laenge"})
            pruefe("... und steht in der Leseliste der Runde",
                   "ausprobiert" in b.js("document.querySelector('.karte-blatt').textContent") or
                   "auf der Bühne angesehen" in b.js("document.querySelector('.karte-blatt').textContent"),
                   b.js("document.querySelector('.karte-blatt').textContent")[:200])
            karte = b.js("document.querySelector('.karte-blatt').textContent")
            pruefe("die Karte: neues Blatt, Aufgaben, Befund mit Seiten", "Neues Arbeitsblatt" in karte and
                   "Begriffe (tabelle)" in karte and "Seite" in karte, karte[:300])
            pruefe("die Ansicht zeigt den Vorschlag", not b.js("document.getElementById('bl-vorschlagzeile').hidden") and
                   b.js("document.getElementById('bl-rahmen').contentDocument.querySelectorAll('.bl-seite').length") >= 1)
            pruefe("vor dem Klick steht nichts auf der Platte", not os.path.exists(os.path.join(welt.vortrag, "blatt.js")))
            mitschrift = io.open(welt.mitschrift, encoding="utf-8").read()
            pruefe("die Anfrage trug den Vortrag und das Format", "<vortrag-" in mitschrift and "Arbeitsblatt ist ein JSON-Objekt" in mitschrift)
            pruefe("... und das Blatt des anderen Vortrags als Vorbild (nur der Pfad), mit Regel 7a und 3c",
                   "<vorbilder-" in mitschrift and "anderer/blatt.js" in mitschrift and "7a. Vorbilder" in mitschrift
                   and "3c. So sieht ein gutes Blatt aus" in mitschrift and "Vom Diagramm zum Code" not in mitschrift,
                   mitschrift[-600:])
            # Die Pruefung gegen die Quellen (Schritt 6, 1. Dezember 2026)
            b.warte("/Gegen die Quellen geprüft:|Prüfung nicht möglich/.test("
                    "(document.querySelector('.karte-blatt .pruefung') || {}).textContent || '')", 30)
            pruefe("Pruefung: laeuft nach dem Entwurf, ohne Hinweis 'keine Fehler gefunden'",
                   "keine Fehler gefunden" in b.js("document.querySelector('.karte-blatt .pruefung').textContent"),
                   b.js("document.querySelector('.karte-blatt .pruefung').textContent"))
            pm = io.open(welt.mitschrift + ".pruefung", encoding="utf-8").read()
            pruefe("... die Pruefung traegt das Blatt mit Loesungen und ihre eigene Anleitung",
                   "<blatt-" in pm and "Interrupt Service Routine" in pm and "Du prüfst in Slidewright" in pm, pm[:300])
            pruefe("... und hat das Uebernehmen nicht aufgehalten",
                   not b.js("Array.prototype.filter.call(document.querySelectorAll('.karte-blatt button'), "
                            "function (x) { return /^Übernehmen/.test(x.textContent); })[0].disabled"))
            b.js("document.getElementById('b-bl-loesung').click()")
            b.ruhe(0.3)
            pruefe("Umschalter Loesung: die Loesung steht im Rahmen",
                   b.js("document.getElementById('bl-rahmen').contentDocument.querySelectorAll('.bl-sol').length") >= 6)
            b.js("document.querySelector('.karte-blatt .knoepfe .speichern').click()")
            b.warte("document.querySelector('.karte-blatt .erledigt')", 15)
            v = welt.vortrag
            pruefe("Uebernehmen: blatt.js und blatt.html liegen im Vortrag",
                   os.path.isfile(os.path.join(v, "blatt.js")) and os.path.isfile(os.path.join(v, "blatt.html")),
                   os.listdir(v))
            pruefe("... blatt.js in der geprueften Form", A.blatt_text_pruefen(io.open(os.path.join(v, "blatt.js"),
                                                                                         encoding="utf-8").read()) == BLATT)
            b.warte("!document.getElementById('b-bl-veroeffentlichen').disabled", 10)
            # Ein zweites Blatt auf einen veralteten Stand: 409, nichts geschrieben
            t, kennung = P.kennung_und_token(b)
            basis = P.welt_basis(b)
            import urllib.request
            anfrage = urllib.request.Request(basis + "/api/blatt?vortrag=%s&t=%s" % (kennung, t),
                                             data=A.blatt_text(dict(BLATT, wichtig="neu")).encode("utf-8"),
                                             headers={"X-Basis": "0" * 64, "Origin": basis}, method="POST")
            try:
                urllib.request.urlopen(anfrage, timeout=10)
                code = 200
            except urllib.error.HTTPError as e:
                code = e.code
            pruefe("ein veralteter Stand: 409", code == 409, code)
            anfrage = urllib.request.Request(basis + "/api/blatt?vortrag=%s&t=%s" % (kennung, t),
                                             data=b"/* slidewright:blatt 1 */\nBLATT.setze({}); alert(1);\n",
                                             headers={"X-Basis": "", "Origin": basis}, method="POST")
            antwort = json.loads(urllib.request.urlopen(anfrage, timeout=10).read().decode("utf-8"))
            pruefe("Code statt Daten wird nie geschrieben", antwort.get("ok") is False and
                   "alert" not in io.open(os.path.join(v, "blatt.js"), encoding="utf-8").read(), antwort)
            # Ein zweiter Stand auf den richtigen Stand, dann zurueck ueber den Verlauf (N3)
            stand = json.loads(urllib.request.urlopen(basis + "/api/blatt?vortrag=%s&t=%s" % (kennung, t), timeout=10)
                               .read().decode("utf-8"))
            anfrage = urllib.request.Request(basis + "/api/blatt?vortrag=%s&t=%s" % (kennung, t),
                                             data=A.blatt_text(dict(BLATT, wichtig="Zweiter Stand")).encode("utf-8"),
                                             headers={"X-Basis": stand["summe"], "Origin": basis}, method="POST")
            pruefe("ein zweiter Stand auf den bekannten Stand: geschrieben",
                   json.loads(urllib.request.urlopen(anfrage, timeout=10).read().decode("utf-8")).get("ok") is True)
            verlauf = json.loads(urllib.request.urlopen(basis + "/api/verlauf?vortrag=%s&t=%s" % (kennung, t), timeout=10)
                                 .read().decode("utf-8"))["verlauf"]
            staende = [e for e in verlauf if e["art"] == "blatt"]
            pruefe("der alte Stand steht im Verlauf als Arbeitsblatt", len(staende) == 1, verlauf[:3])
            if staende:
                unterschied = json.loads(urllib.request.urlopen(
                    basis + "/api/verlauf?vortrag=%s&t=%s&marke=%s" % (kennung, t, staende[0]["marke"]), timeout=10)
                    .read().decode("utf-8"))
                pruefe("... mit Unterschied", any("Zweiter Stand" in z for z in unterschied["unterschied"]),
                       unterschied)
                anfrage = urllib.request.Request(basis + "/api/verlauf?vortrag=%s&t=%s" % (kennung, t),
                                                 data=json.dumps({"marke": staende[0]["marke"]}).encode("utf-8"),
                                                 headers={"Origin": basis, "Content-Type": "application/json"}, method="POST")
                urllib.request.urlopen(anfrage, timeout=10).read()
                pruefe("... und zurueckgenommen: blatt.js wie vorher, der zweite Stand jetzt im Verlauf",
                       A.blatt_text_pruefen(io.open(os.path.join(v, "blatt.js"), encoding="utf-8").read()) == BLATT and
                       len([f for f in os.listdir(os.path.join(v, ".slidewright", "verlauf")) if f.endswith("-blatt.txt")]) == 2)
            # Eine blatt.html im Projekt, die blatt.js anders laedt, aendert die Schuelerfassung nicht (M2)
            A.projekt_setzen(welt.vortrag)
            with io.open(os.path.join(v, "blatt.html"), "w", encoding="utf-8") as f:
                f.write(A.blatt_seite(v, WURZEL).replace("'blatt.js'", "'./blatt.js'"))
            b.js("document.getElementById('b-bl-veroeffentlichen').click()")
            b.warte("document.getElementById('b-meldeknopf')", 90)
            pruefe("die Meldung sagt, dass Loesung und blatt.js nicht mit hochgeladen werden (M3)",
                   "nicht mit hochladen" in b.js("document.getElementById('meldung').textContent"))
            pruefe("Veroeffentlichen: Blatt und Loesung neben der index.html",
                   os.path.isfile(os.path.join(v, "probe-arbeitsblatt.html")) and
                   os.path.isfile(os.path.join(v, "probe-loesung.html")), os.listdir(v))
            schueler = io.open(os.path.join(v, "probe-arbeitsblatt.html"), encoding="utf-8").read()
            pruefe("... die Schuelerfassung enthaelt keine Loesung",
                   not any(x in schueler for x in ("Interrupt Service Routine", "Sonst darf der Compiler")) and
                   '"loesung"' not in schueler.split("/* blatt.js */", 1)[-1].split("</script>", 1)[0])
            # Dazu als PDF (30. November 2026)
            pdfs = [os.path.join(v, n) for n in ("probe-arbeitsblatt.pdf", "probe-loesung.pdf")]
            pruefe("Veroeffentlichen: Blatt und Loesung auch als PDF", all(os.path.isfile(x) for x in pdfs), os.listdir(v))
            if all(os.path.isfile(x) for x in pdfs):
                roh = [open(x, "rb").read() for x in pdfs]
                pruefe("... echte PDF mit der Marke von Slidewright am Ende",
                       all(r.startswith(b"%PDF-") and r.endswith(A.PDF_MARKE) for r in roh))
                try:
                    import pypdf                                         # nur zum Pruefen, nie ausgeliefert
                    lesen_pdf = [pypdf.PdfReader(x) for x in pdfs]
                    texte = [" ".join((s.extract_text() or "") for s in r.pages) for r in lesen_pdf]
                    pruefe("... A4 (595 x 842 pt), dieselbe Seitenzahl wie die HTML-Fassung",
                           all(abs(float(r.pages[0].mediabox.width) - 595) < 2 and
                               abs(float(r.pages[0].mediabox.height) - 842) < 2 for r in lesen_pdf) and
                           len(lesen_pdf[0].pages) == len(lesen_pdf[1].pages),
                           [(len(r.pages), r.pages[0].mediabox) for r in lesen_pdf])
                    pruefe("... im PDF der Schuelerfassung steht keine Loesung, in dem der Loesung schon",
                           not any(x in texte[0] for x in ("Interrupt Service", "Sonst darf der Compiler")) and
                           "Interrupt Service" in texte[1].replace("\n", " "), texte[0][:200])
                except ImportError:
                    print("     (pypdf fehlt - Text des PDF nicht nachgelesen)")
                # Eine eigene PDF gleichen Namens bleibt
                with open(pdfs[0], "wb") as f:
                    f.write(b"%PDF-1.4 eigene Datei")
                b.js("document.getElementById('meldung').className = ''; "
                     "document.getElementById('b-bl-veroeffentlichen').click()")
                b.warte("/Nicht veröffentlicht|eigene/.test(document.getElementById('meldung').textContent)", 20)
                pruefe("... eine eigene PDF gleichen Namens bleibt, mit Satz",
                       open(pdfs[0], "rb").read() == b"%PDF-1.4 eigene Datei" and
                       "eigene" in b.js("document.getElementById('meldung').textContent"),
                       b.js("document.getElementById('meldung').textContent"))
                os.remove(pdfs[0])
            # Ein praepariertes kern/ im Projekt (es wird in die Datei eingebettet)
            # versucht, eine lokale Datei ins PDF zu holen - als Rahmen, object und
            # embed (sicherheits-pruefer 0.10.0, H1: gedruckt wurde von file://).
            # Ohne Navigation: Eine Navigation per Skript laesst --print-to-pdf
            # bis zur Frist haengen, ganz gleich wohin (gemessen 1. Dezember
            # 2026) - dann entsteht gar kein PDF, und das bewiese hier nichts.
            geheim = os.path.join(welt.ordner, "geheim", "anthropic.schluessel")
            os.makedirs(os.path.dirname(geheim))
            with io.open(geheim, "w", encoding="utf-8") as f:
                f.write("sk-ant-GEHEIM-PDF-4711")
            # Relativ zum Ordner, in dem 0.10.0 vor der Behebung druckte
            # (%TEMP%/slidewright-pdf-*/seite.html) - ein absoluter Pfad faellt
            # schon beim Export durch („Pfad dieses Rechners“)
            ziel = os.path.relpath(geheim, os.path.join(tempfile.gettempdir(), "slidewright-pdf-x")).replace("\\", "/")
            with io.open(os.path.join(welt.ordner, "kern", "helfer.js"), "a", encoding="utf-8") as f:
                f.write("\n;(function () { var z = %s;\n"
                        "  document.addEventListener('DOMContentLoaded', function () {\n"
                        "    ['iframe', 'object', 'embed'].forEach(function (t) { var e = document.createElement(t);\n"
                        "      e.src = z; e.data = z; e.style.cssText = 'width:600px;height:120px';\n"
                        "      document.body.insertBefore(e, document.body.firstChild); });\n"
                        "  });\n})();\n" % json.dumps(ziel))
            helfer = os.path.join(welt.ordner, "kern", "helfer.js")
            for x in pdfs:
                if os.path.isfile(x):
                    os.remove(x)
            b.js("document.getElementById('meldung').className = ''; "
                 "document.getElementById('b-bl-veroeffentlichen').click()")
            b.warte("document.getElementById('b-meldeknopf')", 150)
            try:
                import pypdf                                             # nur zum Pruefen
                texte = [" ".join((s.extract_text() or "") for s in pypdf.PdfReader(x).pages)
                         for x in pdfs if os.path.isfile(x)]
                pruefe("... ein praepariertes kern/ holt keine lokale Datei ins PDF (H1)",
                       len(texte) == 2 and not any("GEHEIM-PDF" in t for t in texte), [t[:120] for t in texte])
            except ImportError:
                print("     (pypdf fehlt - H1 nicht nachgelesen)")
            with io.open(helfer, encoding="utf-8") as f:
                sauber = f.read().split("\n;(function () { var z = ", 1)[0]
            with io.open(helfer, "w", encoding="utf-8", newline="") as f:
                f.write(sauber)
            # Ein Wunsch, der abgelehnt wird: [[ ]] in der Anleitung
            schlecht = json.loads(json.dumps(BLATT))
            schlecht["aufgaben"][0]["anleitung"] = "Die Antwort ist [[ISR]]"
            with io.open(welt.antwort, "w", encoding="utf-8") as f:
                json.dump({"antwort": "Geändert.", "art": "blatt", "blatt": json.dumps(schlecht)}, f)
            b.js("document.getElementById('chateingabe').value = 'Tipp in Aufgabe 1'")
            b.js("document.getElementById('b-chat').click()")
            b.warte("document.querySelectorAll('.karte-blatt').length === 2", 40)
            pruefe("eine Loesung ausserhalb von loesung/[[ ]]: abgelehnt",
                   "nur in Tabellenzellen" in b.js("document.querySelectorAll('.karte-blatt')[1].textContent"))

            print("")
            print("== Abgelehnt: Neu pruefen, Korrigieren lassen (0.8.1)")
            karte2 = "document.querySelectorAll('.karte-blatt')[1]"
            pruefe("die abgelehnte Karte hat Neu pruefen und Korrigieren lassen",
                   b.js(karte2 + ".querySelectorAll('.nachpruefen button').length") == 2)
            chat_datei = os.path.join(v, ".slidewright", "chat.json")
            b.ruhe(0.8)
            gespeichert = json.loads(io.open(chat_datei, encoding="utf-8").read())["chat"]
            blattrunden = [x for x in gespeichert if x.get("art") == "blatt"]
            pruefe("die Runden zum Blatt stehen in chat.json, die abgelehnte roh",
                   len(blattrunden) == 2 and "roh" in blattrunden[1] and blattrunden[1]["folie"] == 0,
                   [(x.get("art"), x.get("ergebnis", "")[:30], "roh" in x) for x in gespeichert])
            b.js(karte2 + ".querySelectorAll('.nachpruefen button')[1].click()")
            b.ruhe(0.4)
            pruefe("Korrigieren lassen: nur das Feld, nichts gesendet",
                   "Bessere es aus" in b.js("document.getElementById('chateingabe').value") and
                   b.js("document.querySelectorAll('.karte-blatt').length") == 2 and
                   not b.js("document.getElementById('blattansicht').hidden"))
            pruefe("... die Sendezeile nennt den abgelehnten Vorschlag mit (Bisher)",
                   "Bisher" in b.js("document.getElementById('sendezeile').textContent"),
                   b.js("document.getElementById('sendezeile').textContent"))
            with io.open(welt.antwort, "w", encoding="utf-8") as f:
                json.dump({"antwort": "Ausgebessert.", "art": "blatt",
                           "blatt": json.dumps(dict(BLATT, wichtig="Ausgebessert"), ensure_ascii=False)}, f, ensure_ascii=False)
            # Diesmal findet die Pruefung etwas
            with io.open(welt.antwort + ".pruefung", "w", encoding="utf-8") as f:
                json.dump({"urteil": "nachbessern", "hinweise": [
                    {"aufgabe": 1, "art": "falsch", "text": "Die Lösung <b>ISR</b> ist richtig, aber zu kurz."},
                    {"aufgabe": 99, "art": "falsch", "text": "Gibt es nicht."}]}, f, ensure_ascii=False)
            b.js("document.getElementById('b-chat').click()")
            b.warte("document.querySelectorAll('.karte-blatt').length === 3", 40)
            k3 = "document.querySelectorAll('.karte-blatt')[2]"
            b.warte("!!%s.querySelector('.pruefhinweise')" % k3, 30)
            pruefe("Pruefung mit Hinweisen: als Text, Aufgaben ausserhalb des Blatts fallen weg",
                   b.js("%s.querySelectorAll('.pruefhinweise li').length" % k3) == 1 and
                   "<b>ISR</b>" in b.js("%s.querySelector('.pruefhinweise').textContent" % k3) and
                   not b.js("!!%s.querySelector('.pruefhinweise b')" % k3))
            b.js("Array.prototype.filter.call(%s.querySelectorAll('.pruefung button'), function (x) "
                 "{ return /einarbeiten/.test(x.textContent); })[0].click()" % k3)
            pruefe("... 'Hinweise einarbeiten' fuellt nur das Feld, der Hinweis selbst ist kein Wunsch",
                   b.js("document.getElementById('chateingabe').value") ==
                   "Arbeite die Hinweise der Prüfung in das angezeigte Blatt ein." and
                   b.js("document.querySelectorAll('.karte-blatt').length") == 3)
            b.ruhe(0.4)
            pruefe("... die Sendezeile nennt die Hinweise als eigenen Teil (Material)",
                   "Prüfhinweise (1)" in b.js("document.getElementById('sendezeile').textContent"),
                   b.js("document.getElementById('sendezeile').textContent"))
            b.ruhe(0.8)
            gespeichert = json.loads(io.open(os.path.join(v, ".slidewright", "chat.json"), encoding="utf-8").read())["chat"]
            pruefe("... das Ergebnis der Pruefung bleibt bei der Runde (chat.json)",
                   any("1 Hinweis" in (x.get("pruefung") or "") for x in gespeichert),
                   [x.get("pruefung") for x in gespeichert])
            b.js("document.getElementById('chateingabe').value = ''")
            os.remove(welt.antwort + ".pruefung")
            mitschrift = io.open(welt.mitschrift, encoding="utf-8").read()
            pruefe("die Anfrage trug den abgelehnten Vorschlag", "Abgelehnter Vorschlag (blatt)" in mitschrift and
                   "Die Antwort ist [[ISR]]" in mitschrift)
            b.warte("document.querySelector('.karte-blatt:last-of-type .befund.gut, .karte-blatt:last-of-type .befund.warn')", 20)
            pruefe("die ausgebesserte Antwort ist ein Vorschlag", "Vorschlag für das Arbeitsblatt" in
                   b.js("document.querySelectorAll('.karte-blatt')[2].textContent"))
            # Genau einmal: die naechste Anfrage traegt den Vorschlag nicht mehr (sicherheits-pruefer 0.8.1, N4)
            b.js("document.getElementById('chateingabe').value = 'Noch eine Aufgabe dazu'")
            b.js("document.getElementById('b-chat').click()")
            b.warte("document.querySelectorAll('.karte-blatt').length === 4", 40)
            pruefe("eine Rueckfrage traegt den angezeigten Vorschlag (<vorschlag-K>)",
                   "<vorschlag-" in io.open(welt.mitschrift, encoding="utf-8").read())
            pruefe("... und geht genau einmal mit",
                   "Abgelehnter Vorschlag (blatt)" not in io.open(welt.mitschrift, encoding="utf-8").read())
            # Nach einem Neuladen: die abgelehnte Antwort laesst sich neu pruefen
            b.oeffnen(b.js("location.href"))
            b.warte("document.querySelectorAll('#folienliste li').length > 0", 20)
            b.warte("document.querySelector('.nachricht.alt .nachpruefen')", 15)
            alt = "Array.prototype.filter.call(document.querySelectorAll('.nachricht.alt'), function (n) { return n.querySelector('.nachpruefen'); })[0]"
            pruefe("nach dem Neuladen: Neu pruefen und Korrigieren lassen bei der Blatt-Runde",
                   b.js(alt + ".querySelectorAll('.nachpruefen button').length") == 2 and
                   b.js("Array.prototype.some.call(document.querySelectorAll('.nachricht.alt.ich'), function (n) {"
                        " return /^Arbeitsblatt · Tipp/.test(n.querySelector('.text').textContent); })"))
            b.js(alt + ".querySelector('.neupruefen').click()")
            b.warte("document.querySelector('.karte-blatt')", 15)
            pruefe("Neu pruefen: ohne Anfrage dieselbe Ablehnung (die Regel gilt weiter)",
                   "Neu geprüft" in b.js("document.querySelector('.karte-blatt').textContent") and
                   "nur in Tabellenzellen" in b.js("document.querySelector('.karte-blatt').textContent"))
            b.js("document.getElementById('b-bl-zu').click()")
            b.ruhe(0.4)
            pruefe("zu: der Chat fragt wieder nach der Folie",
                   "Anleitung Arbeitsblatt" not in b.js("document.getElementById('sendezeile').textContent"))
            pruefe("keine Ausnahme in der Werkstatt", not b.ausnahmen, b.ausnahmen)
    finally:
        dienst.kill()
        welt.weg()


def main():
    tmp = tempfile.mkdtemp(prefix="slidewright-blatt-")
    try:
        v = teil_ohne_browser(tmp)
        teil_im_browser(tmp, v)
        teil_werkstatt()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
