"""pruefe_unterlagen.py -- Prueft host/lokal/unterlagen.py.

    python host/lokal/pruefe_unterlagen.py

Reines Python, kein Browser, keine Abhaengigkeit. Laeuft in einem
Wegwerfordner und fasst nichts im Projekt an.
"""

import io
import json
import os
import shutil
import sys
import tempfile

# Die Pruefung benutzt mit Absicht Dateinamen in fremden Schriften. Eine
# Windows-Konsole in cp1252 kann die nicht ausgeben - dann lieber е
# zeigen als mitten in der Pruefung abstuerzen.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="backslashreplace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unterlagen as U                                       # noqa: E402

fehler = 0


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s%s" % (name, ("  -> " + str(zusatz)) if zusatz else ""))


def datei(pfad, inhalt=""):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with io.open(pfad, "w", encoding="utf-8", newline="\n") as f:
        f.write(inhalt)


def main():
    arbeit = tempfile.mkdtemp(prefix="slidewright-unterlagen-")
    try:
        wurzel = os.path.join(arbeit, "slidewright")
        vortrag = os.path.join(wurzel, "meinvortrag")
        stoff = os.path.join(arbeit, "stoff")

        datei(os.path.join(vortrag, "folien.js"), "folien.push({});\n")
        datei(os.path.join(vortrag, "index.html"), "<html></html>")
        datei(os.path.join(stoff, "skript.md"), "Hallo Welt mit Ümlaut.")   # 22
        datei(os.path.join(stoff, "code", "haupt.c"), "int main(){}")       # 11
        datei(os.path.join(stoff, "bild.png"), "nicht text")
        datei(os.path.join(stoff, "node_modules", "mist.js"), "x" * 5000)
        datei(os.path.join(stoff, ".git", "config"), "x" * 5000)

        print("== Einstellungen")
        e = U.einstellungen_lesen(vortrag)
        pruefe("ohne Datei kommt eine leere Fassung",
               e == {"version": 1, "unterlagen": [], "vorlagen": [], "chat": []}, e)

        # Der Chatverlauf: nur saubere Runden, gekappt, und er bleibt stehen,
        # wenn die Oberflaeche die Unterlagen schreibt (sie kennt ihn dabei nicht)
        runde = {"folie": 2, "wunsch": "kuerzer", "antwort": "Gekuerzt.",
                 "ergebnis": "uebernommen", "zeit": "2026-11-23 01:00"}
        U.einstellungen_schreiben(vortrag, {"unterlagen": [], "vorlagen": [],
                                        "chat": [runde, {"folie": "x"}, "unsinn",
                                                 {"folie": -1, "wunsch": "a"},
                                                 {"folie": 10001, "wunsch": "z"},
                                                 {"folie": True, "wunsch": "b"}]})
        c = U.einstellungen_lesen(vortrag)["chat"]
        pruefe("Chat: nur gueltige Runden bleiben", c == [runde], c)
        U.einstellungen_schreiben(vortrag, {"unterlagen": [{"pfad": "a", "aktiv": True}], "vorlagen": []})
        c = U.einstellungen_lesen(vortrag)["chat"]
        pruefe("Chat bleibt, wenn die Unterlagen geschrieben werden", c == [runde], c)
        viele = [dict(runde, wunsch="w%d" % i, antwort="x" * 9000) for i in range(U.CHAT_MAX + 30)]
        U.einstellungen_schreiben(vortrag, {"chat": viele})
        c = U.einstellungen_lesen(vortrag)["chat"]
        pruefe("Chat: hoechstens CHAT_MAX Runden, die neuesten",
               (len(c), c[-1]["wunsch"]) == (U.CHAT_MAX, "w%d" % (U.CHAT_MAX + 29)), len(c))
        pruefe("Chat: Texte gekappt", len(c[0]["antwort"]) == U.CHAT_TEXT, len(c[0]["antwort"]))
        U.einstellungen_schreiben(vortrag, {"chat": []})

        # Die Leseliste einer Runde (5b): Art, Pfad, Zeichen, Grund - nie Inhalt
        gelesen = [{"art": "lesen", "pfad": "skript/a.md", "zeichen": 120, "inhalt": "GEHEIMER-INHALT"},
                   {"art": "abgelehnt", "pfad": ".env", "zeichen": 0, "grund": "gesperrt"},
                   {"art": "schreiben", "pfad": "x"}, "unsinn",
                   {"art": "liste", "pfad": "p" * 900, "zeichen": -5},
                   {"art": "suchen", "pfad": ".", "zeichen": True}]
        U.einstellungen_schreiben(vortrag, {"chat": [dict(runde, gelesen=gelesen)]})
        g = U.einstellungen_lesen(vortrag)["chat"][0]["gelesen"]
        pruefe("Leseliste: nur bekannte Arten, nur Art/Pfad/Zeichen/Grund",
               [e["art"] for e in g] == ["lesen", "abgelehnt", "liste", "suchen"]
               and "GEHEIMER-INHALT" not in str(g) and g[1].get("grund") == "gesperrt", g)
        pruefe("Leseliste: unsinnige Zeichenzahl wird 0, langer Pfad gekappt",
               (g[2]["zeichen"], g[3]["zeichen"], len(g[2]["pfad"])) == (0, 0, 300), g)
        U.einstellungen_schreiben(vortrag, {"chat": [dict(runde, gelesen=[gelesen[0]] * (U.GELESEN_MAX + 20))]})
        pruefe("Leseliste: hoechstens GELESEN_MAX Eintraege",
               len(U.einstellungen_lesen(vortrag)["chat"][0]["gelesen"]) == U.GELESEN_MAX)
        U.einstellungen_schreiben(vortrag, {"chat": [runde]})
        pruefe("ohne Leseliste: kein leeres Feld", "gelesen" not in U.einstellungen_lesen(vortrag)["chat"][0])
        # Die Pruefung eines Arbeitsblatts (0.11.0): Satz und Leseliste bleiben, nur bei art blatt
        U.einstellungen_schreiben(vortrag, {"chat": [dict(runde, art="blatt", pruefung="x" * 500,
                                                          pruefGelesen=gelesen + ["unsinn", {"art": 3}]),
                                                     dict(runde, pruefung="nur beim Blatt", pruefGelesen=gelesen)]})
        c = U.einstellungen_lesen(vortrag)["chat"]
        pruefe("Pruefung: Satz gekuerzt, Leseliste gesaeubert, nur bei Blatt-Runden",
               len(c[0]["pruefung"]) == 200 and len(c[0]["pruefGelesen"]) == len(U.gelesen_saeubern(gelesen))
               and "pruefung" not in c[1] and "pruefGelesen" not in c[1], c)
        U.einstellungen_schreiben(vortrag, {"chat": [dict(runde, gelesen=[
            {"art": "suchen", "pfad": ".", "zeichen": 9, "dateien": ["a.md", "b/c.md"], "text": "GEHEIM"}])]})
        g = U.einstellungen_lesen(vortrag)["chat"][0]["gelesen"][0]
        pruefe("Suche: die Dateien mit Treffern bleiben, der Suchtext nicht",
               g.get("dateien") == ["a.md", "b/c.md"] and "text" not in g, g)

        # Die rohe Antwort einer abgelehnten Runde (29. November 2026)
        roh = [dict(runde, roh='{"folie":"%d"}' % i) for i in range(U.ROH_ANZAHL + 3)]
        roh += [dict(runde, roh="x" * (U.CHAT_ROH + 1)), dict(runde, roh=""), dict(runde, roh={"folie": 1}),
                dict(runde, roh="y" * U.CHAT_ROH)]
        U.einstellungen_schreiben(vortrag, {"chat": roh})
        c = U.einstellungen_lesen(vortrag)["chat"]
        mit = [r["roh"] for r in c if "roh" in r]
        pruefe("roh: zu lang, leer oder kein Text faellt weg; genau an der Grenze bleibt",
               "y" * U.CHAT_ROH in mit and not any(len(x) > U.CHAT_ROH or not x for x in mit), len(mit))
        pruefe("roh: nur die juengsten ROH_ANZAHL bleiben",
               len(mit) == U.ROH_ANZAHL and mit[0] == '{"folie":"%d"}' % 4, mit[:2])
        # Runden zum Arbeitsblatt (0.8.1): art bleibt, immer ohne Folie; eine
        # fremde art faellt weg
        U.einstellungen_schreiben(vortrag, {"chat": [dict(runde, art="blatt", folie=3, roh='{"blatt":"{}"}'),
                                                     dict(runde, art="<b>")]})
        c = U.einstellungen_lesen(vortrag)["chat"]
        pruefe("Blatt-Runde: art bleibt, folie 0, roh bleibt",
               c[0].get("art") == "blatt" and c[0]["folie"] == 0 and c[0].get("roh") == '{"blatt":"{}"}', c[0])
        pruefe("eine fremde art faellt weg", "art" not in c[1], c[1])
        U.einstellungen_schreiben(vortrag, {"chat": []})

        datei(os.path.join(vortrag, "werkstatt.json"), "{kaputt")
        pruefe("kaputte Datei wirft nicht",
               U.einstellungen_lesen(vortrag)["unterlagen"] == [])

        # Seit 6a: werkstatt.json wird nie mehr geschrieben - Unterlagen sind
        # das Projekt. Nur der Chat geht nach .slidewright/chat.json.
        vorher = io.open(os.path.join(vortrag, "werkstatt.json"), encoding="utf-8").read()
        U.einstellungen_schreiben(vortrag, {"unterlagen": [{"pfad": "../stoff", "aktiv": True}],
                                            "vorlagen": [{"pfad": "x"}], "boeses": "feld"})
        pruefe("Unterlagen schreiben: werkstatt.json bleibt, wie sie ist",
               io.open(os.path.join(vortrag, "werkstatt.json"), encoding="utf-8").read() == vorher)
        U.einstellungen_schreiben(vortrag, {"chat": [runde], "unterlagen": [{"pfad": "y", "aktiv": True}]})
        pruefe("... auch zusammen mit dem Chat",
               io.open(os.path.join(vortrag, "werkstatt.json"), encoding="utf-8").read() == vorher)
        pruefe("Chat in .slidewright/chat.json",
               json.load(io.open(os.path.join(vortrag, ".slidewright", "chat.json"), encoding="utf-8"))["chat"] == [runde])
        pruefe("keine Nebendatei liegen geblieben",
               not os.path.exists(os.path.join(vortrag, ".slidewright", "chat.json.neu")))
        # Alte werkstatt.json mit Chat: wird gelesen, solange es keine chat.json gibt
        os.remove(os.path.join(vortrag, ".slidewright", "chat.json"))
        alte = dict(runde, wunsch="alt")
        datei(os.path.join(vortrag, "werkstatt.json"),
              json.dumps({"unterlagen": [], "vorlagen": [], "chat": [alte]}))
        pruefe("alte werkstatt.json: Chat wird gelesen", U.einstellungen_lesen(vortrag)["chat"] == [alte])
        U.einstellungen_schreiben(vortrag, {"chat": [alte, runde]})
        pruefe("... der naechste Chat steht in chat.json und gilt",
               U.einstellungen_lesen(vortrag)["chat"] == [alte, runde]
               and os.path.isfile(os.path.join(vortrag, ".slidewright", "chat.json")))
        datei(os.path.join(vortrag, ".slidewright", "chat.json"), "{kaputt")
        pruefe("kaputte chat.json: zurueck auf werkstatt.json, kein Absturz",
               U.einstellungen_lesen(vortrag)["chat"] == [alte])
        os.remove(os.path.join(vortrag, "werkstatt.json"))
        pruefe("ohne werkstatt.json und mit kaputter chat.json: leer",
               U.einstellungen_lesen(vortrag)["chat"] == [])
        os.remove(os.path.join(vortrag, ".slidewright", "chat.json"))
        # In einen Ordner, der kein Vortrag ist, wird nicht geschrieben
        try:
            U.einstellungen_schreiben(stoff, {"chat": [runde]})
            pruefe("kein Chat in einem Ordner, der kein Vortrag ist", False)
        except Exception as e:
            pruefe("kein Chat in einem Ordner, der kein Vortrag ist",
                   "kein Vortrag" in str(e) and not os.path.exists(os.path.join(stoff, ".slidewright")))
        U.einstellungen_schreiben(vortrag, {"chat": []})

        print("")
        print("== Pfade")
        innen = os.path.join(wurzel, "meinvortrag", "folien.js")
        pruefe("Pfad unter der Wurzel wird relativ",
               U.kuerzen(innen, wurzel) == "meinvortrag/folien.js",
               U.kuerzen(innen, wurzel))
        pruefe("Pfad ausserhalb bleibt absolut",
               os.path.isabs(U.kuerzen(stoff, wurzel)), U.kuerzen(stoff, wurzel))
        pruefe("kuerzen und auffuellen sind umkehrbar",
               os.path.normpath(U.auffuellen(U.kuerzen(innen, wurzel), wurzel))
               == os.path.normpath(innen))

        print("")
        print("== Sammeln")
        dateien, abgeschnitten = U.dateien_sammeln(stoff)
        namen = sorted(os.path.basename(d) for d in dateien)
        pruefe("findet nur Text", namen == ["haupt.c", "skript.md"], namen)
        pruefe("uebergeht node_modules und .git", not abgeschnitten)
        eine, _ = U.dateien_sammeln(os.path.join(stoff, "skript.md"))
        pruefe("eine Datei ergibt eine Liste", len(eine) == 1, eine)
        keine, _ = U.dateien_sammeln(os.path.join(stoff, "bild.png"))
        pruefe("ein Bild ergibt nichts", keine == [], keine)
        weg, _ = U.dateien_sammeln(os.path.join(stoff, "gibtsnicht"))
        pruefe("fehlender Pfad wirft nicht", weg == [])

        print("")
        print("== Bestand")
        b = U.bestand({"unterlagen": [{"pfad": stoff, "aktiv": True}],
                       "vorlagen": [{"pfad": "meinvortrag"}]}, wurzel)
        u = b["unterlagen"][0]
        pruefe("zaehlt beide Dateien", u["dateien"] == 2, u)
        # "Hallo Welt mit Ümlaut." = 22 Zeichen, "int main(){}" = 12
        pruefe("zaehlt Zeichen, nicht Bytes", u["zeichen"] == 34, u["zeichen"])
        pruefe("Summe stimmt", b["summe"] == 34 and b["summe_aktiv"] == 34, b)
        pruefe("erkennt den Ordner als Ordner", u["art"] == "ordner", u["art"])
        pruefe("Vorlage mit folien.js gilt als da", b["vorlagen"][0]["da"] is True)

        b2 = U.bestand({"unterlagen": [{"pfad": stoff, "aktiv": False}]}, wurzel)
        pruefe("inaktive Unterlage zaehlt nicht zur aktiven Summe",
               b2["summe"] == 34 and b2["summe_aktiv"] == 0, b2)

        b3 = U.bestand({"unterlagen": [{"pfad": "gibtsnicht", "aktiv": True}]}, wurzel)
        pruefe("fehlende Unterlage wird gemeldet, nicht verschwiegen",
               b3["unterlagen"][0]["da"] is False and b3["summe"] == 0,
               b3["unterlagen"][0])

        print("")
        print("== Grossе Dateien")
        gross = os.path.join(arbeit, "gross")
        datei(os.path.join(gross, "riesig.txt"), "x" * (U.MAX_ZEICHEN_DATEI + 500))
        b4 = U.bestand({"unterlagen": [{"pfad": gross, "aktiv": True}]}, wurzel)
        g = b4["unterlagen"][0]
        pruefe("zu grosse Datei wird gedeckelt",
               g["zeichen"] == U.MAX_ZEICHEN_DATEI, g["zeichen"])
        pruefe("und als zu gross gemeldet", g["zu_gross"] == 1, g)

        viele = os.path.join(arbeit, "viele")
        for i in range(U.MAX_DATEIEN + 5):
            datei(os.path.join(viele, "d%03d.md" % i), "x")
        _, ab = U.dateien_sammeln(viele)
        pruefe("zu viele Dateien werden abgeschnitten und gemeldet", ab)
    finally:
        shutil.rmtree(arbeit, ignore_errors=True)

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler
                          else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
