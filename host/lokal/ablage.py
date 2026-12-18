"""ablage.py -- Der eine Ort, an dem die Werkstatt in ein Projekt schreibt.

Ein Projekt ist ein Ordner mit Unterlagen (Skripten, Uebungen, andere
Vortraege), dem vertraut wird: Das Modell darf darin lesen (lesen.py). Ein
Vortrag hat eine **Ablage** - einen Ordner im Teilbaum des Projekts mit
index.html und folien.js. Geschrieben wird nur dort, und nur hier:

    folien.js
    README.md
    .slidewright/chat.json
    .slidewright/verlauf/<marke>.js
    .slidewright/bau/<nr>.json

Dazu `neuer_vortrag()`, das eine Ablage aus der Vorlage anlegt. Alles
andere im Projekt - skript/, uebungen/, ein fremder Vortrag als Vorbild -
wird auf keinem Weg beschrieben (CLAUDE.md, Projekte; Regel 7: genau ein
Schreibweg).

Und `in_den_papierkorb()` (Nutzer, 12. Dezember 2026): eine Datei oder ein Ordner
des Projektbaums in den Papierkorb - nur auf Klick des Nutzers, nie fuer das
Modell, nie endgueltig.

Was geprueft wird, bevor etwas geschrieben wird:

- Die Ablage liegt (aufgeloest) im Projekt.
- Kein Teil des Pfads vom Projekt bis zum Ziel ist ein Verweis (Junction,
  Symlink): realpath() saehe eine Junction, die gerade erst angelegt
  wurde, nicht rechtzeitig. OneDrive-Platzhalter sind auch Reparse-Punkte,
  aber keine Verweise - unterschieden am Merkmal "Name-Surrogat".
- Das Ziel steht auf der Liste oben.
- Geschrieben wird daneben (.neu) und dann umbenannt: Ein Abbruch laesst
  keine halbe Datei, und ein Hardlink auf das Ziel wird ersetzt, nicht
  durchschrieben.

Welches Projekt gilt, setzt der Dienst beim Oeffnen (`projekt_setzen`).
Ohne Projekt gilt die Ablage als ihr eigenes Projekt (Altbestand: ein
Vortragsordner, wie vorlage/, der direkt geoeffnet wird).

Reines Python.
"""

import base64
import hashlib
import io
import json
import os
import re
import shutil
import stat
import tempfile
import unicodedata

ERLAUBT = (
    re.compile(r"^folien\.js$"),
    re.compile(r"^README\.md$"),
    # Neue Klassen, die das Modell mit einer Folie anhaengt (28. November
    # 2026, Regel 4: benannte Klassen sind Vokabular) - nur ueber
    # werkstatt._css_anhaengen, gepruefte Anhaenge (css_regeln.py)
    re.compile(r"^eigen\.css$"),
    # Die Gestaltungsvorlage des Vortrags - geaendert nur ueber
    # werkstatt._thema_aendern, gepruefte Werte und Regeln (thema.anwenden)
    re.compile(r"^thema\.css$"),
    re.compile(r"^\.slidewright/verlauf/[0-9]{8}-[0-9]{6}-[0-9]{3}-thema\.css$"),
    re.compile(r"^\.slidewright/chat\.json$"),
    re.compile(r"^\.slidewright/quellen\.json$"),
    re.compile(r"^\.slidewright/verlauf/[0-9]{8}-[0-9]{6}-[0-9]{3}-[a-z]{1,20}\.js$"),
    re.compile(r"^\.slidewright/verlauf/[0-9]{8}-[0-9]{6}-[0-9]{3}-readme\.md$"),
    re.compile(r"^\.slidewright/bau/[A-Za-z0-9_-]{1,40}\.json$"),
    re.compile(r"^\.slidewright/verlauf/[0-9]{8}-[0-9]{6}-[0-9]{3}-kern\.json$"),
    re.compile(r"^\.slidewright/verlauf/[0-9]{8}-[0-9]{6}-[0-9]{3}-css\.css$"),
    # Das Arbeitsblatt (29. November 2026): Daten, kein Code - nur ueber
    # werkstatt._blatt_schreiben, gepruefte Fassung (blatt_text_pruefen)
    re.compile(r"^blatt\.js$"),
    re.compile(r"^\.slidewright/verlauf/[0-9]{8}-[0-9]{6}-[0-9]{3}-blatt\.txt$"),
)

# „kern/ aktualisieren“ (Fahrplan 7c): nur diese Dateien, nur ueber
# kern_aktualisieren() - nie ueber schreiben(), ERLAUBT nennt sie nicht
KERN_DATEIEN = ("stil.css", "vortrag.js", "helfer.js", "bauteile.js", "arbeitsblatt.js", "arbeitsblatt.css")
KERN_GROESSE = 2_000_000
# OFFLINE | RECALL_ON_OPEN | RECALL_ON_DATA_ACCESS: OneDrive holte sie erst
_NUR_ONLINE = 0x1000 | 0x40000 | 0x400000
# Der Lader der Vorlage, wie einzeldatei.py ihn kennt - dasselbe Muster.
# Liste und write-Argument sind begrenzt und die Liste endet vor jedem "<":
# ohne Grenze lief [^\]]* von jedem Anfang bis ans Dateiende, 900 KB
# brauchten 75 s - bei jedem GET /api/lage (sicherheits-pruefer, 7c).
_LADER = re.compile(
    r"<script>\s*\(function\s*\(\)\s*\{\s*var\s+q\s*=\s*location\.search;\s*"
    r"\[(?P<liste>[^\]<]{0,4000})\]\s*\.forEach\(function\s*\(d\)\s*\{\s*"
    r"document\.write\([^;]{0,400}\);\s*\}\);\s*\}\)\(\);\s*</script>",
    re.S)
# Elemente, deren Inhalt kein Skript ist - ein Lader darin ist eine Attrappe
_KEIN_SKRIPT = re.compile(r"<(textarea|template|noscript|xmp|noembed|noframes|iframe|title|style)\b", re.I)


def ohne_kommentare(seite):
    """Die Seite ohne <!-- … -->. Mit str.find statt <!--.*?-->: Tausend
    offene <!-- ohne Ende liessen den Ausdruck je bis ans Dateiende laufen."""
    aus, i = [], 0
    while True:
        a = seite.find("<!--", i)
        if a < 0:
            aus.append(seite[i:])
            break
        aus.append(seite[i:a])
        e = seite.find("-->", a + 4)
        if e < 0:
            break
        i = e + 3
    return "".join(aus)


def _ohne_fremde_elemente(seite):
    """Ohne den Inhalt von textarea, template, noscript und Verwandten -
    ein Lader dort wird nie ausgefuehrt (sicherheits-pruefer, 7c)."""
    aus, i = [], 0
    while True:
        m = _KEIN_SKRIPT.search(seite, i)
        if not m:
            aus.append(seite[i:])
            break
        aus.append(seite[i:m.start()])
        e = re.compile(r"</%s\s*>" % m.group(1), re.I).search(seite, m.end())
        if not e:
            break
        i = e.end()
    return "".join(aus)

# Was aus der Vorlage in einen neuen Vortrag kommt (dazu kern/)
# thema.css liegt nicht in der Vorlage, sondern kommt aus werkstatt/themen/
VORLAGE_DATEIEN = ("index.html", "folien.js", "bilder.js", "eigen.css", "thema.css")

# Die Musterfolien der gewaehlten Gestaltungsvorlage - nur beim Anlegen geschrieben
MUSTER = ".slidewright/muster.js"
MUSTER_GROESSE = 40_000

GERAETE = re.compile(r"^(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]|conin\$|conout\$)(\.|$)",
                     re.I)

_REPARSE = 0x400                  # FILE_ATTRIBUTE_REPARSE_POINT
_NAME_SURROGAT = 0x20000000       # Junction, Symlink - nicht OneDrive

SUCHE_TIEFE = 4
SUCHE_EINTRAEGE = 5000
UEBERGEHEN = {"kern", "node_modules", "__pycache__"}

_projekt = None
_sperren = []          # Ordner, in die nie geschrieben wird (das Programm)
PFAD_MAX = 230         # Windows ohne Langpfade: 260, mit Luft fuer kern/...


class AblageFehler(Exception):
    """Ein Schreiben, das nicht stattfindet - mit Satz fuer die Oberflaeche."""


def projekt_setzen(pfad):
    """Welches Projekt gilt. None: jede Ablage ist ihr eigenes Projekt."""
    global _projekt
    _projekt = os.path.abspath(pfad) if pfad else None


def projekt():
    return _projekt


def sperren_setzen(ordner):
    """Ordner, die nie Ablage werden und in denen nie etwas entsteht - der
    Programmordner und die Werkstatt selbst. Auch dann nicht, wenn ein
    Projekt sie enthaelt (E:\\Schule\\ mit Slidewright\\ darin; gefunden
    vom sicherheits-pruefer, 6a)."""
    global _sperren
    _sperren = [os.path.realpath(o) for o in ordner if o]


def gesperrt(pfad):
    return any(_unterhalb(pfad, s) for s in _sperren)


def _norm(p):
    return os.path.normcase(os.path.realpath(p))


def _unterhalb(pfad, basis):
    pfad, basis = _norm(pfad), _norm(basis)
    return pfad == basis or pfad.startswith(basis.rstrip(os.sep) + os.sep)


def ist_verweis(pfad):
    """Junction oder Symlink? Ein OneDrive-Platzhalter ist keiner."""
    try:
        s = os.lstat(pfad)
    except OSError:
        return False
    if os.path.islink(pfad):
        return True
    attr = getattr(s, "st_file_attributes", 0)
    if attr & _REPARSE:
        tag = getattr(s, "st_reparse_tag", 0)
        return bool(tag & _NAME_SURROGAT) or tag == 0
    return False


