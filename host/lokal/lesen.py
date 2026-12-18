"""lesen.py -- Was das Modell im Projekt lesen darf, und jedes Lesen sichtbar.

Drei Werkzeuge - auflisten, lesen, suchen -, ein einziges Mal gebaut und
fuer jeden Weg zum Modell dasselbe: Claude Code, Codex oder Antigravity CLI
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
  eine Obergrenze je Runde (Vorgabe: keine, einstellbar), 500 Eintraege je Liste, die
  Suche ist woertlich (kein regulaerer Ausdruck) und hoechstens 50 Treffer.
  Ist die Obergrenze erreicht, wird nichts mehr gelesen - auch nichts
  halb.
- **Dokumente** (PDF, Word, PowerPoint, Excel, LibreOffice) liest auszug.py als
  Text, in einem eigenen Prozess; gezaehlt und gezeigt wie jedes Lesen.
- **Sonst keine Binaerdateien**, keine Dateien, die OneDrive nur online haelt
  (das Lesen loeste still einen Download aus).

Jeder Aufruf - auch ein abgelehnter - geht als Ereignis an `protokoll`:
{art, pfad, zeichen, grund?, anzahl?}. Die Oberflaeche zeigt daraus die
Liste unter der Antwort.

Reines Python, kein Netz.
"""

import collections
import fnmatch
import os
import re
import stat
import threading
import time
import unicodedata

import auszug as AZ
import schluessel as S

ZEICHEN_JE_AUFRUF = 50_000
ZEICHEN_JE_RUNDE = None          # Vorgabe: keine Obergrenze (Regel 6, 24. November 2026)
EINTRAEGE_MAX = 500
TREFFER_MAX = 50
ZEILE_MAX = 300
SUCHE_DATEIEN_MAX = 2000
SUCHE_BYTES_MAX = 20 * 1024 * 1024
DATEI_BYTES_MAX = 10 * 1024 * 1024
SUCHE_DOKUMENTE_MAX = 60          # PDF, Word … je Suche - jedes braucht einen eigenen Prozess
SUCHE_DOKUMENTE_FRIST = 30        # Sekunden fuer alle zusammen
UEBERGEHEN = {"node_modules", "__pycache__", "kern"}

# werkstatt.json: in Altbestaenden absolute Pfade und der alte Chat jedes
# Vortrags im Projekt (sicherheits-pruefer, 6a)
GESPERRT = ("werkstatt.json", "*.schluessel", "*.env", "*.pem", "*.key", "*.p12", "*.pfx", "*.kdbx",
            "id_rsa*", "id_ed25519*", "id_ecdsa*", "credentials*", "*.keystore", "*.jks")

# Namen, die Windows fuer Geraete haelt - auch mit Endung ("nul.txt").
# "NUL" liess relpath() werfen und den MCP-Server abstuerzen (sicherheits-pruefer 5b)
GERAETE = re.compile(r"^(con|prn|aux|nul|com[0-9\u00b9\u00b2\u00b3]|lpt[0-9\u00b9\u00b2\u00b3]|conin\$|conout\$)(\.|$)",
                     re.I)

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
     "beschreibung": "Liest eine Datei im Projekt: Text, Quelltext, Markdown - und den Text aus PDF, "
                     "Word (.docx), PowerPoint (.pptx), Excel (.xlsx) und LibreOffice; Seiten und "
                     "Folien stehen dort als Zeile „--- Seite 3 ---“. Lange Dateien kommen in Stuecken; "
                     "mit ab_zeile geht es weiter. Mit ab_zeile und bis_zeile nur diesen "
                     "Abschnitt - spart Lesen, wenn klar ist, wo der Inhalt steht.",
     "parameter": {"type": "object",
                   "properties": {"pfad": {"type": "string"},
                                  "ab_zeile": {"type": "integer", "minimum": 1},
                                  "bis_zeile": {"type": "integer", "minimum": 1}},
                   "required": ["pfad"]}},
    {"name": "suchen",
     "beschreibung": "Sucht woertlich (ohne Gross/Klein) nach einem Text in den Dateien des "
                     "Projekts oder eines Unterordners. Liefert Fundstellen mit Zeile.",
     "parameter": {"type": "object",
                   "properties": {"text": {"type": "string"},
                                  "pfad": {"type": "string"}},
                   "required": ["text"]}},
]


