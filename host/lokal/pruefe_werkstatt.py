"""pruefe_werkstatt.py -- Die Hilfsfunktionen von werkstatt.py, ohne Dienst.

    python host/lokal/pruefe_werkstatt.py

pruefe_dienst.py spricht mit dem laufenden Dienst. Hier wird werkstatt.py
nur importiert und Stueck fuer Stueck geprueft: die Klammerpruefung (das
zweite Netz gegen die weisse Seite, dieselbe Heuristik wie in
folien_quelle.js), das offene Projekt, der gemerkte Weg zum Modell, der
Dateidialog und der Start mit falschen Argumenten. Kein Browser, kein Netz.
Rueckgabewert 0, wenn alles besteht.
"""

import io
import json
import os
import shutil
import subprocess
import sys
import threading
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)

fehler = 0


def pruefe(name, ist, soll):
    global fehler
    if ist == soll:
        print("OK   %-60s %s" % (name, str(ist)[:40]))
    else:
        fehler += 1
        print("FEHL %-60s %r statt %r" % (name, ist, soll))


def wirft(name, art, fn):
    global fehler
    try:
        fn()
    except art:
        print("OK   %-60s wirft %s" % (name, art.__name__))
        return
    except BaseException as e:                       # noqa: BLE001
        fehler += 1
        print("FEHL %-60s warf %r" % (name, e))
        return
    fehler += 1
    print("FEHL %-60s warf nicht" % name)


