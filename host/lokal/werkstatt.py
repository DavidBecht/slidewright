"""werkstatt.py -- Die Slidewright-Werkstatt als eigenes Fenster.

    python host/lokal/werkstatt.py 01-1_ISA
    python host/lokal/werkstatt.py            # fragt, welcher Vortrag

Startet einen kleinen Dienst auf 127.0.0.1 und oeffnet ihn in einem Fenster
ohne Adresszeile (Edge oder Chrome im App-Modus, WebView2 ist auf Windows
ohnehin da). Das fuehlt sich wie eine Anwendung an und braucht keine
Installation - kein Node, kein Rust.

Die Platte fasst nur dieser Dienst an, nie der Browser. Geschrieben wird
ausschliesslich die folien.js des gewaehlten Vortrags, und nur, nachdem die
Oberflaeche die Klammerbilanz geprueft hat; hier wird es noch einmal
geprueft, bevor etwas auf die Platte geht.

Beenden: Fenster schliessen, dann Strg+C im Terminal.
"""

import argparse
import http.server
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import threading
import urllib.parse
import webbrowser

VERSION = "0.3.1"

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import schluessel as S                                        # noqa: E402
import unterlagen as U                                        # noqa: E402

WURZEL = os.path.dirname(os.path.dirname(HIER))
HOST_JS = os.path.join(HIER, "host.js")

# Pro Start neu. Jeder /api/-Aufruf muss ihn mitbringen.
#
# Vorher las und schrieb der Dienst nur im Projektordner, und ein
# Zugriffsschutz waere Zierde gewesen. Jetzt liest er Unterlagen von
# ueberall auf der Platte - und ein Dienst auf 127.0.0.1 ist von jeder
# offenen Webseite aus erreichbar. Der Token macht aus "wer den Port
# errait" ein "wer das Fenster offen hat".
TOKEN = secrets.token_urlsafe(24)

BROWSER = (
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
)


def vortraege():
    """Jeder Unterordner mit index.html ist ein Vortrag."""
    aus = []
    for name in sorted(os.listdir(WURZEL)):
        if name in ("kern", "werkstatt", "host", "werkzeug", "docs"):
            continue
        if os.path.isfile(os.path.join(WURZEL, name, "index.html")):
            aus.append(name)
    return aus


def vortragsordner(vortrag):
    """Nur ein Vortragsordner direkt unter der Wurzel. Kein .., kein kern/."""
    if not vortrag or "/" in vortrag or "\\" in vortrag or vortrag.startswith("."):
        raise ValueError("Unzulaessiger Vortragsname.")
    if vortrag not in vortraege():
        raise ValueError("Unbekannter Vortrag: " + vortrag)
    return os.path.join(WURZEL, vortrag)


def sicherer_pfad(vortrag):
    """Die folien.js eines Vortrags - der einzige Weg zum Schreiben."""
    return os.path.join(vortragsordner(vortrag), "folien.js")