# Kein Lesen, aber ein Werkzeug fuer beide Wege (Nutzer, 28. November 2026:
# „ausprobieren mit Bild“): Die Werkstatt zeichnet einen Entwurf im
# abgeschotteten Probelauf und gibt Bild und Befund zurueck - so sieht das
# Modell, was es gebaut hat, und bessert nach, bevor es antwortet.
# Geschrieben wird nichts (Regel 7). Ausgefuehrt im Dienst (werkstatt.py).
AUSPROBIEREN = {
    "name": "ausprobieren",
    "beschreibung": "Zeichnet einen Entwurf und gibt ein Bild und den Befund zurueck. Mit folie: die "
                    "Folie auf der Buehne (1280 x 720, alle Schritte sichtbar) - laeuft sie unten hinaus, "
                    "ragt Inhalt in Titel oder Fusszeile, wirft sie einen Fehler; mit weitere auch andere "
                    "Folien, die du aenderst (je ein Bild). Mit blatt (bei einem Arbeitsblatt): alle "
                    "A4-Seiten der Loesungsfassung als ein Bild, dazu Seitenzahl, leere Flaeche je Seite, "
                    "Ueberlauf und was nicht passt; danach mit aenderung nur, was sich aendert (spart "
                    "Zeit). Geschrieben wird nichts. Wie oft, begrenzt die "
                    "Werkstatt - sie sagt es, wenn es reicht. Nutze es, bevor du antwortest, und bessere "
                    "nach, was Bild und Befund zeigen.",
    "parameter": {"type": "object",
                  "properties": {"folie": {"type": "string",
                                           "description": "Das ganze Folienobjekt als JavaScript-Text, "
                                                          "genau so, wie es im Feld folie der Antwort "
                                                          "stuende: { titel: ..., inhalt: ... }"},
                                 "blatt": {"type": "string",
                                           "description": "Das ganze Arbeitsblatt als JSON-Text, genau so, "
                                                          "wie es im Feld blatt der Antwort stuende"},
                                 "aenderung": {"type": "string",
                                               "description": "Nur beim Arbeitsblatt, ab dem zweiten Mal statt "
                                                              "blatt: JSON-Text mit dem, was sich gegenueber dem "
                                                              "zuletzt ausprobierten Blatt aendert - "
                                                              "{\"aufgaben\": {\"2\": {ganze Aufgabe 2}, "
                                                              "\"5\": null}, \"mitnehmen\": [...]}. Eine Nummer "
                                                              "ersetzt die Aufgabe, eine mehr haengt an, null "
                                                              "nimmt sie heraus; jedes andere Feld ersetzt das "
                                                              "Feld oben."},
                                 "css": {"type": "string",
                                         "description": "Neue Klassen fuer eigen.css, wie im Feld css der "
                                                        "Antwort - leer, wenn keine"},
                                 "thema": {"type": "object",
                                           "description": "Aenderung der Gestaltungsvorlage, wie im Feld thema "
                                                          "der Antwort - weglassen, wenn keine",
                                           "properties": {
                                               "werte": {"type": "array", "items": {
                                                   "type": "object",
                                                   "properties": {"name": {"type": "string"},
                                                                  "wert": {"type": "string"}},
                                                   "required": ["name", "wert"]}},
                                               "regeln": {"type": "string"}}},
                                 "weitere": {"type": "array", "maxItems": 8,
                                             "description": "Weitere Folien, wie im Feld weitere der Antwort",
                                             "items": {"type": "object",
                                                       "properties": {"nr": {"type": "integer"},
                                                                      "folie": {"type": "string"}},
                                                       "required": ["nr", "folie"]}}},
                  "required": []}}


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


def steuerzeichen(text):
    """Steuer- und Formatzeichen (Bidi, Nullbreite) - sie ordnen eine
    Anzeige um, und ein Pfad mit ihnen sieht anders aus, als er ist."""
    return any(unicodedata.category(c) in ("Cc", "Cf", "Co", "Cs", "Zl", "Zp") for c in text)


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


# Der Text eines Dokuments bleibt im Speicher dieses Prozesses: Ein langes PDF
# kommt in Stuecken, und jedes Stueck laese es sonst ganz neu aus
_AUSZUEGE = collections.OrderedDict()
_AUSZUEGE_MAX = 24
_AUSZUEGE_SPERRE = threading.Lock()