def name_taugt(name):
    """Taugt das als Teil eines Ordnernamens fuer einen neuen Vortrag?"""
    if not isinstance(name, str) or not name or len(name) > 80:
        return False
    if name in (".", "..") or name.startswith(".") or name.endswith((".", " ")) or name != name.strip():
        return False
    if any(c in name for c in '<>:"/\\|?*') or GERAETE.match(name):
        return False
    # Ein 8.3-Kurzname (VORTRA~1) zeigt auf einen anderen Ordner, als er heisst
    if re.search(r"~[0-9]", name):
        return False
    if name.lower() in ("kern", "node_modules", "__pycache__"):
        return False
    return not any(unicodedata.category(c) in ("Cc", "Cf", "Co", "Cs", "Zl", "Zp") for c in name)


def ist_vortrag(ordner):
    """Ein Vortrag ist ein Ordner mit index.html und folien.js."""
    return os.path.isfile(os.path.join(ordner, "index.html")) and \
        os.path.isfile(os.path.join(ordner, "folien.js"))


def _grenze(ablage):
    """Das Projekt, in dem diese Ablage liegen muss."""
    return _projekt or os.path.abspath(ablage)


def _lexikalisch_unterhalb(pfad, basis):
    pfad, basis = os.path.normcase(os.path.abspath(pfad)), os.path.normcase(os.path.abspath(basis))
    return pfad == basis or pfad.startswith(basis.rstrip(os.sep) + os.sep)


def _kein_verweis_bis(basis, ziel):
    """Jeder Teil von basis (ausschliesslich) bis ziel (einschliesslich,
    soweit es ihn gibt) darf kein Verweis sein."""
    rel = os.path.relpath(ziel, basis)
    if rel == ".":
        return
    p = basis
    for teil in rel.split(os.sep):
        p = os.path.join(p, teil)
        if not os.path.lexists(p):
            return
        if ist_verweis(p):
            raise AblageFehler("Auf dem Weg zur Datei liegt ein Verweis (%s) - dort wird nicht geschrieben."
                               % os.path.relpath(p, basis).replace(os.sep, "/"))


def _ablage_pruefen(ablage, projekt=None):
    """Die Ablage liegt im Projekt, ohne Verweis dazwischen, und ist ein Vortrag."""
    if not isinstance(ablage, str) or not ablage or "\x00" in ablage:
        raise AblageFehler("Keine Ablage.")
    grenze = (os.path.abspath(projekt) if projekt else _grenze(ablage))
    voll = os.path.abspath(ablage)
    # Beides: der Schreibweise nach (sonst laesst sich nicht jeder Teil auf
    # Verweise pruefen) und aufgeloest (8.3-Namen, Gross/Klein)
    if not _lexikalisch_unterhalb(voll, grenze) or not _unterhalb(voll, grenze):
        raise AblageFehler("Die Ablage liegt nicht im Projekt.")
    _kein_verweis_bis(grenze, voll)
    if gesperrt(voll):
        raise AblageFehler("Dieser Ordner gehoert zum Programm und wird nicht beschrieben.")
    if not ist_vortrag(voll):
        raise AblageFehler("Dieser Ordner ist kein Vortrag (index.html und folien.js fehlen).")
    return voll


def _ziel(ablage, rel):
    ablage = _ablage_pruefen(ablage)
    if not isinstance(rel, str) or not any(m.match(rel) for m in ERLAUBT):
        raise AblageFehler("Dorthin schreibt die Werkstatt nicht: %s" % str(rel)[:80])
    ziel = os.path.join(ablage, *rel.split("/"))
    _kein_verweis_bis(ablage, ziel)
    return ablage, ziel


def schreiben(ablage, rel, text):
    """Schreibt text (str) nach ablage/rel - nur, was ERLAUBT nennt."""
    ablage, ziel = _ziel(ablage, rel)
    ordner = os.path.dirname(ziel)
    if not os.path.isdir(ordner):
        # Nur .slidewright/ und darin verlauf/, bau/ werden angelegt
        os.makedirs(ordner, exist_ok=True)
        _kein_verweis_bis(ablage, ziel)
    _ersetzen(ziel, text.encode("utf-8"))
    if rel in ("folien.js", "blatt.js", "README.md"):
        # Beim Speichern bekommt der Vortrag seine .slidewright bzw. deren
        # Mindestfassung angehoben - nie beim blossen Oeffnen
        try:
            dokument_schreiben(ablage)
        except (AblageFehler, OSError):
            # Eine eigene Datei gleichen Namens bleibt; und ist sie gesperrt
            # (Virenscanner, OneDrive), ist folien.js trotzdem geschrieben -
            # die Antwort darf dann nicht „gescheitert“ sagen (N7)
            pass
    return ziel


# ------------------------------------------------------- Die eigene Endung

# Ein Vortrag als Dokument von Slidewright (Nutzer, 2. Dezember 2026; Plan
# des architekt): <Ordner>.slidewright neben der index.html. Doppelklick
# oeffnet Slidewright mit diesem Vortrag. Darin nur Zahlen - kein Pfad, kein
# Projekt, kein Titel: Die Datei kann auf nichts ausserhalb ihres Ordners
# zeigen und sich nichts zusprechen (auch kein Vertrauen, Regel 6).
DOKUMENT_ENDUNG = ".slidewright"
DOKUMENT_FORMAT = 1
DOKUMENT_MAX = 4096
_PROGRAMM = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_FASSUNG = re.compile(r"kern-fassung:\s*(\d+)")


def kern_fassung(ressourcen=None):
    """Die kern-fassung der Werkstatt (Kopf von kern/vortrag.js), 0 wenn unbekannt."""
    try:
        with open(os.path.join(ressourcen or _PROGRAMM, "kern", "vortrag.js"), encoding="utf-8") as f:
            m = _FASSUNG.search(f.read(4000))
    except OSError:
        return 0
    return int(m.group(1)) if m else 0


def dokument_name(ablage):
    """<Ordnername>.slidewright - oder AblageFehler, wenn der Name nicht taugt."""
    name = os.path.basename(os.path.abspath(ablage)) + DOKUMENT_ENDUNG
    if not name_taugt(name):
        raise AblageFehler("Der Ordnername taugt nicht als Dateiname.")
    return name


def _dokument_paare(paare):
    if any(k == "__proto__" for k, _ in paare):
        raise AblageFehler("Feld __proto__")
    return dict(paare)


def dokument_inhalt(roh):
    """Das geprufte Objekt einer .slidewright - oder AblageFehler mit Satz."""
    if not isinstance(roh, bytes) or len(roh) > DOKUMENT_MAX:
        raise AblageFehler("Die .slidewright-Datei ist zu gross.")
    try:
        d = json.loads(roh.decode("utf-8"), object_pairs_hook=_dokument_paare)
    except (ValueError, UnicodeDecodeError, AblageFehler):
        raise AblageFehler("Die .slidewright-Datei ist kein Slidewright-Dokument.")
    if not isinstance(d, dict) or d.get("slidewright") != "vortrag":
        raise AblageFehler("Die .slidewright-Datei ist kein Slidewright-Dokument.")
    for feld in ("format", "kern"):
        if not isinstance(d.get(feld), int) or isinstance(d.get(feld), bool) or not 0 <= d[feld] <= 100000:
            raise AblageFehler("Die .slidewright-Datei nennt kein gueltiges „%s“." % feld)
    return d


def dokument_lesen(ablage):
    """Das Objekt der .slidewright des Vortrags, None ohne. AblageFehler, wenn
    sie da, aber kein Slidewright-Dokument ist."""
    roh = _roh_lesen(ablage, dokument_name(ablage), DOKUMENT_MAX)
    return None if roh is None else dokument_inhalt(roh)


def dokument_passt(ablage, ressourcen=None):
    """None, wenn diese Werkstatt den Vortrag oeffnen darf - sonst ein Satz.
    Ein neuerer Vortrag (hoehere kern-fassung oder unbekanntes Format) wird
    nicht geoeffnet: Er saehe hier kaputt aus."""
    try:
        d = dokument_lesen(ablage)
    except AblageFehler:
        return None                   # eine fremde Datei gleichen Namens: nicht unsere Sache
    if d is None:
        return None
    if d["format"] > DOKUMENT_FORMAT:
        return "Dieser Vortrag stammt aus einem neueren Slidewright (Format %d) - bitte aktualisieren." % d["format"]
    eigene = kern_fassung(ressourcen)
    if d["kern"] > eigene:
        return ("Dieser Vortrag braucht ein neueres Slidewright (kern-Fassung %d, dieses hat %d) - "
                "bitte aktualisieren." % (d["kern"], eigene))
    return None


def dokument_schreiben(ablage, ressourcen=None, projekt=None):
    """Schreibt <Ordner>.slidewright: Format und Mindestfassung (die eigene
    kern-fassung, nie abwaerts). Ueberschrieben wird nur eine Datei, die
    selbst ein Slidewright-Dokument ist. Liefert den Namen. projekt: das
    Projekt, in dem die Ablage liegen muss - ohne Angabe das offene."""
    ablage = _ablage_pruefen(ablage, projekt)
    name = dokument_name(ablage)
    try:
        alt = _roh_lesen(ablage, name, DOKUMENT_MAX)
    except AblageFehler:
        raise AblageFehler("Neben der index.html liegt schon eine eigene %s - die bleibt." % name)
    kern = kern_fassung(ressourcen)
    if alt is not None:
        try:
            d = dokument_inhalt(alt)
        except AblageFehler:
            raise AblageFehler("Neben der index.html liegt schon eine eigene %s - die bleibt." % name)
        kern = max(kern, d["kern"])
        if d["format"] == DOKUMENT_FORMAT and d["kern"] == kern:
            return name                    # schon so
    text = json.dumps({"slidewright": "vortrag", "format": DOKUMENT_FORMAT, "kern": kern}) + "\n"
    ziel = os.path.join(ablage, name)
    _kein_verweis_bis(ablage, ziel)
    _ersetzen(ziel, text.encode("utf-8"))
    return name


