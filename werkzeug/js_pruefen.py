"""js_pruefen.py -- Prueft jede .js-Datei auf Syntaxfehler.

    python werkzeug/js_pruefen.py              # alles
    python werkzeug/js_pruefen.py kern vorlage # nur diese Ordner

Warum eigens: Ein fehlendes } macht eine Folienseite weiss, **ohne** dass
etwas in der Konsole steht. Das ist die teuerste Falle in diesem Projekt.

Ein Node braucht man dafuer nicht zu installieren - VS Code bringt eines mit.
Mit ELECTRON_RUN_AS_NODE=1 verhaelt sich Code.exe wie node, und `--check`
parst eine Datei, ohne sie auszufuehren.

Rueckgabewert ist die Zahl der fehlerhaften Dateien.
"""

import os
import subprocess
import sys

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# .slidewright haelt Schnappschuesse frueherer Staende. Die sind nicht
# der Arbeitsstand, und ein alter Fehler darin wuerde den Prueflauf rot
# faerben, obwohl nichts davon je geladen wird.
UEBERSPRINGEN = {".git", "node_modules", "target", "bau", "dist",
                 "__pycache__", ".slidewright"}

NODE_KANDIDATEN = (
    # Ein echtes Node, falls vorhanden
    ("node", []),
    # Sonst das in VS Code
    (os.path.join(os.environ.get("LOCALAPPDATA", ""),
                  r"Programs\Microsoft VS Code\Code.exe"), []),
    (r"C:\Program Files\Microsoft VS Code\Code.exe", []),
)


def node_finden():
    import shutil
    for pfad, args in NODE_KANDIDATEN:
        voll = shutil.which(pfad) or (pfad if os.path.isfile(pfad) else None)
        if voll:
            umgebung = dict(os.environ)
            if voll.lower().endswith("code.exe"):
                umgebung["ELECTRON_RUN_AS_NODE"] = "1"
            return voll, args, umgebung
    return None, None, None


def dateien_sammeln(ordner):
    aus = []
    for wurzel, unter, dateien in os.walk(ordner):
        unter[:] = [u for u in unter if u not in UEBERSPRINGEN]
        for d in sorted(dateien):
            if d.endswith(".js"):
                aus.append(os.path.join(wurzel, d))
    return aus


def main():
    ziele = sys.argv[1:] or ["."]
    dateien = []
    for z in ziele:
        pfad = os.path.join(WURZEL, z) if not os.path.isabs(z) else z
        if os.path.isfile(pfad):
            dateien.append(pfad)
        else:
            dateien += dateien_sammeln(pfad)

    node, args, umgebung = node_finden()
    if not node:
        print("[js] Kein Node gefunden - weder im Pfad noch in VS Code.",
              file=sys.stderr)
        return 2

    schlecht = 0
    for d in dateien:
        ergebnis = subprocess.run([node] + args + ["--check", d],
                                  capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", env=umgebung)
        kurz = os.path.relpath(d, WURZEL)
        if ergebnis.returncode == 0:
            print("OK   " + kurz)
        else:
            schlecht += 1
            print("FEHL " + kurz)
            for zeile in (ergebnis.stderr or "").strip().splitlines()[:4]:
                print("     " + zeile)

    print("[js] %d Dateien, %s" % (len(dateien),
          "alles in Ordnung" if not schlecht else "%d mit Fehler" % schlecht))
    return schlecht


if __name__ == "__main__":
    sys.exit(main())
