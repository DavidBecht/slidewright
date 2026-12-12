"""ki_abo.py -- Das Modell ueber Claude Code und das claude.ai-Abo rufen.

NUR FUER DEN EIGENEN RECHNER. Gewaehlt in der Oberflaeche (unter dem
Chat) oder beim Start mit `werkstatt.py --abo`, sonst ruht diese Datei. Der Normalweg bleibt ki.py mit API-Schluessel.

Warum nicht fuer alle: Anthropic erlaubt Drittprogrammen nicht, Anfragen
ueber die Abo-Anmeldung ihrer Nutzer zu leiten
(https://code.claude.com/docs/en/legal-and-compliance). Wer sein eigenes
Abo fuer sich selbst benutzt, ruft nur das unveraenderte Claude Code auf.
Bewertung des architekt vom 23.11.2026.

Was hier gilt, damit Claude Code keinen zweiten Schreibweg mitbringt
(Regel 7):

- Alle Werkzeuge aus (--tools ""), keine MCP-Server, keine Einstellungen,
  Hooks, Skills, Plugins oder CLAUDE.md (--safe-mode, --setting-sources "").
- Gestartet in einem leeren Wegwerfordner ausserhalb des Projekts.
- Die Antwort wird als Strom gelesen. Meldet der Start ein anderes
  Werkzeug als StructuredOutput, oder ruft das Modell eines, wird der
  Prozess sofort beendet und die Antwort verworfen.
- Liegt danach irgendetwas im Arbeitsordner, wird verworfen.
- Was zurueckkommt, ist ein Vorschlag wie jeder andere: antwortPruefen,
  Probelauf, Diff, Klick.

Was bleibt: Verwaltete Richtlinien (managed settings) laesst Claude Code
nicht abschalten. Auf dem eigenen Rechner gibt es keine.

Regel 3: ANTHROPIC_API_KEY wird dem Prozess weggenommen - sonst rechnete
Claude Code ueber die API ab, und der Schluessel ginge in einen fremden
Prozess. Der Start meldet apiKeySource; alles ausser "none" wird verworfen.
"""

import json
import re
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

import ki as K

MODELL = K.MODELL
AUFWAND = K.AUFWAND
FRIST = 600                       # Sekunden, dann wird der Prozess beendet
ERLAUBT = {"StructuredOutput"}    # das einzige Werkzeug: die Antwortform
# Mit einem Projekt dazu genau die Lesewerkzeuge aus lesen_mcp.py
LESE_WERKZEUGE = {"mcp__slidewright__liste", "mcp__slidewright__lesen", "mcp__slidewright__suchen"}
PROBIER_WERKZEUG = "mcp__slidewright__ausprobieren"
MCP_NAME = "slidewright"

# Was Claude Code nebenbei schicken wuerde, soweit es sich abschalten laesst
STILL = {
    "DISABLE_TELEMETRY": "1",
    "DISABLE_ERROR_REPORTING": "1",
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
}
# Geerbt aus einer laufenden Claude-Code-Sitzung, oder ein Schluessel
WEG = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDECODE",
       "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SSE_PORT", "ANTHROPIC_BASE_URL")

# Fuer die Pruefung umstellbar: eine Liste ersetzt den Aufruf ganz
# (pruefe_ki_abo.py setzt [python, nachgebautes_claude.py])
_programm = None


def finden(name):
    """Ein Programm im PATH - nie aus dem Arbeitsordner. Windows sucht dort
    zuerst: Nach einem Doppelklick auf einen zugeschickten Vortrag war das
    dessen Ordner, und eine claude.bat darin lief schon bei der Frage nach dem
    Anmeldestand (sicherheits-pruefer, 0.19.0, H2). werkstatt.py wechselt
    ausserdem den Arbeitsordner; hier haelt es auch ohne das."""
    os.environ["NoDefaultCurrentDirectoryInExePath"] = "1"
    p = shutil.which(name)
    # Steht "." im PATH, kommt ein relativer Treffer
    return p if p and os.path.isabs(p) else None