def _ersetzen(ziel, roh):
    """Schreibt daneben und benennt um. Die Nebendatei entsteht neu und
    exklusiv (mkstemp: O_EXCL) - eine vorhandene "folien.js.neu" als
    Hardlink oder Symlink auf eine fremde Datei wuerde sonst
    durchgeschrieben (sicherheits-pruefer, 6a)."""
    vorlaeufig = _nebendatei(ziel, roh)
    try:
        os.replace(vorlaeufig, ziel)
    except BaseException:
        _weg(vorlaeufig)
        raise


def _nebendatei(ziel, roh):
    """Die Nebendatei zu ziel, fertig geschrieben, mit den Rechten der
    alten Datei (sonst 0644): mkstemp legt 0600 an, und ein Vortrag, der
    so auf einen Schulserver kopiert wird, ist dort nicht lesbar."""
    fd, vorlaeufig = tempfile.mkstemp(dir=os.path.dirname(ziel), prefix=os.path.basename(ziel) + ".",
                                      suffix=".neu")
    try:
        with io.open(fd, "wb") as f:
            f.write(roh)
        try:
            modus = stat.S_IMODE(os.stat(ziel).st_mode)
        except OSError:
            modus = 0o644
        os.chmod(vorlaeufig, modus | stat.S_IWRITE)
    except BaseException:
        _weg(vorlaeufig)
        raise
    return vorlaeufig


def _weg(pfad):
    try:
        os.remove(pfad)
    except OSError:
        pass


def lesen(ablage, rel, hoechstens):
    """Liest ablage/rel als Text - fuer README.md und Zwischenstaende, die
    die Oberflaeche zurueckbekommt. Dieselben Pruefungen wie beim Schreiben
    (Ablage im Projekt, kein Verweis auf dem Weg, nur Ziele aus ERLAUBT),
    dazu: eine Datei mit nur einem Namen (ein Hardlink auf einen Schluessel
    kam sonst bis in die Oberflaeche - sicherheits-pruefer, 6b) und
    hoechstens so viele Bytes. Liefert "" fuer eine Datei, die es nicht
    gibt; wirft AblageFehler fuer eine, die nicht gelesen wird."""
    ablage, ziel = _ziel(ablage, rel)
    return _datei_lesen(ziel, ablage, hoechstens)


def _datei_lesen(ziel, ablage, hoechstens):
    _kein_verweis_bis(ablage, ziel)
    if not os.path.lexists(ziel):
        return ""
    if ist_verweis(ziel) or not os.path.isfile(ziel):
        raise AblageFehler("Das ist keine gewoehnliche Datei.")
    s = os.stat(ziel)
    if s.st_nlink > 1:
        raise AblageFehler("Die Datei hat mehrere Namen (Hardlink) - sie wird nicht gelesen.")
    if s.st_size > hoechstens:
        raise AblageFehler("Die Datei ist zu gross.")
    with io.open(ziel, encoding="utf-8", errors="replace", newline="") as f:
        return f.read(hoechstens)


# Was ablage.veroeffentlichen ueberschreiben darf: nur eine Datei, die
# einzeldatei.py erzeugt hat (dort MARKE, hier doppelt, damit ablage.py
# nichts importiert). Gesucht nur im Kopf.
VEROEFFENTLICHT_MARKE = b"<!-- Slidewright: ein Vortrag als eine Datei."
VEROEFFENTLICHT_MAX = 60_000_000


def veroeffentlicht_name(ablage, zusatz=""):
    """<Ordnername><zusatz>.html - der Name der veroeffentlichten Datei neben
    der index.html (zusatz "-arbeitsblatt", "-loesung" fuer das Blatt).
    AblageFehler, wenn er nicht taugt oder index.html waere."""
    if zusatz not in ("", "-arbeitsblatt", "-loesung"):
        raise AblageFehler("Diesen Namen vergibt die Werkstatt nicht.")
    name = os.path.basename(os.path.abspath(ablage)) + zusatz + ".html"
    if name.lower() in ("index.html", "blatt.html") or not name_taugt(name):
        raise AblageFehler("Der Ordnername taugt nicht als Dateiname zum Veroeffentlichen.")
    return name


# Das Arbeitsblatt auch als PDF (Nutzer, 30. November 2026). Ein PDF hat
# keinen Kommentar im Kopf, der sich ohne Umbau einfuegen liesse; die Marke
# steht deshalb als PDF-Kommentar hinter %%EOF - Leser suchen das Ende in
# den letzten 1024 Bytes und ueberlesen eine Kommentarzeile. Ueberschrieben
# wird nur ein PDF, das so endet.
PDF_MARKE = b"\n% Slidewright: veroeffentlichtes Arbeitsblatt\n"
PDF_MAX = 60_000_000


def veroeffentlichen_pdf(ablage, roh, zusatz):
    """Schreibt <Ordner><zusatz>.pdf neben die index.html (zusatz
    "-arbeitsblatt" oder "-loesung"). roh: das PDF aus dem Probelauf, mit
    PDF_MARKE am Ende. Eine fremde Datei gleichen Namens bleibt."""
    ablage = _ablage_pruefen(ablage)
    if zusatz not in ("-arbeitsblatt", "-loesung"):
        raise AblageFehler("Diesen Namen vergibt die Werkstatt nicht.")
    if not isinstance(roh, bytes) or not roh.startswith(b"%PDF-") or not roh.endswith(PDF_MARKE):
        raise AblageFehler("Das ist kein PDF von Slidewright.")
    if len(roh) > PDF_MAX:
        raise AblageFehler("Das PDF ist zu gross.")
    name = veroeffentlicht_name(ablage, zusatz)[:-len(".html")] + ".pdf"
    alt = _roh_lesen(ablage, name, PDF_MAX)
    if alt is not None and not alt.endswith(PDF_MARKE):
        raise AblageFehler("Neben der index.html liegt schon eine eigene %s - die bleibt. "
                           "Umbenennen, dann noch einmal veroeffentlichen." % name)
    _ersetzen(os.path.join(ablage, name), roh)
    return name


def veroeffentlichen(ablage, text, zusatz=""):
    """Schreibt die eine Datei (einzeldatei.bauen) neben die index.html des
    Vortrags (Nutzer, 29. November 2026). Kein Schnappschuss: Sie ist
    Ausgabe und laesst sich jederzeit neu bauen. Eine vorhandene Datei mit
    diesem Namen wird nur ersetzt, wenn Slidewright sie erzeugt hat - eine
    eigene des Nutzers bleibt, und es gibt einen Satz statt eines Verlusts.
    Liefert den Dateinamen."""
    ablage = _ablage_pruefen(ablage)
    if not isinstance(text, str) or VEROEFFENTLICHT_MARKE.decode("ascii") not in text[:600]:
        raise AblageFehler("Das ist keine veroeffentlichte Datei von Slidewright.")
    roh = text.encode("utf-8")
    if len(roh) > VEROEFFENTLICHT_MAX:
        raise AblageFehler("Die Datei ist zu gross.")
    name = veroeffentlicht_name(ablage, zusatz)
    ziel = os.path.join(ablage, name)
    alt = _roh_lesen(ablage, name, VEROEFFENTLICHT_MAX)
    if alt is not None and VEROEFFENTLICHT_MARKE not in alt[:600]:
        raise AblageFehler("Neben der index.html liegt schon eine eigene %s - die bleibt. "
                           "Umbenennen, dann noch einmal veroeffentlichen." % name)
    _ersetzen(ziel, roh)
    return name


# ------------------------------------------------------------ Arbeitsblatt

# blatt.js ist immer genau diese Form - zwischen den Klammern nur JSON. So
# ist sie nachweislich kein Code, auch wenn sie jemand von Hand aendert
# (entworfen vom architekt, 29. November 2026). JSON ist seit ES2019 ein
# gueltiger JavaScript-Ausdruck, auch mit U+2028.
BLATT_KOPF = "/* slidewright:blatt 1 */"
BLATT_FORM = re.compile(r"\A/\* slidewright:blatt 1 \*/\r?\nBLATT\.setze\((?P<json>.*)\);[ \t]*(?:\r?\n)?\Z", re.S)
BLATT_GROESSE = 200_000


def blatt_text_pruefen(text):
    """Das Objekt aus einer blatt.js - oder AblageFehler mit Satz."""
    if not isinstance(text, str) or len(text.encode("utf-8")) > BLATT_GROESSE:
        raise AblageFehler("blatt.js fehlt oder ist zu gross.")
    m = BLATT_FORM.match(text)
    if not m:
        raise AblageFehler("blatt.js hat nicht die Form „/* slidewright:blatt 1 */ BLATT.setze({…});“.")
    def ohne_proto(paare):
        # JSON kennt __proto__ als Feld, ein Objektliteral setzt damit den
        # Prototyp: Das Blatt saehe im Browser anders aus als geprueft, und
        # ohne_loesung wuesste nichts davon (sicherheits-pruefer 0.8.0, M1)
        for k, _ in paare:
            if k == "__proto__":
                raise AblageFehler("blatt.js enthaelt ein Feld __proto__.")
        return dict(paare)
    try:
        obj = json.loads(m.group("json"), object_pairs_hook=ohne_proto)
    except ValueError:
        raise AblageFehler("Zwischen BLATT.setze( und ); steht kein JSON.")
    if not isinstance(obj, dict):
        raise AblageFehler("Das Blatt ist kein Objekt.")
    return obj


