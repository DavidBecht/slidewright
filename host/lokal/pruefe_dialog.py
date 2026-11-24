"""pruefe_dialog.py -- Der Auswahldialog ohne tkinter, einmal wirklich.

    python host/lokal/pruefe_dialog.py            # zeigt den Dialog kurz (Windows)
    python host/lokal/pruefe_dialog.py --still    # nur anlegen, nichts zeigen

Der Dialog des Explorers laesst sich ohne Fenster nicht pruefen. Deshalb
oeffnet diese Pruefung ihn fuer etwa eine Sekunde (Titel
"Slidewright-Pruefung") und bedient ihn selbst: einmal abbrechen, einmal
bestaetigen. Ohne --still erscheint er also kurz auf dem Bildschirm.

Rueckgabewert 0, wenn alles besteht; 2, wenn es kein Windows ist.
"""

import ctypes
import os
import subprocess
import sys
import threading
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import dialog as D                                            # noqa: E402

fehler = 0
TITEL = "Slidewright-Pruefung"


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s  -> %s" % (name, str(zusatz)[:300]))


def fenster_finden(titel, frist=10):
    user32 = ctypes.windll.user32
    ende = time.time() + frist
    while time.time() < ende:
        h = user32.FindWindowW(None, titel)
        if h:
            return h
        time.sleep(0.1)
    return 0


def bedienen(art, wie):
    """Startet dialog.py als Prozess, wie werkstatt.py es tut, und bedient ihn."""
    p = subprocess.Popen([sys.executable, os.path.join(HIER, "dialog.py"), art, TITEL],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    h = fenster_finden(TITEL)
    if h:
        time.sleep(0.6)
        WM_COMMAND, IDOK, IDCANCEL = 0x0111, 1, 2
        ctypes.windll.user32.PostMessageW(h, WM_COMMAND, IDOK if wie == "ok" else IDCANCEL, 0)
    try:
        aus, err = p.communicate(timeout=15)
    except subprocess.TimeoutExpired:
        p.kill()
        aus, err = p.communicate()
        return None, -1, b"haengt"
    return (aus.decode("utf-8") if aus else ""), p.returncode, err


def main():
    if os.name != "nt":
        print("Kein Windows - der Dialog ist dort tkinter.")
        return 2
    print("== Anlegen ohne Zeigen")
    for art in ("ordner", "datei"):
        try:
            pruefe("%s: Tabelle und Kennungen stimmen" % art, D.windows(art, TITEL, nur_bauen=True) is None)
        except OSError as e:
            pruefe("%s: Tabelle und Kennungen stimmen" % art, False, e)
    try:
        D.waehlen("quatsch")
        pruefe("eine unbekannte Art wird abgelehnt", False)
    except ValueError:
        pruefe("eine unbekannte Art wird abgelehnt", True)
    r = subprocess.run([sys.executable, os.path.join(HIER, "dialog.py")], capture_output=True)
    pruefe("ohne Art: Rueckgabewert 2", r.returncode == 2, r.returncode)

    if "--still" in sys.argv:
        print("(--still: nicht gezeigt)")
    else:
        print("== Wirklich gezeigt (etwa eine Sekunde)")
        aus, code, err = bedienen("ordner", "abbrechen")
        pruefe("abbrechen: kein Pfad, Rueckgabewert 0", aus == "" and code == 0, (aus, code, err))
        aus, code, err = bedienen("ordner", "ok")
        pruefe("bestaetigen: ein Ordner, den es gibt", bool(aus) and os.path.isdir(aus) and code == 0,
               (aus, code, err))
        print("     gewaehlt: " + (aus or "-"))

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
