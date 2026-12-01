"""unterlagen.py -- Unterlagen und Vorlagen eines Vortrags verwalten.

Unterlagen sind das Material, aus dem ein Vortrag entsteht: Skripten,
Quelltext, Messdaten, Notizen. Vorlagen sind andere Vortraege, die als
Vorbild dienen.

Hier steht nur das Rechnen - Dateien finden, Text zaehlen, Einstellungen
lesen und schreiben. Kein Server, kein Netz, kein Modell. Das macht diese
Datei fuer sich pruefbar, und `pruefe_unterlagen.py` tut das auch.

**Warum hier gezaehlt wird:** Harte Regel 6 sagt, dass vor dem Senden auf
dem Bildschirm steht, was gesendet wird. Dafuer braucht die Oberflaeche eine
ehrliche Zahl, und zwar bevor je ein Modell gerufen wird. Deshalb entsteht
dieser Teil zuerst und ganz ohne KI.
"""

import io
import json
import os

import ablage as A

# Was als Text gilt. Alles andere wird aufgelistet, aber nicht gelesen -
# ein PDF oder ein Bild in den Prompt zu kippen hilft niemandem.
TEXTARTEN = {
    ".md", ".txt", ".rst", ".adoc", ".org",
    ".c", ".h", ".cpp", ".hpp", ".py", ".js", ".ts", ".jsx", ".tsx",
    ".rs", ".go", ".java", ".cs", ".rb", ".php", ".sh", ".ps1",
    ".html", ".css", ".svg", ".xml", ".json", ".yaml", ".yml", ".toml",
    ".ini", ".cfg", ".csv", ".tsv", ".sql", ".asm", ".s", ".make",
}

# Ordner, die nie jemand als Unterlage meint
UEBERGEHEN = {
    ".git", ".svn", ".hg", "node_modules", "__pycache__", ".venv", "venv",
    "target", "dist", "build", "bau", ".slidewright", ".vs", ".vscode",
    ".idea", "Debug", "Release",
}

MAX_DATEIEN = 300        # je Unterlage
MAX_ZEICHEN_DATEI = 200_000

EINSTELLUNGSDATEI = "werkstatt.json"
# Der Chat gehoert nicht in eine Datei, die mit dem Vortrag weitergeht:
# Er steht in .slidewright/ (fuer git ignoriert), neben den Schnappschuessen.
# Eine alte werkstatt.json mit "chat" wird beim Lesen uebernommen.
CHATDATEI = os.path.join(".slidewright", "chat.json")
LEER = {"version": 1, "unterlagen": [], "vorlagen": [], "chat": []}

# Der Chatverlauf: je Runde Folie, Wunsch, Antwort, Ergebnis, Zeit. Keine
# Diffs, keine Vorschlaege - ein alter Vorschlag soll nach dem Laden nicht
# mehr uebernommen werden koennen. Gekappt, damit die Datei lesbar bleibt.
CHAT_MAX = 200
CHAT_TEXT = 4000
CHAT_ROH = 200000          # eine aufgehobene Antwort (werkstatt.js ROH_MAX)
ROH_ANZAHL = 5             # so viele davon bleiben im Verlauf


# --------------------------------------------------------------- Pfade

def kuerzen(pfad, wurzel):
    """Relativ zur Slidewright-Wurzel, wenn er darunter liegt.

    Damit bleibt werkstatt.json uebertragbar: Ein Vortrag, der neben
    kern/ liegt, zeigt nicht auf C:\\Users\\irgendwer.
    """
    pfad = os.path.abspath(pfad)
    try:
        rel = os.path.relpath(pfad, wurzel)
    except ValueError:
        return pfad                      # anderes Laufwerk
    if rel.startswith(".."):
        return pfad
    return rel.replace(os.sep, "/")


def auffuellen(pfad, wurzel):
    """Die Umkehrung von kuerzen()."""
    if os.path.isabs(pfad):
        return os.path.normpath(pfad)
    return os.path.normpath(os.path.join(wurzel, pfad))


# -------------------------------------------------------- Einstellungen

def einstellungen_lesen(vortragsordner):
    """werkstatt.json des Vortrags, oder eine leere Fassung.

    Eine kaputte Datei wirft nicht - sie ist kein Grund, die Werkstatt
    nicht zu oeffnen. Was nicht lesbar ist, gilt als nicht vorhanden.
    """
    daten = _json_lesen(os.path.join(vortragsordner, EINSTELLUNGSDATEI))
    chat = _json_lesen(os.path.join(vortragsordner, CHATDATEI))
    if chat is not None:
        daten = dict(daten or {}, chat=chat.get("chat"))
    if daten is None:
        return json.loads(json.dumps(LEER))
    return saeubern(daten)


