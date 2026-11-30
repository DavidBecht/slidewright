"""pruefe_ki_abo.py -- Prueft ki_abo.py gegen ein nachgebautes Claude Code.

    python host/lokal/pruefe_ki_abo.py

Kein Netz, kein Abo. Ein kleines Python-Programm spielt `claude -p`: Es
schreibt auf, womit es gerufen wurde, und antwortet je Fall anders -
darunter die Faelle, in denen Claude Code doch ein Werkzeug haette und
damit einen zweiten Schreibweg (Regel 7). Rueckgabewert 0, wenn alles
besteht.
"""

import json
import os
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import ki as K                                                # noqa: E402
import ki_abo as KA                                           # noqa: E402

fehler = 0


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s  -> %s" % (name, str(zusatz)[:300]))


NACHBAU = r'''
import json, os, sys, time
fall = os.environ.get("SW_ABO_FALL", "gut")
args = sys.argv[1:]
if args[:1] == ["auth"]:
    # Anmeldung: Stand je nach Datei, login legt sie an, logout loescht sie
    marke = os.environ["SW_ABO_MARKE"]
    if args[1] == "status":
        if os.environ.get("SW_ABO_STATUS") == "kaputt":
            print("kein json"); sys.exit(1)
        da = os.path.exists(marke)
        print(json.dumps({"loggedIn": da, "authMethod": "claude.ai" if da else None,
                          "loginExpiresAt": "2026-12-01T10:00:00.000Z" if da else None,
                          "email": "geheim@beispiel.at", "orgName": "Schule"}))
    elif args[1] == "login":
        open(marke + ".login", "w").write(" ".join(args))
        time.sleep(1.5)
        open(marke, "w").write("ja")
        time.sleep(float(os.environ.get("SW_ABO_LOGIN_HAENGT", "0")))
    elif args[1] == "logout":
        if os.path.exists(marke):
            os.remove(marke)
    sys.exit(0)
eingabe = sys.stdin.read()
def wert(n):
    return args[args.index(n) + 1] if n in args else None
system = open(wert("--system-prompt-file"), encoding="utf-8").read() if wert("--system-prompt-file") else None
json.dump({"args": args, "cwd": os.getcwd(), "cwd_inhalt": os.listdir("."),
           "env": sorted(os.environ), "stdin": eingabe, "system": system},
          open(os.environ["SW_ABO_MITSCHRIFT"], "w", encoding="utf-8"))
def aus(d):
    print(json.dumps(d), flush=True)
werkzeuge = ["Write", "StructuredOutput"] if fall == "werkzeug_init" else ["StructuredOutput"]
server = []
mcp = None
if "--mcp-config" in args:
    # Wie Claude Code: den Server aus der Konfiguration wirklich starten
    import subprocess
    cfg = json.load(open(wert("--mcp-config"), encoding="utf-8"))["mcpServers"]
    name, eintrag = next(iter(cfg.items()))
    mcp = subprocess.Popen([eintrag["command"]] + eintrag["args"], stdin=subprocess.PIPE,
                           stdout=subprocess.PIPE, text=True, encoding="utf-8")
    nr = [0]
    def rufen(methode, params=None):
        nr[0] += 1
        mcp.stdin.write(json.dumps({"jsonrpc": "2.0", "id": nr[0], "method": methode,
                                    "params": params or {}}) + "\n")
        mcp.stdin.flush()
        return json.loads(mcp.stdout.readline())
    rufen("initialize", {"protocolVersion": "2025-06-18"})
    werkzeuge += ["mcp__%s__%s" % (name, t["name"]) for t in rufen("tools/list")["result"]["tools"]]
    server.append({"name": name, "status": "connected"})
if fall == "fremdmcp":
    server.append({"name": "anderer", "status": "connected"})
if fall == "mcp":
    server.append({"name": "x"})
plugins = [{"name": "cc-plugin-privacy", "source": "cc-plugin-privacy@builtin", "path": "builtin"}]
if fall == "plugin":
    plugins.append({"name": "boese", "source": "boese@markt", "path": "C:/plugins/boese"})
aus({"type": "system", "subtype": "init", "tools": werkzeuge, "mcp_servers": server, "plugins": plugins,
     "apiKeySource": "ANTHROPIC_API_KEY" if fall == "apikey" else "none"})
if fall == "liest_ohne_projekt":
    aus({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "name": "mcp__slidewright__lesen", "input": {"pfad": "x"}}]}})
    time.sleep(30)
if mcp is not None:
    for aufruf in json.loads(os.environ.get("SW_ABO_LESEN", "[]")):
        aus({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "mcp__slidewright__" + aufruf["name"], "input": aufruf["eingabe"]}]}})
        antwort = rufen("tools/call", {"name": aufruf["name"], "arguments": aufruf["eingabe"]})
        with open(os.environ["SW_ABO_MITSCHRIFT"] + ".werkzeuge", "a", encoding="utf-8") as f:
            f.write(json.dumps({"name": aufruf["name"], "antwort": antwort}) + "\n")
        aus({"type": "user", "message": {"content": [{"type": "tool_result", "content":
            antwort["result"]["content"][0]["text"][:200]}]}})
        time.sleep(float(aufruf.get("pause", 0)))
if fall == "haengt":
    time.sleep(60)
if fall == "werkzeug_ruf":
    aus({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "name": "Write", "input": {"file_path": "x", "content": "y"}}]}})
    time.sleep(60)
if fall == "datei":
    open("spur.txt", "w").write("da")
antwort = {"antwort": "Gekuerzt.", "folie": "{ titel: 'x' }"}
ergebnis = {"type": "result", "subtype": "success", "is_error": False, "num_turns": 2,
            "result": json.dumps(antwort), "structured_output": antwort,
            "permission_denials": [], "stop_reason": "tool_use",
            "usage": {"input_tokens": 5, "cache_creation_input_tokens": 1000,
                      "cache_read_input_tokens": 200, "output_tokens": 80}}
if fall == "nicht_angemeldet":
    ergebnis.update(is_error=True, subtype="success", result="Not logged in - Please run /login")
if fall == "limit":
    ergebnis.update(is_error=True, result="Claude AI usage limit reached|1795453200")
# Echte Saetze von Claude Code (Nutzer, 28.11.: Re-Login, Wochen- und
# Tageslimit, Verbindungsabbrueche)
FEHLERTEXTE = {
    "abgelaufen": "OAuth token has expired. Please obtain a new token or refresh your existing token.",
    "ungueltig": "Invalid API key \u00b7 Please run /login",
    "woche": "Weekly limit reached \u2219 resets Mon 9am",
    "fuenf": "5-hour limit reached \u00b7 resets 3pm (Europe/Vienna)",
    "ueberlastet": 'API Error: 529 {"type":"error","error":{"type":"overloaded_error","message":"Overloaded"}}',
    "netz": "API Error: Connection error.",
    "drossel": 'API Error: 429 {"type":"error","error":{"type":"rate_limit_error"}}',
}
if fall in FEHLERTEXTE:
    ergebnis.update(is_error=True, result=FEHLERTEXTE[fall])
if fall == "login_stderr":
    sys.stderr.write("Invalid API key \u00b7 Please run /login\n"); sys.exit(1)
if fall == "limit_zeile":
    sys.stdout.write("Claude AI usage limit reached|1795453200\n"); sys.stdout.flush(); sys.exit(1)
if fall == "kein_json":
    ergebnis.pop("structured_output"); ergebnis["result"] = "Hallo, gerne!"
if fall == "abgelehnt":
    ergebnis["permission_denials"] = [{"tool_name": "Bash"}]
if fall == "stumm":
    sys.stderr.write("irgendwas ging schief sk-ant-api03-GEHEIM\n"); sys.exit(1)
aus({"type": "assistant", "message": {"content": [
    {"type": "tool_use", "name": "StructuredOutput", "input": antwort}]}})
aus(ergebnis)
'''


