"""endung.py -- Die Endung .slidewright in Windows anmelden (nur fuer diesen Benutzer).

Ein Doppelklick auf <Vortrag>.slidewright soll Slidewright mit diesem Vortrag
oeffnen (Nutzer, 2. Dezember 2026; Plan des architekt, Scheibe F).

- Nur HKCU\\Software\\Classes, keine Adminrechte, kein Installer.
- Nur mit Zustimmung: ein Schalter in den Einstellungen (einstellungen.json,
  "endung"). Ausgeschaltet wird abgemeldet.
- Der Befehl zeigt auf genau diesen Programmordner. Beim Start prueft die
  Werkstatt, ob er noch stimmt (der Ordner wurde verschoben, ein neues Zip
  ausgepackt), und schreibt ihn neu - aber sie nimmt nie einer anderen,
  noch vorhandenen Slidewright-Kopie die Endung weg, ausser auf Klick.
- Gehoert die Endung einem fremden Programm (kein Merkmal SlidewrightWurzel),
  bleibt sie unberuehrt.
- Im Pruefmodus geht alles unter HKCU\\Software\\SlidewrightPruefung\\Classes -
  Windows sieht das nie, die Pruefung kann es lesen.

Reines Python (winreg, ctypes), keine fremde Bibliothek.
"""

import os
import struct
import sys
import zlib

ENDUNG = ".slidewright"
PROGID = "Slidewright.Vortrag"
MERKMAL = "SlidewrightWurzel"
BESCHREIBUNG = "Slidewright-Vortrag"
AN = os.name == "nt"
BASIS = r"Software\Classes"
PRUEF_BASIS = r"Software\SlidewrightPruefung\Classes"

if AN:
    import winreg


class EndungFehler(Exception):
    pass


def _basis(pruefmodus):
    return PRUEF_BASIS if pruefmodus else BASIS


def befehl(wurzel, python=None):
    """Die Befehlszeile fuer „oeffnen“. Portabel: das mitgelieferte pythonw;
    sonst das pythonw neben dem laufenden Python (Entwicklung)."""
    wurzel = os.path.abspath(wurzel)
    py = os.path.join(wurzel, "python", "pythonw.exe")
    if not os.path.isfile(py):
        py = python or sys.executable
        neben = os.path.join(os.path.dirname(py), "pythonw.exe")
        if os.path.isfile(neben):
            py = neben
    for teil in (py, wurzel):
        if '"' in teil or "%" in teil:
            raise EndungFehler("Der Programmordner hat ein Zeichen, das in einem Befehl nicht geht (\" oder %).")
    skript = os.path.join(wurzel, "host", "lokal", "werkstatt.py")
    return '"%s" -B "%s" --oeffnen "%%1"' % (py, skript)


def _lesen(schluessel, name=""):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, schluessel) as k:
            return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return None


def stand(wurzel, pruefmodus=False):
    """{"stand": aus|an|anderes|fremd, "wurzel": ...}

    an:      angemeldet, zeigt auf diesen Programmordner
    anderes: angemeldet fuer eine andere Slidewright-Kopie (wurzel, ob es sie noch gibt)
    fremd:   die Endung gehoert einem anderen Programm
    aus:     nicht angemeldet"""
    if not AN:
        return {"stand": "aus", "moeglich": False}
    b = _basis(pruefmodus)
    progid = _lesen(b + "\\" + ENDUNG)
    if progid is None:
        # Auch maschinenweit (HKLM, zusammengefuehrt in HKCR) - eine Anmeldung
        # fuer diesen Benutzer wuerde sie ueberdecken (sicherheits-pruefer 0.12.0, N6)
        if not pruefmodus:
            try:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, ENDUNG) as k:
                    fremd = winreg.QueryValueEx(k, "")[0]
                if fremd and fremd != PROGID:
                    return {"stand": "fremd", "moeglich": True}
            except OSError:
                pass
        if _lesen(b + "\\" + PROGID) is not None and not isinstance(_lesen(b + "\\" + PROGID, MERKMAL), str):
            return {"stand": "fremd", "moeglich": True}
        return {"stand": "aus", "moeglich": True}
    if progid != PROGID:
        return {"stand": "fremd", "moeglich": True}
    dort = _lesen(b + "\\" + PROGID, MERKMAL)
    if not isinstance(dort, str):
        return {"stand": "fremd", "moeglich": True}
    gleich = os.path.normcase(os.path.abspath(dort)) == os.path.normcase(os.path.abspath(wurzel))
    if gleich and _lesen(b + "\\" + PROGID + r"\shell\open\command") == befehl(wurzel):
        return {"stand": "an", "moeglich": True, "wurzel": dort}
    if gleich:
        return {"stand": "anderes", "moeglich": True, "wurzel": dort, "gibt_es": False}
    gibt_es = os.path.isfile(os.path.join(dort, "host", "lokal", "werkstatt.py"))
    return {"stand": "anderes", "moeglich": True, "wurzel": dort, "gibt_es": gibt_es}


