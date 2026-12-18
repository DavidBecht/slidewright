"""pruefe_dienst.py -- Prueft den laufenden Dienst von aussen.

    python host/lokal/pruefe_dienst.py [vortrag]

Startet werkstatt.py in einem eigenen Prozess, spricht ueber HTTP mit ihm
und raeumt hinterher auf. Geprueft wird, was von aussen sichtbar ist:
Zugang, Schreibweg, Unterlagen. Rueckgabewert 0, wenn alles besteht.

Der Schreibtest fasst die echte folien.js an und stellt sie danach
byte-genau wieder her - deshalb laeuft er zuletzt und in einem finally.
"""

import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
VORTRAG = sys.argv[1] if len(sys.argv) > 1 else "vorlage"
# Ohne Angabe nie die echte vorlage/: eine Kopie in einem Wegwerfordner
# (sicherheits-pruefer, 7a). Mit Angabe ein Vortrag neben kern/, wie bisher.
KOPIE = len(sys.argv) <= 1
ORT = tempfile.mkdtemp(prefix="slidewright-dienst-") if KOPIE else WURZEL
if KOPIE:
    shutil.copytree(os.path.join(WURZEL, "vorlage"), os.path.join(ORT, VORTRAG),
                    ignore=shutil.ignore_patterns(".slidewright", "werkstatt.json"))
    # OneDrive markiert Ordner als schreibgeschuetzt, copytree uebertraegt es -
    # die Kopie liesse sich danach nicht mehr loeschen
    for w, ordner, _ in os.walk(ORT):
        for o in [w] + [os.path.join(w, x) for x in ordner]:
            os.chmod(o, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)

fehler = 0


def pruefe(name, ist, soll):
    global fehler
    if ist == soll:
        print("OK   %-46s %s" % (name, ist))
    else:
        fehler += 1
        print("FEHL %-46s %s statt %s" % (name, ist, soll))


