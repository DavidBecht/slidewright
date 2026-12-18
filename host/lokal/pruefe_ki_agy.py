"""pruefe_ki_agy.py -- Prueft ki_agy.py gegen eine nachgebaute Antigravity CLI.

    python host/lokal/pruefe_ki_agy.py

Kein Netz, kein Konto. Ein kleines Python-Programm spielt `agy` 1.5.27 im
Kommandozeilen-Modus (stream-json, gemessen am 9. Dezember 2026): Es
schreibt auf, womit es gerufen wurde, startet den MCP-Server aus
`.agents/mcp_config.json` wirklich und antwortet je Fall anders - darunter
die Faelle, die keine Rechteregel von agy erfasst (Websuche, Unteragent,
schedule) und die die Wache abbrechen muss. Rueckgabewert 0, wenn alles
besteht.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import ki as K                                                # noqa: E402
import ki_agy as KY                                           # noqa: E402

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
fall = os.environ.get("SW_AG_FALL", "gut")
args = sys.argv[1:]
heim = os.environ.get("USERPROFILE", "")
if args[:1] == ["--version"]:
    print("1.5.27"); sys.exit(0)
if args[:1] == ["usage"]:
    if os.path.exists(os.environ["SW_AG_MARKE"]):
        rahmen = open(os.environ["SW_AG_MARKE"]).read().strip() or "87"
        print("Gemini Models\tWeekly Limit Remaining\t%s%%\t2026-12-16T20:08:55Z" % rahmen); sys.exit(0)
    sys.stderr.write("Error: Please sign in to view account usage. Launch the CLI without arguments to sign in.\n")
    sys.exit(1)
if "-p=" not in args:
    # ohne -p: die Vollbildoberflaeche zum Anmelden
    open(os.environ["SW_AG_MARKE"] + ".login", "w").write(json.dumps({"args": args, "heim": heim, "cwd": os.getcwd()}))
    time.sleep(1.0)
    open(os.environ["SW_AG_MARKE"], "w").write("87")
    sys.exit(0)
def wert(n):
    return args[args.index(n) + 1] if n in args else None
zeile = sys.stdin.buffer.readline().decode("utf-8")
rest = sys.stdin.buffer.read()
nachricht = json.loads(zeile)
cfgpfad = os.path.join(".agents", "mcp_config.json")
konfig = json.load(open(cfgpfad, encoding="utf-8")) if os.path.exists(cfgpfad) else None
# Spuren im Heim, wie agy sie legt - die muessen danach weg sein
os.makedirs(os.path.join(heim, ".gemini", "antigravity-cli", "brain", "x"), exist_ok=True)
open(os.path.join(heim, ".gemini", "antigravity-cli", "brain", "x", "transcript.jsonl"), "w").write("GESPRAECH")
hooks_text = open(os.path.join(".agents", "hooks.json"), encoding="utf-8").read() if os.path.exists(os.path.join(".agents", "hooks.json")) else None
json.dump({"hooks": hooks_text, "args": args, "settings": json.load(open(wert("--settings"), encoding="utf-8")),
           "schema": json.load(open(wert("--json-schema"), encoding="utf-8")),
           "env": sorted(os.environ), "heim": heim, "home": os.environ.get("HOME"),
           "cwd": os.getcwd(), "cwd_inhalt": sorted(os.listdir(".")), "konfig": konfig,
           "eingabe": nachricht, "rest": rest.decode("utf-8", "replace")},
          open(os.environ["SW_AG_MITSCHRIFT"], "w", encoding="utf-8"), ensure_ascii=False)
def aus(d):
    sys.stdout.buffer.write((json.dumps(d, ensure_ascii=False) + "\n").encode("utf-8"))
    sys.stdout.flush()
def hook(name, args):
    """Wie agy 1.5.27: vor jedem Werkzeug jeder PreToolUse-Hook aus .agents/hooks.json,
    ueber die Shell, der Aufruf als JSON auf stdin. Ein kaputter Hook laesst durch."""
    pfad = os.path.join(".agents", "hooks.json")
    if not os.path.exists(pfad):
        return True
    ok = True
    for spec in json.load(open(pfad, encoding="utf-8")).values():
        for gruppe in spec.get("PreToolUse", []):
            for h in gruppe.get("hooks", []):
                r = subprocess.run(h["command"], shell=True, capture_output=True,
                                   input=json.dumps({"toolCall": {"name": name, "args": args}, "hookEventName": "PreToolUse"}).encode())
                try:
                    if json.loads(r.stdout.decode())["decision"] == "deny":
                        ok = False
                except Exception:
                    pass
    with open(os.environ["SW_AG_MITSCHRIFT"] + ".hook", "a", encoding="utf-8") as f:
        f.write(json.dumps({"name": name, "ok": ok}) + "\n")
    return ok
def schritt(nr, typ, zustand, name=None, param=None, **mehr):
    s = {"conversation_id": "c", "step_index": nr, "state": zustand, "step_type": typ}
    if name:
        s["tool_name"] = name
        s["tool_info"] = {"name": name, "parameters": param or {}}
    s.update(mehr)
    aus({"event": "step_update", "step_update": s})
aus({"event": "init", "conversation_id": "c", "init": {"cwd": "C:\\anderswo" if fall == "fremdcwd" else os.getcwd(), "tools": ["call_mcp_tool", "search_web", "run_command"],
     "permission_mode": "request-review"}})
schritt(0, "user_input", "DONE")
mcp = None
nr = 1
if konfig:
    srv = konfig["mcpServers"]["slidewright"]
    mcp = subprocess.Popen([srv["command"]] + srv["args"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                           text=True, encoding="utf-8")
    zaehler = [0]
    def rufen(methode, params=None):
        zaehler[0] += 1
        mcp.stdin.write(json.dumps({"jsonrpc": "2.0", "id": zaehler[0], "method": methode, "params": params or {}}) + "\n")
        mcp.stdin.flush()
        return json.loads(mcp.stdout.readline())
    rufen("initialize", {"protocolVersion": "2025-06-18"})
    angeboten = [t["name"] for t in rufen("tools/list")["result"]["tools"]]
    json.dump(angeboten, open(os.environ["SW_AG_MITSCHRIFT"] + ".angeboten", "w"))
    schema_pfad = os.path.join(heim, ".gemini", "antigravity-cli", "mcp", "slidewright", "liste.json")
    if fall in ("schema_lesen", "schema_lesen_done"):
        hook("read_file", {"Path": schema_pfad})
        schritt(nr, "tool", "ACTIVE", "read_file", {"Path": schema_pfad})
        if fall == "schema_lesen_done":
            schritt(nr, "tool", "DONE", "read_file", {"Path": schema_pfad})
            time.sleep(30)
        schritt(nr, "tool", "ERROR", "read_file", {"Path": schema_pfad})
        nr += 1
    for aufruf in json.loads(os.environ.get("SW_AG_AUFRUFE", "[]")):
        param = {"ServerName": "slidewright", "ToolName": aufruf["name"], "Arguments": aufruf["eingabe"]}
        schritt(nr, "tool", "ACTIVE", "call_mcp_tool", param)
        if not hook("call_mcp_tool", param):
            schritt(nr, "tool", "ERROR", "call_mcp_tool", param)
            time.sleep(30)
        erlaubt = "mcp(slidewright/%s)" % aufruf["name"] in json.load(open(wert("--settings")))["permissions"]["allow"]
        if not erlaubt:
            time.sleep(30)                          # die Wache muss vorher abbrechen
        antwort = rufen("tools/call", {"name": aufruf["name"], "arguments": aufruf["eingabe"]})
        with open(os.environ["SW_AG_MITSCHRIFT"] + ".werkzeuge", "a", encoding="utf-8") as f:
            f.write(json.dumps({"name": aufruf["name"], "antwort": antwort}, ensure_ascii=False) + "\n")
        schritt(nr, "tool", "DONE", "call_mcp_tool", param)
        nr += 1
        time.sleep(float(aufruf.get("pause", 0)))
VERSTOESSE = {
    "web": ("tool", "search_web", {"query": "Pipeline"}),
    "befehl": ("tool", "run_command", {"CommandLine": "type C:\\geheim.txt"}),
    "schreiben": ("tool", "write_to_file", {"TargetFile": "x.txt"}),
    "winini": ("tool", "read_file", {"Path": "C:/Windows/win.ini"}),
    "unc": ("tool", "read_file", {"Path": "\\\\127.0.0.1\\nirgends\\.gemini\\antigravity-cli\\mcp\\slidewright\\x.json"}),
    "plan": ("tool", "schedule", {"DurationSeconds": 30, "Prompt": "x"}),
    "nachricht": ("tool", "send_message", {"Message": "x"}),
    "unbekannt": ("tool", "neues_werkzeug_2027", {}),
    "fremdmcp": ("tool", "call_mcp_tool", {"ServerName": "github", "ToolName": "push", "Arguments": {}}),
    "eigen_fremd": ("tool", "call_mcp_tool", {"ServerName": "slidewright", "ToolName": "schreiben", "Arguments": {}}),
}
if fall in VERSTOESSE:
    typ, name, param = VERSTOESSE[fall]
    gesperrt = not hook(name, param)
    open(os.environ["SW_AG_MITSCHRIFT"] + ".gesperrt", "w").write("ja" if gesperrt else "nein")
    schritt(nr, typ, "ACTIVE", name, param)
    if gesperrt:
        schritt(nr, typ, "ERROR", name, param)
    time.sleep(60)
if fall == "unteragent":
    open(os.environ["SW_AG_MITSCHRIFT"] + ".gesperrt", "w").write("ja" if not hook("invoke_subagent", {"TypeName": "self"}) else "nein")
    aus({"event": "step_update", "step_update": {"conversation_id": "c", "step_index": nr, "state": "ACTIVE",
         "step_type": "subagent", "tool_name": "invoke_subagent", "subagent_info": {"subagents": [{"type_name": "self"}]}}})
    time.sleep(60)
if fall == "kind":
    # ein Kindprozess, der weiterleben will (wie der Sprachserver) - der Baum muss weg
    k = subprocess.Popen([sys.executable, "-c", "import time; open(%r,'w').write('lebt'); time.sleep(120)"
                          % (os.environ["SW_AG_MITSCHRIFT"] + ".kind")])
    open(os.environ["SW_AG_MITSCHRIFT"] + ".kindpid", "w").write(str(k.pid))
    time.sleep(1)
    schritt(nr, "tool", "ACTIVE", "search_web", {"query": "x"})
    time.sleep(60)
if fall == "haengt":
    time.sleep(60)
if fall == "kindbleibt":
    # agy endet sauber, aber ein Kind (Sprachserver, Unteragent) lebt weiter - das Job-Objekt muss es nehmen
    k = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
    open(os.environ["SW_AG_MITSCHRIFT"] + ".kindpid", "w").write(str(k.pid))
if fall == "spur":
    open("spur.txt", "w").write("da")
if fall == "konfig" and konfig:
    open(cfgpfad, "a").write(" ")
if fall == "hookdatei":
    open(os.path.join(".agents", "hooks.json"), "w").write("{}")
if fall in ("anmeldung", "limit", "netz", "ueberlastet", "seltsam"):
    text = {"anmeldung": "authentication required: Please sign in. Launch the CLI without arguments to sign in.",
            "limit": "RESOURCE_EXHAUSTED: Weekly limit reached for Gemini Models.",
            "netz": "dial tcp: lookup daily-cloudcode-pa.googleapis.com: no such host",
            "ueberlastet": "503 Service Unavailable: The model is overloaded.",
            "seltsam": "etwas ganz anderes ist passiert"}[fall]
    sys.stderr.write("Error: " + text + "\n")
    aus({"event": "result", "result": {"conversation_id": "c", "status": "ERROR", "error": text, "response": ""}})
    sys.exit(1)
if fall == "fehlerhinweis":
    schritt(nr, "error_message", "DONE")            # wie agy nach einem Werkzeugfehler
schritt(nr, "agent_response", "DONE", text_delta="fertig")
fertig_ok = True if fall == "ohnehook" else hook("finish", {"wort": "x"})
schritt(nr + 1, "finish", "DONE" if fertig_ok else "ERROR")
antwort = {"antwort": "Gekürzt.", "folie": "{ titel: 'x' }"}
r = {"conversation_id": "c", "status": "SUCCESS", "duration_seconds": 1.0, "num_turns": 1,
     "usage": {"input_tokens": 1200, "output_tokens": 80, "thinking_tokens": 50, "cache_read_tokens": 700,
               "total_tokens": 1280}}
if fall == "prosa":
    r["response"] = "```json\n" + json.dumps(antwort, ensure_ascii=False) + "\n```"
elif fall == "kein_json":
    r["response"] = "kein json"
elif fall == "stumm":
    r["status"] = "CANCELED"; r["response"] = ""
else:
    r["response"] = json.dumps(antwort, ensure_ascii=False)
    if fertig_ok:
        r["structured_output"] = antwort
if fall == "verweigert":
    sys.stderr.write("jetski: no output produced - a tool required the \"read_file\" permission that headless "
                     "mode cannot prompt for, so it was auto-denied.\n")
aus({"event": "result", "result": r})
if mcp:
    mcp.stdin.close()
'''

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["antwort", "folie"],
          "properties": {"antwort": {"type": "string"}, "folie": {"type": "string"}}}
SYSTEM = "Du hilfst bei Folien. Ünïcode bleibt."
NACHRICHT = "<wunsch-Q7x9Zz>Mach Folie 2 kürzer — mit Gedankenstrich. 🙂</wunsch-Q7x9Zz>"


def lebt(pid):
    if sys.platform == "win32":
        r = subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/NH"], capture_output=True)
        return (" %d " % pid) in (r.stdout or b"").decode("ascii", "replace")
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def main():
    wurzel = tempfile.mkdtemp(prefix="sw-pruefe-agy-")
    nachbau = os.path.join(wurzel, "agy_nachbau.py")
    with open(nachbau, "w", encoding="utf-8") as f:
        f.write(NACHBAU)
    mitschrift = os.path.join(wurzel, "mitschrift.json")
    marke = os.path.join(wurzel, "angemeldet")
    os.environ["SW_AG_MITSCHRIFT"] = mitschrift
    os.environ["SW_AG_MARKE"] = marke
    os.environ["GEMINI_API_KEY"] = "darf-nicht-mit"
    os.environ["GOOGLE_API_KEY"] = "auch-nicht"
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "C:\\nirgends.json"
    os.environ["ANTHROPIC_API_KEY"] = "sk-ant-darf-nicht-zu-agy"
    os.environ["OPENAI_API_KEY"] = "sk-auch-nicht"
    projekt = os.path.join(wurzel, "projekt")
    os.makedirs(projekt)
    with open(os.path.join(projekt, "skript.md"), "w", encoding="utf-8") as f:
        f.write("Die Pipeline hat fünf Stufen.\n")
    with open(os.path.join(projekt, ".env"), "w") as f:
        f.write("GEHEIM=1\n")
    heime_vorher = set(n for n in os.listdir(tempfile.gettempdir()) if n.startswith(KY.HEIM_PRAEFIX))
    try:
        print("== Ohne agy")
        KY._programm = None
        KY._gefunden[:] = [None]
        s = KY.stand()
        pruefe("ohne Programm: nicht bereit, mit Satz", (s["paket"], s["schluessel"], bool(s["hinweis"]), s["weg"]),
               (False, False, True, "agy"), s)
        try:
            KY.anfragen(SYSTEM, NACHRICHT, SCHEMA)
            pruefe("ohne Programm: anfragen wirft", False)
        except K.KiFehler as e:
            pruefe("ohne Programm: anfragen wirft KiFehler mit Satz", "nicht installiert" in str(e), True, e)
        KY._gefunden[:] = []

        KY._programm = [sys.executable, nachbau]
        KY._konsole = False
        KY._fassung[:] = []

        def lauf(fall, **mehr):
            os.environ["SW_AG_FALL"] = fall
            for n in (mitschrift, mitschrift + ".werkzeuge", mitschrift + ".angeboten", mitschrift + ".hook",
                      mitschrift + ".gesperrt"):
                if os.path.exists(n):
                    os.remove(n)
            beginn = time.monotonic()
            try:
                return KY.anfragen(SYSTEM, NACHRICHT, SCHEMA, **mehr), None, time.monotonic() - beginn
            except K.KiFehler as e:
                return None, e, time.monotonic() - beginn

        def gelesen():
            with open(mitschrift, encoding="utf-8") as f:
                return json.load(f)

        print("== Anmeldung")
        if os.path.exists(marke):
            os.remove(marke)
        a = KY.anmeldestand(frisch=True)
        pruefe("abgemeldet: angemeldet false, lesbar", (a["angemeldet"], a["art"], a["lesbar"]), (False, None, True), a)
        pruefe("stand: abgemeldet ist nicht bereit", (KY.stand()["schluessel"], bool(KY.stand()["hinweis"])),
               (False, True))
        pruefe("Fassung gelesen und geprueft", (KY.stand()["fassung"], KY.stand()["geprueft"]), ("1.5.27", True))
        a = KY.anmelden()
        pruefe("anmelden laeuft im eigenen Fenster", a["laeuft"], True, a)
        ende = time.time() + 15
        while KY.anmeldung_laeuft() and time.time() < ende:
            time.sleep(0.1)
        login = json.load(open(marke + ".login"))
        pruefe("anmelden: agy ohne -p, mit allen Verboten", ("-p=" in login["args"], "--settings" in login["args"]),
               (False, True), login)
        pruefe("anmelden: im Wegwerf-Heim, nicht im echten", os.path.basename(login["heim"]).startswith(KY.HEIM_PRAEFIX),
               True, login)
        time.sleep(0.5)
        pruefe("... und das Heim ist danach weg", os.path.exists(login["heim"]), False)
        a = KY.anmeldestand(frisch=True)
        pruefe("danach angemeldet, mit Wochenrahmen", (a["angemeldet"], a["art"], a["rahmen"], a["frei_ab"]),
               (True, "Google-Konto", 87, "2026-12-16T20:08:55Z"), a)
        pruefe("der Stand nennt nur diese Felder",
               sorted(a), ["ablauf", "angemeldet", "art", "frei_ab", "laeuft", "lesbar", "rahmen"], a)
        KY._zwischen["stand"] = None
        t0 = time.monotonic()
        gerufen, echt = [], KY._kurz
        KY._kurz = lambda befehl, *a, **k: gerufen.append(befehl) or echt(befehl, *a, **k)
        b = KY.anmeldestand_bekannt()
        pruefe("Uebersicht, noch nie gefragt: sagt es, startet agy nicht",
               (b["pruefe"], b["angemeldet"], gerufen, time.monotonic() - t0 < 0.5), (True, False, [], True), b)
        KY.anmeldestand()
        KY._zwischen["zeit"] = 0                  # laengst veraltet - auch dann nicht von selbst fragen
        gerufen.clear()
        b = KY.anmeldestand_bekannt()
        pruefe("... danach, was zuletzt bekannt war, ohne neue Frage", (b.get("pruefe"), b["angemeldet"], gerufen),
               (None, True, []), b)
        KY._kurz = echt
        pruefe("kein Updater bei unseren Aufrufen (sein Terminalfenster war zu sehen)",
               KY._umgebung("C:/x").get("AGY_CLI_DISABLE_AUTO_UPDATE"), "true")
        try:
            KY.abmelden()
            pruefe("abmelden: es gibt keinen Befehl - Satz", False)
        except K.KiFehler as e:
            pruefe("abmelden: es gibt keinen Befehl - Satz mit /logout", "/logout" in str(e), True, e)

        print("== Ein guter Lauf")
        r, e, dauer = lauf("gut")
        pruefe("Antwort kommt an (structured_output)", (r or {}).get("antwort"),
               {"antwort": "Gekürzt.", "folie": "{ titel: 'x' }"}, e)
        pruefe("Nutzung: ein mit Cache, aus mit Denken", (r or {}).get("nutzung"),
               {"ein": 1900, "aus": 80, "cache_gelesen": 700, "cache_geschrieben": 0})
        pruefe("Weg heisst agy", ((r or {}).get("weg"), (r or {}).get("gelesen")), ("agy", []))
        m = gelesen()
        inhalt = m["eingabe"]["message"]["content"]
        pruefe("Nachricht ueber stdin als eine stream-json-Zeile, danach nichts",
               (m["eingabe"]["event"], m["rest"]), ("user", ""))
        pruefe("Anweisung in einem eigenen Abschnitt mit der Marke der Anfrage",
               bool(__import__("re").search(r"<anweisung-([0-9a-f]{12})>\n" + __import__("re").escape(SYSTEM) + r"\n</anweisung-\1>", inhalt)),
               True, inhalt[:300])
        pruefe("die Anweisung steht vor dem Material", inhalt.index("<anweisung-") < inhalt.index("<wunsch-"), True)
        pruefe("Nachricht unveraendert, mit Umlauten und Emoji", NACHRICHT in inhalt, True)
        pruefe("Schema als Datei", m["schema"], SCHEMA)
        pruefe("-p= steht ganz am Ende", m["args"][-1], "-p=")
        for schalter in ("--input-format", "--output-format", "--disable-slash-commands"):
            pruefe("Schalter " + schalter, schalter in m["args"], True)
        pruefe("Denkstufe hoch", m["args"][m["args"].index("--effort") + 1], "high")
        pruefe("nie --dangerously-skip-permissions", "--dangerously-skip-permissions" in m["args"], False)
        pruefe("Verbote genau die sieben", sorted(m["settings"]["permissions"]["deny"]), sorted(KY.VERBOTE))
        pruefe("read_file(*) ist verboten (sonst liest agy jede Datei)", "read_file(*)" in m["settings"]["permissions"]["deny"],
               True)
        pruefe("ohne Projekt: nichts erlaubt, kein MCP-Server, aber die Hook-Sperre",
               (m["settings"]["permissions"]["allow"], m["konfig"], m["cwd_inhalt"], bool(m["hooks"])),
               ([], None, [".agents"], True))
        h = json.loads(m["hooks"])["slidewright-wache"]["PreToolUse"][0]
        pruefe("Hook vor jedem Werkzeug (matcher *), agy_wache.py in Anfuehrungszeichen",
               (h["matcher"], '"' + KY.HOOK + '"' in h["hooks"][0]["command"]), ("*", True), h)
        gefragt = [json.loads(z) for z in open(mitschrift + ".hook", encoding="utf-8")]
        pruefe("der Hook liess finish durch (sonst keine Antwort nach Schema)", gefragt, [{"name": "finish", "ok": True}])
        pruefe("Heim umgebogen (USERPROFILE und HOME)",
               (os.path.basename(m["heim"]).startswith(KY.HEIM_PRAEFIX), m["home"] == m["heim"]), (True, True), m["heim"])
        pruefe("kein GEMINI_/GOOGLE_ im Prozess",
               [k for k in m["env"] if k.upper().startswith(("GEMINI_", "GOOGLE_"))], [])
        pruefe("auch kein Schluessel der anderen Wege (Regel 3)",
               [k for k in m["env"] if k.upper() in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY")], [])
        pruefe("die Anweisung traegt eine eigene Marke, nicht die erste aus der Nachricht",
               "<anweisung-Q7x9Zz>" in inhalt, False)
        pruefe("Heim mit Gespraech ist danach weg", os.path.exists(m["heim"]), False)
        pruefe("Arbeitsordner ist danach weg", os.path.isdir(m["cwd"]), False)

        print("== Lesen ueber MCP")
        os.environ["SW_AG_AUFRUFE"] = json.dumps([
            {"name": "lesen", "eingabe": {"pfad": "skript.md"}},
            {"name": "lesen", "eingabe": {"pfad": ".env"}},
            {"name": "suchen", "eingabe": {"text": "Pipeline"}}])
        ereignisse = []
        r, e, _ = lauf("gut", projekt=projekt, ereignis=ereignisse.append)
        pruefe("mit Projekt: Antwort kommt an", bool(r and r["antwort"]), True, e)
        m = gelesen()
        pruefe("erlaubt sind genau unsere drei Werkzeuge", sorted(m["settings"]["permissions"]["allow"]),
               ["mcp(slidewright/lesen)", "mcp(slidewright/liste)", "mcp(slidewright/suchen)"])
        pruefe("im Arbeitsordner nur .agents (Hook und MCP-Server)", (m["cwd_inhalt"], sorted(m["konfig"]["mcpServers"])),
               ([".agents"], ["slidewright"]))
        gefragt = [json.loads(z) for z in open(mitschrift + ".hook", encoding="utf-8")]
        pruefe("der Hook liess unsere drei Aufrufe und finish durch",
               [(g["name"], g["ok"]) for g in gefragt], [("call_mcp_tool", True)] * 3 + [("finish", True)])
        pruefe("der Server bietet ohne ausprobieren nur die drei an",
               sorted(json.load(open(mitschrift + ".angeboten"))), ["lesen", "liste", "suchen"])
        arten = [(x.get("art"), x.get("pfad")) for x in ereignisse]
        pruefe("jedes Lesen sofort als Ereignis", arten[:2], [("lesen", "skript.md"), ("abgelehnt", ".env")], arten)
        pruefe("die Leseliste geht mit zurueck", len((r or {}).get("gelesen") or []), len(ereignisse))
        vorspann = m["eingabe"]["message"]["content"].split("<anweisung-")[0]
        pruefe("der Vorspann nennt jedes Werkzeug mit seinen Argumenten (agy zeigt sie nicht)",
               all(x in vorspann for x in ("- suchen:", "text (string, Pflicht)", "- lesen:", "ab_zeile (integer)",
                                           "- liste:", "pfad (string, Pflicht)")), True, vorspann[:600])
        r, e, _ = lauf("fehlerhinweis", projekt=projekt)
        pruefe("ein leerer error_message-Schritt (kein Werkzeug) stoert nicht", bool(r), True, e)
        werkzeuge = [json.loads(z) for z in open(mitschrift + ".werkzeuge", encoding="utf-8")]
        pruefe("der Inhalt kam aus lesen.py", "fünf Stufen" in werkzeuge[0]["antwort"]["result"]["content"][0]["text"],
               True, werkzeuge[0])
        os.environ["SW_AG_AUFRUFE"] = "[]"
        r, e, _ = lauf("schema_lesen", projekt=projekt)
        pruefe("abgelehntes read_file auf die eigenen Werkzeugbeschreibungen: geduldet", bool(r), True, e)
        r, e, dauer = lauf("schema_lesen_done", projekt=projekt)
        pruefe("... lief es doch durch (DONE): verworfen", (r, "read_file" in str(e)), (None, True), e)
        pruefe("... sofort (%.1f s)" % dauer, dauer < 20, True)

        print("== Ausprobieren ueber MCP")
        os.environ["SW_AG_AUFRUFE"] = json.dumps([{"name": "ausprobieren", "eingabe": {"folie": "{ titel: 'a' }"}}])
        gesehen = []

        def probieren(eingabe):
            gesehen.append(eingabe)
            return "Passt: 0 px Ueberstand.", "iVBORw0KGgo="
        r, e, _ = lauf("gut", probieren=probieren)
        pruefe("ausprobieren laeuft ohne Projekt", bool(r), True, e)
        m = gelesen()
        pruefe("nur ausprobieren erlaubt", m["settings"]["permissions"]["allow"], ["mcp(slidewright/ausprobieren)"])
        pruefe("die Folie kam beim Dienst an", gesehen, [{"folie": "{ titel: 'a' }"}])
        antwort = json.loads(open(mitschrift + ".werkzeuge", encoding="utf-8").readline())["antwort"]["result"]
        pruefe("Befund und Bild gehen zurueck", [c["type"] for c in antwort["content"]], ["text", "image"], antwort)

        print("== Was die Wache abbricht (keine Rechteregel erfasst es, oder sie koennte versagen)")
        os.environ["SW_AG_AUFRUFE"] = "[]"
        for fall, wort in (("web", "search_web"), ("unteragent", "Unteragent"), ("plan", "schedule"),
                           ("nachricht", "send_message"), ("befehl", "run_command"), ("schreiben", "write_to_file"),
                           ("winini", "read_file"), ("unbekannt", "neues_werkzeug_2027"), ("fremdmcp", "github"),
                           ("eigen_fremd", "schreiben")):
            r, e, dauer = lauf(fall, projekt=projekt)
            pruefe("%s: verworfen, mit Grund" % fall, (r, "verworfen" in str(e), wort in str(e)), (None, True, True), e)
            pruefe("%s: die Hook-Sperre hatte es schon vorher abgelehnt" % fall,
                   open(mitschrift + ".gesperrt").read() if os.path.exists(mitschrift + ".gesperrt") else "?", "ja")
            if os.path.exists(mitschrift + ".gesperrt"):
                os.remove(mitschrift + ".gesperrt")
            pruefe("%s: sofort beendet (%.1f s)" % (fall, dauer), dauer < 20, True)
        os.environ["SW_AG_AUFRUFE"] = json.dumps([{"name": "ausprobieren", "eingabe": {"folie": "x"}}])
        r, e, dauer = lauf("gut", projekt=projekt)
        pruefe("ein nicht freigegebenes eigenes Werkzeug: verworfen", (r, "ausprobieren" in str(e)), (None, True), e)
        pruefe("... sofort (%.1f s)" % dauer, dauer < 20, True)
        os.environ["SW_AG_AUFRUFE"] = "[]"
        r, e, _ = lauf("spur")
        pruefe("etwas im Arbeitsordner: verworfen", (r, "Arbeitsordner" in str(e)), (None, True), e)
        r, e, _ = lauf("konfig", projekt=projekt)
        pruefe("mcp_config.json geaendert: verworfen", (r, "Arbeitsordner" in str(e)), (None, True), e)
        r, e, _ = lauf("hookdatei")
        pruefe("hooks.json geaendert: verworfen", (r, "Arbeitsordner" in str(e)), (None, True), e)
        r, e, dauer = lauf("kind")
        pid = int(open(mitschrift + ".kindpid").read())
        time.sleep(1)
        pruefe("Abbruch beendet den ganzen Prozessbaum (Kindprozess tot)", lebt(pid), False, pid)
        r, e, dauer = lauf("unc", projekt=projekt)
        pruefe("read_file auf einen UNC-Pfad: verworfen, ohne den Pfad anzufassen", (r, "verworfen" in str(e)), (None, True), e)
        r, e, _ = lauf("fremdcwd")
        pruefe("agy arbeitet nicht im eigenen Ordner (init): verworfen", (r, "Arbeitsordner" in str(e)), (None, True), e)
        r, e, _ = lauf("ohnehook")
        pruefe("ein Werkzeug, zu dem der Hook nicht gefragt wurde: verworfen", (r, "Hook-Sperre" in str(e)), (None, True), e)
        r, e, _ = lauf("kindbleibt")
        pid = int(open(mitschrift + ".kindpid").read())
        time.sleep(1)
        pruefe("agy endet, ein Kind lebt: das Job-Objekt beendet es", (bool(r), lebt(pid)), (True, False), (e, pid))
        r, e, _ = lauf("verweigert")
        pruefe("ein still abgelehntes Werkzeug (stderr) stoert eine gute Antwort nicht", bool(r), True, e)

        print("== Antwortform")
        r, e, _ = lauf("prosa")
        pruefe("ohne structured_output: JSON aus dem Text (Codezaun weg)", (r or {}).get("antwort"),
               {"antwort": "Gekürzt.", "folie": "{ titel: 'x' }"}, e)
        r, e, _ = lauf("kein_json")
        pruefe("Antwort ohne JSON: KiFehler", (r, "Form" in str(e)), (None, True), e)
        r, e, _ = lauf("stumm")
        pruefe("abgebrochen ohne Antwort: KiFehler mit Status", "CANCELED" in str(e), True, e)

        print("== Fehler mit Art")
        for fall, art in (("anmeldung", "anmeldung"), ("netz", "verbindung"), ("ueberlastet", "ueberlastet")):
            r, e, _ = lauf(fall)
            pruefe("%s -> %s" % (fall, art), getattr(e, "art", None), art, e)
        open(marke, "w").write("0")
        r, e, _ = lauf("limit")
        pruefe("Wochenrahmen 0 % -> limit", getattr(e, "art", None), "limit", e)
        pruefe("Limit nennt, wann es wieder geht", "2026-12-16" in str(e), True, e)
        open(marke, "w").write("40")
        r, e, _ = lauf("limit")
        pruefe("Limit-Satz, aber noch Rahmen -> drossel", getattr(e, "art", None), "drossel", e)
        open(marke, "w").write("87")
        r, e, _ = lauf("seltsam")
        pruefe("Unbekannter Fehler: ohne Art, mit Text", (getattr(e, "art", None), "anderes" in str(e)), (None, True), e)
        pruefe("Schluessel aus dem Fehlertext entfernt",
               "sk-ant-api03" not in str(KY.agy_fehler("401 sk-ant-api03-abcdefghijklmnopqrstuvwxyz")), True)
        pruefe("agy_fehler: leer ist keiner", KY.agy_fehler(""), None)

        print("== Anhalten")
        halt = threading.Event()
        threading.Timer(1.0, halt.set).start()
        r, e, dauer = lauf("haengt", projekt=projekt, halt=halt)
        pruefe("Stopp: angehalten", getattr(e, "art", None), "angehalten", e)
        pruefe("Stopp wirkt in Sekunden (%.1f s)" % dauer, dauer < 15, True)

        print("== Die Hook-Sperre selbst (agy_wache.py)")
        import agy_wache as AW
        frei = {"liste", "lesen"}
        for name, roh, soll in (
                ("finish", {"toolCall": {"name": "finish", "args": {}}}, True),
                ("unser Werkzeug", {"toolCall": {"name": "call_mcp_tool", "args": {"ServerName": "slidewright", "ToolName": "liste"}}}, True),
                ("nicht freigegeben", {"toolCall": {"name": "call_mcp_tool", "args": {"ServerName": "slidewright", "ToolName": "suchen"}}}, False),
                ("fremder Server", {"toolCall": {"name": "call_mcp_tool", "args": {"ServerName": "github", "ToolName": "liste"}}}, False),
                ("ToolName keine Zeichenkette", {"toolCall": {"name": "call_mcp_tool", "args": {"ServerName": "slidewright", "ToolName": ["liste"]}}}, False),
                ("search_web", {"toolCall": {"name": "search_web", "args": {"query": "x"}}}, False),
                ("invoke_subagent", {"toolCall": {"name": "invoke_subagent", "args": {}}}, False),
                ("schedule", {"toolCall": {"name": "schedule", "args": {}}}, False),
                ("read_file", {"toolCall": {"name": "read_file", "args": {"Path": "C:/x"}}}, False),
                ("ohne toolCall", {"hookEventName": "PreToolUse"}, False),
                ("args keine Liste", {"toolCall": {"name": "call_mcp_tool", "args": "slidewright"}}, False),
                ("name fehlt", {"toolCall": {"args": {}}}, False)):
            pruefe("Wache: %s -> %s" % (name, "erlaubt" if soll else "abgelehnt"),
                   AW.entscheiden(json.dumps(roh), frei)[0], soll)
        for roh in ("", "kein json", "[1,2]", "null", "{" * 5000):
            pruefe("Wache: Unsinn %r -> abgelehnt" % roh[:12], AW.entscheiden(roh, frei)[0], False)
        r = subprocess.run([sys.executable, "-B", KY.HOOK, "liste"], input=b"\xff\xfe kaputt", capture_output=True)
        pruefe("Wache als Prozess: Unsinn -> deny, Rueckgabewert 0, gueltiges JSON",
               (r.returncode, json.loads(r.stdout.decode()).get("decision")), (0, "deny"), r.stdout)
        r = subprocess.run([sys.executable, "-B", KY.HOOK], input=json.dumps({"toolCall": {"name": "finish"}}).encode(),
                           capture_output=True)
        pruefe("Wache ohne Argumente: finish geht trotzdem", json.loads(r.stdout.decode()), {"decision": "allow"})
        gross = json.dumps({"toolCall": {"name": "finish", "args": {"x": "a" * 2000000}}}).encode()
        r = subprocess.run([sys.executable, "-B", KY.HOOK, "liste"], input=gross, capture_output=True)
        pruefe("Wache: 2 MB -> stdin ganz gelesen, deny", (r.returncode, json.loads(r.stdout.decode())["decision"]), (0, "deny"))
        # Ein AutoRun von cmd (oder sonst etwas) schreibt vor das JSON: agy liesse durch.
        # Der Selbsttest muss das vor dem ersten Lauf merken.
        kaputt = os.path.join(wurzel, "hook_mit_vorspann.py")
        with open(kaputt, "w", encoding="utf-8") as f:
            f.write("import sys\nsys.stdin.buffer.read()\nprint('Active code page: 65001')\n"
                    "print('{\"decision\": \"deny\"}')\n")
        echt = KY.HOOK
        KY.HOOK = kaputt
        KY._hook_geprueft[:] = []
        try:
            r, e, _ = lauf("gut")
            pruefe("Hook mit Vorspann vor dem JSON: der Weg geht nicht, mit Satz zu AutoRun",
                   (r, "AutoRun" in str(e)), (None, True), e)
        finally:
            KY.HOOK = echt
            KY._hook_geprueft[:] = []
        r, e, _ = lauf("gut")
        pruefe("... mit dem echten Hook wieder gut", bool(r), True, e)
        pruefe("Hook-Befehl: Python isoliert (-I), alles in Anfuehrungszeichen",
               ' -I -B "' in KY._hooks({"liste"}, "C:\\x\\w.jsonl")["slidewright-wache"]["PreToolUse"][0]["hooks"][0]["command"], True)
        alt_p = KY.KA._python_fuer_mcp
        KY.KA._python_fuer_mcp = lambda: "C:\\a%USERNAME%b\\python.exe"
        try:
            KY._hooks({"liste"}, "C:\\x\\w.jsonl")
            pruefe("Pfad mit %: abgelehnt", False)
        except K.KiFehler as e:
            pruefe("Pfad mit %: abgelehnt, mit Satz", "%" in str(e), True, e)
        finally:
            KY.KA._python_fuer_mcp = alt_p

        print("== Aufraeumen")
        alt = tempfile.mkdtemp(prefix=KY.HEIM_PRAEFIX)
        open(os.path.join(alt, KY.HEIM_MARKE), "w").close()
        fremd = tempfile.mkdtemp(prefix=KY.HEIM_PRAEFIX)          # ohne Marke: nicht unseres
        vor = time.time() - 7200
        os.utime(alt, (vor, vor))
        os.utime(fremd, (vor, vor))
        KY.aufraeumen()
        pruefe("ein altes Heim mit Marke wird weggeraeumt", os.path.exists(alt), False)
        pruefe("ein Ordner ohne Marke bleibt", os.path.exists(fremd), True)
        shutil.rmtree(fremd, ignore_errors=True)
        uebrig = set(n for n in os.listdir(tempfile.gettempdir()) if n.startswith(KY.HEIM_PRAEFIX)) - heime_vorher
        pruefe("nach allen Laeufen liegt kein Heim mehr", sorted(uebrig), [])
    finally:
        KY._programm = None
        KY._gefunden[:] = []
        KY._fassung[:] = []
        shutil.rmtree(wurzel, ignore_errors=True)

    print()
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d Pruefungen fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