def _setzen(schluessel, werte):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, schluessel, 0, winreg.KEY_WRITE) as k:
        for name, wert in werte.items():
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, wert)


def _loeschen(schluessel):
    """Einen Schluessel samt Unterschluesseln."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, schluessel, 0,
                            winreg.KEY_READ | winreg.KEY_WRITE) as k:
            while True:
                try:
                    kind = winreg.EnumKey(k, 0)
                except OSError:
                    break
                _loeschen(schluessel + "\\" + kind)
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, schluessel)
    except FileNotFoundError:
        pass


def _bekannt_geben(pruefmodus):
    """Dem Explorer sagen, dass sich Zuordnungen geaendert haben."""
    if pruefmodus or not AN:
        return
    try:
        import ctypes
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)   # SHCNE_ASSOCCHANGED
    except (AttributeError, OSError):
        pass


def anmelden(wurzel, symbol=None, uebernehmen=False, pruefmodus=False):
    """Meldet die Endung fuer diesen Programmordner an. Gibt den neuen Stand.

    uebernehmen: auch einer anderen, noch vorhandenen Slidewright-Kopie die
    Endung wegnehmen (nur auf einen Klick des Nutzers). Einem fremden
    Programm wird sie nie weggenommen."""
    if not AN:
        raise EndungFehler("Die Endung laesst sich nur unter Windows anmelden.")
    jetzt = stand(wurzel, pruefmodus)
    if jetzt["stand"] == "fremd":
        raise EndungFehler(".slidewright gehoert schon einem anderen Programm - die Zuordnung bleibt.")
    if jetzt["stand"] == "anderes" and jetzt.get("gibt_es") and not uebernehmen:
        return jetzt
    b = _basis(pruefmodus)
    cmd = befehl(wurzel)
    _setzen(b + "\\" + PROGID, {"": BESCHREIBUNG, MERKMAL: os.path.abspath(wurzel)})
    _setzen(b + "\\" + PROGID + r"\shell\open\command", {"": cmd})
    if symbol:
        _setzen(b + "\\" + PROGID + r"\DefaultIcon", {"": '"%s",0' % symbol})
    _setzen(b + "\\" + ENDUNG, {"": PROGID})
    _bekannt_geben(pruefmodus)
    return stand(wurzel, pruefmodus)


def abmelden(wurzel=None, pruefmodus=False):
    """Nimmt die eigene Anmeldung weg - nie die eines fremden Programms.
    Mit wurzel nur, wenn sie auf diesen Programmordner zeigt."""
    if not AN:
        return {"stand": "aus", "moeglich": False}
    b = _basis(pruefmodus)
    jetzt = stand(wurzel or "", pruefmodus)
    if jetzt["stand"] in ("aus", "fremd"):
        return jetzt
    if wurzel is not None and jetzt["stand"] == "anderes" and jetzt.get("gibt_es"):
        return jetzt
    _loeschen(b + "\\" + ENDUNG)
    _loeschen(b + "\\" + PROGID)
    _bekannt_geben(pruefmodus)
    return stand(wurzel or "", pruefmodus)


def beim_start(wurzel, gewollt, symbol=None, pruefmodus=False):
    """Beim Start: Ist die Endung gewollt, aber zeigt sie nicht (mehr) hierher,
    wird sie neu geschrieben - ausser eine andere, vorhandene Kopie hat sie.
    Nie, wenn sie nicht gewollt ist. Fehler sind still (Start geht vor)."""
    if not gewollt or not AN:
        return None
    try:
        jetzt = stand(wurzel, pruefmodus)
        if jetzt["stand"] == "an" or jetzt["stand"] == "fremd":
            return jetzt
        if jetzt["stand"] == "anderes" and jetzt.get("gibt_es"):
            return jetzt
        return anmelden(wurzel, symbol=symbol, pruefmodus=pruefmodus)
    except (OSError, EndungFehler):
        return None


# --- Das Dokumentsymbol: aus Python gezeichnet, wie die Symbole von Tauri ---

KUPFER = (224, 108, 58)
DUNKEL = (27, 12, 4)
HELL = (253, 236, 226)


def _zeichnen(kante):
    """Ein Blatt mit umgeknickter Ecke, darauf eine Buehne mit Balken -
    Kupfer, die Farbe der Werkstatt."""
    links, rechts = kante * 0.16, kante * 0.84
    oben, unten = kante * 0.06, kante * 0.94
    ecke = kante * 0.26
    bild = []
    for y in range(kante):
        zeile = []
        for x in range(kante):
            if not (links <= x <= rechts and oben <= y <= unten):
                zeile.append((0, 0, 0, 0))
                continue
            # Umgeknickte Ecke oben rechts
            if x > rechts - ecke and y < oben + ecke:
                if (x - (rechts - ecke)) > (y - oben):
                    zeile.append((0, 0, 0, 0))
                else:
                    zeile.append(HELL + (255,))
                continue
            farbe = KUPFER
            bx0, bx1 = links + kante * 0.10, rechts - kante * 0.10
            if bx0 <= x <= bx1 and kante * 0.46 <= y <= kante * 0.53:
                farbe = DUNKEL
            elif bx0 <= x <= bx1 - kante * 0.14 and kante * 0.60 <= y <= kante * 0.65:
                farbe = HELL
            elif bx0 <= x <= bx1 - kante * 0.26 and kante * 0.71 <= y <= kante * 0.76:
                farbe = HELL
            zeile.append(farbe + (255,))
        bild.append(zeile)
    return bild


def _png(bild):
    kante = len(bild)
    roh = b"".join(b"\x00" + bytes(v for p in zeile for v in p) for zeile in bild)

    def block(art, daten):
        return (struct.pack(">I", len(daten)) + art + daten +
                struct.pack(">I", zlib.crc32(art + daten) & 0xFFFFFFFF))

    return (b"\x89PNG\r\n\x1a\n"
            + block(b"IHDR", struct.pack(">IIBBBBB", kante, kante, 8, 6, 0, 0, 0))
            + block(b"IDAT", zlib.compress(roh, 9))
            + block(b"IEND", b""))


def symbol_bytes(groessen=(16, 32, 48, 256)):
    """ICO mit eingebetteten PNGs (seit Vista zulaessig)."""
    bilder = [_png(_zeichnen(g)) for g in groessen]
    kopf = struct.pack("<HHH", 0, 1, len(bilder))
    versatz = len(kopf) + 16 * len(bilder)
    eintraege = b""
    for g, daten in zip(groessen, bilder):
        eintraege += struct.pack("<BBBBHHII", 0 if g >= 256 else g, 0 if g >= 256 else g,
                                 0, 0, 1, 32, len(daten), versatz)
        versatz += len(daten)
    return kopf + eintraege + b"".join(bilder)


def symbol_ablegen(ordner):
    """Legt das Symbol in den Benutzerordner von Slidewright (nie ins Programm)."""
    os.makedirs(ordner, exist_ok=True)                          # ablage: kein Projekt (Benutzerordner)
    ziel = os.path.join(ordner, "vortrag.ico")
    daten = symbol_bytes()
    try:
        with open(ziel, "rb") as f:
            if f.read() == daten:
                return ziel
    except OSError:
        pass
    import tempfile
    fd, neu = tempfile.mkstemp(dir=ordner, prefix="vortrag.", suffix=".neu")   # ablage: kein Projekt (Benutzerordner), exklusiv (N5)
    with os.fdopen(fd, "wb") as f:    # ablage: kein Projekt (Benutzerordner)
        f.write(daten)
    os.replace(neu, ziel)                                       # ablage: kein Projekt (Benutzerordner)
    return ziel


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Die Endung .slidewright fuer diesen Benutzer an- oder abmelden.")
    p.add_argument("tun", choices=("stand", "an", "ab"))
    a = p.parse_args()
    w = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    print({"stand": stand, "an": lambda x: anmelden(x, uebernehmen=True), "ab": abmelden}[a.tun](w))
