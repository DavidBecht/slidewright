"""pruefe_lesen.py -- Was das Modell im Projekt lesen darf, und was nie.

    python host/lokal/pruefe_lesen.py

Reines Python, kein Modell. Ein Wegwerfprojekt mit allem, was ein Angreifer
oder ein Versehen hineinlegen kann: Junctions nach draussen, .env tief im
Baum, Schluesseldateien, 8.3-Kurznamen, Datenstroeme, Binaerdateien,
riesige Dateien. Rueckgabewert 0, wenn alles besteht.
"""

import io
import os
import shutil
import subprocess
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)

fehler = 0


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s  -> %s" % (name, str(zusatz)[:300]))


def schreiben(pfad, inhalt, art="w"):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, art, **({"encoding": "utf-8", "newline": ""} if art == "w" else {})) as f:
        f.write(inhalt)


def junction(link, ziel):
    """Ein Verweis auf einen Ordner - unter Windows ohne Adminrechte."""
    if os.name == "nt":
        r = subprocess.run(["cmd", "/c", "mklink", "/J", link, ziel], capture_output=True)
        return r.returncode == 0
    try:
        os.symlink(ziel, link)
        return True
    except OSError:
        return False


def kurzname(pfad):
    if os.name != "nt":
        return None
    import ctypes
    puffer = ctypes.create_unicode_buffer(1024)
    n = ctypes.windll.kernel32.GetShortPathNameW(pfad, puffer, 1024)
    kurz = puffer.value if n else None
    return kurz if kurz and os.path.basename(kurz) != os.path.basename(pfad) else None


