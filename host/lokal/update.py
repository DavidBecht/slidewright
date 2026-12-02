"""update.py -- Neue Fassungen finden, pruefen, einspielen (Schritt 3).

Nutzer, 2. Dezember 2026: „Slidewright starten. Dann ueberpruefen auf neue
Version und einen Update-Knopf anbieten. Slidewright schliesst sich und ein
anderes Programm tauscht die Dateien aus. Slidewright wird automatisch wieder
gestartet.“

- **Nachsehen** beim Start (abschaltbar in den Einstellungen, "update"):
  eine Anfrage an die GitHub-API nach dem neuesten Release. Es geht nichts
  hinaus ausser dieser Anfrage - kein Zaehler, keine Kennung.
- **Laden** erst auf Klick: die Signatur (.zip.sig) und das Zip, nach
  %LOCALAPPDATA%\\Slidewright\\update. Die Signatur (Ed25519, ed25519.py)
  muss zum oeffentlichen Schluessel unten passen, die SHA-256 des Zips zur
  signierten Zeile, und das Zip muss die Form der portablen Fassung haben.
  Der private Schluessel liegt nur offline beim Projektverantwortlichen.
- **Einspielen**: das Zip neben den Programmordner auspacken (<Ordner>.neu),
  update_helfer.py samt einer Kopie des neuen Python nach %TEMP%, starten,
  Werkstatt beenden. Der Helfer wartet, benennt <Ordner> -> <Ordner>.alt und
  <Ordner>.neu -> <Ordner> um (zurueck, wenn etwas scheitert) und startet
  die neue Fassung mit --nach-update; die raeumt <Ordner>.alt spaeter weg.
- Nur fuer die portable Fassung mit beschreibbarem Elternordner. Sonst (ein
  Git-Klon, ein Ordner unter Programme) bietet die Werkstatt die Seite des
  Releases an.

Reines Python. Projekte und Benutzerdaten liegen nie im Programmordner.
"""

import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile

import ed25519

HIER = os.path.dirname(os.path.abspath(__file__))
REPO = "DavidBecht/slidewright"
QUELLE = "https://api.github.com/repos/%s/releases/latest" % REPO
# Der oeffentliche Schluessel der Releases (Ed25519). Der private liegt nur
# offline beim Projektverantwortlichen - werkzeug/signieren.py.
OEFFENTLICHER_SCHLUESSEL = "980ae4712d2bad9b47e385019b754220c8c4c2a7766c47d6ee99bae6a0e058ac"
SIG_FORMAT = "slidewright-update 1"
HOSTS = ("api.github.com", "github.com", "objects.githubusercontent.com",
         "release-assets.githubusercontent.com")
ZIP_MAX = 200 * 1024 * 1024
AUSGEPACKT_MAX = 600 * 1024 * 1024
DATEIEN_MAX = 2000
PFLICHT = ("Slidewright/Slidewright.cmd", "Slidewright/python/pythonw.exe",
           "Slidewright/host/lokal/werkstatt.py", "Slidewright/kern/vortrag.js")


class UpdateFehler(Exception):
    pass


def fassung(text):
    """'0.12.0' oder 'v0.12.0' -> (0, 12, 0); sonst None."""
    m = re.fullmatch(r"v?(\d{1,4})\.(\d{1,4})\.(\d{1,4})", str(text or "").strip())
    return tuple(int(x) for x in m.groups()) if m else None


def signatur_text(datei, version, sha256):
    """Was signiert wird: eine feste Zeilenfolge, nie das Zip selbst."""
    return ("%s\n%s\n%s\n%s\n" % (SIG_FORMAT, datei, version, sha256)).encode("utf-8")


