"""agy_wache.py -- Die Hook-Sperre fuer die Antigravity CLI (PreToolUse).

    agy ruft:  python -B agy_wache.py <werkzeuge> <protokoll>
               (stdin: der Aufruf als JSON, stdout: die Entscheidung)

agy fragt vor JEDEM Werkzeug, auch vor denen, die keine Rechteregel erfasst
(search_web, Unteragenten, schedule) - gemessen an agy 1.5.27 am 9. Dezember
2026. Erlaubt ist eine Liste: `finish` (die Antwort nach Schema) und
`call_mcp_tool` an den Server slidewright mit einem freigegebenen Werkzeug.
Alles andere: deny, bevor es laeuft.

agy behandelt einen Hook, der abstuerzt, zu lange braucht oder Unsinn
ausgibt, als „erlaubt“ (fail-open, gemessen). Deshalb: nur die
Standardbibliothek (json, sys), jeder Fehler wird zu deny, und die Wache auf
dem Strom in ki_agy.py bleibt dahinter. Die Datei schreibt nur eine Zeile
an ihr Protokoll im Wegwerfordner der Runde.
"""

import json
import sys

SERVER = "slidewright"
GRUND = "Slidewright erlaubt nur seine eigenen Lesewerkzeuge."
GRENZE = 1000000                                       # groesser: deny (unsere Aufrufe sind klein)


def entscheiden(roh, werkzeuge):
    """(erlaubt, name) fuer einen Aufruf als JSON-Text. Alles Unerwartete: nein."""
    try:
        d = json.loads(roh)
        tc = d.get("toolCall") if isinstance(d, dict) else None
        if not isinstance(tc, dict):
            return False, ""
        name = tc.get("name")
        args = tc.get("args")
        if not isinstance(name, str):
            return False, ""
        if name == "finish":
            return True, name
        if name == "call_mcp_tool" and isinstance(args, dict):
            return (args.get("ServerName") == SERVER and isinstance(args.get("ToolName"), str)
                    and args.get("ToolName") in werkzeuge), name
        return False, name
    except Exception:                                  # noqa: BLE001 - jeder Fehler ist ein Nein
        return False, ""


def main():
    erlaubt, name = False, ""
    try:
        werkzeuge = set(w for w in (sys.argv[1] if len(sys.argv) > 1 else "").split(",") if w)
        roh = sys.stdin.buffer.read()                  # ganz leeren: agy soll nie in eine zue Pipe schreiben
        if len(roh) > GRENZE:
            erlaubt, name = False, "(zu gross)"
        else:
            erlaubt, name = entscheiden(roh.decode("utf-8", "replace"), werkzeuge)
        if len(sys.argv) > 2:
            with open(sys.argv[2], "a", encoding="utf-8") as f:
                f.write(json.dumps({"name": name[:80], "erlaubt": erlaubt}) + "\n")
    except Exception:                                  # noqa: BLE001
        erlaubt = False
    sys.stdout.write(json.dumps({"decision": "allow"} if erlaubt else {"decision": "deny", "reason": GRUND}))
    sys.stdout.flush()


if __name__ == "__main__":
    main()