def blatt_text(obj):
    """Die kanonische blatt.js zu einem Objekt (so schreibt sie auch die Oberflaeche)."""
    return BLATT_KOPF + "\nBLATT.setze(" + json.dumps(obj, ensure_ascii=False, indent=2) + ");\n"


_LUECKE = re.compile(r"\[\[([^\]\n]{0,400})\]\]")


def ohne_loesung(x):
    """Die Schuelerfassung: jedes Feld „loesung“ weg, jede Luecke [[…]] leer
    in derselben Laenge - wie BLATT.ohneLoesung in kern/arbeitsblatt.js."""
    if isinstance(x, list):
        return [ohne_loesung(e) for e in x]
    if isinstance(x, dict):
        o = {k: ohne_loesung(v) for k, v in x.items() if k != "loesung"}
        # Belege eines Bauteils nennen das Ergebnis - wie in kern/arbeitsblatt.js
        if x.get("typ") == "abbildung" and isinstance(o.get("optionen"), dict):
            o["optionen"] = {k: v for k, v in o["optionen"].items() if k != "belege"}
        return o
    if isinstance(x, str):
        # Laenge in Codepunkten wie Array.from in JavaScript
        return _LUECKE.sub(lambda m: "[[" + "_" * max(4, len(m.group(1))) + "]]", x)
    return x


def blatt_seite(ablage, ressourcen):
    """Die blatt.html, wie sie die Werkstatt anlegt: aus der Vorlage, kern/
    so, wie die index.html des Vortrags es laedt."""
    ablage = _ablage_pruefen(ablage)
    with open(os.path.join(ressourcen, "werkstatt", "vorlagen", "blatt.html"), "rb") as f:
        text = f.read().decode("utf-8")
    index = _roh_lesen(ablage, "index.html", 1_000_000) or b""
    eigen = b"'kern/" in index or b'"kern/' in index
    if eigen:
        text = text.replace("'../kern/", "'kern/").replace('"../kern/', '"kern/')
    kern = os.path.join(ablage, "kern") if eigen else os.path.join(os.path.dirname(ablage), "kern")
    if eigen and not os.path.lexists(kern):
        kern = os.path.join(ressourcen, "kern")      # Vortrag ohne eigenes kern/
    if not all(os.path.isfile(os.path.join(kern, n)) for n in ("helfer.js", "bauteile.js", "arbeitsblatt.js")):
        raise AblageFehler("Das kern/ dieses Vortrags ist älter als die Werkstatt - erst links "
                           "„kern/ aktualisieren“, dann gibt es Arbeitsblätter.")
    return text


def loesungen(x):
    """Alle Loesungstexte eines Blatts (Felder loesung, Inhalt von [[ ]]) -
    fuer die Gegenprobe der Schuelerfassung."""
    aus = []
    if isinstance(x, list):
        for e in x:
            aus += loesungen(e)
    elif isinstance(x, dict):
        for k, v in x.items():
            if k == "loesung" and isinstance(v, str):
                aus.append(v)
            else:
                aus += loesungen(v)
    elif isinstance(x, str):
        aus += [m.group(1) for m in _LUECKE.finditer(x) if m.group(1).strip("_")]
    return aus


def offene_luecke(x):
    """Der erste Text, in dem nach dem Abziehen aller Luecken noch [[ oder ]]
    steht - oder "" (dieselbe Regel wie offen() in kern/arbeitsblatt.js)."""
    if isinstance(x, list):
        for e in x:
            t = offene_luecke(e)
            if t:
                return t
    elif isinstance(x, dict):
        for v in x.values():
            t = offene_luecke(v)
            if t:
                return t
    elif isinstance(x, str):
        rest = _LUECKE.sub("", x)
        if "[[" in rest or "]]" in rest:
            return x
    return ""


# Die blatt.html der ersten Vorlage (0.8.0-0.8.2, ohne Bauteile): genau diese
# darf durch die neue ersetzt werden - eine eigene bleibt
BLATT_SEITE_ALT = ('346e9b29b55418dff2c4803fd709c45c6ec394e0e4a5880022218095247849a6', '6c16930b2eab85e298e87aa49eab39b7cc10eb2661ef0e5cf096de1350eae0e5', 'b6a032f91f7d32790200ff47f3f8e47fa3f6b620dc3913ace06c36a9939f4fda', 'd4d753d7ff5444718100fe34e98590e99acd8d6da2218d4cecc058c9568c85b3')


def blatt_anlegen(ablage, ressourcen):
    """Legt die blatt.html neben die index.html - nur, wenn sie fehlt (oder
    byte-genau die erste Vorlage ist, die noch keine Bauteile laedt), und
    byte-genau aus werkstatt/vorlagen/blatt.html; kern/ so, wie die index.html es laedt.
    Liefert True, wenn angelegt wurde."""
    ablage = _ablage_pruefen(ablage)
    if os.path.lexists(os.path.join(ablage, "blatt.html")):
        try:
            alt = _roh_lesen(ablage, "blatt.html", 100_000)
        except AblageFehler:
            return False
        if alt is None or hashlib.sha256(alt).hexdigest() not in BLATT_SEITE_ALT:
            return False
    text = blatt_seite(ablage, ressourcen)
    ziel = os.path.join(ablage, "blatt.html")
    _kein_verweis_bis(ablage, ziel)
    _ersetzen(ziel, text.encode("utf-8"))
    return True


def entfernen(ablage, rel):
    """Loescht ablage/rel - nur Schnappschuesse und Bauentwuerfe."""
    if not isinstance(rel, str) or not rel.startswith(".slidewright/"):
        raise AblageFehler("Das entfernt die Werkstatt nicht: %s" % str(rel)[:80])
    ablage, ziel = _ziel(ablage, rel)
    try:
        os.remove(ziel)
    except FileNotFoundError:
        pass


def _roh_lesen(ablage, rel, hoechstens):
    """Eine Datei des Vortrags als Bytes, None wenn es sie nicht gibt - mit
    denselben Vorsichten wie lesen(): kein Verweis, ein Name, Groesse, und
    nichts, was OneDrive erst herunterladen muesste."""
    ziel = os.path.join(ablage, *rel.split("/"))
    _kein_verweis_bis(ablage, ziel)
    if not os.path.lexists(ziel):
        return None
    if ist_verweis(ziel) or not os.path.isfile(ziel):
        raise AblageFehler("%s ist keine gewoehnliche Datei." % rel)
    s = os.stat(ziel)
    if s.st_nlink > 1:
        raise AblageFehler("%s hat mehrere Namen (Hardlink) - dort wird nicht geschrieben." % rel)
    if getattr(s, "st_file_attributes", 0) & _NUR_ONLINE:
        raise AblageFehler("%s liegt nur in OneDrive - erst herunterladen lassen." % rel)
    if s.st_size > hoechstens:
        raise AblageFehler("%s ist zu gross." % rel)
    with open(ziel, "rb") as f:
        return f.read()


def _summe(roh):
    """Zum Vergleichen: ohne BOM, Zeilenenden egal (git macht CRLF daraus)."""
    if roh is None:
        return None
    if roh.startswith(b"\xef\xbb\xbf"):
        roh = roh[3:]
    return roh.replace(b"\r\n", b"\n")


