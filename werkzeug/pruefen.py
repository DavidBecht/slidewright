"""pruefen.py -- Alle Pruefungen auf einmal, schnell, nach Rueckgabewert.

    python werkzeug/pruefen.py                # alle, 4 zugleich
    python werkzeug/pruefen.py -j 8           # 8 zugleich
    python werkzeug/pruefen.py --einzeln      # eine nach der anderen (langsamer, ruhiger)
    python werkzeug/pruefen.py --nur reiter   # nur, was "reiter" im Namen hat
    python werkzeug/pruefen.py --zip          # danach zip_bauen.py --pruefen (vor einem Release)

Jede Pruefung bekommt ein eigenes, leeres APPDATA (kein echter Schluessel,
keine echte Projektliste) und laeuft mit Zeitgrenze. Ob sie bestanden hat,
sagt allein ihr Rueckgabewert - nie eine Zeile mit "ERGEBNIS" (CLAUDE.md,
Was im Weg steht). Die Ausgabe jeder Pruefung liegt danach in
%TEMP%/slidewright-pruefen/<name>.txt; bei Rot stehen die Fehlerzeilen hier.

Nebeneinander laufen duerfen sie, weil jede ihren eigenen Dienst auf freien
Ports, ihr eigenes Chrome-Profil und ihre eigenen Wegwerfordner hat. Wer
eine Pruefung schreibt, die das nicht einhaelt, traegt sie in EINZELN ein.

Keine Pruefung, die Geld kostet oder das Abo braucht - die laufen nur von
Hand mit --wirklich. Nur Standardbibliothek. Rueckgabewert 0, wenn alle
bestehen.
"""

import argparse
import concurrent.futures
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
AUSGABE = os.path.join(tempfile.gettempdir(), "slidewright-pruefen")

# (Name, Befehl) - Befehl relativ zur Wurzel, ohne "python"
PRUEFUNGEN = [
    ("js_pruefen", "werkzeug/js_pruefen.py"),
    ("test.html + fern.html", "werkstatt/test/pruefe.py"),
    ("bauteile", "werkstatt/test/pruefe_bauteile.py"),
    ("sql", "werkstatt/test/pruefe_sql.py"),
    ("thema", "werkstatt/test/pruefe_thema.py"),
    ("export", "werkstatt/test/pruefe_export.py"),
    ("blatt", "werkstatt/test/pruefe_blatt.py"),
    ("auswahl", "werkstatt/test/pruefe_auswahl.py"),
    ("dateiansicht", "werkstatt/test/pruefe_dateiansicht.py"),
    ("sprache", "werkstatt/test/pruefe_sprache.py"),
    ("kern_kompat", "werkstatt/test/pruefe_kern_kompat.py"),
    ("endung", "werkstatt/test/pruefe_endung.py"),
    ("leiste", "werkstatt/test/pruefe_leiste.py"),
    ("projekte_oberflaeche", "werkstatt/test/pruefe_projekte_oberflaeche.py"),
    ("reiter", "werkstatt/test/pruefe_reiter.py"),
    ("ki_oberflaeche", "werkstatt/test/pruefe_ki_oberflaeche.py"),
    ("gehaeuse", "werkstatt/test/pruefe_gehaeuse.py"),
    ("unterlagen", "host/lokal/pruefe_unterlagen.py"),
    ("verlauf", "host/lokal/pruefe_verlauf.py"),
    ("ki", "host/lokal/pruefe_ki.py"),
    ("ki_abo", "host/lokal/pruefe_ki_abo.py"),
    ("ki_codex", "host/lokal/pruefe_ki_codex.py"),
    ("ki_agy", "host/lokal/pruefe_ki_agy.py"),
    ("desktop", "host/lokal/pruefe_desktop.py"),
    ("werkstatt", "host/lokal/pruefe_werkstatt.py"),
    ("protokoll", "host/lokal/pruefe_protokoll.py"),
    ("projekte", "host/lokal/pruefe_projekte.py"),
    ("lesen", "host/lokal/pruefe_lesen.py"),
    ("auszug", "host/lokal/pruefe_auszug.py"),
    ("ablage", "host/lokal/pruefe_ablage.py"),
    ("update", "host/lokal/pruefe_update.py"),
    ("dienst", "host/lokal/pruefe_dienst.py"),
    ("dialog", "host/lokal/pruefe_dialog.py --still"),
    ("fenster", "host/lokal/pruefe_fenster.py --still"),
    ("vorschau vorlage", "werkzeug/vorschau.py vorlage --pruefen"),
    ("vorschau galerie", "werkzeug/vorschau.py galerie --pruefen"),
]
# Pruefungen, die nicht neben anderen laufen sollen (bisher keine)
EINZELN = set()
# Was bewusst nicht in die Liste gehoert: kostet Geld oder das Abo,
# zeigt einen Dialog, oder ist ein Werkzeug statt einer Pruefung
NICHT = {"pruefe_api_echt.py", "pruefe_dialog.py", "pruefen.py"}
ZEIT = 900