def ist_dokument(name):
    return os.path.splitext(name)[1].lower() in AZ.ENDUNGEN


def auszuege_leeren():
    """Projekt gewechselt oder Freigabe entzogen: kein Text bleibt liegen."""
    with _AUSZUEGE_SPERRE:
        _AUSZUEGE.clear()


def _dokument_text(echt, frist=AZ.FRIST, halt=None):
    """(text, hinweis) eines schon geprueften Dokuments - oder Abgelehnt."""
    try:
        s = os.stat(echt)
        schluessel = (os.path.normcase(echt), s.st_size, s.st_mtime_ns)
        with _AUSZUEGE_SPERRE:
            if schluessel in _AUSZUEGE:
                _AUSZUEGE.move_to_end(schluessel)
                return _AUSZUEGE[schluessel]
        with open(echt, "rb") as f:
            roh = f.read(AZ.BYTES_MAX + 1)
    except OSError:
        raise Abgelehnt("nicht lesbar")
    if len(roh) > AZ.BYTES_MAX:
        raise Abgelehnt("zu gross")
    try:
        erg = AZ.auszug(roh, os.path.splitext(echt)[1].lower(), frist, halt)
    except AZ.AuszugFehler as e:
        raise Abgelehnt(str(e))
    with _AUSZUEGE_SPERRE:
        _AUSZUEGE[schluessel] = erg
        while len(_AUSZUEGE) > _AUSZUEGE_MAX:
            _AUSZUEGE.popitem(last=False)
    return erg