def kern_plan(ablage, ressourcen):
    """Was „kern/ aktualisieren“ taete, ohne zu schreiben.

    Liefert {"art": "eigen"|"werkstatt", "dateien": [Namen in kern/, die
    fehlen oder anders sind], "index": neuer Text der index.html oder None,
    "alt": {rel: Bytes, wie sie jetzt auf der Platte stehen, oder None},
    "neu": {rel: Bytes, die geschrieben wuerden}}. Wirft AblageFehler mit
    Satz, wenn die index.html ihre Skripte auf eine unbekannte Art laedt.

    "eigen": der Vortrag laedt kern/ aus seinem Ordner - dann werden die
    vier Dateien ersetzt. "werkstatt": er laedt ../kern/ (Altbestand) -
    das ist das kern/ der Werkstatt, ausserhalb der Ablage; dann wird nur
    die Ladezeile ergaenzt, nie ../kern/ beschrieben."""
    ablage = _ablage_pruefen(ablage)
    roh = _roh_lesen(ablage, "index.html", 1_000_000)
    if roh is None:
        raise AblageFehler("index.html fehlt.")
    try:
        seite = roh.decode("utf-8")
    except UnicodeDecodeError:
        raise AblageFehler("index.html ist kein UTF-8.")
    ohne = _ohne_fremde_elemente(ohne_kommentare(seite))
    treffer = list(_LADER.finditer(seite))
    if len(treffer) != 1 or len(_LADER.findall(ohne)) != 1:
        raise AblageFehler("index.html laedt ihre Skripte nicht wie die Vorlage - von Hand aktualisieren.")
    m = treffer[0]
    liste = m.group("liste")
    helfer = re.findall(r"""(['"])((?:\.\./)?kern/)helfer\.js\1""", liste)
    if len(helfer) != 1:
        raise AblageFehler("index.html laedt kern/helfer.js nicht genau einmal - von Hand aktualisieren.")
    anf, vor = helfer[0]
    art = "eigen" if vor == "kern/" else "werkstatt"
    # Ausser dem Lader kein Skript - weder per src noch eines, das selbst
    # nachlaedt: was die Seite sonst laedt, kennt der Plan nicht
    if re.search(r"<script\b", _LADER.sub("", ohne), re.I):
        raise AblageFehler("index.html hat ausser dem Lader weitere Skripte - von Hand aktualisieren.")
    namen = [x[1] for x in re.findall(r"""(['"])([^'"]*)\1""", liste)]
    bt = [x for x in namen if x.split("?")[0].split("/")[-1] == "bauteile.js"]
    if len(bt) > 1 or (bt and bt[0] != vor + "bauteile.js"):
        raise AblageFehler("index.html laedt bauteile.js von woanders - von Hand aktualisieren.")
    if art == "werkstatt" and not bt and \
            not os.path.isfile(os.path.join(os.path.dirname(ablage), "kern", "bauteile.js")):
        # Die Vorschau bildet ../kern/ auf die Werkstatt ab, Doppelklick und
        # Export lesen aber das echte daneben (sicherheits-pruefer, 7c)
        raise AblageFehler("index.html laedt ../kern/, und das kern/ daneben hat keine bauteile.js "
                           "- von Hand aktualisieren.")
    neu = {}
    neu_index = None
    if not bt:
        # Genau eine Stelle: hinter helfer.js, in derselben Schreibweise
        einschub = "%s%sbauteile.js%s, " % (anf, vor, anf)
        stelle = re.search(r"""(['"])(?:\.\./)?kern/helfer\.js\1\s*,\s*""", liste)
        if not stelle:
            raise AblageFehler("Hinter kern/helfer.js steht nichts - von Hand aktualisieren.")
        pos = m.start("liste") + stelle.end()
        neu_index = seite[:pos] + einschub + seite[pos:]
        # Selbstpruefung auf dem Ergebnis: derselbe eine Lader an derselben
        # Stelle, seine Liste mit genau dem Einschub, alles andere byte-gleich
        m2 = list(_LADER.finditer(neu_index))
        if (len(m2) != 1 or m2[0].start() != m.start()
                or m2[0].group("liste") != liste[:stelle.end()] + einschub + liste[stelle.end():]
                or neu_index[:m.start()] != seite[:m.start()]
                or neu_index[m2[0].end():] != seite[m.end():]
                or len(_LADER.findall(_ohne_fremde_elemente(ohne_kommentare(neu_index)))) != 1):
            raise AblageFehler("Die Ladezeile liesse sich nicht sauber ergaenzen - von Hand aktualisieren.")
        neu["index.html"] = neu_index.encode("utf-8")
    alt = {"index.html": roh}
    dateien = []
    if art == "eigen":
        if ist_verweis(os.path.join(ablage, "kern")) or not os.path.isdir(os.path.join(ablage, "kern")):
            raise AblageFehler("kern/ fehlt oder ist kein gewoehnlicher Ordner.")
        for name in KERN_DATEIEN:
            with open(os.path.join(ressourcen, "kern", name), "rb") as f:
                von_werkstatt = f.read()
            vorher = _roh_lesen(ablage, "kern/" + name, KERN_GROESSE)
            alt["kern/" + name] = vorher
            if _summe(vorher) != _summe(von_werkstatt):
                dateien.append(name)
                neu["kern/" + name] = von_werkstatt
    return {"art": art, "dateien": dateien, "index": neu_index, "alt": alt, "neu": neu}


def ohne_kern(ablage):
    """Laedt dieser Vortrag kern/ aus seinem Ordner, ohne eines zu haben?
    Dann laeuft er mit dem kern/ der Werkstatt (seit 2. Dezember 2026)."""
    try:
        roh = _roh_lesen(ablage, "index.html", 1_000_000)
    except AblageFehler:
        return False
    if roh is None or os.path.lexists(os.path.join(ablage, "kern")):
        return False
    seite = roh.decode("utf-8", "replace")
    # Genau ein Lader, nicht in einer Attrappe (textarea, template, noscript) -
    # dieselbe Strenge wie kern_plan; sonst „unbekannt“
    treffer = list(_LADER.finditer(seite))
    if len(treffer) != 1 or len(_LADER.findall(_ohne_fremde_elemente(ohne_kommentare(seite)))) != 1:
        return False
    m = treffer[0]
    return bool(m and re.search(r"""['"]kern/helfer\.js['"]""", m.group("liste")))


def kern_lage(ablage, ressourcen):
    """("aktuell"|"veraltet"|"unbekannt"|"werkstatt", [was ersetzt wuerde]) -
    die Liste nennt die Oberflaeche vor dem zweiten Klick. "werkstatt": der
    Vortrag hat kein eigenes kern/ und laeuft mit dem der Werkstatt - da gibt
    es nichts zu aktualisieren."""
    if ohne_kern(ablage):
        return "werkstatt", []
    try:
        p = kern_plan(ablage, ressourcen)
    except (AblageFehler, OSError):
        return "unbekannt", []
    return ("veraltet" if p["neu"] else "aktuell"), _reihe(p["neu"])


def kern_stand(ablage, ressourcen):
    """"aktuell", "veraltet" oder "unbekannt" (laedt anders als die Vorlage)."""
    return kern_lage(ablage, ressourcen)[0]


_MARKE = re.compile(r"^[0-9]{8}-[0-9]{6}-[0-9]{3}$")
_KERN_ZIELE = ("index.html",) + tuple("kern/" + n for n in KERN_DATEIEN)


def _reihe(rels):
    """kern/ zuerst, die index.html zuletzt: Bricht es dazwischen ab, laedt
    die Seite nichts, was es nicht gibt."""
    return sorted(rels, key=lambda r: (r == "index.html", r))


def _kern_schnappschuss(ablage, marke, art, alt):
    """Der Stand vor dem Schreiben, Byte fuer Byte (base64): Mit Text und
    errors="replace" kam eine Datei mit Latin-1-Bytes nicht gleich zurueck."""
    schreiben(ablage, ".slidewright/verlauf/%s-kern.json" % marke, json.dumps({
        "fassung": 2, "art": art,
        "alt": {rel: None if b is None else base64.b64encode(b).decode("ascii")
                for rel, b in alt.items()}}, indent=1))


def _schreibbar(pfad):
    """Nur das Schreibschutz-Bit weg (OneDrive-Kopien aus 5a) - die
    uebrigen Rechte bleiben, wie sie sind."""
    os.chmod(pfad, os.stat(pfad).st_mode | stat.S_IWRITE)


def _satz_ersetzen(ablage, neu, alt):
    """Mehrere Dateien als ein Satz: neu {rel: Bytes oder None (entfernen)},
    alt {rel: Bytes oder None, wie sie beim Planen auf der Platte standen}.

    Erst alle Nebendateien, dann pruefen, dass auf der Platte noch steht,
    was geplant war, und kein Verweis auf dem Weg liegt, dann umbenennen.
    Scheitert ein Umbenennen (Datei geoeffnet, Virenscanner), werden die
    schon ersetzten aus alt zurueckgeschrieben - ein halb neues kern/ ist
    ein ungeprueftes (sicherheits-pruefer, 7c)."""
    reihe = _reihe(neu)
    ziel = {rel: os.path.join(ablage, *rel.split("/")) for rel in reihe}
    vorlaeufig = {}
    try:
        for rel in reihe:
            _kein_verweis_bis(ablage, ziel[rel])
            _schreibbar(os.path.dirname(ziel[rel]))
            if os.path.lexists(ziel[rel]):
                _schreibbar(ziel[rel])
            if neu[rel] is not None:
                vorlaeufig[rel] = _nebendatei(ziel[rel], neu[rel])
        for rel in reihe:
            if _roh_lesen(ablage, rel, KERN_GROESSE) != alt.get(rel):
                raise AblageFehler("%s hat sich seit eben geaendert - nichts geschrieben." % rel)
    except BaseException:
        for v in vorlaeufig.values():
            _weg(v)
        raise
    erledigt = []
    try:
        for rel in reihe:
            _kein_verweis_bis(ablage, ziel[rel])
            if neu[rel] is None:
                if os.path.lexists(ziel[rel]):
                    os.remove(ziel[rel])
            else:
                os.replace(vorlaeufig[rel], ziel[rel])
                del vorlaeufig[rel]       # erst danach - scheitert es, wird sie weggeraeumt
            erledigt.append(rel)
    except (OSError, AblageFehler):
        for v in vorlaeufig.values():
            _weg(v)
        heil = True
        for rel in reversed(erledigt):
            try:
                if alt.get(rel) is None:
                    if os.path.lexists(ziel[rel]):
                        os.remove(ziel[rel])
                else:
                    _ersetzen(ziel[rel], alt[rel])
            except OSError:
                heil = False
        raise AblageFehler("kern/ liess sich nicht ersetzen (eine Datei ist geoeffnet?) - " +
                           ("es ist nichts geaendert." if heil else
                            "es ist teilweise ersetzt; der alte Stand liegt im Verlauf."))
    return reihe


def kern_aktualisieren(ablage, ressourcen, marke):
    """kern/ des Vortrags auf den Stand der Werkstatt bringen (Fahrplan 7c).

    Erst geplant und geprueft (kern_plan), dann der alte Stand als
    Schnappschuss nach .slidewright/verlauf/<marke>-kern.json, dann als
    ein Satz geschrieben (_satz_ersetzen): die geaenderten Dateien aus
    KERN_DATEIEN Byte fuer Byte aus dem kern/ der Werkstatt, und die
    index.html nur um die eine Ladezeile fuer bauteile.js. Liefert die
    geschriebenen Pfade."""
    ablage = _ablage_pruefen(ablage)
    if not _MARKE.match(str(marke)):
        raise AblageFehler("Keine Marke.")
    plan = kern_plan(ablage, ressourcen)
    if not plan["neu"]:
        return []
    _kern_schnappschuss(ablage, marke, plan["art"], plan["alt"])
    return _satz_ersetzen(ablage, plan["neu"], plan["alt"])