class Zugang:
    """Wohin gefragt wird und mit welchem Schluessel - im Pruefmodus
    umstellbar (lokaler Dienst, Pruefschluessel), sonst fest."""

    def __init__(self, quelle=QUELLE, schluessel=OEFFENTLICHER_SCHLUESSEL, lokal_erlaubt=False):
        self.quelle = quelle
        self.schluessel = schluessel
        self.lokal_erlaubt = lokal_erlaubt

    def adresse_pruefen(self, url):
        t = urllib.parse.urlparse(url)
        if self.lokal_erlaubt and t.scheme == "http" and t.hostname == "127.0.0.1":
            return url
        if t.scheme != "https" or t.hostname not in HOSTS:
            raise UpdateFehler("Unerwartete Adresse fuer ein Update: %s" % (t.hostname or url)[:80])
        return url

    def holen(self, url, grenze, ziel=None, fortschritt=None):
        """Laedt url (Weiterleitungen nur zu erlaubten Adressen). Mit ziel in
        eine Datei, gibt dann die SHA-256 zurueck; sonst die Bytes."""
        zugang = self

        class Weiter(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, neu):
                zugang.adresse_pruefen(neu)
                return super().redirect_request(req, fp, code, msg, headers, neu)
        oeffner = urllib.request.build_opener(Weiter)
        anfrage = urllib.request.Request(self.adresse_pruefen(url), headers={
            "User-Agent": "Slidewright-Update", "Accept": "application/octet-stream, application/json"})
        try:
            with oeffner.open(anfrage, timeout=30) as a:
                laenge = int(a.headers.get("Content-Length") or 0)
                if laenge > grenze:
                    raise UpdateFehler("Die Datei ist groesser als erwartet.")
                if ziel is None:
                    roh = a.read(grenze + 1)
                    if len(roh) > grenze:
                        raise UpdateFehler("Die Antwort ist groesser als erwartet.")
                    return roh
                h, n = hashlib.sha256(), 0
                with open(ziel, "wb") as f:                     # ablage: kein Projekt (Benutzerordner)
                    while True:
                        stueck = a.read(1 << 20)
                        if not stueck:
                            break
                        n += len(stueck)
                        if n > grenze:
                            raise UpdateFehler("Die Datei ist groesser als erwartet.")
                        h.update(stueck)
                        f.write(stueck)
                        if fortschritt:
                            fortschritt(n, laenge)
                return h.hexdigest()
        except UpdateFehler:
            raise
        except (OSError, ValueError) as e:
            raise UpdateFehler("Keine Verbindung zu GitHub (%s)." % type(e).__name__)


def nachsehen(aktuell, zugang=None):
    """Das neueste Release: {"neu": bool, "version", "zip", "sig", "seite", "datei"}."""
    zugang = zugang or Zugang()
    roh = zugang.holen(zugang.quelle, 2 * 1024 * 1024)
    try:
        r = json.loads(roh.decode("utf-8"))
    except ValueError:
        raise UpdateFehler("Die Antwort von GitHub ist kein JSON.")
    if not isinstance(r, dict):
        raise UpdateFehler("Die Antwort von GitHub hat eine unerwartete Form.")
    version = fassung(r.get("tag_name"))
    if version is None or r.get("draft") or r.get("prerelease"):
        return {"neu": False}
    v = "%d.%d.%d" % version
    seite = r.get("html_url") if isinstance(r.get("html_url"), str) else "https://github.com/%s/releases" % REPO
    datei = "Slidewright-%s-win64.zip" % v
    urls = {}
    for a in r.get("assets") or []:
        if isinstance(a, dict) and isinstance(a.get("name"), str) and isinstance(a.get("browser_download_url"), str):
            urls[a["name"]] = a["browser_download_url"]
    neu = (fassung(aktuell) or (0, 0, 0)) < version
    return {"neu": neu, "version": v, "seite": seite, "datei": datei,
            "zip": urls.get(datei), "sig": urls.get(datei + ".sig")}


def zip_fassung(z):
    """Die VERSION aus host/lokal/werkstatt.py im Zip (oder None)."""
    try:
        roh = z.read("Slidewright/host/lokal/werkstatt.py")[:20000].decode("utf-8", "replace")
    except KeyError:
        return None
    m = re.search(r'^VERSION = "(\d+\.\d+\.\d+)"', roh, re.M)
    return m.group(1) if m else None


def zip_pruefen(pfad, version=None):
    """Hat das Zip die Form der portablen Fassung? Keine Wege nach draussen.
    Mit version: steht genau diese Fassung darin (sicherheits-pruefer 0.13.0, N4)."""
    try:
        with zipfile.ZipFile(pfad) as z:
            eintraege = z.infolist()
            if len(eintraege) > DATEIEN_MAX:
                raise UpdateFehler("Das Zip hat zu viele Dateien.")
            summe, namen = 0, set()
            for e in eintraege:
                n = e.filename
                if not n.startswith("Slidewright/") or "\\" in n or ":" in n or \
                        any(t in ("..", "") for t in n.rstrip("/").split("/")):
                    raise UpdateFehler("Das Zip enthaelt einen unerwarteten Pfad.")
                if (e.external_attr >> 16) & 0o170000 == 0o120000:
                    raise UpdateFehler("Das Zip enthaelt einen Verweis.")
                summe += e.file_size
                namen.add(n)
            if summe > AUSGEPACKT_MAX:
                raise UpdateFehler("Das Zip ist ausgepackt zu gross.")
            fehlt = [p for p in PFLICHT if p not in namen]
            if fehlt:
                raise UpdateFehler("Dem Zip fehlt %s." % fehlt[0])
            if version is not None and zip_fassung(z) != version:
                raise UpdateFehler("Im Zip steht eine andere Fassung als %s." % version)
    except zipfile.BadZipFile:
        raise UpdateFehler("Das ist kein gueltiges Zip.")