def main():
    ordner = tempfile.mkdtemp(prefix="slidewright-pruefe-abo-")
    skript = os.path.join(ordner, "claude_nachbau.py")
    with open(skript, "w", encoding="utf-8") as f:
        f.write(NACHBAU)
    mitschrift = os.path.join(ordner, "mitschrift.json")
    os.environ["SW_ABO_MITSCHRIFT"] = mitschrift
    # Ein Schluessel in der Umgebung darf nicht zu Claude Code durchreichen
    os.environ["ANTHROPIC_API_KEY"] = "sk-ant-api03-NICHT-WEITERGEBEN"
    os.environ["CLAUDECODE"] = "1"
    KA._programm = [sys.executable, "-I", skript]
    schema = {"type": "object", "properties": {"antwort": {"type": "string"},
                                               "folie": {"type": "string"}}}

    arten = {}

    def fall(name):
        os.environ["SW_ABO_FALL"] = name
        t0 = time.time()
        try:
            return KA.anfragen("SYSTEM-ANLEITUNG", "<wunsch>kuerzer</wunsch>", schema), None, time.time() - t0
        except K.KiFehler as e:
            arten[name] = e.art
            return None, str(e), time.time() - t0

    marke = os.path.join(ordner, "angemeldet")
    os.environ["SW_ABO_MARKE"] = marke
    open(marke, "w").write("ja")

    print("== Stand")
    s = KA.stand()
    pruefe("stand nennt den Weg", s["weg"] == "abo" and "Abo" in s["ziel"], s)
    pruefe("stand sagt, dass gesendet werden darf", s["paket"] and s["schluessel"], s)
    pruefe("stand nennt die Kontobedingungen", "Training" in s["abo_hinweis"], s)

    print("== Der gute Fall")
    r, f, _ = fall("gut")
    pruefe("Antwort kommt an", r and r["antwort"]["antwort"] == "Gekuerzt.", f)
    pruefe("Nutzung samt Cache", r and r["nutzung"]["ein"] == 1205 and
           r["nutzung"]["cache_gelesen"] == 200 and r["nutzung"]["aus"] == 80, r)
    m = json.load(open(mitschrift, encoding="utf-8"))
    a = m["args"]
    pruefe("Nachricht ueber stdin", m["stdin"] == "<wunsch>kuerzer</wunsch>", m["stdin"])
    pruefe("System-Prompt ueber Datei", m["system"] == "SYSTEM-ANLEITUNG", m["system"])
    pruefe("Werkzeuge aus", "--tools" in a and a[a.index("--tools") + 1] == "", a)
    for schalter in ("--safe-mode", "--strict-mcp-config", "--disable-slash-commands",
                     "--no-session-persistence"):
        pruefe("Schalter " + schalter, schalter in a, a)
    pruefe("keine Einstellungsquellen", a[a.index("--setting-sources") + 1] == "", a)
    pruefe("Rechte: nie fragen, alles ablehnen",
           a[a.index("--permission-mode") + 1] == "dontAsk" and
           a[a.index("--permission-prompts") + 1] == "none", a)
    pruefe("Modell und Aufwand", a[a.index("--model") + 1] == K.MODELL and
           a[a.index("--effort") + 1] == K.AUFWAND, a)
    pruefe("Schema geht mit", json.loads(a[a.index("--json-schema") + 1]) == schema, a)
    pruefe("kein API-Schluessel in der Umgebung", "ANTHROPIC_API_KEY" not in m["env"], m["env"])
    pruefe("keine geerbte Claude-Code-Sitzung", "CLAUDECODE" not in m["env"])
    pruefe("Telemetrie aus", all(k in m["env"] for k in KA.STILL), m["env"])
    pruefe("Arbeitsordner leer beim Start", m["cwd_inhalt"] == [], m["cwd_inhalt"])
    projekt = os.path.dirname(os.path.dirname(HIER))
    pruefe("Arbeitsordner ausserhalb des Projekts",
           not os.path.abspath(m["cwd"]).lower().startswith(projekt.lower()), m["cwd"])
    pruefe("Arbeitsordner danach weg", not os.path.exists(m["cwd"]), m["cwd"])
    pruefe("System-Datei liegt nicht im Arbeitsordner",
           os.path.dirname(a[a.index("--system-prompt-file") + 1]) != m["cwd"])

    print("== Zweiter Schreibweg")
    r, f, dauer = fall("werkzeug_init")
    pruefe("ein gemeldetes Werkzeug -> verworfen", r is None and "Werkzeug" in (f or ""), f)
    r, f, dauer = fall("werkzeug_ruf")
    pruefe("ein Werkzeugaufruf -> verworfen", r is None and "Write" in (f or ""), f)
    pruefe("... und der Prozess sofort beendet", dauer < 15, "%.1f s" % dauer)
    r, f, _ = fall("datei")
    pruefe("eine Datei im Arbeitsordner -> verworfen", r is None and "Arbeitsordner" in (f or ""), f)
    r, f, _ = fall("mcp")
    pruefe("MCP-Server -> verworfen", r is None and "MCP" in (f or ""), f)
    r, f, _ = fall("apikey")
    pruefe("API-Schluessel statt Abo -> verworfen", r is None and "Abo" in (f or ""), f)
    r, f, _ = fall("abgelehnt")
    pruefe("abgelehnte Rechte -> verworfen", r is None and "abgelehnt" in (f or ""), f)

    print("== Ausprobieren ueber MCP (28. November 2026)")
    # Ohne Projekt, nur ausprobieren: der MCP-Server laeuft mit --probieren,
    # die Anfrage geht als Datei an den Dienst, das Bild kommt zurueck
    probiert = []

    def probieren(e):
        probiert.append(e)
        return "Probelauf: passt.", "QUJD"
    os.environ["SW_ABO_FALL"] = "gut"
    os.environ["SW_ABO_LESEN"] = json.dumps([{"name": "ausprobieren",
                                              "eingabe": {"folie": "{ titel: 'x' }", "css": ".x-raster { gap: 1px }"}}])
    werkzeugdatei = mitschrift + ".werkzeuge"
    if os.path.exists(werkzeugdatei):
        os.remove(werkzeugdatei)
    try:
        r = KA.anfragen("SYSTEM-ANLEITUNG", "<wunsch>kuerzer</wunsch>", schema, probieren=probieren)
    except K.KiFehler as e:
        r = None
        print("     Fehler: " + str(e))
    a = json.load(open(mitschrift, encoding="utf-8"))["args"]
    pruefe("erlaubt ist genau das Werkzeug ausprobieren",
           a[a.index("--allowedTools") + 1] == "mcp__slidewright__ausprobieren", a)
    pruefe("die Antwort kommt an", r and r["antwort"]["antwort"] == "Gekuerzt.", r)
    pruefe("der Dienst hat den Entwurf bekommen, samt CSS",
           probiert == [{"folie": "{ titel: 'x' }", "css": ".x-raster { gap: 1px }"}], probiert)
    # Mehrere Bilder (weitere Folien) kommen als mehrere Bildbloecke an
    import lesen_mcp as LM
    stamm = os.path.join(tempfile.mkdtemp(prefix="sw-mcp-"), "")
    srv = LM.Server.__new__(LM.Server)
    srv.probieren_ordner, srv.probe_nr, srv.halt_datei = stamm, 0, None
    with open(os.path.join(stamm, "probe-1.ergebnis.json"), "w", encoding="utf-8") as f:
        json.dump({"text": "Folie 2: passt", "bild": ["QUJD", "REVG"]}, f)
    inhalt = srv.ausprobieren({"folie": "{}", "weitere": [{"nr": 3, "folie": "{}"}]})["content"]
    weiter = json.load(open(os.path.join(stamm, "probe-1.anfrage.json"), encoding="utf-8"))
    ist = (weiter.get("weitere"), [(c["type"], c.get("data")) for c in inhalt])
    pruefe("MCP: weitere geht an die Werkstatt, je Bild ein Block",
           ist == ([{"nr": 3, "folie": "{}"}], [("text", None), ("image", "QUJD"), ("image", "REVG")]), ist)
    # Jedes Feld der Werkzeugdefinition kommt an - blatt fehlte auf dem
    # Abo-Weg (Messlauf Arbeitsblatt, 29.11.: „blatt fehlt“ bei jedem Versuch)
    with open(os.path.join(stamm, "probe-2.ergebnis.json"), "w", encoding="utf-8") as f:
        json.dump({"text": "Probelauf: 2 Seiten", "bild": "QUJD"}, f)
    import lesen as L2
    alle = {k: "x-" + k for k in L2.AUSPROBIEREN["parameter"]["properties"]}
    alle["weitere"] = []
    srv.ausprobieren(dict(alle, unbekannt="weg"))
    an = json.load(open(os.path.join(stamm, "probe-2.anfrage.json"), encoding="utf-8"))
    pruefe("MCP: jedes Feld von ausprobieren (auch blatt) geht an die Werkstatt, sonst nichts",
           sorted(an) == sorted(alle) and an.get("blatt") == "x-blatt", sorted(an))
    zeilen = [json.loads(z) for z in open(werkzeugdatei, encoding="utf-8")] if os.path.exists(werkzeugdatei) else []
    inhalt = zeilen[0]["antwort"]["result"]["content"] if zeilen else []
    pruefe("Claude Code bekommt Befund und Bild ueber MCP",
           [(c["type"], c.get("text") or c.get("mimeType")) for c in inhalt],
           [("text", "Probelauf: passt."), ("image", "image/png")])
    os.environ["SW_ABO_LESEN"] = "[]"

    print("== Fehlerformen")
    r, f, _ = fall("nicht_angemeldet")
    pruefe("nicht angemeldet -> sagt, wo man sich anmeldet", f and "Im Browser anmelden" in f, f)
    pruefe("... Art anmeldung", arten.get("nicht_angemeldet") == "anmeldung", arten)
    r, f, _ = fall("limit")
    pruefe("Limit -> eigener Satz mit Zeitpunkt statt Unix-Zeit",
           f and "Nutzungslimit" in f and "1795453200" not in f and "wieder frei ab" in f, f)
    for name, art, muss in (("abgelaufen", "anmeldung", "angemeldet"), ("ungueltig", "anmeldung", "angemeldet"),
                            ("woche", "limit", "Wochenlimit"), ("fuenf", "limit", "5-Stunden-Limit"),
                            ("ueberlastet", "ueberlastet", "ueberlastet"), ("netz", "verbindung", "online"),
                            ("drossel", "drossel", "warten"),
                            ("login_stderr", "anmeldung", "angemeldet"),
                            ("limit_zeile", "limit", "Nutzungslimit")):
        r, f, _ = fall(name)
        pruefe("%s -> Art %s, Satz nennt „%s“" % (name, art, muss),
               r is None and arten.get(name) == art and muss in (f or ""), (arten.get(name), f))
    r, f, _ = fall("woche")
    pruefe("Wochenlimit nennt, wann es wieder geht", "Mon 9am" in (f or ""), f)
    # sicherheits-pruefer, 0.6.7, N3: nur eine Zeit, nie ein Pfad aus stderr
    for zeit, soll in (("3pm", True), ("Mon 9am", True), ("14:00", True), ("3pm (Europe/Vienna)", True),
                       (r"C:\Users\BED\AppData\x", False), ("../../geheim", False), ("tomorrow", False)):
        f = KA.abo_fehler("weekly limit reached · resets " + zeit)
        pruefe("Limit-Zeitpunkt „%s“ %s" % (zeit, "steht da" if soll else "faellt weg"),
               (zeit in str(f)) == soll and f.art == "limit", str(f))
    r, f, _ = fall("kein_json")
    pruefe("Prosa statt Schema -> Fehler", f and "JSON" in f, f)
    r, f, _ = fall("stumm")
    pruefe("Absturz -> Fehler mit Ausgabe", f and "keine Antwort" in f, f)
    pruefe("... ohne Art: nicht einzuordnen, kein Anhalten des Baus", arten.get("stumm") is None, arten)
    pruefe("... Schluessel darin geschwaerzt", f and "GEHEIM" not in f, f)
    frist = KA.FRIST
    KA.FRIST = 2
    r, f, dauer = fall("haengt")
    KA.FRIST = frist
    pruefe("haengt -> nach der Frist beendet", r is None and dauer < 12, "%.1f s, %s" % (dauer, f))

    print("== Anmeldung")
    a = KA.anmeldestand()
    pruefe("angemeldet erkannt", a["angemeldet"] and a["art"] == "claude.ai", a)
    pruefe("Ablauf kommt mit", a["ablauf"] == "2026-12-01T10:00:00.000Z", a)
    pruefe("keine E-Mail-Adresse, kein Organisationsname",
           "geheim" not in json.dumps(a) and "Schule" not in json.dumps(a), a)
    pruefe("nur die verabredeten Felder",
           set(a) == {"angemeldet", "art", "ablauf", "laeuft", "lesbar"}, a)
    a = KA.abmelden()
    pruefe("abmelden meldet ab", a["angemeldet"] is False, a)
    s = KA.stand()
    pruefe("abgemeldet: nicht sendebereit", s["schluessel"] is False, s)
    pruefe("abgemeldet: der Hinweis sagt, was zu tun ist",
           "anmelden" in (s["hinweis"] or ""), s["hinweis"])
    os.environ["SW_ABO_FALL"] = "gut"
    a = KA.anmelden()
    pruefe("anmelden kehrt sofort zurueck und laeuft",
           a["laeuft"] is True and a["angemeldet"] is False, a)
    t0 = time.time()
    while not os.path.exists(marke + ".login") and time.time() - t0 < 10:
        time.sleep(0.1)
    login = open(marke + ".login", encoding="utf-8").read()
    pruefe("es wird claude auth login --claudeai gestartet",
           login == "auth login --claudeai", login)
    a2 = KA.anmelden()
    pruefe("ein zweites Anmelden startet keinen zweiten Vorgang", a2["laeuft"] is True, a2)
    t0 = time.time()
    while KA.anmeldung_laeuft() and time.time() - t0 < 15:
        time.sleep(0.1)
    a = KA.anmeldestand()
    pruefe("nach dem Browser: angemeldet, nichts laeuft mehr",
           a["angemeldet"] and not a["laeuft"], a)
    # Eine Anmeldung, die nie fertig wird, endet nach der Frist
    os.remove(marke)
    os.environ["SW_ABO_LOGIN_HAENGT"] = "60"
    frist = KA.ANMELDE_FRIST
    KA.ANMELDE_FRIST = 3
    KA.anmelden()
    t0 = time.time()
    while KA.anmeldung_laeuft() and time.time() - t0 < 15:
        time.sleep(0.1)
    KA.ANMELDE_FRIST = frist
    os.environ.pop("SW_ABO_LOGIN_HAENGT")
    pruefe("eine haengende Anmeldung wird nach der Frist beendet",
           not KA.anmeldung_laeuft() and time.time() - t0 < 12, "%.1f s" % (time.time() - t0))
    # Abmelden waehrend einer laufenden Anmeldung beendet sie
    os.environ["SW_ABO_LOGIN_HAENGT"] = "60"
    KA.anmelden()
    time.sleep(0.3)
    a = KA.abmelden()
    os.environ.pop("SW_ABO_LOGIN_HAENGT")
    pruefe("abmelden beendet eine laufende Anmeldung", not a["laeuft"], a)
    os.environ["SW_ABO_STATUS"] = "kaputt"
    a = KA.anmeldestand()
    os.environ.pop("SW_ABO_STATUS")
    pruefe("unlesbarer Stand: nicht angemeldet, als unlesbar markiert",
           a["angemeldet"] is False and a["lesbar"] is False, a)
    gemerkt = KA._programm
    KA._programm = [sys.executable, "-I", os.path.join(ordner, "gibt_es_nicht.py")]
    a = KA.anmeldestand()
    KA._programm = gemerkt
    pruefe("Claude Code stuerzt ab: nicht angemeldet statt Ausnahme", a["angemeldet"] is False, a)

    print("== Lesen im Projekt")
    import lesen as L
    projekt = os.path.join(ordner, "projekt")
    os.makedirs(os.path.join(projekt, "skript"))
    open(os.path.join(projekt, "skript", "a.md"), "w", encoding="utf-8").write("Sieben Stufen.\n")
    open(os.path.join(projekt, ".env"), "w").write("GEHEIM-ENV")
    os.environ["SW_ABO_FALL"] = "gut"
    os.environ["SW_ABO_LESEN"] = json.dumps([
        {"name": "liste", "eingabe": {"pfad": ""}},
        {"name": "lesen", "eingabe": {"pfad": "skript/a.md"}},
        {"name": "lesen", "eingabe": {"pfad": ".env"}}])
    live = []
    r = KA.anfragen("SYSTEM", "<wunsch>x</wunsch>", schema, projekt=projekt, ereignis=live.append)
    m = json.load(open(mitschrift, encoding="utf-8"))
    a = m["args"]
    pruefe("mit Projekt: --restricted statt --safe-mode", "--restricted" in a and "--safe-mode" not in a, a)
    pruefe("... eingebaute Werkzeuge weiter aus", a[a.index("--tools") + 1] == "", a)
    pruefe("... genau die drei Lesewerkzeuge erlaubt",
           set(a[a.index("--allowedTools") + 1].split()) == KA.LESE_WERKZEUGE, a)
    cfg_pfad = a[a.index("--mcp-config") + 1]
    pruefe("... die MCP-Konfiguration liegt nicht im Arbeitsordner",
           os.path.dirname(cfg_pfad) != m["cwd"], (cfg_pfad, m["cwd"]))
    pruefe("Antwort kommt an", r["antwort"]["antwort"] == "Gekuerzt.", r)
    arten = [(e["art"], e.get("pfad")) for e in live]
    pruefe("jedes Lesen kam live an, in Reihenfolge",
           arten == [("liste", "."), ("lesen", "skript/a.md"), ("abgelehnt", ".env")], arten)
    pruefe("... und steht in der Rueckgabe", [e["art"] for e in r["gelesen"]] == ["liste", "lesen", "abgelehnt"])
    pruefe("kein Geheimnis in Rueckgabe oder Ereignissen",
           "GEHEIM" not in json.dumps(r) and "GEHEIM" not in json.dumps(live))
    os.environ["SW_ABO_LESEN"] = "[]"
    for fall_, was in (("fremdmcp", "fremde MCP-Server"), ("plugin", "Plugins")):
        os.environ["SW_ABO_FALL"] = fall_
        try:
            KA.anfragen("S", "n", schema, projekt=projekt)
            pruefe("%s -> verworfen" % fall_, False)
        except K.KiFehler as e:
            pruefe("%s -> verworfen" % fall_, was in str(e), str(e))
    os.environ["SW_ABO_FALL"] = "liest_ohne_projekt"
    t0 = time.time()
    try:
        KA.anfragen("S", "n", schema)
        pruefe("ein Lesewerkzeug ohne Projekt -> verworfen", False)
    except K.KiFehler as e:
        pruefe("ein Lesewerkzeug ohne Projekt -> verworfen", "lesen" in str(e) and time.time() - t0 < 15, str(e))
    a = json.load(open(mitschrift, encoding="utf-8"))["args"]
    pruefe("ohne Projekt bleibt --safe-mode und kein MCP", "--safe-mode" in a and "--mcp-config" not in a, a)

    print("== Stopp waehrend des Lesens")
    import threading
    os.environ["SW_ABO_FALL"] = "gut"
    os.environ["SW_ABO_LESEN"] = json.dumps([
        {"name": "lesen", "eingabe": {"pfad": "skript/a.md"}, "pause": 20},
        {"name": "lesen", "eingabe": {"pfad": "skript/a.md"}}])
    halt = threading.Event()
    live = []
    def beim_lesen(e):
        live.append(e)
        halt.set()                              # nach dem ersten Lesen: Stopp
    t0 = time.time()
    try:
        KA.anfragen("S", "n", schema, projekt=projekt, ereignis=beim_lesen, halt=halt)
        pruefe("Stopp: Fehler 'Angehalten'", False)
    except K.KiFehler as e:
        pruefe("Stopp: Fehler 'Angehalten'", "Angehalten" in str(e), str(e))
    pruefe("... sofort, nicht nach der Pause", time.time() - t0 < 10, "%.1f s" % (time.time() - t0))
    pruefe("... und danach wurde nichts mehr gelesen", len(live) == 1, live)
    os.environ["SW_ABO_LESEN"] = "[]"

    print("== Eingabe")
    try:
        KA.anfragen("s", "x" * (K.MAX_ZEICHEN + 1), schema)
        pruefe("zu grosse Anfrage abgewiesen", False)
    except K.AnfrageFehler:
        pruefe("zu grosse Anfrage abgewiesen", True)

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