class Leser:
    """Liest in einem Projekt. Ein Leser je Runde - er zaehlt mit."""

    def __init__(self, projekt, obergrenze=ZEICHEN_JE_RUNDE, protokoll=None, ausnehmen=None):
        """obergrenze: Zeichen je Runde, oder None (0) fuer keine.
        ausnehmen: Pfade relativ zum Projekt, die in dieser Runde nicht
        gelesen werden - beim Bau eines ganzen Vortrags dieser Vortrag
        selbst: Er wird ohnehin ersetzt, und seine Vorlagen-Folien lasen
        sich im Messlauf mit 17 000 Zeichen je Folie als Vorbild."""
        self.projekt = os.path.realpath(projekt)
        self.ausnahmen = []
        for rel in ausnehmen or []:
            if isinstance(rel, str):
                teile = [t for t in rel.replace("\\", "/").split("/") if t not in ("", ".")]
                if teile and ".." not in teile:
                    self.ausnahmen.append(os.path.realpath(os.path.join(self.projekt, *teile)))
        self.obergrenze = int(obergrenze) if obergrenze else None
        self.gelesen = 0
        self.protokoll = protokoll or (lambda e: None)
        self.halt = threading.Event()          # Stopp aus der Oberflaeche
        self.halt_fragen = None                # der MCP-Server fragt nach seiner Halt-Datei

    # -------------------------------------------------------------- Pfade

    def _pfad(self, rel):
        """Der aufgeloeste Pfad zu einer Angabe - oder Abgelehnt."""
        if not isinstance(rel, str):
            raise Abgelehnt("kein Pfad")
        if "\x00" in rel or ":" in rel or steuerzeichen(rel):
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
            if t.endswith((".", " ")) or GERAETE.match(t):
                raise Abgelehnt("unzulaessiger Name")
            if gesperrt(t):
                raise Abgelehnt("gesperrt")
        voll = os.path.join(self.projekt, *teile) if teile else self.projekt
        grund = self._aufgeloest_gesperrt(voll)
        if grund:
            raise Abgelehnt(grund)
        return os.path.realpath(voll), "/".join(teile)

    def _aufgeloest_gesperrt(self, voll):
        """Warum der aufgeloeste Pfad nicht gelesen wird - oder None.
        Fuer lesen, liste UND suchen dieselbe Pruefung: Ein Link (Junction)
        darf weder hinaus noch in einen gesperrten Ordner zeigen."""
        try:
            echt = os.path.realpath(voll)
            if not _unterhalb(echt, self.projekt):
                return "zeigt aus dem Projekt hinaus"
            rel_echt = os.path.relpath(echt, self.projekt)
        except (OSError, ValueError):
            return "unzulaessiger Pfad"
        if rel_echt != "." and any(gesperrt(t) or GERAETE.match(t) for t in rel_echt.split(os.sep)):
            return "gesperrt"
        if _unterhalb(echt, S.ordner()):
            return "gesperrt"
        if any(_unterhalb(echt, a) for a in self.ausnahmen):
            return "der Vortrag, der gerade entsteht"
        return None

    @staticmethod
    def _hartverknuepft(pfad):
        """Eine Datei mit mehr als einem Namen: Der andere kann .env sein,
        und realpath() erkennt das nicht."""
        try:
            return os.stat(pfad).st_nlink > 1
        except OSError:
            return True

    # -------------------------------------------------------------- Zaehlen

    def _ereignis(self, **e):
        try:
            self.protokoll(e)
        except Exception:                       # noqa: BLE001 - die Anzeige darf nicht stoeren
            pass

    def angehalten(self):
        if self.halt_fragen and self.halt_fragen():
            self.halt.set()
        return self.halt.is_set()

    def _darf(self, zeichen):
        if self.angehalten():
            raise Abgelehnt("angehalten")
        if self.obergrenze is not None and self.gelesen + zeichen > self.obergrenze:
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
                return self.lesen(eingabe.get("pfad", ""), eingabe.get("ab_zeile", 1),
                                  eingabe.get("bis_zeile"))
            if name == "suchen":
                return self.suchen(eingabe.get("text", ""), eingabe.get("pfad", ""))
            raise Abgelehnt("unbekanntes Werkzeug")
        except Abgelehnt as e:
            return "Nicht gelesen: %s." % e
        except Exception as e:                  # noqa: BLE001
            # Was auch immer schiefgeht: kein Absturz (der MCP-Server liefe
            # sonst neu und mit frischer Obergrenze an), und es steht in der
            # Liste - Regel 6 verlangt auch jeden abgelehnten Versuch
            self._ereignis(art="abgelehnt", wollte=str(name)[:20], pfad=str(eingabe.get("pfad", ""))[:200],
                           zeichen=0, grund="Fehler (%s)" % type(e).__name__)
            return "Nicht gelesen: Fehler (%s)." % type(e).__name__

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
            if gesperrt(n) or n in UEBERGEHEN or n.endswith((".", " ")) or GERAETE.match(n) \
                    or steuerzeichen(n) or any(_unterhalb(os.path.join(echt, n), a) for a in self.ausnahmen):
                verborgen += 1
                continue
            p = os.path.join(echt, n)
            try:
                # lstat zuerst: Ein Verweis wird beim Auflisten nicht aufgeloest
                # (ein Symlink auf \\host\share baute sonst eine Verbindung auf)
                st = os.lstat(p)
                if stat.S_ISLNK(st.st_mode) or getattr(st, "st_reparse_tag", 0) & 0x20000000:
                    zeilen.append(n + ("/" if stat.S_ISDIR(st.st_mode) else "") + "  (Verweis)")
                elif stat.S_ISDIR(st.st_mode):
                    zeilen.append(n + "/")
                else:
                    zeilen.append("%s  (%d Bytes)" % (n, st.st_size))
            except OSError:
                verborgen += 1
            if len(zeilen) >= EINTRAEGE_MAX:
                zeilen.append("… (weitere Eintraege nicht gezeigt)")
                break
        if verborgen:
            zeilen.append("+%d gesperrt oder uebergangen" % verborgen)
        text = "\n".join(zeilen) or "(leer)"
        return self._ausgeben("liste", rel or ".", text, anzahl=len(zeilen))

    def lesen(self, rel, ab_zeile=1, bis_zeile=None):
        try:
            echt, rel = self._pfad(rel)
        except Abgelehnt as e:
            self._abgelehnt("lesen", rel, str(e))
        if not os.path.isfile(echt):
            self._abgelehnt("lesen", rel, "keine Datei")
        if _nur_online(echt):
            self._abgelehnt("lesen", rel, "liegt nur online (OneDrive) - zuerst herunterladen")
        if self._hartverknuepft(echt):
            self._abgelehnt("lesen", rel, "hat mehrere Namen (Hardlink)")
        endung = os.path.splitext(echt)[1].lower()
        if endung in AZ.ALT:
            self._abgelehnt("lesen", rel, "altes Office-Format - als %s speichern, dann geht es" % AZ.ALT[endung])
        if endung in AZ.ENDUNGEN:
            try:
                self._darf(0)                       # angehalten? Dann gar nicht erst auslesen
                text, hinweis = _dokument_text(echt, halt=self.angehalten)
            except Abgelehnt as e:
                self._abgelehnt("lesen", rel, str(e))
        else:
            try:
                with open(echt, "rb") as f:
                    roh = f.read(DATEI_BYTES_MAX + 1)   # waechst sie gerade, nicht mehr als das
            except OSError:
                self._abgelehnt("lesen", rel, "nicht lesbar")
            if len(roh) > DATEI_BYTES_MAX:
                self._abgelehnt("lesen", rel, "zu gross")
            text, hinweis = _dekodieren(roh)
            if text is None:
                self._abgelehnt("lesen", rel, "keine Textdatei")
        try:
            ab = max(1, int(ab_zeile))
        except (TypeError, ValueError):
            ab = 1
        zeilen = text.splitlines(keepends=True)
        # bis_zeile: nur ein Abschnitt (Bau schneller: eine Folie liest, was
        # die Gliederung ihr nennt, nicht das ganze Skriptum)
        ende = len(zeilen)
        try:
            if bis_zeile is not None:
                ende = min(len(zeilen), max(ab, int(bis_zeile)))
        except (TypeError, ValueError):
            pass
        stueck, n = [], 0
        bis = ab - 1
        for i in range(ab - 1, ende):
            if n + len(zeilen[i]) > ZEICHEN_JE_AUFRUF and stueck:
                break
            zeile = zeilen[i]
            if len(zeile) > ZEICHEN_JE_AUFRUF:
                # Eine einzige riesige Zeile: auch sie nur bis zur Grenze
                zeile = zeile[:ZEICHEN_JE_AUFRUF] + "\n… (Zeile %d gekuerzt, %d Zeichen lang)\n" % (i + 1, len(zeile))
            stueck.append(zeile)
            n += len(zeile)
            bis = i + 1
        aus = "".join(stueck)
        if bis < len(zeilen):
            aus += "\n… (Zeilen %d-%d von %d; weiter mit ab_zeile=%d)" % (ab, bis, len(zeilen), bis + 1)
        if hinweis:
            aus = "(" + hinweis + ")\n" + aus
        return self._ausgeben("lesen", rel, aus, ab_zeile=ab, bis_zeile=bis)

    def suchen(self, text, rel=""):
        if not isinstance(text, str) or not text.strip():
            self._abgelehnt("suchen", rel, "kein Suchtext")
        try:
            echt, rel = self._pfad(rel)
        except Abgelehnt as e:
            self._abgelehnt("suchen", rel, str(e))
        nadel = text.lower()
        treffer, dateien, bytes_ = [], 0, 0
        fundorte, dokumente = [], []

        def zeilen_suchen(p, inhalt):
            if inhalt is None or nadel not in inhalt.lower():
                return
            rel_datei = os.path.relpath(p, self.projekt).replace(os.sep, "/")
            fundorte.append(rel_datei)
            for nr, zeile in enumerate(inhalt.splitlines(), 1):
                if nadel in zeile.lower():
                    treffer.append("%s:%d: %s" % (rel_datei, nr, zeile.strip()[:ZEILE_MAX]))
                    if len(treffer) >= TREFFER_MAX:
                        return

        ist_verweis = getattr(os.path, "isjunction", lambda x: False)
        for wurzel, ordner, namen in os.walk(echt):
            # Keine Links und keine Junctions betreten - und was doch
            # erreicht wird, geht durch dieselbe Pruefung wie lesen()
            ordner[:] = sorted(o for o in ordner
                               if not gesperrt(o) and o not in UEBERGEHEN and not steuerzeichen(o)
                               and not os.path.islink(os.path.join(wurzel, o))
                               and not ist_verweis(os.path.join(wurzel, o)))
            if self._aufgeloest_gesperrt(wurzel):
                continue
            for n in sorted(namen):
                if gesperrt(n) or GERAETE.match(n) or steuerzeichen(n) or len(treffer) >= TREFFER_MAX:
                    continue
                p = os.path.join(wurzel, n)
                if os.path.islink(p) or self._aufgeloest_gesperrt(p) or _nur_online(p) \
                        or self._hartverknuepft(p):
                    continue
                if ist_dokument(n):
                    dokumente.append(p)             # danach: jedes kostet einen Prozess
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
                        inhalt, _ = _dekodieren(f.read(DATEI_BYTES_MAX + 1))
                except OSError:
                    continue
                zeilen_suchen(p, inhalt)
            if dateien > SUCHE_DATEIEN_MAX or bytes_ > SUCHE_BYTES_MAX:
                treffer.append("… (Suche abgebrochen: zu viele Dateien)")
                break
        ende = time.monotonic() + SUCHE_DOKUMENTE_FRIST
        offen = []                                  # Dokumente ohne (ganzen) Text, mit Grund
        for i, p in enumerate(dokumente):
            if len(treffer) >= TREFFER_MAX:
                break
            rest = ende - time.monotonic()
            if i >= SUCHE_DOKUMENTE_MAX or rest < 2 or self.angehalten():
                # Nie still: „keine Fundstelle“ hiesse sonst, es stehe nirgends
                treffer.append("… (%d von %d Dokumenten (PDF, Word …) nicht durchsucht - in einem "
                               "Unterordner suchen oder einzeln lesen)" % (len(dokumente) - i, len(dokumente)))
                break
            name = os.path.relpath(p, self.projekt).replace(os.sep, "/")
            try:
                inhalt, hinweis = _dokument_text(p, min(rest, AZ.FRIST), self.angehalten)
                zeilen_suchen(p, inhalt)
                if hinweis:
                    offen.append("%s (%s)" % (name, hinweis))
            except Abgelehnt as e:
                offen.append("%s (%s)" % (name, e))
        if offen:
            treffer.append("… nicht oder nicht ganz durchsucht: " + ", ".join(offen[:10]) +
                           (" und %d weitere" % (len(offen) - 10) if len(offen) > 10 else ""))
        aus = "\n".join(treffer) or "(keine Fundstelle)"
        # Die Treffer sind woertliche Zeilen aus diesen Dateien - sie stehen
        # deshalb mit im Ereignis, nicht nur der Suchtext (Regel 6)
        return self._ausgeben("suchen", rel or ".", aus, text=text[:80], anzahl=len(treffer),
                              dateien=fundorte[:TREFFER_MAX])


