"""lesen.py -- Was das Modell im Projekt lesen darf, und jedes Lesen sichtbar.

Drei Werkzeuge - auflisten, lesen, suchen -, ein einziges Mal gebaut und
fuer jeden Weg zum Modell dasselbe: Claude Code, Codex oder Gemini CLI
bekommen sie ueber MCP (lesen_mcp.py), eine API ueber ihren
Werkzeugaufruf. So gibt es genau eine Pfadpruefung, eine Sperrliste, eine
Zaehlung und ein Protokoll - und kein fremdes Programm entscheidet, was
hinausgeht (CLAUDE.md, Regel 6: "Gelesen wird nur, was der Nutzer
freigegeben hat - und jedes Lesen ist sofort zu sehen").

Was hier gilt:

- **Pfade** sind relativ zum Projekt, mit / getrennt. Abgelehnt - nicht
  normalisiert - wird: absolut, Laufwerk, Netzwerkpfad, `..`, ein `:`
  (Datenstroeme), NUL, ein Teil, der auf Punkt oder Leerzeichen endet
  (Windows schneidet beides ab). Danach wird aufgeloest (`realpath`): Ein
  Link, der hinauszeigt, wird abgelehnt.
- **Nie gelesen:** alles mit fuehrendem Punkt (.env, .git, .slidewright),
  Schluessel- und Passwortdateien, der Benutzerordner von Slidewright.
  Beim Auflisten stehen gesperrte Eintraege nur als Zahl da.
- **Grenzen:** 50 000 Zeichen je Aufruf (mit `ab_zeile` weiterblaettern),
  eine Obergrenze je Runde (Vorgabe 150 000), 500 Eintraege je Liste, die
  Suche ist woertlich (kein regulaerer Ausdruck) und hoechstens 50 Treffer.
  Ist die Obergrenze erreicht, wird nichts mehr gelesen - auch nichts
  halb.
- **Keine Binaerdateien**, keine Dateien, die OneDrive nur online haelt
  (das Lesen loeste still einen Download aus).

Jeder Aufruf - auch ein abgelehnter - geht als Ereignis an `protokoll`:
{art, pfad, zeichen, grund?, anzahl?}. Die Oberflaeche zeigt daraus die
Liste unter der Antwort.

Reines Python, kein Netz.
"""

import fnmatch
import os
import stat
import threading

import schluessel as S

ZEICHEN_JE_AUFRUF = 50_000
ZEICHEN_JE_RUNDE = 150_000
EINTRAEGE_MAX = 500
TREFFER_MAX = 50
ZEILE_MAX = 300
SUCHE_DATEIEN_MAX = 2000
SUCHE_BYTES_MAX = 20 * 1024 * 1024
DATEI_BYTES_MAX = 10 * 1024 * 1024
UEBERGEHEN = {"node_modules", "__pycache__", "kern"}

GESPERRT = ("*.schluessel", "*.env", "*.pem", "*.key", "*.p12", "*.pfx", "*.kdbx",
            "id_rsa*", "id_ed25519*", "id_ecdsa*", "credentials*", "*.keystore", "*.jks")

# Dateiattribute, unter denen Windows den Inhalt erst aus dem Netz holt
_NUR_ONLINE = 0x1000 | 0x40000 | 0x400000   # OFFLINE | RECALL_ON_OPEN | RECALL_ON_DATA_ACCESS