def programm():
    if _programm:
        return _programm if isinstance(_programm, str) else _programm[-1]
    return finden("claude")


def _aufruf():
    return list(_programm) if isinstance(_programm, list) else [programm()]


def stand():
    p = programm()
    anmeldung = anmeldestand() if p else {"angemeldet": False}
    if not p:
        hinweis = ("Claude Code ist nicht installiert oder nicht im PATH - oben "
                   "auf den API-Schluessel umstellen.")
    elif not anmeldung["angemeldet"]:
        hinweis = ("Claude Code ist nicht angemeldet - oben auf Claude Code "
                   "klicken und anmelden.")
    else:
        hinweis = None
    return {
        "weg": "abo",
        # Dieselben Felder wie ki.stand(), damit die Oberflaeche nicht
        # unterscheiden muss, ob sie senden darf. "schluessel" heisst hier:
        # angemeldet.
        "paket": bool(p),
        "schluessel": bool(p) and anmeldung["angemeldet"],
        "anmeldung": anmeldung,
        "modell": MODELL,
        "ziel": MODELL + " über Claude Code (claude.ai-Abo)",
        "max_zeichen": K.MAX_ZEICHEN,
        "hinweis": hinweis,
        "abo_hinweis": "Über Claude Code gelten die Bedingungen deines claude.ai-Kontos; "
                       "ob Anfragen zum Training verwendet werden, hängt an der "
                       "Einstellung in deinem Konto.",
    }


def _umgebung():
    u = {k: v for k, v in os.environ.items() if k not in WEG}
    u.update(STILL)
    return u


# ------------------------------------------------------------ Anmeldung
#
# Claude Code meldet sich ueber den Browser an (OAuth). Die Werkstatt
# nimmt NIE Zugangsdaten entgegen: Sie startet `claude auth login`, das
# die Anmeldeseite von Anthropic oeffnet, und fragt danach den Stand ab.
# Aus `claude auth status` geht nur weiter, ob angemeldet, wie und bis
# wann - die E-Mail-Adresse und alles andere bleiben hier.

ANMELDE_FRIST = 300               # Sekunden, dann wird `auth login` beendet
_anmeldung = None                 # der laufende `claude auth login`


