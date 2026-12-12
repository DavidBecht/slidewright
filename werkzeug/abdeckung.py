"""abdeckung.py -- Wie viel Code die Pruefungen wirklich ausfuehren.

    python werkzeug/abdeckung.py              # alles messen
    python werkzeug/abdeckung.py --nur js     # nur JavaScript
    python werkzeug/abdeckung.py --nur py     # nur Python
    python werkzeug/abdeckung.py --zeilen     # dazu die nie gelaufenen Zeilen

Laesst die Pruefungen laufen und misst dabei mit:

- **JavaScript** ueber das DevTools-Protokoll (Profiler.takePreciseCoverage),
  keine fremde Bibliothek. Jeder Browser aus werkzeug/cdp.py schreibt seine
  Abdeckung in einen Ordner, wenn SW_ABDECKUNG_JS gesetzt ist; dazu laufen
  test.html, fern.html und einmal die Vorlage von vorn bis hinten. Gezaehlt
  werden Zeilen, in denen etwas lief. Die abgeschottete Vorschau der
  Werkstatt (eigener Prozess) misst das nicht mit - kern/vortrag.js kommt
  aus fern.html und dem Durchlauf der Vorlage.
- **Python** ueber coverage.py (Apache-2.0, nur zum Entwickeln, wird nie
  ausgeliefert). Auch in den Unterprozessen: Ein sitecustomize startet die
  Messung in jedem Python, das die Pruefungen starten, und sichert alle
  0,2 Sekunden - der Dienst wird am Ende hart beendet, ein atexit kaeme nie.

Was nicht mitlaeuft: pruefe_api_echt.py (kostet Geld). Ergebnis und die
Liste der nie gelaufenen Zeilen liegen danach in %TEMP%/slidewright-abdeckung.

Rueckgabewert 1, wenn eine Pruefung fehlschlug - die Zahlen gelten dann
nicht. Unter dem Ziel zu liegen, ist kein Fehler, sondern ein Befund.
"""

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, HIER)

ZIEL = os.path.join(tempfile.gettempdir(), "slidewright-abdeckung")

# Was gemessen wird, mit Ziel in Prozent. werkstatt.js ist zu einem guten
# Teil Bedienung, die nur ein Mensch ausloest - die Marke ist ehrlich tiefer.
JS_DATEIEN = {
    "werkstatt/kern/folien_quelle.js": 85,
    "werkstatt/ki/ki.js": 85,
    "werkstatt/ui/werkstatt.js": 60,
    "host/lokal/host.js": 70,
    "kern/vortrag.js": 60,
    "kern/helfer.js": 60,
    # Bibliothekscode, die Bedienung loest die Pruefung per CDP aus (Fahrplan 7)
    "kern/bauteile.js": 85,
}
PY_ZIEL = 85

PRUEFUNGEN_PY = [
    "host/lokal/pruefe_unterlagen.py",
    "host/lokal/pruefe_verlauf.py",
    "host/lokal/pruefe_ki.py",
    "host/lokal/pruefe_ki_abo.py",
    "host/lokal/pruefe_ki_codex.py",
    "host/lokal/pruefe_ki_agy.py",
    "host/lokal/pruefe_desktop.py",
    "host/lokal/pruefe_werkstatt.py",
    "host/lokal/pruefe_projekte.py",
    "host/lokal/pruefe_lesen.py",
    "host/lokal/pruefe_auszug.py",
    "host/lokal/pruefe_ablage.py",
    "host/lokal/pruefe_dialog.py --still",
    "host/lokal/pruefe_dienst.py",
]
PRUEFUNGEN_OBERFLAECHE = [
    "werkstatt/test/pruefe_ki_oberflaeche.py",
    "werkstatt/test/pruefe_auswahl.py",
    "werkstatt/test/pruefe_leiste.py",
    "werkstatt/test/pruefe_export.py",
    "werkstatt/test/pruefe_projekte_oberflaeche.py",
    "werkstatt/test/pruefe_reiter.py",
    "werkstatt/test/pruefe_gehaeuse.py",
    "werkstatt/test/pruefe_bauteile.py",
]

