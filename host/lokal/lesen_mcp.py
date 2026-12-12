"""lesen_mcp.py -- Die Lesewerkzeuge als MCP-Server (stdio).

    python lesen_mcp.py --projekt <ordner> --protokoll <datei.jsonl>
                        [--obergrenze N (0: keine)] [--halt <datei>]

MCP ist der offene Standard, ueber den Claude Code, Codex CLI und Antigravity
CLI Werkzeuge einbinden. Ein CLI-Weg zum Modell startet diesen Server mit
und bekommt genau drei Werkzeuge: liste, lesen, suchen - aus lesen.py, mit
dessen Pfadpruefung, Sperren und Obergrenze. Nichts sonst.

Jedes Lesen (auch ein abgelehntes) steht sofort als eine Zeile JSON in der
Protokolldatei; der Dienst liest sie mit und zeigt sie in der Oberflaeche
(Regel 6). Gibt es die Halt-Datei, wird nichts mehr gelesen - so wirkt der
Stopp-Knopf, auch zwischen zwei Aufrufen.

Gesprochen wird JSON-RPC 2.0, eine Nachricht je Zeile. Kein Netz, keine
fremde Bibliothek.
"""

import argparse
import json
import os
import sys
import time

# Ein kurzlebiger Prozess - und in der portablen Fassung darf in den
# Programmordner nichts geschrieben werden, auch kein __pycache__
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lesen as L                                             # noqa: E402

PROTOKOLL_VERSIONEN = ("2025-06-18", "2025-03-26", "2024-11-05")


def werkzeuge_mcp(lesen=True, probieren=False):
    liste = (L.WERKZEUGE if lesen else []) + ([L.AUSPROBIEREN] if probieren else [])
    return [{"name": w["name"], "description": w["beschreibung"], "inputSchema": w["parameter"]}
            for w in liste]


# Ausprobieren: Der Probelauf laeuft im Dienst. Dieser Server legt die
# Anfrage als Datei in den Ordner der Runde und wartet auf das Ergebnis
# daneben - kein Netz, kein Token, kein neuer Endpunkt.
PROBIEREN_FRIST = 150


