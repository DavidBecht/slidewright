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
    re.compile(r"^\.slidewright/chat\.json$"),
    re.compile(r"^\.slidewright/verlauf/[0-9]{8}-[0-9]{6}-[0-9]{3}-[a-z]{1,20}\.js$"),
    re.compile(r"^\.slidewright/verlauf/[0-9]{8}-[0-9]{6}-[0-9]{3}-readme\.md$"),
    re.compile(r"^\.slidewright/bau/[A-Za-z0-9_-]{1,40}\.json$"),
    re.compile(r"^\.slidewright/verlauf/[0-9]{8}-[0-9]{6}-[0-9]{3}-kern\.json$"),
)

# „kern/ aktualisieren“ (Fahrplan 7c): nur diese Dateien, nur ueber
# kern_aktualisieren() - nie ueber schreiben(), ERLAUBT nennt sie nicht
KERN_DATEIEN = ("stil.css", "vortrag.js", "helfer.js", "bauteile.js")
KERN_GROESSE = 2_000_000
# OFFLINE | RECALL_ON_OPEN | RECALL_ON_DATA_ACCESS: OneDrive holte sie erst
_NUR_ONLINE = 0x1000 | 0x40000 | 0x400000
# Der Lader der Vorlage, wie einzeldatei.py ihn kennt
_LADER = re.compile(
    r"<script>\s*\(function\s*\(\)\s*\{\s*var\s+q\s*=\s*location\.search;\s*"
    r"\[(?P<liste>[^\]]*)\]\s*\.forEach\(function\s*\(d\)\s*\{\s*"
    r"document\.write\([^;]*\);\s*\}\);\s*\}\)\(\);\s*</script>",
    re.S)

# Was aus der Vorlage in einen neuen Vortrag kommt (dazu kern/)
VORLAGE_DATEIEN = ("index.html", "folien.js", "bilder.js", "eigen.css")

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


def _ablage_pruefen(ablage):
    """Die Ablage liegt im Projekt, ohne Verweis dazwischen, und ist ein Vortrag."""
    if not isinstance(ablage, str) or not ablage or "\x00" in ablage:
        raise AblageFehler("Keine Ablage.")
    grenze = _grenze(ablage)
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
    return ziel


def _ersetzen(ziel, roh):
    """Schreibt daneben und benennt um. Die Nebendatei entsteht neu und
    exklusiv (mkstemp: O_EXCL) - eine vorhandene "folien.js.neu" als
    Hardlink oder Symlink auf eine fremde Datei wuerde sonst
    durchgeschrieben (sicherheits-pruefer, 6a)."""
    fd, vorlaeufig = tempfile.mkstemp(dir=os.path.dirname(ziel), prefix=os.path.basename(ziel) + ".",
                                      suffix=".neu")
    try:
        with io.open(fd, "wb") as f:
            f.write(roh)
        os.replace(vorlaeufig, ziel)
    except BaseException:
        try:
            os.remove(vorlaeufig)
        except OSError:
            pass
        raise


def lesen(ablage, rel, hoechstens):
    """Liest ablage/rel als Text - fuer README.md und Zwischenstaende, die
    die Oberflaeche zurueckbekommt. Dieselben Pruefungen wie beim Schreiben
    (Ablage im Projekt, kein Verweis auf dem Weg, nur Ziele aus ERLAUBT),
    dazu: eine Datei mit nur einem Namen (ein Hardlink auf einen Schluessel
    kam sonst bis in die Oberflaeche - sicherheits-pruefer, 6b) und
    hoechstens so viele Bytes. Liefert "" fuer eine Datei, die es nicht
    gibt; wirft AblageFehler fuer eine, die nicht gelesen wird."""
    ablage, ziel = _ziel(ablage, rel)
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
    "alt": {rel: alter Text oder None}}. Wirft AblageFehler mit Satz, wenn
    die index.html ihre Skripte auf eine unbekannte Art laedt.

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
    ohne = re.sub(r"<!--.*?-->", "", seite, flags=re.S)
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
    # Andere Skripte auf der Seite (ausser dem Lader) - die kennt der Plan nicht
    if re.search(r"<script\b[^>]*\bsrc\s*=", _LADER.sub("", ohne), re.I):
        raise AblageFehler("index.html laedt zusaetzlich Skripte per src - von Hand aktualisieren.")
    namen = [x[1] for x in re.findall(r"""(['"])([^'"]*)\1""", liste)]
    bt = [x for x in namen if x.split("?")[0].split("/")[-1] == "bauteile.js"]
    if len(bt) > 1 or (bt and bt[0] != vor + "bauteile.js"):
        raise AblageFehler("index.html laedt bauteile.js von woanders - von Hand aktualisieren.")
    neu_index = None
    if not bt:
        # Genau eine Stelle: hinter helfer.js, in derselben Schreibweise
        einschub = "%s%sbauteile.js%s, " % (anf, vor, anf)
        stelle = re.search(r"""(['"])(?:\.\./)?kern/helfer\.js\1\s*,\s*""", liste)
        if not stelle:
            raise AblageFehler("Hinter kern/helfer.js steht nichts - von Hand aktualisieren.")
        pos = m.start("liste") + stelle.end()
        neu_index = seite[:pos] + einschub + seite[pos:]
        # Selbstpruefung: genau der Einschub, sonst nichts
        if neu_index[:pos] + neu_index[pos + len(einschub):] != seite:
            raise AblageFehler("Die Ladezeile liesse sich nicht sauber ergaenzen.")
    alt = {"index.html": seite}
    dateien = []
    if art == "eigen":
        if ist_verweis(os.path.join(ablage, "kern")) or not os.path.isdir(os.path.join(ablage, "kern")):
            raise AblageFehler("kern/ fehlt oder ist kein gewoehnlicher Ordner.")
        for name in KERN_DATEIEN:
            mit = os.path.join(ressourcen, "kern", name)
            with open(mit, "rb") as f:
                neu = f.read()
            vorher = _roh_lesen(ablage, "kern/" + name, KERN_GROESSE)
            if _summe(vorher) != _summe(neu):
                dateien.append(name)
            alt["kern/" + name] = None if vorher is None else vorher.decode("utf-8", "replace")
    return {"art": art, "dateien": dateien, "index": neu_index, "alt": alt}