WERKZEUGE = [
    {"name": "liste",
     "beschreibung": "Listet einen Ordner im Projekt auf: Unterordner und Dateien mit Groesse. "
                     "Leerer Pfad = der Projektordner selbst.",
     "parameter": {"type": "object",
                   "properties": {"pfad": {"type": "string",
                                           "description": "Relativ zum Projekt, mit / getrennt."}},
                   "required": ["pfad"]}},
    {"name": "lesen",
     "beschreibung": "Liest eine Textdatei im Projekt. Lange Dateien kommen in Stuecken; "
                     "mit ab_zeile geht es weiter.",
     "parameter": {"type": "object",
                   "properties": {"pfad": {"type": "string"},
                                  "ab_zeile": {"type": "integer", "minimum": 1}},
                   "required": ["pfad"]}},
    {"name": "suchen",
     "beschreibung": "Sucht woertlich (ohne Gross/Klein) nach einem Text in den Dateien des "
                     "Projekts oder eines Unterordners. Liefert Fundstellen mit Zeile.",
     "parameter": {"type": "object",
                   "properties": {"text": {"type": "string"},
                                  "pfad": {"type": "string"}},
                   "required": ["text"]}},
]


class Abgelehnt(Exception):
    """Ein Lesen, das nicht stattfindet - mit Grund fuer Protokoll und Modell."""


def _norm(pfad):
    return os.path.normcase(os.path.realpath(pfad))


def _unterhalb(pfad, basis):
    pfad, basis = _norm(pfad), _norm(basis)
    return pfad == basis or pfad.startswith(basis.rstrip(os.sep) + os.sep)


def gesperrt(name):
    """Wird eine Datei oder ein Ordner dieses Namens nie gelesen?"""
    n = name.lower()
    return n.startswith(".") or any(fnmatch.fnmatch(n, m) for m in GESPERRT)


def _nur_online(pfad):
    try:
        attr = getattr(os.stat(pfad), "st_file_attributes", 0)
    except OSError:
        return False
    return bool(attr & _NUR_ONLINE)