# ------------------------------------------------------------ der Baum

def baum(projekt, rel=""):
    """Ein Ordner des Projekts fuer den Dateibaum der Oberflaeche - wie die
    Seitenleiste von VS Code. Kein Lesen fuer das Modell: Es zaehlt nicht,
    erscheint in keiner Leseliste, und es geht nur um Namen und Groessen,
    nie um Inhalte.

    Dieselbe Pfadpruefung wie liste/lesen/suchen (Leser._pfad): Was das
    Modell nicht betreten darf, oeffnet auch der Baum nicht. Punktdateien
    und uebergangene Ordner (kern/, node_modules) stehen nicht darin;
    gesperrte Namen (*.pem, credentials …) stehen da, aber als gesperrt -
    so sieht der Nutzer, dass das Modell sie nie liest.

    Liefert {"rel", "eintraege": [{name, ordner, bytes, vortrag, gesperrt,
    verweis, online}], "mehr": Zahl der nicht gezeigten}."""
    leser = Leser(projekt)
    echt, rel = leser._pfad(rel or "")
    if not os.path.isdir(echt):
        raise Abgelehnt("kein Ordner")
    try:
        namen = sorted(os.listdir(echt), key=str.lower)
    except OSError:
        raise Abgelehnt("nicht lesbar")
    # Je Name nur ein lstat - es folgt keinem Verweis. Erst sortiert und
    # gekuerzt, dann der Rest (sicherheits-pruefer, Dateibaum: 20 000
    # Dateien brauchten 1,6 s, und ein Symlink auf \\host\share haette beim
    # blossen Auflisten eine SMB-Verbindung aufgebaut)
    kandidaten = []
    for n in namen:
        if n.startswith(".") or n in UEBERGEHEN or n.endswith((".", " ")) or GERAETE.match(n) \
                or steuerzeichen(n):
            continue
        try:
            st = os.lstat(os.path.join(echt, n))
        except OSError:
            continue
        verweis = stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_reparse_tag", 0) & 0x20000000)
        kandidaten.append((n, st, verweis, stat.S_ISDIR(st.st_mode)))
    kandidaten.sort(key=lambda k: (not k[3], k[0].lower()))      # Ordner zuerst, wie in VS Code
    mehr = max(0, len(kandidaten) - EINTRAEGE_MAX)
    alle = []
    for n, st, verweis, ist_ordner in kandidaten[:EINTRAEGE_MAX]:
        e = {"name": n, "ordner": ist_ordner, "gesperrt": gesperrt(n), "verweis": verweis}
        if not verweis:                          # ein Verweis wird nie aufgeloest
            p = os.path.join(echt, n)
            if ist_ordner:
                e["vortrag"] = os.path.isfile(os.path.join(p, "index.html")) and \
                    os.path.isfile(os.path.join(p, "folien.js"))
            else:
                e["bytes"] = st.st_size
                e["online"] = bool(getattr(st, "st_file_attributes", 0) & _NUR_ONLINE)
        alle.append(e)
    return {"rel": rel, "eintraege": alle, "mehr": mehr}


