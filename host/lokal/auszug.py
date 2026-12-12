"""auszug.py -- Der Text aus einem Dokument: PDF, Word, PowerPoint, Excel,
LibreOffice (Nutzer, 12. Dezember 2026: „das lesen von dateien wie .pdf, word
und weitere formate soll moeglich sein“).

Gerufen nur von lesen.py, das vorher alles prueft (Pfad, Sperrliste,
Hardlink, OneDrive, Groesse) und danach zaehlt. Hier kommt nur noch der
Inhalt an, als Bytes - kein Pfad.

- **Ein eigener Prozess je Dokument.** Ein Dokument ist fremdes Material;
  ein praepariertes PDF kann den Leser minutenlang rechnen oder viel Speicher
  nehmen lassen. `auszug()` startet dieses Skript, gibt die Bytes ueber
  stdin und beendet es nach FRIST oder beim Stopp. Ein Job-Objekt begrenzt
  den Speicher, erlaubt kein weiteres Programm und beendet das Kind mit uns.
- **Kein Programm von irgendwo.** pypdf sucht `jbig2dec` - unter Windows
  zuerst im Arbeitsordner, also womoeglich im Projekt: Eine jbig2dec.bat
  darin lief (sicherheits-pruefer, 0.19.0, H1). Deshalb ein fester
  Arbeitsordner, eine fast leere Umgebung (auch keine Schluessel) und ein
  `shutil.which`, das im Kind nichts findet.
- **PDF** liest `pypdf` (BSD-3-Clause, reines Python) - die einzige fremde
  Bibliothek hier, und nur hier. Fehlt sie, geht alles andere weiter.
- **Office und LibreOffice** sind Zips voller XML: Standardbibliothek. Eine
  DTD wird abgelehnt (Entitaeten), je Teil und insgesamt gibt es eine Grenze
  fuer das Ausgepackte (Zip-Bombe). Makros und Verweise werden nicht
  angesehen.
- **Was nicht geht, bekommt einen Satz:** eingescannte PDF ohne Text,
  Dokumente mit Passwort, die alten Formate .doc/.xls/.ppt.

Seiten, Folien und Tabellenblaetter stehen als Zeile „--- Seite 3 ---“ im
Text, damit eine Quelle nachzuschlagen ist. Es wird nichts geschrieben.
"""

import io
import json
import os
import re
import subprocess
import sys
import threading
import time
import zipfile
from xml.etree import ElementTree as ET

# Das Python der portablen Fassung nimmt den Ordner des Skripts nicht in den
# Suchpfad - im Kindprozess fehlte sonst job.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import job as JOB                                             # noqa: E402

ENDUNGEN = {".pdf", ".docx", ".docm", ".dotx", ".pptx", ".pptm", ".potx", ".xlsx", ".xlsm",
            ".odt", ".odp", ".ods"}
# Die alten Binaerformate: ohne fremdes Programm nicht lesbar
ALT = {".doc": ".docx", ".dot": ".docx", ".ppt": ".pptx", ".xls": ".xlsx"}

BYTES_MAX = 50 * 1024 * 1024          # je Dokument
TEXT_MAX = 2_000_000                  # Zeichen im Auszug
TEIL_MAX = 60 * 1024 * 1024           # ein XML-Teil, ausgepackt
GESAMT_MAX = 200 * 1024 * 1024        # alle gelesenen Teile zusammen
FRIST = 45                            # Sekunden, dann wird der Prozess beendet
SPEICHER_MAX = 1024 * 1024 * 1024     # fuer das Kind
ZUGLEICH = 2                          # so viele Kinder, ueber alle Runden eines Prozesses
ZELLE_MAX = 32767                     # Zeichen je Zelle, wie Excel selbst
SPALTEN_MAX = 200


class AuszugFehler(Exception):
    """Kein Text - mit Grund fuer Leseliste und Modell."""


# --------------------------------------------------------------- der Aufruf

_PLAETZE = threading.BoundedSemaphore(ZUGLEICH)