def _dekodieren(roh):
    """Text und ein Hinweis, falls geraten wurde. None, wenn es binaer aussieht."""
    if roh[:3] == b"\xef\xbb\xbf":
        return roh[3:].decode("utf-8", "replace"), None
    if roh[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return roh.decode("utf-16", "replace"), None
    if b"\x00" in roh[:8192]:
        return None, None
    try:
        return roh.decode("utf-8"), None
    except UnicodeDecodeError:
        return roh.decode("cp1252", "replace"), "nicht UTF-8, als Windows-1252 gelesen"


class Leser:
    """Liest in einem Projekt. Ein Leser je Runde - er zaehlt mit."""

    def __init__(self, projekt, obergrenze=ZEICHEN_JE_RUNDE, protokoll=None):
        self.projekt = os.path.realpath(projekt)
        self.obergrenze = int(obergrenze)
        self.gelesen = 0
        self.protokoll = protokoll or (lambda e: None)
        self.halt = threading.Event()          # Stopp aus der Oberflaeche

    # -------------------------------------------------------------- Pfade

    def _pfad(self, rel):
        """Der aufgeloeste Pfad zu einer Angabe - oder Abgelehnt."""
        if not isinstance(rel, str):
            raise Abgelehnt("kein Pfad")
        if "\x00" in rel or ":" in rel:
            raise Abgelehnt("unzulaessiges Zeichen im Pfad")
        # Abgelehnt, nicht normalisiert: Ein Leerzeichen am Ende schneidet
        # Windows ab - "folien.js " waere sonst eine andere Datei als gemeint
        r = rel.replace("\\", "/")
        if r.startswith("/") or r.startswith("//"):
            raise Abgelehnt("nur Pfade relativ zum Projekt")
        if len(r) > 512:
            raise Abgelehnt("Pfad zu lang")
        teile = [t for t in r.split("/") if t not in ("", ".")]
        for t in teile:
            if t == "..":
                raise Abgelehnt("nicht aus dem Projekt hinaus")
            if t.endswith((".", " ")):
                raise Abgelehnt("unzulaessiger Name")
            if gesperrt(t):
                raise Abgelehnt("gesperrt")
        voll = os.path.join(self.projekt, *teile) if teile else self.projekt
        echt = os.path.realpath(voll)
        if not _unterhalb(echt, self.projekt):
            raise Abgelehnt("zeigt aus dem Projekt hinaus")
        # Auch der aufgeloeste Pfad darf keinen gesperrten Teil haben (Link)
        rel_echt = os.path.relpath(echt, self.projekt)
        if rel_echt != "." and any(gesperrt(t) for t in rel_echt.split(os.sep)):
            raise Abgelehnt("gesperrt")
        if _unterhalb(echt, S.ordner()):
            raise Abgelehnt("gesperrt")
        return echt, "/".join(teile)

    # -------------------------------------------------------------- Zaehlen

    def _ereignis(self, **e):
        try:
            self.protokoll(e)
        except Exception:                       # noqa: BLE001 - die Anzeige darf nicht stoeren
            pass

    def _darf(self, zeichen):
        if self.halt.is_set():
            raise Abgelehnt("angehalten")
        if self.gelesen + zeichen > self.obergrenze:
            raise Abgelehnt("Obergrenze dieser Runde erreicht (%d Zeichen)" % self.obergrenze)

    def _ausgeben(self, art, rel, inhalt, **mehr):
        """Zaehlt, protokolliert und gibt den Text zurueck - oder lehnt ab,
        wenn er ueber die Obergrenze ginge. Nichts wird halb geliefert."""
        try:
            self._darf(len(inhalt))
        except Abgelehnt as e:
            self._ereignis(art="abgelehnt", wollte=art, pfad=rel, zeichen=0, grund=str(e))
            raise
        self.gelesen += len(inhalt)
        self._ereignis(art=art, pfad=rel, zeichen=len(inhalt), summe=self.gelesen, **mehr)
        return inhalt

    def ausfuehren(self, name, eingabe):
        """Ein Werkzeugaufruf, wie ihn jeder Weg zum Modell schickt.
        Liefert immer Text: das Ergebnis oder warum es keins gibt."""
        eingabe = eingabe if isinstance(eingabe, dict) else {}
        try:
            if name == "liste":
                return self.liste(eingabe.get("pfad", ""))
            if name == "lesen":
                return self.lesen(eingabe.get("pfad", ""), eingabe.get("ab_zeile", 1))
            if name == "suchen":
                return self.suchen(eingabe.get("text", ""), eingabe.get("pfad", ""))
            raise Abgelehnt("unbekanntes Werkzeug")
        except Abgelehnt as e:
            return "Nicht gelesen: %s." % e

    def _abgelehnt(self, wollte, rel, grund):
        self._ereignis(art="abgelehnt", wollte=wollte, pfad=str(rel)[:200], zeichen=0, grund=grund)
        raise Abgelehnt(grund)

    # ------------------------------------------------------------ Werkzeuge

    def liste(self, rel):
        try:
            echt, rel = self._pfad(rel)
        except Abgelehnt as e:
            self._abgelehnt("liste", rel, str(e))
        if not os.path.isdir(echt):
            self._abgelehnt("liste", rel, "kein Ordner")
        zeilen, verborgen = [], 0
        try:
            namen = sorted(os.listdir(echt), key=str.lower)
        except OSError:
            self._abgelehnt("liste", rel, "nicht lesbar")
        for n in namen:
            if gesperrt(n) or n in UEBERGEHEN or n.endswith((".", " ")):
                verborgen += 1
                continue
            p = os.path.join(echt, n)
            try:
                if os.path.isdir(p):
                    zeilen.append(n + "/")
                else:
                    zeilen.append("%s  (%d Bytes)" % (n, os.path.getsize(p)))
            except OSError:
                verborgen += 1
            if len(zeilen) >= EINTRAEGE_MAX:
                zeilen.append("… (weitere Eintraege nicht gezeigt)")
                break
        if verborgen:
            zeilen.append("+%d gesperrt oder uebergangen" % verborgen)
        text = "\n".join(zeilen) or "(leer)"
        return self._ausgeben("liste", rel or ".", text, anzahl=len(zeilen))

    def lesen(self, rel, ab_zeile=1):
        try:
            echt, rel = self._pfad(rel)
        except Abgelehnt as e:
            self._abgelehnt("lesen", rel, str(e))
        if not os.path.isfile(echt):
            self._abgelehnt("lesen", rel, "keine Datei")
        if _nur_online(echt):
            self._abgelehnt("lesen", rel, "liegt nur online (OneDrive) - zuerst herunterladen")
        if os.path.getsize(echt) > DATEI_BYTES_MAX:
            self._abgelehnt("lesen", rel, "zu gross")
        try:
            with open(echt, "rb") as f:
                roh = f.read()
        except OSError:
            self._abgelehnt("lesen", rel, "nicht lesbar")
        text, hinweis = _dekodieren(roh)
        if text is None:
            self._abgelehnt("lesen", rel, "keine Textdatei")
        try:
            ab = max(1, int(ab_zeile))
        except (TypeError, ValueError):
            ab = 1
        zeilen = text.splitlines(keepends=True)
        stueck, n = [], 0
        bis = ab - 1
        for i in range(ab - 1, len(zeilen)):
            if n + len(zeilen[i]) > ZEICHEN_JE_AUFRUF and stueck:
                break
            stueck.append(zeilen[i])
            n += len(zeilen[i])
            bis = i + 1
        aus = "".join(stueck)
        if bis < len(zeilen):
            aus += "\n… (Zeilen %d-%d von %d; weiter mit ab_zeile=%d)" % (ab, bis, len(zeilen), bis + 1)
        if hinweis:
            aus = "(" + hinweis + ")\n" + aus
        return self._ausgeben("lesen", rel, aus, ab_zeile=ab)

    def suchen(self, text, rel=""):
        if not isinstance(text, str) or not text.strip():
            self._abgelehnt("suchen", rel, "kein Suchtext")
        try:
            echt, rel = self._pfad(rel)
        except Abgelehnt as e:
            self._abgelehnt("suchen", rel, str(e))
        nadel = text.lower()
        treffer, dateien, bytes_ = [], 0, 0
        for wurzel, ordner, namen in os.walk(echt):
            ordner[:] = sorted(o for o in ordner if not gesperrt(o) and o not in UEBERGEHEN)
            if not _unterhalb(wurzel, self.projekt):
                continue
            for n in sorted(namen):
                if gesperrt(n) or len(treffer) >= TREFFER_MAX:
                    continue
                p = os.path.join(wurzel, n)
                if os.path.islink(p) or not _unterhalb(p, self.projekt) or _nur_online(p):
                    continue
                try:
                    groesse = os.path.getsize(p)
                    if groesse > DATEI_BYTES_MAX:
                        continue
                    dateien += 1
                    bytes_ += groesse
                    if dateien > SUCHE_DATEIEN_MAX or bytes_ > SUCHE_BYTES_MAX:
                        break
                    with open(p, "rb") as f:
                        inhalt, _ = _dekodieren(f.read())
                except OSError:
                    continue
                if inhalt is None or nadel not in inhalt.lower():
                    continue
                rel_datei = os.path.relpath(p, self.projekt).replace(os.sep, "/")
                for nr, zeile in enumerate(inhalt.splitlines(), 1):
                    if nadel in zeile.lower():
                        treffer.append("%s:%d: %s" % (rel_datei, nr, zeile.strip()[:ZEILE_MAX]))
                        if len(treffer) >= TREFFER_MAX:
                            break
            if dateien > SUCHE_DATEIEN_MAX or bytes_ > SUCHE_BYTES_MAX:
                treffer.append("… (Suche abgebrochen: zu viele Dateien)")
                break
        aus = "\n".join(treffer) or "(keine Fundstelle)"
        return self._ausgeben("suchen", rel or ".", aus, text=text[:80], anzahl=len(treffer))