def quelle_pruefen(projekt, rel):
    """Taugt rel als Quelle eines Vortrags? Eine Datei, die das Modell
    lesen darf (dieselbe Pruefung). Liefert den bereinigten Pfad."""
    echt, rel = Leser(projekt)._pfad(rel)
    if not rel or not os.path.isfile(echt):
        raise Abgelehnt("keine Datei")
    return rel


# ------------------------------------------------------------ Ansehen

# Eine Datei im Projekt ansehen (Nutzer, 30. November 2026: „es nervt, dass
# man die nicht anklicken und oeffnen kann“). Ansehen ist kein Lesen des
# Modells: Es zaehlt nicht, steht in keiner Leseliste und geht nirgends hin.
# Aber dieselbe Pfadpruefung - was das Modell nie liest (.env, *.pem, nur in
# OneDrive, Hardlinks), oeffnet auch der Betrachter nicht.

ANSICHT_MARKDOWN = {".md", ".markdown"}
ANSICHT_TEXT = {
    ".txt", ".csv", ".tsv", ".log", ".json", ".js", ".mjs", ".ts", ".css", ".cs", ".py", ".java",
    ".c", ".h", ".cpp", ".hpp", ".rs", ".go", ".rb", ".php", ".sql", ".xml", ".yml", ".yaml",
    ".toml", ".ini", ".sh", ".ps1", ".bat", ".cmd", ".puml", ".plantuml", ".tex", ".asm", ".s",
    ".inc", ".kt", ".swift", ".vb", ".lua", ".r", ".ipynb", ".gitignore", ".cfg", ".conf",
}
ANSICHT_BILD = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
                ".webp": "image/webp", ".svg": "image/svg+xml"}
