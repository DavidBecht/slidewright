"""pruefe_projekte.py -- Welche Ordner ein Projekt werden duerfen, und die Liste.

    python host/lokal/pruefe_projekte.py

Reines Python, kein Dienst, kein Browser. Das Benutzerprofil (APPDATA) und
der Benutzerordner (USERPROFILE) zeigen in einen Wegwerfordner - die Liste
des Nutzers wird nie angefasst. Rueckgabewert 0, wenn alles besteht.
"""

import io
import json
import os
import shutil
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, HIER)

fehler = 0


def pruefe(name, ist, soll):
    global fehler
    if ist == soll:
        print("OK   %-62s %s" % (name, str(ist)[:36]))
    else:
        fehler += 1
        print("FEHL %-62s %r statt %r" % (name, ist, soll))


def wirft(name, fn, enthaelt=""):
    global fehler
    import projekte as PJ
    try:
        fn()
    except PJ.ProjektFehler as e:
        if enthaelt in str(e):
            print("OK   %-62s %s" % (name, str(e)[:36]))
        else:
            fehler += 1
            print("FEHL %-62s %r" % (name, str(e)))
        return
    except Exception as e:                                    # noqa: BLE001
        fehler += 1
        print("FEHL %-62s warf %r" % (name, e))
        return
    fehler += 1
    print("FEHL %-62s warf nicht" % name)


def vortrag(pfad):
    os.makedirs(pfad, exist_ok=True)
    io.open(os.path.join(pfad, "index.html"), "w").write("<p>x</p>")
    return pfad


