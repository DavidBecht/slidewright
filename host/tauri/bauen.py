"""bauen.py -- Baut die Werkstatt als eigenstaendiges Programm (Tauri).

    python host/tauri/bauen.py            # Installer bauen
    python host/tauri/bauen.py --pruefen  # nur uebersetzen, nichts packen
    python host/tauri/bauen.py --starten  # bauen und gleich starten

Anders als die VS-Code-Erweiterung braucht das hier einen Compiler. Ist
keiner da, sagt das Skript, was zu tun ist, und hoert auf - es installiert
nichts von sich aus.

Gebraucht wird Rust (https://rustup.rs) und unter Windows ein Linker. Dafuer
gibt es zwei Wege:

  * MSVC  - Visual Studio Build Tools mit "Desktopentwicklung mit C++".
            Der empfohlene Weg, braucht aber Administratorrechte.
  * GNU   - MinGW-w64, z.B. die WinLibs-Variante mit MSVCRT-Laufzeit.
            Laesst sich ohne Administrator im Benutzerordner installieren:
                winget install BrechtSanders.WinLibs.POSIX.MSVCRT --scope user
                rustup toolchain install stable-x86_64-pc-windows-gnu

WebView2 ist auf Windows 10/11 ohnehin da. Danach genuegt dieses Skript;
`cargo` zieht Tauri selbst nach.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))

GNU = "stable-x86_64-pc-windows-gnu"


def sagen(text):
    print("[tauri] " + text)


VSWHERE = os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                       "Microsoft Visual Studio", "Installer", "vswhere.exe")

# Genau diese Arbeitslast bringt link.exe mit. Ein Visual Studio ohne sie
# gibt es oft - der Ordner "Microsoft Visual Studio" allein beweist nichts,
# und wer sich darauf verlaesst, schickt cargo in einen Lauf, der nach
# Minuten am Linker scheitert.
VC_BAUSTEIN = "Microsoft.VisualStudio.Component.VC.Tools.x86.x64"


def hat_msvc():
    if shutil.which("link.exe"):
        return True
    if not os.path.isfile(VSWHERE):
        return False
    try:
        aus = subprocess.run(
            [VSWHERE, "-products", "*", "-prerelease", "-latest",
             "-requires", VC_BAUSTEIN, "-property", "installationPath"],
            capture_output=True, text=True).stdout
    except OSError:
        return False
    return bool(aus.strip())


def hat_mingw():
    # dlltool und windres einzeln pruefen: Rustup bringt die
    # Importbibliotheken mit, aber keines dieser Werkzeuge. Fehlen sie,
    # bricht cargo erst nach Minuten ab.
    return all(shutil.which(w) for w in ("gcc", "dlltool", "windres"))


def gnu_toolchain_da():
    try:
        aus = subprocess.run(["rustup", "toolchain", "list"],
                             capture_output=True, text=True).stdout
    except OSError:
        return False
    return GNU in aus


def werkzeugkette():
    """('msvc'|'gnu'|None, Liste von Hinweisen)."""
    if not shutil.which("cargo"):
        return None, [
            "cargo fehlt.\n"
            "        Rust installieren: https://rustup.rs  (rustup-init.exe)\n"
            "        oder: winget install Rustlang.Rustup\n"
            "        Danach ein neues Terminal oeffnen, damit der Pfad stimmt."]

    if sys.platform != "win32":
        return "msvc", []           # anderswo macht cc das von allein

    if hat_msvc():
        return "msvc", []
    if hat_mingw() and gnu_toolchain_da():
        return "gnu", []

    hinweise = ["Es fehlt ein Linker. Zwei Wege:"]
    hinweise.append(
        "MSVC (empfohlen, braucht Administrator):\n"
        "        winget install Microsoft.VisualStudio.2022.BuildTools"
        " --override \"--quiet --wait\n"
        "            --add Microsoft.VisualStudio.Workload.VCTools"
        " --includeRecommended\"")
    fehlt = []
    if not hat_mingw():
        fehlt.append("winget install BrechtSanders.WinLibs.POSIX.MSVCRT"
                     " --scope user")
    if not gnu_toolchain_da():
        fehlt.append("rustup toolchain install " + GNU)
    hinweise.append("GNU (ohne Administrator):\n        " + "\n        ".join(fehlt))
    return None, hinweise


def bauordner():
    """Wohin cargo baut.

    Unter Windows nicht in den Projektordner, wenn dessen Pfad ein
    Leerzeichen enthaelt: windres reicht den Pfad unzitiert an gcc weiter,
    und ein Ordner wie "OneDrive - HTL-Rankweil" wird dort zur Option '-\\'.
    Der Bau bricht dann mitten in tauri-build ab.
    """
    if sys.platform == "win32" and " " in HIER:
        ziel = os.path.join(tempfile.gettempdir(), "slidewright-target")
        if " " in ziel:
            return None             # auch das hilft nicht, dann eben so
        return ziel
    return None


def cargo(args, titel, kette):
    sagen(titel + " …")
    befehl = ["cargo"]
    if kette == "gnu":
        befehl.append("+" + GNU)
    umgebung = dict(os.environ)
    ordner = bauordner()
    if ordner:
        umgebung["CARGO_TARGET_DIR"] = ordner
    ergebnis = subprocess.run(befehl + args, cwd=HIER, env=umgebung)
    if ergebnis.returncode != 0:
        sagen("Fehlgeschlagen. Die Meldungen von cargo stehen oben.")
        sys.exit(ergebnis.returncode)


def zielordner():
    return bauordner() or os.path.join(HIER, "target")


def main():
    p = argparse.ArgumentParser(description="Slidewright-Werkstatt als Programm bauen.")
    p.add_argument("--pruefen", action="store_true", help="nur uebersetzen")
    p.add_argument("--starten", action="store_true", help="bauen und starten")
    a = p.parse_args()

    kette, hinweise = werkzeugkette()
    if kette is None:
        sagen("Es fehlt noch etwas:")
        for m in hinweise:
            print("   *  " + m)
        sagen("Bis dahin tut es host/lokal/werkstatt.py - dieselbe Oberflaeche,")
        sagen("nur in einem Fenster von Edge statt in einem eigenen Programm.")
        return 1

    sagen("Werkzeugkette: " + kette)
    if bauordner():
        # Nicht verschweigen: Wer die .exe sucht, findet sie sonst nicht
        sagen("Bauordner: " + bauordner() +
              "  (der Projektpfad enthaelt ein Leerzeichen)")

    # Symbole sind erzeugt, nicht eingecheckt
    if not os.path.isfile(os.path.join(HIER, "icons", "icon.ico")):
        sagen("Symbole erzeugen …")
        subprocess.run([sys.executable, os.path.join(HIER, "symbole_erzeugen.py")], check=True)

    if a.pruefen:
        cargo(["check"], "uebersetzen", kette)
        sagen("Uebersetzt. Nichts gepackt (--pruefen).")
        return 0

    if a.starten:
        cargo(["run", "--release"], "bauen und starten", kette)
        return 0

    # Installer braucht die Tauri-CLI; ohne sie wenigstens die .exe
    hat_cli = subprocess.run(["cargo", "tauri", "--version"],
                             capture_output=True).returncode == 0
    if hat_cli:
        cargo(["tauri", "build"], "Installer bauen", kette)
        sagen("Fertig. Die Pakete liegen in:")
        sagen("   " + os.path.join(zielordner(), "release", "bundle"))
    else:
        cargo(["build", "--release"], "Programm bauen", kette)
        exe = os.path.join(zielordner(), "release", "slidewright-werkstatt.exe")
        sagen("Fertig: " + exe)
        sagen("Fuer einen Installer zusaetzlich:  cargo install tauri-cli --version ^2")
        sagen("und dann dieses Skript noch einmal.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
