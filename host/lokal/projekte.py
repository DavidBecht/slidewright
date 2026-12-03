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
import tempfile

import schluessel as S

DATEI = "projekte.json"
LISTE_MAX = 30
VIELE_DATEIEN = 5000
UEBERGEHEN = {"node_modules", "__pycache__", ".git", ".slidewright"}

# (Was aus der Vorlage in einen neuen Vortrag kommt, steht in ablage.py.)
# Frueher kam hier ein ganzes Projekt aus der Vorlage. Nicht: werkstatt.json
# (Chat und Unterlagen der Vorlage) und .slidewright/ (ihr Verlauf).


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


def netzpfad(pfad):
    """Ein Netzwerkpfad, in welcher Schreibweise auch immer (\\\\, //, \\/)."""
    return str(pfad).replace("/", "\\").startswith("\\\\")


def _grundpruefung(pfad):
    """Was vor jedem Zugriff auf die Platte feststehen muss. Liefert den
    aufgeloesten Pfad. Ein Netzwerkpfad wird abgelehnt, BEVOR isdir() eine
    Verbindung zu einem fremden Rechner aufbaut."""
    if not pfad or not isinstance(pfad, str):
        raise ProjektFehler("Kein Ordner angegeben.")
    if "\x00" in pfad:
        raise ProjektFehler("Unzulaessiger Pfad.")
    if netzpfad(pfad):
        raise ProjektFehler("Ein Netzwerkpfad kann kein Projekt sein.")
    laufwerk, rest = os.path.splitdrive(pfad)
    if not os.path.isabs(pfad) or rest[:1] not in ("\\", "/") or (os.name == "nt" and not laufwerk):
        raise ProjektFehler("Bitte einen vollstaendigen Pfad angeben.")
    voll = _norm(pfad)
    # realpath loest ein verbundenes Netzlaufwerk zu UNC auf - noch einmal
    if netzpfad(voll):
        raise ProjektFehler("Ein Netzwerkpfad kann kein Projekt sein.")
    return voll


def _sperren(voll):
    """Was nie ein Projekt wird - auf dem aufgeloesten Pfad."""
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
    if _unterhalb(voll, S.ordner()):
        raise ProjektFehler("Ein Ordner in den Einstellungen von Slidewright kann kein Projekt sein.")


def pruefen(pfad):
    """Darf dieser Ordner ein Projekt sein?

    Liefert None (in Ordnung) oder einen Satz fuer die Rueckfrage (zweiter
    Klick noetig). Wirft ProjektFehler, wenn er es nie sein darf."""
    voll = _grundpruefung(pfad)
    if not os.path.isdir(voll):
        raise ProjektFehler("Diesen Ordner gibt es nicht.")
    _sperren(voll)
    for heikel in _heikle_ordner():
        if os.path.isdir(heikel) and voll == _norm(heikel):
            return ("„%s“ ist ein Sammelordner. Darin liegt meist mehr als ein Vortrag - "
                    "trotzdem als Projekt oeffnen?" % os.path.basename(os.path.abspath(pfad).rstrip("/\\")))
    if _zaehlen(voll, VIELE_DATEIEN) > VIELE_DATEIEN:
        return ("In diesem Ordner liegen mehr als %d Dateien - trotzdem als Projekt oeffnen?"
                % VIELE_DATEIEN)
    return None


def ist_vortrag(pfad):
    return os.path.isfile(os.path.join(pfad, "index.html")) and \
        os.path.isfile(os.path.join(pfad, "folien.js"))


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
        json.dump({"version": 2, "projekte": liste[:LISTE_MAX]}, f, ensure_ascii=False, indent=2)
    os.replace(ziel + ".neu", ziel)


def liste():
    """Die letzten Projekte, neueste zuerst. Fehlt ein Ordner, steht er mit
    da (fehlt=True) - verschwinden laesst ihn erst der Nutzer."""
    aus = []
    for p in _lesen():
        aus.append({"pfad": p["pfad"], "name": p.get("name") or os.path.basename(p["pfad"]),
                     "zuletzt": p.get("zuletzt", ""),
                     "fehlt": not os.path.isdir(p["pfad"])})
    return aus


def vertraut(pfad):
    voll = _norm(pfad)
    return any(_norm(p["pfad"]) == voll for p in _lesen())


def vertrauen(pfad):
    """Nimmt den Ordner in die Liste auf (oder holt ihn nach vorn).
    Prueft vorher - wer hier ankommt, hat eine Rueckfrage schon bestaetigt."""
    pruefen(pfad)
    voll = os.path.realpath(os.path.abspath(pfad))
    alle = _lesen()
    alt = next((p for p in alle if _norm(p["pfad"]) == _norm(voll)), {})
    rest = [p for p in alle if _norm(p["pfad"]) != _norm(voll)]
    jetzt = datetime.datetime.now().isoformat(timespec="seconds")
    eintrag = {"pfad": voll, "name": os.path.basename(voll), "zuletzt": jetzt}
    if isinstance(alt.get("aktiv"), str):
        eintrag["aktiv"] = alt["aktiv"]          # welcher Vortrag zuletzt offen war
    if isinstance(alt.get("reiter"), list):
        eintrag["reiter"] = alt["reiter"]        # welche als Reiter offen waren (6d)
    if alt.get("desktop") is True:
        eintrag["desktop"] = True                # fuer Claude Desktop freigegeben
    _schreiben([eintrag] + rest)
    return voll