def waehler_oeffnen(art):
    """Oeffnet den Auswahldialog des Betriebssystems, in einem eigenen Prozess.

    Tk gehoert dem Hauptthread; dieser Dienst beantwortet Anfragen aber in
    vielen. Ein kurzlebiger Unterprozess umgeht das, stirbt mit dem Dialog
    und kann den Dienst nicht mitreissen, wenn Tk fehlt.
    """
    programm = (
        "import sys, tkinter, tkinter.filedialog\n"
        "w = tkinter.Tk(); w.withdraw(); w.attributes('-topmost', True)\n"
        "art = sys.argv[1]\n"
        "p = (tkinter.filedialog.askdirectory(title='Ordner waehlen')\n"
        "     if art == 'ordner' else\n"
        "     tkinter.filedialog.askopenfilename(title='Datei waehlen'))\n"
        "sys.stdout.write(p or '')\n"
    )
    try:
        fertig = subprocess.run([sys.executable, "-c", programm, art],
                                capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if fertig.returncode != 0:
        return None
    pfad = (fertig.stdout or "").strip()
    return pfad or None


VOR_REGEX = "(,=:[!&|?{};+-*%<>~^"
VOR_REGEX_WORT = re.compile(
    r"(^|[^A-Za-z0-9_$])(return|typeof|instanceof|in|of|case|do|else|void|delete|new)$")


def bilanz_stimmt(text):
    """Dieselbe Pruefung wie in der Oberflaeche, als zweites Netz.

    Zeichenketten, Kommentare und regulaere Ausdruecke raus, dann Klammern
    zaehlen. Ein fehlendes } macht die Folienseite weiss, ohne Meldung - das
    darf nicht auf die Platte gelangen.

    Die regulaeren Ausdruecke muessen mit: Ein /['"]/ im Quelltext saehe
    sonst wie der Anfang einer Zeichenkette aus, und eine gueltige Datei
    wuerde abgelehnt. Dieselbe Heuristik wie in folien_quelle.js.
    """
    aus = []
    i, n = 0, len(text)

    def regex_hier():
        j = len(aus) - 1
        while j >= 0 and aus[j].isspace():
            j -= 1
        if j < 0:
            return True
        if aus[j] in VOR_REGEX:
            return True
        if aus[j].isalnum() or aus[j] in "_$":
            return bool(VOR_REGEX_WORT.search("".join(aus[max(0, j - 12):j + 1])))
        return False

    while i < n:
        c, c2 = text[i], text[i + 1:i + 2]
        if c == "/" and c2 == "/":
            while i < n and text[i] != "\n":
                i += 1
        elif c == "/" and c2 == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
        elif c == "/" and regex_hier():
            i += 1
            klasse = False
            while i < n:
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == "[":
                    klasse = True
                elif text[i] == "]":
                    klasse = False
                elif text[i] == "/" and not klasse:
                    i += 1
                    break
                elif text[i] == "\n":
                    break
                i += 1
            while i < n and text[i] in "gimsuy":
                i += 1
        elif c in "\"'`":
            q = c
            i += 1
            while i < n and text[i] != q:
                i += 2 if text[i] == "\\" else 1
            i += 1
        else:
            aus.append(c)
            i += 1
    code = "".join(aus)
    paare = {")": "(", "}": "{", "]": "["}
    stapel = []
    for c in code:
        if c in "({[":
            stapel.append(c)
        elif c in paare:
            if not stapel or stapel.pop() != paare[c]:
                return False
    return not stapel


class Dienst(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=WURZEL, **k)

    def log_message(self, form, *args):
        pass                                   # das Terminal bleibt ruhig

    # ---------------------------------------------------------------- GET

    def do_GET(self):
        pfad = urllib.parse.urlparse(self.path).path

        # Das Gehaeuse liefert sein eigenes host.js an die Oberflaeche
        if pfad == "/werkstatt/ui/host.js":
            with open(HOST_JS, "rb") as f:
                daten = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(daten)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(daten)
            return

        if pfad.startswith("/api/"):
            if not self._befugt():
                return
            if pfad == "/api/folien":
                return self._folien_lesen()
            if pfad == "/api/unterlagen":
                return self._unterlagen_lesen()
            if pfad == "/api/waehlen":
                return self._waehlen()
            if pfad == "/api/vortraege":
                return self._json({"vortraege": vortraege()})
            if pfad == "/api/schluessel":
                return self._json(S.auskunft())
            self.send_error(404)
            return

        super().do_GET()

    # ------------------------------------------------------------ Zugang

    def _befugt(self):
        """Token und Herkunft pruefen. Meldet selbst, wenn es nicht passt.

        Der Token steht in der Adresse des Fensters und reist mit jeder
        Anfrage mit. Die Herkunftspruefung kommt dazu, weil eine fremde
        Seite zwar Anfragen schicken, die Antwort aber nur mit passendem
        Origin lesen kann - wir lassen sie gar nicht erst durch.
        """
        frage = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if not secrets.compare_digest((frage.get("t") or [""])[0], TOKEN):
            self.send_error(403, "Falscher oder fehlender Token.")
            return False
        herkunft = self.headers.get("Origin")
        if herkunft and herkunft != "http://" + self.headers.get("Host", ""):
            self.send_error(403, "Fremde Herkunft.")
            return False
        return True

    def _vortrag(self):
        frage = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        return (frage.get("vortrag") or [""])[0]

    def _json(self, daten, code=200):
        roh = json.dumps(daten, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(roh)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(roh)

    # -------------------------------------------------------- Unterlagen

    def _unterlagen_lesen(self):
        try:
            ordner = vortragsordner(self._vortrag())
        except Exception as e:
            self.send_error(400, str(e))
            return
        einstellungen = U.einstellungen_lesen(ordner)
        antwort = U.bestand(einstellungen, WURZEL)
        antwort["grenzen"] = {
            "zeichen_datei": U.MAX_ZEICHEN_DATEI,
            "dateien": U.MAX_DATEIEN,
        }
        self._json(antwort)

    def _unterlagen_schreiben(self):
        try:
            ordner = vortragsordner(self._vortrag())
            laenge = int(self.headers.get("Content-Length") or 0)
            daten = json.loads(self.rfile.read(laenge).decode("utf-8"))
            if not isinstance(daten, dict):
                raise ValueError("Erwartet wird ein Objekt.")
            U.einstellungen_schreiben(ordner, daten)
        except Exception as e:
            self.send_error(400, str(e))
            return
        self._unterlagen_lesen()

    def _schluessel_setzen(self):
        """Schluessel eintragen oder loeschen.

        Die einzige Stelle, an der ein Schluessel vom Browser hereinkommt -
        und zwar nur in diese Richtung. Die Antwort ist S.auskunft(), nie
        der Wert. Auch im Fehlerfall: Die Meldung nennt den Grund, nie das,
        was geschickt wurde.
        """
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            daten = json.loads(self.rfile.read(laenge).decode("utf-8"))
            if not isinstance(daten, dict):
                raise ValueError("Erwartet wird ein Objekt.")
            if daten.get("loeschen"):
                return self._json(S.loeschen())
            antwort = S.schreiben(daten.get("schluessel") or "")
            antwort["warnung"] = S.warnung(daten.get("schluessel") or "")
            return self._json(antwort)
        except ValueError as e:
            self.send_error(400, str(e))
        except Exception:
            # Bewusst ohne Einzelheiten: Was hier schiefgeht, haette den
            # Schluessel in der Hand.
            self.send_error(500, "Der Schluessel liess sich nicht ablegen.")

    def _waehlen(self):
        """Auswahldialog des Betriebssystems. Liefert einen Pfad oder null.

        Der Browser darf den Pfad einer Datei nicht erfahren - deshalb
        waehlt das Gehaeuse, nicht die Oberflaeche.
        """
        frage = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        art = (frage.get("art") or ["ordner"])[0]
        if art not in ("ordner", "datei"):
            self.send_error(400, "Unbekannte Art.")
            return
        pfad = waehler_oeffnen(art)
        self._json({"pfad": U.kuerzen(pfad, WURZEL) if pfad else None})

    def _folien_lesen(self):
        try:
            ziel = sicherer_pfad(self._vortrag())
            with open(ziel, "rb") as f:
                daten = f.read()
        except Exception as e:
            self.send_error(400, str(e))
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(daten)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(daten)

    # --------------------------------------------------------------- POST

    def do_POST(self):
        pfad = urllib.parse.urlparse(self.path).path
        if not pfad.startswith("/api/"):
            self.send_error(404)
            return
        if not self._befugt():
            return
        if pfad == "/api/unterlagen":
            return self._unterlagen_schreiben()
        if pfad == "/api/schluessel":
            return self._schluessel_setzen()
        if pfad != "/api/folien":
            self.send_error(404)
            return
        try:
            ziel = sicherer_pfad(self._vortrag())
            laenge = int(self.headers.get("Content-Length") or 0)
            text = self.rfile.read(laenge).decode("utf-8")
            if not text.strip():
                raise ValueError("Leerer Inhalt.")
            if not bilanz_stimmt(text):
                raise ValueError("Klammerbilanz stimmt nicht - nicht geschrieben.")

            # Erst daneben schreiben, dann umbenennen: Ein Abbruch mitten im
            # Schreiben darf keine halbe folien.js hinterlassen.
            vorlaeufig = ziel + ".neu"
            with open(vorlaeufig, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            os.replace(vorlaeufig, ziel)
        except Exception as e:
            self.send_error(400, str(e))
            return
        self.send_response(204)
        self.end_headers()


def freier_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def fenster_oeffnen(adresse):
    for p in BROWSER:
        if os.path.isfile(p):
            subprocess.Popen([p, "--app=" + adresse, "--window-size=1500,950"])
            return os.path.basename(p)
    webbrowser.open(adresse)
    return "Standardbrowser"


def main():
    parser = argparse.ArgumentParser(description="Slidewright-Werkstatt oeffnen.")
    parser.add_argument("vortrag", nargs="?", help="Ordnername, z.B. 01-1_ISA")
    parser.add_argument("--kein-fenster", action="store_true",
                        help="nur den Dienst starten, nichts oeffnen")
    parser.add_argument("--version", action="version",
                        version="Slidewright Werkstatt " + VERSION)
    a = parser.parse_args()

    vorhanden = vortraege()
    if not vorhanden:
        sys.exit("[werkstatt] Kein Vortrag gefunden (kein Ordner mit index.html).")

    vortrag = a.vortrag
    if not vortrag:
        print("[werkstatt] Welcher Vortrag?")
        for i, v in enumerate(vorhanden, 1):
            print("   %d  %s" % (i, v))
        wahl = input("[werkstatt] Nummer oder Name: ").strip()
        vortrag = vorhanden[int(wahl) - 1] if wahl.isdigit() else wahl
    if vortrag not in vorhanden:
        sys.exit("[werkstatt] Unbekannt: %s\n   Vorhanden: %s"
                 % (vortrag, ", ".join(vorhanden)))

    port = freier_port()
    adresse = ("http://127.0.0.1:%d/werkstatt/ui/index.html?vortrag=%s&t=%s"
               % (port, urllib.parse.quote(vortrag), TOKEN))

    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), Dienst)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    print("[werkstatt] Vortrag: " + vortrag)
    print("[werkstatt] " + adresse)
    if a.kein_fenster:
        print("[werkstatt] Fenster nicht geoeffnet (--kein-fenster).")
    else:
        print("[werkstatt] Fenster: " + fenster_oeffnen(adresse))
    print("[werkstatt] Beenden mit Strg+C.")

    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        print("\n[werkstatt] beendet.")


if __name__ == "__main__":
    main()