def kern_stand(ablage, ressourcen):
    """"aktuell", "veraltet" oder "unbekannt" (laedt anders als die Vorlage)."""
    try:
        p = kern_plan(ablage, ressourcen)
    except (AblageFehler, OSError):
        return "unbekannt"
    return "veraltet" if p["dateien"] or p["index"] else "aktuell"


def kern_aktualisieren(ablage, ressourcen, marke):
    """kern/ des Vortrags auf den Stand der Werkstatt bringen (Fahrplan 7c).

    Erst geplant und geprueft (kern_plan), dann der alte Stand als
    Schnappschuss nach .slidewright/verlauf/<marke>-kern.json, dann
    geschrieben: die geaenderten Dateien aus KERN_DATEIEN Byte fuer Byte
    aus dem kern/ der Werkstatt, und die index.html nur um die eine
    Ladezeile fuer bauteile.js. Liefert die geschriebenen Pfade."""
    ablage = _ablage_pruefen(ablage)
    if not re.match(r"^[0-9]{8}-[0-9]{6}-[0-9]{3}$", str(marke)):
        raise AblageFehler("Keine Marke.")
    plan = kern_plan(ablage, ressourcen)
    if not plan["dateien"] and not plan["index"]:
        return []
    schreiben(ablage, ".slidewright/verlauf/%s-kern.json" % marke,
              json.dumps({"art": plan["art"], "alt": plan["alt"]}, ensure_ascii=False, indent=1))
    geschrieben = []
    for name in plan["dateien"]:
        ziel = os.path.join(ablage, "kern", name)
        _kein_verweis_bis(ablage, ziel)
        # OneDrive-Kopien aus 5a tragen den Schreibschutz - erst weg damit
        os.chmod(os.path.join(ablage, "kern"), stat.S_IREAD | stat.S_IWRITE | stat.S_IEXEC)
        if os.path.lexists(ziel):
            os.chmod(ziel, stat.S_IREAD | stat.S_IWRITE)
        with open(os.path.join(ressourcen, "kern", name), "rb") as f:
            _ersetzen(ziel, f.read())
        geschrieben.append("kern/" + name)
    if plan["index"]:
        ziel = os.path.join(ablage, "index.html")
        _kein_verweis_bis(ablage, ziel)
        if os.path.lexists(ziel):
            os.chmod(ziel, stat.S_IREAD | stat.S_IWRITE)
        _ersetzen(ziel, plan["index"].encode("utf-8"))
        geschrieben.append("index.html")
    return geschrieben


def neuer_vortrag(rel, ressourcen, projekt_ordner=None):
    """Legt projekt/rel als neuen Vortrag an: Dateien der Vorlage, eine
    Kopie von kern/, index.html laedt kern/ statt ../kern/.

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
        shutil.copytree(kern, os.path.join(ziel, "kern"),
                        ignore=shutil.ignore_patterns(".*", "__pycache__"))
        # OneDrive markiert Ordner als schreibgeschuetzt, copytree uebernimmt
        # das - die Kopie liesse sich dann nicht mehr loeschen oder ersetzen
        for wurzel, ordner, dateien in os.walk(os.path.join(ziel, "kern")):
            for n in [wurzel] + [os.path.join(wurzel, d) for d in dateien]:
                os.chmod(n, stat.S_IREAD | stat.S_IWRITE | (stat.S_IEXEC if n == wurzel else 0))
        index = os.path.join(ziel, "index.html")
        with open(index, encoding="utf-8", newline="") as f:
            text = f.read()
        text = text.replace("'../kern/", "'kern/").replace('"../kern/', '"kern/')
        with open(index, "w", encoding="utf-8", newline="") as f:
            f.write(text)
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