def _kern_stand_lesen(ablage, marke):
    """Ein Schnappschuss aus kern_aktualisieren: {rel: Bytes oder None}.
    Er liegt im Projekt und reist beim Weitergeben mit - also Material:
    nur die festen Ziele, nur base64, nur bis zur Groesse von kern/."""
    if not _MARKE.match(str(marke)):
        raise AblageFehler("Keine Marke.")
    text = lesen(ablage, ".slidewright/verlauf/%s-kern.json" % marke, 4 * KERN_GROESSE)
    if not text:
        raise AblageFehler("Diesen Stand gibt es nicht.")
    try:
        d = json.loads(text)
        roh = d["alt"]
        if d.get("fassung") != 2 or not isinstance(roh, dict) or not roh or \
                set(roh) - set(_KERN_ZIELE) or not isinstance(roh.get("index.html"), str):
            raise ValueError
        stand = {}
        for rel, w in roh.items():
            if w is None:
                stand[rel] = None
            elif isinstance(w, str) and len(w) <= 2 * KERN_GROESSE:
                stand[rel] = base64.b64decode(w, validate=True)
            else:
                raise ValueError
    except (ValueError, KeyError, TypeError):
        raise AblageFehler("Der Schnappschuss von kern/ ist nicht lesbar.")
    return stand


def kern_vergleich(ablage, marke):
    """Fuer die Verlaufsliste: [(rel, "gleich"|"anders"|"fehlte"|"fehlt")],
    was ein Zuruecknehmen dieses Stands aendern wuerde."""
    ablage = _ablage_pruefen(ablage)
    aus = []
    for rel, damals in sorted(_kern_stand_lesen(ablage, marke).items()):
        jetzt = _roh_lesen(ablage, rel, KERN_GROESSE)
        if damals == jetzt:
            aus.append((rel, "gleich"))
        elif damals is None:
            aus.append((rel, "fehlte"))
        elif jetzt is None:
            aus.append((rel, "fehlt"))
        else:
            aus.append((rel, "anders"))
    return aus


def kern_zurueck(ablage, marke, neue_marke):
    """Einen Stand aus kern_aktualisieren wiederherstellen - als Satz, mit
    eigenem Schnappschuss davor, also selbst wieder umkehrbar. Was damals
    fehlte (bauteile.js), wird entfernt. Liefert die geaenderten Pfade."""
    ablage = _ablage_pruefen(ablage)
    if not _MARKE.match(str(neue_marke)):
        raise AblageFehler("Keine Marke.")
    damals = _kern_stand_lesen(ablage, marke)
    if any(r.startswith("kern/") for r in damals) and \
            (ist_verweis(os.path.join(ablage, "kern")) or not os.path.isdir(os.path.join(ablage, "kern"))):
        raise AblageFehler("kern/ fehlt oder ist kein gewoehnlicher Ordner.")
    jetzt = {rel: _roh_lesen(ablage, rel, KERN_GROESSE) for rel in damals}
    neu = {rel: b for rel, b in damals.items() if b != jetzt[rel]}
    if not neu:
        return []
    _kern_schnappschuss(ablage, neue_marke, "zurueck", jetzt)
    return _satz_ersetzen(ablage, neu, jetzt)


# Steht in der folien.js eines neuen, noch leeren Vortrags. Solange sie da
# ist und es eine Folie gibt, baut der Chat den ganzen Vortrag (statt eine
# Folie zu aendern); „Alle uebernehmen“ schreibt eine neue folien.js ohne sie.
LEER_MARKE = "slidewright:leer"


def leere_folien(titel):
    """Die folien.js eines neuen Vortrags: eine Titelfolie, sonst nichts.
    Der Titel ist Text des Nutzers - als JSON-Zeichenkette eingesetzt, ohne
    Steuer- und Bidi-Zeichen, und "</" ist entschaerft."""
    # Wie lesen.steuerzeichen: auch Zeilen- und Absatztrenner (Zl, Zp) - sie
    # brechen den Titel in Anzeigen und in splitlines um
    t = "".join(" " if unicodedata.category(c) in ("Zl", "Zp") else c for c in str(titel or "")
                if unicodedata.category(c)[0] != "C")
    t = " ".join(t.split())[:80] or "Neuer Vortrag"
    sichtbar = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    js = json.dumps(sichtbar, ensure_ascii=False).replace("</", "<\\/")
    return ("/* %s\n\n"
            "   Neu angelegt in Slidewright. Im Chat beschreiben, was entstehen soll -\n"
            "   die Werkstatt baut daraus den ganzen Vortrag. */\n\n"
            "(function () {\n"
            "  'use strict';\n\n"
            "  var F = H.F;\n"
            "  var folien = [];\n\n"
            "  window.VORTRAG_DAUER = 20;\n\n"
            "  folien.push({\n"
            "    klasse: 'nacht mitte',\n"
            "    kurz: 'Titel',\n"
            "    inhalt: '<p class=\"riesig\">' + %s + '</p>',\n"
            "    notizen: 'Noch leer. Im Chat der Werkstatt sagen, was dieser Vortrag zeigen soll.'\n"
            "  });\n\n"
            "  window.FOLIEN = folien;\n"
            "})();\n") % (LEER_MARKE, js)


def ist_leer(text):
    """Ist diese folien.js noch die eines neu angelegten Vortrags?"""
    return LEER_MARKE in (text or "")[:200]


def ordner_anlegen(rel, projekt_ordner=None):
    """Legt projekt/rel als leeren Ordner an (Nutzer, 28. November 2026:
    „Datei → Neuer Ordner“). Die einzige Stelle, an der die Werkstatt im
    Projekt ausserhalb eines Vortrags etwas anlegt - nur einen leeren Ordner,
    nie eine Datei, mit denselben Pruefungen wie ein neuer Vortrag: Namen,
    Tiefe, kein Verweis auf dem Weg, nicht im Programm, nicht in einem
    Vortrag (dort waere es Material im Vortragsordner). Fehlende
    Zwischenordner entstehen mit. Liefert den neuen Ordner."""
    basis = os.path.abspath(projekt_ordner) if projekt_ordner else _projekt
    if not basis:
        raise AblageFehler("Kein Projekt offen.")
    if not isinstance(rel, str) or not rel.strip("/\\ "):
        raise AblageFehler("Kein Ordnername.")
    teile = rel.replace("\\", "/").strip("/").split("/")
    if len(teile) > SUCHE_TIEFE:
        raise AblageFehler("Zu tief verschachtelt (hoechstens %d Ebenen)." % SUCHE_TIEFE)
    for t in teile:
        if not name_taugt(t) or t.lower() == "kern":
            raise AblageFehler("„%s“ taugt nicht als Ordnername." % t[:40])
    ziel = os.path.join(basis, *teile)
    if gesperrt(ziel) or gesperrt(os.path.dirname(ziel)):
        raise AblageFehler("Dieser Ordner gehoert zum Programm.")
    if len(ziel) + 40 > PFAD_MAX:
        raise AblageFehler("Der Pfad wird zu lang fuer Windows - einen kuerzeren Namen waehlen.")
    _kein_verweis_bis(basis, ziel)
    vorhanden = os.path.dirname(ziel)
    while not os.path.isdir(vorhanden):
        if os.path.lexists(vorhanden):
            raise AblageFehler("„%s“ ist eine Datei, kein Ordner." % os.path.relpath(vorhanden, basis))
        vorhanden = os.path.dirname(vorhanden)
    if not _unterhalb(vorhanden, basis):
        raise AblageFehler("Der Ordner liegt nicht im Projekt.")
    if os.path.lexists(ziel):
        raise AblageFehler("„%s“ gibt es schon." % "/".join(teile))
    p = vorhanden
    while _unterhalb(p, basis) and _norm(p) != _norm(basis):
        if ist_vortrag(p):
            raise AblageFehler("„%s“ ist ein Vortrag - darin legt die Werkstatt keine Ordner an."
                               % os.path.relpath(p, basis).replace(os.sep, "/"))
        p = os.path.dirname(p)
    os.makedirs(ziel)              # ablage: geprueft oben, nur ein leerer Ordner
    return ziel


# ------------------------------------------------------------- Papierkorb

# Nur fuer die Pruefungen: ein Ordner, in den statt in den Papierkorb
# verschoben wird. Der Dienst setzt ihn nur mit --pruefmodus.
PRUEF_PAPIERKORB = None
# Was ein offener Vortrag braucht - weg damit heisst: erst den Reiter schliessen
_VORTRAG_KERN = {"index.html", "folien.js", "bilder.js", "eigen.css", "thema.css", "blatt.js", "blatt.html"}
ZAEHLEN_MAX = 10_000