class Server:
    def __init__(self, projekt, protokoll, obergrenze, halt=None, aus=None, ausnehmen=None,
                 probieren=None):
        self.protokoll_datei = protokoll
        self.halt_datei = halt
        self.aus = aus or sys.stdout
        self.probieren_ordner = probieren
        self.probe_nr = 0
        self.leser = (L.Leser(projekt, obergrenze=obergrenze, protokoll=self._ereignis, ausnehmen=ausnehmen)
                      if projekt else None)
        if self.leser is not None and halt:
            self.leser.halt_fragen = lambda: os.path.exists(halt)

    def _ereignis(self, e):
        with open(self.protokoll_datei, "a", encoding="utf-8") as f:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")

    def senden(self, d):
        self.aus.write(json.dumps(d, ensure_ascii=False) + "\n")
        self.aus.flush()

    def antwort(self, nr, ergebnis):
        self.senden({"jsonrpc": "2.0", "id": nr, "result": ergebnis})

    def fehler(self, nr, code, text):
        self.senden({"jsonrpc": "2.0", "id": nr, "error": {"code": code, "message": text}})

    def behandeln(self, m):
        if not isinstance(m, dict):
            return
        methode, nr = m.get("method"), m.get("id")
        if methode == "initialize":
            gewuenscht = (m.get("params") or {}).get("protocolVersion")
            self.antwort(nr, {
                "protocolVersion": gewuenscht if gewuenscht in PROTOKOLL_VERSIONEN else PROTOKOLL_VERSIONEN[0],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "slidewright", "version": "1"}})
        elif methode == "tools/list":
            self.antwort(nr, {"tools": werkzeuge_mcp(self.leser is not None, bool(self.probieren_ordner))})
        elif methode == "tools/call":
            p = m.get("params") or {}
            if self.halt_datei and os.path.exists(self.halt_datei) and self.leser is not None:
                self.leser.halt.set()
            name = p.get("name")
            if name == "ausprobieren" and self.probieren_ordner:
                argumente = p.get("arguments")
                self.antwort(nr, self.ausprobieren(argumente if isinstance(argumente, dict) else {}))
                return
            if self.leser is None or name not in {w["name"] for w in L.WERKZEUGE}:
                self.fehler(nr, -32602, "unbekanntes Werkzeug")
                return
            argumente = p.get("arguments")
            text = self.leser.ausfuehren(name, argumente if isinstance(argumente, dict) else {})
            self.antwort(nr, {"content": [{"type": "text", "text": text}],
                              "isError": text.startswith("Nicht gelesen")})
        elif methode == "ping":
            self.antwort(nr, {})
        elif nr is not None:
            # Was wir nicht kennen, beantworten wir ehrlich - Benachrichtigungen
            # (ohne id) bekommen keine Antwort
            self.fehler(nr, -32601, "unbekannte Methode")

    def ausprobieren(self, argumente):
        """Die Anfrage als Datei ablegen, auf das Ergebnis des Dienstes warten."""
        if self.halt_datei and os.path.exists(self.halt_datei):
            return {"content": [{"type": "text", "text": "Nicht ausprobiert: angehalten."}], "isError": True}
        self.probe_nr += 1
        stamm = os.path.join(self.probieren_ordner, "probe-%d" % self.probe_nr)
        with open(stamm + ".tmp", "w", encoding="utf-8") as f:
            # Alles, was das Werkzeug kennt - css fehlte, und das Modell sah
            # seine neuen Klassen auf dem Abo-Weg nie (Vergleich, 28.11.); dann
            # fehlte blatt ebenso (Messlauf Arbeitsblatt, 29.11.). Deshalb aus
            # der Definition des Werkzeugs, nicht aus einer zweiten Liste.
            felder = L.AUSPROBIEREN["parameter"]["properties"]
            json.dump({k: argumente.get(k) for k in felder if k in argumente}, f)
        os.replace(stamm + ".tmp", stamm + ".anfrage.json")
        ende = time.time() + PROBIEREN_FRIST
        while time.time() < ende:
            if os.path.exists(stamm + ".ergebnis.json"):
                with open(stamm + ".ergebnis.json", encoding="utf-8") as f:
                    e = json.load(f)
                inhalt = [{"type": "text", "text": str(e.get("text") or "")}]
                bilder = e.get("bild")
                for eins in (bilder if isinstance(bilder, list) else [bilder] if bilder else []):
                    if isinstance(eins, str):
                        inhalt.append({"type": "image", "data": eins, "mimeType": "image/png"})
                return {"content": inhalt, "isError": str(e.get("text") or "").startswith("Nicht ausprobiert")}
            if self.halt_datei and os.path.exists(self.halt_datei):
                break
            time.sleep(0.2)
        return {"content": [{"type": "text", "text": "Nicht ausprobiert: keine Antwort vom Probelauf."}],
                "isError": True}

    def laufen(self, ein=None):
        for zeile in (ein or sys.stdin):
            zeile = zeile.strip()
            if not zeile:
                continue
            try:
                m = json.loads(zeile)
            except ValueError:
                self.fehler(None, -32700, "kein JSON")
                continue
            try:
                self.behandeln(m)
            except Exception as e:              # noqa: BLE001
                # Ein Absturz hiesse: Claude Code startet den Server neu,
                # und die Obergrenze finge bei 0 an (sicherheits-pruefer 5b)
                nr = m.get("id") if isinstance(m, dict) else None
                self.fehler(nr, -32603, "interner Fehler (%s)" % type(e).__name__)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--projekt")
    a.add_argument("--probieren", help="Ordner der Runde fuer das Werkzeug ausprobieren")
    a.add_argument("--protokoll", required=True)
    a.add_argument("--obergrenze", type=int, default=0)
    a.add_argument("--halt")
    a.add_argument("--ausnehmen", action="append", default=[])
    args = a.parse_args()
    # Windows-Konsolenkodierung waere fuer JSON mit Umlauten falsch
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
        sys.stdin.reconfigure(encoding="utf-8")
    Server(args.projekt, args.protokoll, args.obergrenze, args.halt, ausnehmen=args.ausnehmen,
           probieren=args.probieren).laufen()


if __name__ == "__main__":
    main()