def laden(info, ordner, zugang=None, fortschritt=None):
    """Signatur pruefen, Zip laden, gegen die Signatur pruefen. Gibt den Pfad."""
    zugang = zugang or Zugang()
    if not info.get("zip") or not info.get("sig"):
        raise UpdateFehler("Zu dieser Fassung gibt es kein signiertes Zip.")
    try:
        schluessel = bytes.fromhex(zugang.schluessel)
    except ValueError:
        raise UpdateFehler("In dieser Fassung steht kein Schluessel fuer Updates.")
    try:
        sig = json.loads(zugang.holen(info["sig"], 4096).decode("utf-8"))
        signatur = bytes.fromhex(sig["signatur"])
        sha = str(sig["sha256"]).lower()
    except (ValueError, KeyError, TypeError, AttributeError):
        raise UpdateFehler("Die Signatur hat eine unerwartete Form.")
    if sig.get("datei") != info["datei"] or sig.get("version") != info["version"] or \
            not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise UpdateFehler("Die Signatur gehoert nicht zu dieser Fassung.")
    if not ed25519.pruefen(schluessel, signatur_text(info["datei"], info["version"], sha), signatur):
        raise UpdateFehler("Die Signatur ist ungueltig - das Update wird nicht eingespielt.")
    os.makedirs(ordner, exist_ok=True)                          # ablage: kein Projekt (Benutzerordner)
    ziel = os.path.join(ordner, info["datei"])
    teil = ziel + ".teil"
    try:
        geladen = zugang.holen(info["zip"], ZIP_MAX, ziel=teil, fortschritt=fortschritt)
        if geladen != sha:
            raise UpdateFehler("Das geladene Zip passt nicht zur Signatur - das Update wird nicht eingespielt.")
        zip_pruefen(teil, info["version"])
        os.replace(teil, ziel)                                  # ablage: kein Projekt (Benutzerordner)
    finally:
        if os.path.exists(teil):
            os.remove(teil)                                     # ablage: kein Projekt (Benutzerordner)
    return ziel, sha


def datei_sha(pfad):
    h = hashlib.sha256()
    with open(pfad, "rb") as f:
        for stueck in iter(lambda: f.read(1 << 20), b""):
            h.update(stueck)
    return h.hexdigest()


def kann_einspielen(wurzel):
    """None, wenn das Einspielen hier geht - sonst der Grund."""
    if os.name != "nt":
        return "Automatische Updates gibt es nur fuer die portable Windows-Fassung."
    if not os.path.isfile(os.path.join(wurzel, "python", "pythonw.exe")) or \
            os.path.isdir(os.path.join(wurzel, ".git")):
        return "Das ist keine portable Fassung (etwa ein Git-Klon) - bitte selbst aktualisieren."
    eltern = os.path.dirname(os.path.abspath(wurzel))
    try:
        probe = tempfile.mkdtemp(dir=eltern, prefix=".slidewright-probe-")
        os.rmdir(probe)
    except OSError:
        return "Neben dem Programmordner darf nicht geschrieben werden - das Zip bitte selbst auspacken."
    return None


def _wegraeumen(pfad):
    def schreibbar(f, p, _):
        try:
            os.chmod(p, 0o700)
            f(p)
        except OSError:
            pass
    if os.path.isdir(pfad):
        shutil.rmtree(pfad, onerror=schreibbar)


def ist_verweis(pfad):
    try:
        return os.path.islink(pfad) or (hasattr(os.path, "isjunction") and os.path.isjunction(pfad)) or \
            bool(getattr(os.lstat(pfad), "st_file_attributes", 0) & 0x400)      # REPARSE_POINT
    except OSError:
        return False