def _json_lesen(pfad):
    """Ein JSON-Objekt aus einer Datei - oder None, wenn es keins gibt."""
    if not os.path.isfile(pfad):
        return None
    try:
        with io.open(pfad, encoding="utf-8") as f:
            daten = json.load(f)
    except (ValueError, OSError):
        return None
    return daten if isinstance(daten, dict) else None


def saeubern(daten):
    """Nur, was wir kennen, und nur in der Form, die wir erwarten."""
    aus = {"version": 1, "unterlagen": [], "vorlagen": []}
    for eintrag in daten.get("unterlagen") or []:
        if isinstance(eintrag, dict) and isinstance(eintrag.get("pfad"), str):
            aus["unterlagen"].append({
                "pfad": eintrag["pfad"],
                "aktiv": bool(eintrag.get("aktiv", True)),
            })
    for eintrag in daten.get("vorlagen") or []:
        if isinstance(eintrag, dict) and isinstance(eintrag.get("pfad"), str):
            aus["vorlagen"].append({"pfad": eintrag["pfad"]})
    aus["chat"] = chat_saeubern(daten.get("chat"))
    return aus


GELESEN_MAX = 100


def gelesen_saeubern(liste):
    """Die Leseliste einer Runde: nur Art, Pfad, Zeichen, Grund."""
    aus = []
    for e in liste if isinstance(liste, list) else []:
        if not isinstance(e, dict) or e.get("art") not in ("liste", "lesen", "suchen", "abgelehnt"):
            continue
        z = e.get("zeichen")
        eintrag = {"art": e["art"], "pfad": str(e.get("pfad") or "")[:300],
                   "zeichen": z if isinstance(z, int) and not isinstance(z, bool) and z >= 0 else 0}
        if e.get("grund"):
            eintrag["grund"] = str(e.get("grund"))[:120]
        if e["art"] == "suchen" and isinstance(e.get("dateien"), list):
            eintrag["dateien"] = [str(d)[:300] for d in e["dateien"][:50]]
        aus.append(eintrag)
        if len(aus) >= GELESEN_MAX:
            break
    return aus


def chat_saeubern(liste):
    """Nur Runden in der erwarteten Form, nur die letzten CHAT_MAX."""
    aus = []
    for r in liste if isinstance(liste, list) else []:
        if not isinstance(r, dict):
            continue
        folie = r.get("folie")
        # 0: ohne Folie (ganzer Vortrag, oder die Folie wurde geloescht)
        if not isinstance(folie, int) or isinstance(folie, bool) or not 0 <= folie <= 10000:
            continue
        runde = {
            "folie": folie,
            "wunsch": str(r.get("wunsch") or "")[:CHAT_TEXT],
            "antwort": str(r.get("antwort") or "")[:CHAT_TEXT],
            "ergebnis": str(r.get("ergebnis") or "")[:200],
            "zeit": str(r.get("zeit") or "")[:40],
        }
        # Was das Modell dabei gelesen hat - Art, Pfad, Zeichen, nie Inhalt
        gelesen = gelesen_saeubern(r.get("gelesen"))
        if gelesen:
            runde["gelesen"] = gelesen
        # Die rohe Antwort einer abgelehnten Runde, fuer „Neu prüfen“ ohne
        # neue Anfrage (29. November 2026). Nur Text; die Oberflaeche prueft
        # sie wie jeden Vorschlag, bevor etwas geschrieben werden kann.
        roh = r.get("roh")
        if isinstance(roh, str) and 0 < len(roh) <= CHAT_ROH:
            runde["roh"] = roh
        # Eine Runde zum Arbeitsblatt (0.8.1) - sonst ist alles wie bei Folien
        if r.get("art") == "blatt":
            runde["art"] = "blatt"
            runde["folie"] = 0
            # Die Pruefung gegen die Quellen (0.11.0): Ergebnis als kurzer Satz
            # und was sie gelesen hat - Regel 6: die Liste bleibt bei der Runde
            if isinstance(r.get("pruefung"), str) and r["pruefung"]:
                runde["pruefung"] = r["pruefung"][:200]
            pg = gelesen_saeubern(r.get("pruefGelesen"))
            if pg:
                runde["pruefGelesen"] = pg
        aus.append(runde)
    # Nur die juengsten Rohfassungen behalten - sonst waechst chat.json mit
    # jeder Ablehnung um bis zu 120 000 Zeichen
    mit = [r for r in aus[-CHAT_MAX:] if "roh" in r]
    for r in mit[:-ROH_ANZAHL]:
        del r["roh"]
    return aus[-CHAT_MAX:]


