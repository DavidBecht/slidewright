"""protokoll.py -- Was in der Werkstatt passiert, fuer den, der sie benutzt.

Entschieden am 28. November 2026 (Nutzer): ein Protokoll, aus dem sich
Fehler finden und ablesen laesst, wie Slidewright benutzt wird - welche
Knoepfe oft, welche nie, wo Runden scheitern.

**Es verlaesst den Rechner nie.** Kein Dienst, keine Uebertragung, kein
Zaehler fuer uns ("Kein Dienst" gilt). Es liegt im Benutzerordner von
Slidewright, eine Datei je Tag (`protokoll/JJJJ-MM-TT.jsonl`), und was
aelter als 30 Tage ist, wird beim Start geloescht. Abschaltbar in den
Einstellungen; wer es weitergeben will, schickt die Dateien selbst.

**Kein Inhalt** - das ist die Pforte, nicht die Hoffnung, dass jeder
Aufrufer aufpasst. Ein Ereignis hat eine Art aus einer festen Liste und nur
Felder, deren Werte Zahlen, Wahrheitswerte oder kurze Kennungen sind
(`[a-z0-9_.>-]`). Freitext gibt es nur fuer Fehlermeldungen, und der geht
durch `entschaerfen`: Pfade, Schluessel, Adressen, Token und alles in
Anfuehrungszeichen werden ersetzt. Nie im Protokoll: Prompt, Antwort,
Folientext, Dateiinhalt, Dateinamen aus dem Projekt, der Projektpfad.
"""

import datetime
import json
import os
import re
import secrets
import threading
import time
import traceback

TAGE = 30
TAG_MAX = 5_000_000            # Bytes je Tag - danach nur noch ein Vermerk
TEXT_MAX = 300
LISTE_MAX = 20
DATEI = re.compile(r"^(\d{4}-\d{2}-\d{2})\.jsonl$")
KENNUNG = re.compile(r"^[a-z0-9_.>:\-]{1,80}$")
FELD = re.compile(r"^[a-z][a-z0-9_]{0,30}$")

# Welche Arten es gibt und welche Felder Freitext (entschaerft) sein duerfen.
# Alles andere: Zahl, Wahrheitswert, None oder Kennung.
ARTEN = {
    # aus dem Dienst
    "start": set(), "ende": {"grund"}, "http_fehler": {"nachricht"}, "ausnahme": {"nachricht", "stapel"},
    "runde": {"fehler"}, "probelauf": set(), "schreiben": set(), "projekt": set(), "update": set(),
    "desktop": set(),
    # aus der Oberflaeche (ueber /api/protokoll, nur diese)
    "klick": set(), "taste": set(), "ui_fehler": {"nachricht", "stapel"}, "meldung": {"nachricht"},
    "karte": set(), "bau": set(), "ansicht": set(),
}
AUS_OBERFLAECHE = {"klick", "taste", "ui_fehler", "meldung", "karte", "bau", "ansicht"}

_SPERRE = threading.Lock()
LAUF = secrets.token_hex(4)    # ein Start des Dienstes - so lassen sich Sitzungen trennen
_ordner = None
_an = True
_voll = set()


def einrichten(ordner, an=True):
    """Wohin und ob. Raeumt dabei auf, was aelter als TAGE ist."""
    global _ordner, _an
    _ordner = os.path.join(ordner, "protokoll")
    _an = bool(an)
    aufraeumen()


def anschalten(an):
    global _an
    _an = bool(an)


def ist_an():
    return _an and _ordner is not None


def ordner():
    return _ordner


def aufraeumen(heute=None):
    """Loescht Tagesdateien, die aelter als TAGE sind. Nur Dateien mit
    genau dem Namensmuster, nie etwas anderes im Ordner."""
    if not _ordner:
        return 0
    heute = heute or datetime.date.today()
    weg = 0
    try:
        namen = os.listdir(_ordner)
    except OSError:
        return 0
    for name in namen:
        m = DATEI.match(name)
        if not m:
            continue
        try:
            tag = datetime.date.fromisoformat(m.group(1))
        except ValueError:
            continue
        if (heute - tag).days >= TAGE:
            try:
                os.remove(os.path.join(_ordner, name))       # ablage: kein Projekt (Benutzerordner)
                weg += 1
            except OSError:
                pass
    return weg


# Dateinamen, die zur Werkstatt selbst gehoeren und lesbar bleiben duerfen
# (Stapel, eigene Meldungen) - jeder andere Name mit Endung wird <datei>
EIGENE_DATEIEN = {
    "folien.js", "eigen.css", "thema.css", "index.html", "bilder.js", "readme.md", "stil.css", "vortrag.js", "helfer.js",
    "bauteile.js", "werkstatt.js", "host.js", "ki.js", "bau.js", "protokoll.js", "huelle.js", "huelle.html",
    "folien_quelle.js", "schaufenster.html", "einstellungen.json", "chat.json", "quellen.json",
    "projekte.json", "werkstatt.json", "werkstatt.log",
}
try:
    EIGENE_DATEIEN |= {n.lower() for n in os.listdir(os.path.dirname(os.path.abspath(__file__)))
                       if n.endswith(".py")}
except OSError:
    pass


def _datei(m):
    return m.group(0) if m.group(0).lower() in EIGENE_DATEIEN else "<datei>"