def papierkorb_pruefen(rel, projekt_ordner, offene=()):
    """Darf projekt/rel in den Papierkorb? Liefert {ziel, rel, ordner,
    dateien, mehr, vortrag, vortraege (Zahl darin), versteckt, stand} - oder AblageFehler. Geloescht wird hier nichts.

    offene: die offenen Vortraege, relativ zum Projekt. Was davon gebraucht
    wird, bleibt: Ein Reiter speicherte sonst ins Leere.

    Jeder Teil muss genau so im Ordner stehen, wie er im Baum steht. Damit
    fallen 8.3-Namen und andere Schreibweisen von selbst weg."""
    if not projekt_ordner:
        raise AblageFehler("Kein Projekt offen.")
    basis = os.path.abspath(projekt_ordner)
    if not isinstance(rel, str) or not rel or len(rel) > 1000 or "\\" in rel or "\x00" in rel:
        raise AblageFehler("Kein Pfad.")
    teile = rel.split("/")
    p = basis
    for i, t in enumerate(teile):
        # Punkt oder Leerzeichen am Ende schneidet Windows ab: "a.txt." stuende im
        # Ordner, geloescht wuerde "a.txt" (sicherheits-pruefer, 0.19.0, N1)
        if t.startswith(".") or t.lower() in UEBERGEHEN or t.endswith((".", " ")) or GERAETE.match(t) \
                or any(c in t for c in '<>:"|?*'):
            raise AblageFehler("Das löscht die Werkstatt nicht: %s" % rel[:80])
        try:
            da = t in os.listdir(p)
        except OSError:
            da = False
        if not da:
            raise AblageFehler("„%s“ gibt es nicht mehr - den Baum neu einlesen." % rel[:80])
        p = os.path.join(p, t)
        if ist_verweis(p):
            raise AblageFehler("„%s“ ist eine Verknüpfung - die löscht die Werkstatt nicht." % "/".join(teile[:i + 1])[:80])
    if not _unterhalb(p, basis) or _norm(p) == _norm(basis):
        raise AblageFehler("Das liegt nicht im Projekt.")
    if gesperrt(p) or any(_unterhalb(s, p) for s in _sperren):
        raise AblageFehler("Das gehoert zum Programm und wird nicht gelöscht.")
    klein = os.path.normcase(rel)
    for o in offene:
        o = os.path.normcase(o or "").replace(os.sep, "/")
        r = klein.replace(os.sep, "/")
        name = (o or os.path.basename(basis)).split("/")[-1]
        if o and (o == r or o.startswith(r + "/")):
            raise AblageFehler("Der Vortrag „%s“ ist offen - erst seinen Reiter schließen." % name)
        innen = r if not o else r[len(o) + 1:] if r.startswith(o + "/") else None
        if innen in _VORTRAG_KERN:
            raise AblageFehler("Diese Datei gehört zum offenen Vortrag „%s“ - erst seinen Reiter schließen." % name)
    ordner = os.path.isdir(p)
    zahl, vortraege, versteckt, fehlt = 0 if ordner else 1, 0, False, []
    if ordner:
        # Mit dieser Vorsilbe zaehlen auch Pfade, die fuer Windows sonst zu lang sind
        start = "\\\\?\\" + p if os.name == "nt" else p
        for wurzel, unter, namen in os.walk(start, onerror=fehlt.append):
            versteckt = versteckt or any(u.startswith(".") and u != ".slidewright" for u in unter)
            unter[:] = [u for u in unter if not ist_verweis(os.path.join(wurzel, u))]
            if wurzel != start and "index.html" in namen and "folien.js" in namen:
                vortraege += 1
            zahl += len(namen)
            if zahl > ZAEHLEN_MAX:
                break
    s = os.lstat(p)
    # mehr: „ueber n Dateien“ - auch, wenn ein Ordner sich nicht lesen liess
    return {"ziel": p, "rel": rel, "ordner": ordner, "dateien": min(zahl, ZAEHLEN_MAX),
            "mehr": zahl > ZAEHLEN_MAX or bool(fehlt), "vortrag": ordner and ist_vortrag(p),
            "vortraege": vortraege, "versteckt": versteckt, "stand": (s.st_ino, s.st_mtime_ns, s.st_size, zahl)}


def in_den_papierkorb(was, fenster=None):
    """Verschiebt, was papierkorb_pruefen() gerade geprueft hat, in den
    Papierkorb. fenster: davor fragt Windows, wenn etwas nicht hineinpasst."""
    ziel = was["ziel"]
    if PRUEF_PAPIERKORB:
        shutil.move(ziel, os.path.join(tempfile.mkdtemp(dir=PRUEF_PAPIERKORB), os.path.basename(ziel)))
        return was
    if os.name != "nt":
        raise AblageFehler("Löschen geht hier nur unter Windows - sonst im Dateimanager.")
    _windows_papierkorb(ziel, fenster)
    if os.path.lexists(ziel):
        raise AblageFehler("Nicht gelöscht - vielleicht ist noch etwas davon in einem anderen Programm offen.")
    return was


def _papierkorb_aus(laufwerk):
    """Loescht Windows auf diesem Laufwerk sofort? (Eigenschaften des
    Papierkorbs oder eine Richtlinie der Schule) - nur gelesen."""
    import ctypes
    import winreg

    def wert(wurzel, pfad, name):
        try:
            with winreg.OpenKey(wurzel, pfad) as k:
                return winreg.QueryValueEx(k, name)[0] == 1
        except OSError:
            return False
    regeln = r"Software\Microsoft\Windows\CurrentVersion\Policies\Explorer"
    if any(wert(w, regeln, "NoRecycleFiles") for w in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE)):
        return True
    puffer = ctypes.create_unicode_buffer(64)
    if not ctypes.WinDLL("kernel32").GetVolumeNameForVolumeMountPointW(
            ctypes.c_wchar_p(laufwerk + "\\"), puffer, 64):
        return False
    m = re.search(r"\{[0-9a-fA-F-]+\}", puffer.value)
    eimer = r"Software\Microsoft\Windows\CurrentVersion\Explorer\BitBucket\Volume"
    return bool(m) and wert(winreg.HKEY_CURRENT_USER, eimer + "\\" + m.group(0), "NukeOnDelete")


def _windows_papierkorb(ziel, fenster=None):
    """SHFileOperation wie im Explorer. Ein Laufwerk ohne Papierkorb
    (USB-Stick, Netzlaufwerk) loeschte endgueltig - dort wird abgelehnt; passt
    etwas nicht in den Papierkorb, fragt Windows selbst (WANTNUKEWARNING)."""
    import ctypes
    from ctypes import wintypes

    class _Auftrag(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", ctypes.c_void_p),
                    ("pTo", ctypes.c_void_p), ("fFlags", ctypes.c_ushort), ("abgebrochen", wintypes.BOOL),
                    ("hNameMappings", ctypes.c_void_p), ("titel", ctypes.c_void_p)]
    if len(ziel) >= 259:
        raise AblageFehler("Der Pfad ist zu lang für den Papierkorb - im Explorer löschen.")
    art = ctypes.WinDLL("kernel32").GetDriveTypeW
    art.argtypes, art.restype = [wintypes.LPCWSTR], wintypes.UINT
    if art(os.path.splitdrive(ziel)[0] + "\\") != 3:                # DRIVE_FIXED
        raise AblageFehler("Dieses Laufwerk hat keinen Papierkorb - dort löscht die Werkstatt nichts. "
                           "Im Explorer geht es, endgültig.")
    if _papierkorb_aus(os.path.splitdrive(ziel)[0]):
        raise AblageFehler("Der Papierkorb ist auf diesem Rechner abgeschaltet - die Werkstatt löscht nichts "
                           "endgültig. Im Explorer geht es.")
    von = ctypes.create_unicode_buffer(ziel + "\x00")                # zwei NUL am Ende
    a = _Auftrag(hwnd=fenster, wFunc=3, pFrom=ctypes.cast(von, ctypes.c_void_p),   # FO_DELETE
                 # ALLOWUNDO | NOCONFIRMATION | SILENT | NOERRORUI | WANTNUKEWARNING
                 fFlags=0x40 | 0x10 | 0x4 | 0x400 | 0x4000)
    ole = ctypes.WinDLL("ole32")
    com = ole.CoInitializeEx(None, 0x2)
    try:
        f = ctypes.WinDLL("shell32").SHFileOperationW
        f.argtypes, f.restype = [ctypes.POINTER(_Auftrag)], ctypes.c_int
        code = f(ctypes.byref(a))
    finally:
        if com >= 0:
            ole.CoUninitialize()
    if code or a.abgebrochen:
        raise AblageFehler("Nicht gelöscht - vielleicht ist die Datei in einem anderen Programm offen.")


_EIGEN_LINK = '<link rel="stylesheet" href="eigen.css">\n'
_FREMDE_SCHRIFT = re.compile(r'<link [^>\n]{0,400}https://fonts\.(?:googleapis|gstatic)\.com[^>\n]{0,400}>\n')


def thema_einhaengen(seite):
    """Die index.html mit thema.css zwischen stil.css und eigen.css. Die
    Webschriften der Vorlage fallen weg: Eine Gestaltungsvorlage nennt nur
    Schriften des Systems, und so sieht der Vortrag beim Bearbeiten aus wie
    veroeffentlicht (der Export nimmt sie ohnehin heraus)."""
    if "thema.css" in seite or seite.count(_EIGEN_LINK) != 1:
        raise AblageFehler("Die index.html hat nicht die erwartete Form.")
    return _FREMDE_SCHRIFT.sub("", seite).replace(
        _EIGEN_LINK, '<link rel="stylesheet" href="thema.css">\n' + _EIGEN_LINK)


def muster_lesen(ablage):
    """Die Musterfolien eines Vortrags als Text - "" ohne. Material fuers
    Modell, mit denselben Pruefungen wie lesen()."""
    return _datei_lesen(os.path.join(ablage, *MUSTER.split("/")), ablage, MUSTER_GROESSE)


def vorlagen_ordner():
    """Wo die eigenen Gestaltungsvorlagen liegen: sichtbar im Benutzerordner,
    nie neben dem Schluessel (Nutzer, 18. Dezember 2026). Liegt dort das
    Programm selbst (ein dorthin ausgepacktes Zip), ein eigener Ordner daneben
    - ein Update ersetzte sonst die Vorlagen mit."""
    heim = os.environ.get("USERPROFILE") or os.path.expanduser("~")
    ordner = os.path.join(heim, "Slidewright", "Vorlagen")
    if gesperrt(ordner) or any(_unterhalb(s, os.path.dirname(ordner)) for s in _sperren):
        ordner = os.path.join(heim, "Slidewright-Vorlagen")
    return ordner