def einstellungen_schreiben(vortragsordner, daten):
    """Schreibt den Chat nach .slidewright/chat.json - ueber ablage.py.

    werkstatt.json wird nicht mehr geschrieben (6a): Unterlagen sind jetzt
    das Projekt, Vorlagen die anderen Vortraege darin. Eine alte Datei wird
    noch gelesen, damit ihr Chat uebernommen wird. Fehlt "chat" in daten,
    bleibt der gespeicherte Verlauf stehen.
    """
    alt = einstellungen_lesen(vortragsordner)
    if not isinstance(daten, dict) or "chat" not in daten:
        return alt
    neu = saeubern(dict(alt, chat=daten["chat"]))
    A.schreiben(vortragsordner, CHATDATEI.replace(os.sep, "/"),
                json.dumps({"version": 1, "chat": neu["chat"]}, indent=2, ensure_ascii=False) + "\n")
    return neu


# ------------------------------------------------------------- Zaehlen

def ist_textart(pfad):
    return os.path.splitext(pfad)[1].lower() in TEXTARTEN


def zeichen_zaehlen(pfad):
    """Zeichen einer Textdatei. -1, wenn sie nicht lesbar ist.

    Gezaehlt wird nach dem Dekodieren, nicht in Bytes: Ein Umlaut ist ein
    Zeichen, und darauf kommt es an, wenn man abschaetzen will, was ein
    Modell davon haelt.
    """
    try:
        with io.open(pfad, encoding="utf-8", errors="replace") as f:
            return len(f.read(MAX_ZEICHEN_DATEI + 1))
    except OSError:
        return -1


def dateien_sammeln(pfad):
    """Die Textdateien unter einem Pfad, sortiert.

    Eine einzelne Datei ergibt eine Liste mit einem Eintrag. Ein Ordner
    wird durchlaufen, ohne in Build- und Werkzeugordner zu steigen.
    Liefert (liste, abgeschnitten).
    """
    if os.path.isfile(pfad):
        return ([pfad] if ist_textart(pfad) else []), False
    if not os.path.isdir(pfad):
        return [], False

    gefunden = []
    for ordner, unter, dateien in os.walk(pfad):
        unter[:] = sorted(u for u in unter
                          if u not in UEBERGEHEN and not u.startswith("."))
        for d in sorted(dateien):
            if ist_textart(d):
                gefunden.append(os.path.join(ordner, d))
                if len(gefunden) > MAX_DATEIEN:
                    return gefunden[:MAX_DATEIEN], True
    return gefunden, False


def bestand(einstellungen, wurzel):
    """Was tatsaechlich da ist, mit Zahlen.

    Das ist die Grundlage der Anzeige aus harter Regel 6. Darum steht hier
    auch, was *nicht* geht: ein Pfad, den es nicht mehr gibt, eine Datei,
    die zu gross ist. Eine Unterlage, die stillschweigend fehlt, ist
    schlimmer als eine, die rot angezeigt wird.
    """
    aus = {"unterlagen": [], "vorlagen": [], "summe": 0, "summe_aktiv": 0}

    for eintrag in einstellungen.get("unterlagen", []):
        voll = auffuellen(eintrag["pfad"], wurzel)
        da = os.path.exists(voll)
        dateien, abgeschnitten = dateien_sammeln(voll) if da else ([], False)
        zeichen = 0
        zu_gross = 0
        for d in dateien:
            n = zeichen_zaehlen(d)
            if n > MAX_ZEICHEN_DATEI:
                zu_gross += 1
                n = MAX_ZEICHEN_DATEI
            zeichen += max(0, n)
        satz = {
            "pfad": eintrag["pfad"],
            "name": os.path.basename(voll.rstrip("/\\")) or voll,
            "art": "ordner" if os.path.isdir(voll) else "datei",
            "aktiv": eintrag.get("aktiv", True),
            "da": da,
            "dateien": len(dateien),
            "zeichen": zeichen,
            "abgeschnitten": abgeschnitten,
            "zu_gross": zu_gross,
        }
        aus["unterlagen"].append(satz)
        aus["summe"] += zeichen
        if satz["aktiv"]:
            aus["summe_aktiv"] += zeichen

    for eintrag in einstellungen.get("vorlagen", []):
        voll = auffuellen(eintrag["pfad"], wurzel)
        aus["vorlagen"].append({
            "pfad": eintrag["pfad"],
            "name": os.path.basename(voll.rstrip("/\\")) or voll,
            "da": os.path.isfile(os.path.join(voll, "folien.js")),
        })

    return aus
