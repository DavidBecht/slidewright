"""pruefe_protokoll.py -- protokoll.py und die Auswertung, ohne Dienst.

    python host/lokal/pruefe_protokoll.py

Was nie ins Protokoll darf (Pfade, Schluessel, Zitiertes, Freitext in
Kennungsfeldern), dass alte Tage verschwinden und sonst nichts, dass es nie
wirft und abgeschaltet nichts schreibt, und dass die Auswertung daraus
Fehler, Nutzung und nie gedrueckte Knoepfe macht.
"""

import datetime
import io
import json
import os
import shutil
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HIER)), "werkzeug"))
import protokoll as PR            # noqa: E402
import protokoll_auswerten as AW  # noqa: E402

FEHLER = []


def pruefe(name, ist, soll=True):
    if ist == soll:
        print("OK   " + name)
    else:
        print("FEHL %s: %r statt %r" % (name, ist, soll))
        FEHLER.append(name)


def zeilen(ordner, tag=None):
    pfad = os.path.join(ordner, "protokoll", (tag or datetime.date.today().isoformat()) + ".jsonl")
    if not os.path.isfile(pfad):
        return []
    return [json.loads(z) for z in io.open(pfad, encoding="utf-8")]


def main():
    tmp = tempfile.mkdtemp(prefix="sw-protokoll-")
    try:
        print("== entschaerfen")
        e = PR.entschaerfen
        pruefe("Windows-Pfad: bis zum Trenner weg", e(r"kann C:\Users\anna\Schule\geheim.md nicht lesen: x"),
               "kann <pfad>: x")
        pruefe("OneDrive-Pfad mit Leerzeichen (M3)",
               e(r"C:\Users\BED\OneDrive - HTL-Rankweil\Allgemein\Pruefung 3AHIF\angabe.docx"), "<pfad>")
        pruefe("relativer Pfad mit Backslash (M3)", e(r"skript\kapitel3.md fehlt"), "<pfad> fehlt")
        pruefe("APPDATA-Pfad (M3)", e(r"%APPDATA%\Slidewright\anthropic.schluessel"), "<pfad>")
        pruefe("fremde .html und .json sind Dateinamen (M3)", e("loesung.html und noten-3ahif.json"),
               "<datei> und <datei>")
        pruefe("Netzwerkpfad", e(r"\\server\share\x.txt, fehlt"), "<pfad>, fehlt")
        pruefe("Pfad mit Schraegstrichen", "<pfad>" in e("C:/Users/anna/a.md"), True)
        pruefe("Git-Bash-Pfad", "anna" in e("/c/Users/anna/x"), False)
        pruefe("relativer Pfad aus dem Projekt", e("skript/kapitel3.md fehlt"), "<pfad> fehlt")
        pruefe("Dateiname aus dem Projekt", e("loesung.pdf ist zu gross"), "<datei> ist zu gross")
        pruefe("... eigene Dateien bleiben lesbar", e("folien.js und eigen.css, werkstatt.py:12"),
               "folien.js und eigen.css, werkstatt.py:12")
        pruefe("... Zahlen mit Punkt auch", e("nach 0.5 s"), "nach 0.5 s")
        pruefe("Schluessel", e("sk-ant-api03-abcDEF_123-x ungueltig"), "<schluessel> ungueltig")
        pruefe("Token in einer Adresse", "geheim123" in e("/api/lage?vortrag=x&t=geheim123"), False)
        pruefe("lokale Adresse", e("http://127.0.0.1:5123/abc/projekt/index.html"), "<lokal>")
        pruefe("Mail", e("an anna.muster@schule.at"), "an <mail>")
        pruefe("Zitiertes (Folientext in einer Meldung)", e("Entfernt würde: „Geheime Pruefungsfrage“"),
               "Entfernt würde: „…“")
        pruefe("... auch in Anfuehrungszeichen", e('Text "Loesung: 42" nicht gefunden'), 'Text "…" nicht gefunden')
        pruefe("Steuerzeichen werden Leerzeichen", e("a\x00b" + chr(0x202E) + "c"), "a b c")
        pruefe("Laenge begrenzt", len(e("x" * 10000)), PR.TEXT_MAX)
        pruefe("kein Text: wird Text", e(12), "12")

        print("== bereinigt: nur bekannte Arten, nur kurze Kennungen")
        b = PR.bereinigt
        pruefe("unbekannte Art: nichts", b("geheim", {"a": 1}), None)
        pruefe("Zahlen, Wahrheitswerte bleiben", b("klick", {"n": 3, "ja": True, "x": 1.5}), {"n": 3, "ja": True, "x": 1.5})
        pruefe("Kennung bleibt, klein", b("klick", {"ziel": "B-Chat"}), {"ziel": "b-chat"})
        pruefe("Freitext in einem Kennungsfeld: faellt weg",
               b("klick", {"ziel": "Die Loesung ist 42"}), {})
        pruefe("Folientext als Kennung getarnt? Leerzeichen und Umlaute fallen weg",
               b("karte", {"aenderung": "prüfungsfrage nr 3"}), {})
        pruefe("Freitext nur, wo erlaubt - dort entschaerft",
               b("ui_fehler", {"nachricht": r"x in C:\a\b.js"}), {"nachricht": "x in <pfad>"})
        pruefe("Feldnamen: zeit/art/lauf und Unsinn werden nicht genommen",
               b("klick", {"zeit": 1, "art": 2, "lauf": 3, "Gross": 4, "a b": 5, "gut": 6}), {"gut": 6})
        pruefe("Objekte fallen weg", b("klick", {"o": {"text": "geheim"}}), {})
        pruefe("Listen: nur Kennungen und Zahlen, hoechstens 20",
               b("klick", {"l": ["a", "b c", 3] + ["x"] * 30}), {"l": ["a", 3] + ["x"] * 17})
        pruefe("NaN und Riesenzahlen fallen weg", b("klick", {"a": float("nan"), "b": 1e20}), {})

        print("== schreiben, abschalten, nie werfen")
        PR.einrichten(tmp, True)
        pruefe("ein Ereignis wird geschrieben", PR.ereignis("start", version="0.7.0"), True)
        z = zeilen(tmp)
        pruefe("... mit Zeit, Art, Lauf", sorted(z[0]), ["art", "lauf", "version", "zeit"])
        pruefe("eine unbekannte Art: nicht geschrieben", PR.ereignis("folientext", text="x"), False)
        PR.anschalten(False)
        pruefe("abgeschaltet: nichts", PR.ereignis("start"), False)
        pruefe("... und nichts dazu", len(zeilen(tmp)), 1)
        PR.anschalten(True)
        pruefe("aus der Oberflaeche: nur ihre Arten",
               PR.aus_oberflaeche([{"art": "klick", "ziel": "b-chat"}, {"art": "runde", "ok": True},
                                   {"art": "start"}, "kaputt", {"ziel": "x"}]), 1)
        pruefe("... nichts, wenn keine Liste", PR.aus_oberflaeche({"art": "klick"}), 0)
        pruefe("... hoechstens 200 auf einmal", PR.aus_oberflaeche([{"art": "taste", "taste": "f5"}] * 300), 200)
        try:
            raise ValueError(r"kaputt in C:\Users\anna\x.md")
        except ValueError as fehler:
            PR.ausnahme("probe", fehler)
        a = [x for x in zeilen(tmp) if x["art"] == "ausnahme"][0]
        pruefe("Ausnahme: Typ, Meldung ohne Pfad, Stapel nur Dateiname",
               (a["typ"], a["nachricht"], a["stapel"].startswith("pruefe_protokoll.py:")),
               ("valueerror", "kaputt in <pfad>", True))
        gesperrt = os.path.join(tmp, "datei")
        io.open(gesperrt, "w").write("x")
        PR.einrichten(gesperrt, True)                     # protokoll/ unter einer Datei: geht nicht
        pruefe("ein Ordner, der nicht geht: kein Wurf, nur False", PR.ereignis("start"), False)
        PR.einrichten(tmp, True)
        PR.TAG_MAX, alt_max = 10, PR.TAG_MAX
        PR._voll.clear()
        PR.ereignis("start")
        PR.ereignis("start")
        PR.TAG_MAX = alt_max
        pruefe("ein voller Tag: ein Vermerk, dann nichts mehr",
               [x.get("grund") for x in zeilen(tmp)][-1:], ["Protokoll fuer heute voll"])

        print("== 30 Tage, und nur die eigenen Dateien")
        ordner = os.path.join(tmp, "protokoll")
        heute = datetime.date(2026, 11, 28)
        for tage in (0, 29, 30, 31, 400):
            io.open(os.path.join(ordner, (heute - datetime.timedelta(days=tage)).isoformat() + ".jsonl"), "w").write("")
        for fremd in ("notiz.txt", "2026-01-01.jsonl.bak", "2026-13-45.jsonl"):
            io.open(os.path.join(ordner, fremd), "w").write("")
        pruefe("drei alte Tage geloescht", PR.aufraeumen(heute), 3)
        bleibt = sorted(os.listdir(ordner))
        pruefe("heute und vor 29 Tagen bleiben",
               all((heute - datetime.timedelta(days=t)).isoformat() + ".jsonl" in bleibt for t in (0, 29)), True)
        pruefe("vor 30 Tagen ist weg", "2026-10-29.jsonl" in bleibt, False)
        pruefe("fremde Dateien bleiben", all(f in bleibt for f in ("notiz.txt", "2026-01-01.jsonl.bak",
                                                                    "2026-13-45.jsonl")), True)

        print("== Auswertung")
        leer = tempfile.mkdtemp(prefix="sw-auswertung-")
        PR.einrichten(leer, True)
        PR.ereignis("start", version="0.7.0")
        for ok, art in ((True, None), (True, None), (False, "limit")):
            PR.ereignis("runde", weg="abo", ok=ok, fehlerart=art, dauer=10, token_ein=1000, token_aus=100,
                        fehler=None if ok else "Wochenlimit erreicht")
        PR.aus_oberflaeche([{"art": "klick", "ziel": "b-chat"}, {"art": "klick", "ziel": "b-chat"},
                            {"art": "karte", "ergebnis": "vorschlag"}, {"art": "karte", "ergebnis": "uebernommen",
                                                                        "aenderung": "aendern"},
                            {"art": "ui_fehler", "nachricht": "x is undefined", "datei": "werkstatt.js", "zeile": 3}])
        ereignisse, kaputt = AW.lesen(os.path.join(leer, "protokoll"), 30)
        erg = AW.auswerten(ereignisse)
        pruefe("Sitzungen", erg["sitzungen"], 1)
        pruefe("Runden: 3, davon ok 2, Fehlerart limit",
               (erg["runden"]["abo"]["anzahl"], erg["runden"]["abo"]["ok"], erg["runden"]["abo"]["fehlerarten"]),
               (3, 2, {"limit": 1}))
        pruefe("Fehler: die Runde und der Fehler der Oberflaeche",
               sorted(f["art"] for f in erg["fehler"]), ["runde", "ui_fehler"])
        pruefe("Klicks gezaehlt", erg["klicks"][0], ("b-chat", 2))
        pruefe("nie gedrueckt: Knoepfe aus index.html, b-chat nicht dabei",
               "b-chat" not in erg["knoepfe_nie"] and "b-einstellungen-speichern" in erg["knoepfe_nie"], True)
        pruefe("Karten", erg["karten"], {"vorschlag": 1, "uebernommen": 1})
        io.open(os.path.join(leer, "protokoll", datetime.date.today().isoformat() + ".jsonl"), "a").write("kaputt\n")
        pruefe("eine kaputte Zeile wird gezaehlt, nicht geworfen", AW.lesen(os.path.join(leer, "protokoll"), 30)[1], 1)
        shutil.rmtree(leer)
    finally:
        shutil.rmtree(tmp)
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not FEHLER else "%d FEHL" % len(FEHLER)))
    return 1 if FEHLER else 0


if __name__ == "__main__":
    sys.exit(main())