def vorlagen_ordner_anlegen():
    ordner = vorlagen_ordner()
    os.makedirs(ordner, exist_ok=True)
    return ordner


def vorlagen_namen():
    """Die eigenen Vorlagen: Vortragsordner mit thema.css, direkt darin."""
    ordner = vorlagen_ordner()
    try:
        namen = sorted(os.listdir(ordner), key=str.lower)[:200]
    except OSError:
        return []
    aus = []
    for n in namen:
        o = os.path.join(ordner, n)
        # Erst lstat, dann oeffnen: Ein Verweis auf \\\\host\\share baute sonst beim
        # blossen Auflisten eine Verbindung auf (sicherheits-pruefer, N7)
        if not name_taugt(n) or ist_verweis(o) or \
                any(ist_verweis(os.path.join(o, d)) for d in ("index.html", "folien.js", "thema.css")):
            continue
        if ist_vortrag(o) and os.path.isfile(os.path.join(o, "thema.css")):
            aus.append(n)
    return aus[:30]


def vorlage_lesen(name, datei, hoechstens):
    """thema.css, eigen.css oder folien.js einer eigenen Vorlage. Der Name muss
    genau so in der Liste stehen - er wird nie als Pfad genommen."""
    if name not in vorlagen_namen() or datei not in ("thema.css", "eigen.css", "folien.js"):
        raise AblageFehler("Diese Vorlage gibt es nicht.")
    ordner = os.path.join(vorlagen_ordner(), name)
    return _datei_lesen(os.path.join(ordner, datei), ordner, hoechstens)


def neuer_vortrag(rel, ressourcen, projekt_ordner=None, titel=None, thema=None):
    """Legt projekt/rel als neuen Vortrag an: Dateien der Vorlage, eine
    Kopie von kern/, index.html laedt kern/ statt ../kern/.

    Mit titel: statt der Beispielfolien der Vorlage nur eine Titelfolie
    (leere_folien) - den Rest baut der Chat (Nutzer, 27. November 2026).

    Mit thema: {"css": …, "muster": …} - die Gestaltungsvorlage (thema.py),
    als Kopie in den Vortrag (Nutzer, 18. Dezember 2026). Dazu wahlweise
    "eigen" (die eigen.css einer eigenen Vorlage) und "folien": Dann entsteht
    selbst eine Vorlage, mit den Musterfolien als Folien.

    rel ist relativ zum Projekt, mit / getrennt (etwa "vortraege/pipelining").
    Fehlende Zwischenordner entstehen mit, das Ziel darf es nicht geben. Liefert den
    neuen Ordner. Erst wird geprueft, dann geschrieben."""
    basis = os.path.abspath(projekt_ordner) if projekt_ordner else _projekt
    if not basis:
        raise AblageFehler("Kein Projekt offen.")
    if not isinstance(rel, str) or not rel.strip("/"):
        raise AblageFehler("Kein Ordnername.")
    teile = rel.replace("\\", "/").strip("/").split("/")
    if len(teile) > SUCHE_TIEFE:
        raise AblageFehler("Zu tief verschachtelt (hoechstens %d Ebenen)." % SUCHE_TIEFE)
    for t in teile:
        if not name_taugt(t):
            raise AblageFehler("„%s“ taugt nicht als Ordnername." % t[:40])
    ziel = os.path.join(basis, *teile)
    eltern = os.path.dirname(ziel)
    if gesperrt(ziel) or gesperrt(eltern):
        raise AblageFehler("Dieser Ordner gehoert zum Programm - dort entsteht kein Vortrag.")
    if len(ziel) + 40 > PFAD_MAX:
        raise AblageFehler("Der Pfad wird zu lang fuer Windows - einen kuerzeren Namen waehlen.")
    # Fehlende Zwischenordner (etwa vortraege/) entstehen mit - ihre Namen
    # sind oben geprueft; was es schon gibt, darf kein Verweis sein
    _kein_verweis_bis(basis, ziel)
    vorhanden = eltern
    while not os.path.isdir(vorhanden):
        if os.path.lexists(vorhanden):
            raise AblageFehler("„%s“ ist eine Datei, kein Ordner." % os.path.relpath(vorhanden, basis))
        vorhanden = os.path.dirname(vorhanden)
    if not _unterhalb(vorhanden, basis):
        raise AblageFehler("Der Ordner liegt nicht im Projekt.")
    if os.path.lexists(ziel):
        raise AblageFehler("„%s“ gibt es schon." % "/".join(teile))
    # Kein Vortrag in einem Vortrag - ausser in einem, der die Projektwurzel ist
    p = vorhanden
    while _unterhalb(p, basis) and _norm(p) != _norm(basis):
        if ist_vortrag(p):
            raise AblageFehler("„%s“ ist selbst ein Vortrag - darin entsteht kein zweiter."
                               % os.path.relpath(p, basis).replace(os.sep, "/"))
        p = os.path.dirname(p)
    vorlage = os.path.join(ressourcen, "vorlage")
    kern = os.path.join(ressourcen, "kern")
    neu_angelegt = []
    p = eltern
    while not os.path.isdir(p):
        neu_angelegt.insert(0, p)
        p = os.path.dirname(p)
    try:
        for p in neu_angelegt:
            os.mkdir(p)
        os.mkdir(ziel)
        for datei in VORLAGE_DATEIEN:
            quelle = os.path.join(vorlage, datei)
            if os.path.isfile(quelle):
                shutil.copyfile(quelle, os.path.join(ziel, datei))
        # Kein eigenes kern/ mehr (Nutzer, 2. Dezember 2026): Ein Vortrag ist
        # ein Dokument von Slidewright; er laeuft mit dem kern/ der Werkstatt
        # (rueckwaertskompatibel, pruefe_kern_kompat.py), weitergegeben wird die
        # veroeffentlichte Datei. Die index.html laedt weiter 'kern/…' - fehlt
        # der Ordner, kommt kern/ aus der Werkstatt (ohne_kern).
        del kern
        index = os.path.join(ziel, "index.html")
        with open(index, encoding="utf-8", newline="") as f:
            text = f.read()
        text = text.replace("'../kern/", "'kern/").replace('"../kern/', '"kern/')
        if thema is not None:
            text = thema_einhaengen(text.replace("\r\n", "\n"))
            with open(os.path.join(ziel, "thema.css"), "w", encoding="utf-8", newline="") as f:
                f.write(thema["css"])
            os.mkdir(os.path.join(ziel, ".slidewright"))
            with open(os.path.join(ziel, *MUSTER.split("/")), "w", encoding="utf-8", newline="") as f:
                f.write(thema["muster"])
            if thema.get("eigen"):
                with open(os.path.join(ziel, "eigen.css"), "w", encoding="utf-8", newline="") as f:
                    f.write(thema["eigen"])
        with open(index, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        if titel is not None:
            with open(os.path.join(ziel, "folien.js"), "w", encoding="utf-8", newline="") as f:
                f.write(leere_folien(titel))
        elif thema is not None and thema.get("folien"):
            with open(os.path.join(ziel, "folien.js"), "w", encoding="utf-8", newline="") as f:
                f.write(thema["folien"])
        # Geprueft gegen das Projekt, in dem er entsteht - eine Vorlage
        # entsteht, waehrend noch ein anderes offen ist
        dokument_schreiben(ziel, ressourcen, basis)
    except BaseException:
        _wegraeumen(neu_angelegt[0] if neu_angelegt else ziel)
        raise
    return ziel


def _wegraeumen(ordner):
    """Was neuer_vortrag halb angelegt hat - auch mit Schreibschutz."""
    def schreibbar(fn, pfad, _):
        try:
            os.chmod(pfad, stat.S_IREAD | stat.S_IWRITE | stat.S_IEXEC)
            fn(pfad)
        except OSError:
            pass
    if os.path.isdir(ordner) and not ist_verweis(ordner):
        shutil.rmtree(ordner, onexc=schreibbar)


def vortraege_finden(projekt_ordner):
    """Die Vortraege im Projekt: [{rel, name}], die Wurzel als rel "".
    Tiefe hoechstens SUCHE_TIEFE, Punktordner, kern/ und Verweise werden
    uebergangen, nach SUCHE_EINTRAEGE Ordnern ist Schluss."""
    basis = os.path.realpath(projekt_ordner)
    funde, gesehen = [], 0
    if ist_vortrag(basis):
        funde.append({"rel": "", "name": os.path.basename(basis)})
    stapel = [(basis, 0)]
    while stapel:
        ordner, tiefe = stapel.pop()
        if tiefe >= SUCHE_TIEFE:
            continue
        try:
            namen = sorted(os.listdir(ordner), key=str.lower)
        except OSError:
            continue
        for n in namen:
            p = os.path.join(ordner, n)
            if n.startswith(".") or n in UEBERGEHEN or not os.path.isdir(p) or ist_verweis(p) \
                    or gesperrt(p):
                continue
            gesehen += 1
            if gesehen > SUCHE_EINTRAEGE:
                return funde
            if ist_vortrag(p):
                funde.append({"rel": os.path.relpath(p, basis).replace(os.sep, "/"), "name": n})
                continue                              # kein Vortrag in einem Vortrag
            stapel.append((p, tiefe + 1))
    funde.sort(key=lambda f: f["rel"].lower())
    return funde
