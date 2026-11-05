"""bauen.py -- Baut die Werkstatt als eigenstaendiges Programm (Tauri).

    python host/tauri/bauen.py            # Installer bauen
    python host/tauri/bauen.py --pruefen  # nur uebersetzen, nichts packen
    python host/tauri/bauen.py --starten  # bauen und gleich starten

Anders als die VS-Code-Erweiterung braucht das hier einen Compiler. Ist
keiner da, sagt das Skript, was zu tun ist, und hoert auf - es installiert
nichts von sich aus.

Gebraucht wird:
  * Rust            https://rustup.rs          (rustup-init.exe)
  * Build Tools     "Desktopentwicklung mit C++" aus den Visual Studio
                    Build Tools - Rust braucht unter Windows einen Linker
  * WebView2        auf Windows 10/11 bereits vorhanden

Danach genuegt dieses Skript; `cargo` zieht Tauri selbst nach.
"""

import argparse
import os
import shutil
import subprocess
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))


def sagen(text):
    print("[tauri] " + text)


def fehlt_was():
    """Was nicht da ist. Leere Liste heisst: kann losgehen."""
    mangel = []
    if not shutil.which("cargo"):
        mangel.append(
            "cargo fehlt.\n"
            "        Rust installieren: https://rustup.rs  (rustup-init.exe)\n"
            "        Danach ein neues Terminal oeffnen, damit der Pfad stimmt.")
    if sys.platform == "win32":
        # Ohne Linker bricht cargo erst nach Minuten ab - vorher nachsehen
        hat_linker = shutil.which("link.exe") or os.path.isdir(
            r"C:\Program Files (x86)\Microsoft Visual Studio")
        if not hat_linker:
            mangel.append(
                "Der C++-Linker fehlt.\n"
                "        Visual Studio Build Tools installieren und darin\n"
                "        'Desktopentwicklung mit C++' auswaehlen.")
    return mangel


def cargo(args, titel):
    sagen(titel + " …")
    ergebnis = subprocess.run(["cargo"] + args, cwd=HIER)
    if ergebnis.returncode != 0:
        sagen("Fehlgeschlagen. Die Meldungen von cargo stehen oben.")
        sys.exit(ergebnis.returncode)


def main():
    p = argparse.ArgumentParser(description="Slidewright-Werkstatt als Programm bauen.")
    p.add_argument("--pruefen", action="store_true", help="nur uebersetzen")
    p.add_argument("--starten", action="store_true", help="bauen und starten")
    a = p.parse_args()

    mangel = fehlt_was()
    if mangel:
        sagen("Es fehlt noch etwas:")
        for m in mangel:
            print("   *  " + m)
        sagen("Bis dahin tut es host/lokal/werkstatt.py - dieselbe Oberflaeche,")
        sagen("nur in einem Fenster von Edge statt in einem eigenen Programm.")
        return 1

    # Symbole sind erzeugt, nicht eingecheckt
    if not os.path.isfile(os.path.join(HIER, "icons", "icon.ico")):
        sagen("Symbole erzeugen …")
        subprocess.run([sys.executable, os.path.join(HIER, "symbole_erzeugen.py")], check=True)

    if a.pruefen:
        cargo(["check"], "uebersetzen")
        sagen("Uebersetzt. Nichts gepackt (--pruefen).")
        return 0

    if a.starten:
        cargo(["run", "--release"], "bauen und starten")
        return 0

    # Installer braucht die Tauri-CLI; ohne sie wenigstens die .exe
    hat_cli = subprocess.run(["cargo", "tauri", "--version"],
                             capture_output=True).returncode == 0
    if hat_cli:
        cargo(["tauri", "build"], "Installer bauen")
        ziel = os.path.join(HIER, "target", "release", "bundle")
        sagen("Fertig. Die Pakete liegen in:")
        sagen("   " + ziel)
    else:
        cargo(["build", "--release"], "Programm bauen")
        exe = os.path.join(HIER, "target", "release", "slidewright-werkstatt.exe")
        sagen("Fertig: " + exe)
        sagen("Fuer einen Installer zusaetzlich:  cargo install tauri-cli --version ^2")
        sagen("und dann dieses Skript noch einmal.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