ANSICHT_HTML = {".html", ".htm"}
# Woran eine Datei von Slidewright erkennbar ist (einzeldatei.MARKE, auch
# Arbeitsblatt und Loesung). Nur sie laufen im Reiter - abgeschottet; eine
# fremde Webseite oeffnet nur „Extern oeffnen“ (Nutzer, 30. November 2026).
# Die Marke ist keine Sicherheitsgrenze, sie waehlt nur die Darstellung:
# Auch eine Datei, die sie faelscht, laeuft ohne Herkunft und ohne Netz.
HTML_MARKE = b"<!-- Slidewright: ein Vortrag als eine Datei."

# „Extern oeffnen“ startet das Programm, das Windows der Endung zuordnet.
# Darum nur eine feste Liste von Dokument- und Medienarten: .js, .py, .bat,
# .ps1, .lnk, .exe, .hta, .vbs … liefen sonst als Programm (WSH, Python).
# PDF nicht (Nutzer: PDF wird in Slidewright angezeigt).
EXTERN_ENDUNGEN = {
    ".docx", ".doc", ".dotx", ".pptx", ".ppt", ".potx", ".xlsx", ".xls", ".odt", ".odp", ".ods",
    ".rtf", ".html", ".htm", ".txt", ".md", ".markdown", ".csv", ".png", ".jpg", ".jpeg", ".gif",
    ".webp", ".svg", ".mp4", ".webm", ".mp3", ".wav", ".ogg", ".zip",
}

TEXT_ANSICHT_MAX = 2 * 1024 * 1024
ROH_ANSICHT_MAX = 50 * 1024 * 1024


