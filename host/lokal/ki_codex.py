"""ki_codex.py -- Das Modell ueber Codex (OpenAI) und das ChatGPT-Abo rufen.

Ein Weg wie ki_abo.py, mit derselben Schnittstelle (stand, anfragen,
anmeldestand, anmelden, abmelden) und denselben Fehlerklassen. Gewaehlt im
Blatt *Verbindung zum Modell* oder beim Start mit `werkstatt.py --codex`.

NUR FUER DEN EIGENEN RECHNER, bis der Projektverantwortliche mit OpenAI
geklaert hat, ob das Abo so genutzt werden darf (CLAUDE.md, *Weitere Wege*).

Was hier gilt, damit Codex keinen zweiten Schreibweg und keinen zweiten
Leseweg mitbringt (Regel 6 und 7) - gemessen an codex-cli 0.173 am
3. Dezember 2026:

- `codex exec` mit --ignore-user-config, --ignore-rules, --ephemeral,
  Sandbox read-only, Freigaben nie, kein AGENTS.md (project_doc_max_bytes=0),
  keine Websuche, eigene Anweisungen statt der von Codex
  (model_instructions_file). Abgeschaltet sind Shell, unified_exec, Apps,
  Plugins, Hooks, Bilder, Browser, Computer-Use, Unteragenten, Skills,
  Erinnerungen (AUS).
- Alle Modelle von Codex rufen Werkzeuge nur ueber den „Code Mode“: Das
  Modell schreibt JavaScript, ein Host fuehrt es aus. Gemessen: Darin gibt
  es weder require noch Deno noch fetch - keine Platte, kein Netz; was es
  rufen kann, sind die MCP-Werkzeuge. Deshalb bleibt code_mode_host an.
- Einziger MCP-Server: lesen_mcp.py, nur mit den freigegebenen Werkzeugen
  (enabled_tools) und ohne Rueckfrage (default_tools_approval_mode).
- Gestartet in einem leeren Wegwerfordner ausserhalb des Projekts.
- Der Strom (--json) wird mitgelesen. Jedes Item, das keine Nachricht, kein
  Denken und kein Aufruf unserer Werkzeuge ist (Befehl, Dateiaenderung,
  Websuche, Unteragent, fremder MCP-Server ...), beendet den Prozess, und
  die Antwort wird verworfen. Ebenso, wenn danach etwas im Arbeitsordner
  liegt.
- OPENAI_API_KEY und CODEX_API_KEY werden dem Prozess weggenommen - es
  zaehlt die Anmeldung von Codex, kein Schluessel aus der Umgebung.

Codex fuehrt eigene Protokolle in seinem Ordner (%USERPROFILE%\\.codex);
--ephemeral schreibt keine Sitzung, aber was Codex sonst ablegt, liegt bei
Codex - wie bei Claude Code.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading

import ki as K
import ki_abo as KA

NAME = "Codex"
FRIST = 600                       # Sekunden, dann wird der Prozess beendet
MCP_NAME = "slidewright"
LESE_WERKZEUGE = {"liste", "lesen", "suchen"}
PROBIER_WERKZEUG = "ausprobieren"
# Was Codex an Items melden darf, ohne dass abgebrochen wird. Alles andere
# (command_execution, file_change, web_search, collab_tool_call, ...) ist
# ein Werkzeug, das wir nicht gegeben haben.
ITEMS_ERLAUBT = {"agent_message", "reasoning", "error"}

# Gemessen an codex-cli 0.173: was es an eingebauten Faehigkeiten abzuschalten
# gibt. Unbekannte Namen stoeren Codex nicht (es warnt nur).
DENKSTUFE = "high"          # none, minimal, low, medium, high, xhigh, max (gemessen an 0.173)
AUS = ("shell_tool", "unified_exec", "apps", "plugins", "remote_plugin", "hooks",
       "image_generation", "view_image", "browser_use", "browser_use_external",
       "in_app_browser", "computer_use", "multi_agent", "multi_agent_v2", "sleep_tool",
       "goals", "tool_suggest", "skill_search", "skill_mcp_dependency_install",
       "memories", "workspace_dependencies")

# Geerbt aus der Umgebung: ein Schluessel, der statt der Anmeldung zaehlen
# wuerde, oder die Sitzung einer laufenden Codex-App
WEG = ("OPENAI_API_KEY", "CODEX_API_KEY", "OPENAI_BASE_URL", "CODEX_THREAD_ID",
       "CODEX_SANDBOX", "CODEX_SANDBOX_NETWORK_DISABLED")

# Fuer die Pruefung umstellbar: eine Liste ersetzt den Aufruf ganz
# (pruefe_ki_codex.py setzt [python, nachgebautes_codex.py])
_programm = None
_gefunden = []                    # einmal gesucht, dann gemerkt


def _aus_der_app():
    """Codex als App aus dem Microsoft Store bringt codex.exe mit, legt es
    aber nicht in den PATH. Den Ordner nennt die Registry des Benutzers."""
    if sys.platform != "win32":
        return None
    try:
        import winreg
        schl = (r"Software\Classes\Local Settings\Software\Microsoft\Windows"
                r"\CurrentVersion\AppModel\Repository\Packages")
        kandidaten = []
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, schl) as h:
            i = 0
            while True:
                try:
                    n = winreg.EnumKey(h, i)
                except OSError:
                    break
                i += 1
                if n.lower().startswith("openai.codex_"):
                    try:
                        with winreg.OpenKey(h, n) as s:
                            ordner = winreg.QueryValueEx(s, "PackageRootFolder")[0]
                    except OSError:
                        continue
                    exe = os.path.join(str(ordner), "app", "resources", "codex.exe")
                    if os.path.isfile(exe):
                        kandidaten.append(exe)
        return sorted(kandidaten)[-1] if kandidaten else None
    except (ImportError, OSError):
        return None


def programm():
    if _programm:
        return _programm if isinstance(_programm, str) else _programm[-1]
    if not _gefunden:
        _gefunden.append(shutil.which("codex") or _aus_der_app())
    return _gefunden[0]


def _aufruf():
    return list(_programm) if isinstance(_programm, list) else [programm()]


def _umgebung():
    u = {k: v for k, v in os.environ.items() if k not in WEG}
    u.update(KA.STILL)
    return u


def stand():
    p = programm()
    anmeldung = anmeldestand() if p else {"angemeldet": False}
    if not p:
        hinweis = "Codex ist nicht installiert - im Blatt „Verbindung zum Modell“ einen anderen Weg wählen."
    elif not anmeldung["angemeldet"]:
        hinweis = "Codex ist nicht angemeldet - im Blatt „Verbindung zum Modell“ bei Codex anmelden."
    else:
        hinweis = None
    return {
        "weg": "codex",
        "paket": bool(p),
        "schluessel": bool(p) and anmeldung["angemeldet"],
        "anmeldung": anmeldung,
        "modell": NAME,
        "ziel": "Codex (ChatGPT-Abo)",
        "max_zeichen": K.MAX_ZEICHEN,
        "hinweis": hinweis,
        "abo_hinweis": "Über Codex gelten die Bedingungen deines ChatGPT-Kontos; ob Anfragen "
                       "zum Training verwendet werden, hängt an der Einstellung in deinem Konto.",
    }


# ------------------------------------------------------------ Anmeldung
#
# Wie bei Claude Code: nie Zugangsdaten entgegennehmen. `codex login`
# oeffnet die Anmeldeseite im Browser; `codex login status` sagt nur
# „Logged in using ChatGPT“ bzw. „Not logged in“ - mehr geht nicht weiter.

ANMELDE_FRIST = 300
_anmeldung = None


def _kurz(befehl, frist=20):
    """(Rueckgabewert, stdout + stderr)."""
    try:
        r = subprocess.run(_aufruf() + befehl, env=_umgebung(), capture_output=True,
                           text=True, encoding="utf-8", errors="replace",
                           timeout=frist, stdin=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode, (r.stdout or "") + "\n" + (r.stderr or "")
    except (OSError, subprocess.TimeoutExpired):
        return None, ""


def anmeldestand():
    """{angemeldet, art, ablauf, laeuft, lesbar} - nie mehr als das."""
    code, aus = _kurz(["login", "status"])
    m = re.search(r"logged in using (?:an? )?(chatgpt|api key|access token)", aus, re.I)
    art = None
    if m:
        art = {"chatgpt": "ChatGPT", "api key": "API-Schlüssel",
               "access token": "Zugangstoken"}[m.group(1).lower()]
    angemeldet = code == 0 and m is not None
    return {
        "angemeldet": angemeldet,
        "art": art if angemeldet else None,
        "ablauf": None,
        "laeuft": anmeldung_laeuft(),
        "lesbar": code is not None and (m is not None or bool(re.search(r"not logged in", aus, re.I))),
    }


def anmeldung_laeuft():
    return _anmeldung is not None and _anmeldung.poll() is None


def anmelden():
    """Startet `codex login` - die Anmeldeseite geht im Browser auf. Kehrt
    sofort zurueck; ob es geklappt hat, zeigt anmeldestand()."""
    global _anmeldung
    if not programm():
        raise K.KiFehler("Codex ist nicht installiert.")
    if anmeldung_laeuft():
        return anmeldestand()
    try:
        _anmeldung = subprocess.Popen(
            _aufruf() + ["login"], env=_umgebung(),
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError as e:
        raise K.KiFehler("Codex liess sich nicht starten (%s)." % type(e).__name__)
    uhr = threading.Timer(ANMELDE_FRIST, KA._abbrechen, [_anmeldung])
    uhr.daemon = True
    uhr.start()
    return anmeldestand()


def abmelden():
    global _anmeldung
    if anmeldung_laeuft():
        KA._abbrechen(_anmeldung)
    _anmeldung = None
    if programm():
        _kurz(["logout"])
    return anmeldestand()


# ------------------------------------------------------------ Anfrage

def _toml(wert):
    """Ein Wert fuer -c schluessel=wert: JSON ist fuer Zeichenketten und
    Listen von Zeichenketten gueltiges TOML."""
    return json.dumps(wert, ensure_ascii=False)


def _befehl(ablage, arbeit, mcp_args=None, werkzeuge=()):
    b = _aufruf() + ["exec", "--json", "--ephemeral", "--ignore-user-config", "--ignore-rules",
                     "--skip-git-repo-check", "-s", "read-only", "-C", arbeit,
                     "--output-schema", os.path.join(ablage, "schema.json"),
                     "-c", "approval_policy=" + _toml("never"),
                     "-c", "web_search=" + _toml("disabled"),
                     "-c", "project_doc_max_bytes=0",
                     "-c", "analytics.enabled=false",
                     # Ohne Angabe nahm Codex seine Vorgabe und lieferte je Folie
                     # gut 1 200 Token: starre Karten (DQL, 3. Dezember 2026)
                     "-c", "model_reasoning_effort=" + _toml(DENKSTUFE),
                     "-c", "model_instructions_file=" + _toml(os.path.join(ablage, "system.md"))]
    for f in AUS:
        b += ["--disable", f]
    if mcp_args is not None:
        pre = "mcp_servers." + MCP_NAME + "."
        b += ["-c", pre + "command=" + _toml(KA._python_fuer_mcp()),
              "-c", pre + "args=" + _toml(mcp_args),
              "-c", pre + "enabled_tools=" + _toml(sorted(werkzeuge)),
              "-c", pre + "default_tools_approval_mode=" + _toml("approve")]
    return b + ["-"]


def _mcp_args(ablage, projekt, obergrenze, ausnehmen=None, probieren=False):
    """Die Argumente fuer lesen_mcp.py; (args, Protokolldatei, Haltdatei)."""
    protokoll = os.path.join(ablage, "lesen.jsonl")
    halt = os.path.join(ablage, "halt")
    open(protokoll, "w").close()
    args = (["-B", os.path.join(os.path.dirname(os.path.abspath(__file__)), "lesen_mcp.py"),
             "--protokoll", protokoll, "--obergrenze", str(int(obergrenze or 0)), "--halt", halt]
            + (["--projekt", projekt] if projekt else [])
            + (["--probieren", ablage] if probieren else [])
            + [x for rel in (ausnehmen or []) for x in ("--ausnehmen", rel)])
    return args, protokoll, halt


def anfragen(system, nachricht, schema, projekt=None, ereignis=None, halt=None,
             obergrenze=None, ausnehmen=None, probieren=None):
    """Wie ki.anfragen(), dieselbe Rueckgabe, dieselben Fehlerklassen."""
    K._pruefen(system, nachricht, schema)
    if not programm():
        raise K.KiFehler(stand()["hinweis"])

    ablage = tempfile.mkdtemp(prefix="slidewright-codex-")
    arbeit = tempfile.mkdtemp(prefix="slidewright-codex-leer-")
    try:
        with open(os.path.join(ablage, "system.md"), "w", encoding="utf-8") as f:
            f.write(system)
        with open(os.path.join(ablage, "schema.json"), "w", encoding="utf-8") as f:
            json.dump(schema, f)
        werkzeuge = (LESE_WERKZEUGE if projekt else set()) | ({PROBIER_WERKZEUG} if probieren else set())
        mcp_args = protokoll = haltdatei = None
        if werkzeuge:
            mcp_args, protokoll, haltdatei = _mcp_args(ablage, projekt, obergrenze, ausnehmen,
                                                       probieren=bool(probieren))
        try:
            p = subprocess.Popen(
                _befehl(ablage, arbeit, mcp_args, werkzeuge), cwd=arbeit, env=_umgebung(),
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as e:
            raise K.KiFehler("Codex liess sich nicht starten (%s)." % type(e).__name__)

        uhr = threading.Timer(FRIST, KA._abbrechen, [p])
        uhr.start()
        fertig = threading.Event()
        gelesen = []
        mitleser = None
        if protokoll:
            mitleser = threading.Thread(target=KA._mitlesen, args=(protokoll, ereignis, gelesen, fertig),
                                        daemon=True)
            mitleser.start()
        if halt is not None:
            threading.Thread(target=KA._halt_weitergeben, args=(halt, haltdatei or os.path.join(ablage, "halt"),
                                                                p, fertig), daemon=True).start()
        if probieren:
            threading.Thread(target=KA._probieren_bedienen, args=(ablage, probieren, fertig),
                             daemon=True).start()
        fehler_text = []
        fehlerleser = threading.Thread(target=_fehler_lesen, args=(p, fehler_text), daemon=True)
        fehlerleser.start()
        try:
            try:
                p.stdin.write(nachricht.encode("utf-8"))
                p.stdin.close()
            except OSError:
                pass
            ergebnis = _lesen(p, werkzeuge)
        finally:
            fertig.set()
            uhr.cancel()
            if p.poll() is None:
                KA._abbrechen(p)
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass

        if mitleser:
            mitleser.join(5)
        fehlerleser.join(5)
        if halt is not None and halt.is_set():
            raise K.KiFehler("Angehalten.", "angehalten")
        if ergebnis["verstoss"]:
            raise K.KiFehler("Antwort verworfen: " + ergebnis["verstoss"])
        if os.listdir(arbeit):
            raise K.KiFehler("Antwort verworfen: Codex hat im Arbeitsordner etwas angelegt.")
        if ergebnis["fehler"] or ergebnis["text"] is None:
            rest = K._ohne_schluessel(" ".join(ergebnis["fehler"]) + "\n" +
                                      (fehler_text[0] if fehler_text else "")).strip()
            einordnung = codex_fehler(rest)
            if einordnung:
                raise einordnung
            if ergebnis["fehler"]:
                raise K.KiFehler("Codex meldet einen Fehler: " + K._ohne_schluessel(ergebnis["fehler"][-1])[:300])
            raise K.KiFehler("Codex hat keine Antwort geliefert" +
                             (": " + rest[-300:] if rest else " (nach %d s abgebrochen?)." % FRIST))
        try:
            antwort = json.loads(ergebnis["text"])
        except ValueError:
            raise K.KiFehler("Die Antwort war kein gueltiges JSON.")
        if not isinstance(antwort, dict):
            raise K.KiFehler("Die Antwort hat nicht die verabredete Form.")
        n = ergebnis["nutzung"] or {}
        return {
            "antwort": antwort,
            "nutzung": {
                "ein": n.get("input_tokens") or 0,
                "aus": (n.get("output_tokens") or 0),
                "cache_gelesen": n.get("cached_input_tokens") or 0,
                "cache_geschrieben": n.get("cache_write_input_tokens") or 0,
            },
            "modell": NAME + " (Abo)",
            "stop": None,
            "anfrage_id": None,
            "weg": "codex",
            "gelesen": gelesen,
        }
    finally:
        shutil.rmtree(ablage, ignore_errors=True)
        shutil.rmtree(arbeit, ignore_errors=True)


def _fehler_lesen(p, ziel):
    """stderr ganz lesen, nur das letzte Megabyte behalten."""
    rest = b""
    try:
        while True:
            stueck = p.stderr.read(65536)
            if not stueck:
                break
            rest = (rest + stueck)[-KA.FEHLER_MAX:]
    except (OSError, ValueError):
        pass
    ziel.append(rest.decode("utf-8", "replace"))


# Was Codex als „error“-Item meldet, ohne dass die Runde scheitert: dass der
# Code Mode ohne Host nicht geht, und Warnungen zu unbekannten Schaltern
_HINWEIS = re.compile(r"code mode|code-mode|unknown feature|feature .* (removed|deprecated)", re.I)


def _lesen(p, werkzeuge):
    """Liest den Strom. {text, nutzung, fehler: [...], verstoss}."""
    aus = {"text": None, "nutzung": None, "fehler": [], "verstoss": None}

    def verwerfen(grund):
        KA._abbrechen(p)
        aus["verstoss"] = grund[:240]
        return aus

    for roh in p.stdout:
        zeile = roh.decode("utf-8", "replace").strip()
        if not zeile:
            continue
        try:
            d = json.loads(zeile)
        except ValueError:
            continue
        if not isinstance(d, dict):
            continue
        art = d.get("type")
        if art in ("item.started", "item.updated", "item.completed"):
            item = d.get("item") if isinstance(d.get("item"), dict) else {}
            typ = item.get("type")
            if typ == "mcp_tool_call":
                if item.get("server") != MCP_NAME:
                    return verwerfen("Codex wollte den MCP-Server %s benutzen." % str(item.get("server"))[:60])
                if item.get("tool") not in werkzeuge:
                    return verwerfen("das Modell wollte das Werkzeug %s benutzen." % str(item.get("tool"))[:60])
            elif typ not in ITEMS_ERLAUBT:
                return verwerfen("Codex wollte etwas tun, das hier nicht erlaubt ist (%s)." % str(typ)[:60])
            elif typ == "agent_message" and art == "item.completed":
                aus["text"] = str(item.get("text") or "")
            elif typ == "error" and not _HINWEIS.search(str(item.get("message") or "")):
                aus["fehler"].append(str(item.get("message") or ""))
        elif art == "turn.completed":
            aus["nutzung"] = d.get("usage") if isinstance(d.get("usage"), dict) else None
        elif art == "turn.failed":
            fehler = d.get("error") if isinstance(d.get("error"), dict) else {}
            aus["fehler"].append(str(fehler.get("message") or "turn.failed"))
        elif art == "error":
            aus["fehler"].append(str(d.get("message") or "error"))
    return aus


# Saetze von Codex (codex-rs): „You've hit your usage limit …“, „stream
# disconnected before completion“, „unexpected status 401 Unauthorized“,
# „Your access token could not be refreshed …“
_LIMIT = re.compile(r"usage limit|hit your (usage )?limit|usage_limit_reached|quota", re.I)
_ANMELDUNG = re.compile(r"not logged in|log ?in again|codex login|\b401\b|unauthori[sz]ed|"
                        r"refresh token|token could not be refreshed|token (has )?expired|"
                        r"authentication", re.I)


def codex_fehler(text):
    """Ein Fehlertext von Codex als KiFehler mit Art - oder None."""
    text = K._ohne_schluessel(str(text or "")).strip()
    if not text:
        return None
    if _LIMIT.search(text):
        m = re.search(r"try again (?:at|in) ([^.\n]{1,40})", text, re.I)
        wann = m.group(1).strip() if m and re.match(r"^[\w :,+-]{1,40}$", m.group(1).strip()) else ""
        return K.KiFehler("Das Nutzungslimit des ChatGPT-Abos ist aufgebraucht" +
                          (" - wieder frei: " + wann if wann else "") +
                          ". Was fertig ist, bleibt; danach fortsetzen.", "limit")
    if _ANMELDUNG.search(text):
        return K.KiFehler("Codex ist nicht (mehr) angemeldet. Im Blatt „Verbindung zum Modell“ bei "
                          "Codex „Im Browser anmelden“ - danach noch einmal senden.", "anmeldung")
    if KA._DROSSEL.search(text):
        return K.KiFehler("Zu viele Anfragen gerade - kurz warten und noch einmal.", "drossel")
    if KA._UEBERLASTET.search(text) or re.search(r"server is overloaded|high demand", text, re.I):
        return K.KiFehler("Das Modell ist gerade ueberlastet oder gestoert. In einer Minute "
                          "noch einmal.", "ueberlastet")
    if KA._VERBINDUNG.search(text) or re.search(r"stream disconnected|error sending request", text, re.I):
        return K.KiFehler("Codex erreicht das Modell nicht. Ist der Rechner online?", "verbindung")
    return None