SITECUSTOMIZE = '''import os, threading
try:
    import coverage
    _cov = coverage.process_startup()
    # coverage.py startet sich selbst ueber eine .pth-Datei, wenn
    # COVERAGE_PROCESS_START gesetzt ist - dann liefert der zweite Aufruf
    # None, und die Messung laeuft trotzdem. Ohne die Sicherung hier gingen
    # ihre Daten mit dem hart beendeten Dienst verloren.
    if _cov is None:
        _cov = coverage.Coverage.current()
except Exception:
    _cov = None
if _cov is not None:
    def _sichern():
        import time
        while True:
            time.sleep(0.2)
            try:
                _cov.save()
            except Exception:
                pass
    threading.Thread(target=_sichern, daemon=True).start()
'''


def laufen(befehl, umgebung, name):
    t0 = time.time()
    r = subprocess.run(befehl, cwd=WURZEL, env=umgebung, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    letzte = [z for z in (r.stdout or "").splitlines() if z.strip()][-1:] or [""]
    ok = r.returncode == 0
    print("  %-4s %-45s %5.0f s  %s" % ("ok" if ok else "FEHL", name, time.time() - t0,
                                        letzte[0][:60]))
    if not ok:
        print("       " + "\n       ".join(((r.stdout or "") + (r.stderr or "")).splitlines()[-15:]))
    return ok


# ------------------------------------------------------------------ Python

def py_vorbereiten(ordner):
    start = os.path.join(ordner, "start")
    os.makedirs(start)
    with open(os.path.join(start, "sitecustomize.py"), "w", encoding="utf-8") as f:
        f.write(SITECUSTOMIZE)
    rc = os.path.join(ordner, "coveragerc")
    with open(rc, "w", encoding="utf-8") as f:
        f.write("[run]\nparallel = True\ndata_file = %s\nsource =\n    %s\n"
                "omit =\n    */pruefe_*.py\n    */nachbau/*\n"
                % (os.path.join(ordner, ".coverage").replace("\\", "/"),
                   os.path.join(WURZEL, "host", "lokal").replace("\\", "/")))
    return start, rc


def py_bericht(ordner, rc, zeilen):
    cov = [sys.executable, "-m", "coverage"]
    subprocess.run(cov + ["combine", "--rcfile=" + rc, "-q"], cwd=ordner,
                   capture_output=True, text=True)
    r = subprocess.run(cov + ["json", "--rcfile=" + rc, "-q", "-o",
                              os.path.join(ordner, "abdeckung.json")],
                       cwd=ordner, capture_output=True, text=True)
    if r.returncode != 0:
        print("  coverage json: " + (r.stderr or r.stdout)[:300])
        return []
    subprocess.run(cov + ["html", "--rcfile=" + rc, "-q", "-d", os.path.join(ordner, "html")],
                   cwd=ordner, capture_output=True, text=True)
    with open(os.path.join(ordner, "abdeckung.json"), encoding="utf-8") as f:
        daten = json.load(f)
    zeilen_out = []
    for pfad, d in sorted(daten["files"].items()):
        rel = os.path.relpath(pfad, WURZEL).replace("\\", "/")
        s = d["summary"]
        zeilen_out.append((rel, s["num_statements"], s["covered_lines"], PY_ZIEL,
                           d.get("missing_lines", [])))
    # Dateien, die nie importiert wurden, fehlen ganz - die zaehlen mit 0
    for pfad in sorted(glob.glob(os.path.join(WURZEL, "host", "lokal", "*.py"))):
        rel = os.path.relpath(pfad, WURZEL).replace("\\", "/")
        if os.path.basename(pfad).startswith("pruefe_"):
            continue
        if not any(z[0] == rel for z in zeilen_out):
            n = sum(1 for z in open(pfad, encoding="utf-8") if z.strip() and not z.strip().startswith("#"))
            zeilen_out.append((rel, n, 0, PY_ZIEL, ["alle"]))
    return zeilen_out


# -------------------------------------------------------------- JavaScript

def js_selbst_laufen(ordner):
    """test.html, fern.html und die Vorlage im Browser, mit Messung."""
    from cdp import Browser
    os.environ["SW_ABDECKUNG_JS"] = ordner

    def datei_url(p):
        return urllib.parse.urljoin("file:", urllib.request.pathname2url(os.path.abspath(p)))

    ok = True
    with Browser(zusatz=["--allow-file-access-from-files"]) as b:
        for name in ("test.html", "fern.html"):
            t0 = time.time()
            b.oeffnen(datei_url(os.path.join(WURZEL, "werkstatt", "test", name)))
            try:
                b.warte("document.title === 'GRUEN' || document.title === 'ROT'", 60)
                gut = b.js("document.title") == "GRUEN"
            except TimeoutError:
                gut = False
            ok = ok and gut
            print("  %-4s %-45s %5.0f s" % ("ok" if gut else "FEHL", "werkstatt/test/" + name,
                                            time.time() - t0))
        # Die Vorlage einmal von vorn bis hinten, mit Uebersicht, Zettel, Uhr
        t0 = time.time()
        b.oeffnen(datei_url(os.path.join(WURZEL, "vorlage", "index.html")))
        b.warte("document.querySelector('.folie.aktiv')", 20)
        taste = ("document.dispatchEvent(new KeyboardEvent('keydown', "
                 "{key: %s, bubbles: true}))")
        for t in ("n", "t", "o", "o", "n", "t"):
            b.js(taste % json.dumps(t))
            b.ruhe(0.1)
        for _ in range(60):
            b.js(taste % json.dumps("ArrowRight"))
            b.ruhe(0.08)
        for _ in range(20):
            b.js(taste % json.dumps("ArrowLeft"))
            b.ruhe(0.05)
        b.js(taste % json.dumps("End"))
        b.js(taste % json.dumps("Home"))
        b.js("window.dispatchEvent(new Event('beforeprint')); window.dispatchEvent(new Event('afterprint'))")
        b.ruhe(0.5)
        print("  ok   %-45s %5.0f s" % ("vorlage/index.html (Durchlauf)", time.time() - t0))
    return ok


def utf16_zeilen(text):
    """Fuer jede UTF-16-Position (so zaehlt V8) die Zeilennummer."""
    zeile = []
    nr = 1
    for c in text:
        breite = 2 if ord(c) > 0xFFFF else 1
        zeile.extend([nr] * breite)
        if c == "\n":
            nr += 1
    return zeile


def ausfuehrbar(z):
    s = z.strip()
    return bool(s) and not s.startswith(("//", "/*", "*", "*/")) and s not in ("}", "});", "})();", "];", ")", "});\n")


def js_bericht(ordner, zeilen):
    # Je Datei: fuer jede UTF-16-Position, ob sie je lief (True), nie (False)
    # oder ob es dazu keine Messung gab (None)
    lief = {}
    for datei in glob.glob(os.path.join(ordner, "*.json")):
        with open(datei, encoding="utf-8") as f:
            eintraege = json.load(f)
        for e in eintraege:
            pfad = urllib.parse.unquote(e.get("url", "").split("?")[0].split("#")[0]).replace("\\", "/")
            rel = next((r for r in JS_DATEIEN if pfad.endswith("/" + r)), None)
            if rel is None and pfad.endswith("/werkstatt/ui/host.js"):
                rel = "host/lokal/host.js"       # so liefert der Dienst es aus
            if rel is None:
                continue
            quelle = os.path.join(WURZEL, rel)
            if rel not in lief:
                with open(quelle, encoding="utf-8", newline="") as f:
                    text = f.read()
                laenge = len(text.encode("utf-16-le")) // 2
                lief[rel] = [None] * laenge
            zaehl = [None] * len(lief[rel])
            bereiche = [r for fn in e.get("functions", []) for r in fn.get("ranges", [])]
            # Aussen zuerst, innen ueberschreibt: der innerste Bereich gilt
            bereiche.sort(key=lambda r: -(r["endOffset"] - r["startOffset"]))
            for r in bereiche:
                a, z = max(0, r["startOffset"]), min(len(zaehl), r["endOffset"])
                wert = r["count"] > 0
                for i in range(a, z):
                    zaehl[i] = wert
            ziel = lief[rel]
            for i, w in enumerate(zaehl):
                if w is True:
                    ziel[i] = True
                elif w is False and ziel[i] is None:
                    ziel[i] = False

    ergebnis = []
    for rel, soll in JS_DATEIEN.items():
        with open(os.path.join(WURZEL, rel), encoding="utf-8", newline="") as f:
            text = f.read()
        zeilen_txt = text.split("\n")
        nr_von = utf16_zeilen(text)
        je_zeile = {}
        werte = lief.get(rel)
        if werte is not None:
            # Nur sichtbare Zeichen zaehlen - Leerraum gehoert zu keinem Block
            pos = 0
            for c in text:
                breite = 2 if ord(c) > 0xFFFF else 1
                if not c.isspace():
                    nr = nr_von[pos]
                    w = werte[pos] if pos < len(werte) else None
                    alt = je_zeile.get(nr)
                    je_zeile[nr] = True if (alt is True or w is True) else (alt if w is None else False if alt is None else alt)
                pos += breite
        gesamt = 0
        gelaufen = 0
        fehlt = []
        for i, z in enumerate(zeilen_txt, 1):
            if not ausfuehrbar(z):
                continue
            gesamt += 1
            if je_zeile.get(i) is True:
                gelaufen += 1
            else:
                fehlt.append(i)
        ergebnis.append((rel, gesamt, gelaufen, soll, fehlt))
    return ergebnis


# ------------------------------------------------------------------ Bericht

def bereiche(zahlen):
    """[3,4,5,9] -> '3-5, 9'"""
    if zahlen == ["alle"]:
        return "alle"
    aus = []
    for n in zahlen:
        if aus and aus[-1][1] == n - 1:
            aus[-1][1] = n
        else:
            aus.append([n, n])
    return ", ".join(str(a) if a == b else "%d-%d" % (a, b) for a, b in aus)


def tabelle(titel, zeilen_liste, zeilen_zeigen, datei):
    print("")
    print(titel)
    print("  %-38s %7s %7s %7s  %s" % ("Datei", "Zeilen", "gelauf.", "Anteil", "Ziel"))
    summe_n = summe_g = 0
    mit_luecken = []
    for rel, n, g, soll, fehlt in zeilen_liste:
        anteil = 100.0 * g / n if n else 100.0
        summe_n += n
        summe_g += g
        marke = "ok" if anteil >= soll else "darunter (%d %%)" % soll
        print("  %-38s %7d %7d %6.1f%%  %s" % (rel, n, g, anteil, marke))
        mit_luecken.append((rel, fehlt))
    if summe_n:
        print("  %-38s %7d %7d %6.1f%%" % ("zusammen", summe_n, summe_g, 100.0 * summe_g / summe_n))
    with open(datei, "w", encoding="utf-8") as f:
        for rel, fehlt in mit_luecken:
            f.write("%s\n  nie gelaufen: %s\n\n" % (rel, bereiche(fehlt) or "-"))
    if zeilen_zeigen:
        for rel, fehlt in mit_luecken:
            if fehlt:
                print("  %s: %s" % (rel, bereiche(fehlt)[:600]))


def main():
    a = argparse.ArgumentParser(description="Abdeckung der Pruefungen messen.")
    a.add_argument("--nur", choices=("js", "py"))
    a.add_argument("--zeilen", action="store_true", help="nie gelaufene Zeilen ausgeben")
    args = a.parse_args()

    shutil.rmtree(ZIEL, ignore_errors=True)
    js_ordner = os.path.join(ZIEL, "js")
    py_ordner = os.path.join(ZIEL, "py")
    os.makedirs(js_ordner)
    os.makedirs(py_ordner)

    umgebung = dict(os.environ, PYTHONIOENCODING="utf-8")
    messe_py = args.nur in (None, "py")
    messe_js = args.nur in (None, "js")
    if messe_py:
        start, rc = py_vorbereiten(py_ordner)
        umgebung["PYTHONPATH"] = os.pathsep.join(
            p for p in (start, umgebung.get("PYTHONPATH")) if p)
        umgebung["COVERAGE_PROCESS_START"] = rc
    if messe_js:
        umgebung["SW_ABDECKUNG_JS"] = js_ordner

    print("[abdeckung] Pruefungen laufen, mit Messung …")
    alles_ok = True
    if messe_py:
        # Eine Zeile darf Schalter tragen ("pruefe_dialog.py --still")
        for p in PRUEFUNGEN_PY:
            alles_ok &= laufen([sys.executable] + p.split(), umgebung, p)
    for p in PRUEFUNGEN_OBERFLAECHE:
        alles_ok &= laufen([sys.executable] + p.split(), umgebung, p)
    if messe_js:
        alles_ok &= js_selbst_laufen(js_ordner)

    if messe_js:
        tabelle("JavaScript (Zeilen, in denen etwas lief)", js_bericht(js_ordner, args.zeilen),
                args.zeilen, os.path.join(ZIEL, "js-luecken.txt"))
    if messe_py:
        time.sleep(1.5)                       # die letzte Sicherung abwarten
        tabelle("Python (Anweisungen, coverage.py)", py_bericht(py_ordner, rc, args.zeilen),
                args.zeilen, os.path.join(ZIEL, "py-luecken.txt"))
        print("\n  HTML: " + os.path.join(py_ordner, "html", "index.html"))
    print("  Luecken: " + ZIEL)
    if not alles_ok:
        print("\n[abdeckung] Eine Pruefung schlug fehl - die Zahlen gelten so nicht.")
        return 1
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