def _ansehen_pfad(projekt, rel, grenze):
    """(echt, rel, endung) einer Datei, die angesehen werden darf - oder Abgelehnt."""
    leser = Leser(projekt)
    echt, rel = leser._pfad(rel)
    if not rel or not os.path.isfile(echt):
        raise Abgelehnt("keine Datei")
    if _nur_online(echt):
        raise Abgelehnt("liegt nur online (OneDrive) - zuerst herunterladen")
    if Leser._hartverknuepft(echt):
        raise Abgelehnt("hat mehrere Namen (Hardlink)")
    try:
        if os.path.getsize(echt) > grenze:
            raise Abgelehnt("zu gross zum Ansehen")
    except OSError:
        raise Abgelehnt("nicht lesbar")
    return echt, rel, os.path.splitext(rel)[1].lower()


def _roh(echt, grenze):
    try:
        with open(echt, "rb") as f:
            roh = f.read(grenze + 1)
    except OSError:
        raise Abgelehnt("nicht lesbar")
    if len(roh) > grenze:
        raise Abgelehnt("zu gross zum Ansehen")
    return roh


def ansehen(projekt, rel):
    """Was der Betrachter zu einer Datei zeigt: {art, rel, name, bytes,
    extern, text?, hinweis?}. art: markdown, text, bild, pdf, html (von
    Slidewright, laeuft abgeschottet), fremd (nur extern oeffnen).
    Bild und PDF kommen ueber ansehen_roh."""
    echt, rel, endung = _ansehen_pfad(projekt, rel, ROH_ANSICHT_MAX)
    aus = {"rel": rel, "name": os.path.basename(rel), "bytes": os.path.getsize(echt),
           "extern": endung in EXTERN_ENDUNGEN}
    if endung in ANSICHT_BILD:
        aus["art"] = "bild"
    elif endung == ".pdf":
        aus["art"] = "pdf"
    elif endung in ANSICHT_HTML:
        roh = _roh(echt, ROH_ANSICHT_MAX)
        if HTML_MARKE in roh[:600]:
            aus["art"] = "html"
            aus["text"] = roh.decode("utf-8", "replace")
        else:
            aus["art"] = "fremd"
    elif endung in ANSICHT_MARKDOWN or endung in ANSICHT_TEXT:
        if aus["bytes"] > TEXT_ANSICHT_MAX:
            raise Abgelehnt("zu gross zum Ansehen")
        text, hinweis = _dekodieren(_roh(echt, TEXT_ANSICHT_MAX))
        if text is None:
            aus["art"] = "fremd"
        else:
            aus["art"] = "markdown" if endung in ANSICHT_MARKDOWN else "text"
            aus["text"] = text
            if hinweis:
                aus["hinweis"] = hinweis
    else:
        aus["art"] = "fremd"
    return aus


def ansehen_roh(projekt, rel):
    """(bytes, Inhaltsart) fuer ein Bild oder PDF - sonst Abgelehnt."""
    echt, rel, endung = _ansehen_pfad(projekt, rel, ROH_ANSICHT_MAX)
    if endung == ".pdf":
        art = "application/pdf"
    elif endung in ANSICHT_BILD:
        art = ANSICHT_BILD[endung]
    else:
        raise Abgelehnt("weder Bild noch PDF")
    roh = _roh(echt, ROH_ANSICHT_MAX)
    if art == "application/pdf" and not roh.startswith(b"%PDF-"):
        raise Abgelehnt("kein PDF")
    return roh, art


def extern_pruefen(projekt, rel):
    """Der Pfad, den „Extern oeffnen“ dem Betriebssystem gibt - nur eine
    Datei mit erlaubter Endung, dieselbe Pruefung wie beim Ansehen."""
    echt, rel, endung = _ansehen_pfad(projekt, rel, 1 << 40)
    # Gestartet wird der aufgeloeste Pfad - also muss er genau der genannte
    # sein: Ein 8.3-Kurzname (MAKRO~1.DOC -> makro.docm) oder ein Verweis
    # (notizen.txt -> start.js) haetten sonst eine andere Endung gestartet,
    # als geprueft wurde (sicherheits-pruefer 0.10.0, M1)
    erwartet = os.path.join(os.path.realpath(projekt), *rel.split("/"))
    if os.path.normcase(echt) != os.path.normcase(erwartet):
        raise Abgelehnt("Kurzname oder Verweis - nicht extern geoeffnet")
    endung = os.path.splitext(echt)[1].lower()
    if endung not in EXTERN_ENDUNGEN:
        raise Abgelehnt("diese Art wird nicht extern geoeffnet")
    return echt
