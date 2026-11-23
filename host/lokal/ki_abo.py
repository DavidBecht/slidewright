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
import os
import shutil
import subprocess
import tempfile
import threading

import ki as K

MODELL = K.MODELL
AUFWAND = K.AUFWAND
FRIST = 600                       # Sekunden, dann wird der Prozess beendet
ERLAUBT = {"StructuredOutput"}    # das einzige Werkzeug: die Antwortform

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


def programm():
    if _programm:
        return _programm if isinstance(_programm, str) else _programm[-1]
    return shutil.which("claude")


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


def _befehl(systemdatei, schema):
    return _aufruf() + ["-p",
            "--safe-mode", "--tools", "", "--strict-mcp-config",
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


def anfragen(system, nachricht, schema):
    """Wie ki.anfragen(), dieselbe Rueckgabe, dieselben Fehlerklassen."""
    K._pruefen(system, nachricht, schema)
    if not programm():
        raise K.KiFehler(stand()["hinweis"])

    ablage = tempfile.mkdtemp(prefix="slidewright-abo-")
    arbeit = tempfile.mkdtemp(prefix="slidewright-abo-leer-")
    try:
        systemdatei = os.path.join(ablage, "system.txt")
        with open(systemdatei, "w", encoding="utf-8") as f:
            f.write(system)
        try:
            p = subprocess.Popen(
                _befehl(systemdatei, schema), cwd=arbeit, env=_umgebung(),
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True, encoding="utf-8",
                errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as e:
            raise K.KiFehler("Claude Code liess sich nicht starten (%s)." % type(e).__name__)

        uhr = threading.Timer(FRIST, _abbrechen, [p])
        uhr.start()
        fehler_text = []
        threading.Thread(target=lambda: fehler_text.append(p.stderr.read()),
                         daemon=True).start()
        try:
            try:
                p.stdin.write(nachricht)
                p.stdin.close()
            except OSError:
                pass
            ergebnis, verstoss = _lesen(p)
        finally:
            uhr.cancel()
            if p.poll() is None:
                _abbrechen(p)
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass

        if verstoss:
            raise K.KiFehler("Antwort verworfen: " + verstoss)
        if os.listdir(arbeit):
            raise K.KiFehler("Antwort verworfen: Claude Code hat im Arbeitsordner "
                             "etwas angelegt.")
        if ergebnis is None:
            rest = K._ohne_schluessel((fehler_text[0] if fehler_text else "").strip())
            raise K.KiFehler("Claude Code hat keine Antwort geliefert" +
                             (": " + rest[-300:] if rest else
                              " (nach %d s abgebrochen?)." % FRIST))
        return _auswerten(ergebnis)
    finally:
        shutil.rmtree(ablage, ignore_errors=True)
        shutil.rmtree(arbeit, ignore_errors=True)


def _lesen(p):
    """Liest den Strom. Rueckgabe (Ergebnis-Ereignis oder None, Verstoss oder None)."""
    ergebnis = None
    for zeile in p.stdout:
        zeile = zeile.strip()
        if not zeile:
            continue
        try:
            d = json.loads(zeile)
        except ValueError:
            continue
        art = d.get("type")
        if art == "system" and d.get("subtype") == "init":
            werkzeuge = set(d.get("tools") or [])
            if werkzeuge - ERLAUBT:
                _abbrechen(p)
                return None, ("Claude Code meldet Werkzeuge (%s)."
                              % ", ".join(sorted(werkzeuge - ERLAUBT))[:200])
            if d.get("mcp_servers"):
                _abbrechen(p)
                return None, "Claude Code hat MCP-Server geladen."
            if d.get("apiKeySource") not in (None, "none"):
                _abbrechen(p)
                return None, ("Claude Code wollte einen API-Schluessel benutzen statt "
                              "des Abos.")
        elif art == "assistant":
            for b in (d.get("message") or {}).get("content") or []:
                if b.get("type") == "tool_use" and b.get("name") not in ERLAUBT:
                    _abbrechen(p)
                    return None, ("das Modell wollte das Werkzeug %s benutzen."
                                  % str(b.get("name"))[:60])
        elif art == "result":
            ergebnis = d
    return ergebnis, None


def _auswerten(d):
    if d.get("is_error") or d.get("subtype") != "success":
        text = K._ohne_schluessel(str(d.get("result") or d.get("subtype") or ""))
        klein = text.lower()
        if "login" in klein or "not logged" in klein or "authenticat" in klein:
            raise K.KiFehler("Claude Code ist nicht angemeldet. Einmal im Terminal "
                             "'claude' starten und /login ausfuehren.")
        if "limit" in klein:
            raise K.KiFehler("Das Nutzungslimit des Abos ist erreicht: " + text[:200])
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
