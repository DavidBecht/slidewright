"""pruefe_ki_codex.py -- Prueft ki_codex.py gegen ein nachgebautes Codex.

    python host/lokal/pruefe_ki_codex.py

Kein Netz, kein Abo. Ein kleines Python-Programm spielt `codex exec --json`:
Es schreibt auf, womit es gerufen wurde, startet den MCP-Server aus den
-c-Schaltern wirklich und antwortet je Fall anders - darunter die Faelle, in
denen Codex doch einen Befehl ausfuehrte, eine Datei aenderte oder einen
fremden MCP-Server rief (Regel 6 und 7). Rueckgabewert 0, wenn alles besteht.
"""

import json
import os
import shutil
import sys
import tempfile
import threading
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import ki as K                                                # noqa: E402
import ki_codex as KC                                         # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

fehler = 0


def pruefe(name, ist, soll=True, zusatz=""):
    global fehler
    if ist == soll:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s  -> ist %r, soll %r %s" % (name, ist, soll, str(zusatz)[:300]))


NACHBAU = r'''
import json, os, subprocess, sys, time
fall = os.environ.get("SW_CX_FALL", "gut")
args = sys.argv[1:]
if args[:1] == ["login"]:
    marke = os.environ["SW_CX_MARKE"]
    if args[1:2] == ["status"]:
        if os.path.exists(marke):
            sys.stderr.write("Logged in using ChatGPT\n"); sys.exit(0)
        sys.stderr.write("Not logged in\n"); sys.exit(1)
    open(marke + ".login", "w").write(" ".join(args))
    time.sleep(1.0)
    open(marke, "w").write("ja")
    sys.exit(0)
if args[:1] == ["logout"]:
    marke = os.environ["SW_CX_MARKE"]
    if os.path.exists(marke):
        os.remove(marke)
    sys.exit(0)
eingabe = sys.stdin.buffer.read().decode("utf-8")
konfig, aus_ = {}, []
i = 0
while i < len(args):
    if args[i] == "-c":
        k, _, v = args[i + 1].partition("=")
        try:
            konfig[k] = json.loads(v)
        except ValueError:
            konfig[k] = v
        i += 2
    elif args[i] == "--disable":
        aus_.append(args[i + 1]); i += 2
    else:
        i += 1
def wert(n):
    return args[args.index(n) + 1] if n in args else None
system = open(konfig["model_instructions_file"], encoding="utf-8").read()
schema = json.load(open(wert("--output-schema"), encoding="utf-8"))
json.dump({"args": args, "konfig": konfig, "aus": aus_, "cwd": os.getcwd(), "cwd_inhalt": os.listdir("."),
           "env": sorted(os.environ), "stdin": eingabe, "system": system, "schema": schema},
          open(os.environ["SW_CX_MITSCHRIFT"], "w", encoding="utf-8"), ensure_ascii=False)
def aus(d):
    sys.stdout.buffer.write((json.dumps(d, ensure_ascii=False) + "\n").encode("utf-8"))
    sys.stdout.flush()
aus({"type": "thread.started", "thread_id": "x"})
aus({"type": "item.completed", "item": {"id": "item_0", "type": "error",
     "message": "Code Mode is unavailable because code-mode host is disabled."}})
aus({"type": "turn.started"})
mcp = None
if "mcp_servers.slidewright.command" in konfig:
    mcp = subprocess.Popen([konfig["mcp_servers.slidewright.command"]] + konfig["mcp_servers.slidewright.args"],
                           stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
    nr = [0]
    def rufen(methode, params=None):
        nr[0] += 1
        mcp.stdin.write(json.dumps({"jsonrpc": "2.0", "id": nr[0], "method": methode, "params": params or {}}) + "\n")
        mcp.stdin.flush()
        return json.loads(mcp.stdout.readline())
    rufen("initialize", {"protocolVersion": "2025-06-18"})
    erlaubt = set(konfig.get("mcp_servers.slidewright.enabled_tools") or [])
    angeboten = [t["name"] for t in rufen("tools/list")["result"]["tools"]]
    with open(os.environ["SW_CX_MITSCHRIFT"] + ".angeboten", "w") as f:
        json.dump(angeboten, f)
    for n, aufruf in enumerate(json.loads(os.environ.get("SW_CX_AUFRUFE", "[]"))):
        item = {"id": "m%d" % n, "type": "mcp_tool_call", "server": "slidewright", "tool": aufruf["name"],
                "arguments": aufruf["eingabe"], "result": None, "error": None, "status": "in_progress"}
        aus({"type": "item.started", "item": item})
        if aufruf["name"] not in erlaubt:
            time.sleep(30)                  # die Wache muss hier abbrechen
        antwort = rufen("tools/call", {"name": aufruf["name"], "arguments": aufruf["eingabe"]})
        with open(os.environ["SW_CX_MITSCHRIFT"] + ".werkzeuge", "a", encoding="utf-8") as f:
            f.write(json.dumps({"name": aufruf["name"], "antwort": antwort}, ensure_ascii=False) + "\n")
        item.update(status="completed", result={"content": antwort["result"]["content"][:1]})
        aus({"type": "item.completed", "item": item})
        time.sleep(float(aufruf.get("pause", 0)))
VERSTOESSE = {
    "befehl": {"type": "command_execution", "command": "type C:\\geheim.txt", "status": "in_progress"},
    "datei": {"type": "file_change", "changes": [{"path": "x", "kind": "add"}], "status": "in_progress"},
    "web": {"type": "web_search", "query": "x"},
    "agent": {"type": "collab_tool_call", "tool": "spawn_agent"},
    "fremdmcp": {"type": "mcp_tool_call", "server": "node_repl", "tool": "js", "arguments": {}},
}
if fall in VERSTOESSE:
    aus({"type": "item.started", "item": dict(VERSTOESSE[fall], id="v")})
    time.sleep(60)
if fall == "haengt":
    time.sleep(60)
if fall == "spur":
    open("spur.txt", "w").write("da")
aus({"type": "item.completed", "item": {"id": "r", "type": "reasoning", "text": "denke"}})
FEHLER = {
    "limit": "You've hit your usage limit. Upgrade to Pro or try again at 3:05 PM.",
    "abgelaufen": "unexpected status 401 Unauthorized: Your access token could not be refreshed. Please log in again.",
    "netz": "stream disconnected before completion: error sending request for url",
    "ueberlastet": "unexpected status 503 Service Unavailable",
    "seltsam": "etwas ganz anderes ist passiert",
}
if fall in FEHLER:
    aus({"type": "turn.failed", "error": {"message": FEHLER[fall]}})
    sys.exit(1)
if fall == "nur_stderr":
    sys.stderr.write("Error: Not logged in. Run `codex login`.\n")
    sys.exit(1)
text = "kein json" if fall == "kein_json" else json.dumps({"antwort": "Gekürzt.", "folie": "{ titel: 'x' }"},
                                                          ensure_ascii=False)
if fall != "stumm":
    aus({"type": "item.completed", "item": {"id": "a", "type": "agent_message", "text": text}})
aus({"type": "turn.completed", "usage": {"input_tokens": 1200, "cached_input_tokens": 700,
     "cache_write_input_tokens": 0, "output_tokens": 80, "reasoning_output_tokens": 20}})
if mcp:
    mcp.stdin.close()
'''

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["antwort", "folie"],
          "properties": {"antwort": {"type": "string"}, "folie": {"type": "string"}}}