def main():
    profil = tempfile.mkdtemp(prefix="slidewright-pw-")
    # Vor dem Import: Der Schluesselordner haengt an APPDATA
    os.environ["APPDATA"] = profil
    os.environ["XDG_CONFIG_HOME"] = profil
    import werkstatt as W
    import ki_abo as KA

    try:
        print("== Klammerpruefung (bilanz_stimmt)")
        faelle = [
            ("leer", "", True),
            ("einfach", "folien.push({ titel: 'x' });", True),
            ("fehlt }", "folien.push({ titel: 'x' );", False),
            ("zu viel }", "folien.push({ titel: 'x' }});", False),
            ("falsch verschachtelt", "a([)]", False),
            ("schliesst zuerst", ")(", False),
            ("Klammer in Zeichenkette", "f('{', \"(\", `[`)", True),
            ("maskiertes Anfuehrungszeichen", "f('\\'{')", True),
            ("Zeilenkommentar", "f() // {\n", True),
            ("Blockkommentar", "f() /* { ( [ */", True),
            ("Blockkommentar ohne Ende", "f() /* {", True),
            ("regulaerer Ausdruck", "var r = /['\"{]/g; f(r)", True),
            ("Klasse mit / und ]", "var r = /[/\\]]/; f()", True),
            ("Maskiertes im Ausdruck", "var r = /\\/{/; f()", True),
            ("Ausdruck ohne Ende vor Zeilenende", "var r = /abc\nf()", True),
            ("Division ist kein Ausdruck", "var a = (b / c) / (d);", True),
            ("Ausdruck nach return", "function f() { return /{/.test(x); }", True),
            ("Ausdruck nach typeof-Wort", "if (typeof /x/ === 'object') {}", True),
            ("Division nach Bezeichner", "var x = a / b / c;", True),
            ("Ausdruck ganz am Anfang", "/{/.test(x)", True),
            ("Schablone mit Klammer", "f(`{ ${a} (`)", True),
        ]
        for name, text, soll in faelle:
            pruefe("bilanz: " + name, W.bilanz_stimmt(text), soll)
        vorlage = io.open(os.path.join(W.WURZEL, "vorlage", "folien.js"), encoding="utf-8").read()
        pruefe("bilanz: die ganze Vorlage", W.bilanz_stimmt(vorlage), True)
        ohne = vorlage.rstrip()
        k = ohne.rfind("}")
        pruefe("bilanz: die Vorlage ohne ihre letzte geschweifte Klammer",
               W.bilanz_stimmt(ohne[:k] + ohne[k + 1:]), False)

        print("== Das offene Projekt")
        W.PROJEKT = None
        wirft("ohne Projekt: keine Kennung passt", W.Gewechselt, lambda: W.vortragsordner("x"))
        pruefe("ohne Projekt: die Adresse der Startseite, ohne Kennung",
               "vortrag=" not in W.werkstatt_adresse() and "t=" in W.werkstatt_adresse(), True)
        leer = os.path.join(profil, "ohneindex")
        os.makedirs(leer)
        ohne = W.projekt_setzen(leer)
        pruefe("ein Ordner ohne Vortrag ist ein Projekt - ohne offenen Vortrag (6a)",
               (ohne["ablage"], ohne["vortrag"], ohne["vortraege"]), (None, None, []))
        wirft("... dann gibt es keine Ablage", W.Gewechselt, lambda: W.vortragsordner(ohne["kennung"]))
        pruefe("... und die Adresse ist die der Startseite", "vortrag=" in W.werkstatt_adresse(), False)
        wirft("einen Vortrag, den es dort nicht gibt", W.PJ.ProjektFehler, lambda: W.projekt_setzen(leer, "x"))
        wirft("einen Ordner, den es nicht gibt", W.PJ.ProjektFehler,
              lambda: W.projekt_setzen(os.path.join(profil, "gibtsnicht")))
        # Geoeffnet wird nie die echte vorlage/, nur eine Kopie im Wegwerfordner;
        # die echte nur, wo sie abgelehnt oder nur nach dem Pfad gefragt wird
        echt = os.path.join(W.WURZEL, "vorlage")
        vorlage = os.path.join(profil, "kopie", "vorlage")
        os.makedirs(vorlage)
        for n in ("index.html", "folien.js"):
            shutil.copyfile(os.path.join(echt, n), os.path.join(vorlage, n))
        pr = W.projekt_setzen(vorlage)
        pruefe("Projekt gesetzt: Ordner und Name", (pr["ordner"], pr["name"]),
               (os.path.realpath(vorlage), "vorlage"))
        pruefe("ein Vortragsordner ist sein eigener Vortrag (Wurzel-Ablage)",
               (pr["vortrag"], pr["ablage"]), ("", os.path.realpath(vorlage)))
        pruefe("gesperrt: die Werkstatt selbst, nicht vorlage/",
               (W.A.gesperrt(os.path.join(W.WURZEL, "kern", "x")), W.A.gesperrt(os.path.join(W.WURZEL, "werkstatt")),
                W.A.gesperrt(echt)), (True, True, False))
        W.GEBUENDELT = True
        try:
            W.projekt_setzen(leer)
            pruefe("portabel: der ganze Programmordner gesperrt, auch wenn ein Projekt ihn enthaelt",
                   W.A.gesperrt(echt) and W.A.gesperrt(W.WURZEL) and not W.A.gesperrt(leer), True)
        finally:
            W.GEBUENDELT = False
        pr = W.projekt_setzen(vorlage)
        pruefe("die Kennung ist zufaellig und lang genug", len(pr["kennung"]) >= 10, True)
        pruefe("mit der Kennung: der Ordner", W.vortragsordner(pr["kennung"]), pr["ordner"])
        for falsch in ("", "vorlage", pr["kennung"] + "x", pr["kennung"][:-1], None):
            wirft("fremde Kennung %r: Gewechselt" % (falsch,), W.Gewechselt,
                  lambda f=falsch: W.vortragsordner(f))
        pruefe("Gewechselt ist ein ValueError (alte Handler fangen es)",
               issubclass(W.Gewechselt, ValueError), True)
        W.PROBEN["alt"] = "x"
        zweite = W.projekt_setzen(vorlage)["kennung"]
        pruefe("neu oeffnen: neue Kennung", zweite != pr["kennung"], True)
        wirft("... die alte passt nicht mehr", W.Gewechselt, lambda: W.vortragsordner(pr["kennung"]))
        pruefe("... und alte Proben sind weg", W.PROBEN, {})
        pruefe("sicherer_pfad endet auf folien.js",
               W.sicherer_pfad(zweite).endswith(os.path.join("vorlage", "folien.js")), True)
        W.PORT, W.VORSCHAU_PORT = 1234, 5678
        pruefe("ohne eigenen Vorschau-Port: keine Vorschau in der Adresse (6d)",
               "&v=" in W.werkstatt_adresse(), False)
        W.OFFEN[zweite]["port"], W.OFFEN[zweite]["geheim"] = 5678, "g3h31m"
        a = W.werkstatt_adresse()
        pruefe("mit Projekt: Kennung und Vorschau in der Adresse",
               "vortrag=" + zweite in a and "5678" in a and "/projekt/index.html" in
               W.urllib.parse.unquote(a), True)
        pruefe("die Vorschau liegt auf dem eigenen Port unter /<geheim>/projekt/",
               W.vorschau_adresse(), "http://127.0.0.1:5678/g3h31m/projekt/index.html")
        pruefe("kern/ ist kein Vortrag", "kern" in W.vortraege(), False)
        pruefe("werkstatt/ ist kein Vortrag", "werkstatt" in W.vortraege(), False)
        pruefe("die Vorlage ist einer", "vorlage" in W.vortraege(), True)

        print("== Proben gehoeren zu einem Projekt (Befund 5)")
        W.projekt_setzen(vorlage)
        jetzt = W.PROJEKT["kennung"]
        W.PROBEN["passt"] = (jetzt, "text-a")
        W.PROBEN["alt"] = ("andere-kennung", "text-b")
        pruefe("eine Probe dieses Projekts gilt", W.probe_gilt("passt"), "text-a")
        pruefe("eine Probe, die erst nach dem Wechsel ankam, gilt nicht", W.probe_gilt("alt"), None)
        pruefe("eine unbekannte gilt nicht", W.probe_gilt("gibtsnicht"), None)
        W.PROJEKT = None
        pruefe("ohne Projekt gilt keine", W.probe_gilt("passt"), None)
        W.PROBEN.clear()

        print("== Reiter: mehrere Vortraege in einem Dienst (6d)")
        mehr = os.path.join(profil, "mehr")
        for rel in ("a", os.path.join("tief", "b")):
            os.makedirs(os.path.join(mehr, rel))
            for n in ("index.html", "folien.js"):
                io.open(os.path.join(mehr, rel, n), "w").write("folien.push({ titel: 'x' });" + chr(10))
        W.PJ.vertrauen(mehr)
        pr = W.projekt_setzen(mehr, "a")
        pruefe("ein Vortrag offen", [v["vortrag"] for v in W.OFFEN.values()], ["a"])
        try:
            b = W.reiter_auf("tief/b")
            pruefe("ein zweiter als Reiter: beide offen, eigene Kennung, eigener Port",
                   (sorted(v["vortrag"] for v in W.OFFEN.values()), b["kennung"] != pr["kennung"],
                    bool(b["port"]) and b["port"] != W.OFFEN[pr["kennung"]]["port"]), (["a", "tief/b"], True, True))
            pruefe("... beide Kennungen gelten", (W.vortragsordner(pr["kennung"]), W.vortragsordner(b["kennung"])),
                   (os.path.join(mehr, "a"), os.path.join(mehr, "tief", "b")))
            W.PROBEN["pb0"] = (b["kennung"], "t")
            pruefe("eine Probe gilt nur fuer ihren eigenen Reiter (sicherheits-pruefer, 6d)",
                   (W.probe_gilt("pb0", b["kennung"]), W.probe_gilt("pb0", pr["kennung"])), ("t", None))
            W.PROBEN.clear()
            pruefe("ohne eigenen Port keine Vorschau-Adresse, auch nicht die eines anderen",
                   W.vorschau_adresse("gibtsnicht"), None)
            pruefe("derselbe noch einmal: derselbe Reiter", W.reiter_auf("tief/b")["kennung"], b["kennung"])
            wirft("einen, den es nicht gibt", W.PJ.ProjektFehler, lambda: W.reiter_auf("gibtsnicht"))
            pruefe("gemerkt je Projekt", W.PJ.reiter(mehr), ["a", "tief/b"])
            W.PROBEN["pb"] = (b["kennung"], "t")
            W.PROBEN["pa"] = (pr["kennung"], "t")
            W.RUNDEN["rb"] = {"kennung": b["kennung"], "fertig": False, "bau": "b1234",
                              "halt": W.threading.Event()}
            pruefe("gebaut wird in einem Reiter zur Zeit: der andere bekommt einen Satz",
                   "gebaut" in (W.runde_erlaubt({"bau": "b9999"}, pr["kennung"]) or ""), True)
            pruefe("... eine Frage ohne Bau geht", W.runde_erlaubt({}, pr["kennung"]), None)
            pruefe("... und im selben Reiter weiterbauen auch", W.runde_erlaubt({"bau": "b1234"}, b["kennung"]), None)
            W.RUNDEN["r2"] = {"kennung": pr["kennung"], "fertig": False, "halt": W.threading.Event()}
            W.RUNDEN["r3"] = {"kennung": pr["kennung"], "fertig": False, "halt": W.threading.Event()}
            pruefe("hoechstens drei Runden zugleich, ueber alle Reiter",
                   "laufen schon 3" in (W.runde_erlaubt({}, pr["kennung"]) or ""), True)
            W.reiter_zu(b["kennung"])
            pruefe("Schliessen: seine Runde haelt an, die anderen nicht",
                   (W.RUNDEN["rb"]["halt"].is_set(), W.RUNDEN["r2"]["halt"].is_set()), (True, False))
            pruefe("... seine Proben sind weg, die anderen bleiben", sorted(W.PROBEN), ["pa"])
            wirft("... seine Kennung gilt nicht mehr", W.Gewechselt, lambda: W.vortragsordner(b["kennung"]))
            pruefe("... gemerkt nur noch der eine", W.PJ.reiter(mehr), ["a"])
            W.reiter_auf("tief/b")
            W.projekt_setzen(mehr)
            pruefe("wieder geoeffnet: die gemerkten Reiter sind wieder da",
                   sorted(v["vortrag"] for v in W.OFFEN.values()), ["a", "tief/b"])
            W.projekt_setzen(mehr, "a")
            for i in range(W.REITER_MAX + 1):
                os.makedirs(os.path.join(mehr, "v%d" % i))
                for n in ("index.html", "folien.js"):
                    io.open(os.path.join(mehr, "v%d" % i, n), "w").write("folien.push({ titel: 'x' });" + chr(10))
            for i in range(W.REITER_MAX - 2):
                W.reiter_auf("v%d" % i)
            pruefe("genau an der Grenze: %d Reiter" % W.REITER_MAX, len(W.OFFEN), W.REITER_MAX)
            wirft("einer darueber: abgelehnt", W.PJ.ProjektFehler, lambda: W.reiter_auf("v%d" % W.REITER_MAX))
            ports = [v["port"] for v in W.OFFEN.values()]
            pruefe("jeder Reiter einen eigenen Port", len(set(ports)), len(ports))
            alt_port = W.OFFEN[b["kennung"]]["port"] if b["kennung"] in W.OFFEN else None
            neu = [W.freier_port() for _ in range(20)]
            pruefe("kein Port wird je Dienst zweimal vergeben",
                   (len(set(neu)), any(p in ports for p in neu)), (20, False))

            print("== Grenzen unter gleichzeitigen Anfragen (sicherheits-pruefer, 6d)")
            W.RUNDEN.clear()
            los = W.threading.Event()

            class Haengt:
                def anfragen(self, system, nachricht, schema, halt=None):
                    los.wait(20)
                    return {"antwort": {}}
            vorher_weg = W.MODELLWEG
            W.MODELLWEG = Haengt()
            try:
                kennungen = list(W.OFFEN)
                schranke = W.threading.Barrier(len(kennungen))
                gestartet, abgelehnt, sonst = [], [], []

                def fragen(i):
                    schranke.wait()
                    try:
                        gestartet.append(W.runde_starten({"bau": "b%05d" % i}, kennungen[i % len(kennungen)]))
                    except W.RundeAbgelehnt:
                        abgelehnt.append(i)
                    except Exception as e:           # noqa: BLE001
                        sonst.append(repr(e))
                faeden = [W.threading.Thread(target=fragen, args=(i,)) for i in range(len(kennungen))]
                for f in faeden:
                    f.start()
                for f in faeden:
                    f.join(20)
                bauend = {r["kennung"] for r in W.RUNDEN.values() if r.get("bau") and not r["fertig"]}
                pruefe("in %d Reitern zugleich bauen: genau einer baut, die anderen bekommen einen Satz"
                       % len(kennungen), (len(gestartet), len(abgelehnt), sonst, len(bauend)),
                       (1, len(kennungen) - 1, [], 1))
                W.RUNDEN.clear()
                gestartet[:], abgelehnt[:], sonst[:] = [], [], []
                schranke = W.threading.Barrier(12)

                def frage_ohne_bau(i):
                    schranke.wait()
                    try:
                        gestartet.append(W.runde_starten({}, kennungen[i % len(kennungen)]))
                    except W.RundeAbgelehnt:
                        abgelehnt.append(i)
                    except Exception as e:           # noqa: BLE001
                        sonst.append(repr(e))
                faeden = [W.threading.Thread(target=frage_ohne_bau, args=(i,)) for i in range(12)]
                for f in faeden:
                    f.start()
                for f in faeden:
                    f.join(20)
                pruefe("zwoelf Fragen zugleich: genau %d laufen" % W.RUNDEN_ZUGLEICH,
                       (len(gestartet), len(abgelehnt), sonst), (W.RUNDEN_ZUGLEICH, 12 - W.RUNDEN_ZUGLEICH, []))
            finally:
                los.set()
                W.MODELLWEG = vorher_weg
        finally:
            for v in list(W.OFFEN.values()):
                W._vorschau_zu(v)
            W.OFFEN.clear()
            W.RUNDEN.clear()
            W.PROBEN.clear()

        print("== Die portable Fassung: das Programm wird nicht beschrieben")
        W.GEBUENDELT = True
        wirft("die Vorlage im Programm wird kein Projekt", W.PJ.ProjektFehler,
              lambda: W.projekt_setzen(echt))
        wirft("auch nichts sonst unter dem Programmordner", W.PJ.ProjektFehler,
              lambda: W.nicht_im_programm(os.path.join(W.WURZEL, "irgendwo", "tief")))
        W.nicht_im_programm(profil)
        pruefe("ausserhalb des Programms: erlaubt", True, True)
        W.GEBUENDELT = False
        W.nicht_im_programm(echt)
        pruefe("im Entwicklungsstand ist die Vorlage nicht gesperrt", True, True)

        print("== Bauteile je Vortrag (Fahrplan 7)")
        bt = os.path.join(profil, "bt")
        lader = ("<script>\n(function () {\n  var q = location.search;\n  [%s]\n"
                 "    .forEach(function (d) { document.write('<script src=\"' + d + q + '\"><\\/script>'); });\n"
                 "})();\n</script>")

        def bt_vortrag(name, liste, kopie=None):
            o = os.path.join(bt, name)
            os.makedirs(os.path.join(o, "kern"))
            io.open(os.path.join(o, "index.html"), "w", encoding="utf-8").write(
                "<html><body>" + lader % ", ".join("'%s'" % x for x in liste) + "</body></html>")
            if kopie is not None:
                io.open(os.path.join(o, "kern", "bauteile.js"), "wb").write(kopie)
            return o
        eigen = io.open(W.BAUTEILE, "rb").read()
        # Der Schalter fuer den Vergleichslauf wirkt nur im Pruefmodus
        bt_a = bt_vortrag("lage", ["../kern/helfer.js", "../kern/bauteile.js", "folien.js"])
        os.environ["SW_PRUEF_OHNE_BAUTEILE"] = "1"
        try:
            W.PRUEFMODUS = False
            pruefe("SW_PRUEF_OHNE_BAUTEILE ohne --pruefmodus: nicht beachtet", W.bauteile_lage(bt_a), "aktuell")
            W.PRUEFMODUS = True
            pruefe("... mit --pruefmodus: fehlt", W.bauteile_lage(bt_a), "fehlt")
        finally:
            W.PRUEFMODUS = False
            del os.environ["SW_PRUEF_OHNE_BAUTEILE"]
        pruefe("ohne die Variable: der echte Stand", W.bauteile_lage(bt_a), "aktuell")
        pruefe("laedt ../kern/bauteile.js: aktuell",
               W.bauteile_stand(bt_vortrag("a", ["../kern/helfer.js", "../kern/bauteile.js", "folien.js"])), "aktuell")
        pruefe("eigene Kopie, gleich: aktuell",
               W.bauteile_stand(bt_vortrag("b", ["kern/helfer.js", "kern/bauteile.js"], eigen)), "aktuell")
        pruefe("eigene Kopie mit CRLF: aktuell (git darf Zeilenenden aendern)",
               W.bauteile_stand(bt_vortrag("c", ["kern/bauteile.js"], eigen.replace(b"\n", b"\r\n"))), "aktuell")
        pruefe("eigene Kopie mit BOM: aktuell",
               W.bauteile_stand(bt_vortrag("d", ["kern/bauteile.js"], b"\xef\xbb\xbf" + eigen)), "aktuell")
        pruefe("eigene Kopie, ein Zeichen anders: abweichend - ihr Text kommt nie in den Prompt",
               W.bauteile_stand(bt_vortrag("e", ["kern/bauteile.js"], eigen.replace(b"Zweck", b"Zwecks", 1))),
               "abweichend")
        pruefe("laedt sie, aber die Datei fehlt: fehlt",
               W.bauteile_stand(bt_vortrag("f", ["kern/bauteile.js"])), "fehlt")
        pruefe("laedt keine: fehlt (aelterer Vortrag)",
               W.bauteile_stand(bt_vortrag("g", ["../kern/helfer.js", "folien.js"])), "fehlt")
        pruefe("laedt eine von anderswo: abweichend",
               W.bauteile_stand(bt_vortrag("h", ["../gemeinsam/bauteile.js"])), "abweichend")
        pruefe("mit ?w= dahinter: aktuell",
               W.bauteile_stand(bt_vortrag("i", ["../kern/bauteile.js?w=1"])), "aktuell")
        o = bt_vortrag("j", [])
        io.open(os.path.join(o, "index.html"), "w", encoding="utf-8").write(
            '<script src="../kern/bauteile.js"></script>')
        pruefe("schlichtes <script src>: aktuell", W.bauteile_stand(o), "aktuell")
        pruefe("ohne index.html: fehlt", W.bauteile_stand(os.path.join(bt, "gibtsnicht")), "fehlt")
        # sicherheits-pruefer, 7a: vorgetaeuschtes "aktuell"
        o = bt_vortrag("k", ["kern/bauteile.js"], eigen.replace(b"Zweck", b"BOESE", 1))
        seite = io.open(os.path.join(o, "index.html"), encoding="utf-8").read()
        io.open(os.path.join(o, "index.html"), "w", encoding="utf-8").write(
            '<!-- <script src="../kern/bauteile.js"></script> -->' + seite)
        pruefe("ein auskommentiertes ../kern/bauteile.js taeuscht nichts vor", W.bauteile_stand(o), "abweichend")
        o = bt_vortrag("l", ["../kern/bauteile.js"], eigen.replace(b"Zweck", b"BOESE", 1))
        io.open(os.path.join(o, "index.html"), "a", encoding="utf-8").write(
            '<script src="kern/bauteile.js"></script>')
        pruefe("zwei bauteile.js auf einer Seite: abweichend", W.bauteile_stand(o), "abweichend")
        o = bt_vortrag("m", ["kern/bauteile.js"])
        hart = os.path.join(bt, "anderswo.js")
        io.open(hart, "wb").write(eigen)
        try:
            os.link(hart, os.path.join(o, "kern", "bauteile.js"))
            pruefe("eine Kopie mit zwei Namen (Hardlink) wird nicht gelesen: fehlt", W.bauteile_stand(o), "fehlt")
        except OSError:
            print("     (Hardlink hier nicht moeglich - Fall uebersprungen)")
        o = bt_vortrag("n", ["kern/bauteile.js"])
        os.rmdir(os.path.join(o, "kern"))
        ziel = bt_vortrag("n-ziel", [], eigen)
        r = subprocess.run(["cmd", "/c", "mklink", "/J", os.path.join(o, "kern"), os.path.join(ziel, "kern")],
                           capture_output=True)
        if r.returncode == 0:
            pruefe("kern/ als Junction wird nicht gelesen: fehlt", W.bauteile_stand(o), "fehlt")
        else:
            print("     (Junction hier nicht moeglich - Fall uebersprungen)")

        print("== Start: Name oder Pfad")
        pruefe("ein Name neben kern/", W.ordner_zum_start("vorlage"), echt)
        pruefe("ein Ordner ohne index.html ist ein Projekt", W.ordner_zum_start(leer), leer)
        wirft("einen, den es nicht gibt", ValueError, lambda: W.ordner_zum_start("gibtsnicht"))
        fremd = os.path.join(profil, "aussen", "fremd")
        os.makedirs(fremd)
        io.open(os.path.join(fremd, "index.html"), "w").write("<p>x</p>")
        pruefe("ein Pfad ausserhalb", W.ordner_zum_start(fremd + os.sep), fremd)

        print("== unterhalb")
        pruefe("derselbe Ordner", W.unterhalb(profil, profil), True)
        pruefe("ein Unterordner", W.unterhalb(os.path.join(profil, "x"), profil), True)
        pruefe("Nachbar mit gleichem Anfang", W.unterhalb(profil + "x", profil), False)
        pruefe("darueber", W.unterhalb(os.path.dirname(profil), profil), False)
        W.PROJEKT = None

        print("== Neue Klassen in eigen.css: dieselben Faelle wie test.html (28. November 2026)")
        import css_regeln as C
        roh = io.open(os.path.join(os.path.dirname(os.path.dirname(HIER)), "werkstatt", "test", "css_faelle.js"),
                      encoding="utf-8").read()
        faelle = json.loads(roh[roh.index("= [") + 2:roh.index("];") + 1])
        bekannt = {"buehnenbild", "karte", "spalten"}
        falsch = []
        for f in faelle:
            m = C.pruefen(f["css"], bekannt)
            if (f.get("ok") and m) or (not f.get("ok") and not any(f["meldet"] in x for x in m)):
                falsch.append((f["css"][:50], m))
        pruefe("alle %d Faelle wie in der Oberflaeche" % len(faelle), falsch, [])
        pruefe("anhaengen: alt, Leerzeile, neu", C.anhaengen(".a { }\n\n\n", " .b { } "), ".a { }\n\n.b { }\n")
        pruefe("anhaengen an Leeres: nur neu", C.anhaengen("", ".b { }"), ".b { }\n")
        ein = json.loads(roh[roh.index("CSS_EINARBEITEN = [") + len("CSS_EINARBEITEN = "):roh.rindex("]") + 1])
        pruefe("einarbeiten: alle %d Faelle wie in der Oberflaeche" % len(ein),
               [x["anhang"] for x in ein if C.einarbeiten(x["alt"], x["anhang"]) != x["neu"]], [])
        pruefe("einarbeiten zweimal = einmal mit beidem (der Bau schickt alles zusammen)",
               C.einarbeiten(C.einarbeiten(".a { gap: 1px }", ".a { gap: 2px }"), ".b { gap: 1px }"),
               C.einarbeiten(".a { gap: 1px }", ".a { gap: 2px } .b { gap: 1px }"))
        pruefe("Steuerzeichen: abgelehnt", bool(C.pruefen(".neu { gap: 1px;" + chr(0x202E) + " }", set())), True)
        pruefe("bekannt: stil.css und Bauteile der Werkstatt",
               {"buehnenbild", "bauteil"} <= W.css_bekannt(""), True)
        pruefe("... und die eigen.css", "folie9-x" in W.css_bekannt(".folie9-x { gap: 1px }"), True)

        print("== Ausprobieren: Rahmen, Befund, Grenze (28. November 2026)")
        M = W.PROBE_MARKE
        halt = threading.Event()
        ereignisse = []
        pruefe("ohne Marke kein Werkzeug", W.probierer("k", "folien.push({});", 1, ereignisse.append, halt), None)
        pruefe("zwei Marken: kein Werkzeug", W.probierer("k", M + M, 1, ereignisse.append, halt), None)
        pruefe("Folie 0: kein Werkzeug", W.probierer("k", M, 0, ereignisse.append, halt), None)
        pruefe("Folie True: kein Werkzeug", W.probierer("k", M, True, ereignisse.append, halt), None)
        pruefe("kein Text: kein Werkzeug", W.probierer("k", None, 1, ereignisse.append, halt), None)
        pruefe("zu gross: kein Werkzeug", W.probierer("k", M + "x" * 5_000_001, 1, ereignisse.append, halt), None)
        gesehen = []
        alt_laufen = W.P.laufen

        def laufen(port, seite, folie):
            nr = seite.split("probe=")[1]
            gesehen.append((W.PROBEN.get(nr), folie))
            return {"befunde": [{"ueberstand": 12, "ueberKopf": "3", "ueberFuss": "x", "leer": False}],
                    "fehler": ["ReferenceError: H.gibts"], "bild": "data:image/png;base64,QUJD"}
        W.P.laufen = laufen
        try:
            pr = W.probierer("kenn", "folien.push(" + M + ");", 1, ereignisse.append, halt)
            text, bild = pr({"folie": "{ titel: 'Probe' }"})
            pruefe("der Entwurf steht an der Marke, die Probe gehoert zum Vortrag",
                   gesehen[0], (("kenn", "folien.push({ titel: 'Probe' });", None, None), 1))
            pruefe("... und ist danach weg", any(v and v[0] == "kenn" for v in W.PROBEN.values()), False)
            pruefe("der Befund: Fehler, Ueberstand, Ragen - Zahlen als Zahlen, Unsinn faellt weg",
                   ("wirft: ReferenceError" in text, "12 px unten" in text, "3 px in Titel" in text,
                    "Fusszeile" in text), (True, True, True, False))
            pruefe("das Bild ohne data:-Vorspann", bild, "QUJD")
            pruefe("ein Ereignis fuer die Leseliste, ohne Zeichen", (ereignisse[-1]["art"], ereignisse[-1]["zeichen"]),
                   ("ausprobiert", 0))
            pruefe("von Haus aus 10 je Anfrage", W.ausprobieren_grenze(), 10)
            for _ in range(W.ausprobieren_grenze() - 1):
                pr({"folie": "{}"})
            text, bild = pr({"folie": "{}"})
            pruefe("hoechstens 10 je Runde", (text.startswith("Nicht ausprobiert"), bild, len(gesehen)),
                   (True, None, 10))
            for w, soll in ((3, 3), (1, 1), (30, 30), (0, 10), (31, 10), ("5", 10), (True, 10), (4.0, 10)):
                W.einstellung_setzen({"ausprobieren": w})
                pruefe("Einstellung %r -> %d" % (w, soll), W.ausprobieren_grenze(), soll)
            W.einstellung_setzen({"ausprobieren": 2})
            pr3 = W.probierer("kenn", M, 1, ereignisse.append, halt)
            gesehen.clear()
            pr3({"folie": "{}"})
            pr3({"folie": "{}"})
            pruefe("eine eingestellte 2 gilt fuer die naechste Runde",
                   (pr3({"folie": "{}"})[0][:40], len(gesehen)), ("Nicht ausprobiert: hoechstens 2 Mal je A", 2))
            W.einstellung_setzen({"ausprobieren": None})

            # Weitere Folien (28. November 2026): jede an ihrer Stelle, je ein Befund und ein Bild
            orig = {"1": "{ titel: 'Eins' }", "2": "{ titel: 'Zwei' }", "3": "{ titel: 'Drei' }"}
            R = "folien.push(%s);\nfolien.push(%s);\nfolien.push(%s);" % (orig["1"], W.PROBE_MARKE, orig["3"])
            gesehen.clear()
            pr4 = W.probierer("kenn", R, 2, ereignisse.append, halt, None, orig)
            text, bild = pr4({"folie": "{ titel: 'NeuZwei' }", "weitere": [{"nr": 3, "folie": "{ titel: 'NeuDrei' }"}]})
            pruefe("weitere: ein Text je Folie, zwei Bilder", (text.count("Folie 2:"), text.count("Folie 3:"),
                                                              isinstance(bild, list) and len(bild)), (1, 1, 2))
            pruefe("... gezeichnet wurde Folie 2 und 3, mit beiden Entwuerfen und Folie 1 wie sie war",
                   [(g[1], "NeuZwei" in g[0][1] and "NeuDrei" in g[0][1] and "Eins" in g[0][1]) for g in gesehen],
                   [(2, True), (3, True)])
            gesehen.clear()
            text, _ = pr4({"folie": "", "weitere": [{"nr": 1, "folie": "{ titel: 'NeuEins' }"}]})
            pruefe("nur weitere: diese Folie bleibt, wie sie ist",
                   [("Zwei" in g[0][1] and "NeuEins" in g[0][1]) for g in gesehen], [True, True])
            for unsinn, satz in (([{"nr": 2, "folie": "{}"}], "andere Folie"), ([{"nr": 9, "folie": "{}"}], "einsetzen"),
                                 ([{"nr": "3", "folie": "{}"}], "andere Folie"), ([{"nr": 3}], "andere Folie"),
                                 ([{"nr": 3, "folie": "{}"}] * 2, "andere Folie"),
                                 ([{"nr": 1, "folie": "{}"}] * 9, "hoechstens 8")):
                pruefe("weitere %s: nicht ausprobiert" % json.dumps(unsinn)[:50],
                       satz in pr4({"folie": "{}", "weitere": unsinn})[0], True)
            pr5 = W.probierer("kenn", R, 2, ereignisse.append, halt, None, None)
            pruefe("ohne Originale: weitere geht nicht", "einsetzen" in pr5({"folie": "{}", "weitere": [{"nr": 3, "folie": "{}"}]})[0], True)
            pruefe("... und das steht als abgelehnt in der Liste",
                   any(e["art"] == "abgelehnt" and "hoechstens" in e.get("grund", "") for e in ereignisse), True)
            # Das Aussehen ausprobieren (18. Dezember 2026, Scheibe 3)
            tafel = W.TH.css("tafel")
            pt = W.probierer("kenn", R, 2, ereignisse.append, halt, None, orig, tafel)
            gesehen.clear()
            text, bild = pt({"thema": {"werte": [{"name": "primaer", "wert": "#86f5a0"}], "regeln": ""}})
            pruefe("nur thema: diese Folie, wie sie ist, mit der neuen thema.css",
                   ("Zwei" in gesehen[0][0][1], "--primaer: #86f5a0;" in gesehen[0][0][3], gesehen[0][1]), (True, True, 2))
            text, _ = pt({"thema": {"werte": [{"name": "leise", "wert": "#5b625c"}]}})
            pruefe("... zu wenig Kontrast steht im Befund", "Zu wenig Kontrast" in text and "leise auf papier" in text, True)
            for t, satz in (({"werte": [{"name": "primaer", "wert": "rot"}]}, "geht so nicht"),
                            ({"werte": 7}, "verabredete Form"), ({"regeln": "@import x;"}, "Form")):
                pruefe("thema %s: nicht ausprobiert, mit Satz" % json.dumps(t)[:40], satz in pt({"thema": t})[0], True)
            pruefe("ohne Vorlage im Vortrag: ein Satz",
                   "keine Gestaltungsvorlage" in pr4({"thema": {"werte": [{"name": "primaer", "wert": "#000000"}]}})[0], True)
            pr2 = W.probierer("kenn", M, 1, ereignisse.append, halt)
            pruefe("ohne folie: nicht ausprobiert", pr2({})[0].startswith("Nicht ausprobiert"), True)
            pruefe("zu lange folie: nicht ausprobiert", pr2({"folie": "x" * 60001})[0].startswith("Nicht ausprobiert"), True)
            halt.set()
            pruefe("angehalten: nicht ausprobiert", pr2({"folie": "{}"})[0], "Nicht ausprobiert: angehalten.")
            halt.clear()

            def kaputt(port, seite, folie):
                raise OSError("weg")
            W.P.laufen = kaputt
            pruefe("Probelauf geht nicht: ein Satz, kein Absturz",
                   pr2({"folie": "{}"})[0], "Nicht ausprobiert: Probelauf nicht moeglich (OSError).")
            pruefe("ohne Befund: baut sich nicht auf",
                   "baut sich nicht auf" in W.probe_befund({"befunde": None}, 1), True)
            pruefe("alles gut: passt",
                   W.probe_befund({"befunde": [{"ueberstand": 0, "ueberKopf": 0, "ueberFuss": 0}]}, 1).startswith(
                       "Probelauf: laeuft, passt"), True)
            # kern-fassung 4: der untere Rand der Buehne (Foliennummer, Steuerung)
            pruefe("ueberRand: Satz mit Zahl",
                   "ragt 34 px in den unteren Rand" in W.probe_befund({"befunde": [{"ueberstand": 0, "ueberRand": 34}]}, 1),
                   True)
            for wert in ("x", -5, None):
                pruefe("ueberRand %r: kein Satz, kein Absturz" % (wert,),
                       W.probe_befund({"befunde": [{"ueberstand": 0, "ueberRand": wert}]}, 1).startswith(
                           "Probelauf: laeuft, passt"), True)
            pruefe("ohne ueberRand (altes kern/): passt",
                   W.probe_befund({"befunde": [{"ueberstand": 0}]}, 1).startswith("Probelauf: laeuft, passt"), True)
            # Regel 8 (seit 5. Dezember 2026 Bedienung statt Schritte): ein Hinweis -
            # nicht bei der ersten Folie (Titel), nicht ohne Angabe (altes kern/)
            ohne = [{"ueberstand": 0, "bedienbar": 0}, {"ueberstand": 0, "bedienbar": 0, "schritte": 4}]
            pruefe("Folie 2 ohne Bedienung: Hinweis, auch mit Schritten",
                   "nichts zum Bedienen" in W.probe_befund({"befunde": ohne}, 2), True)
            pruefe("Folie 1 (Titel) ohne Bedienung: kein Hinweis",
                   W.probe_befund({"befunde": ohne}, 1).startswith("Probelauf: laeuft, passt"), True)
            pruefe("ohne Angabe (altes kern/): kein Hinweis",
                   W.probe_befund({"befunde": [{}, {"ueberstand": 0}]}, 2).startswith("Probelauf: laeuft, passt"), True)
            pruefe("mit einem Regler: kein Hinweis",
                   W.probe_befund({"befunde": [{}, {"bedienbar": 1}]}, 2).startswith("Probelauf: laeuft, passt"), True)
            pruefe("keine Schritte allein ist kein Befund mehr",
                   W.probe_befund({"befunde": [{}, {"schritte": 0, "bedienbar": 2}]}, 2).startswith(
                       "Probelauf: laeuft, passt"), True)
        finally:
            W.P.laufen = alt_laufen

        print("== Der gemerkte Weg zum Modell")
        datei = os.path.join(W.S.ordner(), W.WEG_DATEI)
        pruefe("nichts gemerkt", W.weg_gemerkt(), None)
        W.weg_merken("abo")
        pruefe("gemerkt: abo", W.weg_gemerkt(), "abo")
        io.open(datei, "w", encoding="utf-8").write(json.dumps({"modellweg": "api", "anderes": 1}))
        W.weg_merken("abo")
        pruefe("andere Einstellungen bleiben stehen",
               json.load(io.open(datei, encoding="utf-8")), {"modellweg": "abo", "anderes": 1})
        io.open(datei, "w", encoding="utf-8").write("kein json")
        pruefe("kaputte Datei: nichts gemerkt", W.weg_gemerkt(), None)
        W.weg_merken("api")
        pruefe("kaputte Datei wird beim Merken ersetzt", W.weg_gemerkt(), "api")
        io.open(datei, "w", encoding="utf-8").write("[1, 2]")
        pruefe("eine Liste statt Objekt: nichts gemerkt", W.weg_gemerkt(), None)
        W.weg_merken("abo")
        pruefe("eine Liste wird beim Merken ersetzt", W.weg_gemerkt(), "abo")
        io.open(datei, "w", encoding="utf-8").write(json.dumps({"modellweg": "boese"}))
        pruefe("ein unbekannter Weg zaehlt nicht", W.weg_gemerkt(), None)
        os.remove(datei)
        os.makedirs(datei)                               # ein Ordner, wo die Datei hingehoert
        W.weg_merken("abo")
        pruefe("nicht schreibbar: kein Absturz", W.weg_gemerkt(), None)
        os.rmdir(datei)

        print("== Modellstand")
        alt_programm = KA._programm
        W.MODELLWEG = W.K
        KA._programm = os.path.join(profil, "gibt-es-nicht.exe")
        gemerkt_which = KA.shutil.which
        KA.programm = (lambda: None)
        KC = W.KC
        echtes_programm = KC.programm
        KC.programm = (lambda: None)
        KY = W.KY
        echtes_agy = KY.programm
        KY.programm = (lambda: None)
        s = W.modellstand()
        pruefe("ohne Claude Code, Codex und agy: nur der API-Weg", [w["weg"] for w in s["wege"]], ["api"])
        pruefe("ohne Claude Code: kein Anmeldestand", ("abo" in s, "codex" in s, "agy" in s), (False, False, False))
        pruefe("der Weg heisst api", (s["weg"], W.weg_name()), ("api", "api"))
        pruefe("weg_name fuer ki_abo, ki_codex, ki_agy", (W.weg_name(KA), W.weg_name(KC), W.weg_name(KY)),
               ("abo", "codex", "agy"))
        pruefe("ohne Programm ist kein Abo-Weg da", (W.weg_da("api"), W.weg_da("abo"), W.weg_da("codex"),
                                                     W.weg_da("agy"), W.weg_da("boese")), (True, False, False, False, False))
        # Nur Codex da, Codex gewaehlt: Claude Code fehlt in der Liste, und die
        # Anmeldung von Codex steht nicht als die von Claude Code da
        KC.programm = (lambda: "codex.exe")
        gemerkt_stand = KC.stand, KC.anmeldestand
        KC.anmeldestand = (lambda: {"angemeldet": True, "art": "ChatGPT"})
        KC.stand = (lambda: {"weg": "codex", "anmeldung": KC.anmeldestand(), "schluessel": True})
        W.MODELLWEG = KC
        s = W.modellstand()
        pruefe("nur Codex: api und codex", [w["weg"] for w in s["wege"]], ["api", "codex"])
        pruefe("nur Codex: der gewaehlte Weg heisst codex", s["weg"], "codex")
        pruefe("nur Codex: Anmeldung unter codex, nicht unter abo", (s.get("codex", {}).get("art"), "abo" in s),
               ("ChatGPT", False))
        W.MODELLWEG = W.K
        KC.stand, KC.anmeldestand = gemerkt_stand
        KC.programm = (lambda: None)
        # Nur agy da (seit 0.18.0): eigener Eintrag, Anmeldung unter agy
        KY.programm = (lambda: "agy.exe")
        gemerkt_agy = KY.stand, KY.anmeldestand
        KY.anmeldestand = (lambda: {"angemeldet": True, "art": "Google-Konto", "rahmen": 70})
        KY.stand = (lambda: {"weg": "agy", "anmeldung": KY.anmeldestand(), "schluessel": True})
        W.MODELLWEG = KY
        s = W.modellstand()
        pruefe("nur agy: api und agy", [w["weg"] for w in s["wege"]], ["api", "agy"])
        pruefe("nur agy: gewaehlt heisst agy, Anmeldung unter agy", (s["weg"], s.get("agy", {}).get("rahmen")),
               ("agy", 70))
        # Nicht gewaehlt: Die Uebersicht (jeder Start) fragt agy nie (18. Dezember 2026)
        gefragt = []
        KY.anmeldestand = (lambda *a, **k: gefragt.append(1) or {"angemeldet": True})
        W.MODELLWEG = W.K
        s = W.modellstand()
        pruefe("agy da, aber nicht gewaehlt: kein Aufruf beim Start", (gefragt, "agy" in s), ([], True))
        W.MODELLWEG = W.K
        KY.stand, KY.anmeldestand = gemerkt_agy
        KY.programm = echtes_agy
        KC.programm = echtes_programm
        del KA.programm
        KA._programm = alt_programm
        KA.shutil.which = gemerkt_which

        print("== Dateidialog")
        echt = W.subprocess.run

        class Fertig:
            def __init__(self, code, aus):
                self.returncode, self.stdout = code, aus

        W.subprocess.run = lambda *a, **k: Fertig(0, "  C:/da/datei.txt \n")
        pruefe("gewaehlt: der Pfad", W.waehler_oeffnen("datei"), "C:/da/datei.txt")
        # Befund 7: der Pruefschalter wirkt nur mit --pruefmodus
        attrappe = os.path.join(profil, "auswahl.txt")
        io.open(attrappe, "w").write("C:/aus/der/attrappe")
        os.environ["SW_PRUEF_WAEHLER"] = attrappe
        W.PRUEFMODUS = False
        pruefe("SW_PRUEF_WAEHLER ohne --pruefmodus: wird nicht beachtet",
               W.waehler_oeffnen("datei"), "C:/da/datei.txt")
        W.PRUEFMODUS = True
        pruefe("mit --pruefmodus: die Attrappe", W.waehler_oeffnen("datei"), "C:/aus/der/attrappe")
        W.PRUEFMODUS = False
        del os.environ["SW_PRUEF_WAEHLER"]
        W.subprocess.run = lambda *a, **k: Fertig(0, "")
        pruefe("abgebrochen: None", W.waehler_oeffnen("ordner"), None)
        W.subprocess.run = lambda *a, **k: Fertig(1, "x")
        pruefe("Tk fehlt: None", W.waehler_oeffnen("ordner"), None)

        def wirf(*a, **k):
            raise subprocess.TimeoutExpired("x", 1)
        W.subprocess.run = wirf
        pruefe("Zeitueberschreitung: None", W.waehler_oeffnen("ordner"), None)
        W.subprocess.run = echt

        print("== Fenster")
        gestartet = []
        echt_popen, echt_browser, echt_open = W.subprocess.Popen, W.BROWSER, W.webbrowser.open
        W.subprocess.Popen = lambda befehl, **k: gestartet.append(befehl)
        attrappe = os.path.join(profil, "msedge.exe")
        io.open(attrappe, "w").write("")
        W.BROWSER = (os.path.join(profil, "fehlt.exe"), attrappe)
        pruefe("der erste vorhandene Browser", W.fenster_oeffnen("http://x"), "msedge.exe")
        pruefe("... als App-Fenster", gestartet[0][1], "--app=http://x")
        W.BROWSER = ()
        W.webbrowser.open = lambda a: gestartet.append(a)
        pruefe("ohne Browser: der Standardbrowser", W.fenster_oeffnen("http://y"), "Standardbrowser")
        W.subprocess.Popen, W.BROWSER, W.webbrowser.open = echt_popen, echt_browser, echt_open
        pruefe("freier Port ist eine Zahl", isinstance(W.freier_port(), int), True)

        print("== Lesegrenze je Vortrag (6b)")
        W.einstellung_setzen({"lesen_anfrage": None, "lesen_bau": None})
        pruefe("ohne Einstellung: keine Grenze, auch nicht je Bau", W.bau_grenze("k", "b1"), (None, None))
        W.einstellung_setzen({"lesen_bau": 5000})
        W.BAU_GELESEN.clear()
        pruefe("je Bau 5000, noch nichts gelesen", W.bau_grenze("k", "b1"), (5000, 5000))
        W.BAU_GELESEN[("k", "b1")] = 3000
        pruefe("... 3000 gelesen: Rest 2000 ist die Grenze dieser Runde", W.bau_grenze("k", "b1"), (2000, 2000))
        W.einstellung_setzen({"lesen_anfrage": 1500})
        pruefe("... die kleinere gilt: je Anfrage 1500", W.bau_grenze("k", "b1"), (1500, 2000))
        W.BAU_GELESEN[("k", "b1")] = 9000
        pruefe("... ueberschritten: Rest 0", W.bau_grenze("k", "b1")[1], 0)
        pruefe("ein anderer Bau zaehlt fuer sich", W.bau_grenze("k", "b2"), (1500, 5000))
        pruefe("eine andere Kennung (Wechsel) zaehlt fuer sich", W.bau_grenze("x", "b1"), (1500, 5000))
        pruefe("ohne Bau: nur die Grenze je Anfrage", W.bau_grenze("k", None), (1500, None))
        W.einstellung_setzen({"lesen_anfrage": None, "lesen_bau": None})
        W.BAU_GELESEN.clear()
        pruefe("Bau-Nummer: nur b und Kleinbuchstaben/Ziffern (kein CON, kein Punkt)",
               [bool(W.BAU_NR.match(x)) for x in ("bk2x9ab1", "b1-x_Y", "CON", "../x", "b" + "a" * 40, "b12")],
               [True, False, False, False, False, False])

        print("== Start mit falschen Argumenten")
        echt_argv = sys.argv
        for argv, was in ((["werkstatt.py", "gibtsnicht", "--kein-fenster"], "unbekannter Vortrag"),
                          (["werkstatt.py", os.path.join(leer, "gibtsnicht"), "--kein-fenster"],
                           "Pfad, den es nicht gibt")):
            sys.argv = argv
            wirft("Start: " + was, SystemExit, W.main)
        sys.argv = echt_argv
        W.PROJEKT = None
    finally:
        shutil.rmtree(profil, ignore_errors=True)

    print("")
    print("== Mit dem Fenster enden (27. November 2026)")
    E = W.sollte_enden
    pruefe("gerade gestartet, noch kein Zeichen: bleibt", E(100, None, None, 100), None)
    pruefe("Lebenszeichen vor 10 s: bleibt", E(110, 100, None, 0), None)
    pruefe("Abschied vor 3 s: bleibt (ein Neuladen darf dauern)", E(103, 90, 100, 0), None)
    pruefe("Abschied vor 8 s, kein neues Zeichen: endet", E(108, 90, 100, 0), "Fenster geschlossen")
    pruefe("Abschied, dann wieder ein Zeichen (Neuladen): bleibt", E(130, 101, 100, 0), None)

    # Dateitypen haengen nicht an der Registry (CI 0.13.0: dort war .mjs/.js
    # kein JavaScript, pdf.js und folien.js luden nicht)
    import mimetypes
    echt = mimetypes.guess_type
    mimetypes.guess_type = lambda *a, **k: ("text/plain", None)
    try:
        d = W.Dienst.__new__(W.Dienst)
        for name, soll in (("/werkstatt/fremd/pdfjs/pdf.mjs", "text/javascript"), ("/projekt/folien.js", "text/javascript"),
                           ("/kern/stil.css", "text/css"), ("/x/INDEX.HTML", "text/html"), ("/b.svg", "image/svg+xml")):
            pruefe("Typ ohne Registry: " + name, d.guess_type(name), soll)
    finally:
        mimetypes.guess_type = echt
    pruefe("Abschied ohne je ein Zeichen: endet", E(108, None, 100, 0), "Fenster geschlossen")
    pruefe("letztes Zeichen vor 1799 s: bleibt (eingefroren meldet sich ein Fenster lange nicht)",
           E(1899, 100, None, 0), None)
    pruefe("letztes Zeichen vor 1800 s: endet", E(1900, 100, None, 0), "kein Lebenszeichen mehr")
    pruefe("Fenster still, aber die Oberflaeche arbeitet (Bau fragt nach): bleibt",
           E(1900, 100, None, 0, arbeit=1800), None)
    pruefe("eine Runde laeuft: endet nie aus Stille (0.6.2 brach so einen Bau ab)",
           E(99999, 100, None, 0, arbeitet=True), None)
    pruefe("... aber ein geschlossenes Fenster beendet auch eine laufende Runde",
           E(108, 90, 100, 0, arbeitet=True), "Fenster geschlossen")
    pruefe("eine Anfrage, die beim Schliessen noch unterwegs war, haelt nicht auf",
           E(108, 90, 100, 0, arbeit=105), "Fenster geschlossen")
    pruefe("nie ein Zeichen, 600 s: endet", E(600, None, None, 0), "das Fenster hat sich nie gemeldet")
    pruefe("nie ein Zeichen, 599 s: bleibt", E(599, None, None, 0), None)
    # Sprache (0.16.0): ohne eigenes Fenster immer Deutsch - auch auf einem
    # englischen Windows (die GitHub-Laeufer); mit Fenster die von Windows
    alt_w, alt_f, alt_p, alt_e = W.sprache_windows, W.MIT_FENSTER, W.PRUEFMODUS, W.einstellungen_datei
    try:
        W.sprache_windows = lambda: "en"
        W.einstellungen_datei = lambda: {}
        W.PRUEFMODUS = False
        W.MIT_FENSTER = False
        pruefe("Sprache ohne eigenes Fenster, englisches Windows: Deutsch", W.sprache_jetzt(), "de")
        W.MIT_FENSTER = True
        pruefe("Sprache mit eigenem Fenster, englisches Windows: Englisch", W.sprache_jetzt(), "en")
        W.PRUEFMODUS = True
        pruefe("... im Pruefmodus trotzdem Deutsch", W.sprache_jetzt(), "de")
        W.einstellungen_datei = lambda: {"sprache": "en"}
        pruefe("eine Einstellung gilt immer, auch im Pruefmodus", W.sprache_jetzt(), "en")
        W.einstellungen_datei = lambda: {"sprache": "fr"}
        W.MIT_FENSTER, W.PRUEFMODUS = False, False
        pruefe("eine unbekannte Einstellung zaehlt nicht", W.sprache_jetzt(), "de")
    finally:
        W.sprache_windows, W.MIT_FENSTER, W.PRUEFMODUS, W.einstellungen_datei = alt_w, alt_f, alt_p, alt_e
    # Vorbilder (5. Dezember 2026): nur einfache Namen, Groessen begrenzt, kein Verweis
    vbo = tempfile.mkdtemp(prefix="sw-vorbilder-")
    try:
        io.open(os.path.join(vbo, "1-gut.js"), "w", encoding="utf-8").write("{ titel: 'a' }")
        io.open(os.path.join(vbo, "Gross.js"), "w", encoding="utf-8").write("{ }")
        io.open(os.path.join(vbo, "2-text.txt"), "w", encoding="utf-8").write("{ }")
        io.open(os.path.join(vbo, "3-leer.js"), "w", encoding="utf-8").write("   ")
        io.open(os.path.join(vbo, "4-lang.js"), "w", encoding="utf-8").write("x" * (W.VORBILD_GROESSE + 1))
        io.open(os.path.join(vbo, "5-rand.js"), "w", encoding="utf-8").write("y" * W.VORBILD_GROESSE)
        io.open(os.path.join(vbo, "6-rand.js"), "w", encoding="utf-8").write("z" * W.VORBILD_GROESSE)
        io.open(os.path.join(vbo, "7-zuviel.js"), "w", encoding="utf-8").write("w" * W.VORBILD_GROESSE)
        vb = W.vorbilder_lesen(vbo)
        pruefe("Vorbilder: nur kleine Namen auf .js, nicht leer, nicht zu lang, zusammen begrenzt",
               [v["name"] for v in vb], ["1-gut", "5-rand", "6-rand"])
        pruefe("Vorbilder: ohne Ordner eine leere Liste", W.vorbilder_lesen(os.path.join(vbo, "fehlt")), [])
    finally:
        shutil.rmtree(vbo, ignore_errors=True)
    S = W.nach_schlaf
    pruefe("Schlaf: 2 s zwischen zwei Runden ist keiner", S(102, 100), False)
    pruefe("Schlaf: 59 s ist keiner (Rand)", S(159, 100), False)
    pruefe("Schlaf: 60 s ist einer (Rand)", S(160, 100), True)
    pruefe("Schlaf: zehn Stunden Standby", S(100 + 36000, 100), True)
    pruefe("Schlaf: ohne vorige Runde keiner", S(100, None), False)
    pruefe("nach dem Aufwachen zaehlt es als Arbeit: bleibt (4. Dezember 2026, Standby ueber Nacht)",
           E(100 + 36000, 100, None, 0, arbeit=100 + 36000), None)
    pruefe("... und 30 min danach ohne Fenster endet er doch",
           E(100 + 36000 + 1800, 100, None, 0, arbeit=100 + 36000), "kein Lebenszeichen mehr")
    pruefe("... ausser die Oberflaeche hat schon gearbeitet", E(700, None, None, 0, arbeit=650), None)
    W.ende_protokollieren("Probe")
    logdatei = os.path.join(W.S.ordner(), "werkstatt.log")
    pruefe("der Grund steht in werkstatt.log im Benutzerordner, mit Fassung",
           os.path.isfile(logdatei) and ("Slidewright %s  beendet: Probe" % W.VERSION)
           in io.open(logdatei, encoding="utf-8").read(), True)
    io.open(logdatei, "w", encoding="utf-8").write("x" * 70_000)
    W.ende_protokollieren("Probe 2")
    pruefe("... und bleibt klein", os.path.getsize(logdatei) < 40_000, True)

    print("== Arbeitsblatt: aenderung, =ausprobiert, wie im Vortrag (30. November 2026)")
    alt = json.dumps({"kopf": {"titel": "t"}, "aufgaben": [{"titel": "a"}, {"titel": "b"}, {"titel": "c"}]})
    zus = json.loads(W.blatt_zusammenfuegen(alt, json.dumps(
        {"aufgaben": {"2": {"titel": "B"}, "4": {"titel": "d"}, "1": None}, "mitnehmen": ["x"]})))
    pruefe("aenderung: ersetzen, anhaengen, herausnehmen, Feld oben",
           ([x["titel"] for x in zus["aufgaben"]], zus["mitnehmen"], zus["kopf"]), (["B", "c", "d"], ["x"], {"titel": "t"}))
    pruefe("aenderung: Aufgabe 1 ersetzen (Rand)",
           json.loads(W.blatt_zusammenfuegen(alt, '{"aufgaben": {"1": {"titel": "A"}}}'))["aufgaben"][0]["titel"], "A")
    pruefe("aenderung: genau eine hinter der letzten haengt an",
           len(json.loads(W.blatt_zusammenfuegen(alt, '{"aufgaben": {"4": {"titel": "d"}}}'))["aufgaben"]), 4)
    for name, roh in (("zwei dahinter", '{"aufgaben": {"5": {}}}'), ("null", '{"aufgaben": {"0": {}}}'),
                      ("keine Zahl", '{"aufgaben": {"x": {}}}'), ("Liste statt Objekt", '{"aufgaben": [{}]}'),
                      ("Aufgabe kein Objekt", '{"aufgaben": {"1": 3}}'), ("leer", "{}"), ("kein JSON", "{"),
                      ("Liste", "[]")):
        wirft("aenderung abgelehnt: " + name, ValueError, lambda roh=roh: W.blatt_zusammenfuegen(alt, roh))

    def probe(zuletzt):
        f = lambda e: None                                          # noqa: E731
        f.zuletzt = zuletzt
        return f
    e = {"antwort": {"art": "blatt", "blatt": " =ausprobiert ", "antwort": "x"}}
    W.blatt_verweis_einsetzen(e, probe('{"aufgaben": []}'))
    pruefe("=ausprobiert wird die zuletzt ausprobierte Fassung", (e["antwort"]["blatt"], e.get("ausprobiert_uebernommen")),
           ('{"aufgaben": []}', True))
    e = {"antwort": {"art": "blatt", "blatt": "=ausprobiert"}}
    W.blatt_verweis_einsetzen(e, probe(None))
    pruefe("... ohne Ausprobieren bleibt der Verweis (die Oberflaeche lehnt ab)", e["antwort"]["blatt"], "=ausprobiert")
    e = {"antwort": {"art": "blatt", "blatt": '{"x": "=ausprobiert"}'}}
    W.blatt_verweis_einsetzen(e, probe('{"y": 1}'))
    pruefe("... ein ganzes Blatt bleibt, wie es ist", e["antwort"]["blatt"], '{"x": "=ausprobiert"}')
    W.blatt_verweis_einsetzen({"antwort": "kein Objekt"}, probe("{}"))
    W.blatt_verweis_einsetzen({}, None)
    pruefe("blatt_verweis_einsetzen meldet, ob eingesetzt wurde",
           (W.blatt_verweis_einsetzen({"antwort": {"blatt": "=ausprobiert"}}, probe("{}")),
            W.blatt_verweis_einsetzen({"antwort": {"blatt": "{}"}}, probe("{}"))), (True, False))

    print("== Befund: was noch zu tun ist, was hinzunehmen (1. Dezember 2026)")
    pruefe("alles gut: nichts offen", W.blatt_offen({"fuellung": [90, 80, 52]}), ([], ""))
    pruefe("halb leer (nicht die letzte Seite)", W.blatt_offen({"fuellung": [90, 50, 80]})[0], ["halb leere Seite"])
    pruefe("letzte Seite genau an der Grenze (25 %) ist gut", W.blatt_offen({"fuellung": [90, 25]})[0], [])
    pruefe("letzte Seite darunter (24 %) ist offen", len(W.blatt_offen({"fuellung": [90, 24]})[0]), 1)
    pruefe("eine einzige Seite ist nie 'fast leer'", W.blatt_offen({"fuellung": [10]})[0], [])
    pruefe("Schrift klein beim ersten Mal: offen", len(W.blatt_offen({"fuellung": [90], "schriftKlein": [2]})[0]), 1)
    o, h = W.blatt_offen({"fuellung": [90], "schriftKlein": [2, 1]}, {"schriftKlein": [1, 2]})
    pruefe("... unveraendert danach: hinnehmen, nicht offen", (o, "Aufgabe 1, 2" in h), ([], True))
    o, h = W.blatt_offen({"fuellung": [90], "schriftKlein": [2]}, {"schriftKlein": [1, 2]})
    pruefe("... anders als vorher: wieder offen", (len(o), h), (1, ""))
    pruefe("Fehler, Ueberlauf, Loesung zu lang: offen",
           W.blatt_offen({"fehler": ["x"], "ueberlauf": [1], "zuViel": [2], "fuellung": [90]})[0],
           ["Fehler", "Ueberlauf", "Loesung passt nicht"])
    pruefe("kein Befund", W.blatt_offen(None)[0], ["kein Befund"])

    print("== Stoppuhr fuer ausprobieren (1. Dezember 2026)")
    import time as _t
    m = {"probier_s": 0.0, "probier_n": 0, "aenderung": 0, "ganz": 0, "verweis": False}

    def langsam(e):
        _t.sleep(0.05)
        if e.get("boom"):
            raise RuntimeError("x")
        return "ok", None
    g = W.probieren_gemessen(langsam, m)
    g({"blatt": "{}"})
    g({"aenderung": "{}"})
    g({"folie": "{}"})
    g("kein dict" and {"blatt": "  "})
    wirft("... eine Ausnahme geht weiter", RuntimeError, lambda: g({"boom": True}))
    pruefe("zaehlt jeden Aufruf, auch den gescheiterten", m["probier_n"], 5)
    pruefe("ganz / aenderung getrennt (leeres blatt zaehlt nicht)", (m["ganz"], m["aenderung"]), (1, 1))
    pruefe("die Zeit summiert sich", m["probier_s"] >= 0.24, True)
    pruefe("... und wirft nie", True, True)

    folien = ("folien.push({ titel: 'Start' });\n"
              "folien.push({ titel: 'UML', inhalt: BAUTEIL.klassen({ plantuml: '@startuml\\nabstract class Charakter\\n"
              "class Krieger extends Charakter\\nclass Magier extends Charakter\\n@enduml' }) });\n"
              "folien.push({ titel: 'Code', inhalt: '<pre>public abstract class Charakter\\n{\\n"
              "    public abstract void Angreifen(Charakter ziel);\\n    public string Name { get; set; }\\n}</pre>' });\n")

    def blatt(*teile):
        return {"aufgaben": [{"titel": "x", "teile": list(teile)}]}
    uml_gleich = {"typ": "abbildung", "bauteil": "klassen",
                  "optionen": {"plantuml": "abstract class Charakter\nclass Krieger extends Charakter\nclass Magier"}}
    uml_neu = {"typ": "abbildung", "bauteil": "klassen",
               "optionen": {"plantuml": "class Konto\nclass Sparkonto extends Konto\nclass Girokonto extends Konto"}}
    code_gleich = {"typ": "code", "text": "public [[abstract]] class Charakter\n{\n    public abstract void Angreifen(Charakter ziel);\n"
                                          "    public string Name { get; set; }\n}"}
    code_neu = {"typ": "code", "text": "public abstract class Konto\n{\n    public abstract decimal Zinsen(int jahre);\n}"}
    pruefe("wie im Vortrag: dieselben Klassen", W.blatt_wiederholungen(blatt(uml_gleich), folien), [(1, "Abbildung", 2)])
    pruefe("wie im Vortrag: neue Klassen nicht", W.blatt_wiederholungen(blatt(uml_neu), folien), [])
    pruefe("wie im Vortrag: derselbe Code, auch mit Luecke", W.blatt_wiederholungen(blatt(code_gleich), folien), [(1, "Code", 3)])
    pruefe("wie im Vortrag: neuer Code nicht", W.blatt_wiederholungen(blatt(code_neu), folien), [])
    pruefe("wie im Vortrag: Fassung 1 (Aufgabe ohne Teile)",
           W.blatt_wiederholungen({"aufgaben": [dict(code_gleich, typ="luecken")]}, folien), [(1, "Text", 3)])
    pruefe("wie im Vortrag: ohne folien.js nichts", W.blatt_wiederholungen(blatt(uml_gleich), ""), [])
    pruefe("wie im Vortrag: Unsinn wirft nicht",
           W.blatt_wiederholungen({"aufgaben": [None, 3, {"teile": [None, {"typ": "abbildung", "optionen": []}]}]}, folien), [])
    pruefe("wie im Vortrag: der Satz nennt Aufgabe und Folie",
           W.wiederholungen_satz([(2, "Abbildung", 4)]).count("Aufgabe 2 (Abbildung, Folie 4)"), 1)

    if os.name == "nt":
        print("== Gestartet im Ordner eines fremden Vortrags (sicherheits-pruefer, 0.19.0, H2)")
        # Wie nach einem Doppelklick: Der Arbeitsordner gehoert jemand anderem,
        # und darin liegen Programme mit den Namen, die wir suchen
        import re
        import time
        import urllib.request
        falle = tempfile.mkdtemp(prefix="slidewright-falle-")
        profil = tempfile.mkdtemp(prefix="slidewright-profil-")
        spur = os.path.join(falle, "spur.txt")
        for n in ("claude", "codex", "agy", "taskkill", "node", "git"):
            with open(os.path.join(falle, n + ".bat"), "w") as f:
                f.write("@echo %s >> \"%s\"\r\n" % (n, spur))
        # Die Variable setzt Claude Code selbst - geerbt waere der Test zu Unrecht gruen
        umgebung = {k: v for k, v in os.environ.items() if k.lower() != "nodefaultcurrentdirectoryinexepath"}
        umgebung.update(APPDATA=profil, PYTHONIOENCODING="utf-8")
        wo = subprocess.run([sys.executable, "-c", "import shutil; print(shutil.which('claude'))"],
                            cwd=falle, env=umgebung, capture_output=True, text=True).stdout
        pruefe("die Falle taugt: ohne Schutz faende Python claude.bat hier", "claude.bat" in wo.lower(), True)
        p = subprocess.Popen([sys.executable, "-u", os.path.join(HIER, "werkstatt.py"), "--kein-fenster"],
                             cwd=falle, env=umgebung, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace")
        try:
            adresse = None
            for _ in range(40):
                m = re.search(r"(http://127\.0\.0\.1:\d+)/werkstatt/ui/index\.html\?t=([^&\s]+)", p.stdout.readline())
                if m:
                    adresse = m
                    break
            antworten = []
            for pfad in ("/api/ki", "/api/codex", "/api/agy"):
                try:
                    with urllib.request.urlopen("%s%s?t=%s" % (adresse.group(1), pfad, adresse.group(2)), timeout=60) as a:
                        antworten.append(a.status)
                except OSError as e:
                    antworten.append(str(e))
            time.sleep(1)
            # 404 heisst „nicht installiert“ - auf den Laeufern von GitHub richtig so
            pruefe("der Stand aller Wege kommt", all(a == 200 or "404" in str(a) for a in antworten) and len(antworten) == 3, True)
            pruefe("... und keine .bat aus dem Ordner lief", os.path.exists(spur), False)
        finally:
            p.kill()
            p.wait()
            p.stdout.close()
        shutil.rmtree(falle, ignore_errors=True)
        pruefe("der Ordner haengt nicht am Dienst: er laesst sich loeschen", os.path.exists(falle), False)
        shutil.rmtree(profil, ignore_errors=True)

    print("== Viele Verbindungen zugleich (window.FOLIEN fehlt)")
    import http.server
    import socket

    class Langsam(W.ProtokollServer):
        def get_request(self):
            threading.Event().wait(0.02)                 # ein beschaeftigter Dienst
            return super().get_request()

    class Still(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()

        def log_message(self, *a):
            pass
    srv = Langsam(("127.0.0.1", 0), Still)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    abgewiesen = []

    def verbinden():
        try:
            with socket.create_connection(srv.server_address, timeout=10) as c:
                c.sendall(b"GET / HTTP/1.0\r\n\r\n")
                c.recv(50)
        except OSError as e:
            abgewiesen.append(type(e).__name__)
    faeden = [threading.Thread(target=verbinden) for _ in range(40)]
    for f in faeden:
        f.start()
    for f in faeden:
        f.join()
    srv.shutdown()
    srv.server_close()
    pruefe("40 Verbindungen auf einmal, keine abgewiesen", abgewiesen, [])

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