class Dienst:
    def __init__(self, profil, pfad=None):
        # Der Dienst bekommt ein eigenes Benutzerprofil. Sonst wuerde der
        # Schluesseltest den echten Schluessel ueberschreiben - und ein
        # Prueflauf, der Daten des Nutzers zerstoert, ist keiner.
        umgebung = dict(os.environ)
        umgebung["APPDATA"] = profil
        umgebung["XDG_CONFIG_HOME"] = profil
        umgebung.pop("ANTHROPIC_API_KEY", None)
        # Sonst schreibt das Kind in der Konsolenkodierung, und ein Pfad
        # mit Umlaut - "vortraege" mit ae - laesst das Lesen hier abstuerzen.
        umgebung["PYTHONIOENCODING"] = "utf-8"

        self.prozess = subprocess.Popen(
            [sys.executable, "-u", os.path.join(HIER, "werkstatt.py"),
             pfad or (os.path.join(ORT, VORTRAG) if KOPIE else VORTRAG), "--kein-fenster"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", env=umgebung)
        self.basis = None
        self.token = None
        for _ in range(40):
            zeile = self.prozess.stdout.readline()
            if not zeile:
                break
            m = re.search(r"(http://127\.0\.0\.1:\d+)\S*?[?&]t=([\w\-]+)", zeile)
            if m:
                self.basis, self.token = m.group(1), m.group(2)
                k = re.search(r"[?&]vortrag=([^&\s]+)", zeile)
                # Die Kennung des offenen Projekts - je Start neu
                self.kennung = urllib.parse.unquote(k.group(1)) if k else ""
                v = re.search(r"[?&]v=([^&\s]+)", zeile)
                ziel = urllib.parse.unquote(v.group(1)) if v else ""
                self.vorschau = ziel
                # Mit dem geheimen ersten Pfadteil der Vorschau
                self.vorschau_basis = ziel.split("/projekt/")[0] if "/projekt/" in ziel else None
                break
        if not self.basis:
            self.prozess.kill()
            sys.exit("[dienst] keine Adresse gemeldet")

    # /api/ki fragt Claude Code (eigener Prozess) - unter Last (werkzeug/pruefen.py) braucht das laenger
    def ruf(self, pfad, token=True, daten=None, art=None, kopf=None, extra=None, frist=10,
            vortrag=None):
        frage = "?vortrag=" + urllib.parse.quote(self.kennung if vortrag is None else vortrag)
        if token:
            frage += "&t=" + (self.token if token is True else token)
        if art:
            frage += "&art=" + art
        for k, w in (extra or {}).items():
            frage += "&%s=%s" % (k, urllib.parse.quote(w))
        anfrage = urllib.request.Request(
            self.basis + pfad + frage,
            data=daten.encode("utf-8") if daten is not None else None,
            method="POST" if daten is not None else "GET",
            headers=kopf or {})
        try:
            with urllib.request.urlopen(anfrage, timeout=frist) as a:
                return a.status, a.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            return e.code, ""

    def roh_art(self, art, pfad, basis=None):
        """Nur der Statuscode einer Anfrage mit dieser Methode."""
        try:
            anfrage = urllib.request.Request((basis or self.basis) + pfad, method=art,
                                             data=b"x" if art == "POST" else None)
            with urllib.request.urlopen(anfrage, timeout=10) as a:
                return a.status
        except urllib.error.HTTPError as e:
            return e.code

    def roh(self, pfad, kopf=None, basis=None):
        """Eine Adresse ohne Token und ohne Vortrag - fuer statische Dateien."""
        try:
            anfrage = urllib.request.Request((basis or self.basis) + pfad, headers=kopf or {})
            with urllib.request.urlopen(anfrage, timeout=10) as a:
                return a.status, a.read()
        except urllib.error.HTTPError as e:
            return e.code, b""

    def aus(self):
        self.prozess.terminate()


def ki_neu(d):
    code, roh = d.ruf("/api/ki", frist=40)
    return json.loads(roh) if code == 200 else {}


def main():
    profil = tempfile.mkdtemp(prefix="slidewright-profil-")
    d = Dienst(profil)
    datei = os.path.join(ORT, VORTRAG, "folien.js")
    vorher = io.open(datei, encoding="utf-8", newline="").read()
    # Der Verlaufstest legt .slidewright/ an. Gab es den Ordner vorher
    # nicht, raeumt der Prueflauf ihn hinterher wieder weg.
    spur = os.path.join(ORT, VORTRAG, ".slidewright")
    spur_vorher = os.path.isdir(spur)
    einstellungen = os.path.join(ORT, VORTRAG, "werkstatt.json")
    einst_vorher = (io.open(einstellungen, encoding="utf-8").read()
                    if os.path.isfile(einstellungen) else None)
    # Der Chat liegt seit 5b in .slidewright/chat.json - auch der wird
    # gesichert: Eine leere Datei verdeckte sonst den Chat des Nutzers
    chatdatei = os.path.join(spur, "chat.json")
    chat_vorher = (io.open(chatdatei, encoding="utf-8", newline="").read()
                   if os.path.isfile(chatdatei) else None)
    try:
        print("== Zugang")
        pruefe("ohne Token", d.ruf("/api/folien", token=False)[0], 403)
        pruefe("mit falschem Token", d.ruf("/api/folien", token="falsch")[0], 403)
        pruefe("mit richtigem Token", d.ruf("/api/folien")[0], 200)
        pruefe("fremde Herkunft",
               d.ruf("/api/folien", kopf={"Origin": "https://beispiel.invalid"})[0], 403)
        pruefe("unbekannter Endpunkt", d.ruf("/api/gibtsnicht")[0], 404)
        # Die Oberflaeche selbst braucht keinen Token
        pruefe("Oberflaeche ohne Token",
               d.ruf("/werkstatt/ui/host.js", token=False)[0], 200)

        # DNS-Rebinding: ein fremder Name im Host-Kopf
        pruefe("fremder Host an der API",
               d.ruf("/api/folien", kopf={"Host": "boese.invalid:%s" % d.basis.rsplit(":", 1)[1]})[0], 403)
        pruefe("fremder Host an statischen Dateien",
               d.roh("/kern/stil.css", kopf={"Host": "boese.invalid"})[0], 403)
        pruefe("statische Datei mit richtigem Host", d.roh("/werkstatt/ui/werkstatt.css")[0], 200)

        # Der Hauptport liefert keine Vortragsdateien: Sonst laedt sich eine
        # Folie aus der Vorschau hier neu und ist wieder dieselbe Herkunft
        # wie die Werkstatt (sicherheits-pruefer, dritte Runde)
        pruefe("Hauptport: kein Vortrag", d.roh("/projekt/index.html")[0], 404)
        pruefe("Hauptport: keine folien.js", d.roh("/projekt/folien.js")[0], 404)
        pruefe("Hauptport: auch nicht unter dem alten Namen", d.roh("/" + VORTRAG + "/index.html")[0], 404)
        pruefe("Hauptport: keine eigen.css ohne Probe", d.roh("/projekt/eigen.css")[0], 404)
        # Befund 1 des sicherheits-pruefer (5a): der rohe Pfad beginnt mit
        # /werkstatt/, der aufgeloeste liegt daneben
        for umweg in ("/werkstatt/..%2fvorlage/index.html", "/werkstatt/..%2f" + VORTRAG + "/folien.js",
                      "/werkstatt/%2e%2e/" + VORTRAG + "/folien.js", "/werkstatt/..%2fhost/lokal/werkstatt.py",
                      "/werkstatt/..%2fCLAUDE.md", "/werkstatt/..%5cCLAUDE.md", "/werkstatt/%252e%252e/CLAUDE.md",
                      "/docs/..%2fCLAUDE.md", "/werkstatt/ui/..%2f..%2fkern/vortrag.js"):
            pruefe("Hauptport: kein Umweg " + umweg, d.roh(umweg)[0], 404)
        # Seit der Bauteilbibliothek (27. November 2026) liefert der Hauptport
        # die vier Dateien aus kern/ der Werkstatt fuer die Spielflaeche -
        # aber nie eine folien.js, also laedt sich dort kein Vortrag
        pruefe("Hauptport: kern/ der Werkstatt fuer die Spielflaeche",
               [d.roh("/kern/" + n)[0] for n in ("vortrag.js", "helfer.js", "stil.css", "bauteile.js")],
               [200, 200, 200, 200])
        pruefe("... aber keine folien.js und nichts aus vorlage/ oder galerie/",
               [d.roh(a)[0] for a in ("/kern/folien.js", "/vorlage/folien.js", "/galerie/folien.js",
                                      "/kern/../vorlage/folien.js", "/kern/%2e%2e/vorlage/folien.js")],
               [404, 404, 404, 404, 404])
        with urllib.request.urlopen(d.basis + "/werkstatt/ui/schaufenster.html?bauteil=automat", timeout=10) as a:
            csp = " ".join(a.headers.get_all("Content-Security-Policy") or [])
        pruefe("die Spielflaeche laesst sich nur von der Werkstatt einbetten", "frame-ancestors 'self'" in csp, True)
        # Gestaltungsvorlagen (18. Dezember 2026)
        with urllib.request.urlopen(d.basis + "/werkstatt/ui/themaschau.html?thema=tafel", timeout=10) as a:
            csp = " ".join(a.headers.get_all("Content-Security-Policy") or [])
        pruefe("die Vorschau einer Gestaltungsvorlage: nur von der Werkstatt einzubetten", "frame-ancestors 'self'" in csp, True)
        pruefe("... und sie laedt nichts aus dem Netz",
               ("default-src 'none'" in csp, "connect-src 'none'" in csp, "sandbox allow-scripts" in csp, "https:" in csp),
               (True, True, True, False))
        pruefe("... ihre Dateien kommen", [d.roh("/werkstatt/themen/" + n)[0] for n in
                                            ("slidewright.css", "tafel.css", "skript.css", "muster.de.js", "muster.en.js")], [200] * 5)
        # Die Betrachter (30. November 2026): gerahmt ohne Herkunft, nichts
        # aus dem Netz, keine Verbindung; pdf.js mit CORS, sonst nichts
        for seite in ("/werkstatt/ui/pdfansicht.html", "/werkstatt/ui/htmlansicht.html"):
            with urllib.request.urlopen(d.basis + seite, timeout=10) as a:
                csp = " ".join(a.headers.get_all("Content-Security-Policy") or [])
            pruefe("%s: eingebettet nur von der Werkstatt, keine Verbindung, nichts aus dem Netz" % seite,
                   ("frame-ancestors 'self'" in csp, "connect-src 'none'" in csp, "default-src 'none'" in csp,
                    "https:" in csp, "frame-ancestors 'none'" in csp, "sandbox allow-scripts" in csp),
                   (True, True, True, False, False, True))
        with urllib.request.urlopen(d.basis + "/werkstatt/fremd/pdfjs/pdf.min.mjs", timeout=10) as a:
            pruefe("pdf.js: als Modul fuer die Seite ohne Herkunft (CORS *, JavaScript)",
                   (a.headers.get("Access-Control-Allow-Origin"), "javascript" in (a.headers.get("Content-Type") or "")),
                   ("*", True))
        with urllib.request.urlopen(d.basis + "/werkstatt/ui/werkstatt.js", timeout=10) as a:
            pruefe("... aber kein anderes Skript der Werkstatt mit CORS",
                   a.headers.get("Access-Control-Allow-Origin"), None)
        pruefe("Hauptport: auch nicht mit erfundener Probe",
               d.roh("/projekt/index.html?probe=geraten")[0], 404)
        try:
            with urllib.request.urlopen(d.basis + "/werkstatt/ui/index.html", timeout=10) as a:
                kopf = a.headers
            pruefe("die Werkstatt laesst sich nur von sich selbst einbetten (6d: die Huelle)",
                   "frame-ancestors 'self'" in " ".join(kopf.get_all("Content-Security-Policy") or []), True)
            pruefe("und teilt ihr Fenster mit keinem Popup",
                   kopf.get("Cross-Origin-Opener-Policy"), "same-origin")
            # Nur die Werkstatt selbst darf in die Huelle - nicht die Huelle,
            # keine Anleitung und nie eine Probe (sicherheits-pruefer, 6d)
            for seite in ("/werkstatt/ui/huelle.html", "/werkstatt/ui/werkstatt.css", "/docs/vortrag-bauen.md"):
                with urllib.request.urlopen(d.basis + seite, timeout=10) as a:
                    csp = " ".join(a.headers.get_all("Content-Security-Policy") or [])
                pruefe("... %s laesst sich nicht einbetten" % seite,
                       ("frame-ancestors 'none'" in csp, "frame-ancestors 'self'" in csp), (True, False))
        except urllib.error.HTTPError as e:
            pruefe("Werkstatt-Seite abrufbar", e.code, 200)
        pruefe("Punktordner bleiben zu (.git)", d.roh("/.git/HEAD")[0], 404)
        pruefe("Punktordner bleiben zu (.claude)", d.roh("/.claude/agents/designer.md")[0], 404)
        pruefe("Verlauf bleibt zu",
               d.roh("/projekt/.slidewright/verlauf/")[0], 404)
        pruefe("werkstatt.json geht nicht statisch hinaus",
               d.roh("/projekt/werkstatt.json")[0], 404)
        pruefe("auch nicht ueber %2e kodiert",
               d.roh("/%2egit/HEAD")[0], 404)

        print("")
        print("== Unterlagen (seit 6a: das Projekt selbst)")
        pruefe("/api/unterlagen gibt es nicht mehr: GET", d.ruf("/api/unterlagen")[0], 404)
        pruefe("... und POST", d.ruf("/api/unterlagen", daten=json.dumps({"unterlagen": []}))[0], 404)

        print("")
        print("== Einstellungen: Obergrenzen fuers Lesen (Regel 6)")
        code, roh = d.ruf("/api/einstellungen")
        g = json.loads(roh) if code == 200 else {}
        pruefe("von Haus aus keine Obergrenze", (g.get("lesen_anfrage"), g.get("lesen_bau")), (None, None))
        code, roh = d.ruf("/api/einstellungen", daten=json.dumps({"lesen_anfrage": 5000}))
        g = json.loads(roh) if code == 200 else {}
        pruefe("je Anfrage setzen, je Bau bleibt", (g.get("lesen_anfrage"), g.get("lesen_bau")), (5000, None))
        d.ruf("/api/einstellungen", daten=json.dumps({"lesen_bau": 600000}))
        g = json.loads(d.ruf("/api/einstellungen")[1])
        pruefe("je Bau setzen, je Anfrage bleibt",
               {k: g.get(k) for k in ("lesen_anfrage", "lesen_bau", "min", "max")},
               {"lesen_anfrage": 5000, "lesen_bau": 600000, "min": 1000, "max": 10000000})

        print("== Das Protokoll (28. November 2026)")
        pordner = g.get("protokoll_ordner") or ""
        pruefe("von Haus aus an, 30 Tage, im Benutzerordner",
               (g.get("protokoll"), g.get("protokoll_tage"), pordner.startswith(profil)), (True, 30, True))
        heute = os.path.join(pordner, __import__("datetime").date.today().isoformat() + ".jsonl")

        def protokoll_text():
            return io.open(heute, encoding="utf-8").read() if os.path.isfile(heute) else ""
        pruefe("der Start steht darin", '"art":"start"' in protokoll_text(), True)
        pruefe("ohne Token: nichts genommen",
               d.ruf("/api/protokoll", token=False, daten=json.dumps({"ereignisse": [{"art": "klick", "ziel": "x9"}]}))[0],
               403)
        pruefe("mit Token: genommen",
               d.ruf("/api/protokoll", daten=json.dumps({"ereignisse": [{"art": "klick", "ziel": "b-dienstprobe"},
                                                                       {"art": "start", "version": "gefaelscht"}]}))[0],
               204)
        pruefe("... der Klick steht darin, der untergeschobene Start nicht",
               ('"ziel":"b-dienstprobe"' in protokoll_text(), "gefaelscht" in protokoll_text()), (True, False))
        pruefe("kein JSON: 400", d.ruf("/api/protokoll", daten="kaputt")[0], 400)
        pruefe("ein Fehler des Dienstes steht darin, ohne Adresse und Token",
               '"art":"http_fehler"' in protokoll_text() and d.token not in protokoll_text(), True)
        pruefe("protokoll als Text: abgelehnt", d.ruf("/api/einstellungen", daten=json.dumps({"protokoll": "ja"}))[0], 400)
        g = json.loads(d.ruf("/api/einstellungen", daten=json.dumps({"protokoll": False}))[1])
        pruefe("abschalten", g.get("protokoll"), False)
        protokoll_vorher = protokoll_text()
        d.ruf("/api/protokoll", daten=json.dumps({"ereignisse": [{"art": "klick", "ziel": "b-nachher"}]}))
        pruefe("... danach kommt nichts mehr dazu", protokoll_text(), protokoll_vorher)
        pruefe("... und es ist gemerkt", json.load(io.open(os.path.join(profil, "Slidewright", "einstellungen.json"),
                                                           encoding="utf-8")).get("protokoll"), False)
        pruefe("wieder an", json.loads(d.ruf("/api/einstellungen", daten=json.dumps({"protokoll": True}))[1])
               .get("protokoll"), True)

        print("== Ausprobieren je Anfrage (28. November 2026)")
        g = json.loads(d.ruf("/api/einstellungen")[1])
        pruefe("Vorgabe 10, Grenzen 1 bis 30",
               (g.get("ausprobieren"), g.get("ausprobieren_min"), g.get("ausprobieren_max")), (10, 1, 30))
        for gut in (1, 30, 7):
            pruefe("ausprobieren %d: gesetzt" % gut, json.loads(d.ruf(
                "/api/einstellungen", daten=json.dumps({"ausprobieren": gut}))[1]).get("ausprobieren"), gut)
        for unsinn in (0, 31, "7", True, 7.5, None):
            pruefe("ausprobieren %r: abgelehnt" % (unsinn,),
                   d.ruf("/api/einstellungen", daten=json.dumps({"ausprobieren": unsinn}))[0], 400)
        pruefe("... und es bleibt 7", json.loads(d.ruf("/api/einstellungen")[1]).get("ausprobieren"), 7)
        d.ruf("/api/einstellungen", daten=json.dumps({"ausprobieren": 10}))
        for unsinn in ({"lesen_anfrage": 999}, {"lesen_anfrage": 10000001}, {"lesen_anfrage": "5000"},
                       {"lesen_anfrage": True}, {"lesen_anfrage": 5000.5}, {"andere": 1}, {}, []):
            pruefe("Unsinn abgelehnt: %s" % json.dumps(unsinn),
                   d.ruf("/api/einstellungen", daten=json.dumps(unsinn))[0], 400)
        pruefe("Grenze genau 1000 und 10 000 000 gehen",
               (d.ruf("/api/einstellungen", daten=json.dumps({"lesen_anfrage": 1000}))[0],
                d.ruf("/api/einstellungen", daten=json.dumps({"lesen_bau": 10000000}))[0]), (200, 200))
        pruefe("ohne Token: lesen und setzen abgelehnt",
               (d.ruf("/api/einstellungen", token=False)[0],
                d.ruf("/api/einstellungen", token=False, daten=json.dumps({"lesen_anfrage": None}))[0]), (403, 403))
        d.ruf("/api/einstellungen", daten=json.dumps({"lesen_anfrage": None, "lesen_bau": None}))
        pruefe("null schaltet wieder aus", json.loads(d.ruf("/api/einstellungen")[1])["lesen_anfrage"], None)
        einst_datei = os.path.join(profil, "Slidewright" if os.name == "nt" else "slidewright", "einstellungen.json")
        if os.path.isfile(einst_datei):
            pruefe("steht im Benutzerordner, nicht im Vortrag",
                   "lesen_anfrage" in io.open(einst_datei, encoding="utf-8").read() and
                   not os.path.exists(os.path.join(ORT, VORTRAG, "einstellungen.json")), True)

        print("")
        print("== Schluessel")
        # Gegen einen Wegwerfordner, damit nichts Echtes angefasst wird
        code, roh = d.ruf("/api/schluessel")
        pruefe("Stand abrufbar", code, 200)
        stand = json.loads(roh)
        pruefe("Stand nennt die Umgebungsvariable",
               stand["umgebungsname"], "ANTHROPIC_API_KEY")
        pruefe("Stand enthaelt keinen Schluesselwert",
               all(k in ("da", "quelle", "endung", "datei_da", "umgebung_da",
                         "umgebungsname", "ablage") for k in stand), True)

        erfunden = "sk-ant-pruefe-" + "x" * 40
        code, roh = d.ruf("/api/schluessel",
                          daten=json.dumps({"schluessel": erfunden}))
        pruefe("eintragen geht", code, 200)
        neu = json.loads(roh)
        pruefe("danach ist einer da", neu["da"], True)
        pruefe("nur die letzten vier Zeichen kommen zurueck",
               neu["endung"], erfunden[-4:])
        pruefe("der Wert selbst kommt NICHT zurueck",
               erfunden not in roh, True)
        pruefe("auch kein Teilstueck davon", erfunden[:20] not in roh, True)

        code, roh = d.ruf("/api/schluessel")
        pruefe("er kommt auch beim Abfragen nicht zurueck",
               erfunden not in roh, True)
        # Der Modellstand weiss jetzt, dass einer da ist - und nur das
        code, roh = d.ruf("/api/ki", frist=40)
        pruefe("Modellstand: Schluessel da, Wert nicht",
               (json.loads(roh)["schluessel"], erfunden[6:20] in roh), (True, False))
        # Das Protokoll ist ein neuer Weg nach draussen (sicherheits-pruefer, N9)
        d.ruf("/api/schluessel", daten=json.dumps({"schluessel": erfunden + " kaputt"}))
        ptext = "".join(io.open(os.path.join(profil, "Slidewright", "protokoll", n), encoding="utf-8").read()
                        for n in os.listdir(os.path.join(profil, "Slidewright", "protokoll")))
        pruefe("der Schluessel steht nicht im Protokoll, auch kein Stueck",
               (erfunden in ptext, erfunden[:20] in ptext, erfunden[-12:] in ptext, len(ptext) > 0),
               (False, False, False, True))

        pruefe("leerer Schluessel wird abgelehnt",
               d.ruf("/api/schluessel", daten=json.dumps({"schluessel": ""}))[0], 400)
        pruefe("zu kurzer wird abgelehnt",
               d.ruf("/api/schluessel", daten=json.dumps({"schluessel": "sk-x"}))[0],
               400)
        pruefe("einer mit Leerraum wird abgelehnt",
               d.ruf("/api/schluessel",
                     daten=json.dumps({"schluessel": "sk-ant-" + "y" * 30 + " z"}))[0],
               400)
        pruefe("ohne Token kein Eintragen",
               d.ruf("/api/schluessel", token=False,
                     daten=json.dumps({"schluessel": erfunden}))[0], 403)

        code, roh = d.ruf("/api/schluessel", daten=json.dumps({"loeschen": True}))
        pruefe("loeschen geht", code, 200)
        pruefe("danach ist keiner mehr da", json.loads(roh)["datei_da"], False)

        print("")
        print("== Chatverlauf")
        pruefe("Chat ohne Token", d.ruf("/api/chat", token=False)[0], 403)
        runde = {"folie": 2, "wunsch": "kuerzer", "antwort": "Gekuerzt.",
                 "ergebnis": "uebernommen", "zeit": "2026-11-23 01:00"}
        code, roh = d.ruf("/api/chat", daten=json.dumps({"chat": [runde, {"folie": "x"}]}))
        pruefe("Chat speichern, Unsinn faellt weg", (code, json.loads(roh)["chat"] if code == 200 else None),
               (200, [runde]))
        code, roh = d.ruf("/api/chat")
        pruefe("Chat laden", json.loads(roh)["chat"] if code == 200 else code, [runde])
        code, roh = d.ruf("/api/chat", daten=json.dumps({"chat": []}))
        pruefe("der Chat steht in .slidewright/, nicht in werkstatt.json",
               os.path.isfile(os.path.join(ORT, VORTRAG, ".slidewright", "chat.json")), True)
        pruefe("Chat-Unsinn wird abgelehnt", d.ruf("/api/chat", daten="[]")[0], 400)
        pruefe("Chat speichern ohne Token",
               d.ruf("/api/chat", token=False, daten=json.dumps({"chat": []}))[0], 403)

        print("")
        print("== Modell und Proben")
        # Ohne Schluessel - hier geht garantiert nichts ins Netz
        pruefe("Modellstand ohne Token", d.ruf("/api/ki", token=False)[0], 403)
        code, roh = d.ruf("/api/ki", frist=40)
        pruefe("Modellstand abrufbar", code, 200)
        ki = json.loads(roh)
        pruefe("nennt Paket, Schluessel, Modell",
               all(k in ki for k in ("paket", "schluessel", "modell")), True)
        pruefe("ohne Schluessel: keiner da", ki["schluessel"], False)
        anfrage = json.dumps({"system": "s", "nachricht": "n",
                              "schema": {"type": "object"}})
        code, roh = d.ruf("/api/ki", daten=anfrage)
        antwort = json.loads(roh) if code == 200 else {}
        pruefe("Anfrage ohne Schluessel: ruhiger Satz statt Absturz",
               (code, antwort.get("ok"), bool(antwort.get("fehler"))), (200, False, True))
        # Der Satz muss vom Modellweg kommen, nicht aus einem eigenen Fehler
        # des Dienstes ("Unerwarteter Fehler (TypeError)")
        pruefe("... und der Satz nennt den fehlenden Schluessel oder das Paket",
               bool(re.search(r"Schluessel|anthropic", antwort.get("fehler") or "")), True)
        code, roh = d.ruf("/api/ki", daten=json.dumps({"system": 1}))
        pruefe("unsinnige Anfrage wird abgelehnt",
               json.loads(roh).get("ok") if code == 200 else code, False)
        pruefe("Anfrage ohne Token", d.ruf("/api/ki", token=False, daten=anfrage)[0], 403)

        # Runden im Hintergrund (5b) - ohne Schluessel endet jede mit einem Satz
        pruefe("Runde ohne Token", d.ruf("/api/ki/runde", token=False, daten=anfrage)[0], 403)
        pruefe("Runde mit fremder Kennung", d.ruf("/api/ki/runde", vortrag="x", daten=anfrage)[0], 409)
        code, roh = d.ruf("/api/ki/runde", daten=json.dumps(
            {"system": "s", "nachricht": "n", "schema": {"type": "object"}, "lesen": True, "obergrenze": 5}))
        runde = json.loads(roh).get("runde") if code == 200 else None
        pruefe("Runde starten: eine Nummer", bool(runde), True)
        stand = {}
        for _ in range(20):
            code, roh = d.ruf("/api/ki/runde", extra={"runde": runde or "", "ab": "0"}, frist=15)
            stand = json.loads(roh) if code == 200 else {}
            if stand.get("fertig"):
                break
        pruefe("die Runde endet, ohne Schluessel mit einem Satz",
               (stand.get("fertig"), (stand.get("ergebnis") or {}).get("ok"),
                bool((stand.get("ergebnis") or {}).get("fehler"))), (True, False, True))
        pruefe("Stand einer Runde ohne Token", d.ruf("/api/ki/runde", token=False, extra={"runde": runde or ""})[0], 403)
        pruefe("eine unbekannte Runde: 404", d.ruf("/api/ki/runde", extra={"runde": "gibtsnicht"})[0], 404)
        pruefe("Stand mit fremder Kennung: 409",
               d.ruf("/api/ki/runde", vortrag="x", extra={"runde": runde or ""})[0], 409)
        pruefe("Stopp einer unbekannten Runde: 404",
               d.ruf("/api/ki/stopp", daten=json.dumps({"runde": "gibtsnicht"}))[0], 404)
        pruefe("Stopp ohne Token", d.ruf("/api/ki/stopp", token=False, daten=json.dumps({"runde": runde}))[0], 403)

        # Ganzer Vortrag (6b): Zwischenstand und README - Befunde des sicherheits-pruefer
        ablage = os.path.join(ORT, VORTRAG)
        readme = os.path.join(ablage, "README.md")
        readme_vorher = io.open(readme, encoding="utf-8", newline="").read() if os.path.isfile(readme) else None
        try:
            pruefe("Bau-Nummer CON: abgelehnt",
                   d.ruf("/api/bau", daten=json.dumps({"nr": "CON", "stand": {}}))[0], 400)
            pruefe("Bau-Nummer gueltig: abgelegt",
                   d.ruf("/api/bau", daten=json.dumps({"nr": "bprobe1", "stand": {"folien": []}}))[0], 200)
            pruefe("... und wieder gelesen", json.loads(d.ruf("/api/bau")[1])["bau"], {"folien": []})
            d.ruf("/api/bau", daten=json.dumps({"nr": "bprobe1", "stand": None}))
            if os.path.isfile(readme):
                os.remove(readme)
            pruefe("README schreiben (neu)", d.ruf("/api/readme", daten="# Eins\n")[0], 204)
            pruefe("README ueberschreiben", d.ruf("/api/readme", daten="# Zwei\n")[0], 204)
            alte = [n for n in os.listdir(os.path.join(ablage, ".slidewright", "verlauf")) if n.endswith("-readme.md")]
            pruefe("... die alte README liegt im Verlauf",
                   any(io.open(os.path.join(ablage, ".slidewright", "verlauf", n), encoding="utf-8").read() == "# Eins\n"
                       for n in alte), True)
            for n in alte:
                os.remove(os.path.join(ablage, ".slidewright", "verlauf", n))
            os.remove(readme)
            # Neue Klassen an eigen.css (28. November 2026)
            eigen = os.path.join(ablage, "eigen.css")
            eigen_vorher = io.open(eigen, encoding="utf-8", newline="").read() if os.path.isfile(eigen) else None
            try:
                code, roh = d.ruf("/api/css")
                stand = json.loads(roh)
                pruefe("eigen.css lesen: Text, Summe, bekannte Klassen",
                       code == 200 and stand["text"] == (eigen_vorher or "") and len(stand["summe"]) == 64 and
                       "buehnenbild" in stand["klassen"], True)
                css_kopf = {"Content-Type": "text/css", "X-Basis": stand["summe"]}
                pruefe("anhaengen ohne Basis: 409", d.ruf("/api/css", daten=".dienst-neu { gap: 1px; }")[0], 409)
                pruefe("anhaengen mit falscher Basis: 409",
                       d.ruf("/api/css", daten=".dienst-neu { gap: 1px; }",
                             kopf={"X-Basis": "0" * 64})[0], 409)
                code, roh = d.ruf("/api/css", daten="p { gap: 1px; }", kopf=css_kopf)
                pruefe("ein Element als Selektor: abgelehnt, mit Grund",
                       code == 200 and json.loads(roh)["ok"] is False and "nur Klassen" in roh, True)
                code, roh = d.ruf("/api/css", daten=".dienst-neu { position: absolute; top: 3px; }", kopf=css_kopf)
                pruefe("Pixelposition: abgelehnt", json.loads(roh)["ok"], False)
                pruefe("... und eigen.css unveraendert",
                       io.open(eigen, encoding="utf-8", newline="").read() if os.path.isfile(eigen) else None,
                       eigen_vorher)
                code, roh = d.ruf("/api/css", daten=".dienst-neu { display: grid; gap: 7px; }", kopf=css_kopf)
                pruefe("gute Klasse: angehaengt", (code, json.loads(roh)), (200, {"ok": True}))
                nachher = io.open(eigen, encoding="utf-8", newline="").read()
                pruefe("... die alte eigen.css steht Byte fuer Byte vorn",
                       nachher.startswith((eigen_vorher or "").rstrip("\n")) and
                       nachher.endswith(".dienst-neu { display: grid; gap: 7px; }\n"), True)
                css_alt = [n for n in os.listdir(os.path.join(ablage, ".slidewright", "verlauf")) if n.endswith("-css.css")]
                pruefe("... der alte Stand liegt im Verlauf",
                       [io.open(os.path.join(ablage, ".slidewright", "verlauf", n), encoding="utf-8",
                                newline="").read() for n in css_alt], [eigen_vorher or ""])
                pruefe("noch einmal mit der alten Basis: 409",
                       d.ruf("/api/css", daten=".dienst-zwei { gap: 1px; }", kopf=css_kopf)[0], 409)
                code, roh = d.ruf("/api/css", daten=".dienst-neu { gap: 2px; }",
                                  kopf={"X-Basis": json.loads(d.ruf("/api/css")[1])["summe"]})
                nachher2 = io.open(eigen, encoding="utf-8", newline="").read()
                pruefe("dieselbe Klasse ein zweites Mal: die Regel wird ersetzt, nicht verdoppelt (seit 18.12.)",
                       (json.loads(roh)["ok"], nachher2.count(".dienst-neu"), nachher2.endswith(".dienst-neu { gap: 2px; }\n")),
                       (True, 1, True))
                # Zuruecknehmbar wie jeder Stand (sicherheits-pruefer, M2)
                stand = [e for e in json.loads(d.ruf("/api/verlauf")[1])["verlauf"] if e["art"] == "css"]
                pruefe("beide Staende von eigen.css stehen im Verlauf", len(stand), 2)
                stand.sort(key=lambda e: e["marke"])          # der aelteste: vor dem ersten Schreiben
                unterschied = json.loads(d.ruf("/api/verlauf", extra={"marke": stand[0]["marke"]})[1])
                pruefe("... mit Unterschied zum Jetzt",
                       (unterschied.get("art"), any(z.startswith("+.dienst-neu") for z in unterschied["unterschied"])),
                       ("css", True))
                code, roh = d.ruf("/api/verlauf", daten=json.dumps({"marke": stand[0]["marke"]}))
                pruefe("... und laesst sich zuruecknehmen", (code, io.open(eigen, encoding="utf-8", newline="").read()
                                                             if os.path.isfile(eigen) else ""), (200, eigen_vorher or ""))
                pruefe("... das Zuruecknehmen hat selbst einen Stand", len([
                    e for e in json.loads(roh)["verlauf"] if e["art"] == "css"]), 3)
                for marke in ("20260101-000000-000-css", "../x-css", "20261128-120000-000-hand"):
                    pruefe("Marke %s: nicht als eigen.css" % marke,
                           d.ruf("/api/verlauf", daten=json.dumps({"marke": marke}))[0] == 400 or
                           io.open(eigen, encoding="utf-8", newline="").read() == (eigen_vorher or ""), True)
                css_alt = [n for n in os.listdir(os.path.join(ablage, ".slidewright", "verlauf")) if n.endswith("-css.css")]
                for n in css_alt:
                    os.remove(os.path.join(ablage, ".slidewright", "verlauf", n))
            finally:
                if eigen_vorher is None:
                    if os.path.isfile(eigen):
                        os.remove(eigen)
                else:
                    io.open(eigen, "w", encoding="utf-8", newline="").write(eigen_vorher)
            geheim = os.path.join(profil, "geheim.schluessel")
            io.open(geheim, "w", encoding="utf-8").write("sk-ant-api03-GEHEIM-hardlink")
            try:
                os.link(geheim, readme)
                code, roh = d.ruf("/api/readme")
                text = roh.decode("utf-8", "replace") if isinstance(roh, bytes) else roh
                pruefe("README als Hardlink auf einen Schluessel: nicht gelesen, mit Grund",
                       code == 200 and "GEHEIM" not in text and "Hardlink" in text, True)
                pruefe("... und nicht ueberschrieben", d.ruf("/api/readme", daten="# X\n")[0], 400)
                pruefe("... der Schluessel ist unveraendert", io.open(geheim, encoding="utf-8").read(),
                       "sk-ant-api03-GEHEIM-hardlink")
                os.remove(readme)
            except OSError:
                print("     (Hardlink nicht anlegbar - uebersprungen)")
            bauordner = os.path.join(ablage, ".slidewright", "bau")
            fremd = os.path.join(profil, "fremdbau")
            os.makedirs(fremd, exist_ok=True)
            io.open(os.path.join(fremd, "bfremd1.json"), "w", encoding="utf-8").write('{"geheim": "FREMD"}')
            if os.path.isdir(bauordner) and not os.listdir(bauordner):
                os.rmdir(bauordner)
            if not os.path.exists(bauordner) and subprocess.run(
                    ["cmd", "/c", "mklink", "/J", bauordner, fremd], capture_output=True).returncode == 0:
                pruefe("Zwischenstand ueber eine Junction: nicht gelesen", json.loads(d.ruf("/api/bau")[1])["bau"], None)
                os.rmdir(bauordner)
        finally:
            if readme_vorher is None:
                if os.path.isfile(readme):
                    os.remove(readme)
            else:
                io.open(readme, "w", encoding="utf-8", newline="").write(readme_vorher)
        pruefe("Stopp einer bekannten Runde", d.ruf("/api/ki/stopp", daten=json.dumps({"runde": runde}))[0], 200)
        pruefe("Stopp mit Unsinn", d.ruf("/api/ki/stopp", daten="{")[0], 404)
        code, roh = d.ruf("/api/ki/runde", daten="kein json")
        pruefe("Runde mit Unsinn: ein Satz", (code, json.loads(roh).get("ok") if code == 200 else None), (200, False))
        # Infinity nimmt json.loads an, int() wirft OverflowError - die Runde
        # muss trotzdem enden (sicherheits-pruefer 5b, N4)
        code, roh = d.ruf("/api/ki/runde", daten='{"system": "s", "nachricht": "n", "schema": {"type": "object"}, '
                                                 '"lesen": true, "obergrenze": Infinity}')
        unend = json.loads(roh).get("runde") if code == 200 else None
        stand = {}
        for _ in range(10):
            code, roh = d.ruf("/api/ki/runde", extra={"runde": unend or "", "ab": "0"}, frist=15)
            stand = json.loads(roh) if code == 200 else {}
            if stand.get("fertig"):
                break
        pruefe("obergrenze Infinity: eine Runde entsteht", bool(unend), True)
        pruefe("obergrenze Infinity: die Runde endet trotzdem", stand.get("fertig"), True)
        code, roh = d.ruf("/api/ki/runde", daten=json.dumps({"system": 1}))
        pruefe("Runde mit falscher Form: ein Satz", (code, json.loads(roh).get("ok") if code == 200 else None), (200, False))

        # Der Weg zum Modell: umstellbar, gemerkt im Benutzerordner. Hier
        # wird nur umgestellt, nie ueber das Abo gesendet.
        pruefe("Vorgabe ist der API-Weg", ki.get("weg"), "api")
        wege = [w["weg"] for w in ki.get("wege", [])]
        pruefe("der API-Weg steht immer in der Liste", "api" in wege, True)
        pruefe("Weg umstellen ohne Token",
               d.ruf("/api/kiweg", token=False, daten=json.dumps({"weg": "api"}))[0], 403)
        pruefe("unbekannter Weg wird abgelehnt",
               d.ruf("/api/kiweg", daten=json.dumps({"weg": "irgendwas"}))[0], 400)
        pruefe("Unsinn statt JSON wird abgelehnt", d.ruf("/api/kiweg", daten="{")[0], 400)
        if "abo" in wege:
            code, roh = d.ruf("/api/kiweg", daten=json.dumps({"weg": "abo"}))
            pruefe("auf das Abo umstellen", (code, json.loads(roh).get("weg") if code == 200 else None),
                   (200, "abo"))
            stand_abo = json.loads(d.ruf("/api/ki", frist=40)[1])
            pruefe("der Stand nennt danach den Abo-Weg",
                   (stand_abo.get("weg"), "Abo" in (stand_abo.get("ziel") or "")), ("abo", True))
            gemerkt = os.path.join(profil, "Slidewright" if os.name == "nt" else "slidewright", "einstellungen.json")
            pruefe("die Wahl ist im Benutzerordner gemerkt",
                   os.path.isfile(gemerkt) and json.load(open(gemerkt, encoding="utf-8")).get("modellweg"),
                   "abo")
            code, roh = d.ruf("/api/kiweg", daten=json.dumps({"weg": "api"}))
            pruefe("zurueck auf den API-Weg", json.loads(roh).get("weg") if code == 200 else code, "api")
            # Anmeldung bei Claude Code: nur lesen und Unsinn abweisen - hier
            # wird nie wirklich an- oder abgemeldet
            pruefe("Anmeldestand ohne Token", d.ruf("/api/abo", token=False)[0], 403)
            code, roh = d.ruf("/api/abo")
            abo = json.loads(roh) if code == 200 else {}
            pruefe("Anmeldestand: nur die verabredeten Felder",
                   (code, set(abo)), (200, {"angemeldet", "art", "ablauf", "laeuft", "lesbar"}))
            pruefe("... und keine E-Mail-Adresse", "@" in roh, False)
            pruefe("der Modellstand nennt die Anmeldung mit", "abo" in ki_neu(d), True)
            pruefe("an-/abmelden ohne Token",
                   d.ruf("/api/abo", token=False, daten=json.dumps({"tun": "abmelden"}))[0], 403)
            pruefe("unbekannte Handlung wird abgelehnt",
                   d.ruf("/api/abo", daten=json.dumps({"tun": "passwort", "wert": "x"}))[0], 400)
            pruefe("Unsinn statt JSON wird abgelehnt (Anmeldung)", d.ruf("/api/abo", daten="[")[0], 400)
        else:
            print("     (Claude Code nicht installiert - Abo-Weg nicht geprueft)")
        # Codex: dasselbe, nur umstellen und lesen - nie senden, nie anmelden
        if "codex" in wege:
            code, roh = d.ruf("/api/kiweg", daten=json.dumps({"weg": "codex"}))
            pruefe("auf Codex umstellen", (code, json.loads(roh).get("weg") if code == 200 else None),
                   (200, "codex"))
            stand_cx = json.loads(d.ruf("/api/ki", frist=40)[1])
            pruefe("der Stand nennt danach Codex",
                   (stand_cx.get("weg"), "Codex" in (stand_cx.get("ziel") or "")), ("codex", True))
            code, roh = d.ruf("/api/kiweg", daten=json.dumps({"weg": "api"}))
            pruefe("zurueck auf den API-Weg (von Codex)", json.loads(roh).get("weg") if code == 200 else code, "api")
            pruefe("Codex-Anmeldestand ohne Token", d.ruf("/api/codex", token=False)[0], 403)
            code, roh = d.ruf("/api/codex")
            cx = json.loads(roh) if code == 200 else {}
            pruefe("Codex-Anmeldestand: nur die verabredeten Felder",
                   (code, set(cx)), (200, {"angemeldet", "art", "ablauf", "laeuft", "lesbar"}))
            pruefe("... und keine E-Mail-Adresse (Codex)", "@" in roh, False)
            pruefe("Codex: unbekannte Handlung wird abgelehnt",
                   d.ruf("/api/codex", daten=json.dumps({"tun": "passwort", "wert": "x"}))[0], 400)
        else:
            pruefe("ohne Codex: umstellen abgelehnt",
                   d.ruf("/api/kiweg", daten=json.dumps({"weg": "codex"}))[0], 400)
            pruefe("ohne Codex: kein Anmeldestand", d.ruf("/api/codex")[0], 404)
        # Antigravity CLI (seit 0.18.0): umstellen und lesen - nie senden, nie anmelden
        if "agy" in wege:
            code, roh = d.ruf("/api/kiweg", daten=json.dumps({"weg": "agy"}))
            pruefe("auf Antigravity umstellen", (code, json.loads(roh).get("weg") if code == 200 else None),
                   (200, "agy"))
            stand_ag = json.loads(d.ruf("/api/ki", frist=60)[1])
            pruefe("der Stand nennt danach die Antigravity CLI",
                   (stand_ag.get("weg"), "Antigravity" in (stand_ag.get("ziel") or "")), ("agy", True))
            code, roh = d.ruf("/api/kiweg", daten=json.dumps({"weg": "api"}))
            pruefe("zurueck auf den API-Weg (von Antigravity)", json.loads(roh).get("weg") if code == 200 else code, "api")
            pruefe("Antigravity-Anmeldestand ohne Token", d.ruf("/api/agy", token=False)[0], 403)
            code, roh = d.ruf("/api/agy", frist=60)
            ag = json.loads(roh) if code == 200 else {}
            pruefe("Antigravity-Anmeldestand: nur die verabredeten Felder",
                   (code, set(ag)), (200, {"angemeldet", "art", "ablauf", "laeuft", "lesbar", "rahmen", "frei_ab"}))
            pruefe("... und keine E-Mail-Adresse (Antigravity)", "@" in roh, False)
            pruefe("Antigravity: unbekannte Handlung wird abgelehnt",
                   d.ruf("/api/agy", daten=json.dumps({"tun": "passwort", "wert": "x"}))[0], 400)
        else:
            pruefe("ohne agy: umstellen abgelehnt",
                   d.ruf("/api/kiweg", daten=json.dumps({"weg": "agy"}))[0], 400)
            pruefe("ohne agy: kein Anmeldestand", d.ruf("/api/agy")[0], 404)

        probe_text = "/* probe */ " + vorher
        code, roh = d.ruf("/api/probe", daten=probe_text)
        pruefe("Probe ablegen", code, 200)
        url = json.loads(roh)["url"] if code == 200 else ""
        teile = urllib.parse.urlsplit(url)
        js = teile.path.rsplit("/", 1)[0] + "/folien.js?" + teile.query
        code, inhalt = d.roh(js)
        pruefe("die Probe kommt statt der folien.js",
               (code, inhalt.decode("utf-8") == probe_text), (200, True))
        pruefe("die Probe-Adresse traegt keinen Token",
               "t=" in teile.query or d.token in url, False)
        falsch = re.sub(r"probe=[^&]+", "probe=gibtsnicht", js)
        pruefe("erfundene Probe", d.roh(falsch)[0], 404)

        # Jede Adresse mit ?probe= kommt mit der engen CSP - auch die
        # Schreibweisen, die frueher ohne sie durchgingen
        def csp(pfad):
            try:
                with urllib.request.urlopen(d.basis + pfad, timeout=10) as a:
                    return a.status, "connect-src 'none'" in (a.headers.get("Content-Security-Policy") or "")
            except urllib.error.HTTPError as e:
                return e.code, False
        probe_frage = "?" + teile.query
        pruefe("Probe-Seite traegt die CSP", csp(teile.path + probe_frage), (200, True))
        pruefe("auch als INDEX.HTML", csp(teile.path.replace("index.html", "INDEX.HTML") + probe_frage),
               (200, True))
        pruefe("auch als Ordneradresse", csp(teile.path.replace("index.html", "") + probe_frage),
               (200, True))
        pruefe("auch die Probe-folien.js", csp(js), (200, True))
        pruefe("ohne ?probe keine CSP (die Vorschau braucht sie nicht)",
               csp(teile.path)[1], False)
        pruefe("keine Ordnerlisten", d.roh("/kern/")[0], 404)

        print("")
        print("== Vorschau auf eigenem Port")
        vb = d.vorschau_basis
        pruefe("die Vorschau hat einen eigenen Port",
               bool(vb) and vb != d.basis, True)

        def vor_port(basis, pfad):
            try:
                with urllib.request.urlopen(basis + pfad, timeout=10) as a:
                    return a.status
            except urllib.error.HTTPError as e:
                return e.code

        def vor(pfad, kopf=None, daten=None):
            try:
                anfrage = urllib.request.Request(vb + pfad, headers=kopf or {},
                                                 data=daten, method="POST" if daten else "GET")
                with urllib.request.urlopen(anfrage, timeout=10) as a:
                    return a.status
            except urllib.error.HTTPError as e:
                return e.code
            except (urllib.error.URLError, OSError) as e:
                return "abgebrochen (%s)" % type(e).__name__
        pruefe("liefert den Vortrag aus", vor(d.vorschau[len(vb):]), 200)
        # Wer nur den Port erraet, bekommt nichts (offen seit 5a, geschlossen mit 6d)
        nur_port = re.match(r"http://127\.0\.0\.1:\d+", vb).group(0)
        geheim = vb[len(nur_port) + 1:]
        pruefe("die Vorschau hat einen geheimen ersten Pfadteil", len(geheim) >= 20, True)
        for ohne in ("/projekt/index.html", "/projekt/folien.js", "/kern/vortrag.js",
                     "/" + geheim[:-1] + "/projekt/folien.js", "/" + geheim + "x/projekt/folien.js",
                     "/" + geheim.upper() + "/projekt/folien.js", "/x/" + geheim + "/projekt/folien.js",
                     "/" + geheim, "/" + geheim + "/"):
            pruefe("ohne das richtige Geheimnis: nichts (%s)" % ohne.replace(geheim, "<g>").replace(
                geheim[:-1], "<g ohne letztes>").replace(geheim.upper(), "<G>")[:40],
                   vor_port(nur_port, ohne), 404)
        pruefe("und kern/", vor("/kern/vortrag.js"), 200)
        pruefe("aber keine API", vor("/api/folien?t=" + d.token + "&vortrag=" + d.kennung), 404)
        pruefe("keine Werkstatt", vor("/werkstatt/ui/index.html"), 404)
        pruefe("kein host.js", vor("/werkstatt/ui/host.js"), 404)
        pruefe("keine Proben", vor("/projekt/folien.js?probe=x"), 404)
        pruefe("kein POST", vor("/projekt/folien.js", daten=b"x"), 405)
        pruefe("nichts unter dem alten Namen", vor("/" + VORTRAG + "/index.html"), 404)
        pruefe("kern/ fuer Vortraege, die ../kern/ laden", vor("/kern/vortrag.js"), 200)
        pruefe("aber nichts neben kern/", vor("/kern/../werkstatt/ui/index.html"), 404)
        # Befund 4: ein NUL beendete die Verbindung ohne Antwort
        pruefe("NUL im Pfad: 404 statt abgebrochener Verbindung", vor("/projekt/index.html%00.txt"), 404)
        pruefe("Doppelpunkt (Datenstrom): 404", vor("/projekt/index.html::$DATA"), 404)
        pruefe("Punktordner auch hier zu", vor("/.git/HEAD"), 404)
        # 6a: Ein Vortrag in der Projektwurzel - daneben liegen Unterlagen.
        # Hinaus gehen nur Webdateien direkt darin, und kern/
        pruefe("Wurzel-Ablage: eine .js direkt darin geht", vor("/projekt/bilder.js"), 200)
        pruefe("Wurzel-Ablage: eigen.css geht", vor("/projekt/eigen.css"), 200)
        pruefe("Wurzel-Ablage: eine .json nicht", vor("/projekt/werkstatt.json"), 404)
        unterlage = os.path.join(ORT, VORTRAG, "skript-pruefe-dienst")
        os.makedirs(unterlage, exist_ok=True)
        try:
            io.open(os.path.join(unterlage, "kapitel.md"), "w").write("GEHEIM")
            io.open(os.path.join(unterlage, "code.js"), "w").write("GEHEIM")
            io.open(os.path.join(ORT, VORTRAG, "notiz-pruefe-dienst.md"), "w").write("GEHEIM")
            pruefe("Wurzel-Ablage: eine Unterlage .md daneben nicht", vor("/projekt/notiz-pruefe-dienst.md"), 404)
            # Befund 6a: Web-Endung heisst nicht Vortrag
            io.open(os.path.join(ORT, VORTRAG, "loesung-pruefe-dienst.html"), "w").write("GEHEIM")
            os.makedirs(os.path.join(ORT, VORTRAG, "abgabe-pruefe-dienst.html"), exist_ok=True)
            io.open(os.path.join(ORT, VORTRAG, "abgabe-pruefe-dienst.html", "index.html"), "w").write("GEHEIM")
            pruefe("Wurzel-Ablage: eine Unterlage .html daneben nicht", vor("/projekt/loesung-pruefe-dienst.html"), 404)
            pruefe("... auch nicht in anderer Schreibweise", vor("/projekt/LOESUNG-PRUEFE-DIENST.HTML"), 404)
            pruefe("... und kein Ordner mit Web-Endung", vor("/projekt/abgabe-pruefe-dienst.html/"), 404)
            pruefe("Wurzel-Ablage: nichts aus einem Unterordner", vor("/projekt/skript-pruefe-dienst/kapitel.md"), 404)
            pruefe("... auch keine .js darin", vor("/projekt/skript-pruefe-dienst/code.js"), 404)
            pruefe("... und keine Ordnerliste", vor("/projekt/skript-pruefe-dienst/"), 404)
        finally:
            shutil.rmtree(unterlage, ignore_errors=True)
            os.remove(os.path.join(ORT, VORTRAG, "notiz-pruefe-dienst.md"))
            for rest in ("loesung-pruefe-dienst.html",):
                if os.path.exists(os.path.join(ORT, VORTRAG, rest)):
                    os.remove(os.path.join(ORT, VORTRAG, rest))
            shutil.rmtree(os.path.join(ORT, VORTRAG, "abgabe-pruefe-dienst.html"), ignore_errors=True)
        pruefe("fremder Host auch hier", vor("/kern/vortrag.js", kopf={"Host": "boese.invalid"}), 403)

        # Der Probelauf: eigener Chrome ohne Netz, Befund und Bild zurueck
        nr = json.loads(d.ruf("/api/probe", daten=vorher)[1])["probe"]
        # Die Probe-Seite gibt ihren Stylesheets ?probe= mit - sonst lief
        # jeder Probelauf ohne stil.css und mass eine Folie ohne Stil
        code, seite = d.roh("/projekt/index.html?probe=" + nr)
        with urllib.request.urlopen(d.basis + "/projekt/index.html?probe=" + nr, timeout=10) as a:
            csp = " ".join(a.headers.get_all("Content-Security-Policy") or [])
        pruefe("eine Probe laesst sich nie einbetten, auch nicht von der Werkstatt (6d)",
               ("frame-ancestors 'none'" in csp, "frame-ancestors 'self'" in csp), (True, False))
        pruefe("Probe-Seite: stil.css und eigen.css tragen die Probe",
               (code, b"../kern/stil.css?probe=" + nr.encode() in seite, b'href="eigen.css?probe=' + nr.encode() in seite),
               (200, True, True))
        pruefe("... und kommen damit auf dem Hauptport",
               (d.roh("/kern/stil.css?probe=" + nr)[0], d.roh("/projekt/eigen.css?probe=" + nr)[0]), (200, 200))
        pruefe("... ohne Probe weiterhin keine Projektdatei", d.roh("/projekt/eigen.css")[0], 404)
        pruefe("... Verweise ins Netz bleiben unveraendert", b"fonts.googleapis.com/css2?family=Inter" in seite and
               b"display=swap?probe" not in seite, True)
        code, roh = d.ruf("/api/probelauf", extra={"probe": nr, "folie": "2"})
        lauf = json.loads(roh) if code == 200 else {}
        pruefe("Probelauf liefert einen Befund je Folie",
               (lauf.get("ok"), len(lauf.get("befunde") or [])),
               (True, len(re.findall(r"folien\.push\(", vorher))))
        pruefe("und ein Bild der Folie",
               (lauf.get("bild") or "").startswith("data:image/png;base64,iVBOR"), True)
        pruefe("Probelauf ohne Token",
               d.ruf("/api/probelauf", token=False, extra={"probe": nr, "folie": "1"})[0], 403)
        code, roh = d.ruf("/api/probelauf", extra={"probe": "gibtsnicht", "folie": "1"})
        pruefe("Probelauf einer erfundenen Probe", json.loads(roh).get("ok"), False)

        # Die Reiter (6d): dieselben Tueren wie jeder andere Aufruf
        pruefe("Reiter ohne Token", d.ruf("/api/reiter", token=False)[0], 403)
        pruefe("Reiter mit fremder Herkunft",
               d.ruf("/api/reiter", kopf={"Origin": "https://beispiel.invalid"})[0], 403)
        code, roh = d.ruf("/api/reiter")
        liste = json.loads(roh) if code == 200 else {}
        pruefe("Reiter: der offene Vortrag, mit eigener Vorschau",
               [(r["kennung"], "&v=" in r["adresse"]) for r in liste.get("reiter") or []], [(d.kennung, True)])
        for falsch in ("..", "../vorlage", "C:/Windows", "kern", ".slidewright", "gibtsnicht"):
            code, roh = d.ruf("/api/reiter", daten=json.dumps({"tun": "auf", "rel": falsch}))
            pruefe("Reiter auf %r: abgelehnt" % falsch, "kennung" in (json.loads(roh) if code == 200 else {}), False)
        code, _ = d.ruf("/api/reiter", daten=json.dumps({"tun": "zu", "kennung": "erfunden"}))
        pruefe("einen erfundenen Reiter schliessen: 409", code, 409)

        # Ein Vorschlag, der einen Download ausloest, darf nichts in den
        # Downloads-Ordner des Nutzers legen
        name = "slidewright-pruefe-%d.txt" % os.getpid()
        ziel = os.path.join(os.path.expanduser("~"), "Downloads", name)
        laden = vorher.replace("folien.push({", "(function(){ try { var a = document.createElement('a');"
                               " a.href = URL.createObjectURL(new Blob(['x'])); a.download = '%s';"
                               " document.body.appendChild(a); a.click(); } catch (e) {} })();\nfolien.push({"
                               % name, 1)
        nr = json.loads(d.ruf("/api/probe", daten=laden)[1])["probe"]
        import time
        t0 = time.time()
        d.ruf("/api/probelauf", extra={"probe": nr, "folie": "1"}, frist=200)
        print("     (Probelauf mit Download: %.0f s)" % (time.time() - t0))
        gelandet = os.path.isfile(ziel)
        if gelandet:
            os.remove(ziel)
        pruefe("ein Download aus dem Probelauf landet nicht in ~/Downloads", gelandet, False)
        pruefe("eine Probe gilt fuer genau einen Probelauf - danach ist sie weg",
               "gibt es nicht" in d.ruf("/api/probelauf", extra={"probe": nr, "folie": "1"}, frist=60)[1], True)
        pruefe("die echte folien.js bleibt, wie sie ist",
               io.open(datei, encoding="utf-8", newline="").read() == vorher, True)
        pruefe("Probe ablegen ohne Token",
               d.ruf("/api/probe", token=False, daten=probe_text)[0], 403)

        print("")
        print("== Lage")
        code, roh = d.ruf("/api/lage")
        pruefe("Lage abrufbar", code, 200)
        lage = json.loads(roh)
        pruefe("nennt die Kennung des Projekts", lage["vortrag"], d.kennung)
        pruefe("und seinen Namen", lage["name"], VORTRAG)
        pruefe("nennt die Vorschauadresse - auf dem zweiten Port",
               lage["vorschau"], d.vorschau_basis + "/projekt/index.html")
        pruefe("die Vorlage hat die Bauteile der Werkstatt (Fahrplan 7)", lage.get("bauteile"), "aktuell")
        pruefe("... und ihr kern/ ist aktuell (7c)", lage.get("kern"), "aktuell")
        code, roh_k = d.ruf("/api/kern", daten="")
        pruefe("kern/ aktualisieren bei aktuellem Stand: schreibt nichts",
               (code, json.loads(roh_k or "{}").get("geschrieben")), (200, []))
        pruefe("... ohne Token: abgelehnt", d.ruf("/api/kern", token="falsch", daten="")[0], 403)
        pruefe("... mit fremder Kennung: 409", d.ruf("/api/kern", daten="", vortrag="fremd")[0], 409)
        if KOPIE:
            # Ein Altbestand mit ../kern/ ohne die Ladezeile: einmal echt ueber
            # HTTP aktualisieren, im Verlauf sehen, zuruecknehmen
            os.makedirs(os.path.join(ORT, "kern"), exist_ok=True)
            shutil.copyfile(os.path.join(WURZEL, "kern", "bauteile.js"), os.path.join(ORT, "kern", "bauteile.js"))
            index = os.path.join(ORT, VORTRAG, "index.html")
            with open(index, "rb") as f:
                index_vorher = f.read()
            index_alt = index_vorher.replace(b"'../kern/bauteile.js', ", b"")
            with open(index, "wb") as f:
                f.write(index_alt)
            lage_k = json.loads(d.ruf("/api/lage")[1])
            pruefe("ohne Ladezeile: veraltet, und die Lage nennt, was ersetzt wuerde",
                   (lage_k.get("kern"), lage_k.get("kernDateien")), ("veraltet", ["index.html"]))
            code, roh_k = d.ruf("/api/kern", daten="")
            antwort = json.loads(roh_k or "{}")
            with open(index, "rb") as f:
                pruefe("POST /api/kern schreibt die Ladezeile, danach aktuell",
                       (antwort.get("geschrieben"), antwort.get("kern"), f.read() == index_vorher),
                       (["index.html"], "aktuell", True))
            kern_marken = [e["marke"] for e in antwort.get("verlauf", []) if e.get("art") == "kern"]
            pruefe("... und der alte Stand steht im Verlauf", len(kern_marken), 1)
            if kern_marken:
                code, roh_v = d.ruf("/api/verlauf", extra={"marke": kern_marken[0]})
                pruefe("der Verlauf zeigt je Datei, was zurueckginge",
                       (code, json.loads(roh_v).get("unterschied")),
                       (200, ["~ index.html: wird zurueckgesetzt"]))
                code, _ = d.ruf("/api/verlauf", daten=json.dumps({"marke": kern_marken[0]}))
                with open(index, "rb") as f:
                    pruefe("zuruecknehmen ueber den Verlauf: die index.html wie vorher",
                           (code, f.read() == index_alt), (200, True))
            # Zwei zugleich: einer schreibt, der andere findet nichts mehr zu tun
            import threading
            ergebnisse = []
            faeden = [threading.Thread(target=lambda: ergebnisse.append(
                json.loads(d.ruf("/api/kern", daten="")[1] or "{}").get("geschrieben"))) for _ in range(2)]
            for t in faeden:
                t.start()
            for t in faeden:
                t.join()
            pruefe("zwei POST /api/kern zugleich: genau einer schreibt",
                   sorted(map(len, [e or [] for e in ergebnisse])), [0, 1])
        code, roh_bt = d.roh("/kern/bauteile.js")
        pruefe("der Hauptport liefert die eigene bauteile.js - die Beschreibungen kommen nur daher",
               (code, b"window.BAUTEIL" in roh_bt), (200, True))
        pruefe("... aus derselben Datei wie die Spielflaeche: der Text der Werkstatt",
               roh_bt == open(os.path.join(WURZEL, "kern", "bauteile.js"), "rb").read(), True)

        print("")
        print("== Schreibweg")
        pruefe("gueltige folien.js", d.ruf("/api/folien", daten=vorher)[0], 204)
        pruefe("kaputte folien.js",
               d.ruf("/api/folien", daten="folien.push({ titel: 'x' ")[0], 400)
        pruefe("leere folien.js", d.ruf("/api/folien", daten="  ")[0], 400)
        import hashlib
        summe = hashlib.sha256(vorher.encode("utf-8")).hexdigest()
        pruefe("auf dem Stand der Platte gerechnet (X-Basis): geht durch",
               d.ruf("/api/folien", daten=vorher, kopf={"X-Basis": summe})[0], 204)
        anders = vorher.replace("folien.push({", "folien.push({ kurz: 'basis',", 1)
        pruefe("auf einem anderen Stand gerechnet: 409, nichts geschrieben (sicherheits-pruefer, 6c)",
               d.ruf("/api/folien", daten=anders, kopf={"X-Basis": "0" * 64})[0], 409)
        pruefe("... die Datei ist unveraendert", d.ruf("/api/folien")[1] == vorher, True)

        print("")
        print("== Verlauf")
        geaendert = vorher.replace("folien.push({",
                                   "folien.push({\n    kurz: 'xyz',", 1)
        pruefe("Aenderung geht durch", d.ruf("/api/folien", daten=geaendert)[0], 204)
        eintraege = json.loads(d.ruf("/api/verlauf")[1])["verlauf"]
        pruefe("es gibt einen Schnappschuss", len(eintraege) >= 1, True)
        pruefe("er traegt den Grund aus der Anfrage",
               eintraege[0]["grund"], "hand")

        marke = eintraege[0]["marke"]
        unterschied = json.loads(
            d.ruf("/api/verlauf", extra={"marke": marke})[1])["unterschied"]
        pruefe("Unterschied zeigt die neue Zeile",
               any(z.startswith("+") and "kurz: 'xyz'" in z for z in unterschied),
               True)
        pruefe("und nennt die Stelle",
               any(z.startswith("@@") for z in unterschied), True)

        # Zweimal dasselbe schreiben darf die Liste nicht aufblaehen
        anzahl = len(eintraege)
        d.ruf("/api/folien", daten=geaendert)
        pruefe("derselbe Text legt nichts Neues weg",
               len(json.loads(d.ruf("/api/verlauf")[1])["verlauf"]), anzahl)

        pruefe("abgelehnte Aenderung legt nichts weg",
               d.ruf("/api/folien", daten="kaputt {")[0] == 400 and
               len(json.loads(d.ruf("/api/verlauf")[1])["verlauf"]) == anzahl,
               True)

        code, roh = d.ruf("/api/verlauf", daten=json.dumps({"marke": marke}))
        pruefe("zuruecknehmen geht", code, 200)
        pruefe("der alte Stand steht wieder in der Datei",
               io.open(datei, encoding="utf-8", newline="").read() == vorher, True)
        pruefe("das Zuruecknehmen ist selbst weggelegt",
               any(e["grund"] == "zurueck" for e in json.loads(roh)["verlauf"]), True)
        pruefe("erfundene Marke wird abgewiesen",
               d.ruf("/api/verlauf", daten=json.dumps({"marke": "../../weg"}))[0],
               400)
        pruefe("Unterschied zu erfundener Marke wird abgewiesen",
               d.ruf("/api/verlauf", extra={"marke": ".."})[0], 400)
        pruefe("zuruecknehmen ohne Objekt wird abgewiesen",
               d.ruf("/api/verlauf", daten="[1]")[0], 400)

        print("")
        print("== Fehlerwege: ein ruhiges Nein statt eines Absturzes")
        # Jeder Endpunkt mit einem Vortragsnamen, den es nicht gibt oder der
        # aus dem Ordner hinaus will
        for name in ("gibtsnicht", "../kern", ".slidewright", "a/b", "", VORTRAG):
            for pfad in ("/api/folien", "/api/chat", "/api/verlauf", "/api/lage",
                         "/api/export", "/api/probelauf"):
                pruefe("GET %s mit fremder Kennung %r: 409" % (pfad, name),
                       d.ruf(pfad, vortrag=name)[0], 409)
        for pfad, daten in (("/api/folien", vorher), ("/api/chat", json.dumps({"chat": []})),
                            ("/api/verlauf", json.dumps({"marke": "x"})),
                            ("/api/probe", "x")):
            pruefe("POST %s mit fremder Kennung: 409" % pfad,
                   d.ruf(pfad, vortrag="../kern", daten=daten)[0], 409)
        pruefe("POST an einen unbekannten Endpunkt: 404", d.ruf("/api/gibtsnicht", daten="{}")[0], 404)
        pruefe("GET an einen unbekannten Endpunkt: 404", d.ruf("/api/gibtsnicht")[0], 404)
        pruefe("POST ausserhalb von /api/: 404", d.ruf("/werkstatt/ui/index.html", daten="x")[0], 404)
        pruefe("Dateidialog mit unbekannter Art: 400", d.ruf("/api/waehlen", art="quatsch")[0], 400)
        pruefe("Chat: kein JSON", d.ruf("/api/chat", daten="{")[0], 400)
        pruefe("Chat: chat ist keine Liste", d.ruf("/api/chat", daten=json.dumps({"chat": "x"}))[0], 400)
        pruefe("Schluessel: Liste statt Objekt", d.ruf("/api/schluessel", daten="[]")[0], 400)
        pruefe("Schluessel: kein JSON", d.ruf("/api/schluessel", daten="{")[0], 400)
        code, roh = d.ruf("/api/ki", daten="kein json")
        pruefe("Modell: kein JSON gibt einen Satz",
               (code, json.loads(roh).get("ok") if code == 200 else None), (200, False))
        code, roh = d.ruf("/api/ki", daten="[1, 2]")
        pruefe("Modell: Liste statt Objekt gibt einen Satz",
               (code, json.loads(roh).get("ok") if code == 200 else None), (200, False))
        code, roh = d.ruf("/api/probelauf", extra={"probe": "gibtsnicht"})
        pruefe("Probelauf einer Probe, die es nicht gibt",
               (code, json.loads(roh).get("ok") if code == 200 else None), (200, False))
        code, roh = d.ruf("/api/probelauf", extra={"probe": "x", "folie": "keine zahl"})
        pruefe("Probelauf mit unsinniger Foliennummer",
               (code, json.loads(roh).get("ok") if code == 200 else None), (200, False))
        pruefe("Weg: kein JSON", d.ruf("/api/kiweg", daten="{")[0], 400)
        pruefe("Ordner ohne index.html: keine Liste, 404", d.roh("/werkstatt/")[0], 404)
        pruefe("Vorschau-Port: HEAD wird abgelehnt",
               d.roh_art("HEAD", "/projekt/index.html", basis=d.vorschau_basis), 405)
        pruefe("Vorschau-Port: POST wird abgelehnt",
               d.roh_art("POST", "/projekt/index.html", basis=d.vorschau_basis), 405)
    finally:
        # Immer zurueckstellen, auch wenn oben etwas geworfen hat
        io.open(datei, "w", encoding="utf-8", newline="").write(vorher)
        if einst_vorher is None:
            if os.path.isfile(einstellungen):
                os.remove(einstellungen)
        else:
            io.open(einstellungen, "w", encoding="utf-8",
                    newline="").write(einst_vorher)
        if chat_vorher is None:
            if os.path.isfile(chatdatei):
                os.remove(chatdatei)
        else:
            io.open(chatdatei, "w", encoding="utf-8", newline="").write(chat_vorher)
        if not spur_vorher:
            shutil.rmtree(spur, ignore_errors=True)
        d.aus()
        shutil.rmtree(profil, ignore_errors=True)

    jetzt = io.open(datei, encoding="utf-8", newline="").read()
    pruefe("folien.js steht wieder wie vorher", jetzt == vorher, True)
    pruefe("werkstatt.json steht wieder wie vorher",
           os.path.isfile(einstellungen) == (einst_vorher is not None), True)
    pruefe("chat.json steht wieder wie vorher",
           (io.open(chatdatei, encoding="utf-8", newline="").read() if os.path.isfile(chatdatei) else None)
           == chat_vorher, True)

    extern_pruefen()

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler
                          else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


def extern_pruefen():
    """Ein Vortrag ausserhalb der Wurzel, in einem Wegwerfordner gebaut.

    Frueher ging sein ganzer Elternordner unter /extern/ hinaus, damit ein
    ../gemeinsam/ gefunden wurde - im Zweifel "Dokumente". Jetzt wird nur
    der Ordner des Projekts ausgeliefert, und ../kern/ zeigt auf das kern/
    der Werkstatt. Der Nachbar und der Schluessel im Elternordner bleiben
    draussen.
    """
    global fehler
    print("")
    print("== Vortrag ausserhalb der Wurzel")
    arbeit = tempfile.mkdtemp(prefix="slidewright-extern-")
    try:
        eltern = os.path.join(arbeit, "woanders")
        vortrag = os.path.join(eltern, "fremd")
        os.makedirs(os.path.join(eltern, "gemeinsam"))
        os.makedirs(vortrag)
        io.open(os.path.join(eltern, "gemeinsam", "motor.js"), "w",
                encoding="utf-8").write("var motor = 1;\n")
        io.open(os.path.join(vortrag, "index.html"), "w", encoding="utf-8").write(
            "<!doctype html><meta charset='utf-8'>"
            "<script src='../kern/vortrag.js'></script>")
        io.open(os.path.join(vortrag, "folien.js"), "w",
                encoding="utf-8", newline="\n").write("folien.push({ titel: 'A' });\n")

        # Das Benutzerprofil liegt im Elternordner - wie bei einem Vortrag
        # direkt unter C:\Users\<name>. Der Schluessel darunter darf nie
        # hinausgehen.
        profil = os.path.join(eltern, "Profil")
        os.makedirs(os.path.join(profil, "Slidewright"))
        io.open(os.path.join(profil, "Slidewright", "anthropic.schluessel"), "w",
                encoding="utf-8").write("sk-ant-pruefe-extern-" + "w" * 30)
        d = None
        try:
            d = Dienst(profil, vortrag)
            code, roh = d.ruf("/api/lage")
            pruefe("Lage abrufbar", code, 200)
            lage = json.loads(roh)
            pruefe("der Name ist der Ordnername", lage["name"], "fremd")
            pruefe("die Vorschau zeigt unter /projekt/",
                   lage["vorschau"], d.vorschau_basis + "/projekt/index.html")

            pruefe("folien.js lesbar", d.ruf("/api/folien")[0], 200)
            pruefe("schreiben geht",
                   d.ruf("/api/folien",
                         daten="folien.push({ titel: 'B' });\n")[0], 204)
            pruefe("und ist angekommen",
                   io.open(os.path.join(vortrag, "folien.js"),
                           encoding="utf-8").read().find("'B'") > 0, True)

            vb = d.vorschau_basis
            pruefe("index.html wird ausgeliefert (Vorschau-Port)",
                   d.roh("/projekt/index.html", basis=vb)[0], 200)
            pruefe("../kern/ findet das kern/ der Werkstatt",
                   d.roh("/kern/vortrag.js", basis=vb)[0], 200)
            pruefe("der Nachbarordner NICHT - der Elternordner geht nicht mehr hinaus",
                   d.roh("/projekt/../gemeinsam/motor.js", basis=vb)[0], 404)
            pruefe("/extern/ gibt es nicht mehr",
                   d.roh("/extern/gemeinsam/motor.js", basis=vb)[0], 404)
            for pfad in ("/projekt/../Profil/Slidewright/anthropic.schluessel",
                         "/projekt/%2e%2e/Profil/Slidewright/anthropic.schluessel",
                         "/extern/Profil/Slidewright/anthropic.schluessel"):
                for basis in (vb, d.basis):
                    code, inhalt = d.roh(pfad, basis=basis)
                    pruefe("der Schluessel im Elternordner geht nicht hinaus: " + pfad,
                           (code, b"sk-ant" in inhalt), (404, False))
            vertrauen = os.path.join(profil, "Slidewright", "projekte.json")
            pruefe("das Vertrauen liegt im Benutzerordner, nicht im Projekt",
                   os.path.isfile(vertrauen) and not os.path.isfile(os.path.join(vortrag, "projekte.json")),
                   True)
        finally:
            if d:
                d.aus()
            shutil.rmtree(profil, ignore_errors=True)
    finally:
        shutil.rmtree(arbeit, ignore_errors=True)


if __name__ == "__main__":
    try:
        sys.exit(main())
    finally:
        # Der Dienst haelt Dateien darin noch kurz offen - ein paar Versuche,
        # und was bleibt, wird genannt statt verschwiegen
        for _ in range(20 if KOPIE else 0):
            shutil.rmtree(ORT, ignore_errors=True)
            if not os.path.exists(ORT):
                break
            time.sleep(0.25)
        if KOPIE and os.path.exists(ORT):
            print("[pruefe] Rest nicht geloescht: " + ORT)
