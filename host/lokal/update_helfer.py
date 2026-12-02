"""update_helfer.py -- Tauscht den Programmordner aus, waehrend Slidewright zu ist.

Gestartet von update.einspielen aus einem Ordner in %TEMP%, mit einer Kopie
des neuen Python. Nur Standardbibliothek. Ablauf:

1. warten, bis die Werkstatt (--pid) beendet ist (hoechstens 60 s),
2. <Ordner> -> <Ordner>.alt, dann <Ordner>.neu -> <Ordner> (mit Wiederholung,
   ein Virenscanner haelt Dateien manchmal kurz fest),
3. scheitert Schritt 2, wird zurueckbenannt und die alte Fassung gestartet,
4. sonst die neue mit --nach-update <Ordner>.alt - sie raeumt .alt weg.

Jeder Schritt steht in --log (im Benutzerordner).
"""

import argparse
import os
import subprocess
import sys
import time


def schreiben(log, text):
    try:
        with open(log, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text + "\n")
    except OSError:
        pass


def warten(pid, frist=60.0):
    if os.name != "nt":
        ende = time.time() + frist
        while time.time() < ende:
            try:
                os.kill(pid, 0)
            except OSError:
                return True
            time.sleep(0.5)
        return False
    import ctypes
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x00100000, False, pid)                   # SYNCHRONIZE
    if not h:
        return True                                             # schon weg
    try:
        return k.WaitForSingleObject(h, int(frist * 1000)) == 0
    finally:
        k.CloseHandle(h)


def verweis(pfad):
    try:
        return os.path.islink(pfad) or bool(getattr(os.lstat(pfad), "st_file_attributes", 0) & 0x400)
    except OSError:
        return False


def umbenennen(von, nach, log, versuche=20):
    for i in range(versuche):
        try:
            os.rename(von, nach)
            return True
        except OSError as e:
            schreiben(log, "umbenennen %s -> %s: %s (Versuch %d)" % (von, nach, e, i + 1))
            time.sleep(1.0)
    return False


def starten(wurzel, *mehr):
    py = os.path.join(wurzel, "python", "pythonw.exe")
    skript = os.path.join(wurzel, "host", "lokal", "werkstatt.py")
    subprocess.Popen([py, "-B", skript] + list(mehr), cwd=wurzel, close_fds=True,
                     creationflags=0x00000008 if os.name == "nt" else 0)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--pid", type=int, required=True)
    a.add_argument("--wurzel", required=True)
    a.add_argument("--neu", required=True)
    a.add_argument("--version", default="?")
    a.add_argument("--log", required=True)
    a.add_argument("--nicht-starten", action="store_true", help="fuer die Pruefung")
    a.add_argument("--versuche", type=int, default=20)
    a.add_argument("--mit", action="append", default=[], help="Argumente fuer den Neustart (Pruefmodus)")
    x = a.parse_args()
    wurzel, neu = os.path.abspath(x.wurzel), os.path.abspath(x.neu)
    alt = wurzel + ".alt"
    schreiben(x.log, "Update auf %s: warte auf %d" % (x.version, x.pid))
    if not warten(x.pid):
        schreiben(x.log, "Die Werkstatt endet nicht - abgebrochen, nichts getauscht.")
        return 1
    time.sleep(1.0)                                             # Edge und Dateien loslassen lassen
    if neu != wurzel + ".neu" or verweis(neu) or not os.path.isfile(os.path.join(neu, "host", "lokal", "werkstatt.py")):
        schreiben(x.log, "Die neue Fassung fehlt oder ist ein Verweis - nichts getauscht.")
        return 1
    if os.path.lexists(alt):
        # Nur ein frueheres <Ordner>.alt von Slidewright - nie etwas Fremdes (N5)
        if verweis(alt) or not os.path.isfile(os.path.join(alt, "host", "lokal", "werkstatt.py")):
            schreiben(x.log, "%s ist nicht von Slidewright - nichts getauscht." % alt)
            return 1
        import shutil
        shutil.rmtree(alt, ignore_errors=True)
        if os.path.lexists(alt):
            schreiben(x.log, "%s laesst sich nicht wegraeumen - nichts getauscht." % alt)
            return 1
    if not umbenennen(wurzel, alt, x.log, x.versuche):
        schreiben(x.log, "Der Programmordner liess sich nicht umbenennen - die alte Fassung startet wieder.")
        if not x.nicht_starten:
            starten(wurzel, *x.mit)
        return 1
    if not umbenennen(neu, wurzel, x.log, x.versuche):
        schreiben(x.log, "Die neue Fassung liess sich nicht einsetzen - zurueck zur alten.")
        umbenennen(alt, wurzel, x.log)
        if not x.nicht_starten:
            starten(wurzel, *x.mit)
        return 1
    schreiben(x.log, "Getauscht. Starte %s." % x.version)
    if not x.nicht_starten:
        starten(wurzel, "--nach-update", alt, *x.mit)
    return 0


if __name__ == "__main__":
    sys.exit(main())
