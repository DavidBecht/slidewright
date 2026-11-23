"""projekte.py -- Welche Ordner die Werkstatt oeffnen darf, und die letzten.

Ein Projekt ist ein Ordner, den der Nutzer waehlt - wie in Claude Code.
Ihn zu oeffnen heisst, ihm zu vertrauen. Vertrauen und die Liste der
letzten Projekte liegen im Benutzerordner (projekte.json neben dem
Schluessel), nie im Projekt: Ein geklonter Ordner darf sich nicht selbst
vertrauen. Geschluesselt nach dem aufgeloesten Pfad.

Vertrauen heisst bisher: Die Werkstatt zeigt und bearbeitet den Vortrag
darin. Ab Fahrplan 5b heisst es auch: Das Modell darf darin lesen. Deshalb
schon jetzt die Sperren - ein Laufwerk oder der Benutzerordner sind kein
Projekt, und Desktop, Dokumente, Downloads brauchen einen zweiten Klick.

Reines Python, kein Netz.
"""

import datetime
import json
import os
import re
import shutil
import tempfile

import schluessel as S

DATEI = "projekte.json"
LISTE_MAX = 30
VIELE_DATEIEN = 5000
UEBERGEHEN = {"node_modules", "__pycache__", ".git", ".slidewright"}

# Was aus der Vorlage in ein neues Projekt kommt. Nicht: werkstatt.json
# (Chat und Unterlagen der Vorlage) und .slidewright/ (ihr Verlauf).
VORLAGE_DATEIEN = ("index.html", "folien.js", "bilder.js", "eigen.css", "README.md")


class ProjektFehler(Exception):
    """Mit einem Satz, den die Oberflaeche zeigen darf."""


def _norm(pfad):
    return os.path.normcase(os.path.realpath(os.path.abspath(pfad)))


def _unterhalb(pfad, basis):
    pfad, basis = _norm(pfad), _norm(basis)
    return pfad == basis or pfad.startswith(basis.rstrip(os.sep) + os.sep)


def _heim():
    return os.environ.get("USERPROFILE") or os.path.expanduser("~")


def _systemordner():
    """Ordner, unter denen nie ein Projekt liegt."""
    namen = ("WINDIR", "SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramW6432",
             "ProgramData", "APPDATA", "LOCALAPPDATA")
    return [os.environ[n] for n in namen if os.environ.get(n)]


def _heikle_ordner():
    """Ordner, die nur mit zweitem Klick ein Projekt werden: Was dort liegt,
    ist meist mehr als ein Vortrag."""
    basen = [_heim()] + [os.environ[n] for n in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer")
                         if os.environ.get(n)]
    aus = list(basen[1:])                                 # OneDrive selbst
    for b in basen:
        for name in ("Desktop", "Documents", "Dokumente", "Downloads"):
            aus.append(os.path.join(b, name))
    return aus


def _zaehlen(pfad, grenze):
    n = 0
    for wurzel, ordner, dateien in os.walk(pfad):
        ordner[:] = [o for o in ordner if o not in UEBERGEHEN and not o.startswith(".")]
        n += len(dateien)
        if n > grenze:
            return n
    return n


def pruefen(pfad):
    """Darf dieser Ordner ein Projekt sein?

    Liefert None (in Ordnung) oder einen Satz fuer die Rueckfrage (zweiter
    Klick noetig). Wirft ProjektFehler, wenn er es nie sein darf."""
    if not pfad or not isinstance(pfad, str):
        raise ProjektFehler("Kein Ordner angegeben.")
    if pfad.startswith(("\\\\", "//")):
        raise ProjektFehler("Ein Netzwerkpfad kann kein Projekt sein.")
    if not os.path.isdir(pfad):
        raise ProjektFehler("Diesen Ordner gibt es nicht.")
    voll = _norm(pfad)
    if os.path.dirname(voll) == voll:
        raise ProjektFehler("Ein ganzes Laufwerk kann kein Projekt sein.")
    if voll == _norm(_heim()):
        raise ProjektFehler("Der ganze Benutzerordner kann kein Projekt sein - "
                            "bitte einen Ordner darin waehlen.")
    temp = tempfile.gettempdir()
    if voll == _norm(temp):
        raise ProjektFehler("Der ganze Temp-Ordner kann kein Projekt sein - "
                            "bitte einen Ordner darin waehlen.")
    for sys_ordner in _systemordner():
        # Unter %LOCALAPPDATA% liegen Browserprofile und Anmeldedaten - aber
        # auch Temp, wohin man ein Zip auspackt. Darin darf ein Projekt sein.
        if _unterhalb(voll, sys_ordner) and not _unterhalb(voll, temp):
            raise ProjektFehler("Ein Systemordner kann kein Projekt sein.")
    if _unterhalb(S.ordner(), voll):
        raise ProjektFehler("Dieser Ordner enthaelt die Einstellungen von Slidewright "
                            "und kann kein Projekt sein.")
    for heikel in _heikle_ordner():
        if os.path.isdir(heikel) and voll == _norm(heikel):
            return ("„%s“ ist ein Sammelordner. Darin liegt meist mehr als ein Vortrag - "
                    "trotzdem als Projekt oeffnen?" % os.path.basename(os.path.abspath(pfad).rstrip("/\\")))
    if _zaehlen(voll, VIELE_DATEIEN) > VIELE_DATEIEN:
        return ("In diesem Ordner liegen mehr als %d Dateien - trotzdem als Projekt oeffnen?"
                % VIELE_DATEIEN)
    return None


