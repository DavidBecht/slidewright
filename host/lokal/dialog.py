"""dialog.py -- Der Auswahldialog des Betriebssystems, ohne tkinter.

    python dialog.py ordner|datei [titel]      # schreibt den Pfad nach stdout

Laeuft als eigener, kurzlebiger Prozess (werkstatt.py ruft ihn so): Ein
Dialog gehoert einem Thread mit eigener Nachrichtenschleife, und dieser
Dienst beantwortet Anfragen in vielen. Stirbt der Dialog, reisst er den
Dienst nicht mit.

Unter Windows der Dialog des Explorers (IFileOpenDialog ueber COM, nur mit
ctypes - keine fremde Bibliothek). Das ist derselbe Dialog wie in jedem
anderen Programm, mit Schnellzugriff und Suche. Das Python der portablen
Fassung (embeddable) bringt kein tkinter mit; deshalb ist tkinter hier nur
der Rueckfall, fuer Linux und macOS.

Rueckgabewert 0 mit Pfad, 0 ohne Ausgabe bei Abbruch, 2 wenn es gar
keinen Dialog gab.
"""

import ctypes
import os
import sys


# ------------------------------------------------------------ Windows (COM)

class _GUID(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16),
                ("d", ctypes.c_ubyte * 8)]

    def __init__(self, text):
        super().__init__()
        ctypes.oledll.ole32.CLSIDFromString(ctypes.c_wchar_p(text), ctypes.byref(self))


CLSID_FILE_OPEN_DIALOG = "{DC1C5A9C-E88A-4DDE-A5A1-60F82A20AEF7}"
IID_IFILE_OPEN_DIALOG = "{D57C7288-D4AD-4768-BE02-9D969532D960}"

FOS_PICKFOLDERS = 0x20
FOS_FORCEFILESYSTEM = 0x40
FOS_PATHMUSTEXIST = 0x800
FOS_FILEMUSTEXIST = 0x1000
SIGDN_FILESYSPATH = 0x80058000 - 0x100000000       # als vorzeichenbehaftete Zahl
ABGEBROCHEN = 0x800704C7 - 0x100000000             # HRESULT_FROM_WIN32(ERROR_CANCELLED)

# Die Stellen in der Methodentabelle. IUnknown 0-2, IModalWindow::Show 3,
# dann IFileDialog in der Reihenfolge von shobjidl.h.
SHOW, SET_OPTIONS, GET_OPTIONS, SET_TITLE, GET_RESULT = 3, 9, 10, 17, 20
RELEASE = 2
ITEM_GET_DISPLAY_NAME = 5


def _methode(zeiger, stelle, *argtypes):
    """Die Methode Nummer `stelle` eines COM-Objekts als aufrufbare Funktion."""
    tabelle = ctypes.cast(zeiger, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    art = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *argtypes)
    f = art(tabelle[stelle])
    return lambda *a: f(zeiger, *a)


def _freigeben(zeiger):
    if zeiger:
        _methode(zeiger, RELEASE)()


def windows(art, titel=None, nur_bauen=False):
    """Pfad, None (abgebrochen). Wirft OSError, wenn COM nicht will.

    nur_bauen: den Dialog anlegen und einstellen, aber nicht zeigen - fuer
    die Pruefung, dass Tabelle und Kennungen stimmen."""
    ole32 = ctypes.oledll.ole32
    ole32.CoInitializeEx(None, 0x2)                  # COINIT_APARTMENTTHREADED
    dlg = ctypes.c_void_p()
    try:
        ole32.CoCreateInstance(ctypes.byref(_GUID(CLSID_FILE_OPEN_DIALOG)), None, 1,  # INPROC_SERVER
                               ctypes.byref(_GUID(IID_IFILE_OPEN_DIALOG)), ctypes.byref(dlg))
        optionen = ctypes.c_uint32()
        _pruefen(_methode(dlg, GET_OPTIONS, ctypes.POINTER(ctypes.c_uint32))(ctypes.byref(optionen)))
        neu = optionen.value | FOS_FORCEFILESYSTEM | FOS_PATHMUSTEXIST
        neu |= FOS_PICKFOLDERS if art == "ordner" else FOS_FILEMUSTEXIST
        _pruefen(_methode(dlg, SET_OPTIONS, ctypes.c_uint32)(neu))
        _pruefen(_methode(dlg, SET_TITLE, ctypes.c_wchar_p)(
            titel or ("Ordner wählen" if art == "ordner" else "Datei wählen")))
        if nur_bauen:
            return None
        # Das Fenster, das gerade vorn ist - die Werkstatt -, wird Besitzer:
        # Der Dialog erscheint davor und nicht irgendwo dahinter
        besitzer = ctypes.windll.user32.GetForegroundWindow()
        hr = _methode(dlg, SHOW, ctypes.c_void_p)(besitzer)
        if hr == ABGEBROCHEN:
            return None
        _pruefen(hr)
        item = ctypes.c_void_p()
        _pruefen(_methode(dlg, GET_RESULT, ctypes.POINTER(ctypes.c_void_p))(ctypes.byref(item)))
        try:
            text = ctypes.c_wchar_p()
            _pruefen(_methode(item, ITEM_GET_DISPLAY_NAME, ctypes.c_long,
                              ctypes.POINTER(ctypes.c_wchar_p))(SIGDN_FILESYSPATH, ctypes.byref(text)))
            pfad = text.value
            ole32.CoTaskMemFree(text)
            return pfad or None
        finally:
            _freigeben(item)
    finally:
        _freigeben(dlg)
        ole32.CoUninitialize()


def _pruefen(hr):
    if hr < 0:
        raise OSError("COM-Fehler 0x%08X" % (hr & 0xFFFFFFFF))


# ------------------------------------------------------------- Rueckfall Tk

def tk(art, titel=None):
    import tkinter
    import tkinter.filedialog
    w = tkinter.Tk()
    w.withdraw()
    w.attributes("-topmost", True)
    if art == "ordner":
        p = tkinter.filedialog.askdirectory(title=titel or "Ordner wählen")
    else:
        p = tkinter.filedialog.askopenfilename(title=titel or "Datei wählen")
    w.destroy()
    return p or None


def waehlen(art, titel=None):
    """Pfad oder None. Wirft RuntimeError, wenn es gar keinen Dialog gibt."""
    if art not in ("ordner", "datei"):
        raise ValueError("art: ordner oder datei")
    if os.name == "nt":
        try:
            return windows(art, titel)
        except OSError:
            pass                                   # dann eben Tk
    try:
        return tk(art, titel)
    except Exception as e:                         # noqa: BLE001 - kein Tk, kein Bildschirm
        raise RuntimeError("Kein Auswahldialog verfuegbar (%s)." % type(e).__name__)


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("ordner", "datei"):
        sys.stderr.write("Aufruf: dialog.py ordner|datei [titel]\n")
        return 2
    try:
        pfad = waehlen(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    except RuntimeError as e:
        sys.stderr.write(str(e) + "\n")
        return 2
    if pfad:
        sys.stdout.buffer.write(pfad.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