def _umgebung():
    """Nur, was Python zum Starten und fuer seine Pakete braucht. PATH muss
    gesetzt sein: ohne sucht Python in "."."""
    system = os.environ.get("SystemRoot", r"C:\Windows")
    u = {k: v for k, v in os.environ.items()
         if k.upper() in ("SYSTEMROOT", "TEMP", "TMP", "APPDATA", "USERPROFILE", "HOME", "LANG")
         or k.upper().startswith(("PYTHON", "COVERAGE"))}
    u["PATH"] = os.path.join(system, "System32") if os.name == "nt" else "/usr/bin:/bin"
    u["NoDefaultCurrentDirectoryInExePath"] = "1"
    return u


def auszug(roh, endung, frist=FRIST, halt=None):
    """(text, hinweis) eines Dokuments - oder AuszugFehler. In eigenem Prozess.
    halt() -> True beendet ihn sofort (der Stopp-Knopf)."""
    if endung not in ENDUNGEN:
        raise AuszugFehler("dieses Format wird nicht gelesen")
    halt = halt or (lambda: False)
    while not _PLAETZE.acquire(timeout=0.2):
        if halt():
            raise AuszugFehler("angehalten")
    p = job = None
    try:
        p = subprocess.Popen([sys.executable, "-B", os.path.abspath(__file__), endung, "%.2f" % frist],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             cwd=os.path.dirname(os.path.abspath(__file__)), env=_umgebung(),
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        # In einer virtuellen Umgebung ist python.exe ein Starter, der erst das
        # echte Python aufruft - dort bleibt ein Prozess mehr erlaubt
        job = JOB.anlegen(p, speicher=SPEICHER_MAX, prozesse=1 if sys.prefix == sys.base_prefix else 2)
        ende = time.monotonic() + frist
        eingabe = roh
        while True:
            try:
                aus, _ = p.communicate(eingabe, timeout=min(0.2, max(0.01, ende - time.monotonic())))
                break
            except subprocess.TimeoutExpired:
                eingabe = None                   # nur beim ersten Mal, dann wartet communicate weiter
                if halt():
                    raise AuszugFehler("angehalten")
                if time.monotonic() >= ende:
                    raise AuszugFehler("dauert zu lange (%d s)" % frist)
    except OSError:
        raise AuszugFehler("das Auslesen startet nicht")
    finally:
        if p is not None and p.poll() is None:
            p.kill()
            p.wait()
        for strom in (p.stdin, p.stdout) if p is not None else ():
            try:
                strom.close()
            except OSError:
                pass
        JOB.schliessen(job)
        _PLAETZE.release()
    try:
        d = json.loads(aus.decode("utf-8"))
    except ValueError:
        # Kein JSON: das Kind starb, meist an der Speichergrenze
        raise AuszugFehler("das Dokument laesst sich nicht auslesen (zu gross?)")
    if not isinstance(d, dict) or d.get("fehler") or not isinstance(d.get("text"), str):
        raise AuszugFehler(str((d if isinstance(d, dict) else {}).get("fehler") or "nicht lesbar")[:200])
    return d["text"], d.get("hinweis")


# --------------------------------------------------------------------- PDF

def pdf(roh, frist=FRIST):
    try:
        import shutil
        shutil.which = lambda *a, **k: None      # pypdf sucht sonst jbig2dec
        import pypdf
    except ImportError:
        raise AuszugFehler("fuer PDF fehlt das Paket pypdf")
    # Vor der Zeitgrenze fertig sein und liefern, was da ist
    ende = time.monotonic() + frist * 0.75
    try:
        leser = pypdf.PdfReader(io.BytesIO(roh))
        if leser.is_encrypted and not leser.decrypt(""):
            raise AuszugFehler("mit Passwort geschuetzt")
        zahl = len(leser.pages)
    except AuszugFehler:
        raise
    except Exception as e:                      # noqa: BLE001 - pypdf wirft vieles
        raise AuszugFehler("verschluesselt, nicht lesbar" if "crypt" in (type(e).__name__ + str(e)).lower()
                           else "kein lesbares PDF")
    teile, mit_text, ohne, laenge, hinweis = [], 0, 0, 0, []
    for i in range(zahl):
        if time.monotonic() > ende or laenge > TEXT_MAX:
            hinweis.append("nur die ersten %d von %d Seiten" % (i, zahl))
            break
        try:
            t = leser.pages[i].extract_text() or ""
        except Exception:                       # noqa: BLE001 - eine kaputte Seite, nicht das ganze PDF
            t = ""
        t = "\n".join(z.rstrip() for z in t.splitlines()).strip("\n")
        if re.search(r"\w", t):
            mit_text += 1
        else:
            ohne += 1
            t = "(kein Text auf dieser Seite - ein Bild?)"
        teile.append("--- Seite %d ---\n%s\n" % (i + 1, t))
        laenge += len(t)
    if not mit_text:
        raise AuszugFehler("kein Text im PDF (eingescannt?)")
    if ohne:
        hinweis.append("%d Seiten ohne Text" % ohne if ohne > 1 else "1 Seite ohne Text")
    return "\n".join(teile), ", ".join(hinweis) or None


# ------------------------------------------------- Zip voller XML (Office)

class _Paket:
    """Ein Office- oder LibreOffice-Dokument: Teile lesen, mit Grenzen."""

    def __init__(self, roh):
        if roh[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
            # Ein Office-Dokument mit Passwort steckt in einem OLE-Behaelter
            raise AuszugFehler("mit Passwort geschuetzt oder altes Format")
        try:
            self.z = zipfile.ZipFile(io.BytesIO(roh))
        except (zipfile.BadZipFile, ValueError):
            raise AuszugFehler("kein lesbares Dokument")
        self.namen = set(self.z.namelist())
        self.summe = 0

    def xml(self, name, pflicht=True):
        if name not in self.namen:
            if pflicht:
                raise AuszugFehler("kein lesbares Dokument")
            return None
        # bzip2 und lzma packt zipfile auf einmal aus, bevor read(n) zaehlt:
        # 917 Bytes wurden 2 GB. Office und LibreOffice nehmen nur diese zwei
        if self.z.getinfo(name).compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            raise AuszugFehler("unzulaessig gepackt")
        try:
            with self.z.open(name) as f:
                roh = f.read(TEIL_MAX + 1)       # gezaehlt wird, was wirklich herauskommt
        except RuntimeError:
            raise AuszugFehler("mit Passwort geschuetzt")
        except (zipfile.BadZipFile, OSError, EOFError, NotImplementedError, ValueError):
            raise AuszugFehler("kein lesbares Dokument")
        except Exception:                        # noqa: BLE001 - zlib.error
            raise AuszugFehler("kein lesbares Dokument")
        self.summe += len(roh)
        if len(roh) > TEIL_MAX or self.summe > GESAMT_MAX:
            raise AuszugFehler("ausgepackt zu gross")
        # Office schreibt keine DTD; mit ihr kaemen Entitaeten. Auch in UTF-16
        if b"<!DOCTYPE" in roh or b"<!ENTITY" in roh or b"<\x00!\x00D" in roh or b"\x00<\x00!\x00D" in roh:
            raise AuszugFehler("unzulaessiges XML")
        try:
            return ET.fromstring(roh)
        except (ET.ParseError, ValueError):
            raise AuszugFehler("kein lesbares Dokument")

    def verweise(self, teil):
        """Id -> Zielteil aus der .rels-Datei eines Teils (nur innerhalb des Pakets)."""
        ordner, name = teil.rsplit("/", 1)
        wurzel = self.xml("%s/_rels/%s.rels" % (ordner, name), pflicht=False)
        aus = {}
        for r in (wurzel if wurzel is not None else []):
            if r.get("TargetMode") == "External":
                continue
            ziel = r.get("Target") or ""
            teile = [] if ziel.startswith("/") else ordner.split("/")
            for t in ziel.strip("/").split("/"):
                if t == "..":
                    teile = teile[:-1]
                elif t not in ("", "."):
                    teile.append(t)
            aus[r.get("Id")] = ("/".join(teile), (r.get("Type") or "").rsplit("/", 1)[-1])
        return aus


def _art(e):
    """Der Name eines Elements ohne Namensraum ('' fuer Kommentare)."""
    return e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) else ""


def _attr(e, name):
    for k, v in e.attrib.items():
        if k.rsplit("}", 1)[-1] == name:
            return v
    return None


def _zelle(zeilen):
    return " / ".join(z.strip() for z in zeilen if z.strip())


# Word: was Text ist, und was doppelt stuende (Fallback) oder keiner ist
_WORD_UEBERGEHEN = {"Fallback", "pPr", "rPr", "sectPr", "tblPr", "tcPr", "trPr", "instrText", "delText", "del"}


def _versteckt(lauf):
    for rpr in (x for x in lauf if _art(x) == "rPr"):
        for v in (x for x in rpr if _art(x) == "vanish"):
            return _attr(v, "val") not in ("0", "false", "off")
    return False


def _word_absatz(e, stuecke, nebenbei):
    for k in e:
        a = _art(k)
        if a in _WORD_UEBERGEHEN:
            continue
        if a == "r" and _versteckt(k):           # ausgeblendet: sieht in Word niemand
            continue
        if a == "t":                             # auch m:t einer Formel
            stuecke.append(k.text or "")
        elif a == "tab":
            stuecke.append("\t")
        elif a in ("br", "cr"):
            stuecke.append("\n")
        elif a == "noBreakHyphen":
            stuecke.append("-")
        elif a == "txbxContent":                 # ein Textfeld: eigene Zeilen danach
            _word_bloecke(k, nebenbei)
        else:
            _word_absatz(k, stuecke, nebenbei)


def _word_bloecke(e, aus):
    for k in e:
        a = _art(k)
        if a == "p":
            stuecke, nebenbei = [], []
            _word_absatz(k, stuecke, nebenbei)
            text = "".join(stuecke).strip("\n")
            stil = ""
            liste = False
            ppr = next((x for x in k if _art(x) == "pPr"), None)
            for x in (ppr if ppr is not None else []):
                if _art(x) == "pStyle":
                    stil = _attr(x, "val") or ""
                elif _art(x) == "numPr":
                    liste = True
            m = re.match(r"(?:heading|berschrift|überschrift)\s*([1-6])$", stil, re.I)
            if text.strip():
                if m:
                    text = "\n" + "#" * int(m.group(1)) + " " + text.strip()
                elif stil.lower() in ("title", "titel"):
                    text = "# " + text.strip()
                elif liste:
                    text = "- " + text
            aus.append(text)
            aus.extend(nebenbei)
        elif a == "tbl":
            for zeile in (x for x in k if _art(x) == "tr"):
                zellen = []
                for tc in (x for x in zeile if _art(x) == "tc"):
                    innen = []
                    _word_bloecke(tc, innen)
                    zellen.append(_zelle(innen))
                aus.append("| " + " | ".join(zellen) + " |")
            aus.append("")
        elif a in _WORD_UEBERGEHEN:
            continue
        else:                                    # sdt, sdtContent, ins, customXml …
            _word_bloecke(k, aus)


def word(roh):
    p = _Paket(roh)
    koerper = next((k for k in p.xml("word/document.xml") if _art(k) == "body"), None)
    aus = []
    if koerper is not None:
        _word_bloecke(koerper, aus)
    for teil, titel in (("word/footnotes.xml", "Fussnoten"), ("word/endnotes.xml", "Endnoten")):
        wurzel = p.xml(teil, pflicht=False)
        noten = []
        for n in (wurzel if wurzel is not None else []):
            if _attr(n, "type"):                 # Trennlinien
                continue
            innen = []
            _word_bloecke(n, innen)
            if _zelle(innen):
                noten.append("[%s] %s" % (_attr(n, "id"), _zelle(innen)))
        if noten:
            aus += ["", "--- %s ---" % titel] + noten
    return "\n".join(aus), None


def _folientext(e, aus):
    """Absaetze und Tabellen einer PowerPoint-Folie, in Lesereihenfolge."""
    for k in e:
        a = _art(k)
        if a == "Fallback":
            continue
        if a == "p":
            text = "".join((x.text or "") if _art(x) == "t" else "\n" if _art(x) == "br" else ""
                           for x in k.iter())
            if text.strip():
                aus.append(text.strip())
        elif a == "tbl":
            for zeile in (x for x in k if _art(x) == "tr"):
                zellen = []
                for tc in (x for x in zeile if _art(x) == "tc"):
                    innen = []
                    _folientext(tc, innen)
                    zellen.append(_zelle(innen))
                aus.append("| " + " | ".join(zellen) + " |")
        else:
            _folientext(k, aus)


def powerpoint(roh):
    p = _Paket(roh)
    haupt = p.xml("ppt/presentation.xml")
    ziele = p.verweise("ppt/presentation.xml")
    aus, nr = [], 0
    for e in haupt.iter():
        if _art(e) != "sldId":
            continue
        # id und r:id heissen ohne Namensraum gleich - gemeint ist r:id
        rid = next((v for k, v in e.attrib.items() if k.endswith("}id")), None)
        teil = ziele.get(rid, ("", ""))[0]
        folie = p.xml(teil, pflicht=False) if teil else None
        nr += 1
        zeilen = []
        if folie is not None:
            _folientext(folie, zeilen)
            for ziel, art in p.verweise(teil).values():
                if art != "notesSlide":
                    continue
                notiz = p.xml(ziel, pflicht=False)
                innen = []
                if notiz is not None:
                    _folientext(notiz, innen)
                innen = [z for z in innen if not re.fullmatch(r"\d{1,4}", z)]     # die Foliennummer
                if innen:
                    zeilen += ["Notizen:"] + innen
        weg = folie is not None and folie.get("show") in ("0", "false")
        aus.append("--- Folie %d%s ---\n%s\n" % (nr, " (ausgeblendet)" if weg else "", "\n".join(zeilen)))
    return "\n".join(aus), None


# --------------------------------------------------------------- Tabellen

_DATUM_IDS = set(range(14, 23)) | {45, 46, 47}


def _datum(wert, ab1904):
    """Excel speichert ein Datum als Zahl der Tage - „46368“ waere falsch gelesen."""
    import datetime
    tage = float(wert)
    if not 0 <= tage < 2_958_466:
        return None
    if tage < 1:
        s = round(tage * 86400)
        return "%02d:%02d" % (s // 3600, s % 3600 // 60) + (":%02d" % (s % 60) if s % 60 else "")
    basis = datetime.datetime(1904, 1, 1) if ab1904 else \
        datetime.datetime(1899, 12, 30 if tage >= 60 else 31)      # der 29. 2. 1900, den es nie gab
    d = basis + datetime.timedelta(seconds=round(tage * 86400))
    return d.strftime("%Y-%m-%d") if d.hour == d.minute == d.second == 0 else d.strftime("%Y-%m-%d %H:%M")


def _spalte(bezug):
    n = 0
    for c in re.match(r"[A-Z]{0,3}", bezug or "").group(0):
        n = n * 26 + ord(c) - 64
    return n - 1


def excel(roh):
    p = _Paket(roh)
    mappe = p.xml("xl/workbook.xml")
    ziele = p.verweise("xl/workbook.xml")
    texte = []
    w = p.xml("xl/sharedStrings.xml", pflicht=False)
    for si in (w if w is not None else []):
        texte.append("".join(x.text or "" for r in si if _art(r) in ("t", "r")
                             for x in r.iter() if _art(x) == "t")[:ZELLE_MAX])
    datum = []
    stile = p.xml("xl/styles.xml", pflicht=False)
    if stile is not None:
        eigene = {}
        for e in stile.iter():
            if _art(e) == "numFmt":
                # ohne "Text", [Farbe] und \-Zeichen: bleibt ein d, m, y, h, s?
                form = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.|_.|\*.', "", (e.get("formatCode") or "")[:255])
                eigene[e.get("numFmtId")] = bool(re.search(r"[dmyhsjt]", form, re.I)) and \
                    "general" not in form.lower()
        for e in stile:
            if _art(e) == "cellXfs":
                for x in e:
                    i = x.get("numFmtId") or "0"
                    datum.append(eigene.get(i, i.isdigit() and int(i) in _DATUM_IDS))
    ab1904 = any(_art(e) == "workbookPr" and e.get("date1904") in ("1", "true") for e in mappe)
    aus, laenge, hinweis = [], 0, None
    for blatt in (e for e in mappe.iter() if _art(e) == "sheet"):
        rid = next((v for k, v in blatt.attrib.items() if k.endswith("}id")), None)
        teil = ziele.get(rid, ("", ""))[0]
        wurzel = p.xml(teil, pflicht=False) if teil.startswith("xl/worksheets/") else None
        if wurzel is None:
            continue
        zeilen = []
        for zeile in (e for e in wurzel.iter() if _art(e) == "row"):
            werte = []
            for c in (x for x in zeile if _art(x) == "c"):
                s = _spalte(c.get("r")) if c.get("r") else len(werte)
                if s >= SPALTEN_MAX:
                    hinweis = "nur die ersten %d Spalten" % SPALTEN_MAX
                    break
                while len(werte) < s:
                    werte.append("")
                art = c.get("t")
                v = next((x.text or "" for x in c if _art(x) == "v"), "")
                if art == "s":
                    v = texte[int(v)] if v.isdigit() and int(v) < len(texte) else ""
                elif art == "inlineStr":
                    v = "".join(x.text or "" for x in c.iter() if _art(x) == "t")
                elif art == "b":
                    v = "WAHR" if v == "1" else "FALSCH"
                elif art in (None, "n") and v:
                    st = c.get("s") or "0"
                    if st.isdigit() and int(st) < len(datum) and datum[int(st)]:
                        try:
                            v = _datum(v, ab1904) or v
                        except (ValueError, OverflowError):
                            pass
                werte.append(" ".join(v[:ZELLE_MAX].split()))
            while werte and not werte[-1]:
                werte.pop()
            if werte:
                zeilen.append("\t".join(werte))
                laenge += len(zeilen[-1])
            if laenge > TEXT_MAX:
                break
        weg = " (ausgeblendet)" if blatt.get("state") in ("hidden", "veryHidden") else ""
        aus.append("--- Tabelle „%s“%s ---\n%s\n" % (blatt.get("name") or "", weg, "\n".join(zeilen)))
        if laenge > TEXT_MAX:
            break
    return "\n".join(aus), hinweis


# ------------------------------------------------------------ LibreOffice

def _odf_text(e):
    aus = [e.text or ""]
    for k in e:
        a = _art(k)
        if a == "s":
            n = _attr(k, "c") or "1"
            aus.append(" " * min(int(n) if n.isdigit() else 1, 100))
        elif a == "tab":
            aus.append("\t")
        elif a == "line-break":
            aus.append("\n")
        elif a not in ("annotation", "tracked-changes", ""):
            aus.append(_odf_text(k))
        aus.append(k.tail or "")
    return "".join(aus)


def _odf_bloecke(e, aus, zaehler):
    for k in e:
        a = _art(k)
        if a in ("annotation", "tracked-changes", "forms", ""):
            continue
        if a == "h":
            n = _attr(k, "outline-level") or "1"
            aus.append("\n" + "#" * min(int(n) if n.isdigit() else 1, 6) + " " + _odf_text(k).strip())
        elif a == "p":
            aus.append(_odf_text(k))
        elif a == "page":
            zaehler[0] += 1
            aus.append("\n--- Folie %d ---" % zaehler[0])
            _odf_bloecke(k, aus, zaehler)
        elif a == "notes":
            innen = []
            _odf_bloecke(k, innen, zaehler)
            if _zelle(innen):
                aus += ["Notizen:"] + [z for z in innen if z.strip()]
        elif a == "table":
            name = _attr(k, "name")
            aus.append("\n--- Tabelle „%s“ ---" % name if name else "")
            for zeile in (x for x in k.iter() if _art(x) == "table-row"):
                zellen = []
                for tc in (x for x in zeile if _art(x) in ("table-cell", "covered-table-cell")):
                    innen = []
                    _odf_bloecke(tc, innen, zaehler)
                    n = _attr(tc, "number-columns-repeated") or "1"
                    mal = int(n) if n.isdigit() else 1
                    zellen += [_zelle(innen)[:ZELLE_MAX]] * min(mal, max(0, SPALTEN_MAX - len(zellen)))
                while zellen and not zellen[-1]:
                    zellen.pop()
                if zellen:
                    aus.append("\t".join(zellen))
                    zaehler[1] += len(aus[-1])
                if zaehler[1] > TEXT_MAX:
                    return
        else:
            _odf_bloecke(k, aus, zaehler)


def libreoffice(roh):
    p = _Paket(roh)
    koerper = next((k for k in p.xml("content.xml") if _art(k) == "body"), None)
    if koerper is None:                          # mit Passwort: content.xml ist kein XML
        raise AuszugFehler("kein lesbares Dokument")
    aus = []
    _odf_bloecke(koerper, aus, [0, 0])     # Foliennummer, Zeichen in Tabellen
    return "\n".join(aus), None


# ------------------------------------------------------------- der Prozess

def lesen(roh, endung, frist=FRIST):
    """(text, hinweis) - im eigenen Prozess, siehe auszug()."""
    f = ((lambda r: pdf(r, frist)) if endung == ".pdf" else
         word if endung in (".docx", ".docm", ".dotx") else
         powerpoint if endung in (".pptx", ".pptm", ".potx") else
         excel if endung in (".xlsx", ".xlsm") else
         libreoffice if endung in (".odt", ".odp", ".ods") else None)
    if f is None:
        raise AuszugFehler("dieses Format wird nicht gelesen")
    try:
        text, hinweis = f(roh)
    except RecursionError:
        raise AuszugFehler("zu tief verschachtelt")
    except MemoryError:
        raise AuszugFehler("zu gross")
    # Nichts, was JSON oder die Anzeige stoert: halbe Surrogate, NUL, Steuerzeichen
    text = text.encode("utf-8", "replace").decode("utf-8")
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text.replace("\r\n", "\n").replace("\r", "\n"))
    text = re.sub(r"\n{3,}", "\n\n", text).strip("\n") + "\n"
    # Die Trennzeilen allein sind kein Inhalt (leere Folien, leere Tabellen)
    if not re.search(r"\w", re.sub(r"(?m)^--- .* ---$", "", text)):
        raise AuszugFehler("kein Text darin")
    if len(text) > TEXT_MAX:
        text = text[:TEXT_MAX]
        hinweis = ", ".join(h for h in (hinweis, "gekuerzt auf %d Zeichen" % TEXT_MAX) if h)
    return text, hinweis


def main():
    endung = sys.argv[1] if len(sys.argv) > 1 else ""
    frist = float(sys.argv[2]) if len(sys.argv) > 2 else FRIST
    # Zweites Netz neben dem Elternprozess: endet auch, wenn der weg ist
    uhr = threading.Timer(frist + 2, os._exit, [3])
    uhr.daemon = True
    uhr.start()
    try:
        text, hinweis = lesen(sys.stdin.buffer.read(BYTES_MAX + 1), endung, frist)
        d = {"text": text, "hinweis": hinweis}
    except AuszugFehler as e:
        d = {"fehler": str(e)}
    except Exception as e:                       # noqa: BLE001 - ein Satz statt eines Stapels
        d = {"fehler": "nicht lesbar (%s)" % type(e).__name__}
    sys.stdout.buffer.write(json.dumps(d).encode("ascii"))
    sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