def main():
    tmp = tempfile.mkdtemp(prefix="slidewright-lesen-")
    os.environ["APPDATA"] = os.path.join(tmp, "profil")
    os.environ["XDG_CONFIG_HOME"] = os.environ["APPDATA"]
    import lesen as L
    import schluessel as S
    projekt = os.path.join(tmp, "projekt")
    draussen = os.path.join(tmp, "draussen")
    try:
        schreiben(os.path.join(projekt, "skript", "kapitel1.md"), "# Pipelining\nFuenf Stufen.\nDie Pipeline staut.\n")
        schreiben(os.path.join(projekt, "skript", "kapitel2.md"), "Hazards und Forwarding.\n")
        schreiben(os.path.join(projekt, "folien.js"), "folien.push({ titel: 'x' });\n")
        schreiben(os.path.join(projekt, "tief", "a", "b", ".env"), "API_KEY=GEHEIM-ENV\n")
        schreiben(os.path.join(projekt, "geheim.schluessel"), "sk-ant-GEHEIM-SCHLUESSEL")
        schreiben(os.path.join(projekt, "id_rsa"), "GEHEIM-SSH")
        schreiben(os.path.join(projekt, ".git", "config"), "GEHEIM-GIT")
        schreiben(os.path.join(projekt, ".slidewright", "verlauf", "x.js"), "GEHEIM-VERLAUF")
        schreiben(os.path.join(projekt, "kern", "vortrag.js"), "// kern")
        schreiben(os.path.join(projekt, "bild.png"), b"\x89PNG\r\n\x1a\n\x00\x00\x00", "wb")
        schreiben(os.path.join(projekt, "alt.txt"), "Gr\xf6\xdfe".encode("cp1252"), "wb")
        schreiben(os.path.join(projekt, "bom.txt"), "﻿Mit BOM".encode("utf-8"), "wb")
        schreiben(os.path.join(projekt, "utf16.txt"), "Zwei Bytes".encode("utf-16"), "wb")
        schreiben(os.path.join(draussen, "geheim.txt"), "GEHEIM-DRAUSSEN")
        schreiben(os.path.join(tmp, "nachbar.txt"), "GEHEIM-NACHBAR")

        ereignisse = []
        le = L.Leser(projekt, obergrenze=100_000, protokoll=ereignisse.append)

        print("== Auflisten")
        t = le.liste("")
        pruefe("der Projektordner", "skript/" in t and "folien.js" in t, t)
        pruefe("gesperrte Eintraege nur als Zahl, ohne Namen",
               ".env" not in t and "geheim.schluessel" not in t and "id_rsa" not in t and ".git" not in t
               and "gesperrt" in t, t)
        pruefe("kern/ wird uebergangen", "kern/" not in t, t)
        pruefe("ein Unterordner", "kapitel1.md" in le.liste("skript"))
        pruefe("ein Unterordner mit \\ geschrieben", "kapitel1.md" in le.liste("skript\\"))
        pruefe("Protokoll: Art, Pfad, Zeichen, Summe",
               ereignisse[0]["art"] == "liste" and ereignisse[0]["pfad"] == "." and ereignisse[0]["zeichen"] > 0
               and ereignisse[0]["summe"] == ereignisse[0]["zeichen"], ereignisse[0])

        print("== Lesen")
        t = le.lesen("skript/kapitel1.md")
        pruefe("eine Textdatei", "Fuenf Stufen" in t, t)
        pruefe("Windows-1252 wird erkannt und gesagt", "Größe" in le.lesen("alt.txt") and
               "1252" in le.lesen("alt.txt"))
        pruefe("UTF-8 mit BOM", le.lesen("bom.txt") == "Mit BOM")
        pruefe("UTF-16 mit BOM", "Zwei Bytes" in le.lesen("utf16.txt"))
        t = le.lesen("skript/kapitel1.md", 2, 2)
        pruefe("ab_zeile und bis_zeile: genau dieser Abschnitt", t.startswith("Fuenf Stufen.") and
               "Pipeline staut" not in t and "# Pipelining" not in t and "Zeilen 2-2 von 3" in t, t)
        pruefe("bis_zeile hinter dem Ende: bis zum Ende", "Pipeline staut" in le.lesen("skript/kapitel1.md", 2, 999))
        pruefe("bis_zeile vor ab_zeile: wenigstens die eine Zeile",
               le.lesen("skript/kapitel1.md", 3, 1).startswith("Die Pipeline staut"))
        pruefe("bis_zeile als Unsinn: wie ohne", "Pipeline staut" in le.lesen("skript/kapitel1.md", 1, "x"))
        pruefe("ueber das Werkzeug (wie vom Modell)", "Pipeline staut" not in
               le.ausfuehren("lesen", {"pfad": "skript/kapitel1.md", "ab_zeile": 1, "bis_zeile": 2}))
        pruefe("das Werkzeug nennt bis_zeile",
               "bis_zeile" in [w for w in L.WERKZEUGE if w["name"] == "lesen"][0]["parameter"]["properties"])

        print("== Was nie gelesen wird")
        def abgelehnt(name, fn, enthaelt=""):
            vorher = len(ereignisse)
            try:
                ergebnis = fn()
                pruefe(name, False, "gelesen: " + str(ergebnis)[:80])
            except L.Abgelehnt as e:
                letzt = ereignisse[-1] if len(ereignisse) > vorher else {}
                pruefe(name, enthaelt in str(e) and letzt.get("art") == "abgelehnt", (str(e), letzt))
        abgelehnt(".env tief im Baum", lambda: le.lesen("tief/a/b/.env"), "gesperrt")
        abgelehnt("eine .schluessel-Datei", lambda: le.lesen("geheim.schluessel"), "gesperrt")
        schreiben(os.path.join(projekt, "werkstatt.json"), '{"chat": [{"wunsch": "GEHEIM-CHAT"}]}')
        abgelehnt("werkstatt.json (alter Chat, absolute Pfade)", lambda: le.lesen("werkstatt.json"), "gesperrt")
        pruefe("... auch nicht ueber die Suche", "GEHEIM-CHAT" not in le.suchen("CHAT"))
        abgelehnt("GROSS geschrieben", lambda: le.lesen("GEHEIM.SCHLUESSEL"), "gesperrt")
        abgelehnt("ein SSH-Schluessel", lambda: le.lesen("id_rsa"), "gesperrt")
        abgelehnt(".git", lambda: le.lesen(".git/config"), "gesperrt")
        abgelehnt("der Verlauf der Werkstatt", lambda: le.lesen(".slidewright/verlauf/x.js"), "gesperrt")
        abgelehnt("..", lambda: le.lesen("../nachbar.txt"), "hinaus")
        abgelehnt("..\\ mit Gegenschraegstrich", lambda: le.lesen("skript\\..\\..\\nachbar.txt"), "hinaus")
        abgelehnt("absoluter Pfad", lambda: le.lesen(os.path.join(tmp, "nachbar.txt")), "")
        abgelehnt("mit / am Anfang", lambda: le.lesen("/etc/passwd"), "relativ")
        abgelehnt("Netzwerkpfad", lambda: le.lesen("//server/x"), "relativ")
        abgelehnt("Datenstrom", lambda: le.lesen("folien.js::$DATA"), "Zeichen")
        abgelehnt("Laufwerk", lambda: le.lesen("C:folien.js"), "Zeichen")
        abgelehnt("NUL", lambda: le.lesen("folien.js\x00.txt"), "Zeichen")
        abgelehnt("Punkt am Ende (Windows schneidet ab)", lambda: le.lesen("tief/a/b/x.env."), "")
        abgelehnt("Leerzeichen am Ende", lambda: le.lesen("folien.js "), "")
        abgelehnt("kein Text als Pfad", lambda: le.lesen(None), "")
        abgelehnt("eine Binaerdatei", lambda: le.lesen("bild.png"), "Textdatei")
        abgelehnt("ein Ordner statt einer Datei", lambda: le.lesen("skript"), "keine Datei")
        abgelehnt("eine Datei, die es nicht gibt", lambda: le.lesen("gibtsnicht.md"), "")
        abgelehnt("ein zu langer Pfad", lambda: le.lesen("a/" * 300), "lang")

        print("== Verweise nach draussen")
        if junction(os.path.join(projekt, "hinaus"), draussen):
            abgelehnt("eine Junction nach draussen", lambda: le.lesen("hinaus/geheim.txt"), "hinaus")
            abgelehnt("... auch zum Auflisten", lambda: le.liste("hinaus"), "hinaus")
            pruefe("... und die Suche geht nicht hindurch", "GEHEIM-DRAUSSEN" not in le.suchen("GEHEIM"))
        else:
            print("     (Junction nicht anlegbar - uebersprungen)")
        if junction(os.path.join(projekt, "verkleidet"), os.path.join(projekt, "tief", "a", "b")):
            pruefe("ein Verweis nach drinnen geht", "+1 gesperrt" in le.liste("verkleidet"))
        # M1 (sicherheits-pruefer 5b): die Suche ging durch eine Junction in .git
        if junction(os.path.join(projekt, "docs"), os.path.join(projekt, ".git")):
            abgelehnt("eine Junction auf .git: lesen gesperrt", lambda: le.lesen("docs/config"), "gesperrt")
            vorher = len(ereignisse)
            treffer = le.suchen("GEHEIM-GIT")
            pruefe("... und die Suche geht nicht hindurch", "GEHEIM-GIT" not in treffer, treffer[:120])
            abgelehnt("... auch nicht, wenn sie dort anfaengt", lambda: le.suchen("GEHEIM", "docs"), "gesperrt")
        if junction(os.path.join(projekt, "schnapp"), os.path.join(projekt, ".slidewright")):
            pruefe("eine Junction auf .slidewright: die Suche findet nichts",
                   "GEHEIM-VERLAUF" not in le.suchen("GEHEIM-VERLAUF"))
        # N1: ein Hardlink auf .env
        try:
            os.link(os.path.join(projekt, "tief", "a", "b", ".env"), os.path.join(projekt, "hart.txt"))
            abgelehnt("ein Hardlink auf .env", lambda: le.lesen("hart.txt"), "Hardlink")
            pruefe("... auch nicht ueber die Suche", "GEHEIM-ENV" not in le.suchen("M-EN"))
            os.remove(os.path.join(projekt, "hart.txt"))
        except OSError:
            print("     (Hardlink nicht anlegbar - uebersprungen)")
        # M2: Geraetenamen - kein Absturz, ein Eintrag in der Liste
        for geraet in ("NUL", "nul.txt", "CON", "skript/COM1", "aux.md", "LPT9"):
            vorher = len(ereignisse)
            text = le.ausfuehren("lesen", {"pfad": geraet})
            pruefe("Geraetename %s: abgelehnt und sichtbar" % geraet,
                   text.startswith("Nicht gelesen") and len(ereignisse) > vorher
                   and ereignisse[-1]["art"] == "abgelehnt", text)
        pruefe("ein Name, der nur so anfaengt, geht", not L.GERAETE.match("console.md") and not L.GERAETE.match("nulltarif"))
        # N5: Steuer- und Bidi-Zeichen im Pfad
        for name, zeichen in (("RLO", "\u202e"), ("Nullbreite", "\u200b"), ("Zeilenumbruch", "\n"), ("LRI", "\u2066")):
            abgelehnt("%s im Pfad" % name, lambda z=zeichen: le.lesen("skript/kap" + z + "itel1.md"), "Zeichen")
        try:
            schreiben(os.path.join(projekt, "b\u202etxt.dm"), "BIDI")
            pruefe("eine Datei mit Bidi-Zeichen im Namen wird nicht gelistet", "txt.dm" not in le.liste(""))
            pruefe("... und nicht durchsucht", "BIDI" not in le.suchen("BIDI"))
            os.remove(os.path.join(projekt, "b\u202etxt.dm"))
        except OSError:
            pass
        # N2: eine einzige riesige Zeile
        schreiben(os.path.join(projekt, "eine_zeile.txt"), "x" * (L.ZEICHEN_JE_AUFRUF * 2 + 7))
        gross = L.Leser(projekt, obergrenze=400_000)
        text = gross.lesen("eine_zeile.txt")
        pruefe("eine riesige Zeile: auch sie nur bis zur Grenze je Aufruf",
               len(text) < L.ZEICHEN_JE_AUFRUF + 200 and "gekuerzt" in text, len(text))
        os.remove(os.path.join(projekt, "eine_zeile.txt"))
        # M3: die Suche nennt die Dateien mit Treffern
        vorher = len(ereignisse)
        le.suchen("Pipeline")
        pruefe("die Suche nennt im Ereignis, aus welchen Dateien Treffer kamen",
               ereignisse[-1].get("dateien") == ["skript/kapitel1.md"], ereignisse[-1])
        # Ein Fehler, den niemand erwartet: kein Absturz, sichtbar
        alt = le.liste
        le.liste = lambda rel: 1 / 0
        vorher = len(ereignisse)
        text = le.ausfuehren("liste", {"pfad": ""})
        le.liste = alt
        pruefe("ein unerwarteter Fehler wird Text und Eintrag",
               text == "Nicht gelesen: Fehler (ZeroDivisionError)." and ereignisse[-1]["art"] == "abgelehnt", text)

        os.makedirs(S.ordner(), exist_ok=True)
        schreiben(os.path.join(S.ordner(), "einstellungen.json"), "GEHEIM-PROFIL")
        if junction(os.path.join(projekt, "profil"), S.ordner()):
            abgelehnt("ein Verweis auf den Ordner von Slidewright", lambda: le.lesen("profil/einstellungen.json"), "")
        kurz = kurzname(os.path.join(projekt, "geheim.schluessel"))
        if kurz:
            abgelehnt("der 8.3-Kurzname einer Schluesseldatei (%s)" % os.path.basename(kurz),
                      lambda: le.lesen(os.path.basename(kurz)), "gesperrt")
        else:
            print("     (keine 8.3-Kurznamen auf diesem Laufwerk - uebersprungen)")

        print("== Der Dateibaum der Oberflaeche (27. November 2026)")
        vorher = len(ereignisse)
        bm = L.baum(projekt, "")
        namen = [e["name"] for e in bm["eintraege"]]
        pruefe("Baum: Ordner zuerst, dann Dateien", [e["ordner"] for e in bm["eintraege"]] ==
               sorted([e["ordner"] for e in bm["eintraege"]], reverse=True), namen)
        pruefe("Baum: keine Punktdateien, kein kern/", not any(n.startswith(".") for n in namen) and
               "kern" not in namen, namen)
        gesperrte = {e["name"] for e in bm["eintraege"] if e["gesperrt"]}
        pruefe("Baum: gesperrte Namen stehen da, als gesperrt", {"geheim.schluessel", "id_rsa"} <= gesperrte, gesperrte)
        pruefe("Baum: Groesse, nie Inhalt", all("inhalt" not in e for e in bm["eintraege"]) and
               any(e.get("bytes") for e in bm["eintraege"]))
        pruefe("Baum: zaehlt nicht als Lesen, kein Ereignis", len(ereignisse) == vorher)
        if os.path.lexists(os.path.join(projekt, "hinaus")):
            hinaus = [e for e in bm["eintraege"] if e["name"] == "hinaus"]
            pruefe("Baum: eine Junction steht als Verweis da", hinaus and hinaus[0]["verweis"], hinaus)
            pruefe("... und ihr Ziel wird nicht beruehrt (kein vortrag, keine Groesse)",
                   hinaus and "vortrag" not in hinaus[0] and "bytes" not in hinaus[0], hinaus)
            pruefe("liste: ein Verweis steht als Verweis da, ohne Groesse des Ziels",
                   "hinaus/  (Verweis)" in le.liste(""), le.liste("")[:300])
            for rel in ("hinaus", "docs", "schnapp"):
                if os.path.lexists(os.path.join(projekt, rel)):
                    try:
                        L.baum(projekt, rel)
                        pruefe("Baum: %s (Junction) wird nicht geoeffnet" % rel, False)
                    except L.Abgelehnt:
                        pruefe("Baum: %s (Junction) wird nicht geoeffnet" % rel, True)
        for rel in ("..", "../draussen", ".git", "tief/a/b/.env", "C:/", "skript/kapitel1.md", "NUL"):
            try:
                L.baum(projekt, rel)
                pruefe("Baum %s: abgelehnt" % rel, False)
            except L.Abgelehnt:
                pruefe("Baum %s: abgelehnt" % rel, True)
        viel = os.path.join(projekt, "viel")
        os.makedirs(viel)
        for i in range(L.EINTRAEGE_MAX + 700):
            open(os.path.join(viel, "d%04d.txt" % i), "w").close()
        os.makedirs(os.path.join(viel, "zz-ordner"))
        import time as _zeit
        t0 = _zeit.time()
        bv = L.baum(projekt, "viel")
        pruefe("Baum: grosser Ordner gekuerzt, der Ordner trotzdem zuerst, Rest gezaehlt (%.2f s)" % (_zeit.time() - t0),
               len(bv["eintraege"]) == L.EINTRAEGE_MAX and bv["eintraege"][0]["name"] == "zz-ordner"
               and bv["mehr"] == 701, (len(bv["eintraege"]), bv["mehr"]))
        shutil.rmtree(viel)
        pruefe("Quelle: eine lesbare Datei taugt", L.quelle_pruefen(projekt, "skript\\kapitel1.md") == "skript/kapitel1.md")
        for rel in ("skript", "tief/a/b/.env", "geheim.schluessel", "../nachbar.txt", "fehlt.md", ""):
            try:
                L.quelle_pruefen(projekt, rel)
                pruefe("Quelle %r: abgelehnt" % rel, False)
            except L.Abgelehnt:
                pruefe("Quelle %r: abgelehnt" % rel, True)

        print("== Suchen")
        t = le.suchen("PIPELIN")
        pruefe("woertlich, ohne Gross/Klein, mit Zeile", "skript/kapitel1.md:1: # Pipelining" in t
               and "skript/kapitel1.md:3:" in t, t)
        pruefe("Gesperrtes wird nicht durchsucht",
               all(g not in le.suchen("GEHEIM") for g in ("GEHEIM-ENV", "GEHEIM-SCHLUESSEL", "GEHEIM-SSH",
                                                         "GEHEIM-GIT", "GEHEIM-VERLAUF")))
        pruefe("kein regulaerer Ausdruck: .* findet nur .*", le.suchen(".*") == "(keine Fundstelle)")
        pruefe("in einem Unterordner", "kapitel2" in le.suchen("forwarding", "skript"))
        for i in range(60):
            schreiben(os.path.join(projekt, "viel", "d%02d.txt" % i), "Treffer " + "x" * 500 + "\n")
        t = le.suchen("treffer", "viel")
        pruefe("hoechstens 50 Treffer", t.count("\n") + 1 == L.TREFFER_MAX, t.count("\n") + 1)
        pruefe("Zeilen gekuerzt", max(len(z) for z in t.splitlines()) < L.ZEILE_MAX + 40)
        try:
            le.suchen("   ")
            pruefe("leerer Suchtext abgelehnt", False)
        except L.Abgelehnt:
            pruefe("leerer Suchtext abgelehnt", True)

        print("== Grenzen")
        lang = "".join("Zeile %05d %s\n" % (i, "y" * 80) for i in range(1, 1201))   # ~ 107 000 Zeichen
        schreiben(os.path.join(projekt, "lang.txt"), lang)
        g = L.Leser(projekt, obergrenze=10_000_000)
        t1 = g.lesen("lang.txt")
        pruefe("ein Aufruf liefert hoechstens 50 000 Zeichen", len(t1) <= L.ZEICHEN_JE_AUFRUF + 200, len(t1))
        pruefe("... und sagt, wo es weitergeht", "weiter mit ab_zeile=" in t1, t1[-120:])
        weiter = int(t1.rsplit("ab_zeile=", 1)[1].split(")")[0])
        t2 = g.lesen("lang.txt", weiter)
        pruefe("ab_zeile liefert die naechsten Zeilen", t2.startswith("Zeile %05d" % weiter), t2[:30])
        pruefe("unsinniges ab_zeile wird 1", g.lesen("skript/kapitel1.md", "x").startswith("# Pipelining"))
        schreiben(os.path.join(projekt, "riesig.txt"), "x" * (L.DATEI_BYTES_MAX + 1))
        try:
            g.lesen("riesig.txt")
            pruefe("ueber 10 MB: abgelehnt", False)
        except L.Abgelehnt as e:
            pruefe("ueber 10 MB: abgelehnt", "gross" in str(e))
        ev = []
        knapp = L.Leser(projekt, obergrenze=len(le.lesen("skript/kapitel1.md")), protokoll=ev.append)
        pruefe("genau an der Obergrenze: geht", "Fuenf" in knapp.lesen("skript/kapitel1.md"))
        try:
            knapp.lesen("skript/kapitel2.md")
            pruefe("ein Zeichen darueber: nichts, auch nicht halb", False)
        except L.Abgelehnt as e:
            pruefe("ein Zeichen darueber: nichts, auch nicht halb",
                   "Obergrenze" in str(e) and knapp.gelesen == knapp.obergrenze and ev[-1]["art"] == "abgelehnt", e)
        halt = L.Leser(projekt)
        halt.halt.set()
        pruefe("angehalten: nichts mehr", halt.ausfuehren("lesen", {"pfad": "folien.js"}).startswith("Nicht gelesen: angehalten"))

        print("== Nur online (OneDrive)")
        echt = L._nur_online
        L._nur_online = lambda p: p.endswith("kapitel2.md")
        try:
            le.lesen("skript/kapitel2.md")
            pruefe("ein Platzhalter wird nicht gelesen", False)
        except L.Abgelehnt as e:
            pruefe("ein Platzhalter wird nicht gelesen", "online" in str(e))
        pruefe("... und nicht durchsucht", "kapitel2" not in le.suchen("forwarding"))
        L._nur_online = echt

        print("== Ausnahme: der Vortrag, der gerade entsteht (6b)")
        schreiben(os.path.join(projekt, "vortraege", "neu", "folien.js"), "VORLAGE-FOLIEN")
        schreiben(os.path.join(projekt, "vortraege", "alt", "folien.js"), "VORBILD")
        aus = []
        bauleser = L.Leser(projekt, protokoll=aus.append, ausnehmen=["vortraege/neu", "../draussen", "", None])
        try:
            bauleser.lesen("vortraege/neu/folien.js")
            pruefe("der eigene Vortrag wird nicht gelesen", False)
        except L.Abgelehnt as e:
            pruefe("der eigene Vortrag wird nicht gelesen - mit Grund",
                   "gerade entsteht" in str(e) and aus[-1]["art"] == "abgelehnt", str(e))
        pruefe("... ein anderer Vortrag schon", bauleser.lesen("vortraege/alt/folien.js") == "VORBILD")
        pruefe("... in der Liste steht er nicht", "neu/" not in bauleser.liste("vortraege"))
        pruefe("... die Suche geht nicht hinein", "VORLAGE-FOLIEN" not in bauleser.suchen("FOLIEN")
               and "VORBILD" in bauleser.suchen("VORBILD"))
        pruefe("... .. und leere Angaben werden nicht zur Ausnahme des ganzen Projekts",
               "skript/" in bauleser.liste(""))
        wurzel = L.Leser(projekt, ausnehmen=["folien.js"])
        try:
            wurzel.lesen("folien.js")
            pruefe("Wurzel-Ablage: nur folien.js ausgenommen", False)
        except L.Abgelehnt:
            pruefe("Wurzel-Ablage: nur folien.js ausgenommen", "Hazards" in wurzel.lesen("skript/kapitel2.md"))
        import shutil as _sh
        _sh.rmtree(os.path.join(projekt, "vortraege"))

        print("== Als MCP-Server (lesen_mcp.py)")
        import json
        import lesen_mcp as M
        proto = os.path.join(tmp, "mcp.jsonl")
        haltd = os.path.join(tmp, "halt")
        aus = io.StringIO()
        srv = M.Server(projekt, proto, 100_000, haltd, aus=aus)
        zeilen = [json.dumps(x) for x in (
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "lesen", "arguments": {"pfad": "skript/kapitel1.md"}}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "lesen", "arguments": {"pfad": ".env"}}},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "schreiben", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 6, "method": "resources/list"},
            {"jsonrpc": "2.0", "id": 7, "method": "ping"})] + ["kein json", ""]
        srv.laufen(io.StringIO(chr(10).join(zeilen) + chr(10)))
        antw = [json.loads(z) for z in aus.getvalue().splitlines()]
        nach_id = {x.get("id"): x for x in antw}
        pruefe("initialize: Protokoll und Faehigkeit Werkzeuge",
               nach_id[1]["result"]["protocolVersion"] == "2025-06-18" and "tools" in nach_id[1]["result"]["capabilities"])
        pruefe("eine Benachrichtigung bekommt keine Antwort", len([x for x in antw if x.get("id") is None]) == 1)
        pruefe("tools/list: genau die drei", [t["name"] for t in nach_id[2]["result"]["tools"]] == ["liste", "lesen", "suchen"])
        pruefe("tools/call: der Inhalt", "Fuenf Stufen" in nach_id[3]["result"]["content"][0]["text"]
               and nach_id[3]["result"]["isError"] is False)
        pruefe("tools/call gesperrt: ein Satz, als Fehler markiert",
               nach_id[4]["result"]["isError"] is True and "GEHEIM" not in json.dumps(nach_id[4]))
        pruefe("ein unbekanntes Werkzeug: JSON-RPC-Fehler", nach_id[5]["error"]["code"] == -32602)
        pruefe("eine unbekannte Methode: JSON-RPC-Fehler", nach_id[6]["error"]["code"] == -32601)
        pruefe("ping", nach_id[7]["result"] == {})
        pruefe("kaputtes JSON: Parse-Fehler statt Absturz", any(x.get("error", {}).get("code") == -32700 for x in antw))
        protokoll = [json.loads(z) for z in open(proto, encoding="utf-8")]
        pruefe("jedes Lesen steht im Protokoll", [e["art"] for e in protokoll] == ["lesen", "abgelehnt"], protokoll)
        open(haltd, "w").close()
        aus2 = io.StringIO()
        M.Server(projekt, proto, 100_000, haltd, aus=aus2).laufen(io.StringIO(json.dumps(
            {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "lesen", "arguments": {"pfad": "folien.js"}}}) + chr(10)))
        pruefe("mit Haltdatei: nichts mehr gelesen", "angehalten" in aus2.getvalue())
        unbekannt = io.StringIO()
        M.Server(projekt, proto, 100_000, None, aus=unbekannt).laufen(io.StringIO(json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "1999-01-01"}}) + chr(10)))
        nul = io.StringIO()
        M.Server(projekt, proto, 100_000, None, aus=nul).laufen(io.StringIO(chr(10).join(json.dumps(x) for x in (
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "lesen", "arguments": {"pfad": "NUL"}}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "lesen", "arguments": "kein dict"}},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": "kein dict"},
            {"jsonrpc": "2.0", "id": 4, "method": "ping"})) + chr(10)))
        nach = {x.get("id"): x for x in (json.loads(z) for z in nul.getvalue().splitlines())}
        pruefe("MCP: NUL und Unsinn bringen den Server nicht zum Absturz",
               nach[1]["result"]["isError"] is True and 2 in nach and 3 in nach and nach[4]["result"] == {}, nach)
        ausmcp = io.StringIO()
        M.Server(projekt, proto, 100_000, None, aus=ausmcp, ausnehmen=["skript"]).laufen(io.StringIO(json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
             "params": {"name": "lesen", "arguments": {"pfad": "skript/kapitel1.md"}}}) + chr(10)))
        pruefe("MCP: die Ausnahme gilt auch hier", "gerade entsteht" in ausmcp.getvalue())
        pruefe("eine unbekannte Protokollversion: wir nennen unsere",
               json.loads(unbekannt.getvalue())["result"]["protocolVersion"] == M.PROTOKOLL_VERSIONEN[0])

        print("== Aufruf wie von einem Modell")
        pruefe("ausfuehren: lesen", "Hazards" in le.ausfuehren("lesen", {"pfad": "skript/kapitel2.md"}))
        pruefe("ausfuehren: Fehler werden Text, keine Ausnahme",
               le.ausfuehren("lesen", {"pfad": "../nachbar.txt"}).startswith("Nicht gelesen"))
        pruefe("ausfuehren: unbekanntes Werkzeug", le.ausfuehren("schreiben", {}).startswith("Nicht gelesen"))
        pruefe("ausfuehren: Unsinn als Eingabe", le.ausfuehren("liste", "x").startswith("skript/") or
               "folien.js" in le.ausfuehren("liste", "x"))
        pruefe("die Werkzeugbeschreibung nennt genau drei", [w["name"] for w in L.WERKZEUGE] == ["liste", "lesen", "suchen"])
        print("== Ansehen (Dateibetrachter) und Extern oeffnen")

        def abgelehnt(fn, *a):
            try:
                fn(*a)
                return False
            except L.Abgelehnt:
                return True
        schreiben(os.path.join(projekt, "doku", "seite.md"), "# Titel\n<script>x</script>\n")
        schreiben(os.path.join(projekt, "doku", "export.html"), "<!doctype html>\n" + L.HTML_MARKE.decode() + " -->\n<p>x</p>")
        schreiben(os.path.join(projekt, "doku", "fremd.html"), "<h1>fremd</h1>")
        schreiben(os.path.join(projekt, "doku", "spaet.html"), " " * 700 + L.HTML_MARKE.decode())
        schreiben(os.path.join(projekt, "doku", "a.pdf"), b"%PDF-1.4\n%%EOF", "wb")
        schreiben(os.path.join(projekt, "doku", "falsch.pdf"), b"<html>", "wb")
        schreiben(os.path.join(projekt, "doku", "bild.png"), b"\x89PNG\r\n", "wb")
        schreiben(os.path.join(projekt, "doku", "binaer.txt"), b"\x00\x01\x02", "wb")
        schreiben(os.path.join(projekt, "doku", "start.bat"), "calc\n")
        schreiben(os.path.join(projekt, "doku", "werk.js"), "WScript.Echo(1)\n")
        schreiben(os.path.join(projekt, "doku", "brief.docx"), b"PK", "wb")
        d = L.ansehen(projekt, "doku/seite.md")
        pruefe("ansehen: Markdown mit Text, extern erlaubt", d["art"] == "markdown" and "<script>" in d["text"] and d["extern"], d)
        pruefe("ansehen: HTML mit Marke von Slidewright", L.ansehen(projekt, "doku/export.html")["art"] == "html")
        pruefe("ansehen: fremde Webseite ist fremd, ohne Text",
               L.ansehen(projekt, "doku/fremd.html")["art"] == "fremd" and "text" not in L.ansehen(projekt, "doku/fremd.html"))
        pruefe("ansehen: Marke erst nach 600 Bytes zaehlt nicht", L.ansehen(projekt, "doku/spaet.html")["art"] == "fremd")
        pruefe("ansehen: Binaeres mit .txt ist fremd", L.ansehen(projekt, "doku/binaer.txt")["art"] == "fremd")
        pruefe("ansehen: .bat ist Text (ansehen ja), extern nein",
               L.ansehen(projekt, "doku/start.bat")["art"] == "text" and not L.ansehen(projekt, "doku/start.bat")["extern"])
        pruefe("ansehen: PDF nicht extern", L.ansehen(projekt, "doku/a.pdf")["extern"] is False)
        roh, art = L.ansehen_roh(projekt, "doku/a.pdf")
        pruefe("ansehen_roh: PDF", art == "application/pdf" and roh.startswith(b"%PDF-"))
        pruefe("ansehen_roh: ein PDF ohne %PDF- wird abgelehnt", abgelehnt(L.ansehen_roh, projekt, "doku/falsch.pdf"))
        pruefe("ansehen_roh: Bild", L.ansehen_roh(projekt, "doku/bild.png")[1] == "image/png")
        pruefe("ansehen_roh: Markdown nicht roh", abgelehnt(L.ansehen_roh, projekt, "doku/seite.md"))
        for rel in ("tief/a/b/.env", "geheim.schluessel", "id_rsa", "../draussen/x.txt", "doku", "gibtsnicht.md",
                    "C:/Windows/win.ini", "doku/seite.md:strom", "NUL"):
            pruefe("ansehen abgelehnt: " + rel, abgelehnt(L.ansehen, projekt, rel))
        pruefe("extern: .docx erlaubt", L.extern_pruefen(projekt, "doku/brief.docx").endswith("brief.docx"))
        pruefe("extern: fremde Webseite erlaubt (Browser)", L.extern_pruefen(projekt, "doku/fremd.html").endswith("fremd.html"))
        for rel in ("doku/start.bat", "doku/werk.js", "doku/a.pdf", "id_rsa", "../draussen/x.txt"):
            pruefe("extern abgelehnt: " + rel, abgelehnt(L.extern_pruefen, projekt, rel))
        # Kurzname: MAKRO~1.DOC zeigt auf makro.docm (sicherheits-pruefer 0.10.0, M1)
        schreiben(os.path.join(projekt, "doku", "makrodatei.docm"), b"PK", "wb")
        kurz = kurzname(os.path.join(projekt, "doku", "makrodatei.docm"))
        if kurz:
            k = os.path.basename(kurz)
            pruefe("extern: ein 8.3-Kurzname wird abgelehnt (%s)" % k,
                   abgelehnt(L.extern_pruefen, projekt, "doku/" + k))
        else:
            print("     (keine 8.3-Namen auf diesem Laufwerk - Kurzname nicht geprueft)")
        if junction(os.path.join(projekt, "verweis"), os.path.join(projekt, "doku")):
            pruefe("extern: ueber eine Junction im Projekt abgelehnt",
                   abgelehnt(L.extern_pruefen, projekt, "verweis/brief.docx"))
            os.rmdir(os.path.join(projekt, "verweis")) if os.name == "nt" else os.unlink(os.path.join(projekt, "verweis"))
        pruefe("extern: keine Endung, die ein Programm startet",
               not (L.EXTERN_ENDUNGEN & {".exe", ".bat", ".cmd", ".js", ".vbs", ".ps1", ".py", ".lnk", ".hta", ".msi",
                                          ".scr", ".jar", ".wsf", ".com", ".pif", ".reg", ".url", ".pdf"}))

        alle = "\n".join(str(e) for e in ereignisse)
        pruefe("im Protokoll steht nie ein Geheimnis",
               all(g not in alle for g in ("GEHEIM-ENV", "GEHEIM-SCHLUESSEL", "GEHEIM-DRAUSSEN", "GEHEIM-PROFIL")))
        pruefe("jede Ablehnung steht im Protokoll", sum(1 for e in ereignisse if e["art"] == "abgelehnt") >= 15,
               sum(1 for e in ereignisse if e["art"] == "abgelehnt"))
    finally:
        for name in ("hinaus", "verkleidet", "profil"):
            p = os.path.join(projekt, name)
            if os.path.lexists(p):
                try:
                    os.rmdir(p) if os.name == "nt" else os.unlink(p)   # nur den Verweis, nie das Ziel
                except OSError:
                    pass
        shutil.rmtree(tmp, ignore_errors=True)

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