def _kurz(befehl, frist=20):
    """Ein kurzer Aufruf von Claude Code; (Rueckgabewert, Ausgabe)."""
    try:
        r = subprocess.run(_aufruf() + befehl, env=_umgebung(), capture_output=True,
                           text=True, encoding="utf-8", errors="replace",
                           timeout=frist, stdin=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode, r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return None, ""


def anmeldestand():
    """{angemeldet, art, ablauf, laeuft} - nie mehr als das."""
    code, aus = _kurz(["auth", "status", "--json"])
    try:
        d = json.loads(aus) if aus.strip() else {}
    except ValueError:
        d = {}
    if not isinstance(d, dict):
        d = {}
    art = d.get("authMethod")
    ablauf = d.get("loginExpiresAt")
    return {
        "angemeldet": d.get("loggedIn") is True,
        "art": art if isinstance(art, str) and len(art) < 40 else None,
        "ablauf": ablauf if isinstance(ablauf, str) and len(ablauf) < 40 else None,
        "laeuft": anmeldung_laeuft(),
        "lesbar": code is not None and bool(d),
    }


def anmeldung_laeuft():
    return _anmeldung is not None and _anmeldung.poll() is None


def anmelden():
    """Startet `claude auth login` - es oeffnet die Anmeldeseite im Browser.
    Kehrt sofort zurueck; ob es geklappt hat, zeigt anmeldestand()."""
    global _anmeldung
    if not programm():
        raise K.KiFehler("Claude Code ist nicht installiert.")
    if anmeldung_laeuft():
        return anmeldestand()
    try:
        _anmeldung = subprocess.Popen(
            _aufruf() + ["auth", "login", "--claudeai"], env=_umgebung(),
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError as e:
        raise K.KiFehler("Claude Code liess sich nicht starten (%s)." % type(e).__name__)
    uhr = threading.Timer(ANMELDE_FRIST, _abbrechen, [_anmeldung])
    uhr.daemon = True
    uhr.start()
    return anmeldestand()


def abmelden():
    global _anmeldung
    if anmeldung_laeuft():
        _abbrechen(_anmeldung)
    _anmeldung = None
    if programm():
        _kurz(["auth", "logout"])
    return anmeldestand()


def _python_fuer_mcp():
    """Das Python fuer den MCP-Server. pythonw.exe (portable Fassung) hat
    keine Konsole - fuer stdio braucht es python.exe daneben."""
    exe = sys.executable
    if os.path.basename(exe).lower() == "pythonw.exe":
        nebenan = os.path.join(os.path.dirname(exe), "python.exe")
        if os.path.isfile(nebenan):
            return nebenan
    return exe


def _mcp_einrichten(ablage, projekt, obergrenze, ausnehmen=None, probieren=False):
    """Die MCP-Konfiguration fuer lesen_mcp.py - in der Ablage, nie im
    Arbeitsordner. Liefert (Konfigdatei, Protokolldatei, Haltdatei)."""
    protokoll = os.path.join(ablage, "lesen.jsonl")
    halt = os.path.join(ablage, "halt")
    open(protokoll, "w").close()
    cfg = os.path.join(ablage, "mcp.json")
    with open(cfg, "w", encoding="utf-8") as f:
        json.dump({"mcpServers": {MCP_NAME: {
            "command": _python_fuer_mcp(),
            "args": ["-B", os.path.join(os.path.dirname(os.path.abspath(__file__)), "lesen_mcp.py"),
                     "--protokoll", protokoll,
                     "--obergrenze", str(int(obergrenze or 0)), "--halt", halt]
            + (["--projekt", projekt] if projekt else [])
            + (["--probieren", ablage] if probieren else [])
            + [x for rel in (ausnehmen or []) for x in ("--ausnehmen", rel)]}}}, f)
    return cfg, protokoll, halt


def _befehl(systemdatei, schema, mcp=None, erlaubt=None):
    """mcp: die Konfigdatei der Lesewerkzeuge - oder None (ohne Lesen).

    Ohne Lesen --safe-mode: schaltet alles ab, auch MCP. Mit Lesen geht das
    nicht (gemessen: --safe-mode laedt auch einen ausdruecklich
    uebergebenen MCP-Server nicht); dann --restricted, und die Wache beim
    Start prueft Werkzeuge, MCP-Server und Plugins."""
    if mcp:
        abschirmung = ["--restricted", "--tools", "", "--strict-mcp-config", "--mcp-config", mcp,
                       "--allowedTools", " ".join(sorted(erlaubt if erlaubt is not None else LESE_WERKZEUGE))]
    else:
        abschirmung = ["--safe-mode", "--tools", "", "--strict-mcp-config"]
    return _aufruf() + ["-p"] + abschirmung + [
            "--setting-sources", "", "--disable-slash-commands",
            "--permission-mode", "dontAsk", "--permission-prompts", "none",
            "--no-session-persistence",
            "--system-prompt-file", systemdatei,
            "--model", MODELL, "--effort", AUFWAND,
            "--json-schema", json.dumps(schema, separators=(",", ":")),
            "--output-format", "stream-json", "--verbose"]


def _abbrechen(p):
    try:
        p.kill()
    except OSError:
        pass


def anfragen(system, nachricht, schema, projekt=None, ereignis=None, halt=None,
             obergrenze=None, ausnehmen=None, probieren=None):
    """Wie ki.anfragen(), dieselbe Rueckgabe, dieselben Fehlerklassen.

    Mit projekt darf das Modell darin lesen (lesen_mcp.py). ereignis(e)
    bekommt jedes Lesen sofort, halt (threading.Event) haelt die Runde an:
    Danach wird nichts mehr gelesen, und der Prozess endet."""
    K._pruefen(system, nachricht, schema)
    if not programm():
        raise K.KiFehler(stand()["hinweis"])

    ablage = tempfile.mkdtemp(prefix="slidewright-abo-")
    arbeit = tempfile.mkdtemp(prefix="slidewright-abo-leer-")
    try:
        systemdatei = os.path.join(ablage, "system.txt")
        with open(systemdatei, "w", encoding="utf-8") as f:
            f.write(system)
        mcp = protokoll = haltdatei = None
        # Mit Lesen die drei Lesewerkzeuge, mit Ausprobieren dessen Werkzeug -
        # beides ueber unseren MCP-Server, sonst gar keins
        erlaubt_mcp = (LESE_WERKZEUGE if projekt else set()) | ({PROBIER_WERKZEUG} if probieren else set())
        if projekt or probieren:
            mcp, protokoll, haltdatei = _mcp_einrichten(
                ablage, projekt, obergrenze, ausnehmen, probieren=bool(probieren))
        try:
            p = subprocess.Popen(
                _befehl(systemdatei, schema, mcp, erlaubt_mcp), cwd=arbeit, env=_umgebung(),
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True, encoding="utf-8",
                errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as e:
            raise K.KiFehler("Claude Code liess sich nicht starten (%s)." % type(e).__name__)

        uhr = threading.Timer(FRIST, _abbrechen, [p])
        uhr.start()
        fertig = threading.Event()
        gelesen = []
        mitleser = None
        if protokoll:
            mitleser = threading.Thread(target=_mitlesen, args=(protokoll, ereignis, gelesen, fertig),
                                        daemon=True)
            mitleser.start()
        if halt is not None:
            threading.Thread(target=_halt_weitergeben, args=(halt, haltdatei, p, fertig),
                             daemon=True).start()
        if probieren:
            threading.Thread(target=_probieren_bedienen, args=(ablage, probieren, fertig),
                             daemon=True).start()
        fehler_text = []
        fehlerleser = threading.Thread(target=_fehler_lesen, args=(p, fehler_text), daemon=True)
        fehlerleser.start()
        try:
            try:
                p.stdin.write(nachricht)
                p.stdin.close()
            except OSError:
                pass
            sonst = []
            ergebnis, verstoss = _lesen(p, lesen=bool(mcp), sonst=sonst, erlaubt_mcp=erlaubt_mcp)
        finally:
            fertig.set()
            uhr.cancel()
            if p.poll() is None:
                _abbrechen(p)
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass

        if mitleser:
            mitleser.join(5)                                   # was noch nachkam
        # stderr bis zu Ende lesen lassen: Endet Claude Code sofort (abgemeldet),
        # stand der Satz sonst noch nicht da - "keine Antwort" statt "anmelden"
        # (gesehen in CI, 0.13.0)
        fehlerleser.join(5)
        if halt is not None and halt.is_set():
            raise K.KiFehler("Angehalten.", "angehalten")
        if verstoss:
            raise K.KiFehler("Antwort verworfen: " + verstoss)
        if os.listdir(arbeit):
            raise K.KiFehler("Antwort verworfen: Claude Code hat im Arbeitsordner "
                             "etwas angelegt.")
        if ergebnis is None:
            rest = K._ohne_schluessel((fehler_text[0] if fehler_text else "").strip())
            # Abgemeldet, Limit, kein Netz: Das steht oft nur auf stderr oder
            # als Zeile ohne JSON - dieselbe Einordnung wie fuer das Ergebnis
            einordnung = abo_fehler(rest + "\n" + "\n".join(sonst))
            if einordnung:
                raise einordnung
            raise K.KiFehler("Claude Code hat keine Antwort geliefert" +
                             (": " + rest[-300:] if rest else
                              " (nach %d s abgebrochen?)." % FRIST))
        aus = _auswerten(ergebnis)
        aus["gelesen"] = gelesen
        return aus
    finally:
        shutil.rmtree(ablage, ignore_errors=True)
        shutil.rmtree(arbeit, ignore_errors=True)


LESEN_EREIGNISSE_MAX = 500
FEHLER_MAX = 1000000                      # so viel stderr wird behalten (das Ende)


def _fehler_lesen(p, ziel):
    """stderr ganz lesen (sonst blockiert ein voller Puffer den Prozess),
    aber nur das letzte Megabyte behalten (sicherheits-pruefer, 0.6.7)."""
    rest = ""
    try:
        while True:
            stueck = p.stderr.read(65536)
            if not stueck:
                break
            rest = (rest + stueck)[-FEHLER_MAX:]
    except (OSError, ValueError):
        pass
    ziel.append(rest)


def _mitlesen(protokoll, ereignis, gelesen, fertig):
    """Liest die Protokolldatei des MCP-Servers mit: jedes neue Lesen geht
    sofort an ereignis() und in gelesen. Endet nach einem letzten Durchgang,
    sobald fertig gesetzt ist - einmal, in diesem einen Thread."""
    pos = 0
    letzter = False
    while True:
        try:
            with open(protokoll, "rb") as f:
                f.seek(pos)
                for zeile in f:
                    if not zeile.endswith(b"\n"):
                        break                           # halb geschrieben - spaeter
                    pos += len(zeile)
                    try:
                        e = json.loads(zeile.decode("utf-8"))
                    except ValueError:
                        continue
                    if len(gelesen) < LESEN_EREIGNISSE_MAX:
                        gelesen.append(e)
                    if ereignis:
                        try:
                            ereignis(e)
                        except Exception:              # noqa: BLE001 - Anzeige darf nicht stoeren
                            pass
        except OSError:
            pass
        if letzter:
            return
        letzter = fertig.wait(0.2)


def _halt_weitergeben(halt, haltdatei, p, fertig):
    """Der Stopp-Knopf: Haltdatei anlegen (der MCP-Server liest danach
    nichts mehr), dann den Prozess beenden."""
    while not fertig.is_set():
        if halt.wait(0.2):
            try:
                open(haltdatei, "w").close()
            except OSError:
                pass
            _abbrechen(p)
            return


def _probieren_bedienen(ablage, probieren, fertig):
    """Die Anfragen von lesen_mcp.py zum Ausprobieren: als Datei im Ordner
    der Runde. probieren() zeichnet im Dienst; das Ergebnis kommt daneben,
    erst geschrieben, dann umbenannt (der Server liest nie eine halbe Datei)."""
    while not fertig.wait(0.2):
        try:
            namen = [n for n in os.listdir(ablage) if n.startswith("probe-") and n.endswith(".anfrage.json")]
        except OSError:
            return
        for n in sorted(namen):
            stamm = os.path.join(ablage, n[:-len(".anfrage.json")])
            try:
                with open(stamm + ".anfrage.json", encoding="utf-8") as f:
                    eingabe = json.load(f)
                os.remove(stamm + ".anfrage.json")
            except (OSError, ValueError):
                continue
            try:
                text, bild = probieren(eingabe if isinstance(eingabe, dict) else {})
            except Exception as e:              # noqa: BLE001
                text, bild = "Nicht ausprobiert: %s." % type(e).__name__, None
            try:
                with open(stamm + ".erg.tmp", "w", encoding="utf-8") as f:
                    json.dump({"text": text, "bild": bild}, f)
                os.replace(stamm + ".erg.tmp", stamm + ".ergebnis.json")
            except OSError:
                pass


def _plugin_eingebaut(pl):
    return "@builtin" in str(pl.get("source", "")) or pl.get("path") == "builtin"


def _lesen(p, lesen=False, sonst=None, erlaubt_mcp=None):
    """Liest den Strom. Rueckgabe (Ergebnis-Ereignis oder None, Verstoss oder None).
    Zeilen ohne JSON (manche Fehler schreibt Claude Code so) landen in
    sonst - die letzten zehn, gekuerzt."""
    erlaubt = ERLAUBT | ((LESE_WERKZEUGE if erlaubt_mcp is None else erlaubt_mcp) if lesen else set())
    ergebnis = None
    for zeile in p.stdout:
        zeile = zeile.strip()
        if not zeile:
            continue
        try:
            d = json.loads(zeile)
        except ValueError:
            if sonst is not None:
                sonst.append(zeile[:300])
                del sonst[:-10]
            continue
        if not isinstance(d, dict):
            continue
        art = d.get("type")
        if art == "system" and d.get("subtype") == "init":
            werkzeuge = set(d.get("tools") or [])
            if werkzeuge - erlaubt:
                _abbrechen(p)
                return None, ("Claude Code meldet Werkzeuge (%s)."
                              % ", ".join(sorted(werkzeuge - erlaubt))[:200])
            server = d.get("mcp_servers") or []
            fremd = [m.get("name") for m in server if not lesen or m.get("name") != MCP_NAME]
            if fremd:
                _abbrechen(p)
                return None, "Claude Code hat fremde MCP-Server geladen (%s)." % ", ".join(map(str, fremd))[:200]
            fremde_plugins = [pl.get("name") for pl in d.get("plugins") or [] if not _plugin_eingebaut(pl)]
            if fremde_plugins:
                _abbrechen(p)
                return None, "Claude Code hat Plugins geladen (%s)." % ", ".join(map(str, fremde_plugins))[:200]
            if d.get("apiKeySource") not in (None, "none"):
                _abbrechen(p)
                return None, ("Claude Code wollte einen API-Schluessel benutzen statt "
                              "des Abos.")
        elif art == "assistant":
            for b in (d.get("message") or {}).get("content") or []:
                # Auch server_tool_use, mcp_tool_use und was noch kommt
                if str(b.get("type", "")).endswith("tool_use") and b.get("name") not in erlaubt:
                    _abbrechen(p)
                    return None, ("das Modell wollte das Werkzeug %s benutzen."
                                  % str(b.get("name"))[:60])
        elif art == "result":
            ergebnis = d
    return ergebnis, None


# Wie Claude Code Fehler meldet, aendert sich mit seinen Fassungen; die
# Muster sind deshalb weit und werden in pruefe_ki_abo.py an echten Saetzen
# geprueft (Nutzer, 28. November 2026: Re-Login, Wochen- und Tageslimit,
# Verbindungsabbrueche).
_ANMELDUNG = re.compile(r"not logged in|please run /login|/login|invalid api key|oauth token|"
                        r"token (has )?expired|authentication[_ ]error|unauthori[sz]ed|\b401\b|"
                        r"credentials? (are )?(missing|invalid|expired)|login (has )?expired", re.I)
_LIMIT = re.compile(r"usage limit|limit reached|hit your (usage )?limit|out of (extra )?usage|"
                    r"weekly limit|session limit|5-hour limit|five-hour limit", re.I)
_DROSSEL = re.compile(r"rate[_ ]limit|\b429\b|too many requests", re.I)
_UEBERLASTET = re.compile(r"overloaded|\b529\b|\b50[0234]\b|internal server error|"
                          r"service unavailable|api_error", re.I)
_VERBINDUNG = re.compile(r"connection (error|refused|reset|closed)|econnreset|econnrefused|"
                         r"etimedout|enotfound|eai_again|network|fetch failed|socket hang up|"
                         r"request timed out|timeout", re.I)


def _zuruecksetzen(text):
    """Wann das Limit endet, wenn Claude Code es sagt: als Unix-Zeit hinter
    „|“ (aeltere Fassungen) oder als „resets 3pm“ bzw. „resets Mon 9am“."""
    m = re.search(r"\|\s*(\d{10})\b", text)
    if m:
        try:
            return time.strftime("%d.%m. %H:%M", time.localtime(int(m.group(1))))
        except (ValueError, OverflowError, OSError):
            return ""
    m = re.search(r"resets?\s+(?:at\s+)?([^\n·|]{1,40}?)(?:\s*[·|.]|$)", text, re.I)
    if not m:
        return ""
    # Nur, was wie eine Zeit aussieht („3pm“, „Mon 9am“, „14:00“, mit
    # Zeitzone in Klammern) - kein Pfad oder anderer Text aus stderr in der
    # Meldung (sicherheits-pruefer, 0.6.7, N3)
    wann = m.group(1).strip()
    form = (r"^(?:(?:mon|tue|wed|thu|fri|sat|sun)[a-z]{0,6}\.?,?\s+)?\d{1,2}(?::\d{2})?\s*(?:am|pm)?"
            r"(?:\s*\([A-Za-z_]{1,20}(?:/[A-Za-z_]{1,30}){0,2}\))?$")
    return wann if re.match(form, wann, re.I) else ""


def abo_fehler(text):
    """Ein Fehlertext von Claude Code als KiFehler mit Art - oder None, wenn
    er sich nicht einordnen laesst. Die Reihenfolge zaehlt: Ein Limit nennt
    manchmal auch einen Statuscode, eine Anmeldung manchmal „limit“."""
    text = K._ohne_schluessel(str(text or "")).strip()
    if not text:
        return None
    if _ANMELDUNG.search(text):
        return K.KiFehler("Claude Code ist nicht (mehr) angemeldet. Oben in der Leiste auf "
                          "„Claude Code“ klicken und „Im Browser anmelden“ - danach den Bau "
                          "fortsetzen bzw. noch einmal senden.", "anmeldung")
    if _LIMIT.search(text):
        klein = text.lower()
        welches = ("Das Wochenlimit" if "week" in klein or "woche" in klein else
                   "Das 5-Stunden-Limit" if re.search(r"5[- ]hour|five[- ]hour|session", klein) else
                   "Das Nutzungslimit")
        wann = _zuruecksetzen(text)
        return K.KiFehler(welches + " des claude.ai-Abos ist aufgebraucht" +
                          (" - wieder frei ab " + wann if wann else "") +
                          ". Was fertig ist, bleibt; danach fortsetzen.", "limit")
    if _DROSSEL.search(text):
        return K.KiFehler("Zu viele Anfragen gerade - kurz warten und noch einmal.", "drossel")
    if _UEBERLASTET.search(text):
        return K.KiFehler("Das Modell ist gerade ueberlastet oder gestoert. In einer Minute "
                          "noch einmal.", "ueberlastet")
    if _VERBINDUNG.search(text):
        return K.KiFehler("Claude Code erreicht das Modell nicht. Ist der Rechner online?",
                          "verbindung")
    return None


def _auswerten(d):
    if d.get("is_error") or d.get("subtype") != "success":
        text = K._ohne_schluessel(str(d.get("result") or d.get("subtype") or ""))
        einordnung = abo_fehler(text)
        if einordnung:
            raise einordnung
        raise K.KiFehler("Claude Code meldet einen Fehler: " + text[:300])
    if d.get("permission_denials"):
        raise K.KiFehler("Antwort verworfen: Claude Code wollte etwas tun, "
                         "das abgelehnt wurde.")
    antwort = d.get("structured_output")
    if not isinstance(antwort, dict):
        try:
            antwort = json.loads(d.get("result") or "")
        except ValueError:
            raise K.KiFehler("Die Antwort war kein gueltiges JSON.")
        if not isinstance(antwort, dict):
            raise K.KiFehler("Die Antwort hat nicht die verabredete Form.")
    n = d.get("usage") or {}
    return {
        "antwort": antwort,
        "nutzung": {
            "ein": (n.get("input_tokens") or 0) + (n.get("cache_creation_input_tokens") or 0)
                   + (n.get("cache_read_input_tokens") or 0),
            "aus": n.get("output_tokens") or 0,
            "cache_gelesen": n.get("cache_read_input_tokens") or 0,
            "cache_geschrieben": n.get("cache_creation_input_tokens") or 0,
        },
        "modell": MODELL + " (Abo)",
        "stop": d.get("stop_reason"),
        "anfrage_id": None,
        "weg": "abo",
    }