def laufen(name, befehl):
    """Eine Pruefung mit eigenem APPDATA. Liefert (name, rc, sekunden, datei)."""
    profil = tempfile.mkdtemp(prefix="slidewright-pruefen-profil-")
    umgebung = dict(os.environ, APPDATA=profil, XDG_CONFIG_HOME=profil, PYTHONIOENCODING="utf-8")
    datei = os.path.join(AUSGABE, name.replace(" ", "_").replace("+", "und").replace(".", "_") + ".txt")
    t0 = time.time()
    try:
        with open(datei, "w", encoding="utf-8") as aus:
            rc = subprocess.run([sys.executable] + befehl.split(), cwd=WURZEL, env=umgebung,
                                stdout=aus, stderr=subprocess.STDOUT, timeout=ZEIT).returncode
    except subprocess.TimeoutExpired:
        rc = "Zeit"
    finally:
        shutil.rmtree(profil, ignore_errors=True)
    return name, rc, time.time() - t0, datei


def fehlerzeilen(datei, hoechstens=8):
    try:
        with open(datei, encoding="utf-8", errors="replace") as f:
            zeilen = f.read().splitlines()
    except OSError:
        return []
    treffer = [z for z in zeilen if z.startswith("FEHL") or "Traceback" in z or "Error" in z]
    return (treffer or zeilen[-hoechstens:])[:hoechstens]


def vergessene():
    """pruefe*.py im Repo, die in keiner Liste stehen - eine neue Pruefung
    soll nicht still fehlen."""
    bekannt = {b.split()[0].replace("/", os.sep) for _, b in PRUEFUNGEN}
    aus = []
    for p in glob.glob(os.path.join(WURZEL, "**", "pruefe*.py"), recursive=True):
        rel = os.path.relpath(p, WURZEL)
        if rel.split(os.sep)[0] in (".bau", "dist", "galerie") or os.path.basename(p) in NICHT:
            continue
        if rel not in bekannt:
            aus.append(rel.replace(os.sep, "/"))
    return aus


def main():
    a = argparse.ArgumentParser(description="Alle Pruefungen, schnell, nach Rueckgabewert.")
    a.add_argument("-j", type=int, default=4, help="so viele zugleich (Vorgabe 4)")
    a.add_argument("--einzeln", action="store_true", help="eine nach der anderen")
    a.add_argument("--nur", help="nur Pruefungen, deren Name dieses Wort enthaelt")
    a.add_argument("--zip", action="store_true", help="danach zip_bauen.py --pruefen")
    args = a.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    os.makedirs(AUSGABE, exist_ok=True)
    liste = [p for p in PRUEFUNGEN if not args.nur or args.nur.lower() in p[0].lower() + p[1].lower()]
    zugleich = 1 if args.einzeln else max(1, args.j)
    t0 = time.time()
    print("[pruefen] %d Pruefungen, %d zugleich - Ausgaben in %s" % (len(liste), zugleich, AUSGABE), flush=True)

    ergebnisse = []
    nebeneinander = [p for p in liste if p[0] not in EINZELN]
    with concurrent.futures.ThreadPoolExecutor(max_workers=zugleich) as pool:
        auftraege = [pool.submit(laufen, n, b) for n, b in nebeneinander]
        for f in concurrent.futures.as_completed(auftraege):
            r = f.result()
            ergebnisse.append(r)
            print("  %-4s %-24s %6.1f s" % ("OK" if r[1] == 0 else "ROT", r[0], r[2]), flush=True)
    for n, b in [p for p in liste if p[0] in EINZELN]:
        r = laufen(n, b)
        ergebnisse.append(r)
        print("  %-4s %-24s %6.1f s" % ("OK" if r[1] == 0 else "ROT", r[0], r[2]), flush=True)

    if args.zip:
        r = laufen("zip_bauen --pruefen", "werkzeug/zip_bauen.py --pruefen")
        ergebnisse.append(r)
        print("  %-4s %-24s %6.1f s" % ("OK" if r[1] == 0 else "ROT", r[0], r[2]), flush=True)

    rot = [r for r in ergebnisse if r[1] != 0]
    for name, rc, _, datei in rot:
        print("\n== %s (Rueckgabewert %s) - %s" % (name, rc, datei))
        for z in fehlerzeilen(datei):
            print("   " + z[:200])
    fehlt = vergessene()
    if fehlt:
        print("\n[pruefen] Nicht in der Liste (werkzeug/pruefen.py, PRUEFUNGEN): " + ", ".join(fehlt))
    print("\n[pruefen] %d von %d bestanden in %.0f s%s" % (
        len(ergebnisse) - len(rot), len(ergebnisse), time.time() - t0,
        "" if not rot else " - ROT: " + ", ".join(r[0] for r in rot)))
    return 1 if rot or fehlt else 0


if __name__ == "__main__":
    sys.exit(main())