SYSTEM = "Du hilfst bei Folien. Ünïcode bleibt."
NACHRICHT = "Mach Folie 2 kürzer — mit Gedankenstrich."


def main():
    wurzel = tempfile.mkdtemp(prefix="sw-pruefe-codex-")
    nachbau = os.path.join(wurzel, "codex_nachbau.py")
    with open(nachbau, "w", encoding="utf-8") as f:
        f.write(NACHBAU)
    mitschrift = os.path.join(wurzel, "mitschrift.json")
    marke = os.path.join(wurzel, "angemeldet")
    os.environ["SW_CX_MITSCHRIFT"] = mitschrift
    os.environ["SW_CX_MARKE"] = marke
    os.environ["OPENAI_API_KEY"] = "sk-darf-nicht-mit"
    os.environ["CODEX_API_KEY"] = "sk-auch-nicht"
    projekt = os.path.join(wurzel, "projekt")
    os.makedirs(projekt)
    with open(os.path.join(projekt, "skript.md"), "w", encoding="utf-8") as f:
        f.write("Die Pipeline hat fünf Stufen.\n")
    with open(os.path.join(projekt, ".env"), "w") as f:
        f.write("GEHEIM=1\n")
    try:
        print("== Ohne Codex")
        KC._programm = None
        KC._gefunden[:] = [None]
        s = KC.stand()
        pruefe("ohne Programm: nicht bereit, mit Satz", (s["paket"], s["schluessel"], bool(s["hinweis"]), s["weg"]),
               (False, False, True, "codex"), s)
        try:
            KC.anfragen(SYSTEM, NACHRICHT, SCHEMA)
            pruefe("ohne Programm: anfragen wirft", False)
        except K.KiFehler as e:
            pruefe("ohne Programm: anfragen wirft KiFehler mit Satz", "nicht installiert" in str(e), True, e)
        KC._gefunden[:] = []

        KC._programm = [sys.executable, nachbau]

        def lauf(fall, **mehr):
            os.environ["SW_CX_FALL"] = fall
            for n in (mitschrift, mitschrift + ".werkzeuge", mitschrift + ".angeboten"):
                if os.path.exists(n):
                    os.remove(n)
            beginn = time.monotonic()
            try:
                return KC.anfragen(SYSTEM, NACHRICHT, SCHEMA, **mehr), None, time.monotonic() - beginn
            except K.KiFehler as e:
                return None, e, time.monotonic() - beginn

        def gelesen():
            with open(mitschrift, encoding="utf-8") as f:
                return json.load(f)

        print("== Anmeldung")
        if os.path.exists(marke):
            os.remove(marke)
        a = KC.anmeldestand()
        pruefe("abgemeldet: angemeldet false, lesbar", (a["angemeldet"], a["art"], a["lesbar"]), (False, None, True), a)
        pruefe("stand: abgemeldet ist nicht bereit", (KC.stand()["schluessel"], bool(KC.stand()["hinweis"])),
               (False, True))
        a = KC.anmelden()
        pruefe("anmelden laeuft im Hintergrund", a["laeuft"], True, a)
        ende = time.time() + 10
        while KC.anmeldung_laeuft() and time.time() < ende:
            time.sleep(0.1)
        a = KC.anmeldestand()
        pruefe("danach angemeldet ueber ChatGPT", (a["angemeldet"], a["art"], a["laeuft"]), (True, "ChatGPT", False), a)
        pruefe("anmelden ruft `codex login`", open(marke + ".login").read().strip(), "login")
        pruefe("der Stand nennt nichts ausser den vier Feldern",
               sorted(a), ["ablauf", "angemeldet", "art", "laeuft", "lesbar"], a)
        a = KC.abmelden()
        pruefe("abmelden meldet ab", a["angemeldet"], False, a)
        open(marke, "w").write("ja")

        print("== Ein guter Lauf")
        r, e, dauer = lauf("gut")
        pruefe("Antwort kommt an", (r or {}).get("antwort"), {"antwort": "Gekürzt.", "folie": "{ titel: 'x' }"}, e)
        pruefe("Nutzung uebertragen", (r or {}).get("nutzung"),
               {"ein": 1200, "aus": 80, "cache_gelesen": 700, "cache_geschrieben": 0})
        pruefe("Weg heisst codex", ((r or {}).get("weg"), (r or {}).get("gelesen")), ("codex", []))
        m = gelesen()
        pruefe("Nachricht ueber stdin, mit Umlauten und Strich", m["stdin"], NACHRICHT)
        pruefe("System als eigene Anweisungen (model_instructions_file)", m["system"], SYSTEM)
        pruefe("Schema als Datei", m["schema"], SCHEMA)
        for schalter in ("exec", "--json", "--ephemeral", "--ignore-user-config", "--ignore-rules",
                         "--skip-git-repo-check"):
            pruefe("Schalter " + schalter, schalter in m["args"], True)
        pruefe("Sandbox read-only", m["args"][m["args"].index("-s") + 1], "read-only")
        pruefe("Freigaben nie, keine Websuche, kein AGENTS.md",
               (m["konfig"].get("approval_policy"), m["konfig"].get("web_search"),
                m["konfig"].get("project_doc_max_bytes")), ("never", "disabled", 0))
        pruefe("Denkstufe hoch", m["konfig"].get("model_reasoning_effort"), "high")
        pruefe("alle Faehigkeiten aus der Liste abgeschaltet", sorted(m["aus"]), sorted(KC.AUS))
        pruefe("Shell und unified_exec sind dabei", {"shell_tool", "unified_exec"} <= set(m["aus"]), True)
        pruefe("ohne Projekt: kein MCP-Server",
               [k for k in m["konfig"] if k.startswith("mcp_servers")], [])
        pruefe("Arbeitsordner leer und nicht das Projekt", (m["cwd_inhalt"], m["cwd"] != projekt), ([], True))
        pruefe("-C zeigt auf den Arbeitsordner",
               os.path.normcase(m["args"][m["args"].index("-C") + 1]) == os.path.normcase(m["cwd"]), True)
        pruefe("kein OPENAI_API_KEY und CODEX_API_KEY im Prozess",
               [k for k in m["env"] if k in ("OPENAI_API_KEY", "CODEX_API_KEY")], [])
        pruefe("Ablage und Arbeitsordner sind danach weg", os.path.isdir(m["cwd"]), False)
        pruefe("Telemetrie von Claude-Code-Seite aus wie beim Abo-Weg", "DISABLE_TELEMETRY" in m["env"], True)

        print("== Lesen ueber MCP")
        os.environ["SW_CX_AUFRUFE"] = json.dumps([
            {"name": "lesen", "eingabe": {"pfad": "skript.md"}},
            {"name": "lesen", "eingabe": {"pfad": ".env"}},
            {"name": "suchen", "eingabe": {"text": "Pipeline"}}])
        ereignisse = []
        r, e, _ = lauf("gut", projekt=projekt, ereignis=ereignisse.append)
        pruefe("mit Projekt: Antwort kommt an", bool(r and r["antwort"]), True, e)
        m = gelesen()
        pre = "mcp_servers.slidewright."
        pruefe("nur unsere drei Werkzeuge freigegeben", m["konfig"].get(pre + "enabled_tools"),
               ["lesen", "liste", "suchen"])
        pruefe("ohne Rueckfrage (approve)", m["konfig"].get(pre + "default_tools_approval_mode"), "approve")
        pruefe("der Server bietet ohne ausprobieren nur die drei an",
               sorted(json.load(open(mitschrift + ".angeboten"))), ["lesen", "liste", "suchen"])
        arten = [(x.get("art"), x.get("pfad")) for x in ereignisse]
        pruefe("jedes Lesen sofort als Ereignis", arten[:2], [("lesen", "skript.md"), ("abgelehnt", ".env")], arten)
        pruefe(".env bleibt gesperrt", any(x.get("grund") == "gesperrt" for x in ereignisse), True, ereignisse)
        pruefe("die Leseliste geht mit zurueck", len((r or {}).get("gelesen") or []), len(ereignisse))
        werkzeuge = [json.loads(z) for z in open(mitschrift + ".werkzeuge", encoding="utf-8")]
        pruefe("der Inhalt kam aus lesen.py", "fünf Stufen" in werkzeuge[0]["antwort"]["result"]["content"][0]["text"],
               True, werkzeuge[0])

        print("== Ausprobieren ueber MCP")
        os.environ["SW_CX_AUFRUFE"] = json.dumps([{"name": "ausprobieren", "eingabe": {"folie": "{ titel: 'a' }"}}])
        gesehen = []

        def probieren(eingabe):
            gesehen.append(eingabe)
            return "Passt: 0 px Ueberstand.", "iVBORw0KGgo="
        r, e, _ = lauf("gut", probieren=probieren)
        pruefe("ausprobieren laeuft ohne Projekt", bool(r), True, e)
        m = gelesen()
        pruefe("nur ausprobieren freigegeben", m["konfig"].get(pre + "enabled_tools"), ["ausprobieren"])
        pruefe("die Folie kam beim Dienst an", gesehen, [{"folie": "{ titel: 'a' }"}])
        antwort = json.loads(open(mitschrift + ".werkzeuge", encoding="utf-8").readline())["antwort"]["result"]
        pruefe("Befund und Bild gehen zurueck",
               [c["type"] for c in antwort["content"]], ["text", "image"], antwort)

        print("== Was abgebrochen wird")
        os.environ["SW_CX_AUFRUFE"] = "[]"
        for fall, wort in (("befehl", "command_execution"), ("datei", "file_change"), ("web", "web_search"),
                           ("agent", "collab_tool_call"), ("fremdmcp", "node_repl")):
            r, e, dauer = lauf(fall, projekt=projekt)
            pruefe("%s: verworfen, mit Grund" % fall, (r, "verworfen" in str(e), wort in str(e)), (None, True, True), e)
            pruefe("%s: sofort beendet (%.1f s)" % (fall, dauer), dauer < 20, True)
        os.environ["SW_CX_AUFRUFE"] = json.dumps([{"name": "ausprobieren", "eingabe": {"folie": "x"}}])
        r, e, dauer = lauf("gut", projekt=projekt)
        pruefe("ein nicht freigegebenes eigenes Werkzeug: verworfen", (r, "ausprobieren" in str(e)), (None, True), e)
        pruefe("... sofort (%.1f s)" % dauer, dauer < 20, True)
        os.environ["SW_CX_AUFRUFE"] = "[]"
        r, e, _ = lauf("spur")
        pruefe("etwas im Arbeitsordner: verworfen", (r, "Arbeitsordner" in str(e)), (None, True), e)

        print("== Fehler mit Art")
        for fall, art in (("limit", "limit"), ("abgelaufen", "anmeldung"), ("netz", "verbindung"),
                          ("ueberlastet", "ueberlastet"), ("nur_stderr", "anmeldung")):
            r, e, _ = lauf(fall)
            pruefe("%s -> %s" % (fall, art), getattr(e, "art", None), art, e)
        r, e, _ = lauf("limit")
        pruefe("Limit nennt, wann es wieder geht", "3:05 PM" in str(e), True, e)
        r, e, _ = lauf("seltsam")
        pruefe("Unbekannter Fehler: ohne Art, mit Text", (getattr(e, "art", None), "anderes" in str(e)),
               (None, True), e)
        r, e, _ = lauf("kein_json")
        pruefe("Antwort ohne JSON: KiFehler", "JSON" in str(e), True, e)
        r, e, _ = lauf("stumm")
        pruefe("ohne Antwort: KiFehler", "keine Antwort" in str(e), True, e)
        pruefe("der Code-Mode-Hinweis ist kein Fehler", lauf("gut")[1], None)
        pruefe("Schluessel aus dem Fehlertext entfernt",
               "sk-ant-api03" not in str(KC.codex_fehler("401 Unauthorized sk-ant-api03-abcdefghijklmnopqrstuvwxyz")), True)
        pruefe("codex_fehler: leer ist keiner", KC.codex_fehler(""), None)

        print("== Anhalten")
        halt = threading.Event()
        threading.Timer(1.0, halt.set).start()
        r, e, dauer = lauf("haengt", projekt=projekt, halt=halt)
        pruefe("Stopp: angehalten", getattr(e, "art", None), "angehalten", e)
        pruefe("Stopp wirkt in Sekunden (%.1f s)" % dauer, dauer < 15, True)
    finally:
        KC._programm = None
        KC._gefunden[:] = []
        shutil.rmtree(wurzel, ignore_errors=True)

    print()
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d Pruefungen fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