def einspielen(zip_pfad, wurzel, pid, version, mit=(), sha=None):
    """Auspacken neben den Programmordner, Helfer starten. Danach muss die
    Werkstatt enden - der Helfer wartet auf pid. Gibt die Logdatei zurueck.
    sha: die signierte Pruefsumme - die Datei wird vor dem Auspacken noch
    einmal gerechnet (zwischen Laden und Einspielen austauschbar, N3)."""
    grund = kann_einspielen(wurzel)
    if grund:
        raise UpdateFehler(grund)
    if sha is not None and datei_sha(zip_pfad) != sha:
        raise UpdateFehler("Das geladene Zip hat sich seit der Pruefung geaendert - nicht eingespielt.")
    zip_pruefen(zip_pfad, version)
    wurzel = os.path.abspath(wurzel)
    neu = wurzel + ".neu"
    if ist_verweis(neu):
        raise UpdateFehler("Neben dem Programmordner liegt ein Verweis %s - bitte von Hand entfernen." % os.path.basename(neu))
    _wegraeumen(neu)
    if os.path.lexists(neu):
        raise UpdateFehler("%s laesst sich nicht wegraeumen - bitte von Hand entfernen." % os.path.basename(neu))
    os.mkdir(neu)                                               # exklusiv (N1)
    with zipfile.ZipFile(zip_pfad) as z:
        for e in z.infolist():
            rel = e.filename[len("Slidewright/"):]
            if not rel:
                continue
            ziel = os.path.join(neu, *rel.rstrip("/").split("/"))
            if e.is_dir():
                os.makedirs(ziel, exist_ok=True)               # ablage: kein Projekt (neben dem Programm)
                continue
            os.makedirs(os.path.dirname(ziel), exist_ok=True)  # ablage: kein Projekt (neben dem Programm)
            with z.open(e) as q, open(ziel, "wb") as f:        # ablage: kein Projekt (neben dem Programm)
                shutil.copyfileobj(q, f)
    # Der Helfer laeuft aus %TEMP% mit einer Kopie des neuen Python - aus dem
    # Programmordner selbst liesse er sich nicht umbenennen, solange er laeuft
    hilfe = tempfile.mkdtemp(prefix="slidewright-update-")
    shutil.copytree(os.path.join(neu, "python"), os.path.join(hilfe, "python"))
    shutil.copyfile(os.path.join(HIER, "update_helfer.py"), os.path.join(hilfe, "update_helfer.py"))
    log = os.path.join(os.path.dirname(zip_pfad), "helfer.log")
    befehl = [os.path.join(hilfe, "python", "pythonw.exe"), "-B", os.path.join(hilfe, "update_helfer.py"),
              "--pid", str(pid), "--wurzel", wurzel, "--neu", neu, "--version", version, "--log", log]
    for m in mit:
        befehl.append("--mit=" + m)        # sonst liest argparse "--kein-fenster" als eigene Option
    subprocess.Popen(befehl, cwd=hilfe, close_fds=True,
                     creationflags=0x00000008 | 0x00000200)     # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    return log


def alt_wegraeumen(alt, wurzel):
    """Nach einem Update: <Ordner>.alt weg - nur genau dieser Nachbar, nur wenn
    er wie ein Programmordner von Slidewright aussieht, kein Verweis ist und
    oben nichts enthaelt, was die neue Fassung nicht auch hat. Hat jemand
    selbst etwas hineingelegt, bleibt er stehen (sicherheits-pruefer 0.13.0, N6)."""
    alt, wurzel = os.path.abspath(alt), os.path.abspath(wurzel)
    if alt != wurzel + ".alt" or ist_verweis(alt) or \
            not os.path.isfile(os.path.join(alt, "host", "lokal", "werkstatt.py")):
        return False
    try:
        fremd = {n.lower() for n in os.listdir(alt)} - {n.lower() for n in os.listdir(wurzel)}
    except OSError:
        return False
    if fremd:
        return False
    _wegraeumen(alt)
    return not os.path.exists(alt)


def reste_wegraeumen(update_ordner):
    """Nach einem Update: das geladene Zip und die Helfer-Ordner in %TEMP% -
    nur Namen nach genau diesem Muster (N7)."""
    try:
        for n in os.listdir(update_ordner):
            if re.fullmatch(r"Slidewright-\d+\.\d+\.\d+-win64\.zip(\.teil)?", n):
                os.remove(os.path.join(update_ordner, n))       # ablage: kein Projekt (Benutzerordner)
    except OSError:
        pass
    tmp = tempfile.gettempdir()
    try:
        for n in os.listdir(tmp):
            p = os.path.join(tmp, n)
            if n.startswith("slidewright-update-") and not ist_verweis(p) and \
                    os.path.isfile(os.path.join(p, "update_helfer.py")):
                _wegraeumen(p)
    except OSError:
        pass