_ERSETZEN = [
    (re.compile(r"sk-ant-[A-Za-z0-9_\-]+"), "<schluessel>"),
    (re.compile(r"(?i)\b(t|token|geheim)=[A-Za-z0-9_\-%]+"), r"\1=<token>"),
    (re.compile(r"[\w.+\-]+@[\w\-]+\.[\w.\-]+"), "<mail>"),
    (re.compile(r"https?://(?:127\.0\.0\.1|localhost)(?::\d+)?/[^\s\"'<>]*"), "<lokal>"),
    # Laufwerk und Netzwerk bis zum Ende der Zeile oder einem Trenner -
    # Pfade unter OneDrive haben Leerzeichen (sicherheits-pruefer, M3)
    (re.compile(r"(?i)(?<![\w])[a-z]:[\\/][^\n:,;)\"'<>|]*"), "<pfad>"),
    (re.compile(r"\\\\[^\n:,;)\"'<>|]+"), "<pfad>"),
    (re.compile(r"%[A-Za-z_]+%[^\n:,;)\"'<>|]*"), "<pfad>"),
    (re.compile(r"„[^“\n]{0,2000}“"), "„…“"),
    (re.compile(r"\"[^\"\n]{0,2000}\""), "\"…\""),
    (re.compile(r"'[^'\n]{0,2000}'"), "'…'"),
    # Jedes Wort mit / oder \ ist ein Pfad (auch relativ, auch /c/Users/...)
    (re.compile(r"[^\s\"'<>|]*[\\/][^\s\"'<>|]*"), "<pfad>"),
    (re.compile(r"(?<![\w<])[\w\-]+\.[A-Za-z][A-Za-z0-9]{0,4}\b"), _datei),
]


def entschaerfen(text):
    """Freitext ohne Pfade, Schluessel, Adressen, Token und Zitiertes."""
    if not isinstance(text, str):
        text = str(text)
    text = "".join(c if c.isprintable() or c == "\n" else " " for c in text[:4000])
    for muster, ersatz in _ERSETZEN:
        text = muster.sub(ersatz, text)
    return text[:TEXT_MAX]


def _wert(v, frei):
    if v is None or isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v if v == v and abs(v) < 1e15 else None
    if isinstance(v, str):
        if frei:
            return entschaerfen(v)
        v = v.strip().lower()
        return v if KENNUNG.match(v) else None
    if isinstance(v, (list, tuple)):
        aus = [_wert(x, False) for x in list(v)[:LISTE_MAX]]
        return [x for x in aus if x is not None and not isinstance(x, list)]
    return None


def bereinigt(art, felder):
    """Das Ereignis, wie es gespeichert wuerde - oder None, wenn die Art
    unbekannt ist. Felder mit unbrauchbarem Namen oder Wert fallen weg."""
    if art not in ARTEN:
        return None
    frei = ARTEN[art]
    e = {}
    for k, v in list((felder or {}).items())[:30]:
        if not isinstance(k, str) or not FELD.match(k) or k in ("zeit", "art", "lauf"):
            continue
        w = _wert(v, k in frei)
        if w is not None:
            e[k] = w
    return e


def ereignis(art, **felder):
    """Ein Ereignis ins Protokoll von heute. Wirft nie - ein Protokoll, das
    die Werkstatt anhaelt, waere schlimmer als keines."""
    try:
        if not ist_an():
            return False
        e = bereinigt(art, felder)
        if e is None:
            return False
        zeile = json.dumps(dict({"zeit": time.strftime("%Y-%m-%dT%H:%M:%S"), "art": art, "lauf": LAUF}, **e),
                           ensure_ascii=False, separators=(",", ":"))
        tag = time.strftime("%Y-%m-%d")
        with _SPERRE:
            os.makedirs(_ordner, exist_ok=True)          # ablage: kein Projekt (Benutzerordner)
            pfad = os.path.join(_ordner, tag + ".jsonl")
            try:
                groesse = os.path.getsize(pfad)
            except OSError:
                groesse = 0
            if groesse > TAG_MAX:
                if tag in _voll:
                    return False
                _voll.add(tag)
                zeile = json.dumps({"zeit": time.strftime("%Y-%m-%dT%H:%M:%S"), "art": "ende",
                                    "lauf": LAUF, "grund": "Protokoll fuer heute voll"})
            with open(pfad, "a", encoding="utf-8") as f:  # ablage: kein Projekt (Benutzerordner)
                f.write(zeile + "\n")
        return True
    except Exception:                                    # noqa: BLE001
        return False


def stapel(fehler=None):
    """Der Stapel einer Ausnahme: nur Dateiname, Zeile, Funktion - kein
    Pfad, keine Werte."""
    tb = fehler.__traceback__ if fehler is not None else None
    if tb is None:
        return ""
    teile = []
    for rahmen in traceback.extract_tb(tb)[-8:]:
        teile.append("%s:%s %s" % (os.path.basename(rahmen.filename), rahmen.lineno, rahmen.name))
    return " < ".join(reversed(teile))


def ausnahme(ort, fehler):
    """Eine Ausnahme, die niemand erwartet hat: Typ, entschaerfte Meldung,
    Stapel ohne Pfade."""
    try:                                   # nie werfen - sonst stirbt die Runde (N8)
        return ereignis("ausnahme", ort=ort, typ=type(fehler).__name__.lower(),
                        nachricht=str(fehler), stapel=stapel(fehler))
    except Exception:                      # noqa: BLE001
        return False


def aus_oberflaeche(liste):
    """Was die Oberflaeche schickt: nur ihre Arten, hoechstens 200 auf
    einmal. Liefert, wie viele genommen wurden."""
    n = 0
    if not isinstance(liste, list):
        return 0
    for e in liste[:200]:
        if isinstance(e, dict) and e.get("art") in AUS_OBERFLAECHE:
            felder = {k: v for k, v in e.items() if k != "art"}
            if ereignis(e["art"], **felder):
                n += 1
    return n