def desktop_freigegeben():
    """Die Projekte, die Claude Desktop lesen darf, neueste zuerst - nur die,
    deren Ordner noch da ist und die Pruefung eines Projekts bestehen."""
    aus = []
    for p in _lesen():
        if p.get("desktop") is not True or not os.path.isdir(p["pfad"]):
            continue
        try:
            _sperren(_grundpruefung(p["pfad"]))   # ohne Zaehlen - das liefe bei jedem Aufruf
        except ProjektFehler:
            continue
        aus.append({"pfad": p["pfad"], "name": p.get("name") or os.path.basename(p["pfad"])})
    return aus


def desktop_setzen(pfad, an):
    """Freigabe fuer Claude Desktop an oder aus - nur fuer ein Projekt, dem
    schon vertraut wird. Gibt zurueck, ob es eines war."""
    voll = _norm(pfad)
    alle = _lesen()
    for p in alle:
        if _norm(p["pfad"]) == voll:
            if an:
                p["desktop"] = True
            else:
                p.pop("desktop", None)
            _schreiben(alle)
            return True
    return False


def desktop_an(pfad):
    voll = _norm(pfad)
    return any(_norm(p["pfad"]) == voll and p.get("desktop") is True for p in _lesen())


def aktiv(pfad):
    """Der Vortrag (relativ zum Projekt), der zuletzt offen war - oder None."""
    voll = _norm(pfad)
    for p in _lesen():
        if _norm(p["pfad"]) == voll and isinstance(p.get("aktiv"), str):
            return p["aktiv"]
    return None


def aktiv_merken(pfad, rel):
    """Merkt sich den offenen Vortrag - nur fuer ein Projekt, dem vertraut wird."""
    voll = _norm(pfad)
    alle = _lesen()
    for p in alle:
        if _norm(p["pfad"]) == voll:
            if p.get("aktiv") == rel:
                return
            p["aktiv"] = rel
            _schreiben(alle)
            return


def reiter(pfad):
    """Die Vortraege, die zuletzt als Reiter offen waren (6d) - oder None."""
    voll = _norm(pfad)
    for p in _lesen():
        if _norm(p["pfad"]) == voll and isinstance(p.get("reiter"), list):
            return [r for r in p["reiter"] if isinstance(r, str)][:20]
    return None


def reiter_merken(pfad, liste):
    """Merkt sich die offenen Reiter - nur fuer ein Projekt, dem vertraut wird."""
    voll = _norm(pfad)
    alle = _lesen()
    for p in alle:
        if _norm(p["pfad"]) == voll:
            if p.get("reiter") == list(liste):
                return
            p["reiter"] = list(liste)
            _schreiben(alle)
            return


def vergessen(pfad):
    voll = _norm(pfad)
    _schreiben([p for p in _lesen() if _norm(p["pfad"]) != voll])


# ---------------------------------------------------------- Neu aus Vorlage

NAME = re.compile(r"^[^\\/:*?\"<>|\x00-\x1f]{1,80}$")
# Namen, die Windows fuer Geraete haelt - ein Ordner "CON" laesst sich im
# Explorer kaum wieder loeschen. Gilt auch mit Endung ("aux.txt").
GERAETE = re.compile(r"^(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]|conin\$|conout\$)(\.|$)", re.I)


def _name_taugt(name):
    import unicodedata
    if not NAME.match(name) or name.startswith(".") or name.endswith((".", " ")):
        return False
    if GERAETE.match(name.strip()):
        return False
    # Steuer- und Formatzeichen (Bidi, Nullbreite) ordnen die Anzeige um
    return not any(unicodedata.category(c) in ("Cf", "Cc", "Co", "Cs") for c in name)


def neu_ordner(eltern, name):
    """Legt eltern/name als neues, leeres Projekt an - einen Ordner fuer
    Unterlagen. Vortraege entstehen darin mit „Neuer Vortrag“ (ablage.py).

    Liefert den neuen Ordner. Wirft ProjektFehler, wenn es ihn schon gibt
    oder der Name nicht taugt. Erst wird geprueft, dann angelegt."""
    name = (name or "").strip() if isinstance(name, str) else ""
    if not _name_taugt(name):
        raise ProjektFehler("Dieser Name taugt nicht fuer einen Ordner.")
    _grundpruefung(eltern)
    eltern_voll = os.path.realpath(os.path.abspath(eltern))
    if not os.path.isdir(eltern_voll):
        raise ProjektFehler("Den Ordner, in dem das Projekt entstehen soll, gibt es nicht.")
    ziel = os.path.join(eltern_voll, name)
    _sperren(_norm(ziel))
    if os.path.exists(ziel):
        raise ProjektFehler("Einen Ordner „%s“ gibt es dort schon." % name)
    os.mkdir(ziel)
    return ziel