def ist_vortrag(pfad):
    return os.path.isfile(os.path.join(pfad, "index.html"))


# --------------------------------------------------------------- die Liste

def _datei():
    return os.path.join(S.ordner(), DATEI)


def _lesen():
    try:
        with open(_datei(), encoding="utf-8") as f:
            d = json.load(f)
        liste = d.get("projekte") if isinstance(d, dict) else None
        if not isinstance(liste, list):
            return []
        return [p for p in liste if isinstance(p, dict) and isinstance(p.get("pfad"), str)]
    except (OSError, ValueError):
        return []


def _schreiben(liste):
    os.makedirs(S.ordner(), exist_ok=True)
    ziel = _datei()
    with open(ziel + ".neu", "w", encoding="utf-8") as f:
        json.dump({"projekte": liste[:LISTE_MAX]}, f, ensure_ascii=False, indent=2)
    os.replace(ziel + ".neu", ziel)


def liste():
    """Die letzten Projekte, neueste zuerst. Fehlt ein Ordner, steht er mit
    da (fehlt=True) - verschwinden laesst ihn erst der Nutzer."""
    aus = []
    for p in _lesen():
        aus.append({"pfad": p["pfad"], "name": p.get("name") or os.path.basename(p["pfad"]),
                     "zuletzt": p.get("zuletzt", ""),
                     "fehlt": not ist_vortrag(p["pfad"])})
    return aus


def vertraut(pfad):
    voll = _norm(pfad)
    return any(_norm(p["pfad"]) == voll for p in _lesen())


def vertrauen(pfad):
    """Nimmt den Ordner in die Liste auf (oder holt ihn nach vorn).
    Prueft vorher - wer hier ankommt, hat eine Rueckfrage schon bestaetigt."""
    pruefen(pfad)
    voll = os.path.realpath(os.path.abspath(pfad))
    rest = [p for p in _lesen() if _norm(p["pfad"]) != _norm(voll)]
    jetzt = datetime.datetime.now().isoformat(timespec="seconds")
    _schreiben([{"pfad": voll, "name": os.path.basename(voll), "zuletzt": jetzt}] + rest)
    return voll


def vergessen(pfad):
    voll = _norm(pfad)
    _schreiben([p for p in _lesen() if _norm(p["pfad"]) != voll])


# ---------------------------------------------------------- Neu aus Vorlage

NAME = re.compile(r"^[^\\/:*?\"<>|\x00-\x1f]{1,80}$")


def neu_aus_vorlage(eltern, name, wurzel):
    """Legt eltern/name als neues Projekt an: die Dateien der Vorlage und
    eine Kopie von kern/. Die index.html laedt danach kern/ statt ../kern/ -
    so laeuft der Ordner per Doppelklick fuer sich allein (Regel 2), und
    der Lizenzhinweis reist mit.

    Liefert den neuen Ordner. Wirft ProjektFehler, wenn es ihn schon gibt
    oder der Name nicht taugt."""
    name = (name or "").strip()
    if not NAME.match(name) or name.startswith(".") or name.endswith((".", " ")):
        raise ProjektFehler("Dieser Name taugt nicht fuer einen Ordner.")
    if not os.path.isdir(eltern):
        raise ProjektFehler("Den Ordner, in dem das Projekt entstehen soll, gibt es nicht.")
    ziel = os.path.join(eltern, name)
    if os.path.exists(ziel):
        raise ProjektFehler("Einen Ordner „%s“ gibt es dort schon." % name)
    vorlage = os.path.join(wurzel, "vorlage")
    kern = os.path.join(wurzel, "kern")
    os.makedirs(ziel)
    try:
        for datei in VORLAGE_DATEIEN:
            quelle = os.path.join(vorlage, datei)
            if os.path.isfile(quelle):
                shutil.copyfile(quelle, os.path.join(ziel, datei))
        shutil.copytree(kern, os.path.join(ziel, "kern"),
                        ignore=shutil.ignore_patterns(".*", "__pycache__"))
        index = os.path.join(ziel, "index.html")
        with open(index, encoding="utf-8", newline="") as f:
            text = f.read()
        text = text.replace("'../kern/", "'kern/").replace('"../kern/', '"kern/')
        with open(index, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    except Exception:
        shutil.rmtree(ziel, ignore_errors=True)
        raise
    return ziel
