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
)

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
    # Die Nebendatei entsteht neu und exklusiv (mkstemp: O_EXCL) - eine
    # vorhandene "folien.js.neu" als Hardlink oder Symlink auf eine fremde
    # Datei wuerde sonst durchgeschrieben (sicherheits-pruefer, 6a)
    fd, vorlaeufig = tempfile.mkstemp(dir=ordner, prefix=os.path.basename(ziel) + ".", suffix=".neu")
    try:
        with io.open(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(vorlaeufig, ziel)
    except BaseException:
        try:
            os.remove(vorlaeufig)
        except OSError:
            pass
        raise
    return ziel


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
