"""werkstatt.py -- Die Slidewright-Werkstatt als eigenes Fenster.

    python host/lokal/werkstatt.py                    # Projektauswahl
    python host/lokal/werkstatt.py vorlage            # ein Vortrag neben kern/
    python host/lokal/werkstatt.py C:/pfad/zum/vortrag

Ein Projekt ist ein Ordner mit einer index.html, den der Nutzer waehlt und
dem er damit vertraut (projekte.py). Gewechselt wird im laufenden Dienst.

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
import codecs
import hashlib
import http.server
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser

VERSION = "0.4.0"

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
# In der portablen Fassung wird in den Programmordner nichts geschrieben -
# auch kein __pycache__ beim Importieren. Muss vor den Importen stehen.
if os.path.isfile(os.path.join(os.path.dirname(os.path.dirname(HIER)), "gebuendelt.json")):
    sys.dont_write_bytecode = True
import schluessel as S                                        # noqa: E402
import unterlagen as U                                        # noqa: E402
import verlauf as V                                           # noqa: E402
import ki as K                                                # noqa: E402
import probelauf as P                                         # noqa: E402
import ki_abo as KA                                           # noqa: E402
import einzeldatei as EZ                                      # noqa: E402
import projekte as PJ                                         # noqa: E402
import ablage as A                                            # noqa: E402

WURZEL = os.path.dirname(os.path.dirname(HIER))

# Die portable Fassung (werkzeug/zip_bauen.py) legt gebuendelt.json in die
# Wurzel. Dann ist sie das Programm und nur zum Lesen da: Projekte liegen
# woanders, und die Vorlage darin wird nur kopiert, nie selbst beschrieben.
GEBUENDELT = os.path.isfile(os.path.join(WURZEL, "gebuendelt.json"))

# Nur fuer die Pruefungen (--pruefmodus): Dann ersetzt SW_PRUEF_WAEHLER den
# Dateidialog. Ohne den Schalter wird die Variable nicht beachtet.
PRUEFMODUS = False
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


# Das offene Projekt: {ordner, kennung, name} - oder None (Startseite).
#
# Ausgeliefert wird genau dieser Ordner, unter /projekt/, und kern/ der
# Werkstatt unter /kern/ - fuer Vortraege, die ../kern/ laden. Frueher
# ging bei einem Vortrag ausserhalb der Wurzel sein ganzer Elternordner
# hinaus (/extern/), im Zweifel "Dokumente". Das gibt es nicht mehr.
#
# Die Kennung ist zufaellig und je Oeffnen neu. Jeder Aufruf, der ein
# Projekt braucht, traegt sie (?vortrag=); passt sie nicht, antwortet der
# Dienst 409 - so schreibt ein alter Tab nach einem Wechsel nicht in das
# neue Projekt.
PROJEKT = None
PROJEKT_PRAEFIX = "/projekt/"
KERN_PRAEFIX = "/kern/"
WECHSEL = threading.Lock()

# Proben: eine Fassung der folien.js, die noch nicht geschrieben ist. Der
# versteckte iframe der Werkstatt laedt sie, um einen Vorschlag des Modells
# laufen zu sehen, bevor er auf die Platte darf (Regel 7). Nur im Speicher,
# nur die letzten paar.
#
# Abgerufen wird sie mit ihrer Kennung allein, OHNE Token. Das ist Absicht:
# Der Vorschlag laeuft in einem abgeschotteten Rahmen (sandbox), und was
# dort laeuft, darf den Token nicht in seiner eigenen Adresse finden - sonst
# koennte eine praeparierte Folie die Werkstatt-API rufen. Die Kennung ist
# zufaellig, je Start neu und nach acht Proben weg.
PROBEN = {}
PROBEN_MAX = 8

# Der Port dieses Laufs - fuer die Pruefung des Host-Kopfs
PORT = None

# Welcher Weg zum Modell: ki (API-Schluessel, der Normalweg) oder ki_abo
# (Claude Code mit dem claude.ai-Abo, nur fuer den eigenen Rechner). Gewaehlt
# in der Oberflaeche, gemerkt im Benutzerordner neben dem Schluessel - nicht
# im Vortrag, denn es ist eine Frage des Rechners, nicht des Vortrags.
WEGE = {"api": K, "abo": KA}
MODELLWEG = K
WEG_DATEI = "einstellungen.json"


def weg_name(modul=None):
    return "abo" if (modul or MODELLWEG) is KA else "api"


def weg_gemerkt():
    try:
        with open(os.path.join(S.ordner(), WEG_DATEI), encoding="utf-8") as f:
            w = json.load(f).get("modellweg")
        return w if w in WEGE else None
    except (OSError, ValueError, AttributeError):
        return None


def einstellungen_datei():
    """einstellungen.json im Benutzerordner - nie im Projekt."""
    try:
        with open(os.path.join(S.ordner(), WEG_DATEI), encoding="utf-8") as f:
            daten = json.load(f)
        return daten if isinstance(daten, dict) else {}
    except (OSError, ValueError):
        return {}


# Obergrenzen fuers Lesen (Regel 6, 24. November 2026): von Haus aus keine,
# einstellbar je Anfrage und je Bau eines ganzen Vortrags. Der Dienst nimmt
# sie aus der Einstellung - was eine Anfrage mitschickt, zaehlt nicht.
GRENZEN = ("lesen_anfrage", "lesen_bau")


def grenze_taugt(w):
    return w is None or (isinstance(w, int) and not isinstance(w, bool) and LESEN_MIN <= w <= LESEN_MAX)


def grenzen():
    d = einstellungen_datei()
    return {k: (d.get(k) if grenze_taugt(d.get(k)) else None) for k in GRENZEN}


def weg_merken(name):
    einstellung_setzen({"modellweg": name})


def einstellung_setzen(neu):
    pfad = os.path.join(S.ordner(), WEG_DATEI)
    try:
        os.makedirs(S.ordner(), exist_ok=True)          # ablage: kein Projekt
        try:
            with open(pfad, encoding="utf-8") as f:
                daten = json.load(f)
            if not isinstance(daten, dict):
                daten = {}
        except (OSError, ValueError):
            daten = {}
        daten.update(neu)
        with open(pfad, "w", encoding="utf-8") as f:    # ablage: kein Projekt
            json.dump(daten, f, indent=2)
    except OSError:
        pass          # Gemerkt ist eine Bequemlichkeit, kein Muss


def modellstand():
    """Stand des gewaehlten Wegs, dazu welche Wege es auf diesem Rechner gibt.
    Der Abo-Weg steht nur in der Liste, wenn Claude Code installiert ist."""
    s = dict(MODELLWEG.stand())
    s["weg"] = weg_name()
    s["wege"] = [{"weg": "api", "name": "API-Schlüssel"}]
    if KA.programm():
        s["wege"].append({"weg": "abo", "name": "claude.ai-Abo (Claude Code)"})
        # Die Kopfleiste zeigt beide Wege, auch den nicht gewaehlten
        s["abo"] = s.get("anmeldung") or KA.anmeldestand()
    return s

# Die Vorschau kommt von einem zweiten Port, also einer anderen Herkunft.
# Sonst liefe ein uebernommener Vorschlag mit allen Rechten der Werkstatt:
# Token aus parent.location, Schreibweg, Schluessel, /api/ki auf Kosten des
# Nutzers. Ueber Herkunftsgrenzen geht nur noch postMessage - und genau
# das spricht die Fernsteuerung ohnehin.
#
# Je Projekt ein neuer Port: Eine Vorschau des alten Projekts bekommt so
# keine Herkunft, unter der sie Dateien des neuen laden koennte.
VORSCHAU_PORT = None
VORSCHAU_SERVER = None

# Was statisch nie hinausgeht, auch nicht unter /extern/: Punktordner
# (.git, .slidewright mit dem Verlauf), Schluesseldateien, und
# werkstatt.json - darin stehen Pfade des Nutzers, und die Oberflaeche
# braucht sie nicht.
NIE_STATISCH = ("werkstatt.json",)

# Was ein Vorschlag in der Probe darf: seine eigenen Dateien laden, die
# Schriften der Folien - und sonst nichts. Kein fetch, kein Bild von
# draussen, kein Formular. Ohne das konnte ein abgeschotteter Vorschlag
# den Folieninhalt noch per fetch() wegschicken (Regel 6).
PROBE_CSP = ("default-src 'none'; "
             "script-src 'self' 'unsafe-inline'; "
             "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
             "font-src 'self' data: https://fonts.gstatic.com; "
             "img-src 'self' data: blob:; media-src 'self' data: blob:; "
             "connect-src 'none'; frame-src 'none'; worker-src 'none'; "
             "form-action 'none'; base-uri 'none'")


def unterhalb(pfad, basis):
    """Liegt pfad wirklich unter basis? Symlinks mitgedacht."""
    pfad = os.path.realpath(pfad)
    basis = os.path.realpath(basis)
    return pfad == basis or pfad.startswith(basis + os.sep)


def vortraege():
    """Die Vortraege neben kern/ - fuer die Liste der Vorlagen."""
    aus = []
    for name in sorted(os.listdir(WURZEL)):
        if name in ("kern", "werkstatt", "host", "werkzeug", "docs"):
            continue
        if os.path.isfile(os.path.join(WURZEL, name, "index.html")):
            aus.append(name)
    return aus


class Gewechselt(ValueError):
    """Die Kennung passt nicht zum offenen Projekt - 409."""


def vortragsordner(kennung):
    """Die Ablage des offenen Vortrags - nur mit seiner Kennung.

    Seit 6a ist das Projekt der Ordner mit den Unterlagen (gelesen), die
    Ablage der Ordner des Vortrags darin (beschrieben, ueber ablage.py).
    Die Kennung steht fuer das Paar: Ein anderer Vortrag ist ein Wechsel."""
    if not PROJEKT:
        raise Gewechselt("Kein Projekt offen.")
    if not kennung or not secrets.compare_digest(str(kennung), PROJEKT["kennung"]):
        raise Gewechselt("Das Projekt wurde gewechselt - bitte die Werkstatt neu laden.")
    if not PROJEKT.get("ablage"):
        raise Gewechselt("In diesem Projekt ist kein Vortrag offen.")
    return PROJEKT["ablage"]


def nicht_im_programm(ordner):
    """In der portablen Fassung ist der Programmordner nur zum Lesen da."""
    if GEBUENDELT and unterhalb(ordner, WURZEL):
        raise PJ.ProjektFehler("Dieser Ordner gehoert zum Programm und wird nicht beschrieben. "
                               "Ein eigener Vortrag entsteht in einem Projekt mit „Neuer Vortrag“.")


def projekt_setzen(ordner, vortrag=None):
    """Macht ordner zum offenen Projekt und einen Vortrag darin zum offenen.
    Ob dem Ordner vertraut wird, hat der Aufrufer vorher geklaert.

    vortrag: relativ zum Projekt ("" ist die Projektwurzel selbst). Ohne
    Angabe der zuletzt offene, sonst der in der Wurzel, sonst der erste
    gefundene - und gibt es keinen, ist das Projekt ohne Vortrag offen."""
    global PROJEKT
    ordner = os.path.realpath(os.path.abspath(ordner))
    nicht_im_programm(ordner)
    if not os.path.isdir(ordner):
        raise PJ.ProjektFehler("Diesen Ordner gibt es nicht.")
    funde = A.vortraege_finden(ordner)
    namen = {f["rel"]: f["name"] for f in funde}
    if vortrag is not None:
        if vortrag not in namen:
            raise PJ.ProjektFehler("Diesen Vortrag gibt es im Projekt nicht.")
        rel = vortrag
    else:
        zuletzt = PJ.aktiv(ordner)
        rel = zuletzt if zuletzt in namen else ("" if "" in namen else (funde[0]["rel"] if funde else None))
    ablage = (os.path.join(ordner, *rel.split("/")) if rel else ordner) if rel is not None else None
    PROJEKT = {"ordner": ordner, "kennung": secrets.token_urlsafe(9),
               "name": os.path.basename(ordner), "ablage": ablage, "vortrag": rel,
               "vortrag_name": namen.get(rel) if rel is not None else None,
               "vortraege": funde}
    A.projekt_setzen(ordner)                 # geschrieben wird nur darin, nur ueber ablage.py
    # Nie beschrieben, auch nicht, wenn das Projekt sie enthaelt: der ganze
    # Programmordner in der portablen Fassung, sonst die Werkstatt selbst
    A.sperren_setzen([WURZEL] if GEBUENDELT else
                     [os.path.join(WURZEL, d) for d in ("kern", "werkstatt", "host", "docs",
                                                         "werkzeug", "design_template", ".git")])
    PROBEN.clear()
    if rel is not None:
        PJ.aktiv_merken(ordner, rel)
    return PROJEKT


def ordner_zum_start(angabe):
    """Was beim Start angegeben wurde: ein Name neben kern/ oder ein Pfad
    zu einem Projekt - einem Ordner mit Unterlagen; ein Vortrag muss nicht
    darin liegen (6a)."""
    if angabe in vortraege():
        return os.path.join(WURZEL, angabe)
    pfad = os.path.abspath(angabe.rstrip("/\\"))
    if not os.path.isdir(pfad):
        raise ValueError("Diesen Ordner gibt es nicht: " + pfad)
    return pfad


# Laufende und fertige Runden - die letzten paar, im Speicher
RUNDEN = {}
RUNDEN_MAX = 8
EREIGNISSE_MAX = 500                      # Lesevorgaenge je Runde, fuer jeden Weg
LESEN_MIN, LESEN_MAX = 1000, 10_000_000


def runde_starten(daten, kennung):
    """Startet eine Anfrage in einem eigenen Thread. Liefert ihre Nummer."""
    nr = secrets.token_urlsafe(9)
    r = {"kennung": kennung, "ereignisse": [], "fertig": False, "ergebnis": None,
         "halt": threading.Event(), "bescheid": threading.Condition()}
    RUNDEN[nr] = r
    # Verdraengt werden zuerst fertige Runden - eine laufende anzuhalten,
    # weil daneben gebaut wird, waere ein Fehler, der sicher eintritt
    while len(RUNDEN) > RUNDEN_MAX:
        fertige = [k for k, v in RUNDEN.items() if v["fertig"] and k != nr]
        alt = RUNDEN.pop(fertige[0] if fertige else next(iter(RUNDEN)))
        alt["halt"].set()
    bau = daten.get("bau") if isinstance(daten.get("bau"), str) and BAU_NR.match(daten.get("bau")) else None
    ort = os.path.normcase(os.path.realpath(PROJEKT["ablage"])) \
        if PROJEKT and PROJEKT.get("ablage") and PROJEKT["kennung"] == kennung else None

    def ereignis(e):
        if bau and ort and e.get("art") != "abgelehnt":
            with WECHSEL_BAU:
                BAU_GELESEN[(ort, bau)] = BAU_GELESEN.get((ort, bau), 0) + (e.get("zeichen") or 0)
        with r["bescheid"]:
            # Fuer jeden Weg dieselbe Grenze: Wer mehr will, haelt an
            # (abgelehnte Aufrufe kosten 0 Zeichen und fuellten sonst den Speicher)
            if len(r["ereignisse"]) >= EREIGNISSE_MAX:
                r["halt"].set()
                return
            r["ereignisse"].append(e)
            r["bescheid"].notify_all()

    def laufen():
        try:
            weg = MODELLWEG                      # einmal lesen: Umstellen aendert sie nicht
            mehr = {}
            grenze, rest = bau_grenze(ort, bau)
            if daten.get("lesen") and PROJEKT and PROJEKT["kennung"] == kennung and rest != 0:
                # Aus der Einstellung, nicht aus der Anfrage (None: keine)
                mehr = {"projekt": PROJEKT["ordner"], "ereignis": ereignis, "halt": r["halt"],
                        "obergrenze": grenze}
                if bau and PROJEKT.get("vortrag") is not None:
                    # Der Vortrag, der gerade entsteht, ist kein Material:
                    # in der Projektwurzel nur seine folien.js, sonst sein Ordner
                    mehr["ausnehmen"] = [PROJEKT["vortrag"] or "folien.js"]
            elif daten.get("lesen") and rest == 0:
                # Die Grenze je Bau ist erreicht: diese Folie ohne Nachschlagen
                ereignis({"art": "abgelehnt", "wollte": "lesen", "pfad": ".", "zeichen": 0,
                          "grund": "Lesegrenze je Vortrag erreicht"})
                if "halt" in weg.anfragen.__code__.co_varnames:
                    mehr = {"halt": r["halt"]}
            elif "halt" in weg.anfragen.__code__.co_varnames:
                mehr = {"halt": r["halt"]}
            ergebnis = weg.anfragen(daten.get("system"), daten.get("nachricht"),
                                    daten.get("schema"), **mehr)
            ergebnis["ok"] = True
            if r["halt"].is_set() and len(r["ereignisse"]) >= EREIGNISSE_MAX:
                ergebnis = {"ok": False, "fehler": "Mehr als %d Lesevorgaenge in einer Runde - angehalten."
                            % EREIGNISSE_MAX}
        except (K.AnfrageFehler, K.KiFehler) as e:
            ergebnis = {"ok": False, "fehler": str(e)}
        except Exception as e:                  # noqa: BLE001
            ergebnis = {"ok": False, "fehler": "Unerwarteter Fehler (%s)." % type(e).__name__}
        with r["bescheid"]:
            r["ergebnis"] = ergebnis
            r["fertig"] = True
            r["bescheid"].notify_all()

    threading.Thread(target=laufen, daemon=True).start()
    return nr


# Was ein Bau schon gelesen hat, je (Ablage, Bau) - fuer die Grenze je
# Vortrag (Regel 6; von Haus aus keine). Nach der Ablage, nicht nach der
# Kennung: die ist nach jedem Wiederoeffnen neu, und die Zaehlung fing von
# vorn an (sicherheits-pruefer, 6b). Gezaehlt wird laufend, waehrend der
# Runde. Lebt nur im Dienst: Nach einem Neustart faengt sie neu an.
BAU_GELESEN = {}
# Wie die Oberflaeche sie macht: b und Kleinbuchstaben/Ziffern - kein
# Geraetename (CON.json), kein Punkt (sicherheits-pruefer, 6b)
BAU_NR = re.compile(r"^b[a-z0-9]{4,39}$")
WECHSEL_BAU = threading.Lock()


def bau_grenze(ort, bau):
    """(Obergrenze fuer diese Runde, Rest je Bau). Rest None: keine Grenze
    je Bau; 0: erreicht. Die Obergrenze ist die kleinere der beiden."""
    g = grenzen()
    if not bau or g["lesen_bau"] is None:
        return g["lesen_anfrage"], None
    with WECHSEL_BAU:
        rest = max(0, g["lesen_bau"] - BAU_GELESEN.get((ort, bau), 0))
    je = g["lesen_anfrage"]
    return (min(je, rest) if je else rest), rest


def runden_anhalten():
    """Beim Projektwechsel: Was noch laeuft, haelt an."""
    for r in list(RUNDEN.values()):
        r["halt"].set()


def probe_gilt(nr):
    """Der Text einer Probe - nur, wenn sie zum offenen Projekt gehoert."""
    eintrag = PROBEN.get(nr)
    if not eintrag or not PROJEKT or eintrag[0] != PROJEKT["kennung"]:
        return None
    return eintrag[1]


# Was die Vorschau aus einem Vortrag in der Projektwurzel ausliefert: nur
# Dateien direkt darin mit diesen Endungen, dazu kern/. Daneben liegen dort
# die Unterlagen - ein uebernommener Vortrag, der ins Netz darf, soll sie
# nicht ueber seine eigene Adresse lesen koennen (architekt, 6a).
WEB_ENDUNGEN = (".html", ".js", ".css", ".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp",
                ".woff", ".woff2", ".ttf", ".ico")


def vorschau_adresse():
    return "http://127.0.0.1:%d%sindex.html" % (VORSCHAU_PORT or 0, PROJEKT_PRAEFIX)


def werkstatt_adresse():
    """Die Adresse des Fensters - mit Projekt oder fuer die Startseite."""
    a = "http://127.0.0.1:%d/werkstatt/ui/index.html?t=%s" % (PORT or 0, TOKEN)
    if PROJEKT and PROJEKT.get("ablage"):
        a += "&vortrag=%s&v=%s" % (urllib.parse.quote(PROJEKT["kennung"]),
                                   urllib.parse.quote(vorschau_adresse()))
    return a


def vorschau_starten():
    """Den Vorschau-Dienst (neu) starten - auf einem neuen Port."""
    global VORSCHAU_PORT, VORSCHAU_SERVER
    alt = VORSCHAU_SERVER
    port = freier_port()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), VorschauDienst)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    VORSCHAU_PORT, VORSCHAU_SERVER = port, srv
    if alt is not None:
        threading.Thread(target=lambda: (alt.shutdown(), alt.server_close()), daemon=True).start()


def projekt_wechseln(ordner, vortrag=None):
    """Ein anderes Projekt oder einen anderen Vortrag oeffnen: neue Kennung,
    neuer Vorschau-Port, alte Proben weg. Liefert die neue Adresse."""
    with WECHSEL:
        runden_anhalten()
        projekt_setzen(ordner, vortrag)
        vorschau_starten()
        return werkstatt_adresse()


def platten_summe(datei):
    """SHA-256 der Datei, wie die Oberflaeche sie liest (ohne BOM)."""
    try:
        with open(datei, "rb") as f:
            roh = f.read()
    except OSError:
        roh = b""
    if roh.startswith(codecs.BOM_UTF8):
        roh = roh[3:]
    return hashlib.sha256(roh).hexdigest()


def sicherer_pfad(vortrag):
    """Die folien.js eines Vortrags - der einzige Weg zum Schreiben."""
    return os.path.join(vortragsordner(vortrag), "folien.js")


def waehler_oeffnen(art):
    """Oeffnet den Auswahldialog des Betriebssystems, in einem eigenen Prozess
    (dialog.py): unter Windows der Dialog des Explorers ueber COM, sonst Tk.

    Ein Dialog gehoert einem Thread mit eigener Nachrichtenschleife; dieser
    Dienst beantwortet Anfragen aber in vielen. Ein kurzlebiger Unterprozess
    umgeht das, stirbt mit dem Dialog und kann den Dienst nicht mitreissen.
    Ohne tkinter, weil das Python der portablen Fassung keines mitbringt.

    Nur fuer die Pruefungen: Mit --pruefmodus und SW_PRUEF_WAEHLER auf eine
    Datei ist ihr Inhalt die Auswahl (leer: abgebrochen). Ein Dialog des
    Betriebssystems liesse sich ohne Fenster nicht bedienen. Ohne den
    Startschalter wird die Variable nicht beachtet - eine uebrig gebliebene
    darf nie still einen Pfad waehlen.
    """
    attrappe = os.environ.get("SW_PRUEF_WAEHLER") if PRUEFMODUS else None
    if attrappe:
        try:
            with open(attrappe, encoding="utf-8") as f:
                return f.read().strip() or None
        except OSError:
            return None
    try:
        fertig = subprocess.run([sys.executable, os.path.join(HIER, "dialog.py"), art],
                                capture_output=True, text=True, encoding="utf-8",
                                errors="replace", timeout=600)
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

    def _abbildung(self, pfad):
        """(Basis, voller Pfad) fuer eine Adresse - oder None.

        /projekt/ ist der Ordner des offenen Projekts, /kern/ das kern/ der
        Werkstatt (fuer Vortraege, die ../kern/ laden), /werkstatt/ und
        /docs/ die Werkstatt selbst. Sonst gibt es nichts."""
        rein = urllib.parse.unquote(urllib.parse.urlparse(pfad).path)
        # Erst nach dem Dekodieren pruefen: "..%2f" ist "../", und ein NUL
        # liesse open() werfen und die Verbindung ohne Antwort enden
        if "\x00" in rein or "\\" in rein or ":" in rein or \
                any(t == ".." for t in rein.split("/")):
            return None
        if rein.startswith(PROJEKT_PRAEFIX) and PROJEKT and PROJEKT.get("ablage") \
                and not PJ.netzpfad(PROJEKT["ablage"]):
            # /projekt/ ist die Ablage des offenen Vortrags - nie der Projektbaum
            basis, rest = PROJEKT["ablage"], rein[len(PROJEKT_PRAEFIX):]
        elif rein.startswith(KERN_PRAEFIX):
            basis, rest = os.path.join(WURZEL, "kern"), rein[len(KERN_PRAEFIX):]
        elif rein.startswith(("/werkstatt/", "/docs/")):
            basis, rest = WURZEL, rein.lstrip("/")
        else:
            return None
        voll = os.path.normpath(os.path.join(basis, rest))
        if not unterhalb(voll, basis):
            return None
        return basis, voll

    def translate_path(self, pfad):
        """Was aus den erlaubten Ordnern herauszeigt, landet auf einem
        Namen, den es nicht gibt - die Antwort ist dann 404 und nicht der
        Inhalt einer fremden Datei.

        Der Platzhalter muss ein **gueltiger** Dateiname sein. Mit einem
        NUL-Byte darin wirft schon os.path.isdir(), und der Handler
        beendet die Verbindung ohne Antwort, statt 404 zu sagen.
        """
        ab = self._abbildung(pfad)
        return ab[1] if ab else os.path.join(WURZEL, "nicht-erlaubt")

    # ---------------------------------------------------------------- GET

    def _host_passt(self):
        """Nur Anfragen an 127.0.0.1 oder localhost mit unserem Port.

        Gegen DNS-Rebinding: Eine fremde Seite, deren Name auf 127.0.0.1
        zeigt, schickt ihren eigenen Namen im Host-Kopf - und dann passt auch
        ihr Origin zum Host. Statische Dateien fragen nach keinem Token.
        """
        host = (self.headers.get("Host") or "").strip().lower()
        port = self._eigener_port()
        if port and host in ("127.0.0.1:%d" % port, "localhost:%d" % port):
            return True
        self.send_error(403, "Unbekannter Host.")
        return False

    def _eigener_port(self):
        return PORT

    def _hauptport_darf(self, pfad):
        """Was der Hauptport statisch ausliefert: die Werkstatt selbst, die
        Anleitung fuer das Prompt - und Vortragsdateien nur zu einer Probe,
        die gerade abgelegt ist.

        Lieferte er jeden Vortrag aus, konnte sich eine Folie aus der
        Vorschau (zweiter Port) selbst hierher neu laden und waere wieder
        dieselbe Herkunft wie die Werkstatt - mit Token, Schreibweg und
        Schluessel (nachgestellt vom sicherheits-pruefer).
        """
        # Auf dem aufgeloesten Pfad pruefen, nicht auf dem rohen: Mit
        # "/werkstatt/..%2fvorlage/folien.js" kam sonst jeder Vortrag
        # neben kern/ ueber den Hauptport (sicherheits-pruefer, 5a)
        ab = self._abbildung(self.path)
        if not ab:
            return False
        voll = os.path.normcase(os.path.realpath(ab[1]))
        if unterhalb(voll, os.path.join(WURZEL, "werkstatt")) or \
                voll == os.path.normcase(os.path.realpath(os.path.join(WURZEL, "docs", "vortrag-bauen.md"))):
            return True
        frage = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        return (pfad.startswith((PROJEKT_PRAEFIX, KERN_PRAEFIX)) and
                probe_gilt((frage.get("probe") or [""])[0]) is not None)

    def _statisch_verboten(self):
        """Darf diese Adresse als Datei ausgeliefert werden?"""
        try:
            ab = self._abbildung(self.path)
        except Exception:
            return True
        if not ab:
            return True
        basis, voll = os.path.realpath(ab[0]), os.path.realpath(ab[1])
        if not unterhalb(voll, basis):
            return True                       # ein Link, der hinauszeigt
        rel = os.path.relpath(voll, basis)
        # "." ist der Ordner selbst (die Ordneradresse /projekt/), kein Punktordner
        teile = [x for x in rel.replace("\\", "/").split("/") if x and x != "."]
        if any(x.startswith(".") for x in teile):
            return True
        name = os.path.basename(voll).lower()
        if name.endswith(".schluessel") or name in NIE_STATISCH:
            return True
        if unterhalb(voll, S.ordner()):
            return True
        # Ein Vortrag in der Projektwurzel: daneben liegen die Unterlagen
        if PROJEKT and PROJEKT.get("vortrag") == "" and \
                os.path.normcase(basis) == os.path.normcase(os.path.realpath(PROJEKT["ordner"])):
            # Nur, was ein Vortrag laedt - nicht jede Datei mit Web-Endung:
            # loesung.html oder daten.js daneben sind Unterlagen
            # (sicherheits-pruefer, 6a)
            if teile and teile[0].lower() == "kern" and not os.path.isdir(voll):
                return False
            if teile and (len(teile) > 1 or name not in A.VORLAGE_DATEIEN or os.path.isdir(voll)):
                return True
        return False

    def end_headers(self):
        # Jede Antwort auf eine Adresse mit ?probe= bekommt die enge CSP -
        # nicht nur ".../index.html". Sonst lieferten INDEX.HTML oder die
        # Ordneradresse dieselbe Seite ohne sie aus (sicherheits-pruefer).
        if getattr(self, "_probe_csp", False):
            self.send_header("Content-Security-Policy", PROBE_CSP)
        if self._eigener_port() == PORT:
            # Den Hauptport bettet niemand ein, und die Werkstatt teilt ihr
            # Fenster mit keinem Popup, das sich von dort hochhangeln koennte
            self.send_header("Content-Security-Policy", "frame-ancestors 'none'")
            self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        super().end_headers()

    def list_directory(self, pfad):
        """Keine Ordnerlisten. Was hier liegt, soll niemand durchblaettern
        koennen."""
        self.send_error(404)
        return None

    def do_GET(self):
        self._probe_csp = "probe" in urllib.parse.parse_qs(
            urllib.parse.urlparse(self.path).query)
        if not self._host_passt():
            return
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

        # Eine Probe statt der echten folien.js - die Kennung ist der Zugang
        frage = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if pfad.endswith("/folien.js") and frage.get("probe"):
            return self._probe_liefern(frage)
        if pfad.endswith("/index.html") and frage.get("probe"):
            return self._probe_seite()

        if pfad.startswith("/api/"):
            if not self._befugt() or not self._projekt_passt(pfad):
                return
            if pfad == "/api/projekte":
                return self._projekte()
            if pfad == "/api/ki":
                return self._json(modellstand())
            if pfad == "/api/einstellungen":
                return self._json(dict(grenzen(), min=LESEN_MIN, max=LESEN_MAX))
            if pfad == "/api/abo":
                if not KA.programm():
                    self.send_error(404, "Claude Code ist nicht installiert")
                    return
                return self._json(KA.anmeldestand())
            if pfad == "/api/probelauf":
                return self._probelauf()
            if pfad == "/api/ki/runde":
                return self._runde_stand()
            if pfad == "/api/export":
                return self._export()
            if pfad == "/api/chat":
                return self._chat_lesen()
            if pfad == "/api/bau":
                return self._bau_lesen()
            if pfad == "/api/readme":
                return self._readme_lesen()
            if pfad == "/api/folien":
                return self._folien_lesen()
            if pfad == "/api/waehlen":
                return self._waehlen()
            if pfad == "/api/vortraege":
                return self._json({"vortraege": vortraege()})
            if pfad == "/api/lage":
                return self._lage()
            if pfad == "/api/verlauf":
                return self._verlauf_lesen()
            if pfad == "/api/schluessel":
                return self._json(S.auskunft())
            self.send_error(404)
            return

        if self._statisch_verboten() or not self._hauptport_darf(pfad):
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

    # Was ein offenes Projekt braucht - mit der passenden Kennung
    BRAUCHT_PROJEKT = ("/api/folien", "/api/chat", "/api/verlauf",
                       "/api/lage", "/api/export", "/api/probe", "/api/probelauf",
                       "/api/ki/runde", "/api/ki/stopp", "/api/bau", "/api/readme")

    def _projekt_passt(self, pfad):
        """409, wenn ein Aufruf ein Projekt braucht und die Kennung nicht
        passt. Meldet selbst."""
        if pfad not in self.BRAUCHT_PROJEKT:
            return True
        try:
            vortragsordner(self._vortrag())
            return True
        except Gewechselt as e:
            self.send_error(409, str(e))
            return False

    # ---------------------------------------------------------- Projekte

    def _projekte(self):
        offen = None
        if PROJEKT:
            offen = {"name": PROJEKT["name"], "ordner": PROJEKT["ordner"],
                     "vortrag": PROJEKT.get("vortrag"), "vortrag_name": PROJEKT.get("vortrag_name"),
                     "vortraege": PROJEKT.get("vortraege") or []}
        return self._json({"offen": offen, "liste": PJ.liste()})

    def _projekt(self):
        """Projekt oeffnen, neu anlegen oder vergessen.

        {tun: "oeffnen", pfad?, bestaetigt?} - ohne pfad der Ordnerdialog
        {tun: "neu", name, eltern?}           - ohne eltern der Ordnerdialog
        {tun: "vergessen", pfad}

        Antwort: {adresse} (dann laedt die Oberflaeche dorthin neu),
        {rueckfrage, pfad} (zweiter Klick noetig), {abgebrochen: true},
        {fehler} oder {liste}.
        """
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            daten = json.loads(self.rfile.read(min(laenge, 10000)).decode("utf-8"))
            if not isinstance(daten, dict):
                raise ValueError
        except ValueError:
            self.send_error(400, "Erwartet wird ein Objekt.")
            return
        tun = daten.get("tun")
        try:
            if tun == "vergessen":
                PJ.vergessen(str(daten.get("pfad") or ""))
                return self._json({"liste": PJ.liste()})
            if tun == "oeffnen":
                pfad = daten.get("pfad") or waehler_oeffnen("ordner")
                if not pfad:
                    return self._json({"abgebrochen": True})
                # Ob der Ordner ueberhaupt ein Projekt sein darf. Ein Vortrag
                # muss nicht darin liegen: Das Projekt sind die Unterlagen.
                frage = PJ.pruefen(pfad)
                # Wem schon vertraut wurde, der fragt beim Wiederoeffnen nicht
                if frage and not daten.get("bestaetigt") and not PJ.vertraut(pfad):
                    return self._json({"rueckfrage": frage, "pfad": pfad})
                nicht_im_programm(pfad)              # vor dem Vertrauen, nicht danach
                return self._json({"adresse": projekt_wechseln(PJ.vertrauen(pfad))})
            if tun == "neu":
                eltern = daten.get("eltern") or waehler_oeffnen("ordner")
                if not eltern:
                    return self._json({"abgebrochen": True})
                nicht_im_programm(os.path.join(eltern, "x"))
                ziel = PJ.neu_ordner(eltern, daten.get("name"))
                return self._json({"adresse": projekt_wechseln(PJ.vertrauen(ziel))})
            if tun in ("vortrag_oeffnen", "vortrag_neu"):
                if not PROJEKT:
                    raise PJ.ProjektFehler("Kein Projekt offen.")
                rel = str(daten.get("rel") or "").replace("\\", "/").strip("/")
                if tun == "vortrag_neu":
                    ziel = A.neuer_vortrag(rel, WURZEL)
                    # So, wie er auf der Platte heisst - die Suche findet ihn so
                    rel = os.path.relpath(os.path.realpath(ziel),
                                          os.path.realpath(PROJEKT["ordner"])).replace(os.sep, "/")
                return self._json({"adresse": projekt_wechseln(PROJEKT["ordner"], rel)})
        except A.AblageFehler as e:
            return self._json({"fehler": str(e)})
        except PJ.ProjektFehler as e:
            return self._json({"fehler": str(e)})
        except OSError as e:
            return self._json({"fehler": "Das ging nicht (%s)." % type(e).__name__})
        self.send_error(400, "Erwartet: tun = oeffnen, neu, vergessen, vortrag_oeffnen oder vortrag_neu")

    def _json(self, daten, code=200):
        roh = json.dumps(daten, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(roh)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(roh)

    # -------------------------------------------------------- Unterlagen

    def _export(self):
        """Der Vortrag als eine Datei. Geschrieben wird hier nichts - die
        Oberflaeche bietet sie zum Herunterladen an. So entsteht kein
        zweiter Schreibweg, und der Nutzer waehlt selbst, wohin sie geht."""
        try:
            ordner = vortragsordner(self._vortrag())
        except Exception as e:
            self.send_error(400, str(e))
            return
        try:
            e = EZ.bauen(ordner)
        except EZ.ExportFehler as f:
            return self._json({"ok": False, "fehler": str(f)})
        except Exception as f:
            return self._json({"ok": False, "fehler": "Export nicht moeglich (%s)." % type(f).__name__})
        e["ok"] = True
        e["bytes"] = len(e["html"].encode("utf-8"))
        return self._json(e)

    # ------------------------------------------------ Ganzer Vortrag (6b)

    def _bau_lesen(self):
        """Der juengste Zwischenstand eines Baus: {bau: {...} | null}.
        Nach einem Absturz bietet die Oberflaeche damit „fortsetzen“ an."""
        try:
            ordner = vortragsordner(self._vortrag())
        except Exception as e:
            self.send_error(400, str(e))
            return
        bauordner = os.path.join(ordner, ".slidewright", "bau")
        stand = None
        try:
            if A.ist_verweis(os.path.join(ordner, ".slidewright")) or A.ist_verweis(bauordner):
                raise OSError("Verweis")
            namen = sorted((n for n in os.listdir(bauordner)
                            if n.endswith(".json") and BAU_NR.match(n[:-5])),
                           key=lambda n: os.path.getmtime(os.path.join(bauordner, n)))
            if namen:
                stand = json.loads(A.lesen(ordner, ".slidewright/bau/" + namen[-1], 4_000_000) or "null")
        except (OSError, ValueError, A.AblageFehler):
            stand = None
        self._json({"bau": stand if isinstance(stand, dict) else None})

    def _bau_schreiben(self):
        """{nr, stand}: den Zwischenstand ablegen; stand null loescht ihn.
        Nur ueber ablage.py, nur nach .slidewright/bau/<nr>.json."""
        try:
            ordner = vortragsordner(self._vortrag())
            laenge = int(self.headers.get("Content-Length") or 0)
            if laenge > 4_000_000:
                raise ValueError("Zu gross.")
            daten = json.loads(self.rfile.read(laenge).decode("utf-8"))
            nr = daten.get("nr") if isinstance(daten, dict) else None
            if not isinstance(nr, str) or not BAU_NR.match(nr):
                raise ValueError("Keine gueltige Nummer.")
            rel = ".slidewright/bau/%s.json" % nr
            if daten.get("stand") is None:
                A.entfernen(ordner, rel)
            elif isinstance(daten["stand"], dict):
                A.schreiben(ordner, rel, json.dumps(daten["stand"], ensure_ascii=False))
            else:
                raise ValueError("stand ist ein Objekt oder null.")
        except Gewechselt as e:
            self.send_error(409, str(e))
            return
        except Exception as e:
            self.send_error(400, str(e))
            return
        self._json({"ok": True})

    def _readme_lesen(self):
        try:
            ordner = vortragsordner(self._vortrag())
        except Exception as e:
            self.send_error(400, str(e))
            return
        try:
            text = A.lesen(ordner, "README.md", 1_000_000)
        except (OSError, A.AblageFehler) as e:
            return self._json({"text": "", "fehler": str(e)})
        self._json({"text": text})

    def _readme_schreiben(self):
        """Die README des Vortrags (Abschnitt Quellen, Regel 5) - ueber
        ablage.py, wie folien.js."""
        try:
            ordner = vortragsordner(self._vortrag())
            laenge = int(self.headers.get("Content-Length") or 0)
            if laenge > 1_000_000:
                raise ValueError("Zu gross.")
            text = self.rfile.read(laenge).decode("utf-8")
            # Die alte README in den Verlauf - umkehrbar wie folien.js (Regel 7)
            try:
                alt = A.lesen(ordner, "README.md", 1_000_000)
            except A.AblageFehler as e:
                raise ValueError("README.md wird nicht ueberschrieben: %s" % e)
            if alt and alt != text:
                jetzt = time.localtime()
                marke = "%s-%03d-readme" % (time.strftime("%Y%m%d-%H%M%S", jetzt), int((time.time() % 1) * 1000))
                A.schreiben(ordner, ".slidewright/verlauf/%s.md" % marke, alt)
            A.schreiben(ordner, "README.md", text)
        except Gewechselt as e:
            self.send_error(409, str(e))
            return
        except Exception as e:
            self.send_error(400, str(e))
            return
        self.send_response(204)
        self.end_headers()

    def _chat_lesen(self):
        try:
            ordner = vortragsordner(self._vortrag())
        except Exception as e:
            self.send_error(400, str(e))
            return
        self._json({"chat": U.einstellungen_lesen(ordner).get("chat", [])})

    def _chat_schreiben(self):
        """Ersetzt den Chatverlauf in werkstatt.json, laesst den Rest stehen."""
        try:
            ordner = vortragsordner(self._vortrag())
            laenge = int(self.headers.get("Content-Length") or 0)
            if laenge > 4_000_000:
                raise ValueError("Zu gross.")
            daten = json.loads(self.rfile.read(laenge).decode("utf-8"))
            if not isinstance(daten, dict) or not isinstance(daten.get("chat"), list):
                raise ValueError("Erwartet wird {chat: [...]}.")
            alt = U.einstellungen_lesen(ordner)
            alt["chat"] = daten["chat"]
            neu = U.einstellungen_schreiben(ordner, alt)
        except Exception as e:
            self.send_error(400, str(e))
            return
        self._json({"chat": neu["chat"]})

    def _verlauf_lesen(self):
        """Ohne marke: die Liste. Mit marke: der Unterschied zum Jetzt."""
        try:
            ordner = vortragsordner(self._vortrag())
            frage = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            marke = (frage.get("marke") or [""])[0]
            if marke:
                return self._json({"marke": marke,
                                   "unterschied": V.unterschied(ordner, marke)})
            return self._json({"verlauf": V.liste(ordner)})
        except Exception as e:
            self.send_error(400, str(e))

    def _zuruecknehmen(self):
        """Einen Schnappschuss wieder zum aktuellen Stand machen.

        Geschrieben wird ueber denselben Weg wie alles andere: Klammern
        pruefen, vorher wegheben, Nebendatei, umbenennen. Ein Zuruecknehmen
        ist damit selbst wieder zuruecknehmbar.
        """
        try:
            ordner = vortragsordner(self._vortrag())
            laenge = int(self.headers.get("Content-Length") or 0)
            daten = json.loads(self.rfile.read(laenge).decode("utf-8"))
            text = V.lesen(ordner, (daten or {}).get("marke", ""))
            if not text.strip():
                raise ValueError("Der Schnappschuss ist leer.")
            if not bilanz_stimmt(text):
                raise ValueError("Der Schnappschuss ist selbst nicht gueltig.")

            V.schnappschuss(ordner, "zurueck")
            A.schreiben(ordner, "folien.js", text)
        except Exception as e:
            self.send_error(400, str(e))
            return
        self._json({"verlauf": V.liste(ordner)})

    def _lage(self):
        """Wo der Vortrag liegt und unter welcher Adresse er zu sehen ist.

        Die Oberflaeche soll den Unterschied zwischen innen und aussen
        nicht selbst ausrechnen muessen - das ist Sache des Gehaeuses.
        """
        vortrag = self._vortrag()
        try:
            ordner = vortragsordner(vortrag)
        except Exception as e:
            self.send_error(400, str(e))
            return
        self._json({
            "vortrag": vortrag,
            "name": PROJEKT.get("vortrag_name") or PROJEKT["name"],
            "projekt": PROJEKT["name"],
            "projektordner": PROJEKT["ordner"],
            "ordner": ordner,
            # Die Vorschau liegt auf dem zweiten Port - eine Adresse auf
            # dem Hauptport gibt es dafuer mit Absicht nicht
            "vorschau": vorschau_adresse(),
        })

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

    # ------------------------------------------------------------- Modell

    def _abo(self):
        """Claude Code an- oder abmelden: {"tun": "anmelden"|"abmelden"}.
        Nimmt nie Zugangsdaten entgegen - die Anmeldung laeuft im Browser."""
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            daten = json.loads(self.rfile.read(min(laenge, 1000)).decode("utf-8"))
            tun = daten.get("tun") if isinstance(daten, dict) else None
        except ValueError:
            tun = None
        if tun not in ("anmelden", "abmelden"):
            self.send_error(400, "Erwartet: tun = anmelden oder abmelden")
            return
        if not KA.programm():
            self.send_error(404, "Claude Code ist nicht installiert")
            return
        try:
            return self._json(KA.anmelden() if tun == "anmelden" else KA.abmelden())
        except K.KiFehler as e:
            self.send_error(500, str(e))

    def _einstellungen_setzen(self):
        """{lesen_anfrage, lesen_bau}: je null (keine Grenze) oder Zeichen.
        Nur, was genannt ist, wird geaendert; Unsinn wird abgelehnt."""
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            daten = json.loads(self.rfile.read(min(laenge, 1000)).decode("utf-8"))
            if not isinstance(daten, dict) or not daten or any(k not in GRENZEN for k in daten):
                raise ValueError
        except ValueError:
            self.send_error(400, "Erwartet: lesen_anfrage und/oder lesen_bau")
            return
        if not all(grenze_taugt(w) for w in daten.values()):
            self.send_error(400, "Eine Grenze ist null oder eine ganze Zahl von %d bis %d." % (LESEN_MIN, LESEN_MAX))
            return
        einstellung_setzen(daten)
        return self._json(dict(grenzen(), min=LESEN_MIN, max=LESEN_MAX))

    def _kiweg(self):
        """Den Weg zum Modell umstellen: {"weg": "api"|"abo"}."""
        global MODELLWEG
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            daten = json.loads(self.rfile.read(min(laenge, 1000)).decode("utf-8"))
            weg = daten.get("weg") if isinstance(daten, dict) else None
        except ValueError:
            weg = None
        if weg not in WEGE:
            self.send_error(400, "Erwartet: weg = api oder abo")
            return
        if weg == "abo" and not KA.programm():
            self.send_error(400, "Claude Code ist nicht installiert")
            return
        MODELLWEG = WEGE[weg]
        weg_merken(weg)
        return self._json(modellstand())

    def _ki(self):
        """Eine Anfrage an das Modell. Was hineingeht, hat die Oberflaeche
        gebaut und vorher gezeigt; hier wird es nur weitergereicht.

        Antwort immer 200 mit {ok, ...}: Ein abgelehnter Schluessel oder
        eine gestoerte API ist kein Fehler der Anfrage, sondern ein Satz
        fuer die Oberflaeche.
        """
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            if laenge > K.MAX_ZEICHEN * 4 + 100_000:
                raise K.AnfrageFehler("Anfrage zu gross.")
            try:
                daten = json.loads(self.rfile.read(laenge).decode("utf-8"))
            except ValueError:
                raise K.AnfrageFehler("Die Anfrage ist kein JSON.")
            if not isinstance(daten, dict):
                raise K.AnfrageFehler("Erwartet wird ein Objekt.")
            # Einmal lesen: Umstellen waehrend einer Anfrage aendert sie nicht
            weg = MODELLWEG
            ergebnis = weg.anfragen(daten.get("system"), daten.get("nachricht"),
                                    daten.get("schema"))
        except K.AnfrageFehler as e:
            return self._json({"ok": False, "fehler": str(e)})
        except K.KiFehler as e:
            return self._json({"ok": False, "fehler": str(e)})
        except Exception as e:
            # Unerwartet - Art nennen, Inhalt nicht. Der Text einer fremden
            # Ausnahme koennte mehr verraten, als hier stehen soll.
            return self._json({"ok": False,
                               "fehler": "Unerwarteter Fehler (%s)." % type(e).__name__})
        ergebnis["ok"] = True
        return self._json(ergebnis)

    # ---------------------------------------------------- Runden (5b)

    def _runde_starten(self):
        """Eine Anfrage, die im Hintergrund laeuft: Das Modell darf dabei im
        Projekt lesen, und die Oberflaeche soll jedes Lesen sofort sehen
        (Regel 6) und anhalten koennen. Antwort: {runde}."""
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            if laenge > K.MAX_ZEICHEN * 4 + 100_000:
                raise K.AnfrageFehler("Anfrage zu gross.")
            try:
                daten = json.loads(self.rfile.read(laenge).decode("utf-8"))
            except ValueError:
                raise K.AnfrageFehler("Die Anfrage ist kein JSON.")
            if not isinstance(daten, dict):
                raise K.AnfrageFehler("Erwartet wird ein Objekt.")
            K._pruefen(daten.get("system"), daten.get("nachricht"), daten.get("schema"))
        except K.AnfrageFehler as e:
            return self._json({"ok": False, "fehler": str(e)})
        return self._json({"runde": runde_starten(daten, self._vortrag())})

    def _runde_stand(self):
        """Neue Ereignisse ab Nummer `ab` - wartet bis zu 8 s darauf.
        {ereignisse, fertig, ergebnis?}"""
        frage = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        r = RUNDEN.get((frage.get("runde") or [""])[0])
        if not r or r["kennung"] != self._vortrag():
            self.send_error(404, "Diese Runde gibt es nicht (mehr).")
            return
        try:
            ab = max(0, int((frage.get("ab") or ["0"])[0]))
        except ValueError:
            ab = 0
        with r["bescheid"]:
            r["bescheid"].wait_for(lambda: len(r["ereignisse"]) > ab or r["fertig"], timeout=8)
            antwort = {"ereignisse": r["ereignisse"][ab:], "fertig": r["fertig"]}
            if r["fertig"]:
                antwort["ergebnis"] = r["ergebnis"]
        return self._json(antwort)

    def _runde_stoppen(self):
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            daten = json.loads(self.rfile.read(min(laenge, 1000)).decode("utf-8"))
            r = RUNDEN.get(daten.get("runde")) if isinstance(daten, dict) else None
        except ValueError:
            r = None
        if not r or r["kennung"] != self._vortrag():
            self.send_error(404, "Diese Runde gibt es nicht (mehr).")
            return
        r["halt"].set()
        return self._json({"ok": True})

    def _probe_ablegen(self):
        """Legt eine ungeschriebene Fassung ab und nennt die Adresse dazu."""
        try:
            vortrag = self._vortrag()
            vortragsordner(vortrag)                     # prueft den Namen
            laenge = int(self.headers.get("Content-Length") or 0)
            if laenge > 5_000_000:
                raise ValueError("Zu gross fuer eine Probe.")
            text = self.rfile.read(laenge).decode("utf-8")
        except Exception as e:
            self.send_error(400, str(e))
            return
        nr = secrets.token_urlsafe(9)
        # Die Probe gehoert zum Projekt dieser Anfrage. Kommt sie erst nach
        # einem Wechsel an, gilt sie im neuen Projekt nicht (probe_gilt)
        PROBEN[nr] = (vortrag, text)
        while len(PROBEN) > PROBEN_MAX:
            PROBEN.pop(next(iter(PROBEN)))
        self._json({"probe": nr, "url": self._probe_adresse(vortrag, nr)})

    def _probe_adresse(self, vortrag, nr):
        return PROJEKT_PRAEFIX + "index.html?probe=" + nr

    def _probelauf(self):
        """Laesst eine abgelegte Probe in einem eigenen Chrome ohne Netz
        laufen (probelauf.py) und liefert Befund, Fehler und Bild."""
        frage = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        nr = (frage.get("probe") or [""])[0]
        try:
            vortrag = self._vortrag()
            vortragsordner(vortrag)
            folie = int((frage.get("folie") or ["1"])[0])
            if probe_gilt(nr) is None:
                raise ValueError("Diese Probe gibt es nicht (mehr).")
        except Exception as e:
            return self._json({"ok": False, "fehler": [str(e)]})
        try:
            ergebnis = P.laufen(PORT, self._probe_adresse(vortrag, nr), folie)
        except Exception as e:
            return self._json({"ok": False,
                               "fehler": ["Probelauf nicht moeglich (%s)." % type(e).__name__]})
        ergebnis["ok"] = True
        return self._json(ergebnis)

    def _probe_seite(self):
        """Die index.html eines Vortrags, aber mit enger CSP: Hier laeuft ein
        Vorschlag, den noch niemand uebernommen hat."""
        frage = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if self._statisch_verboten() or probe_gilt((frage.get("probe") or [""])[0]) is None:
            self.send_error(404)
            return
        try:
            with open(self.translate_path(self.path), "rb") as f:
                daten = f.read()
        except OSError:
            self.send_error(404)
            return
        # Die Skripte haengen ?probe= selbst an (location.search), die
        # Stylesheets nicht - der Hauptport lieferte stil.css und eigen.css
        # deshalb nie aus, und jeder Probelauf mass eine Folie ohne Stil.
        # Nur lokale, relative Verweise; was ins Netz zeigt, bleibt, wie es ist.
        nr = urllib.parse.quote((frage.get("probe") or [""])[0])
        daten = re.sub(rb'(<link\b[^>]*\bhref=")(?![a-z]+:|//|/)([^"?#]+\.css)(")',
                       lambda m: m.group(1) + m.group(2) + b"?probe=" + nr.encode("ascii") + m.group(3),
                       daten, flags=re.I)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(daten)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(daten)

    def _probe_liefern(self, frage):
        text = probe_gilt((frage.get("probe") or [""])[0])
        if text is None:
            self.send_error(404, "Diese Probe gibt es nicht (mehr).")
            return
        daten = text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/javascript; charset=utf-8")
        self.send_header("Content-Length", str(len(daten)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(daten)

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
        if not self._host_passt():
            return
        pfad = urllib.parse.urlparse(self.path).path
        if not pfad.startswith("/api/"):
            self.send_error(404)
            return
        if not self._befugt() or not self._projekt_passt(pfad):
            return
        if pfad == "/api/projekt":
            return self._projekt()
        if pfad == "/api/schluessel":
            return self._schluessel_setzen()
        if pfad == "/api/verlauf":
            return self._zuruecknehmen()
        if pfad == "/api/ki":
            return self._ki()
        if pfad == "/api/ki/runde":
            return self._runde_starten()
        if pfad == "/api/ki/stopp":
            return self._runde_stoppen()
        if pfad == "/api/kiweg":
            return self._kiweg()
        if pfad == "/api/einstellungen":
            return self._einstellungen_setzen()
        if pfad == "/api/abo":
            return self._abo()
        if pfad == "/api/probe":
            return self._probe_ablegen()
        if pfad == "/api/chat":
            return self._chat_schreiben()
        if pfad == "/api/bau":
            return self._bau_schreiben()
        if pfad == "/api/readme":
            return self._readme_schreiben()
        if pfad != "/api/folien":
            self.send_error(404)
            return
        try:
            ordner = vortragsordner(self._vortrag())
            ziel = os.path.join(ordner, "folien.js")
            laenge = int(self.headers.get("Content-Length") or 0)
            text = self.rfile.read(laenge).decode("utf-8")
            if not text.strip():
                raise ValueError("Leerer Inhalt.")
            if not bilanz_stimmt(text):
                raise ValueError("Klammerbilanz stimmt nicht - nicht geschrieben.")
            # Gerechnet auf dem Stand, der auf der Platte steht? Sonst haette
            # jemand die Datei inzwischen anders geaendert (sicherheits-pruefer, 6c)
            basis = (self.headers.get("X-Basis") or "").strip().lower()
            if basis and not secrets.compare_digest(basis, platten_summe(ziel)):
                self.send_error(409, "folien.js wurde ausserhalb der Werkstatt geaendert - "
                                     "bitte neu laden; nichts geschrieben.")
                return

            # Aendert sich nichts, passiert nichts. Sonst entstuende bei
            # jedem Speichern ein Schnappschuss desselben Textes, und der
            # Verlauf waere nach zehn Klicks unlesbar.
            if V.jetzige(ordner) == text:
                self.send_response(204)
                self.end_headers()
                return

            # Erst wegheben, dann schreiben. Nach dem Schreiben waere es
            # zu spaet, und eine abgelehnte Aenderung soll keinen
            # Schnappschuss hinterlassen - deshalb steht das hier und
            # nicht weiter oben.
            grund = urllib.parse.parse_qs(
                urllib.parse.urlparse(self.path).query).get("grund", ["hand"])[0]
            V.schnappschuss(ordner, grund)

            # Erst daneben schreiben, dann umbenennen: Ein Abbruch mitten im
            # Schreiben darf keine halbe folien.js hinterlassen.
            A.schreiben(ordner, "folien.js", text)
        except Exception as e:
            self.send_error(400, str(e))
            return
        self.send_response(204)
        self.end_headers()


class VorschauDienst(Dienst):
    """Der zweite Port: nur die Dateien der Vortraege, sonst nichts.

    Kein /api/, keine Werkstatt, kein Schreiben - und dieselben Sperren
    fuer Punktordner, Schluessel und werkstatt.json wie nebenan.
    """

    def _eigener_port(self):
        return VORSCHAU_PORT

    def do_GET(self):
        self._probe_csp = False
        if not self._host_passt():
            return
        pfad = urllib.parse.urlparse(self.path).path
        if not pfad.startswith((PROJEKT_PRAEFIX, KERN_PRAEFIX)) or "probe" in \
                urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query):
            self.send_error(404)
            return
        if self._statisch_verboten():
            self.send_error(404)
            return
        http.server.SimpleHTTPRequestHandler.do_GET(self)

    def do_HEAD(self):
        self.send_error(405)

    def do_POST(self):
        self.send_error(405)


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
    parser.add_argument("vortrag", nargs="?",
                        help="Ordnername neben kern/ (z.B. vorlage) oder ein Pfad zu "
                             "einem Vortrag; ohne: die Projektauswahl")
    parser.add_argument("--kein-fenster", action="store_true",
                        help="nur den Dienst starten, nichts oeffnen")
    parser.add_argument("--abo", action="store_true",
                        help="mit dem Weg ueber Claude Code und das eigene "
                             "claude.ai-Abo starten statt ueber den API-Schluessel "
                             "- nur fuer den eigenen Rechner; umstellbar in der "
                             "Oberflaeche")
    parser.add_argument("--pruefmodus", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--version", action="version",
                        version="Slidewright Werkstatt " + VERSION)
    a = parser.parse_args()

    global PORT, MODELLWEG, PRUEFMODUS
    PRUEFMODUS = a.pruefmodus
    if PRUEFMODUS:
        print("[werkstatt] PRUEFMODUS - der Dateidialog kommt aus SW_PRUEF_WAEHLER. "
              "Nur fuer automatische Pruefungen.")
    elif os.environ.get("SW_PRUEF_WAEHLER"):
        print("[werkstatt] Hinweis: SW_PRUEF_WAEHLER ist gesetzt und wird ohne --pruefmodus "
              "nicht beachtet.")
    # Ein Projekt beim Start: ein Name neben kern/ oder ein Pfad. Wer es
    # so angibt, hat gewaehlt - eine Rueckfrage (Sammelordner) entfaellt.
    if a.vortrag:
        try:
            ordner = ordner_zum_start(a.vortrag)
            PJ.pruefen(ordner)
            nicht_im_programm(ordner)
            projekt_setzen(PJ.vertrauen(ordner))
        except (ValueError, PJ.ProjektFehler) as e:
            sys.exit("[werkstatt] " + str(e))

    # --abo waehlt fuer diesen Start; sonst gilt, was zuletzt in der
    # Oberflaeche gewaehlt wurde - wenn Claude Code noch da ist
    gemerkt = weg_gemerkt()
    if a.abo or (gemerkt == "abo" and KA.programm()):
        MODELLWEG = KA
    PORT = freier_port()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Dienst)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    vorschau_starten()
    adresse = werkstatt_adresse()

    print("[werkstatt] " + ("Projekt: " + PROJEKT["ordner"] if PROJEKT
                            else "Kein Projekt angegeben - die Werkstatt zeigt die Auswahl."))
    print("[werkstatt] " + adresse)
    if MODELLWEG is KA:
        print("[werkstatt] Modell ueber Claude Code (claude.ai-Abo): " +
              (KA.programm() or "claude nicht gefunden"))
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