def main():
    tmp = tempfile.mkdtemp(prefix="slidewright-pj-")
    heim = os.path.join(tmp, "heim")
    os.makedirs(heim)
    os.environ["APPDATA"] = os.path.join(tmp, "profil")
    os.environ["XDG_CONFIG_HOME"] = os.environ["APPDATA"]
    os.environ["USERPROFILE"] = heim
    for n in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer"):
        os.environ.pop(n, None)
    import projekte as PJ
    import schluessel as S
    try:
        print("== Was nie ein Projekt wird")
        wirft("nichts angegeben", lambda: PJ.pruefen(""), "Kein Ordner")
        wirft("kein Text", lambda: PJ.pruefen(None), "Kein Ordner")
        wirft("gibt es nicht", lambda: PJ.pruefen(os.path.join(tmp, "nix")), "gibt es nicht")
        wirft("ein Netzwerkpfad", lambda: PJ.pruefen("\\\\server\\freigabe"), "Netzwerk")
        # Befund 2 des sicherheits-pruefer: gemischte Schraegstriche
        for unc in ("\\/127.0.0.1/C$/Windows", "/\\127.0.0.1\\C$\\Users", "//server/x",
                    "\\\\?\\UNC\\server\\x"):
            wirft("Netzwerkpfad %r" % unc, lambda u=unc: PJ.pruefen(u), "Netzwerk")
        pruefe("netzpfad() erkennt jede Schreibweise",
               [PJ.netzpfad(x) for x in ("\\\\a\\b", "//a/b", "\\/a/b", "/\\a\\b", "C:\\a", "/a")],
               [True, True, True, True, False, False])
        # Befund 6: nur vollstaendige Pfade
        for halb in ("C:", "relativ\\ordner", "\\ohne\\laufwerk", ".", "a\x00b"):
            wirft("kein vollstaendiger Pfad: %r" % halb, lambda h=halb: PJ.pruefen(h), "")
        wirft("ein ganzes Laufwerk", lambda: PJ.pruefen(os.path.splitdrive(tmp)[0] + os.sep), "Laufwerk")
        wirft("der ganze Benutzerordner", lambda: PJ.pruefen(heim), "Benutzerordner")
        wirft("der Temp-Ordner selbst", lambda: PJ.pruefen(tempfile.gettempdir()), "Temp")
        if os.environ.get("WINDIR"):
            wirft("Windows", lambda: PJ.pruefen(os.environ["WINDIR"]), "System")
            wirft("ein Ordner unter Windows", lambda: PJ.pruefen(os.path.join(os.environ["WINDIR"], "System32")), "System")
        os.makedirs(S.ordner(), exist_ok=True)
        wirft("der Ordner mit den Einstellungen", lambda: PJ.pruefen(S.ordner()), "")
        wirft("ein Ordner, der die Einstellungen enthaelt",
              lambda: PJ.pruefen(os.path.dirname(S.ordner())), "Einstellungen")

        print("== Was nur mit zweitem Klick ein Projekt wird")
        for name in ("Desktop", "Documents", "Dokumente", "Downloads"):
            os.makedirs(os.path.join(heim, name), exist_ok=True)
            frage = PJ.pruefen(os.path.join(heim, name))
            pruefe("%s: Rueckfrage" % name, bool(frage) and name in frage, True)
        pruefe("ein Ordner darin: keine Rueckfrage",
               PJ.pruefen(vortrag(os.path.join(heim, "Desktop", "Mein Vortrag"))), None)
        od = os.path.join(tmp, "OneDrive - Schule")
        os.makedirs(od)
        os.environ["OneDriveCommercial"] = od
        pruefe("die OneDrive-Wurzel: Rueckfrage", bool(PJ.pruefen(od)), True)
        os.makedirs(os.path.join(od, "Desktop"))
        pruefe("Desktop in OneDrive: Rueckfrage", bool(PJ.pruefen(os.path.join(od, "Desktop"))), True)
        os.environ.pop("OneDriveCommercial")
        viele = os.path.join(tmp, "viele")
        os.makedirs(viele)
        for i in range(PJ.VIELE_DATEIEN + 1):
            open(os.path.join(viele, "%d.txt" % i), "w").close()
        pruefe("mehr als %d Dateien: Rueckfrage" % PJ.VIELE_DATEIEN, bool(PJ.pruefen(viele)), True)
        os.remove(os.path.join(viele, "0.txt"))
        pruefe("genau %d Dateien: keine" % PJ.VIELE_DATEIEN, PJ.pruefen(viele), None)
        os.makedirs(os.path.join(viele, "node_modules"))
        for i in range(10):
            open(os.path.join(viele, "node_modules", "%d.js" % i), "w").close()
        pruefe("node_modules zaehlt nicht mit", PJ.pruefen(viele), None)
        pruefe("ein Ordner unter Temp darf (ausgepacktes Zip)",
               PJ.pruefen(vortrag(os.path.join(tmp, "zip", "vortrag"))), None)

        print("== Die Liste")
        pruefe("leer am Anfang", PJ.liste(), [])
        a = vortrag(os.path.join(tmp, "a"))
        b = vortrag(os.path.join(tmp, "b"))
        PJ.vertrauen(a)
        PJ.vertrauen(b)
        pruefe("neueste zuerst", [p["name"] for p in PJ.liste()], ["b", "a"])
        PJ.vertrauen(a)
        pruefe("wieder geoeffnet: nach vorn, nicht doppelt", [p["name"] for p in PJ.liste()], ["a", "b"])
        PJ.vertrauen(a + os.sep)
        pruefe("anders geschrieben ist derselbe", len(PJ.liste()), 2)
        pruefe("vertraut: a", PJ.vertraut(a), True)
        pruefe("vertraut: ein anderer nicht", PJ.vertraut(heim), False)
        wirft("vertrauen prueft vorher", lambda: PJ.vertrauen(heim), "Benutzerordner")
        os.remove(os.path.join(b, "index.html"))
        pruefe("ohne index.html: steht da, als fehlend", [p["fehlt"] for p in PJ.liste()], [False, True])
        PJ.vergessen(b)
        pruefe("vergessen", [p["name"] for p in PJ.liste()], ["a"])
        PJ.vergessen(os.path.join(tmp, "gab-es-nie"))
        pruefe("Unbekanntes vergessen: nichts passiert", len(PJ.liste()), 1)
        for i in range(PJ.LISTE_MAX + 5):
            PJ.vertrauen(vortrag(os.path.join(tmp, "viel", "v%02d" % i)))
        pruefe("hoechstens %d Eintraege" % PJ.LISTE_MAX, len(PJ.liste()), PJ.LISTE_MAX)
        datei = os.path.join(S.ordner(), PJ.DATEI)
        pruefe("die Liste liegt im Benutzerordner", os.path.isfile(datei), True)
        io.open(datei, "w").write("kein json")
        pruefe("kaputte Datei: leere Liste statt Absturz", PJ.liste(), [])
        io.open(datei, "w").write("[1, 2]")
        pruefe("eine Liste statt Objekt: leer", PJ.liste(), [])
        io.open(datei, "w").write(json.dumps({"projekte": [{"pfad": a}, {"kaputt": 1}, "x"]}))
        pruefe("Unsinn darin wird uebergangen", [p["name"] for p in PJ.liste()], ["a"])

        print("== Neu aus der Vorlage")
        eltern = os.path.join(tmp, "neu")
        os.makedirs(eltern)
        ziel = PJ.neu_aus_vorlage(eltern, "Pipelining 4AHIF", WURZEL)
        pruefe("der Ordner entsteht", ziel, os.path.join(eltern, "Pipelining 4AHIF"))
        for d in ("index.html", "folien.js", "eigen.css", "bilder.js",
                  os.path.join("kern", "vortrag.js"), os.path.join("kern", "stil.css"),
                  os.path.join("kern", "helfer.js")):
            pruefe("mit " + d, os.path.isfile(os.path.join(ziel, d)), True)
        pruefe("ohne werkstatt.json der Vorlage", os.path.exists(os.path.join(ziel, "werkstatt.json")), False)
        pruefe("ohne ihren Verlauf", os.path.exists(os.path.join(ziel, ".slidewright")), False)
        index = io.open(os.path.join(ziel, "index.html"), encoding="utf-8").read()
        pruefe("die index.html laedt kern/ statt ../kern/",
               ("'../kern/" not in index and '"../kern/' not in index and "'kern/helfer.js'" in index
                and 'href="kern/stil.css"' in index), True)
        pruefe("kern/ ist eine echte Kopie",
               io.open(os.path.join(ziel, "kern", "vortrag.js"), "rb").read() ==
               io.open(os.path.join(WURZEL, "kern", "vortrag.js"), "rb").read(), True)
        pruefe("der Lizenzhinweis reist mit", "MIT" in io.open(os.path.join(ziel, "kern", "vortrag.js"),
                                                                encoding="utf-8").read(2000), True)
        pruefe("die Vorlage selbst ist unveraendert",
               "'../kern/helfer.js'" in io.open(os.path.join(WURZEL, "vorlage", "index.html"),
                                                encoding="utf-8").read(), True)
        pruefe("es ist ein Vortrag", PJ.ist_vortrag(ziel), True)
        wirft("denselben Namen noch einmal", lambda: PJ.neu_aus_vorlage(eltern, "Pipelining 4AHIF", WURZEL),
              "gibt es dort schon")
        for falsch in ("", "   ", "a/b", "a\\b", "C:", "x?", ".versteckt", "punkt.",
                       "CON", "con", "NUL", "Aux.txt", "COM1", "lpt9", "conin$", "CONOUT$",
                       "a\u202egpj.exe", "null\u200bbreite", "tab\tzeichen",
                       "x" * 81, "neu\nzeile"):
            wirft("unbrauchbarer Name %r" % falsch, lambda f=falsch: PJ.neu_aus_vorlage(eltern, f, WURZEL),
                  "Name")
        pruefe("... und davon ist nichts liegen geblieben", sorted(os.listdir(eltern)), ["Pipelining 4AHIF"])
        pruefe("Namen, die nur so aehnlich klingen, gehen",
               [os.path.basename(PJ.neu_aus_vorlage(eltern, n, WURZEL)) for n in ("Console", "Auxiliar", "com10")],
               ["Console", "Auxiliar", "com10"])
        # Befund 3: erst pruefen, dann schreiben
        appdata = os.environ["APPDATA"]
        os.makedirs(appdata, exist_ok=True)
        wirft("in den Einstellungen von Slidewright: abgelehnt",
              lambda: PJ.neu_aus_vorlage(S.ordner(), "boese", WURZEL), "")
        pruefe("... und nichts angelegt", os.path.exists(os.path.join(S.ordner(), "boese")), False)
        if os.environ.get("WINDIR"):
            wirft("in einem Systemordner: abgelehnt, bevor etwas entsteht",
                  lambda: PJ.neu_aus_vorlage(os.environ["WINDIR"], "boese", WURZEL), "System")
        wirft("eltern relativ", lambda: PJ.neu_aus_vorlage("neu", "x", WURZEL), "vollstaendig")
        wirft("eltern als Netzwerkpfad", lambda: PJ.neu_aus_vorlage("\\/127.0.0.1/C$/x", "x", WURZEL), "Netzwerk")
        gross = PJ.neu_aus_vorlage(eltern.upper() if os.name == "nt" else eltern, "Schreibweise", WURZEL)
        pruefe("der neue Pfad behaelt die Schreibweise des Namens", os.path.basename(gross), "Schreibweise")
        wirft("in einem Ordner, den es nicht gibt",
              lambda: PJ.neu_aus_vorlage(os.path.join(tmp, "nix"), "x", WURZEL), "gibt es nicht")
        pruefe("Leerraum am Rand wird abgeschnitten",
               os.path.basename(PJ.neu_aus_vorlage(eltern, "  Rand  ", WURZEL)), "Rand")
        pruefe("Umlaute und Leerzeichen im Namen gehen",
               os.path.isdir(PJ.neu_aus_vorlage(eltern, "Größe & Maß 2026", WURZEL)), True)
        kaputt = os.path.join(tmp, "kaputte-wurzel")
        os.makedirs(os.path.join(kaputt, "vorlage"))
        try:
            PJ.neu_aus_vorlage(eltern, "halb", kaputt)
            pruefe("ohne kern/ in der Wurzel: Fehler", False, True)
        except Exception:                                     # noqa: BLE001
            pruefe("ohne kern/ in der Wurzel: Fehler, und nichts bleibt halb liegen",
                   os.path.exists(os.path.join(eltern, "halb")), False)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
