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
import atexit
import codecs
import hashlib
import http.server
import difflib
import html
import io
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
import urllib.request
import webbrowser

VERSION = "0.19.0"

# Vor allem anderen: Windows sucht ein Programm ohne Pfad sonst zuerst im
# Arbeitsordner - nach einem Doppelklick auf eine .slidewright ist das der
# Ordner eines fremden Vortrags (sicherheits-pruefer, 0.19.0, H2). Gilt auch
# fuer alles, was von hier gestartet wird.
os.environ["NoDefaultCurrentDirectoryInExePath"] = "1"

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
import css_regeln as CSS                                       # noqa: E402
import thema as TH                                            # noqa: E402
import protokoll as PR                                         # noqa: E402
import fenster as FE                                           # noqa: E402
import ki_abo as KA                                           # noqa: E402
import ki_codex as KC                                         # noqa: E402
import ki_agy as KY                                           # noqa: E402
import einzeldatei as EZ                                      # noqa: E402
import projekte as PJ                                         # noqa: E402
import ablage as A                                            # noqa: E402
import endung as EN                                           # noqa: E402
import update as UP                                           # noqa: E402
import lesen as LS                                            # noqa: E402
import desktop as DT                                          # noqa: E402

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
# Die offenen Vortraege des Projekts (6d, Reiter): Kennung -> {kennung,
# vortrag (relativ zum Projekt), ablage, name, port, server}. Jeder hat
# seine eigene Kennung und seinen eigenen Vorschau-Port; PROJEKT nennt
# daneben den, mit dem das Projekt geoeffnet wurde (fuer die Adresse ohne
# Huelle und alte Aufrufer). Ein Projektwechsel schliesst alle.
OFFEN = {}
REITER_MAX = 8
# Wie viele Runden zugleich laufen duerfen, ueber alle Reiter: Jede haelt
# eine Abfrage offen, und Chrome erlaubt sechs Verbindungen je Herkunft
# (architekt, 6d) - drei lassen Platz fuer Probelauf und Speichern.
RUNDEN_ZUGLEICH = 3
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
PROBEN_MAX = 32          # nur, was auf seinen Probelauf wartet (danach weg)

# Der Port dieses Laufs - fuer die Pruefung des Host-Kopfs
PORT = None

# Welcher Weg zum Modell: ki (API-Schluessel, der Normalweg) oder ki_abo
# (Claude Code mit dem claude.ai-Abo, nur fuer den eigenen Rechner). Gewaehlt
# in der Oberflaeche, gemerkt im Benutzerordner neben dem Schluessel - nicht
# im Vortrag, denn es ist eine Frage des Rechners, nicht des Vortrags.
# Seit 0.14.0 dazu ki_codex (Codex mit dem ChatGPT-Abo), gleich gebaut; seit
# 0.18.0 ki_agy (Antigravity CLI, Gemini ueber das Google-Konto).
WEGE = {"api": K, "abo": KA, "codex": KC, "agy": KY}
MODELLWEG = K
WEG_DATEI = "einstellungen.json"


def weg_name(modul=None):
    modul = modul or MODELLWEG
    return next((n for n, m in WEGE.items() if m is modul), "api")


def weg_da(name):
    """Ob es den Weg auf diesem Rechner gibt (die Abo-Wege nur mit Programm)."""
    return name == "api" or (name in WEGE and bool(WEGE[name].programm()))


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
    Ein Abo-Weg steht nur in der Liste, wenn sein Programm installiert ist."""
    s = dict(MODELLWEG.stand())
    s["weg"] = weg_name()
    s["wege"] = [{"weg": "api", "name": "API-Schlüssel"}]
    for name, modul, titel in (("abo", KA, "claude.ai-Abo (Claude Code)"),
                               ("codex", KC, "ChatGPT-Abo (Codex)"),
                               ("agy", KY, "Google-Konto (Antigravity CLI)")):
        if modul.programm():
            s["wege"].append({"weg": name, "name": titel})
            # Die Oberflaeche zeigt jeden Weg, auch den nicht gewaehlten
            # agy fragt fuer seinen Stand bei Google nach - fuer die Uebersicht nur, was bekannt ist
            s[name] = (s.get("anmeldung") if MODELLWEG is modul else None) or \
                (modul.anmeldestand_bekannt() if modul is KY else modul.anmeldestand())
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
             "form-action 'none'; base-uri 'none'; frame-ancestors 'none'")


# Die zwei Betrachter der Werkstatt (Nutzer, 30. November 2026). Beide
# laufen gerahmt mit sandbox="allow-scripts" ohne allow-same-origin.
ANSICHT_CSP = {
    # Eine Gestaltungsvorlage ansehen: Code nur von der Werkstatt, das CSS kann
    # von einer fremden Vorlage sein - es laedt nichts (sicherheits-pruefer, M1)
    "/werkstatt/ui/themaschau.html": (
        "sandbox allow-scripts; "
        "default-src 'none'; script-src http://127.0.0.1:%(port)d 'unsafe-inline'; "
        "style-src http://127.0.0.1:%(port)d 'unsafe-inline'; connect-src 'none'; "
        "form-action 'none'; base-uri 'none'; frame-ancestors 'self'"),
    # pdf.js vom Hauptport, sein Worker als Blob dieser Seite, die Bytes per
    # postMessage - keine Verbindung, kein Bild von draussen
    "/werkstatt/ui/pdfansicht.html": (
        "sandbox allow-scripts; "
        "default-src 'none'; script-src http://127.0.0.1:%(port)d 'unsafe-inline' blob:; "
        "worker-src blob:; style-src 'unsafe-inline'; img-src blob: data:; font-src data: blob:; "
        "connect-src 'none'; form-action 'none'; base-uri 'none'; frame-ancestors 'self'"),
    # Eine veroeffentlichte Datei von Slidewright: alles steht darin (Regel
    # 2), also darf sie nichts nachladen
    "/werkstatt/ui/htmlansicht.html": (
        "sandbox allow-scripts; "
        "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
        "img-src data: blob:; font-src data:; media-src data: blob:; connect-src 'none'; "
        "form-action 'none'; base-uri 'none'; frame-ancestors 'self'"),
}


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


# Rueckfragen vor dem Loeschen: Marke -> (Projekt, rel, Stand). Der zweite
# Klick loescht genau das, wonach der erste gefragt hat - eine alte Seite
# loeschte sonst nach einem Projektwechsel den gleichnamigen Ordner des neuen
# Projekts (sicherheits-pruefer, 0.19.0, M4)
LOESCHFRAGEN = {}


def loeschen(rel, marke=None, fenster=None):
    """Ohne marke: pruefen und fragen ({marke, rel, dateien ...}). Mit: genau
    das in den Papierkorb. Die Sperre gilt nur der Pruefung - fragt Windows
    selbst nach, bleiben Reiter und Wechsel bedienbar."""
    with WECHSEL:
        if not PROJEKT:
            raise PJ.ProjektFehler("Kein Projekt offen.")
        ordner = PROJEKT["ordner"]
        offene = [v["vortrag"] or "" for v in OFFEN.values()]
        was = A.papierkorb_pruefen(rel, ordner, offene)
        if marke is None:
            marke = secrets.token_urlsafe(9)
            LOESCHFRAGEN[marke] = (PROJEKT["kennung"], rel, was["stand"])
            while len(LOESCHFRAGEN) > 20:
                LOESCHFRAGEN.pop(next(iter(LOESCHFRAGEN)))
            return dict({k: v for k, v in was.items() if k not in ("ziel", "stand")}, marke=marke)
        if LOESCHFRAGEN.pop(str(marke), None) != (PROJEKT["kennung"], rel, was["stand"]):
            raise A.AblageFehler("Das hat sich inzwischen geändert - bitte noch einmal auf den Papierkorb klicken.")
    A.in_den_papierkorb(was, fenster)
    with WECHSEL:
        if was["ordner"] and PROJEKT and PROJEKT["ordner"] == ordner:
            PROJEKT["vortraege"] = A.vortraege_finden(ordner)
    return {"rel": rel, "geloescht": True}


class Gewechselt(ValueError):
    """Die Kennung passt nicht zum offenen Projekt - 409."""


def vortragsordner(kennung):
    """Die Ablage des offenen Vortrags - nur mit seiner Kennung.

    Seit 6a ist das Projekt der Ordner mit den Unterlagen (gelesen), die
    Ablage der Ordner des Vortrags darin (beschrieben, ueber ablage.py).
    Die Kennung steht fuer das Paar: Ein anderer Vortrag ist ein Wechsel."""
    return offener(kennung)["ablage"]


def offener(kennung):
    """Der offene Vortrag zu dieser Kennung (6d: einer von mehreren)."""
    if not PROJEKT:
        raise Gewechselt("Kein Projekt offen.")
    if kennung:
        for k, v in list(OFFEN.items()):
            if secrets.compare_digest(str(kennung), k):
                return v
    if not OFFEN:
        raise Gewechselt("In diesem Projekt ist kein Vortrag offen.")
    raise Gewechselt("Das Projekt wurde gewechselt oder der Reiter geschlossen - bitte neu laden.")


def _eintrag(rel, name):
    ablage = os.path.join(PROJEKT["ordner"], *rel.split("/")) if rel else PROJEKT["ordner"]
    return {"kennung": secrets.token_urlsafe(9), "vortrag": rel, "ablage": ablage,
            "name": name, "port": None, "server": None}


def _vorschau_zu(eintrag):
    srv = eintrag.get("server")
    eintrag["server"], eintrag["port"] = None, None
    if srv is not None:
        threading.Thread(target=lambda: (srv.shutdown(), srv.server_close()), daemon=True).start()


def reiter_merken():
    """Welche Vortraege offen sind, je Projekt - nur fuer ein vertrautes."""
    if PROJEKT:
        PJ.reiter_merken(PROJEKT["ordner"], [v["vortrag"] for v in list(OFFEN.values())])


def reiter_auf(rel):
    """Einen Vortrag des Projekts als Reiter oeffnen - oder den, der es
    schon ist. Liefert seinen Eintrag."""
    if not PROJEKT:
        raise PJ.ProjektFehler("Kein Projekt offen.")
    with WECHSEL:
        for v in OFFEN.values():
            if v["vortrag"] == rel:
                return v
        funde = A.vortraege_finden(PROJEKT["ordner"])
        PROJEKT["vortraege"] = funde
        namen = {f["rel"]: f["name"] for f in funde}
        if rel not in namen:
            raise PJ.ProjektFehler("Diesen Vortrag gibt es im Projekt nicht.")
        if len(OFFEN) >= REITER_MAX:
            raise PJ.ProjektFehler("Höchstens %d Vorträge zugleich offen - erst einen Reiter schließen."
                                   % REITER_MAX)
        v = _eintrag(rel, namen[rel])
        # Ein Vortrag aus einem neueren Slidewright saehe hier kaputt aus
        zu_neu = A.dokument_passt(v["ablage"], WURZEL)
        if zu_neu:
            raise PJ.ProjektFehler(zu_neu)
        OFFEN[v["kennung"]] = v
        vorschau_starten()
        reiter_merken()
        PJ.aktiv_merken(PROJEKT["ordner"], rel)
        return v


def reiter_zu(kennung):
    """Einen Reiter schliessen: seine Runden halten an, seine Proben und
    seine Vorschau sind weg."""
    with WECHSEL:
        v = offener(kennung)
        runden_anhalten(v["kennung"])
        for nr in [n for n, e in list(PROBEN.items()) if e[0] == v["kennung"]]:
            PROBEN.pop(nr, None)
        OFFEN.pop(v["kennung"], None)
        _vorschau_zu(v)
        reiter_merken()


def nicht_im_programm(ordner):
    """In der portablen Fassung ist der Programmordner nur zum Lesen da."""
    if GEBUENDELT and unterhalb(ordner, WURZEL):
        raise PJ.ProjektFehler("Dieser Ordner gehoert zum Programm und wird nicht beschrieben. "
                               "Ein eigener Vortrag entsteht in einem Projekt mit „Neuer Vortrag“.")


def sperren_setzen():
    A.sperren_setzen([WURZEL] if GEBUENDELT else
                     [os.path.join(WURZEL, d) for d in ("kern", "werkstatt", "host", "docs",
                                                         "werkzeug", "design_template", ".git")])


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
    # Nie beschrieben, auch nicht, wenn das Projekt sie enthaelt: der ganze
    # Programmordner in der portablen Fassung, sonst die Werkstatt selbst.
    # Vor der Suche - sonst fand das erste Oeffnen nach dem Start die
    # vorlage/ des Programms als Vortrag (sicherheits-pruefer, 6d)
    sperren_setzen()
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
    for alt in list(OFFEN.values()):
        _vorschau_zu(alt)
    OFFEN.clear()
    LS.auszuege_leeren()
    PROJEKT = {"ordner": ordner, "kennung": secrets.token_urlsafe(9),
               "name": os.path.basename(ordner), "ablage": ablage, "vortrag": rel,
               "vortrag_name": namen.get(rel) if rel is not None else None,
               "vortraege": funde}
    # Die Reiter von zuletzt, soweit es die Vortraege noch gibt (6d) -
    # in ihrer Reihenfolge, der gewaehlte mittendrin an seiner Stelle
    if rel is not None:
        gemerkt = []
        for r in (PJ.reiter(ordner) or []):
            if r in namen and r not in gemerkt:
                gemerkt.append(r)
        if rel not in gemerkt:
            gemerkt.append(rel)
        while len(gemerkt) > REITER_MAX:            # die aeltesten zuerst, nie den gewaehlten
            del gemerkt[next(i for i, r in enumerate(gemerkt) if r != rel)]
        for r in gemerkt:
            if r == rel:
                v = {"kennung": PROJEKT["kennung"], "vortrag": rel, "ablage": ablage,
                     "name": namen[rel], "port": None, "server": None}
            else:
                v = _eintrag(r, namen[r])
                if A.dokument_passt(v["ablage"], WURZEL):
                    continue                 # aus einem neueren Slidewright: nicht als Reiter
            OFFEN[v["kennung"]] = v
    A.projekt_setzen(ordner)                 # geschrieben wird nur darin, nur ueber ablage.py
    PROBEN.clear()
    if rel is not None:
        PJ.aktiv_merken(ordner, rel)
        reiter_merken()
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
RUNDEN_SPERRE = threading.Lock()
EREIGNISSE_MAX = 500                      # Lesevorgaenge je Runde, fuer jeden Weg
LESEN_MIN, LESEN_MAX = 1000, 10_000_000


class RundeAbgelehnt(Exception):
    """Diese Runde darf jetzt nicht starten - mit Satz (runde_erlaubt)."""


def probieren_gemessen(pr, messung):
    """ausprobieren mit Stoppuhr (Nutzer, 1. Dezember 2026: erst messen, wo
    die Zeit hingeht): Wie lange die Probelaeufe zusammen dauerten, wie oft
    ein ganzes Blatt und wie oft nur eine aenderung kam. Was bleibt, ist die
    Zeit des Modells (Denken, Schreiben) samt Lesen."""
    def gemessen(eingabe):
        t = time.monotonic()
        if isinstance(eingabe, dict):
            if isinstance(eingabe.get("blatt"), str) and eingabe["blatt"].strip():
                messung["ganz"] += 1
            elif isinstance(eingabe.get("aenderung"), str) and eingabe["aenderung"].strip():
                messung["aenderung"] += 1
        try:
            return pr(eingabe)
        finally:
            messung["probier_s"] += time.monotonic() - t
            messung["probier_n"] += 1
    return gemessen


BLAETTER_MAX = 10


VORBILDER_MAX = 8            # Dateien
VORBILD_GROESSE = 8000       # Zeichen je Datei
VORBILDER_GESAMT = 24000     # Zeichen zusammen


def vorbilder_lesen(ordner=None):
    """Gelungene Folien als Vorbild fuer die Form (Nutzer, 5. Dezember 2026:
    „nimm aus den vortraegen einige folien als vorbilder“): je Datei ein
    Folienobjekt in %APPDATA%/Slidewright/vorbilder/<name>.js. Sie gehoeren
    dem Nutzer, stehen im Benutzerordner, nie im Projekt oder im Programm;
    hinaus gehen sie nur in einer Anfrage, als eigener Teil der Sendezeile.
    Nur einfache Namen, keine Verweise, Groessen begrenzt."""
    ordner = ordner or os.path.join(S.ordner(), "vorbilder")
    aus, summe = [], 0
    try:
        namen = sorted(os.listdir(ordner))
    except OSError:
        return []
    for n in namen:
        if len(aus) >= VORBILDER_MAX:
            break
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,40}\.js", n):
            continue
        p = os.path.join(ordner, n)
        try:
            if os.path.islink(p) or not os.path.isfile(p) or os.path.getsize(p) > VORBILD_GROESSE * 4:
                continue
            with open(p, encoding="utf-8") as f:
                text = f.read(VORBILD_GROESSE + 1)
        except (OSError, UnicodeDecodeError):
            continue
        if len(text) > VORBILD_GROESSE or summe + len(text) > VORBILDER_GESAMT or not text.strip():
            continue
        summe += len(text)
        aus.append({"name": n[:-3], "text": text})
    return aus


def andere_blaetter(dieser):
    """Pfade (relativ zum Projekt) der blatt.js anderer Vortraege - hoechstens
    BLAETTER_MAX, nur echte Dateien, kein Verweis."""
    if not PROJEKT:
        return []
    aus = []
    for f in PROJEKT.get("vortraege") or []:
        rel = (f.get("rel") if isinstance(f, dict) else None)
        if not isinstance(rel, str) or rel == dieser:
            continue
        pfad = os.path.join(PROJEKT["ordner"], *[t for t in rel.split("/") if t], "blatt.js")
        try:
            if os.path.isfile(pfad) and not os.path.islink(pfad) and not A.ist_verweis(os.path.dirname(pfad)):
                aus.append((rel + "/" if rel else "") + "blatt.js")
        except OSError:
            continue
        if len(aus) >= BLAETTER_MAX:
            break
    return aus


def runde_protokollieren(weg, daten, bau, r, ergebnis, dauer):
    """Eine Runde im Protokoll: Weg, Dauer, Token, wie viel gelesen und
    ausprobiert wurde, ob und woran sie scheiterte - nie, was gefragt,
    gelesen oder geantwortet wurde."""
    try:
        ev = list(r["ereignisse"])
        nutzung = (ergebnis or {}).get("nutzung") or {}
        antwort = (ergebnis or {}).get("antwort")
        PR.ereignis(
            "runde", weg=weg_name(weg), bau=bool(bau), lesen=bool(daten.get("lesen")),
            probieren=isinstance(daten.get("probe_rahmen"), str) or daten.get("probe_blatt") is True,
            blatt=daten.get("probe_blatt") is True,
            probier_s=round(r["messung"]["probier_s"], 1),
            modell_s=round(max(0.0, dauer - r["messung"]["probier_s"]), 1),
            blatt_ganz=r["messung"]["ganz"], blatt_aenderung=r["messung"]["aenderung"],
            blatt_verweis=bool(r["messung"]["verweis"]),
            ok=bool((ergebnis or {}).get("ok")), fehlerart=(ergebnis or {}).get("art"),
            fehler=None if (ergebnis or {}).get("ok") else (ergebnis or {}).get("fehler"),
            dauer=round(dauer, 1), token_ein=nutzung.get("ein"), token_aus=nutzung.get("aus"),
            token_cache=nutzung.get("cache_gelesen"),
            gelesen=sum(e.get("zeichen") or 0 for e in ev if e.get("art") != "abgelehnt"),
            # Die Arten heissen in lesen.py lesen, suchen, liste - gezaehlt wurde
            # bis 1. Dezember 2026 nach anderen Namen, also fast nie
            lesevorgaenge=sum(1 for e in ev if e.get("art") in ("lesen", "suchen", "liste")),
            abgelehnt=sum(1 for e in ev if e.get("art") == "abgelehnt"),
            ausprobiert=sum(1 for e in ev if e.get("art") == "ausprobiert"),
            antwortart=antwort.get("art") if isinstance(antwort, dict) and isinstance(antwort.get("art"), str) else None,
            mit_css=bool(isinstance(antwort, dict) and isinstance(antwort.get("css"), str) and antwort["css"].strip()),
            stop=(ergebnis or {}).get("stop"))
    except Exception:                                    # noqa: BLE001 - nie wegen des Protokolls
        pass


def runde_starten(daten, kennung):
    """Startet eine Anfrage in einem eigenen Thread. Liefert ihre Nummer.

    Ob sie darf und ihr Eintrag geschehen unter einer Sperre: Sonst
    starteten zwoelf gleichzeitige Anfragen zehn Runden statt drei, und in
    drei Reitern wurde zugleich gebaut (sicherheits-pruefer, 6d)."""
    nr = secrets.token_urlsafe(9)
    bau = daten.get("bau") if isinstance(daten.get("bau"), str) and BAU_NR.match(daten.get("bau")) else None
    r = {"kennung": kennung, "ereignisse": [], "fertig": False, "ergebnis": None, "bau": bau,
         "halt": threading.Event(), "bescheid": threading.Condition(),
         "messung": {"probier_s": 0.0, "probier_n": 0, "aenderung": 0, "ganz": 0, "verweis": False}}
    with RUNDEN_SPERRE:
        nein = runde_erlaubt(daten, kennung)
        if nein:
            raise RundeAbgelehnt(nein)
        RUNDEN[nr] = r
        # Verdraengt werden zuerst fertige Runden - eine laufende anzuhalten,
        # weil daneben gebaut wird, waere ein Fehler, der sicher eintritt
        while len(RUNDEN) > RUNDEN_MAX:
            fertige = [k for k, v in RUNDEN.items() if v["fertig"] and k != nr]
            alt = RUNDEN.pop(fertige[0] if fertige else next(iter(RUNDEN)))
            alt["halt"].set()
    try:
        eintrag = offener(kennung)
    except Gewechselt:
        eintrag = None
    ort = os.path.normcase(os.path.realpath(eintrag["ablage"])) if eintrag else None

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
        beginn = time.monotonic()
        weg = MODELLWEG
        try:
            weg = MODELLWEG                      # einmal lesen: Umstellen aendert sie nicht
            mehr = {}
            pr = None
            grenze, rest = bau_grenze(ort, bau)
            if daten.get("lesen") and eintrag and eintrag["kennung"] in OFFEN and rest != 0:
                # Aus der Einstellung, nicht aus der Anfrage (None: keine)
                mehr = {"projekt": PROJEKT["ordner"], "ereignis": ereignis, "halt": r["halt"],
                        "obergrenze": grenze}
                if bau:
                    # Der Vortrag, der gerade entsteht, ist kein Material:
                    # in der Projektwurzel nur seine folien.js, sonst sein Ordner
                    mehr["ausnehmen"] = [eintrag["vortrag"] or "folien.js"]
            elif daten.get("lesen") and rest == 0:
                # Die Grenze je Bau ist erreicht: diese Folie ohne Nachschlagen
                ereignis({"art": "abgelehnt", "wollte": "lesen", "pfad": ".", "zeichen": 0,
                          "grund": "Lesegrenze je Vortrag erreicht"})
                if "halt" in weg.anfragen.__code__.co_varnames:
                    mehr = {"halt": r["halt"]}
            elif "halt" in weg.anfragen.__code__.co_varnames:
                mehr = {"halt": r["halt"]}
            if "probieren" in weg.anfragen.__code__.co_varnames:
                eigen = None
                v = OFFEN.get(r["kennung"])
                if v and isinstance(daten.get("probe_rahmen"), str):
                    try:
                        eigen = A.lesen(v["ablage"], "eigen.css", CSS_GROESSE) or ""
                    except Exception:            # noqa: BLE001 - dann eben ohne CSS
                        eigen = None
                thema = None
                if v:
                    try:
                        thema = thema_lesen(v["ablage"])[1] or None
                    except Exception:            # noqa: BLE001 - dann eben ohne
                        thema = None
                originale = daten.get("probe_originale")
                if not (isinstance(originale, dict) and len(originale) <= 500 and
                        all(isinstance(k, str) and isinstance(v, str) for k, v in originale.items()) and
                        sum(len(v) for v in originale.values()) <= 6_000_000):
                    originale = None
                if daten.get("probe_blatt") is True:
                    pr = blattprobierer(r["kennung"], ereignis, r["halt"])
                else:
                    pr = probierer(r["kennung"], daten.get("probe_rahmen"), daten.get("probe_folie"),
                                   ereignis, r["halt"], eigen, originale, thema)
                if pr:
                    mehr["probieren"] = probieren_gemessen(pr, r["messung"])
            ergebnis = weg.anfragen(daten.get("system"), daten.get("nachricht"),
                                    daten.get("schema"), **mehr)
            ergebnis["ok"] = True
            r["messung"]["verweis"] = blatt_verweis_einsetzen(ergebnis, pr)
            if r["halt"].is_set() and len(r["ereignisse"]) >= EREIGNISSE_MAX:
                ergebnis = {"ok": False, "fehler": "Mehr als %d Lesevorgaenge in einer Runde - angehalten."
                            % EREIGNISSE_MAX}
        except (K.AnfrageFehler, K.KiFehler) as e:
            # Die Art sagt der Oberflaeche, ob ein Bau anhalten soll (Limit,
            # Anmeldung) oder ob es gleich noch einmal geht (Verbindung)
            ergebnis = {"ok": False, "fehler": str(e), "art": getattr(e, "art", None)}
        except Exception as e:                  # noqa: BLE001
            PR.ausnahme("runde", e)
            ergebnis = {"ok": False, "fehler": "Unerwarteter Fehler (%s)." % type(e).__name__}
        runde_protokollieren(weg, daten, bau, r, ergebnis, time.monotonic() - beginn)
        with r["bescheid"]:
            r["ergebnis"] = ergebnis
            r["fertig"] = True
            r["bescheid"].notify_all()

    try:
        threading.Thread(target=laufen, daemon=True).start()
    except BaseException:
        # Eine Runde ohne Thread bliebe "laufend" und sperrte die Grenze
        with r["bescheid"]:
            r["ergebnis"] = {"ok": False, "fehler": "Die Runde liess sich nicht starten."}
            r["fertig"] = True
        raise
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


def runden_anhalten(kennung=None):
    """Beim Projektwechsel: Was noch laeuft, haelt an - beim Schliessen
    eines Reiters nur, was zu ihm gehoert."""
    for r in list(RUNDEN.values()):
        if kennung is None or r["kennung"] == kennung:
            r["halt"].set()


def runde_erlaubt(daten, kennung):
    """Darf diese Runde jetzt starten? Ein Satz, wenn nicht (6d).

    Gebaut wird in einem Reiter zur Zeit (Kosten, Abo-Limit), und zugleich
    laufen hoechstens RUNDEN_ZUGLEICH Runden - jede haelt eine Verbindung."""
    laufend = [r for r in list(RUNDEN.values()) if not r["fertig"]]
    if len(laufend) >= RUNDEN_ZUGLEICH:
        return ("Es laufen schon %d Fragen (auch Pruefungen eines Arbeitsblatts oder in anderen Reitern) - "
                "erst eine abwarten oder anhalten."
                % len(laufend))
    if isinstance(daten.get("bau"), str):
        for r in laufend:
            if r.get("bau") and r["kennung"] != kennung:
                v = OFFEN.get(r["kennung"])
                return ("Im Reiter „%s“ wird gerade ein Vortrag gebaut - gebaut wird in einem "
                        "Reiter zur Zeit." % (v["name"] if v else "?"))
    return None


# Ausprobieren (Nutzer, 28. November 2026: „ausprobieren mit Bild“): Die
# Oberflaeche schickt mit der Runde einen Rahmen - die folien.js (bzw. beim
# Bau den Satz) mit dieser Marke an der Stelle der Folie. Das Werkzeug setzt
# den Entwurf des Modells dort ein, legt eine Probe ab und laesst sie im
# Probelauf laufen (abgeschottet, ohne Netz). Zurueck gehen Befund und Bild.
# Geschrieben wird nichts.
PROBE_MARKE = "/*__slidewright_probe__*/null"
# Wie oft je Anfrage (Nutzer, 28. November 2026: 10, einstellbar). 3 reichten
# im Vergleich mit Claude Code nicht, um eine CSS-Fassung noch anzusehen.
AUSPROBIEREN_VORGABE = 10
AUSPROBIEREN_MIN, AUSPROBIEREN_MAX = 1, 30


def ausprobieren_taugt(w):
    return isinstance(w, int) and not isinstance(w, bool) and AUSPROBIEREN_MIN <= w <= AUSPROBIEREN_MAX


def einstellungen_antwort():
    """Was GET und POST /api/einstellungen liefern."""
    return dict(grenzen(), min=LESEN_MIN, max=LESEN_MAX, protokoll=PR.ist_an(), protokoll_tage=PR.TAGE,
                protokoll_ordner=PR.ordner(), ausprobieren=ausprobieren_grenze(),
                ausprobieren_min=AUSPROBIEREN_MIN, ausprobieren_max=AUSPROBIEREN_MAX,
                endung=endung_stand(), update=einstellungen_datei().get("update", True) is not False,
                sprache=einstellungen_datei().get("sprache") if einstellungen_datei().get("sprache") in SPRACHEN
                else "auto", sprache_jetzt=sprache_jetzt())


# Neue Fassungen (Schritt 3, 2. Dezember 2026): beim Start einmal nachsehen
# (abschaltbar), laden und einspielen nur auf Klick. Siehe update.py.
UPDATE = {"phase": "aus"}
UPDATE_SPERRE = threading.Lock()


def update_zugang():
    """Im Pruefmodus ein lokaler Dienst und ein Pruefschluessel, sonst GitHub."""
    q, k = os.environ.get("SW_PRUEF_UPDATE_QUELLE"), os.environ.get("SW_PRUEF_UPDATE_SCHLUESSEL")
    if PRUEFMODUS and q and k:
        return UP.Zugang(quelle=q, schluessel=k, lokal_erlaubt=True)
    return UP.Zugang()


def update_ordner():
    basis = os.environ.get("LOCALAPPDATA")
    return os.path.join(basis, "Slidewright", "update") if basis else os.path.join(S.ordner(), "update")


def update_setzen(**werte):
    with UPDATE_SPERRE:
        UPDATE.update(werte)


def update_nachsehen():
    update_setzen(phase="pruefe", fehler=None)
    try:
        info = UP.nachsehen(VERSION, update_zugang())
    except UP.UpdateFehler as e:
        update_setzen(phase="fehler", fehler=str(e))
        PR.ereignis("update", schritt="nachsehen_fehler")
        return
    if not info.get("neu"):
        update_setzen(phase="aktuell")
        return
    update_setzen(phase="neu", info=info, version=info["version"], seite=info["seite"],
                  kann=UP.kann_einspielen(WURZEL), signiert=bool(info.get("zip") and info.get("sig")))
    PR.ereignis("update", schritt="neu")


def update_laden():
    with UPDATE_SPERRE:
        info = UPDATE.get("info")
        if UPDATE.get("phase") not in ("neu", "fehler") or not info:
            return False
        UPDATE.update(phase="laedt", fortschritt=0, fehler=None)

    def laufen():
        def fortschritt(n, gesamt):
            update_setzen(fortschritt=int(100 * n / gesamt) if gesamt else 0)
        try:
            zip_pfad, sha = UP.laden(info, update_ordner(), update_zugang(), fortschritt)
            update_setzen(phase="bereit", zip=zip_pfad, sha=sha, fortschritt=100)
            PR.ereignis("update", schritt="geladen")
        except UP.UpdateFehler as e:
            update_setzen(phase="fehler", fehler=str(e))
            PR.ereignis("update", schritt="laden_fehler")
    threading.Thread(target=laufen, daemon=True).start()
    return True


def update_einspielen():
    """Auspacken, Helfer starten, Fenster zu, Dienst beenden."""
    if runde_laeuft():
        raise UP.UpdateFehler("Erst die laufende Anfrage abwarten.")
    with UPDATE_SPERRE:
        if UPDATE.get("phase") != "bereit":
            raise UP.UpdateFehler("Das Update ist noch nicht geladen.")
        # Sofort - ein zweites „einspielen“ zugleich packte ins selbe .neu (N2)
        UPDATE["phase"] = "spielt_ein"
        zip_pfad, version, sha = UPDATE["zip"], UPDATE["version"], UPDATE.get("sha")
    # Im Pruefmodus startet die neue Fassung ebenso ohne Fenster - die Pruefung sieht sie an instanz.json
    mit = ("--kein-fenster", "--pruefmodus", "--eine-instanz") if PRUEFMODUS else ()
    try:
        log = UP.einspielen(zip_pfad, WURZEL, os.getpid(), version, mit=mit, sha=sha)
    except BaseException:
        update_setzen(phase="bereit")
        raise
    update_setzen(phase="startet")
    PR.ereignis("ende", grund="update")

    def beenden():
        time.sleep(1.0)
        FE.schliessen(frist=2.0)
        time.sleep(3.5)
        instanz_loeschen()
        os._exit(0)
    threading.Thread(target=beenden, daemon=True).start()
    return log


def update_sicht():
    with UPDATE_SPERRE:
        u = dict(UPDATE)
    aus = {k: u.get(k) for k in ("phase", "version", "seite", "kann", "fehler", "fortschritt", "gerade", "signiert")}
    aus["aktuell"] = VERSION
    return aus


def endung_stand():
    """Die Endung .slidewright: ob sie hierher zeigt (Scheibe F). Unter
    Windows immer genannt, sonst nicht (dann fehlt der Schalter)."""
    if not EN.AN:
        return None
    try:
        s = EN.stand(WURZEL, pruefmodus=bool(PRUEFMODUS))
    except OSError:
        s = {"stand": "aus"}
    return {"stand": s["stand"], "wurzel": s.get("wurzel"),
            "gewollt": einstellungen_datei().get("endung") is True}


def endung_schalten(an):
    """Ein Klick in den Einstellungen - die Zustimmung (auch, einer anderen
    Slidewright-Kopie die Endung wegzunehmen). Aus heisst: abmelden."""
    pruef = bool(PRUEFMODUS)
    if an:
        EN.anmelden(WURZEL, symbol=EN.symbol_ablegen(S.ordner()), uebernehmen=True, pruefmodus=pruef)
    else:
        EN.abmelden(WURZEL, pruefmodus=pruef)
    einstellung_setzen({"endung": bool(an)})


def ausprobieren_grenze():
    """Aus den Einstellungen im Benutzerordner - nie aus der Anfrage."""
    w = einstellungen_datei().get("ausprobieren")
    return w if ausprobieren_taugt(w) else AUSPROBIEREN_VORGABE


def _zahl(x):
    """Eine Zahl aus dem Befund - der kommt von der Folienseite selbst."""
    try:
        return max(0, min(100000, int(x)))
    except (TypeError, ValueError):
        return 0


def probe_befund(erg, folie):
    """Der Befund eines Probelaufs als ein Satz fuer das Modell."""
    teile = []
    fehler = [str(f)[:200] for f in (erg.get("fehler") or [])][:3]
    if fehler:
        teile.append("wirft: " + " · ".join(fehler))
    liste = erg.get("befunde")
    b = liste[folie - 1] if isinstance(liste, list) and len(liste) >= folie and isinstance(liste[folie - 1], dict) else None
    if b is None:
        teile.append("die Folie baut sich nicht auf")
    else:
        if _zahl(b.get("ueberstand")):
            teile.append("laeuft %d px unten aus der Buehne (1280 x 720)" % _zahl(b.get("ueberstand")))
        if _zahl(b.get("ueberKopf")):
            teile.append("Inhalt ragt %d px in Titel und Lead" % _zahl(b.get("ueberKopf")))
        if _zahl(b.get("ueberFuss")):
            teile.append("Inhalt ragt %d px in die Fusszeile" % _zahl(b.get("ueberFuss")))
        if _zahl(b.get("ueberRand")):
            # kern-fassung 4: unten steht die Foliennummer der Buehne (und die Steuerung)
            teile.append("die Folie ragt %d px in den unteren Rand der Buehne (Foliennummer, Steuerung) - "
                         "Inhalt oder Fusszeile kuerzer" % _zahl(b.get("ueberRand")))
        if b.get("leer") is True:
            teile.append("die Folie zeigt nichts an")
        elif b.get("bedienbar") == 0 and folie > 1:
            # Ein Hinweis, keine Sperre - ohne Bedienung darf sie mit Grund sein
            # (Regel 8 seit 5. Dezember 2026; vorher: Schritte). Ein altes kern/
            # zaehlt nicht mit (kein Feld) - dann kein Hinweis
            teile.append("nichts zum Bedienen - steckt eine veraenderliche Groesse darin, bekommt sie "
                         "einen Regler, Knoepfe oder ein Bauteil (Regel 8); sonst den Grund in antwort")
    if not teile:
        return "Probelauf: laeuft, passt auf die Buehne, ragt nirgends hinein. Das Bild zeigt alle Schritte."
    return "Probelauf: " + "; ".join(teile) + ". Das Bild zeigt alle Schritte."


def probierer(kennung, rahmen, folie, ereignis, halt, eigen=None, originale=None, thema=None):
    """Das Werkzeug ausprobieren fuer eine Runde - oder None, wenn der
    Rahmen nicht taugt (genau eine Marke, Groessen begrenzt)."""
    if (not isinstance(rahmen, str) or rahmen.count(PROBE_MARKE) != 1 or len(rahmen) > 5_000_000
            or not isinstance(folie, int) or isinstance(folie, bool) or not 1 <= folie <= 500):
        return None
    zaehler = [0]
    grenze = ausprobieren_grenze()          # einmal je Runde

    def probieren(eingabe):
        if halt.is_set():
            return "Nicht ausprobiert: angehalten.", None
        zaehler[0] += 1
        if zaehler[0] > grenze:
            ereignis({"art": "abgelehnt", "wollte": "ausprobieren", "pfad": "Folie %d" % folie, "zeichen": 0,
                      "grund": "hoechstens %d Mal je Anfrage" % grenze})
            return ("Nicht ausprobiert: hoechstens %d Mal je Anfrage. Antworte jetzt mit deiner besten Fassung."
                    % grenze), None
        entwurf = eingabe.get("folie")
        weitere = eingabe.get("weitere") if isinstance(eingabe.get("weitere"), list) else []
        aussehen = eingabe.get("thema")
        if not isinstance(aussehen, dict) or not (aussehen.get("werte") or aussehen.get("regeln")):
            aussehen = None
        if (not isinstance(entwurf, str) or not entwurf.strip()) and (weitere or aussehen):
            # Nur andere Folien oder das Aussehen geaendert: diese bleibt, wie sie ist
            entwurf = (originale or {}).get(str(folie))
        if not isinstance(entwurf, str) or not entwurf.strip() or len(entwurf) > 60000:
            return "Nicht ausprobiert: folie fehlt oder ist laenger als 60 000 Zeichen.", None
        anhang = eingabe.get("css")
        if not isinstance(anhang, str):          # Zahl, Liste: wie keins (sicherheits-pruefer, N5)
            anhang = ""
        css = None
        if anhang.strip() and eigen is not None:
            # Dieselbe Pruefung wie beim Schreiben - lieber jetzt sagen
            fehler = CSS.pruefen(anhang, css_bekannt(eigen))
            if fehler:
                return "Nicht ausprobiert, das CSS geht so nicht: " + " ".join(fehler), None
            css = CSS.einarbeiten(eigen, anhang)
        thema_neu, schwach = None, []
        if aussehen:
            if not thema:
                return "Nicht ausprobiert: Dieser Vortrag hat keine Gestaltungsvorlage (thema.css).", None
            thema_neu, fehler = TH.anwenden(thema, aussehen.get("werte") or [], aussehen.get("regeln") or "")
            if fehler:
                return "Nicht ausprobiert, das Aussehen geht so nicht: " + " ".join(fehler), None
            schwach = TH.zu_schwach(thema_neu)
        text = rahmen.replace(PROBE_MARKE, entwurf, 1)
        # Weitere Folien (28. November 2026): ihr jetziges Objekt kommt von der
        # Oberflaeche und wird nur ersetzt, wenn es genau einmal dasteht
        nrs = []
        if len(weitere) > 8:
            return "Nicht ausprobiert: hoechstens 8 weitere Folien.", None
        for w in weitere:
            n = w.get("nr") if isinstance(w, dict) else None
            obj = w.get("folie") if isinstance(w, dict) else None
            if (not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= 500 or n == folie or n in nrs
                    or not isinstance(obj, str) or not obj.strip() or len(obj) > 60000):
                return "Nicht ausprobiert: weitere braucht je nr (eine andere Folie) und folie.", None
            orig = (originale or {}).get(str(n))
            if not isinstance(orig, str) or not orig or text.count(orig) != 1:
                return "Nicht ausprobiert: Folie %d laesst sich nicht einsetzen." % n, None
            text = text.replace(orig, obj, 1)
            nrs.append(n)
        nr = secrets.token_urlsafe(9)
        PROBEN[nr] = (kennung, text, css, thema_neu)
        while len(PROBEN) > PROBEN_MAX:
            PROBEN.pop(next(iter(PROBEN)))
        saetze, bilder = [], []
        try:
            for n in [folie] + nrs:
                if halt.is_set():
                    break
                erg = P.laufen(PORT, PROJEKT_PRAEFIX + "index.html?probe=" + nr, n)
                befund = probe_befund(erg, n)
                ereignis({"art": "ausprobiert", "pfad": "Folie %d" % n, "zeichen": 0, "grund": befund[10:210]})
                bild = erg.get("bild") or ""
                bild = bild.split(",", 1)[1] if bild.startswith("data:image/png;base64,") else None
                saetze.append(("Folie %d: " % n if nrs else "") + befund + ("" if bild else " (Kein Bild.)"))
                if bild:
                    bilder.append(bild)
        except Exception as e:                  # noqa: BLE001
            return "Nicht ausprobiert: Probelauf nicht moeglich (%s)." % type(e).__name__, None
        finally:
            PROBEN.pop(nr, None)
        if not saetze:
            return "Nicht ausprobiert: angehalten.", None
        if schwach:
            saetze.append("Zu wenig Kontrast (Schrift braucht 4,5, Knopfrand 3): " + "; ".join(schwach[:10]) + ".")
        # Ein Bild wie bisher; mehrere als Liste (je Folie, in derselben Reihenfolge)
        return "\n".join(saetze), (bilder[0] if len(bilder) == 1 and not nrs else bilder or None)

    return probieren


# Seiten zum Drucken als PDF (Veroeffentlichen, 0.10.0): Nummer -> (Kennung,
# HTML). Ausgeliefert auf dem Hauptport mit PROBE_CSP, gedruckt ueber http -
# nie von file:// (sicherheits-pruefer 0.10.0, H1)
DRUCKE = {}


def druck_text(nr):
    eintrag = DRUCKE.get(nr)
    if not eintrag or not PROJEKT or eintrag[0] not in OFFEN:
        return None
    return eintrag[1]


def pdf_aus_html(kennung, html_text):
    """Das PDF einer veroeffentlichten Seite: kurz als Druckseite abgelegt,
    gedruckt, wieder weg."""
    nr = secrets.token_urlsafe(12)
    DRUCKE[nr] = (kennung, html_text)
    while len(DRUCKE) > PROBEN_MAX:
        DRUCKE.pop(next(iter(DRUCKE)))
    try:
        return P.pdf_drucken(PORT, "/werkstatt/druck.html?probe=" + nr)
    finally:
        DRUCKE.pop(nr, None)


# Proben von Arbeitsblaettern: Nummer -> (Kennung, blatt.js) - immer die
# kanonische Form aus dem geprueften Objekt (Daten, kein Code)
BLATT_PROBEN = {}


def blatt_probe_text(nr):
    eintrag = BLATT_PROBEN.get(nr)
    if not eintrag or not PROJEKT or eintrag[0] not in OFFEN:
        return None
    return eintrag[1]


def blatt_befund(b):
    """Der Befund eines Blatts als Satz fuer das Modell."""
    if not isinstance(b, dict):
        return "Probelauf: kein Befund (die Seite hat nichts gemeldet)."
    teile = ["%s Seite%s A4" % (b.get("seiten"), "" if b.get("seiten") == 1 else "n")]
    frei = b.get("frei") or []
    if frei:
        teile.append("leer je Seite: " + ", ".join("S.%d %d %%" % (i + 1, p) for i, p in enumerate(frei)
                                                   if isinstance(p, (int, float))))
    if b.get("fehler"):
        teile.append("FEHLER: " + "; ".join(str(x) for x in b["fehler"][:6]))
    if b.get("ueberlauf"):
        teile.append("groesser als eine Seite (abgeschnitten): Aufgabe " + ", ".join(map(str, b["ueberlauf"])))
    if b.get("zuViel"):
        teile.append("Loesung passt nicht in die Zeilen: Aufgabe " + ", ".join(map(str, b["zuViel"])))
    if b.get("lueckeZuKurz"):
        teile.append("Loesung laenger als ihre Luecke: Aufgabe " + ", ".join(map(str, b["lueckeZuKurz"])))
    if b.get("schriftKlein"):
        teile.append("Schrift im Bild unter 7 pt: Aufgabe " + ", ".join(map(str, b["schriftKlein"])))
    fuellung = b.get("fuellung") or []
    halb = [i + 1 for i, p in enumerate(fuellung[:-1]) if isinstance(p, (int, float)) and p < 55]
    if halb:
        teile.append("halb leer (unter 55 %%): Seite %s - Teile umstellen oder zusammenfassen" % ", ".join(map(str, halb)))
    if b.get("bauteile"):
        teile.append("Bauteil-Befund: " + "; ".join(str(x) for x in b["bauteile"][:6]))
    return "Probelauf (Loesungsfassung): " + " · ".join(teile) + "."


# Schneller ohne Qualitaetsverlust (Nutzer, 30. November 2026: „warum dauert
# das so lange“). Gemessen schrieb das Modell das ganze Blatt dreimal - zwei
# Mal zum Ausprobieren, einmal als Antwort -, und Ausgabe ist das Langsame.
# Jetzt: Ein zweites Ausprobieren schickt nur, was sich aendert, und die
# Antwort darf auf die zuletzt ausprobierte Fassung verweisen. Dann wird
# auch genau das uebernommen, was geprueft wurde.
BLATT_AUSPROBIERT = "=ausprobiert"


def blatt_zusammenfuegen(alt, aenderung):
    """Das zuletzt ausprobierte Blatt (JSON-Text) mit einer Aenderung:
    {"aufgaben": {"2": {...}, "5": null}, "<Feld oben>": Wert}. Eine Nummer
    ersetzt Aufgabe n (ab 1), eine Nummer dahinter haengt an, null nimmt sie
    heraus; jedes andere Feld ersetzt das Feld oben. Liefert den JSON-Text
    oder ValueError mit Satz."""
    try:
        blatt = json.loads(alt)
        neu = json.loads(aenderung)
    except (TypeError, ValueError):
        raise ValueError("aenderung ist kein JSON-Objekt")
    if not isinstance(blatt, dict) or not isinstance(neu, dict) or not neu:
        raise ValueError("aenderung ist kein JSON-Objekt mit Feldern")
    for feld, wert in neu.items():
        if feld != "aufgaben":
            blatt[feld] = wert
            continue
        if not isinstance(wert, dict):
            raise ValueError('"aufgaben" in aenderung ist ein Objekt {"Nummer": Aufgabe oder null}')
        liste = list(blatt.get("aufgaben") or [])
        weg = set()
        for nr, aufgabe in sorted(wert.items(), key=lambda kv: int(kv[0]) if str(kv[0]).isdigit() else 0):
            if not str(nr).isdigit() or not 1 <= int(nr) <= len(liste) + 1:
                raise ValueError("Aufgabe %s gibt es nicht (1 bis %d, %d haengt an)" % (nr, len(liste), len(liste) + 1))
            i = int(nr) - 1
            if aufgabe is None:
                if i < len(liste):
                    weg.add(i)
            elif not isinstance(aufgabe, dict):
                raise ValueError("Aufgabe %s ist kein Objekt" % nr)
            elif i == len(liste):
                liste.append(aufgabe)
            else:
                liste[i] = aufgabe
        blatt["aufgaben"] = [a for i, a in enumerate(liste) if i not in weg]
    return json.dumps(blatt, ensure_ascii=False)


# Dieselben Beispiele wie im Vortrag (Nutzer, 30. November 2026: „er macht
# genau dieselben Beispiele wie im Vortrag, das macht keinen Sinn“). Ein
# Arbeitsblatt prueft, ob jemand das Konzept auf einen neuen Fall
# uebertraegt. Erkannt wird grob, aber am Quelltext: dieselben Klassen in
# einer Abbildung, dieselben Codezeilen. Ein Befund, keine Sperre.
_KLASSE = re.compile(r"\b(?:abstract\s+class|class|interface|enum)\s+([A-Za-z_]\w{1,60})")
_WORT = re.compile(r"[A-Za-z_\u00c0-\u024f][\w\u00c0-\u024f]{2,60}")


def _folien_bloecke(folien):
    """Der Text je Folie (grob: ab jedem folien.push( bzw. jedem Objekt mit
    titel:) - entschaerft, damit Code in Zeichenketten vergleichbar wird."""
    text = html.unescape(folien.replace("\\n", "\n").replace("\\'", "'").replace('\\"', '"'))
    teile = re.split(r"folien\.push\(\s*\{", text)
    return [t for t in teile[1:]] if len(teile) > 1 else [text]


def _zeile_norm(z):
    return re.sub(r"\s+", " ", z.replace("[[", "").replace("]]", "")).strip()


def blatt_wiederholungen(blatt, folien):
    """[(Aufgabe, was, Folie)] - Teile, die eine Folie wiederholen."""
    if not isinstance(blatt, dict) or not isinstance(folien, str) or not folien:
        return []
    bloecke = _folien_bloecke(folien[:3_000_000])
    worte = [set(_WORT.findall(b)) for b in bloecke]
    zeilen = [set(_zeile_norm(z) for z in b.splitlines()) for b in bloecke]
    aus = []
    for na, aufgabe in enumerate(blatt.get("aufgaben") or [], 1):
        if not isinstance(aufgabe, dict):
            continue
        teile = aufgabe.get("teile") if isinstance(aufgabe.get("teile"), list) else [aufgabe]
        for teil in teile:
            if not isinstance(teil, dict):
                continue
            if teil.get("typ") == "abbildung" and isinstance(teil.get("optionen"), dict):
                o = teil["optionen"]
                namen = set(_KLASSE.findall(str(o.get("plantuml") or "")))
                if not namen:
                    namen = {w for w in _WORT.findall(json.dumps(o, ensure_ascii=False))
                             if len(w) >= 4 and w not in ("true", "false", "null")}
                    namen -= set(o.keys())
                if len(namen) >= 2:
                    for nf, w in enumerate(worte, 1):
                        if len(namen & w) >= max(2, 0.75 * len(namen)):
                            aus.append((na, "Abbildung", nf if len(bloecke) > 1 else None))
                            break
            elif teil.get("typ") in ("code", "luecken") and isinstance(teil.get("text"), str):
                eigene = [_zeile_norm(z) for z in teil["text"].splitlines()]
                eigene = [z for z in eigene if len(z) >= 20]
                if len(eigene) < 2:
                    continue
                for nf, zs in enumerate(zeilen, 1):
                    gleich = sum(1 for z in eigene if z in zs)
                    if gleich >= 3 or gleich >= 0.5 * len(eigene):
                        aus.append((na, "Code" if teil.get("typ") == "code" else "Text", nf if len(bloecke) > 1 else None))
                        break
    return aus


def wiederholungen_satz(liste):
    if not liste:
        return ""
    return ("wie im Vortrag (die Schueler kennen es schon): " +
            ", ".join("Aufgabe %d (%s%s)" % (a, was, ", Folie %d" % f if f else "") for a, was, f in liste[:8]) +
            " - nimm einen neuen Fall fuer dasselbe Konzept")


def blatt_verweis_einsetzen(ergebnis, probieren):
    """Antwortet das Modell mit blatt = "=ausprobiert", steht dort danach
    die zuletzt ausprobierte Fassung - genau die, deren Bild es sah. Ohne
    eine: bleibt der Verweis stehen, und die Pruefung der Oberflaeche lehnt
    ihn ab (kein JSON)."""
    antwort = ergebnis.get("antwort") if isinstance(ergebnis, dict) else None
    if not isinstance(antwort, dict) or not isinstance(antwort.get("blatt"), str):
        return False
    if antwort["blatt"].strip() != BLATT_AUSPROBIERT:
        return False
    zuletzt = getattr(probieren, "zuletzt", None)
    if zuletzt:
        antwort["blatt"] = zuletzt
        ergebnis["ausprobiert_uebernommen"] = True
        return True
    return False


LETZTE_SEITE_MIN = 25          # Prozent: darunter lohnt Zusammenfassen


def blatt_offen(b, vorher=None):
    """Was an einem Befund noch zu tun ist - und was hinzunehmen ist.
    Liefert ([offen], Satz oder ""). Schrift unter 7 pt, die nach einer
    Aenderung gleich bleibt, ist hinzunehmen: Ein zu breites Diagramm wird
    durch Umstellen nicht groesser. Die letzte Seite zaehlt nur, wenn sie
    fast leer ist."""
    if not isinstance(b, dict):
        return ["kein Befund"], ""
    offen = []
    if b.get("fehler"):
        offen.append("Fehler")
    if b.get("ueberlauf"):
        offen.append("Ueberlauf")
    if b.get("zuViel") or b.get("lueckeZuKurz"):
        offen.append("Loesung passt nicht")
    fuellung = [p for p in (b.get("fuellung") or []) if isinstance(p, (int, float))]
    if any(p < 55 for p in fuellung[:-1]):
        offen.append("halb leere Seite")
    if len(fuellung) > 1 and fuellung[-1] < LETZTE_SEITE_MIN:
        offen.append("letzte Seite fast leer (%d %%) - zusammenfassen oder kuerzen" % fuellung[-1])
    hinnehmen = ""
    klein = sorted(set(b.get("schriftKlein") or []))
    if klein:
        if isinstance(vorher, dict) and sorted(set(vorher.get("schriftKlein") or [])) == klein:
            hinnehmen = ("Die kleine Schrift in Aufgabe %s ist unveraendert - das Bild ist fuer A4 zu breit. "
                         "Hinnehmen, oder weniger Klassen nebeneinander (zwei Abbildungen) bzw. kuerzere "
                         "Mitglieder." % ", ".join(map(str, klein)))
        else:
            offen.append("Schrift unter 7 pt (Bild zu breit: weniger Klassen nebeneinander oder kuerzere Mitglieder)")
    return offen, hinnehmen


def blattprobierer(kennung, ereignis, halt):
    """Das Werkzeug ausprobieren fuer eine Runde zum Arbeitsblatt: setzt
    den Entwurf mit kern/ der Werkstatt im Probelauf, gibt Seitenbild und
    Befund zurueck. Geschrieben wird nichts. Merkt sich die zuletzt
    ausprobierte Fassung (probieren.zuletzt) - fuer aenderung und fuer
    die Antwort „=ausprobiert“."""
    zaehler = [0]
    grenze = ausprobieren_grenze()
    folien = ""
    v = OFFEN.get(kennung)
    if v:
        try:
            folien = A.lesen(v["ablage"], "folien.js", 3_000_000) or ""
        except Exception:                        # noqa: BLE001 - dann ohne diesen Befund
            folien = ""

    def probieren(eingabe):
        if halt.is_set():
            return "Nicht ausprobiert: angehalten.", None
        zaehler[0] += 1
        if zaehler[0] > grenze:
            ereignis({"art": "abgelehnt", "wollte": "ausprobieren", "pfad": "Arbeitsblatt", "zeichen": 0,
                      "grund": "hoechstens %d Mal je Anfrage" % grenze})
            return ("Nicht ausprobiert: hoechstens %d Mal je Anfrage. Antworte jetzt mit deiner besten Fassung."
                    % grenze), None
        roh = eingabe.get("blatt")
        aenderung = eingabe.get("aenderung")
        if isinstance(aenderung, str) and aenderung.strip() and not (isinstance(roh, str) and roh.strip()):
            if not probieren.zuletzt:
                return ("Nicht ausprobiert: aenderung geht erst, wenn ein ganzes Blatt ausprobiert ist "
                        "(einmal mit blatt)."), None
            try:
                roh = blatt_zusammenfuegen(probieren.zuletzt, aenderung)
            except ValueError as e:
                return "Nicht ausprobiert: %s." % e, None
        if not isinstance(roh, str) or not roh.strip():
            return ("Nicht ausprobiert: blatt fehlt (das ganze Arbeitsblatt als JSON-Text) - oder, nach dem "
                    "ersten Mal, aenderung."), None
        try:
            obj = A.blatt_text_pruefen(A.BLATT_KOPF + "\nBLATT.setze(" + roh + ");\n")
            text = A.blatt_text(obj)
        except A.AblageFehler as e:
            return "Nicht ausprobiert: %s" % e, None
        probieren.zuletzt = json.dumps(obj, ensure_ascii=False)
        nr = secrets.token_urlsafe(9)
        BLATT_PROBEN[nr] = (kennung, text)
        while len(BLATT_PROBEN) > PROBEN_MAX:
            BLATT_PROBEN.pop(next(iter(BLATT_PROBEN)))
        try:
            erg = P.blatt_laufen(PORT, "/werkstatt/ui/blattprobe.html?probe=" + nr, halt)
        except Exception as e:                  # noqa: BLE001
            return "Nicht ausprobiert: Probelauf nicht moeglich (%s)." % type(e).__name__, None
        finally:
            BLATT_PROBEN.pop(nr, None)
        satz = blatt_befund(erg.get("befund"))
        wiederholt = blatt_wiederholungen(obj, folien)
        wie = wiederholungen_satz(wiederholt)
        if wie:
            satz = satz[:-1] + " · " + wie + "."
        offen, hinnehmen = blatt_offen(erg.get("befund"), probieren.vorher)
        if wiederholt:
            offen.append("wie im Vortrag")
        probieren.vorher = erg.get("befund")
        ereignis({"art": "ausprobiert", "pfad": "Arbeitsblatt", "zeichen": 0, "grund": satz[:200]})
        bild = erg.get("bild") or ""
        bild = bild.split(",", 1)[1] if bild.startswith("data:image/png;base64,") else None
        if hinnehmen:
            satz += " " + hinnehmen
        if offen:
            satz += (" Noch zu tun: %s. Diese Fassung ist gemerkt: weiter ausprobieren mit aenderung (nur, was "
                     "sich aendert)." % ", ".join(offen))
        else:
            # Gemessen (1. Dezember 2026): Ohne dieses Wort probierte das
            # Modell sechsmal - um eine Schrift, die es nicht aendern konnte,
            # und um die letzte Seite hin und her
            satz += (" PASST - nichts mehr zu tun. Antworte jetzt mit blatt = \"%s\"; weiter ausprobieren "
                     "lohnt nicht." % BLATT_AUSPROBIERT)
        return satz + ("" if bild else " (Kein Bild.)"), bild

    probieren.zuletzt = None
    probieren.vorher = None
    return probieren


CSS_GROESSE = 400_000


def css_bekannt(eigen):
    """Die Klassen, die es schon gibt: aus stil.css der Werkstatt, ihren
    Bauteilen und der eigen.css des Vortrags. Eine neue Regel braucht eine
    Klasse, die hier fehlt - dann wirkt sie auf keine andere Folie."""
    bekannt = set(CSS.klassen_in(eigen))
    for name in ("stil.css", "bauteile.js"):
        try:
            with open(os.path.join(WURZEL, "kern", name), encoding="utf-8") as f:
                bekannt |= CSS.klassen_in(f.read())
        except OSError:
            pass
    return bekannt


def muster_lage(ordner):
    """Die Musterfolien des Vortrags - "" ohne oder wenn sie sich nicht lesen
    lassen: Ohne sie baut die Werkstatt wie frueher."""
    try:
        return A.muster_lesen(ordner)
    except (A.AblageFehler, OSError):
        return ""


def css_schnappschuss(ordner, alt):
    """Der Stand von eigen.css vor einer Aenderung, im Verlauf als „eigen.css“
    - zuruecknehmbar wie jeder andere Stand (Regel 7)."""
    marke = "%s-%03d-css" % (time.strftime("%Y%m%d-%H%M%S"), int(time.time() * 1000) % 1000)
    A.schreiben(ordner, ".slidewright/verlauf/%s.css" % marke, alt)
    V.aufraeumen(ordner)
    return marke


def css_stand(ordner, marke):
    """Der Text eines Stands von eigen.css - Marke wie selbst erzeugt."""
    if not V.MARKE.match(marke or "") or not marke.endswith("-css"):
        raise ValueError("Unzulaessige Marke.")
    rel = ".slidewright/verlauf/%s.css" % marke
    if not os.path.isfile(os.path.join(ordner, ".slidewright", "verlauf", marke + ".css")):
        raise ValueError("Diesen Stand gibt es nicht.")
    return A.lesen(ordner, rel, CSS_GROESSE)


THEMA_OHNE = "Dieser Vortrag hat keine Gestaltungsvorlage (thema.css)."


def thema_lesen(ordner):
    """(Text, wie er auf der Platte steht, und mit einheitlichen Zeilenenden).
    Gerechnet wird mit dem zweiten, aufgehoben der erste (N4)."""
    roh = A.lesen(ordner, "thema.css", TH.GROESSE)
    return roh, roh.replace("\r\n", "\n")


def thema_schnappschuss(ordner, alt):
    """Der Stand von thema.css vor einer Aenderung - zuruecknehmbar (Regel 7)."""
    marke = "%s-%03d-thema" % (time.strftime("%Y%m%d-%H%M%S"), int(time.time() * 1000) % 1000)
    A.schreiben(ordner, ".slidewright/verlauf/%s.css" % marke, alt)
    V.aufraeumen(ordner)


def thema_stand(ordner, marke):
    """Der Text eines Stands von thema.css - Marke wie selbst erzeugt."""
    if not V.MARKE.match(marke or "") or not marke.endswith("-thema"):
        raise ValueError("Unzulaessige Marke.")
    if not os.path.isfile(os.path.join(ordner, ".slidewright", "verlauf", marke + ".css")):
        raise ValueError("Diesen Stand gibt es nicht.")
    return A.lesen(ordner, ".slidewright/verlauf/%s.css" % marke, TH.GROESSE)


EIGEN = "eigen:"


def eigene_vorlage(name):
    """Eine eigene Vorlage, wie sie in einen Vortrag kommt: {css, muster, eigen}.
    ThemaFehler mit Satz, wenn sie nicht taugt - dann steht sie mit dem Grund
    in der Auswahl. Ihr Ordner kann von jemand anderem stammen: thema.css muss
    die strenge Form haben, eigen.css darf nichts nachladen."""
    try:
        css = A.vorlage_lesen(name, "thema.css", TH.GROESSE).replace("\r\n", "\n")
        eigen = A.vorlage_lesen(name, "eigen.css", CSS_GROESSE)
        folien = A.vorlage_lesen(name, "folien.js", A.MUSTER_GROESSE)
    except (A.AblageFehler, OSError) as e:
        raise TH.ThemaFehler(str(e))
    fehler = TH.form_pruefen(css) or ["Die Schrift ist kaum zu lesen: " + x for x in TH.werte_lesbar(css)]
    if fehler:
        raise TH.ThemaFehler("thema.css: " + fehler[0])
    if TH.LAEDT.search(eigen):
        raise TH.ThemaFehler("Die eigen.css der Vorlage lädt etwas nach.")
    return {"css": css, "muster": folien, "eigen": eigen}


def thema_waehlen(name):
    """Was zu einem Namen aus der Auswahl gehoert - mitgeliefert oder eigen."""
    if isinstance(name, str) and name.startswith(EIGEN):
        return eigene_vorlage(name[len(EIGEN):])
    return {"css": TH.css(name), "muster": TH.muster(sprache_jetzt())}


def themen_lage():
    """Die Auswahl beim neuen Vortrag."""
    eigene = []
    for name in A.vorlagen_namen():
        try:
            eigene.append({"name": name, "css": eigene_vorlage(name)["css"]})
        except TH.ThemaFehler as e:
            eigene.append({"name": name, "fehler": str(e)})
    zuletzt = einstellungen_datei().get("thema")
    moeglich = list(TH.NAMEN) + [EIGEN + e["name"] for e in eigene if "css" in e]
    return {"namen": list(TH.NAMEN), "eigene": eigene, "ordner": A.vorlagen_ordner(),
            "gewaehlt": zuletzt if zuletzt in moeglich else TH.NAMEN[0]}


def blatt_stand(ordner, marke):
    """Der Text eines Stands von blatt.js - Marke wie selbst erzeugt."""
    if not V.MARKE.match(marke or "") or not marke.endswith("-blatt"):
        raise ValueError("Unzulaessige Marke.")
    if not os.path.isfile(os.path.join(ordner, ".slidewright", "verlauf", marke + ".txt")):
        raise ValueError("Diesen Stand gibt es nicht.")
    return A.lesen(ordner, ".slidewright/verlauf/%s.txt" % marke, A.BLATT_GROESSE)


def probe_css(nr):
    """Die eigen.css einer Probe - oder None, wenn sie keine mitbringt."""
    eintrag = PROBEN.get(nr)
    if not eintrag or len(eintrag) < 3 or eintrag[2] is None or not PROJEKT or eintrag[0] not in OFFEN:
        return None
    return eintrag[2]


def probe_thema(nr):
    """Die thema.css einer Probe - oder None, wenn sie keine mitbringt."""
    eintrag = PROBEN.get(nr)
    if not eintrag or len(eintrag) < 4 or eintrag[3] is None or not PROJEKT or eintrag[0] not in OFFEN:
        return None
    return eintrag[3]


def probe_gilt(nr, kennung=None):
    """Der Text einer Probe - nur, wenn ihr Vortrag noch offen ist, und mit
    kennung nur fuer genau diesen Vortrag (sicherheits-pruefer, 6d)."""
    eintrag = PROBEN.get(nr)
    if not eintrag or not PROJEKT or eintrag[0] not in OFFEN:
        return None
    if kennung is not None and eintrag[0] != kennung:
        return None
    return eintrag[1]


# Was die Vorschau aus einem Vortrag in der Projektwurzel ausliefert: nur
# Dateien direkt darin mit diesen Endungen, dazu kern/. Daneben liegen dort
# die Unterlagen - ein uebernommener Vortrag, der ins Netz darf, soll sie
# nicht ueber seine eigene Adresse lesen koennen (architekt, 6a).
WEB_ENDUNGEN = (".html", ".js", ".css", ".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp",
                ".woff", ".woff2", ".ttf", ".ico")


def vorschau_adresse(kennung=None):
    """Ohne eigenen Port keine Adresse - nie die eines anderen Reiters
    (sicherheits-pruefer, 6d)."""
    v = OFFEN.get(kennung) if kennung else (OFFEN.get(PROJEKT["kennung"]) if PROJEKT else None)
    if not v or not v.get("port"):
        if kennung:
            return None
        return "http://127.0.0.1:%d%sindex.html" % (VORSCHAU_PORT or 0, PROJEKT_PRAEFIX)
    return "http://127.0.0.1:%d/%s%sindex.html" % (v["port"], v["geheim"], PROJEKT_PRAEFIX)


SPRACHEN = ("de", "en")
MIT_FENSTER = False        # die Werkstatt oeffnet ihr eigenes Fenster (Slidewright.cmd)


def sprache_windows():
    """Die Sprache der Windows-Oberflaeche, wenn es Deutsch oder Englisch ist
    (sonst Englisch); ausserhalb von Windows die des Gebietsschemas."""
    try:
        if os.name == "nt":
            import ctypes
            primaer = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
            return "de" if primaer == 0x07 else "en"
        import locale
        return "de" if (locale.getlocale()[0] or "").lower().startswith("de") else "en"
    except Exception:             # noqa: BLE001 - dann Deutsch, wie bisher
        return "de"


def sprache_jetzt():
    """Die Sprache der Oberflaeche (4. Dezember 2026): die Einstellung, sonst
    die von Windows - aber nur, wenn die Werkstatt ihr eigenes Fenster
    oeffnet. Ohne (--kein-fenster: alle Pruefungen, die eingefrorenen
    Gehaeuse) und im Pruefmodus Deutsch: Auf dem englischen Windows der
    GitHub-Laeufer las sonst jede Pruefung „Slides“ statt „Folien“ (0.16.0)."""
    gewaehlt = einstellungen_datei().get("sprache")
    if gewaehlt in SPRACHEN:
        return gewaehlt
    return sprache_windows() if MIT_FENSTER and not PRUEFMODUS else "de"


def werkstatt_adresse(kennung=None, eingebettet=False):
    """Die Adresse der Oberflaeche - fuer einen Vortrag (ohne Angabe: den,
    mit dem das Projekt geoeffnet wurde) oder fuer die Startseite."""
    a = "http://127.0.0.1:%d/werkstatt/ui/index.html?t=%s&sprache=%s" % (PORT or 0, TOKEN, sprache_jetzt())
    k = kennung or (PROJEKT["kennung"] if PROJEKT and PROJEKT.get("ablage") else None)
    if k and k in OFFEN:
        a += "&vortrag=%s" % urllib.parse.quote(k)
        v = vorschau_adresse(k)
        if v:
            a += "&v=" + urllib.parse.quote(v)
    if eingebettet:
        a += "&eingebettet=1"
    return a


def huelle_adresse():
    """Das Fenster mit Reitern (6d): eine Huelle, darin ein Rahmen je Vortrag."""
    return "http://127.0.0.1:%d/werkstatt/ui/huelle.html?t=%s&sprache=%s" % (PORT or 0, TOKEN, sprache_jetzt())


def vorschau_starten():
    """Jedem offenen Vortrag ohne Vorschau-Dienst einen starten - je
    Vortrag ein eigener, neuer Port: Eine Vorschau bekommt so keine
    Herkunft, unter der sie Dateien eines anderen Vortrags laden koennte."""
    global VORSCHAU_PORT, VORSCHAU_SERVER
    for v in list(OFFEN.values()):
        if v.get("server") is not None:
            continue
        port = freier_port()
        srv = ProtokollServer(("127.0.0.1", port), VorschauDienst)
        srv.kennung = v["kennung"]
        # Ein geheimer erster Pfadteil: Eine fremde Webseite, die den Port
        # erraet, bindet trotzdem keine Datei per <script src> ein - sie
        # muesste auch das Geheimnis kennen (offen seit 5a, mit 6d bis zu
        # acht Ports)
        srv.geheim = v["geheim"] = secrets.token_urlsafe(16)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        v["port"], v["server"] = port, srv
    haupt = OFFEN.get(PROJEKT["kennung"]) if PROJEKT else None
    VORSCHAU_PORT, VORSCHAU_SERVER = (haupt["port"], haupt["server"]) if haupt else (None, None)


def projekt_schliessen():
    """Kein Projekt mehr offen: alle Vortraege zu, ihre Vorschauen und Proben
    weg - die Werkstatt zeigt die Startseite."""
    global PROJEKT
    for alt in list(OFFEN.values()):
        _vorschau_zu(alt)
    OFFEN.clear()
    PROBEN.clear()
    PROJEKT = None
    A.projekt_setzen(None)                # nichts zeigt mehr auf das alte (N3)
    vorschau_starten()


# Doppelklick auf eine .slidewright (Nutzer, 2. Dezember 2026; Plan des
# architekt, Scheibe D). Vertraut wird NIE ueber die Datei: Liegt der Vortrag
# in einem vertrauten Projekt, geht er dort als Reiter auf; sonst fragt die
# Startseite, welchem Ordner vertraut werden soll - der Klick ist die
# Zustimmung (Regel 6). Ein heruntergeladener Ordner vertraut sich nie selbst.
OEFFNEN = None          # {"vortrag", "angebote": [...], "internet"} oder {"meldung"}
OEFFNEN_TIEFE = 4       # wie vortraege_finden: so tief sucht ein Projekt


def aus_dem_internet(datei):
    """Traegt die Datei die Markierung „aus dem Internet“ (Zone.Identifier, ZoneId 3)?"""
    if os.name != "nt":
        return False
    try:
        with open(datei + ":Zone.Identifier", encoding="utf-8", errors="replace") as f:
            return bool(re.search(r"ZoneId\s*=\s*[34]\b", f.read(2000)))
    except OSError:
        return False


def netzlaufwerk(pfad):
    """Ein verbundenes Netzlaufwerk (Z:\\…) - vor jedem Plattenzugriff gefragt."""
    if os.name != "nt" or len(pfad) < 2 or pfad[1] != ":":
        return False
    try:
        import ctypes
        return ctypes.windll.kernel32.GetDriveTypeW(pfad[:2] + "\\") == 4      # DRIVE_REMOTE
    except (AttributeError, OSError):
        return False


def doppelklick_pruefen(datei):
    """Der Vortragsordner zu einer .slidewright - oder ProjektFehler mit Satz."""
    if not isinstance(datei, str) or not datei.lower().endswith(A.DOKUMENT_ENDUNG):
        raise PJ.ProjektFehler("Das ist keine .slidewright-Datei.")
    if PJ.netzpfad(datei):
        raise PJ.ProjektFehler("Ein Vortrag auf einem Netzlaufwerk wird nicht per Doppelklick geoeffnet - "
                               "erst auf diesen Rechner kopieren.")
    datei = os.path.abspath(datei)
    if netzlaufwerk(datei):
        raise PJ.ProjektFehler("Ein Vortrag auf einem Netzlaufwerk wird nicht per Doppelklick geoeffnet - "
                               "erst auf diesen Rechner kopieren.")
    if not os.path.isfile(datei) or os.path.islink(datei) or A.ist_verweis(datei):
        raise PJ.ProjektFehler("Diese .slidewright-Datei gibt es nicht (oder sie ist ein Verweis).")
    with open(datei, "rb") as f:
        roh = f.read(A.DOKUMENT_MAX + 1)
    try:
        A.dokument_inhalt(roh)
    except A.AblageFehler as e:
        raise PJ.ProjektFehler(str(e))
    vortrag = os.path.dirname(os.path.realpath(datei))
    if PJ.netzpfad(vortrag):
        raise PJ.ProjektFehler("Dieser Vortrag liegt hinter einem Verweis auf ein Netzlaufwerk.")
    if os.path.normcase(vortrag) != os.path.normcase(os.path.dirname(datei)):
        raise PJ.ProjektFehler("Der Weg zu diesem Vortrag fuehrt ueber einen Verweis (Junction, Symlink) - "
                               "oeffne ihn dort, wo er wirklich liegt: " + vortrag)
    if not A.ist_vortrag(vortrag):
        raise PJ.ProjektFehler("Neben dieser .slidewright liegt kein Vortrag (index.html und folien.js).")
    nicht_im_programm(vortrag)
    return vortrag


def doppelklick_projekt(vortrag):
    """(Projektordner, rel) des naechsten vertrauten Vorfahren, unter dem der
    Vortrag gefunden wuerde - oder None."""
    p, teile = vortrag, []
    for _ in range(OEFFNEN_TIEFE + 1):
        if PJ.vertraut(p) and not any(t.startswith(".") for t in teile):
            return p, "/".join(reversed(teile))
        eltern = os.path.dirname(p)
        if eltern == p:
            break
        teile.append(os.path.basename(p))
        p = eltern
    return None


def doppelklick_angebote(vortrag):
    """Welche Ordner die Rueckfrage anbietet: der Vortrag selbst (der engste
    Rahmen, Vorgabe), sein Elternordner - und bei vortraege/<x> dessen Eltern."""
    aus = [vortrag]
    eltern = os.path.dirname(vortrag)
    if eltern != vortrag:
        aus.append(eltern)
        if os.path.basename(eltern).lower() == "vortraege" and os.path.dirname(eltern) != eltern:
            aus.append(os.path.dirname(eltern))
    return aus


def doppelklick(datei):
    """Beim Start mit einer .slidewright: oeffnet den Vortrag, wenn sein
    Projekt vertraut ist; sonst legt es die Rueckfrage fuer die Startseite ab."""
    global OEFFNEN
    try:
        vortrag = doppelklick_pruefen(datei)
    except (PJ.ProjektFehler, OSError, ValueError) as e:
        OEFFNEN = {"meldung": str(e)}
        return False
    zu_neu = A.dokument_passt(vortrag, WURZEL)
    if zu_neu:
        OEFFNEN = {"meldung": zu_neu}
        return False
    treffer = doppelklick_projekt(vortrag)
    if treffer:
        try:
            projekt_setzen(treffer[0], treffer[1])
            OEFFNEN = None
            return True
        except (PJ.ProjektFehler, ValueError) as e:
            OEFFNEN = {"meldung": str(e)}
            return False
    OEFFNEN = {"vortrag": vortrag, "angebote": doppelklick_angebote(vortrag),
               "internet": aus_dem_internet(os.path.abspath(datei))}
    return False


def doppelklick_sicht():
    """Was die Startseite von der offenen Rueckfrage zeigt."""
    if not OEFFNEN:
        return None
    if "meldung" in OEFFNEN:
        return {"meldung": OEFFNEN["meldung"]}
    angebote = OEFFNEN["angebote"]
    return {"name": os.path.basename(OEFFNEN["vortrag"]), "pfad": OEFFNEN["vortrag"],
            "internet": OEFFNEN["internet"],
            "angebote": [{"pfad": p, "name": os.path.basename(p) or p,
                          "art": "vertraut" if PJ.vertraut(p) else ("vortrag" if i == 0 else "projekt")}
                         for i, p in enumerate(angebote)]}


# Eine Werkstatt je Benutzer (Plan des architekt, Scheibe E): Das eigene
# Edge-Profil gibt es einmal - eine zweite Werkstatt faende ihr Fenster nicht.
# Die laufende legt instanz.json in den Benutzerordner (Port, ein eigenes
# Geheimnis - nie der Token); ein Doppelklick gibt dorthin nur den Dateipfad
# weiter (/api/weiter) und endet. Die laufende prueft wie beim Start.
INSTANZ = {"weiter": None, "mcp": None}    # mcp: Geheimnis fuer das Relay von Claude Desktop (desktop.py)
AUFGABEN = []                         # fuer die Huelle: {art: reiter|wechsel|meldung, ...}
AUFGABE_NEU = threading.Condition()


def instanz_datei():
    return os.path.join(S.ordner(), "instanz.json")


def instanz_schreiben(port):
    """Exklusiv angelegt, nur fuer diesen Benutzer lesbar (0600 ausserhalb von
    Windows; dort schuetzt die ACL von %APPDATA%) - sicherheits-pruefer 0.12.0, N5."""
    import tempfile
    INSTANZ["weiter"] = secrets.token_urlsafe(32)
    INSTANZ["mcp"] = secrets.token_urlsafe(32)
    os.makedirs(S.ordner(), exist_ok=True)               # ablage: kein Projekt (Benutzerordner)
    pfad = instanz_datei()
    roh = json.dumps({"pid": os.getpid(), "port": port, "weiter": INSTANZ["weiter"], "mcp": INSTANZ["mcp"],
                      "version": VERSION})
    fd, neu = tempfile.mkstemp(dir=S.ordner(), prefix="instanz.", suffix=".neu")   # ablage: kein Projekt (Benutzerordner)
    with io.open(fd, "w", encoding="utf-8") as f:   # ablage: kein Projekt (Benutzerordner)
        f.write(roh)
    os.replace(neu, pfad)                                # ablage: kein Projekt (Benutzerordner)


def prozess_lebt(pid):
    """Laeuft der Prozess noch? Ohne fremde Bibliothek."""
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)            # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            code = ctypes.c_ulong()
            return bool(k.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259   # STILL_ACTIVE
        finally:
            k.CloseHandle(h)
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return False                                     # gehoert einem anderen Benutzer
    except OSError:
        return False


def beweis(weiter, zufall):
    import hmac
    return hmac.new(weiter.encode("utf-8"), zufall.encode("utf-8"), hashlib.sha256).hexdigest()


def instanz_wegraeumen(weiter):
    """Nur, wenn noch dieselbe verwaiste Datei da liegt - eine zweite Werkstatt
    kann sie inzwischen ersetzt haben (sicherheits-pruefer 0.12.0, N4)."""
    try:
        with open(instanz_datei(), encoding="utf-8") as f:
            if json.load(f).get("weiter") != weiter:
                return
        os.remove(instanz_datei())                       # ablage: kein Projekt (Benutzerordner)
    except (OSError, ValueError, AttributeError):
        pass


def instanz_loeschen():
    """Nur die eigene - eine neuere Werkstatt kann sie schon ersetzt haben."""
    try:
        with open(instanz_datei(), encoding="utf-8") as f:
            if json.load(f).get("pid") == os.getpid():
                os.remove(instanz_datei())                   # ablage: kein Projekt (Benutzerordner)
    except (OSError, ValueError, AttributeError):
        pass


def an_laufende_weitergeben(datei):
    """Laeuft schon eine Werkstatt dieses Benutzers? Dann bekommt sie den Pfad
    (oder nur „nach vorn“) - True heisst: diese hier endet.

    Wer auf dem Port antwortet, muss es sein (sicherheits-pruefer 0.12.0, M1):
    Der Prozess aus instanz.json lebt, und der Dienst beweist das Geheimnis
    (HMAC ueber eine Zufallszahl) - erst dann geht der Pfad hinaus. Sonst ist
    die Datei verwaist: weg damit, und diese Werkstatt startet selbst."""
    try:
        with open(instanz_datei(), encoding="utf-8") as f:
            d = json.load(f)
        port, weiter, pid = int(d["port"]), str(d["weiter"]), d.get("pid")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False
    if not prozess_lebt(pid) or not 0 < port < 65536:
        instanz_wegraeumen(weiter)
        return False
    FE.vorn_erlauben()

    def senden(daten):
        anfrage = urllib.request.Request("http://127.0.0.1:%d/api/weiter" % port, method="POST",
                                         data=json.dumps(daten).encode("utf-8"),
                                         headers={"X-Weiter": weiter, "Content-Type": "application/json"})
        with urllib.request.urlopen(anfrage, timeout=5) as a:
            return json.loads(a.read().decode("utf-8"))
    for versuch in range(3):
        try:
            zufall = secrets.token_hex(16)
            antwort = senden({"zufall": zufall})
            if not isinstance(antwort, dict) or not secrets.compare_digest(
                    str(antwort.get("beweis") or ""), beweis(weiter, zufall)):
                break                                    # antwortet, ist es aber nicht
            antwort = senden({"datei": os.path.abspath(datei) if datei else None})
            return isinstance(antwort, dict) and antwort.get("ok") is True
        except (OSError, ValueError):
            time.sleep(1.0 + versuch)
    instanz_wegraeumen(weiter)
    return False


def aufgabe(eintrag):
    with AUFGABE_NEU:
        AUFGABEN.append(eintrag)
        del AUFGABEN[:-5]
        AUFGABE_NEU.notify_all()


def weiter_bedienen(datei):
    """Was die laufende Werkstatt mit einem weitergegebenen Doppelklick tut."""
    global OEFFNEN
    if not datei:
        FE.nach_vorn()
        return
    try:
        vortrag = doppelklick_pruefen(datei)
    except (PJ.ProjektFehler, OSError, ValueError) as e:
        aufgabe({"art": "meldung", "text": str(e)})
        FE.nach_vorn()
        return
    zu_neu = A.dokument_passt(vortrag, WURZEL)
    if zu_neu:
        aufgabe({"art": "meldung", "text": zu_neu})
        FE.nach_vorn()
        return
    treffer = doppelklick_projekt(vortrag)
    if treffer and PROJEKT and os.path.normcase(os.path.realpath(treffer[0])) == \
            os.path.normcase(os.path.realpath(PROJEKT["ordner"])):
        try:
            v = reiter_auf(treffer[1])
            aufgabe({"art": "reiter", "kennung": v["kennung"]})
        except PJ.ProjektFehler as e:
            aufgabe({"art": "meldung", "text": str(e)})
    else:
        # Ein anderes Projekt: nichts wechselt ungefragt - die Huelle bietet es an
        OEFFNEN = {"vortrag": vortrag, "angebote": [treffer[0]] if treffer else doppelklick_angebote(vortrag),
                   "internet": aus_dem_internet(datei)}
        aufgabe({"art": "wechsel", "name": os.path.basename(vortrag)})
    FE.nach_vorn()


def projekt_wechseln(ordner, vortrag=None):
    """Ein anderes Projekt oder einen anderen Vortrag oeffnen: neue Kennung,
    neuer Vorschau-Port, alte Proben weg. Liefert die neue Adresse."""
    with WECHSEL:
        runden_anhalten()
        projekt_setzen(ordner, vortrag)
        vorschau_starten()
        return werkstatt_adresse()


BAUTEILE = os.path.join(WURZEL, "kern", "bauteile.js")
KERN_SPERRE = threading.Lock()      # nie zwei „kern/ aktualisieren“ zugleich


def _summe(roh):
    """SHA-256 einer bauteile.js - Zeilenenden und BOM zaehlen nicht (git
    kann beim Auschecken CRLF daraus machen)."""
    if roh is None:
        return None
    if roh.startswith(codecs.BOM_UTF8):
        roh = roh[3:]
    return hashlib.sha256(roh.replace(b"\r\n", b"\n")).hexdigest()


# Dateiattribute, unter denen Windows den Inhalt erst aus dem Netz holt
NUR_ONLINE = 0x1000 | 0x40000 | 0x400000   # OFFLINE | RECALL_ON_OPEN | RECALL_ON_DATA_ACCESS


def _projektdatei(ablage, rel, hoechstens):
    """Eine Datei aus einem Vortrag als Bytes - oder None. Mit denselben
    Vorsichten wie jedes andere Lesen: kein Verweis auf dem Weg, ein
    einziger Name, keine Datei, die OneDrive erst aus dem Netz holen
    muesste, eine Groessengrenze (sicherheits-pruefer, 7a)."""
    pfad = ablage
    if A.ist_verweis(pfad):
        return None
    for teil in rel.split("/"):
        pfad = os.path.join(pfad, teil)
        if A.ist_verweis(pfad):
            return None
    try:
        st = os.lstat(pfad)
        if not os.path.isfile(pfad) or st.st_nlink > 1 or st.st_size > hoechstens or \
                getattr(st, "st_file_attributes", 0) & NUR_ONLINE:
            return None
        with open(pfad, "rb") as f:
            return f.read(hoechstens)
    except OSError:
        return None


# Begrenzt: laeuft bei jedem GET /api/lage, und [^>]* lief sonst von jedem
# "<script" ohne ">" bis ans Dateiende (sicherheits-pruefer, 7c)
SKRIPT_QUELLE = re.compile(r"""<script\b[^>]{0,500}?\bsrc\s*=\s*["']([^"'<>]{1,500})["']""", re.I)


def bauteile_lage(ablage):
    """Was lage() ueber die Bauteile sagt. Nur fuer Messlaeufe: Mit
    --pruefmodus und SW_PRUEF_OHNE_BAUTEILE=1 heisst es "fehlt" - dann
    kennt das Modell keine Bauteile (der Vergleichslauf ohne, Fahrplan 7a).
    Ohne den Schalter wird die Variable nicht beachtet."""
    if PRUEFMODUS and os.environ.get("SW_PRUEF_OHNE_BAUTEILE") == "1":
        return "fehlt"
    return bauteile_stand(ablage)


def bauteile_stand(ablage):
    """Hat dieser Vortrag die Bauteile der Werkstatt (Fahrplan 7)?

    "aktuell": seine index.html laedt bauteile.js, und es ist dieselbe wie
    die der Werkstatt - dann sagt die Oberflaeche dem Modell, was es gibt.
    "fehlt": die index.html laedt keine (aelterer Vortrag, kern/ ohne sie).
    "abweichend": sie laedt eine andere Fassung - deren Beschreibungen
    kennt die Werkstatt nicht, und Text aus einem Projekt kommt nie in den
    Prompt. Gelesen wird nur fuer die Pruefsumme; nichts davon geht hinaus.

    Eine Anzeige, ob die Fassung passt - keine Sicherheitsgrenze: Eine
    bilder.js kann window.BAUTEIL in der Vorschau ueberschreiben. Dann
    beschreibt der Prompt etwas, das dort nicht laeuft; Text aus dem
    Projekt kommt trotzdem nie hinein."""
    roh = _projektdatei(ablage, "index.html", 1_000_000)
    if roh is None:
        return "fehlt"
    # Kommentare zuerst weg: ein auskommentiertes <script src="../kern/…">
    # taeuschte sonst "aktuell" vor (sicherheits-pruefer, 7a)
    seite = A.ohne_kommentare(roh.decode("utf-8", "replace"))
    m = EZ.LADER.search(seite)
    liste = re.findall(r"""['"]([^'"]+)['"]""", m.group("liste")) if m else []
    liste += SKRIPT_QUELLE.findall(seite)
    namen = [x.split("?")[0].replace("\\", "/") for x in liste]
    treffer = [x for x in namen if x.split("/")[-1] == "bauteile.js"]
    if not treffer:
        return "fehlt"
    if len(treffer) > 1:
        return "abweichend"       # zwei Fassungen auf einer Seite - welche gilt, weiss niemand
    rel = treffer[0]
    if rel == "../kern/bauteile.js":
        return "aktuell"          # die Vorschau liefert ../kern/ aus dem kern/ der Werkstatt
    if rel != "kern/bauteile.js":
        return "abweichend"
    if A.ohne_kern(ablage):
        return "aktuell"          # kein eigenes kern/ - die Vorschau liefert das der Werkstatt
    kopie = _projektdatei(ablage, "kern/bauteile.js", 2_000_000)
    if kopie is None:
        return "fehlt"
    try:
        with open(BAUTEILE, "rb") as f:
            eigene = _summe(f.read())
    except OSError:
        return "fehlt"
    return "aktuell" if _summe(kopie) == eigene else "abweichend"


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


def waehler_oeffnen(art, titel=None):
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
        fertig = subprocess.run([sys.executable, os.path.join(HIER, "dialog.py"), art] + ([titel] if titel else []),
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
    # Feste Typen fuer alles, was die Werkstatt und ein Vortrag ausliefern.
    # Ohne sie fragt Python die Windows-Registry - und die kann falsch sein
    # (gesehen auf dem Laeufer von GitHub: .mjs nicht als JavaScript, pdf.js
    # lud nicht). Ein Modul mit falschem Typ laedt der Browser gar nicht.
    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map, **{
        ".html": "text/html", ".htm": "text/html", ".js": "text/javascript", ".mjs": "text/javascript",
        ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png",
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp",
        ".ico": "image/x-icon", ".pdf": "application/pdf", ".md": "text/plain", ".txt": "text/plain",
        ".woff2": "font/woff2", ".woff": "font/woff", ".wasm": "application/wasm"})

    def __init__(self, *a, **k):
        super().__init__(*a, directory=WURZEL, **k)

    def log_message(self, form, *args):
        pass                                   # das Terminal bleibt ruhig

    def send_error(self, code, message=None, explain=None):
        # Ins Protokoll: welcher Endpunkt, welcher Code - nie die Adresse
        # selbst (Token, Dateinamen aus dem Projekt) und kein 404 fuer Dateien
        try:
            pfad = urllib.parse.urlparse(self.path).path
            if code >= 400 and (pfad.startswith("/api/") or code != 404):
                PR.ereignis("http_fehler", code=code, methode=self.command,
                            endpunkt=pfad[5:].replace("/", ".") if re.match(r"^/api/[a-z/]{1,30}$", pfad)
                            else "statisch", nachricht=message)
        except Exception:                                # noqa: BLE001
            pass
        return super().send_error(code, message, explain)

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
        reiter = self._reiter() if rein.startswith(PROJEKT_PRAEFIX) else None
        if reiter and not PJ.netzpfad(reiter["ablage"]):
            # /projekt/ ist die Ablage dieses einen Vortrags - nie der Projektbaum
            basis, rest = reiter["ablage"], rein[len(PROJEKT_PRAEFIX):]
            # Ein Vortrag ohne eigenes kern/ (2. Dezember 2026): kern/ der Werkstatt
            if rest.startswith("kern/") and not os.path.lexists(os.path.join(basis, "kern")):
                basis, rest = os.path.join(WURZEL, "kern"), rest[len("kern/"):]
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

    def _reiter(self):
        """Welcher offene Vortrag unter /projekt/ liegt. Auf dem Hauptport
        nur der einer abgelegten Probe (?probe=); die Vorschau ueberschreibt
        das mit ihrem eigenen."""
        frage = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        eintrag = PROBEN.get((frage.get("probe") or [""])[0])
        return OFFEN.get(eintrag[0]) if eintrag and PROJEKT else None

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
        # Die Bauteile der Werkstatt selbst: Aus ihnen liest die Oberflaeche,
        # was sie dem Modell ueber jedes Bauteil sagt (Fahrplan 7) - aus der
        # eigenen Datei, nie aus einer, die ein Projekt mitbringt. Ein
        # Vortrag laedt sich daraus nicht.
        if voll == os.path.normcase(os.path.realpath(BAUTEILE)):
            return True
        # Dazu die drei uebrigen Dateien aus kern/ der Werkstatt fuer die
        # Spielflaeche der Bauteilbibliothek (schaufenster.html, 27. November
        # 2026). Code der Werkstatt, kein Projektinhalt; eine folien.js gibt
        # es hier weiter nicht, also laedt sich auch kein Vortrag daraus.
        if voll in [os.path.normcase(os.path.realpath(os.path.join(WURZEL, "kern", n)))
                    for n in ("stil.css", "helfer.js", "vortrag.js", "arbeitsblatt.js", "arbeitsblatt.css")]:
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
        reiter = self._reiter()
        if PROJEKT and reiter and reiter["vortrag"] == "" and \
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
        probe = getattr(self, "_probe_csp", False)
        if probe:
            self.send_header("Content-Security-Policy", PROBE_CSP)
        if self._eigener_port() == PORT:
            # Den Hauptport bettet niemand ein - nur die Werkstatt selbst
            # darf in die Huelle mit den Reitern (6d, dieselbe Herkunft).
            # Eine Probe nie: Ohne sandbox gerahmt, liefe ungepruefter Code
            # beim Elternfenster und laese den Token (sicherheits-pruefer, 6d).
            # Und die Werkstatt teilt ihr Fenster mit keinem Popup.
            pfad = urllib.parse.urlparse(self.path).path
            # Dazu die Spielflaeche der Bauteilbibliothek: nur Code der
            # Werkstatt, gerahmt mit sandbox ohne allow-same-origin
            eigen = pfad in ("/werkstatt/ui/index.html", "/werkstatt/ui/schaufenster.html") and not probe
            if pfad in ANSICHT_CSP and not probe:
                # Die Betrachter fuer PDF und HTML von Slidewright (30.11.):
                # gerahmt ohne Herkunft, nichts aus dem Netz, keine Verbindung
                self.send_header("Content-Security-Policy", ANSICHT_CSP[pfad] % {"port": PORT})
            else:
                self.send_header("Content-Security-Policy",
                                 "frame-ancestors 'self'" if eigen else "frame-ancestors 'none'")
            if pfad.startswith("/werkstatt/fremd/pdfjs/") and pfad.endswith(".mjs"):
                # pdf.js ist oeffentlicher Code; die abgeschottete PDF-Seite
                # (Herkunft "null") darf ihn nur mit diesem Kopf als Modul laden
                self.send_header("Access-Control-Allow-Origin", "*")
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
        if pfad == "/werkstatt/druck.html":
            # Eine Seite zum Drucken als PDF - die Nummer ist der Zugang; die
            # Antwort traegt PROBE_CSP (wegen ?probe=): nichts nachladen,
            # keine Verbindung, kein Rahmen
            text = druck_text((frage.get("probe") or [""])[0])
            if text is None:
                self.send_error(404, "Diese Seite gibt es nicht (mehr).")
                return
            daten = text.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(daten)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(daten)
            return
        if pfad == "/werkstatt/blattprobe.js":
            # Die Daten einer Blatt-Probe - die Nummer ist der Zugang, wie bei Folien
            text = blatt_probe_text((frage.get("probe") or [""])[0])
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
            return
        if pfad.endswith("/eigen.css") and probe_css((frage.get("probe") or [""])[0]) is not None:
            return self._probe_css_liefern(probe_css((frage.get("probe") or [""])[0]))
        if pfad.endswith("/thema.css") and probe_thema((frage.get("probe") or [""])[0]) is not None:
            return self._probe_css_liefern(probe_thema((frage.get("probe") or [""])[0]))
        if pfad.endswith("/index.html") and frage.get("probe"):
            return self._probe_seite()

        if pfad.startswith("/api/"):
            if not self._befugt() or not self._projekt_passt(pfad):
                return
            if pfad == "/api/projekte":
                return self._projekte()
            if pfad == "/api/leben":
                lebenszeichen()
                return self._json({"ok": True})
            if pfad == "/api/reiter":
                return self._reiter_liste()
            if pfad == "/api/ki":
                return self._json(modellstand())
            if pfad == "/api/einstellungen":
                return self._json(einstellungen_antwort())
            if pfad == "/api/themen":
                # Die Gestaltungsvorlagen fuer einen neuen Vortrag, dazu die zuletzt gewaehlte
                return self._json(themen_lage())
            if pfad == "/api/thema":
                return self._thema_lesen()
            if pfad == "/api/codex":
                if not KC.programm():
                    self.send_error(404, "Codex ist nicht installiert")
                    return
                return self._json(KC.anmeldestand())
            if pfad == "/api/agy":
                if not KY.programm():
                    self.send_error(404, "Die Antigravity CLI ist nicht installiert")
                    return
                return self._json(KY.anmeldestand())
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
            if pfad == "/api/blatt":
                return self._blatt_lesen()
            if pfad == "/api/chat":
                return self._chat_lesen()
            if pfad == "/api/bau":
                return self._bau_lesen()
            if pfad == "/api/readme":
                return self._readme_lesen()
            if pfad == "/api/folien":
                return self._folien_lesen()
            if pfad == "/api/css":
                return self._css_lesen()
            if pfad == "/api/fenster":
                return self._json(FE.stand())
            if pfad == "/api/waehlen":
                return self._waehlen()
            if pfad == "/api/vortraege":
                return self._json({"vortraege": vortraege()})
            if pfad == "/api/lage":
                return self._lage()
            if pfad == "/api/verlauf":
                return self._verlauf_lesen()
            if pfad == "/api/baum":
                return self._baum()
            if pfad == "/api/aufgabe":
                return self._aufgabe()
            if pfad == "/api/update":
                return self._json(update_sicht())
            if pfad == "/api/datei":
                return self._datei()
            if pfad == "/api/quellen":
                return self._quellen_lesen()
            if pfad == "/api/schluessel":
                return self._json(S.auskunft())
            if pfad == "/api/desktop":
                return self._desktop_stand()
            self.send_error(404)
            return

        if self._statisch_verboten() or not self._hauptport_darf(pfad):
            self.send_error(404)
            return
        super().do_GET()

    # ------------------------------------------------------------ Zugang

    def _weiter(self):
        """Ein Doppelklick, den eine zweite Werkstatt weitergibt (Scheibe E).
        Ohne Token, aber nur mit dem Geheimnis aus instanz.json, ohne Origin
        (ein Browser schickt bei fremden Seiten einen) und nur ein Dateipfad -
        geprueft wird wie beim Start, vertraut wird nie."""
        weiter = INSTANZ.get("weiter")
        if not weiter or self.headers.get("Origin") or \
                not secrets.compare_digest(self.headers.get("X-Weiter") or "", weiter):
            self.send_error(403, "Nein.")
            return
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            d = json.loads(self.rfile.read(min(laenge, 8000)).decode("utf-8") or "{}")
        except ValueError:
            d = {}
        d = d if isinstance(d, dict) else {}
        zufall = d.get("zufall")
        if isinstance(zufall, str) and 16 <= len(zufall) <= 128:
            # Nur der Beweis, dass hier wirklich die Werkstatt antwortet (M1)
            return self._json({"beweis": beweis(weiter, zufall)})
        datei = d.get("datei")
        weiter_bedienen(datei if isinstance(datei, str) and len(datei) < 2000 else None)
        return self._json({"ok": True})

    def _mcp(self):
        """Das Relay von Claude Desktop (desktop.py). Ohne Token, ohne Origin
        (ein Browser schickt bei fremden Seiten einen). {zufall}: nur der
        Beweis, dass hier die Werkstatt antwortet - ohne Geheimnis, damit das
        Relay es erst nach dem Beweis sendet. {werkzeug, eingabe}: nur mit
        dem Geheimnis aus instanz.json."""
        geheim = INSTANZ.get("mcp")
        if not geheim or self.headers.get("Origin"):
            self.send_error(403, "Nein.")
            return
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            d = json.loads(self.rfile.read(min(laenge, 200_000)).decode("utf-8") or "{}")
        except ValueError:
            d = {}
        d = d if isinstance(d, dict) else {}
        zufall = d.get("zufall")
        if isinstance(zufall, str) and 16 <= len(zufall) <= 128:
            return self._json({"beweis": beweis(geheim, zufall)})
        if not secrets.compare_digest(self.headers.get("X-Slidewright-MCP") or "", geheim):
            self.send_error(403, "Nein.")
            return
        name = d.get("werkzeug")
        if not isinstance(name, str) or name not in DT.NAMEN:
            self.send_error(400, "Unbekanntes Werkzeug")
            return
        text = DT.ausfuehren(name, d.get("eingabe"))
        PR.ereignis("desktop", werkzeug=name, zeichen=len(text))
        return self._json({"text": text})

    def _desktop_stand(self):
        """Fuer das Blatt Claude Desktop: Freigabe des offenen Projekts, die
        Leseliste ab n, Stopp, ob die Erweiterung schon abgelegt ist."""
        frage = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        try:
            ab = max(0, int((frage.get("ab") or ["0"])[0]))
        except ValueError:
            ab = 0
        stand = DT.liste_ab(ab)
        stand["freigegeben"] = bool(PROJEKT) and PJ.desktop_an(PROJEKT["ordner"])
        stand["projekte"] = [p["name"] for p in PJ.desktop_freigegeben()]
        stand["bereit"] = bool(INSTANZ.get("mcp"))
        stand["abgelegt"] = os.path.isfile(os.path.join(S.ordner(), DT.MCPB_NAME))
        return self._json(stand)

    def _desktop_tun(self):
        """{tun: freigeben | entziehen | anhalten | weiter | einrichten}."""
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            tun = json.loads(self.rfile.read(min(laenge, 1000)).decode("utf-8")).get("tun")
        except (ValueError, AttributeError):
            tun = None
        if tun == "entziehen":
            LS.auszuege_leeren()
        if tun in ("freigeben", "entziehen"):
            if not PROJEKT or not PJ.desktop_setzen(PROJEKT["ordner"], tun == "freigeben"):
                return self._json({"ok": False, "fehler": "Kein offenes Projekt."})
            PR.ereignis("desktop", tun=tun)
        elif tun in ("anhalten", "weiter"):
            DT.anhalten(tun == "anhalten")
            PR.ereignis("desktop", tun=tun)
        elif tun == "einrichten":
            try:
                ziel = DT.mcpb_ablegen(VERSION)
            except OSError as e:
                return self._json({"ok": False, "fehler": "Konnte die Erweiterung nicht ablegen (%s)."
                                   % type(e).__name__})
            if not PRUEFMODUS and os.name == "nt":
                explorer = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "explorer.exe")
                subprocess.Popen(explorer + ' /select,"' + ziel + '"')   # noqa: S603 - fester Pfad
            PR.ereignis("desktop", tun=tun)
        else:
            self.send_error(400, "Erwartet: tun = freigeben, entziehen, anhalten, weiter oder einrichten")
            return
        return self._json(dict(ok=True))

    def _update(self):
        """{tun: nachsehen | laden | einspielen} - jedes nur auf Klick."""
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            tun = json.loads(self.rfile.read(min(laenge, 1000)).decode("utf-8")).get("tun")
        except (ValueError, AttributeError):
            tun = None
        try:
            if tun == "nachsehen":
                threading.Thread(target=update_nachsehen, daemon=True).start()
            elif tun == "laden":
                if not update_laden():
                    return self._json(dict(update_sicht(), fehler="Gerade gibt es nichts zu laden."))
            elif tun == "einspielen":
                update_einspielen()
            else:
                self.send_error(400, "Erwartet: tun = nachsehen, laden oder einspielen")
                return
        except UP.UpdateFehler as e:
            return self._json(dict(update_sicht(), fehler=str(e)))
        return self._json(update_sicht())

    def _aufgabe(self):
        """Was die Huelle tun soll (ab=n). Kurzes Nachfragen, kein Warten: Eine
        lange offene Anfrage belegte dauerhaft eine der sechs Verbindungen je
        Herkunft, mit denen die Runden rechnen."""
        frage = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        try:
            ab = max(0, int((frage.get("ab") or ["0"])[0]))
        except ValueError:
            ab = 0
        with AUFGABE_NEU:
            ab = min(ab, len(AUFGABEN))       # eine frische Huelle fragt mit einer grossen Zahl: nur Neues
            return self._json({"aufgaben": AUFGABEN[ab:], "ab": len(AUFGABEN)})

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
        # Jede Anfrage der Oberflaeche ist Arbeit: ein Bau fragt laufend nach
        # (/api/ki/runde) - der Dienst endet dann nicht aus Stille
        if urllib.parse.urlparse(self.path).path != "/api/tschuess":
            lebenszeichen(arbeit=True)
        return True

    def _vortrag(self):
        frage = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        return (frage.get("vortrag") or [""])[0]

    # Was ein offenes Projekt braucht - mit der passenden Kennung
    BRAUCHT_PROJEKT = ("/api/folien", "/api/css", "/api/chat", "/api/verlauf",
                       "/api/lage", "/api/export", "/api/probe", "/api/probelauf",
                       "/api/ki/runde", "/api/ki/stopp", "/api/bau", "/api/readme", "/api/kern",
                       "/api/quellen", "/api/veroeffentlichen", "/api/blatt")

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
            # Der Vortrag dieses Reiters - nicht der, mit dem das Projekt aufging
            hier = OFFEN.get(self._vortrag())
            offen = {"name": PROJEKT["name"], "ordner": PROJEKT["ordner"],
                     "vortrag": hier["vortrag"] if hier else None,
                     "vortrag_name": hier["name"] if hier else None,
                     "offene": [v["vortrag"] for v in OFFEN.values()],
                     "vortraege": PROJEKT.get("vortraege") or []}
        return self._json({"offen": offen, "liste": PJ.liste(), "oeffnen": doppelklick_sicht()})

    def _reiter_liste(self):
        """Was die Huelle zeigt (6d): die offenen Vortraege mit ihren
        Adressen, der zuletzt aktive, und die Startseite. Unter der Sperre
        des Wechsels - mitten darin haette ein Reiter noch keinen Port."""
        with WECHSEL:
            return self._reiter_liste_ohne_sperre()

    def _reiter_liste_ohne_sperre(self):
        reiter = [{"kennung": v["kennung"], "name": v["name"], "rel": v["vortrag"],
                   "adresse": werkstatt_adresse(v["kennung"], eingebettet=True)}
                  for v in list(OFFEN.values())]
        aktiv = PJ.aktiv(PROJEKT["ordner"]) if PROJEKT else None
        return self._json({
            "projekt": PROJEKT["name"] if PROJEKT else None,
            "reiter": reiter,
            "aktiv": next((r["kennung"] for r in reiter if r["rel"] == aktiv),
                          reiter[0]["kennung"] if reiter else None),
            "start": "http://127.0.0.1:%d/werkstatt/ui/index.html?t=%s&eingebettet=1&sprache=%s" % (
                PORT or 0, TOKEN, sprache_jetzt()),
        })

    def _reiter_tun(self):
        """{tun: "auf", rel} | {tun: "zu", kennung} | {tun: "aktiv", kennung}"""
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
            if tun == "auf":
                rel = str(daten.get("rel") or "").replace("\\", "/").strip("/")
                v = reiter_auf(rel)
                return self._json({"kennung": v["kennung"], "name": v["name"], "rel": v["vortrag"],
                                   "adresse": werkstatt_adresse(v["kennung"], eingebettet=True)})
            if tun == "zu":
                reiter_zu(daten.get("kennung"))
                return self._json({"ok": True})
            if tun == "aktiv":
                v = offener(daten.get("kennung"))
                PJ.aktiv_merken(PROJEKT["ordner"], v["vortrag"])
                return self._json({"ok": True})
        except Gewechselt as e:
            return self._json({"fehler": str(e)}, 409)
        except PJ.ProjektFehler as e:
            return self._json({"fehler": str(e)})
        self.send_error(400, "Erwartet: tun = auf, zu oder aktiv")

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
            if tun == "zeigen":
                # Im Explorer zeigen - nur einen Ordner aus der eigenen Liste,
                # nie einen beliebigen Pfad. Loeschen tut die Werkstatt nie:
                # ein Projekt sind die Unterlagen des Nutzers (dort im Papierkorb)
                pfad = str(daten.get("pfad") or "")
                bekannt = [p["pfad"] for p in PJ.liste() if not p.get("fehlt")]
                if pfad not in bekannt or not os.path.isdir(pfad):
                    return self._json({"fehler": "Diesen Ordner gibt es in der Liste nicht."})
                if not PRUEFMODUS:
                    if os.name == "nt":
                        os.startfile(pfad)                      # noqa: S606 - nur ein Ordner der eigenen Liste
                    else:
                        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", pfad],
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return self._json({"gezeigt": pfad})
            if tun == "oeffnen":
                # Ein Dialog fuer beides: einen Ordner mit Unterlagen waehlen
                # oder darin mit „Neuer Ordner“ einen anlegen (Nutzer, 27.11.)
                pfad = daten.get("pfad") or waehler_oeffnen(
                    "ordner", "Projektordner wählen – oder mit „Neuer Ordner“ einen anlegen")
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
            if tun == "doppelklick":
                # Die Antwort auf die Rueckfrage nach einem Doppelklick: welchem der
                # angebotenen Ordner vertraut wird - nur einem aus der Liste
                global OEFFNEN
                if not OEFFNEN or "angebote" not in OEFFNEN:
                    return self._json({"fehler": "Es gibt keine offene Rueckfrage."})
                if daten.get("nein"):
                    OEFFNEN = None
                    return self._json({"ok": True})
                wahl = daten.get("wahl")
                if not isinstance(wahl, int) or isinstance(wahl, bool) or not 0 <= wahl < len(OEFFNEN["angebote"]):
                    return self._json({"fehler": "Diese Wahl gibt es nicht."})
                pfad = OEFFNEN["angebote"][wahl]
                # Genau der Ordner, den der Knopf nannte - die Liste kann sich
                # inzwischen geaendert haben (sicherheits-pruefer 0.12.0, N2)
                if daten.get("pfad") != pfad:
                    return self._json({"fehler": "Die Auswahl hat sich geändert - bitte noch einmal wählen."})
                frage = PJ.pruefen(pfad)
                if frage and not daten.get("bestaetigt") and not PJ.vertraut(pfad):
                    return self._json({"rueckfrage": frage, "pfad": pfad})
                nicht_im_programm(pfad)
                rel = os.path.relpath(OEFFNEN["vortrag"], pfad).replace(os.sep, "/")
                rel = "" if rel == "." else rel
                OEFFNEN = None
                return self._json({"adresse": projekt_wechseln(PJ.vertrauen(pfad), rel)})
            if tun == "neu":
                eltern = daten.get("eltern") or waehler_oeffnen("ordner")
                if not eltern:
                    return self._json({"abgebrochen": True})
                nicht_im_programm(os.path.join(eltern, "x"))
                ziel = PJ.neu_ordner(eltern, daten.get("name"))
                return self._json({"adresse": projekt_wechseln(PJ.vertrauen(ziel))})
            if tun == "schliessen":
                # Projekt schliessen (Nutzer, 28.11.): zur Startseite, alle Reiter zu
                with WECHSEL:
                    runden_anhalten()
                    projekt_schliessen()
                    return self._json({"adresse": werkstatt_adresse()})
            if tun == "ordner_neu":
                # Unter derselben Sperre wie ein Wechsel: nie im eben verlassenen Projekt (N3)
                with WECHSEL:
                    if not PROJEKT:
                        raise PJ.ProjektFehler("Kein Projekt offen.")
                    ziel = A.ordner_anlegen(str(daten.get("rel") or ""), PROJEKT["ordner"])
                    return self._json({"ordner": os.path.relpath(ziel, PROJEKT["ordner"]).replace(os.sep, "/")})
            if tun == "loeschen":
                # Aus dem Projektbaum in den Papierkorb (Nutzer, 12.12.): der erste
                # Klick fragt und nennt, was es ist - erst der zweite tut es
                return self._json(loeschen(daten.get("rel"), daten.get("marke"), FE.griff()))
            if tun in ("vorlage_neu", "vorlage_oeffnen"):
                # Eine eigene Gestaltungsvorlage ist ein Vortrag im Projekt
                # „Vorlagen“ (Scheibe 3): Der Klick oeffnet dieses Projekt
                name = str(daten.get("name") or "").strip()
                sperren_setzen()
                ordner = A.vorlagen_ordner()
                nicht_im_programm(ordner)
                # Liegt dort schon etwas, dem noch nie vertraut wurde, kann es von
                # jemand anderem sein: sagen, was der Klick bedeutet (N5)
                try:
                    da = bool(os.listdir(ordner))
                except OSError:
                    da = False
                if da and not PJ.vertraut(ordner) and daten.get("bestaetigt") is not True:
                    return self._json({"rueckfrage": PJ.pruefen(ordner) or
                                       "Das öffnet den Ordner „%s“ als Projekt: Der Code der Vorlagen darin läuft in der "
                                       "Vorschau, und das Modell darf darin lesen. Vorlagen von anderen vorher ansehen."
                                       % ordner})
                if tun == "vorlage_neu":
                    try:
                        thema = thema_waehlen(daten.get("thema"))
                    except TH.ThemaFehler as e:
                        return self._json({"fehler": str(e)})
                    if "/" in name or "\\" in name:
                        raise A.AblageFehler("Der Name einer Vorlage ist ein einzelner Ordnername.")
                    A.vorlagen_ordner_anlegen()
                    PJ.pruefen(ordner)
                    A.neuer_vortrag(name, WURZEL, ordner, thema=dict(thema, folien=thema["muster"]))
                elif name not in A.vorlagen_namen():
                    raise A.AblageFehler("Diese Vorlage gibt es nicht.")
                return self._json({"adresse": projekt_wechseln(PJ.vertrauen(ordner), name)})
            if tun in ("vortrag_oeffnen", "vortrag_neu"):
                if not PROJEKT:
                    raise PJ.ProjektFehler("Kein Projekt offen.")
                rel = str(daten.get("rel") or "").replace("\\", "/").strip("/")
                if tun == "vortrag_neu":
                    # Mit titel: eine Titelfolie statt der Beispiele - den Rest baut der Chat
                    titel = daten.get("titel")
                    # Mit thema: eine Kopie der gewaehlten Gestaltungsvorlage (18. Dezember 2026)
                    name = daten.get("thema")
                    thema = None
                    if name is not None:
                        try:
                            thema = thema_waehlen(name)
                        except TH.ThemaFehler as e:
                            return self._json({"fehler": str(e)})
                    ziel = A.neuer_vortrag(rel, WURZEL, titel=str(titel)[:200] if titel is not None else None,
                                           thema=thema)
                    if name is not None:
                        einstellung_setzen({"thema": name})
                    # So, wie er auf der Platte heisst - die Suche findet ihn so
                    rel = os.path.relpath(os.path.realpath(ziel),
                                          os.path.realpath(PROJEKT["ordner"])).replace(os.sep, "/")
                if daten.get("reiter"):
                    # In der Huelle (6d): ein Reiter mehr, die anderen bleiben offen
                    v = reiter_auf(rel)
                    return self._json({"reiter": v["kennung"]})
                return self._json({"adresse": projekt_wechseln(PROJEKT["ordner"], rel)})
        except A.AblageFehler as e:
            return self._json({"fehler": str(e)})
        except PJ.ProjektFehler as e:
            return self._json({"fehler": str(e)})
        except OSError as e:
            return self._json({"fehler": "Das ging nicht (%s)." % type(e).__name__})
        self.send_error(400, "Erwartet: tun = oeffnen, neu, vergessen, zeigen, loeschen, vortrag_oeffnen oder vortrag_neu")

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

    def _veroeffentlichen(self):
        """Der Vortrag als eine Datei, neben seine index.html geschrieben
        (Nutzer, 29. November 2026) - gebaut wie beim Herunterladen,
        geschrieben nur ueber ablage.veroeffentlichen. Kein Rumpf: Was
        hinausgeht, baut der Dienst selbst aus der Platte."""
        try:
            ordner = vortragsordner(self._vortrag())
        except Gewechselt as e:
            self.send_error(409, str(e))
            return
        except Exception as e:
            self.send_error(400, str(e))
            return
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            daten = json.loads(self.rfile.read(min(laenge, 1000)).decode("utf-8") or "{}") if laenge else {}
        except ValueError:
            daten = {}
        blatt = isinstance(daten, dict) and bool(daten.get("blatt"))
        if isinstance(daten, dict) and daten.get("zeigen"):
            # Im Explorer zeigen - nur genau die Datei, die hier entsteht
            try:
                name = A.veroeffentlicht_name(ordner, "-arbeitsblatt" if blatt else "")
            except A.AblageFehler as f:
                return self._json({"ok": False, "fehler": str(f)})
            ziel = os.path.join(ordner, name)
            if not os.path.isfile(ziel) or A.ist_verweis(ziel):
                return self._json({"ok": False, "fehler": "Noch nicht veroeffentlicht."})
            if not PRUEFMODUS and os.name == "nt":
                # Fester Pfad (kein explorer.exe aus dem Arbeitsordner) und der
                # Pfad in Anfuehrungszeichen - Explorer trennt an Kommas
                # (sicherheits-pruefer 0.8.0, N1)
                explorer = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "explorer.exe")
                subprocess.Popen(explorer + ' /select,"' + ziel + '"')   # noqa: S603 - fester Pfad
            return self._json({"ok": True, "gezeigt": name})
        if blatt:
            return self._blatt_veroeffentlichen(ordner)
        try:
            e = EZ.bauen(ordner)
            name = A.veroeffentlichen(ordner, e["html"])
        except (EZ.ExportFehler, A.AblageFehler) as f:
            return self._json({"ok": False, "fehler": str(f)})
        except Exception as f:
            sys.stderr.write("veroeffentlichen: %r\n" % (f,))
            return self._json({"ok": False, "fehler": "Nicht geschrieben (%s)." % type(f).__name__})
        PR.ereignis("schreiben", ziel="veroeffentlicht", grund="hand")
        return self._json({"ok": True, "name": name, "bytes": len(e["html"].encode("utf-8")),
                           "eingebettet": e["eingebettet"], "entfernt": e["entfernt"]})

    # ----------------------------------------------------- Arbeitsblatt

    def _blatt_lesen(self):
        """blatt.js des Vortrags: {text, summe, fehler?} - fehlt sie, ist text "".
        Gelesen wie README und Zwischenstand (ablage.lesen: ein Name, kein
        Verweis, Groesse)."""
        try:
            ordner = vortragsordner(self._vortrag())
        except Gewechselt as e:
            self.send_error(409, str(e))
            return
        except Exception as e:
            self.send_error(400, str(e))
            return
        try:
            text = A.lesen(ordner, "blatt.js", A.BLATT_GROESSE)
        except A.AblageFehler as e:
            return self._json({"text": "", "fehler": str(e)})
        fehler = ""
        if text:
            try:
                A.blatt_text_pruefen(text)
            except A.AblageFehler as e:
                fehler = str(e)
        return self._json({"text": text, "summe": platten_summe(os.path.join(ordner, "blatt.js")),
                           "fehler": fehler})

    def _blatt_schreiben(self):
        """Schreibt blatt.js - nur in der geprueften Form (Daten, kein Code),
        auf den Stand, den die Oberflaeche kennt (X-Basis), mit dem alten im
        Verlauf; legt beim ersten Mal die blatt.html daneben an."""
        try:
            ordner = vortragsordner(self._vortrag())
            laenge = int(self.headers.get("Content-Length") or 0)
            if laenge > A.BLATT_GROESSE:
                raise ValueError("Zu gross.")
            text = self.rfile.read(laenge).decode("utf-8")
            A.blatt_text_pruefen(text)
            # Gerechnet auf dem Stand, der auf der Platte steht? (wie eigen.css)
            basis = (self.headers.get("X-Basis") or "").strip().lower()
            if not basis or not secrets.compare_digest(basis, platten_summe(os.path.join(ordner, "blatt.js"))):
                self.send_error(409, "blatt.js wurde inzwischen geaendert - neu laden; nichts geschrieben.")
                return
            alt = A.lesen(ordner, "blatt.js", A.BLATT_GROESSE)
            if alt:
                jetzt = time.localtime()
                marke = "%s-%03d-blatt" % (time.strftime("%Y%m%d-%H%M%S", jetzt), int((time.time() % 1) * 1000))
                A.schreiben(ordner, ".slidewright/verlauf/%s.txt" % marke, alt)
            angelegt = A.blatt_anlegen(ordner, WURZEL)
            A.schreiben(ordner, "blatt.js", text)
            PR.ereignis("schreiben", ziel="blatt", grund="ki")
        except Gewechselt as e:
            self.send_error(409, str(e))
            return
        except (A.AblageFehler, ValueError, UnicodeDecodeError) as e:
            return self._json({"ok": False, "fehler": str(e)})
        except Exception as e:
            sys.stderr.write("blatt: %r\n" % (e,))
            return self._json({"ok": False, "fehler": "blatt.js liess sich nicht schreiben."})
        return self._json({"ok": True, "html_angelegt": angelegt})

    def _blatt_veroeffentlichen(self, ordner):
        """Das Blatt als zwei Dateien neben die index.html: die Schuelerfassung
        (jede Loesung abgezogen, nicht nur versteckt) und die Loesung."""
        try:
            text = A.lesen(ordner, "blatt.js", A.BLATT_GROESSE)
            if not text:
                raise A.AblageFehler("Es gibt noch kein Arbeitsblatt.")
            obj = A.blatt_text_pruefen(text)
            A.blatt_anlegen(ordner, WURZEL)
            # Gebaut wird aus der Vorlage der Werkstatt, nicht aus der
            # blatt.html im Projekt: Laedt die blatt.js anders, ginge die volle
            # Loesung in die Schuelerfassung (sicherheits-pruefer 0.8.0, M2)
            seite = A.blatt_seite(ordner, WURZEL)
            # Die Schuelerfassung aus dem geprueften Objekt neu geschrieben -
            # nicht der Text von der Platte mit etwas darueber
            # Eine Luecke ueber 400 Zeichen oder ein offenes [[ zoege ohne_loesung
            # nicht ab - dann nicht veroeffentlichen (sicherheits-pruefer 0.8.2, N1)
            offen = A.offene_luecke(obj)
            if offen:
                raise A.AblageFehler("Im Blatt steht ein [[ oder ]] ohne Gegenstueck (oder eine Luecke "
                                     "ueber 400 Zeichen): " + offen[:60])
            schueler = A.blatt_text(A.ohne_loesung(obj))
            loesung = A.blatt_text(obj) + "BLATT.loesungZeigen();\n"
            namen = []
            pdf_fehler = []
            for zusatz, inhalt in (("-arbeitsblatt", schueler), ("-loesung", loesung)):
                e = EZ.bauen(ordner, "blatt.html", {"blatt.js": inhalt},
                             os.path.basename(ordner) + zusatz + ".html", seite_text=seite)
                if zusatz == "-arbeitsblatt":
                    # Die Gegenprobe: kein Loesungstext in der Schuelerfassung -
                    # ausser er steht ohnehin auf dem Blatt (Wortkasten, Frage)
                    sichtbar = schueler
                    daten = e["html"].split("/* blatt.js */", 1)[-1]
                    for wort in A.loesungen(obj):
                        if len(wort) >= 4 and wort not in sichtbar and wort in daten:
                            raise A.AblageFehler("In der Schuelerfassung stuende eine Loesung - nichts veroeffentlicht.")
                namen.append(A.veroeffentlichen(ordner, e["html"], zusatz))
                # Dazu als PDF (Nutzer, 30. November 2026) - aus genau dieser
                # Datei, im abgeschotteten Chrome. Scheitert das (kein Browser),
                # bleibt die HTML-Datei, und die Meldung sagt es
                try:
                    pdf = pdf_aus_html(self._vortrag(), e["html"])
                except Exception as f:          # noqa: BLE001
                    pdf_fehler.append(type(f).__name__)
                    continue
                # Keine eigene Gegenprobe im PDF: Es ist das Druckbild genau der
                # HTML-Datei, die oben schon geprueft ist (pruefe_blatt.py liest
                # zur Sicherheit den Text des PDF mit pypdf nach)
                namen.append(A.veroeffentlichen_pdf(ordner, pdf + A.PDF_MARKE, zusatz))
        except (EZ.ExportFehler, A.AblageFehler) as f:
            return self._json({"ok": False, "fehler": str(f), "namen": namen})
        except Exception as f:
            sys.stderr.write("blatt veroeffentlichen: %r\n" % (f,))
            return self._json({"ok": False, "fehler": "Nicht geschrieben (%s)." % type(f).__name__})
        PR.ereignis("schreiben", ziel="veroeffentlicht", grund="blatt")
        warnung = "Die Lösung und blatt.js liegen im Vortragsordner - nicht mit hochladen."
        if pdf_fehler:
            warnung = "Kein PDF (%s) - die HTML-Dateien lassen sich mit Strg+P drucken. " % pdf_fehler[0] + warnung
        # warnung_name: derselbe Satz als Text der Oberflaeche (werkstatt/texte/), fuer die Sprache
        return self._json({"ok": True, "namen": namen, "name": namen[0], "warnung": warnung,
                           "warnung_name": None if pdf_fehler else "w.ab.blatt_warnung"})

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

    def _baum(self):
        """Ein Ordner des Projekts fuer den Dateibaum (lesen.baum): Namen und
        Groessen, nie Inhalte; zaehlt nicht als Lesen des Modells."""
        try:
            # Mit Kennung: der Reiter muss offen sein (409 sonst). Ohne: die
            # Startseite eines Projekts ohne Vortrag - dort waehlt man im Baum
            # den Ordner fuer den ersten
            if self._vortrag() or OFFEN:
                v = offener(self._vortrag())
            elif PROJEKT:
                v = {"vortrag": None}
            else:
                raise Gewechselt("Kein Projekt offen.")
            frage = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            rel = (frage.get("rel") or [""])[0]
            erg = LS.baum(PROJEKT["ordner"], rel)
            erg["offen"] = v["vortrag"]            # der Vortrag dieses Reiters, relativ zum Projekt
            return self._json(erg)
        except Gewechselt as e:
            self.send_error(409, str(e))
        except LS.Abgelehnt as e:
            self._json({"fehler": "Dieser Ordner wird nicht gezeigt (%s)." % e})
        except (OSError, ValueError):
            self._json({"fehler": "Dieser Ordner ist nicht lesbar."})

    def _projekt_fuer_ansicht(self):
        """Der Projektordner, wenn dieser Reiter offen ist (409 sonst)."""
        if self._vortrag() or OFFEN:
            offener(self._vortrag())
        if not PROJEKT:
            raise Gewechselt("Kein Projekt offen.")
        return PROJEKT["ordner"]

    def _datei(self):
        """Eine Datei des Projekts fuer den Betrachter (lesen.ansehen):
        Text, Markdown, eine HTML-Datei von Slidewright als JSON; mit roh=1
        Bild oder PDF als Bytes. Kein Lesen des Modells - es zaehlt nicht
        und steht in keiner Leseliste; dieselbe Pfadpruefung."""
        try:
            projekt = self._projekt_fuer_ansicht()
            frage = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            rel = (frage.get("rel") or [""])[0]
            if (frage.get("roh") or [""])[0] != "1":
                return self._json(LS.ansehen(projekt, rel))
            roh, art = LS.ansehen_roh(projekt, rel)
            self.send_response(200)
            self.send_header("Content-Type", art)
            self.send_header("Content-Length", str(len(roh)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            # Wird die Adresse je selbst geoeffnet: kein Skript (ein SVG kann
            # welche enthalten), keine Herkunft, nichts nachladen
            self.send_header("Content-Security-Policy", "sandbox; default-src 'none'; style-src 'unsafe-inline'")
            self.end_headers()
            self.wfile.write(roh)
        except Gewechselt as e:
            self.send_error(409, str(e))
        except LS.Abgelehnt as e:
            self._json({"fehler": "Diese Datei wird nicht angezeigt (%s)." % e})
        except (OSError, ValueError):
            self._json({"fehler": "Diese Datei ist nicht lesbar."})

    def _extern(self):
        """{rel} - die Datei mit dem Programm oeffnen, das Windows ihr
        zuordnet. Nur Dokument- und Medienarten (lesen.EXTERN_ENDUNGEN):
        Eine .js oder .bat liefe sonst als Programm."""
        try:
            projekt = self._projekt_fuer_ansicht()
            laenge = int(self.headers.get("Content-Length") or 0)
            daten = json.loads(self.rfile.read(min(laenge, 4000)).decode("utf-8") or "{}")
            echt = LS.extern_pruefen(projekt, str((daten or {}).get("rel") or ""))
            if not PRUEFMODUS:
                if os.name == "nt":
                    os.startfile(echt)                          # noqa: S606 - nur erlaubte Endungen im Projekt
                else:
                    subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", echt],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return self._json({"ok": True})
        except Gewechselt as e:
            self.send_error(409, str(e))
        except LS.Abgelehnt as e:
            self._json({"ok": False, "fehler": "Nicht geöffnet (%s)." % e})
        except (OSError, ValueError, AttributeError):
            self._json({"ok": False, "fehler": "Nicht geöffnet."})

    QUELLEN_MAX = 30

    def _quellen(self, ordner):
        """Die markierten Quellen des Vortrags - Pfade relativ zum Projekt.
        Was nicht (mehr) als Quelle taugt, faellt still heraus."""
        try:
            roh = json.loads(A.lesen(ordner, ".slidewright/quellen.json", 100_000) or "[]")
        except (ValueError, A.AblageFehler, OSError):
            return []
        aus = []
        # Fruehe Grenze: eine untergeschobene Liste mit 20 000 Eintraegen
        # liesse sonst bei jedem Abruf 20 000 Pfade pruefen
        for q in (roh if isinstance(roh, list) else [])[:self.QUELLEN_MAX * 2]:
            if len(aus) >= self.QUELLEN_MAX:
                break
            if not isinstance(q, str):
                continue
            try:
                r = LS.quelle_pruefen(PROJEKT["ordner"], str(q))
            except (LS.Abgelehnt, OSError, ValueError):
                continue
            if r not in aus:
                aus.append(r)
        return aus[:self.QUELLEN_MAX]

    def _quellen_lesen(self):
        try:
            ordner = vortragsordner(self._vortrag())
        except Gewechselt as e:
            return self.send_error(409, str(e))
        self._json({"quellen": self._quellen(ordner)})

    def _quellen_schreiben(self):
        """{quellen: [pfad, …]} - ersetzt die Liste. Jeder Pfad geht durch
        dieselbe Pruefung wie lesen im Modell; was nicht taugt, wird abgelehnt."""
        try:
            ordner = vortragsordner(self._vortrag())
            laenge = int(self.headers.get("Content-Length") or 0)
            daten = json.loads(self.rfile.read(min(laenge, 50_000)).decode("utf-8"))
            liste = daten.get("quellen") if isinstance(daten, dict) else None
            if not isinstance(liste, list) or len(liste) > self.QUELLEN_MAX:
                return self._json({"fehler": "Höchstens %d Quellen." % self.QUELLEN_MAX})
            sauber = []
            for q in liste:
                try:
                    r = LS.quelle_pruefen(PROJEKT["ordner"], str(q))
                except LS.Abgelehnt as e:
                    return self._json({"fehler": "„%s“ taugt nicht als Quelle (%s)." % (str(q)[:80], e)})
                if r not in sauber:
                    sauber.append(r)
            A.schreiben(ordner, ".slidewright/quellen.json", json.dumps(sauber, ensure_ascii=False, indent=1))
        except Gewechselt as e:
            return self.send_error(409, str(e))
        except (ValueError, A.AblageFehler):
            return self._json({"fehler": "Die Quellen ließen sich nicht speichern."})
        self._json({"quellen": sauber})

    def _kern_aktualisieren(self):
        """kern/ des Vortrags auf den Stand der Werkstatt (7c) - nur ueber
        ablage.kern_aktualisieren, mit Schnappschuss davor."""
        try:
            ordner = vortragsordner(self._vortrag())
        except Gewechselt as e:
            self.send_error(409, str(e))
            return
        self._kern_tun(ordner, lambda marke: A.kern_aktualisieren(ordner, WURZEL, marke))

    def _kern_zurueck(self, ordner, marke):
        """Einen Stand von kern/ aus dem Verlauf wiederherstellen (7c)."""
        self._kern_tun(ordner, lambda neue: A.kern_zurueck(ordner, marke, neue))

    def _kern_tun(self, ordner, tun):
        """Gemeinsam fuer Aktualisieren und Zuruecknehmen: unter der Sperre,
        mit frischer Marke; Fehler als JSON ohne Pfad - str(OSError) nennt
        Nebendatei und Ordner, und in der Statuszeile warf ein Zeichen
        ausserhalb von Latin-1 (sicherheits-pruefer, 7c)."""
        try:
            with KERN_SPERRE:
                jetzt = time.localtime()
                marke = "%s-%03d" % (time.strftime("%Y%m%d-%H%M%S", jetzt), int((time.time() % 1) * 1000))
                geschrieben = tun(marke)
        except A.AblageFehler as e:
            self._json({"fehler": str(e)})
            return
        except Exception as e:
            sys.stderr.write("kern/: %r\n" % (e,))
            self._json({"fehler": "kern/ liess sich nicht ersetzen."})
            return
        kern, kern_dateien = A.kern_lage(ordner, WURZEL)
        self._json({"geschrieben": geschrieben, "kern": kern, "kernDateien": kern_dateien,
                    "bauteile": bauteile_lage(ordner), "verlauf": V.liste(ordner)})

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
            if marke.endswith("-kern"):
                # Ein Stand von kern/ (7c): kein Diff, sondern was ein
                # Zuruecknehmen je Datei aendern wuerde
                worte = {"gleich": "wie jetzt", "anders": "wird zurueckgesetzt",
                         "fehlte": "fehlte damals - wird entfernt", "fehlt": "fehlt jetzt - kommt zurueck"}
                return self._json({"marke": marke, "art": "kern", "unterschied": [
                    ("  " if z == "gleich" else "~ ") + rel + ": " + worte[z]
                    for rel, z in A.kern_vergleich(ordner, marke[:-5])]})
            if marke.endswith("-blatt"):
                alt = blatt_stand(ordner, marke).splitlines(keepends=True)
                jetzt = (A.lesen(ordner, "blatt.js", A.BLATT_GROESSE) or "").splitlines(keepends=True)
                return self._json({"marke": marke, "art": "blatt", "unterschied": [
                    z.rstrip("\n") for z in difflib.unified_diff(alt, jetzt, fromfile=marke, tofile="jetzt", n=3)]})
            if marke.endswith("-thema"):
                alt = thema_stand(ordner, marke).splitlines(keepends=True)
                jetzt = A.lesen(ordner, "thema.css", TH.GROESSE).splitlines(keepends=True)
                return self._json({"marke": marke, "art": "thema", "unterschied": [
                    z.rstrip("\n") for z in difflib.unified_diff(alt, jetzt, fromfile=marke, tofile="jetzt", n=3)]})
            if marke.endswith("-css"):
                alt = css_stand(ordner, marke).splitlines(keepends=True)
                jetzt = (A.lesen(ordner, "eigen.css", CSS_GROESSE) or "").splitlines(keepends=True)
                return self._json({"marke": marke, "art": "css", "unterschied": [
                    z.rstrip("\n") for z in difflib.unified_diff(alt, jetzt, fromfile=marke, tofile="jetzt", n=3)]})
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
            marke = str((daten or {}).get("marke", ""))
            if marke.endswith("-kern"):
                return self._kern_zurueck(ordner, marke[:-5])
            if marke.endswith("-blatt"):
                # Ein Stand von blatt.js (sicherheits-pruefer 0.8.0, N3): erst
                # geprueft, der jetzige in den Verlauf, dann geschrieben
                alt = blatt_stand(ordner, marke)
                A.blatt_text_pruefen(alt)
                jetzt = A.lesen(ordner, "blatt.js", A.BLATT_GROESSE)
                if jetzt:
                    neu = "%s-%03d-blatt" % (time.strftime("%Y%m%d-%H%M%S"), int(time.time() * 1000) % 1000)
                    A.schreiben(ordner, ".slidewright/verlauf/%s.txt" % neu, jetzt)
                A.schreiben(ordner, "blatt.js", alt)
                PR.ereignis("schreiben", ziel="blatt", grund="zurueck")
                return self._json({"verlauf": V.liste(ordner)})
            if marke.endswith("-thema"):
                alt = thema_stand(ordner, marke)
                if TH.form_pruefen(alt.replace("\r\n", "\n")):
                    raise ValueError("Dieser Stand hat nicht die Form einer thema.css.")
                jetzt = A.lesen(ordner, "thema.css", TH.GROESSE)
                if not jetzt:
                    raise ValueError(THEMA_OHNE)
                thema_schnappschuss(ordner, jetzt)
                A.schreiben(ordner, "thema.css", alt)
                PR.ereignis("schreiben", ziel="thema", grund="zurueck")
                return self._json({"verlauf": V.liste(ordner)})
            if marke.endswith("-css"):
                alt = css_stand(ordner, marke)
                css_schnappschuss(ordner, A.lesen(ordner, "eigen.css", CSS_GROESSE) or "")
                A.schreiben(ordner, "eigen.css", alt)
                PR.ereignis("schreiben", ziel="css", grund="zurueck")
                return self._json({"verlauf": V.liste(ordner)})
            text = V.lesen(ordner, marke)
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
        v = OFFEN.get(vortrag) or {}
        kern, kern_dateien = A.kern_lage(ordner, WURZEL)
        self._json({
            "vortrag": vortrag,
            "name": v.get("name") or PROJEKT["name"],
            "projekt": PROJEKT["name"],
            "projektordner": PROJEKT["ordner"],
            "ordner": ordner,
            # Wo der Vortrag im Projekt liegt, relativ - damit das Modell
            # seine folien.js findet ("" = die Projektwurzel selbst)
            "ablage": (v.get("vortrag") or "").replace("\\", "/"),
            # Die Vorschau liegt auf ihrem eigenen Port - eine Adresse auf
            # dem Hauptport gibt es dafuer mit Absicht nicht
            "vorschau": vorschau_adresse(vortrag),
            "bauteile": bauteile_lage(ordner),
            # Ist kern/ des Vortrags aelter als das der Werkstatt? (7c)
            "kern": kern,
            "kernDateien": kern_dateien,
            # Die Arbeitsblaetter der anderen Vortraege im Projekt - Vorbilder
            # fuer Ton und Dichte eines neuen Blatts (1. Dezember 2026). Nur
            # Pfade; gelesen wird ueber die Werkzeuge, also sichtbar (Regel 6)
            "blaetter": andere_blaetter(v.get("vortrag")),
            # Gelungene Folien des Nutzers als Vorbild fuer die Form (5.12.2026)
            "vorbilder": vorbilder_lesen(),
            # Die Musterfolien der Gestaltungsvorlage (18. Dezember 2026)
            "muster": muster_lage(ordner),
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

    def _abo(self, modul=KA):
        """Claude Code (oder Codex) an- oder abmelden: {"tun": "anmelden"|"abmelden"}.
        Nimmt nie Zugangsdaten entgegen - die Anmeldung laeuft im Browser."""
        name = {KC: "Codex", KY: "Die Antigravity CLI"}.get(modul, "Claude Code")
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            daten = json.loads(self.rfile.read(min(laenge, 1000)).decode("utf-8"))
            tun = daten.get("tun") if isinstance(daten, dict) else None
        except ValueError:
            tun = None
        if tun not in ("anmelden", "abmelden"):
            self.send_error(400, "Erwartet: tun = anmelden oder abmelden")
            return
        if not modul.programm():
            self.send_error(404, name + " ist nicht installiert")
            return
        try:
            return self._json(modul.anmelden() if tun == "anmelden" else modul.abmelden())
        except K.KiFehler as e:
            self.send_error(500, str(e))

    def _einstellungen_setzen(self):
        """{lesen_anfrage, lesen_bau}: je null (keine Grenze) oder Zeichen.
        Nur, was genannt ist, wird geaendert; Unsinn wird abgelehnt."""
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            daten = json.loads(self.rfile.read(min(laenge, 1000)).decode("utf-8"))
            if not isinstance(daten, dict) or not daten or \
                    any(k not in GRENZEN + ("protokoll", "ausprobieren", "endung", "update", "sprache") for k in daten):
                raise ValueError
            if "sprache" in daten and daten["sprache"] not in SPRACHEN + ("auto",):
                raise ValueError
            for schalter in ("protokoll", "endung", "update"):
                if schalter in daten and not isinstance(daten[schalter], bool):
                    raise ValueError
            if "ausprobieren" in daten and not ausprobieren_taugt(daten["ausprobieren"]):
                raise ValueError
        except ValueError:
            self.send_error(400, "Erwartet: lesen_anfrage, lesen_bau, protokoll oder ausprobieren "
                                 "(ganze Zahl von %d bis %d)" % (AUSPROBIEREN_MIN, AUSPROBIEREN_MAX))
            return
        if "ausprobieren" in daten:
            einstellung_setzen({"ausprobieren": daten.pop("ausprobieren")})
        if "update" in daten:
            einstellung_setzen({"update": daten.pop("update")})
        if "sprache" in daten:
            w = daten.pop("sprache")
            einstellung_setzen({"sprache": None if w == "auto" else w})
        if "endung" in daten:
            try:
                endung_schalten(daten.pop("endung"))
            except (EN.EndungFehler, OSError) as e:
                self.send_error(409, str(e))
                return
        if "protokoll" in daten:
            an = daten.pop("protokoll")
            if not an:
                PR.ereignis("ende", grund="Protokoll abgeschaltet")
            PR.anschalten(an)
            einstellung_setzen({"protokoll": an})
            if an:
                PR.ereignis("start", version=VERSION, grund="protokoll_an")
        if not all(grenze_taugt(w) for w in daten.values()):
            self.send_error(400, "Eine Grenze ist null oder eine ganze Zahl von %d bis %d." % (LESEN_MIN, LESEN_MAX))
            return
        if daten:
            einstellung_setzen(daten)
        return self._json(einstellungen_antwort())

    def _kiweg(self):
        """Den Weg zum Modell umstellen: {"weg": "api"|"abo"|"codex"}."""
        global MODELLWEG
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            daten = json.loads(self.rfile.read(min(laenge, 1000)).decode("utf-8"))
            weg = daten.get("weg") if isinstance(daten, dict) else None
        except ValueError:
            weg = None
        if weg not in WEGE:
            self.send_error(400, "Erwartet: weg = api, abo, codex oder agy")
            return
        if not weg_da(weg):
            self.send_error(400, {"codex": "Codex", "agy": "Die Antigravity CLI"}.get(weg, "Claude Code") +
                            " ist nicht installiert")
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
            return self._json({"ok": False, "fehler": str(e), "art": getattr(e, "art", None)})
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
        try:
            return self._json({"runde": runde_starten(daten, self._vortrag())})
        except RundeAbgelehnt as e:
            return self._json({"ok": False, "fehler": str(e)})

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
            css = thema = None
            # Mit neuen Klassen: {folien, css, thema} - je die ganze eigen.css
            # bzw. thema.css der Probe; sie gelten nur fuer diese Probe
            if (self.headers.get("Content-Type") or "").startswith("application/json"):
                d = json.loads(text)
                text, css, thema = d.get("folien"), d.get("css"), d.get("thema")
                if not isinstance(text, str) or not all(x is None or isinstance(x, str) for x in (css, thema)):
                    raise ValueError("Probe: folien, css und thema als Text.")
                if thema is not None and TH.form_pruefen(thema):
                    raise ValueError("Probe: thema.css hat nicht die verabredete Form.")
        except Exception as e:
            self.send_error(400, str(e))
            return
        nr = secrets.token_urlsafe(9)
        # Die Probe gehoert zum Projekt dieser Anfrage. Kommt sie erst nach
        # einem Wechsel an, gilt sie im neuen Projekt nicht (probe_gilt)
        PROBEN[nr] = (vortrag, text, css, thema)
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
            if probe_gilt(nr, vortrag) is None:
                raise ValueError("Diese Probe gibt es nicht (mehr).")
        except Exception as e:
            return self._json({"ok": False, "fehler": [str(e)]})
        beginn = time.monotonic()
        mit_css = probe_css(nr) is not None
        try:
            ergebnis = P.laufen(PORT, self._probe_adresse(vortrag, nr), folie)
        except Exception as e:
            PR.ausnahme("probelauf", e)
            return self._json({"ok": False,
                               "fehler": ["Probelauf nicht moeglich (%s)." % type(e).__name__]})
        finally:
            # Eine Probe gilt fuer genau einen Probelauf. Liegen gelassen,
            # verdraengte sie unter Last eine, deren Lauf noch wartete - und
            # eine gute Folie galt als gescheitert („window.FOLIEN fehlt“, 28.11.)
            PROBEN.pop(nr, None)
        ergebnis["ok"] = True
        PR.ereignis("probelauf", dauer=round(time.monotonic() - beginn, 1),
                    fehler=len(ergebnis.get("fehler") or []), bild=bool(ergebnis.get("bild")), mit_css=mit_css)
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

    def _probe_css_liefern(self, text):
        """Die eigen.css oder thema.css, die eine Probe mitbringt."""
        daten = (text or "").encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/css; charset=utf-8")
        self.send_header("Content-Length", str(len(daten)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(daten)

    def _fenster(self):
        """Das eigene Fenster (fenster.py): {tun: finden|bereich|min|max|zu|ziehen,
        marke, b, h, art}. Nur, wenn die Werkstatt ihr Fenster selbst
        geoeffnet hat - sonst 404, und die Huelle zeigt keine Fensterknoepfe."""
        if not FE.verfuegbar():
            self.send_error(404, "Kein eigenes Fenster.")
            return
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            d = json.loads(self.rfile.read(min(laenge, 2000)).decode("utf-8") or "{}")
            tun = d.get("tun") if isinstance(d, dict) else None
        except ValueError:
            tun = None
        if tun == "finden":
            ok = FE.finden(d.get("marke"))
        elif tun == "bereich":
            ok = FE.bereich(d.get("b"), d.get("h"))
        elif tun == "min":
            ok = FE.minimieren()
        elif tun == "max":
            ok = FE.maximieren()
        elif tun == "zu":
            ok = FE.schliessen()
        elif tun == "ziehen":
            ok = FE.ziehen(d.get("art") if isinstance(d.get("art"), str) else "bewegen", d.get("start"))
        else:
            self.send_error(400, "Erwartet: tun = finden, bereich, min, max, zu oder ziehen")
            return
        return self._json(dict(FE.stand(), ok=bool(ok)))

    def _protokoll_nehmen(self):
        """Was die Oberflaeche ins Protokoll gibt: {ereignisse: [...]}, nur
        ihre Arten, gefiltert wie alles (protokoll.py)."""
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
            if laenge > 100_000:
                raise ValueError("Zu gross.")
            daten = json.loads(self.rfile.read(laenge).decode("utf-8") or "{}")
        except ValueError:
            self.send_error(400, "Erwartet: {ereignisse: [...]}")
            return
        PR.aus_oberflaeche(daten.get("ereignisse") if isinstance(daten, dict) else None)
        self.send_response(204)
        self.end_headers()

    def _css_lesen(self):
        """Die eigen.css des Vortrags und die Klassen, die es schon gibt -
        fuer die Anfrage ans Modell und die Pruefung auf der Karte."""
        try:
            ordner = vortragsordner(self._vortrag())
            text = A.lesen(ordner, "eigen.css", CSS_GROESSE) or ""
        except Exception as e:
            return self._json({"fehler": str(e)})
        return self._json({"text": text, "summe": platten_summe(os.path.join(ordner, "eigen.css")),
                           "klassen": sorted(css_bekannt(text))})

    def _thema_lesen(self):
        """Die thema.css des Vortrags - text "" ohne Gestaltungsvorlage."""
        try:
            ordner = vortragsordner(self._vortrag())
            text = thema_lesen(ordner)[1]
        except Exception as e:
            return self._json({"fehler": str(e)})
        return self._json({"text": text, "summe": platten_summe(os.path.join(ordner, "thema.css")) if text else ""})

    def _thema_aendern(self):
        """Die Gestaltungsvorlage dieses Vortrags aendern: {werte, regeln}.
        Mit nur: true wird nur gerechnet - {text, fehler, schwach} fuer Diff
        und Probelauf. Sonst geschrieben, auf dem Stand aus X-Basis, mit
        Schnappschuss davor (Regel 7). Gerechnet wird beide Male hier."""
        try:
            ordner = vortragsordner(self._vortrag())
            laenge = int(self.headers.get("Content-Length") or 0)
            if laenge > 60_000:
                raise ValueError("Zu gross.")
            d = json.loads(self.rfile.read(laenge).decode("utf-8"))
            if not isinstance(d, dict):
                raise ValueError("Erwartet: {werte, regeln}.")
            roh, alt = thema_lesen(ordner)
            if not alt:
                return self._json({"ok": False, "fehler": [THEMA_OHNE]})
            nur = d.get("nur") is True
            if not nur:
                basis = (self.headers.get("X-Basis") or "").strip().lower()
                if not basis or not secrets.compare_digest(basis, platten_summe(os.path.join(ordner, "thema.css"))):
                    self.send_error(409, "thema.css wurde inzwischen geaendert - bitte neu fragen; nichts geschrieben.")
                    return
            formfehler = TH.form_pruefen(alt)
            if formfehler:
                return self._json({"ok": False, "fehler": ["Die jetzige thema.css hat nicht die erwartete Form: "
                                                           + formfehler[0]]})
            neu, fehler = TH.anwenden(alt, d.get("werte"), d.get("regeln"))
            if fehler:
                return self._json({"ok": False, "fehler": fehler})
            if nur:
                return self._json({"ok": True, "alt": alt, "text": neu, "schwach": TH.zu_schwach(neu),
                                   "summe": platten_summe(os.path.join(ordner, "thema.css"))})
            thema_schnappschuss(ordner, roh)
            A.schreiben(ordner, "thema.css", neu)
            PR.ereignis("schreiben", ziel="thema", grund="ki")
        except Exception as e:
            self.send_error(400, str(e))
            return
        return self._json({"ok": True})

    def _css_anhaengen(self):
        """Regeln in eigen.css einarbeiten - geprueft (css_regeln.py), auf dem
        Stand, der auf der Platte steht, mit Schnappschuss davor. Derselbe
        Selektor ersetzt eine bestehende Regel, sonst wird angehaengt."""
        try:
            ordner = vortragsordner(self._vortrag())
            laenge = int(self.headers.get("Content-Length") or 0)
            if laenge > 60_000:
                raise ValueError("Zu viel CSS.")
            anhang = self.rfile.read(laenge).decode("utf-8")
            ziel = os.path.join(ordner, "eigen.css")
            basis = (self.headers.get("X-Basis") or "").strip().lower()
            if not basis or not secrets.compare_digest(basis, platten_summe(ziel)):
                self.send_error(409, "eigen.css wurde inzwischen geaendert - bitte neu fragen; nichts geschrieben.")
                return
            alt = A.lesen(ordner, "eigen.css", CSS_GROESSE) or ""
            fehler = CSS.pruefen(anhang, css_bekannt(alt))
            if fehler or not anhang.strip():
                return self._json({"ok": False, "fehler": fehler or ["Leerer Anhang."]})
            css_schnappschuss(ordner, alt)
            A.schreiben(ordner, "eigen.css", CSS.einarbeiten(alt, anhang))
            PR.ereignis("schreiben", ziel="css", grund="ki")
        except Exception as e:
            self.send_error(400, str(e))
            return
        return self._json({"ok": True})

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
        if pfad == "/api/weiter":
            return self._weiter()
        if pfad == "/api/mcp":
            return self._mcp()
        if not self._befugt() or not self._projekt_passt(pfad):
            return
        if pfad == "/api/projekt":
            return self._projekt()
        if pfad == "/api/desktop":
            return self._desktop_tun()
        if pfad == "/api/update":
            return self._update()
        if pfad == "/api/tschuess":
            lebenszeichen(abschied=True)
            self.send_response(204)
            self.end_headers()
            return
        if pfad == "/api/reiter":
            return self._reiter_tun()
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
        if pfad == "/api/codex":
            return self._abo(KC)
        if pfad == "/api/agy":
            return self._abo(KY)
        if pfad == "/api/probe":
            return self._probe_ablegen()
        if pfad == "/api/chat":
            return self._chat_schreiben()
        if pfad == "/api/bau":
            return self._bau_schreiben()
        if pfad == "/api/readme":
            return self._readme_schreiben()
        if pfad == "/api/kern":
            return self._kern_aktualisieren()
        if pfad == "/api/quellen":
            return self._quellen_schreiben()
        if pfad == "/api/extern":
            return self._extern()
        if pfad == "/api/css":
            return self._css_anhaengen()
        if pfad == "/api/thema":
            return self._thema_aendern()
        if pfad == "/api/fenster":
            return self._fenster()
        if pfad == "/api/protokoll":
            return self._protokoll_nehmen()
        if pfad == "/api/veroeffentlichen":
            return self._veroeffentlichen()
        if pfad == "/api/blatt":
            return self._blatt_schreiben()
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
            PR.ereignis("schreiben", ziel="folien", grund=grund if re.match(r"^[a-z]{1,20}$", grund or "") else None)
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
        return self.server.server_address[1]

    def _reiter(self):
        # Diese Vorschau gehoert zu genau einem Vortrag - und nach dem
        # Schliessen seines Reiters zu keinem mehr
        return OFFEN.get(getattr(self.server, "kennung", None)) if PROJEKT else None

    def _geheim_ab(self):
        """Nimmt den geheimen ersten Pfadteil ab. False, wenn er fehlt oder
        nicht passt - dann gibt es nichts, auch keinen Hinweis."""
        geheim = getattr(self.server, "geheim", None)
        teile = self.path.split("/", 2)              # "", geheim, rest
        if not geheim or len(teile) < 3 or not secrets.compare_digest(teile[1], geheim):
            return False
        self.path = "/" + teile[2]
        return True

    def do_GET(self):
        self._probe_csp = False
        if not self._host_passt():
            return
        if not self._geheim_ab():
            self.send_error(404)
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


# Jeder Vorschau-Port nur einmal je Dienst: Bekaeme ein neuer Reiter den
# Port eines geschlossenen, zeigte ein alter Rahmen den fremden Vortrag
# (sicherheits-pruefer, 6d)
BENUTZTE_PORTS = set()


def freier_port():
    for _ in range(50):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        if port not in BENUTZTE_PORTS:
            BENUTZTE_PORTS.add(port)
            return port
    raise OSError("kein freier Port")


# ------------------------------------------------- mit dem Fenster enden

# Slidewright.cmd startet pythonw im Hintergrund: ohne Konsole kein Strg+C,
# und der Dienst lief nach dem Schliessen des Fensters ewig weiter - ein
# ausgepackter Ordner liess sich danach nicht loeschen (Nutzer, 27.11.).
# Jetzt meldet sich das Fenster (huelle.js) regelmaessig (/api/leben) und
# beim Schliessen ab (/api/tschuess). Ein Neuladen (Projektwechsel) meldet
# sich sofort wieder - erst wenn danach nichts kommt, endet der Dienst.
#
# 0.6.2 beendete sich mitten im Bau eines Vortrags (Nutzer, 27.11.: „Zwischen-
# stand nicht gesichert: failed to fetch“) - vermutlich, weil Edge das
# Fenster im Hintergrund einfror und 5 min kein Lebenszeichen kam. Seitdem:
# jede Anfrage der Oberflaeche zaehlt als Arbeit, solange eine Runde laeuft
# endet er nie aus Stille, die Stille darf 30 min dauern, und jeder Grund
# steht in werkstatt.log im Benutzerordner.
LEBEN = {"letztes": None, "abschied": None, "start": None, "arbeit": None}
LEBEN_SPERRE = threading.Lock()
NACH_ABSCHIED = 8          # s: so lange darf ein Neuladen dauern
OHNE_ZEICHEN = 1800        # s: weder Fenster noch Arbeit - abgestuerzt oder eingefroren
ERSTES_ZEICHEN = 600       # s: das Fenster ging nie auf
SCHLAF = 60                # s: so lange schlaeft der Waechter nie - sonst schlief der Rechner


def nach_schlaf(jetzt, vorher, schlaf=SCHLAF):
    """Rein, zum Pruefen: Lag zwischen zwei Runden des Waechters ein Schlaf
    des Rechners? (Nutzer, 4. Dezember 2026: Nach einer Nacht im Standby sah
    der Dienst beim Aufwachen zehn Stunden Stille und endete, bevor sich das
    Fenster melden konnte - Edge blieb offen, ✕ ging ins Leere.) Dann zaehlt
    das Aufwachen als Lebenszeichen."""
    return vorher is not None and jetzt - vorher >= schlaf


def lebenszeichen(abschied=False, arbeit=False):
    """abschied: das Fenster geht. arbeit: irgendeine Anfrage der Oberflaeche
    (zaehlt gegen die Stille, aber nicht als Neuladen nach einem Abschied -
    eine Anfrage, die beim Schliessen noch unterwegs war, haelt nichts auf)."""
    with LEBEN_SPERRE:
        if abschied:
            LEBEN["abschied"] = time.time()
        elif arbeit:
            LEBEN["arbeit"] = time.time()
        else:
            LEBEN["letztes"] = time.time()


def sollte_enden(jetzt, letztes, abschied, start, arbeit=None, arbeitet=False,
                 nach_abschied=NACH_ABSCHIED, ohne=OHNE_ZEICHEN, erstes=ERSTES_ZEICHEN):
    """Rein, zum Pruefen: Soll der Dienst jetzt enden? Liefert den Grund
    oder None. arbeitet: eine Runde (Anfrage ans Modell, Bau) laeuft noch."""
    if abschied is not None and (letztes is None or letztes <= abschied) and jetzt - abschied >= nach_abschied:
        return "Fenster geschlossen"
    if arbeitet:
        return None
    zuletzt = max([z for z in (letztes, arbeit) if z is not None], default=None)
    if zuletzt is not None and jetzt - zuletzt >= ohne:
        return "kein Lebenszeichen mehr"
    if zuletzt is None and abschied is None and jetzt - start >= erstes:
        return "das Fenster hat sich nie gemeldet"
    return None


class ProtokollServer(http.server.ThreadingHTTPServer):
    """Wie ThreadingHTTPServer, aber eine Ausnahme in einem Handler landet
    im Protokoll (ohne Pfade) - abgebrochene Verbindungen nicht."""

    # Pythons Vorgabe ist 5: Drei Probelaeufe zugleich oeffnen rund zwanzig
    # Verbindungen, den Rest weist Windows ab - dann fehlte etwa die folien.js,
    # und eine gute Folie galt als kaputt („window.FOLIEN fehlt“, gemessen am
    # 12. Dezember 2026: 13 von 40 abgewiesen, mit 128 keine)
    request_queue_size = 128

    def handle_error(self, request, client_address):
        fehler = sys.exc_info()[1]
        if not isinstance(fehler, (ConnectionError, TimeoutError)):
            PR.ausnahme("dienst", fehler)
        super().handle_error(request, client_address)


def ende_protokollieren(grund):
    """Warum der Dienst endete - in werkstatt.log im Benutzerordner von
    Slidewright, nie im Projekt. Nur Zeit, Fassung, Grund; nichts sonst."""
    try:
        ordner = S.ordner()
        os.makedirs(ordner, exist_ok=True)  # ablage: kein Projekt (Benutzerordner)
        datei = os.path.join(ordner, "werkstatt.log")
        alt = ""
        if os.path.isfile(datei) and os.path.getsize(datei) > 64_000:
            with open(datei, encoding="utf-8", errors="replace") as f:
                alt = f.read()[-32_000:]
            with open(datei, "w", encoding="utf-8") as f:  # ablage: kein Projekt
                f.write(alt)
        with open(datei, "a", encoding="utf-8") as f:  # ablage: kein Projekt
            f.write("%s  Slidewright %s  beendet: %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), VERSION, grund))
    except OSError:
        pass
    PR.ereignis("ende", grund=grund)


def runde_laeuft():
    with RUNDEN_SPERRE:
        return any(not r["fertig"] for r in RUNDEN.values())


def mit_fenster_enden():
    """Ein Faden, der den Dienst beendet, sobald sein Fenster weg ist. Nur,
    wenn die Werkstatt selbst ein Fenster geoeffnet hat (oder fuer die
    Pruefung --ende-mit-fenster)."""
    werte = (os.environ.get("SW_PRUEF_LEBEN") or "").split(",") if PRUEFMODUS else []
    try:
        grenzen = [float(w) for w in werte] if len(werte) == 3 else []
    except ValueError:
        grenzen = []
    fristen = dict(zip(("nach_abschied", "ohne", "erstes"), grenzen))
    LEBEN["start"] = time.time()

    schlaf = grenzen[1] / 2 if grenzen else SCHLAF

    def wachen():
        vorher = time.time()
        while True:
            time.sleep(0.5 if grenzen else 2)
            arbeitet = runde_laeuft()
            jetzt = time.time()
            with LEBEN_SPERRE:
                if nach_schlaf(jetzt, vorher, schlaf):
                    LEBEN["arbeit"] = jetzt
                    if LEBEN["letztes"] is None and LEBEN["abschied"] is None:
                        LEBEN["start"] = jetzt
                grund = sollte_enden(jetzt, LEBEN["letztes"], LEBEN["abschied"], LEBEN["start"],
                                     arbeit=LEBEN["arbeit"], arbeitet=arbeitet, **fristen)
            vorher = jetzt
            if grund:
                instanz_loeschen()
                ende_protokollieren(grund)
                print("[werkstatt] beendet: %s." % grund, flush=True)
                if grund != "Fenster geschlossen":
                    # Endet der Dienst aus Stille, nimmt er sein eigenes Fenster
                    # mit - sonst bliebe ein Edge ohne Dienst dahinter stehen
                    FE.zum_ende()
                os._exit(0)
    threading.Thread(target=wachen, daemon=True).start()


def fenster_oeffnen(adresse):
    for p in BROWSER:
        if os.path.isfile(p):
            # Ein eigenes Profil im Benutzerordner: So ist das Fenster ein
            # eigener Edge-Prozess, und fenster.py fasst nur dessen Fenster an
            # (sicherheits-pruefer, 0.6.9, M1) - nie den Browser des Nutzers
            profil = os.path.join(S.ordner(), "edge")
            try:
                os.makedirs(profil, exist_ok=True)        # ablage: kein Projekt (Benutzerordner)
                argumente = [p, "--app=" + adresse, "--window-size=1500,950",
                             "--user-data-dir=" + profil] + FE.EDGE_SCHALTER
            except OSError:
                profil, argumente = None, [p, "--app=" + adresse, "--window-size=1500,950"]
            # Nie mit dem Programmordner als Arbeitsordner - Edge hielte ihn sonst
            # fest, und ein Update koennte ihn nicht umbenennen
            prozess = subprocess.Popen(argumente, cwd=profil or S.ordner())
            # Eigenes App-Fenster: die Huelle darf es ohne die Leiste von Edge
            # zeigen und selbst minimieren, maximieren, schliessen (fenster.py) -
            # nur mit eigenem Profil, sonst gehoert das Fenster dem Browser des Nutzers
            pid = getattr(prozess, "pid", None)
            if profil and isinstance(pid, int):
                FE.erlauben(True, pid, prozess=prozess)
            return os.path.basename(p)
    webbrowser.open(adresse)
    return "Standardbrowser"


def arbeitsordner_verlassen():
    """Aus dem Ordner des Vortrags in den eigenen Benutzerordner: Weder ein
    Programm noch eine Datei wird dann versehentlich von dort genommen, und
    der Ordner laesst sich loeschen und umbenennen, waehrend die Werkstatt
    laeuft. Nicht in den Programmordner - den tauscht ein Update aus."""
    try:
        os.makedirs(S.ordner(), exist_ok=True)            # ablage: kein Projekt (Benutzerordner)
        os.chdir(S.ordner())
    except OSError:
        os.chdir(os.path.expanduser("~"))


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
    parser.add_argument("--codex", action="store_true",
                        help="mit dem Weg ueber Codex und das eigene ChatGPT-Abo "
                             "starten - nur fuer den eigenen Rechner; umstellbar "
                             "in der Oberflaeche")
    parser.add_argument("--agy", action="store_true",
                        help="mit dem Weg ueber die Antigravity CLI und das eigene "
                             "Google-Konto starten - nur fuer den eigenen Rechner; "
                             "umstellbar in der Oberflaeche")
    parser.add_argument("--oeffnen", metavar="DATEI",
                        help="einen Vortrag ueber seine .slidewright oeffnen (Doppelklick) - "
                             "vertraut wird nie ueber die Datei")
    parser.add_argument("--pruefmodus", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--eine-instanz", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--nach-update", metavar="ALT", help=argparse.SUPPRESS)
    parser.add_argument("--endung-abmelden", action="store_true",
                        help="die Endung .slidewright fuer diesen Benutzer abmelden und beenden")
    parser.add_argument("--ende-mit-fenster", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--version", action="version",
                        version="Slidewright Werkstatt " + VERSION)
    a = parser.parse_args()

    global PORT, MODELLWEG, PRUEFMODUS, MIT_FENSTER
    PRUEFMODUS = a.pruefmodus
    if PRUEFMODUS:
        A.PRUEF_PAPIERKORB = os.environ.get("SW_PRUEF_PAPIERKORB") or None
        print("[werkstatt] PRUEFMODUS - der Dateidialog kommt aus SW_PRUEF_WAEHLER. "
              "Nur fuer automatische Pruefungen.")
        if os.environ.get("SW_PRUEF_OHNE_BAUTEILE") == "1":
            print("[werkstatt] PRUEFMODUS - ohne Bauteile: das Modell bekommt keine.")
    elif os.environ.get("SW_PRUEF_WAEHLER"):
        print("[werkstatt] Hinweis: SW_PRUEF_WAEHLER ist gesetzt und wird ohne --pruefmodus "
              "nicht beachtet.")
    if a.endung_abmelden:
        print("[werkstatt] Endung: " + str(EN.abmelden(WURZEL, pruefmodus=bool(PRUEFMODUS))))
        einstellung_setzen({"endung": False})
        return
    MIT_FENSTER = not a.kein_fenster
    eine = (not a.kein_fenster and not PRUEFMODUS) or a.eine_instanz
    datei = a.oeffnen or (a.vortrag if a.vortrag and a.vortrag.lower().endswith(A.DOKUMENT_ENDUNG) else None)
    if eine and (datei or not a.vortrag) and an_laufende_weitergeben(datei):
        print("[werkstatt] An die laufende Werkstatt weitergegeben.", flush=True)
        return
    # Eine .slidewright (Doppelklick, auch als einziges Argument: „Oeffnen mit“
    # gibt %1): vertraut wird nie ueber die Datei - siehe doppelklick()
    if a.oeffnen or (a.vortrag and a.vortrag.lower().endswith(A.DOKUMENT_ENDUNG)):
        doppelklick(a.oeffnen or a.vortrag)
    # Ein Projekt beim Start: ein Name neben kern/ oder ein Pfad. Wer es
    # so angibt, hat gewaehlt - eine Rueckfrage (Sammelordner) entfaellt.
    elif a.vortrag:
        try:
            ordner = ordner_zum_start(a.vortrag)
            PJ.pruefen(ordner)
            nicht_im_programm(ordner)
            projekt_setzen(PJ.vertrauen(ordner))
        except (ValueError, PJ.ProjektFehler) as e:
            sys.exit("[werkstatt] " + str(e))

    arbeitsordner_verlassen()

    # --abo/--codex waehlen fuer diesen Start; sonst gilt, was zuletzt in der
    # Oberflaeche gewaehlt wurde - wenn das Programm noch da ist
    gemerkt = weg_gemerkt()
    if a.abo:
        MODELLWEG = KA
    elif a.codex:
        MODELLWEG = KC
    elif a.agy:
        MODELLWEG = KY
    elif gemerkt in ("abo", "codex", "agy") and weg_da(gemerkt):
        MODELLWEG = WEGE[gemerkt]
    PR.einrichten(S.ordner(), einstellungen_datei().get("protokoll", True) is not False)
    PR.ereignis("start", version=VERSION, weg=weg_name(),
                portabel=os.path.isdir(os.path.join(WURZEL, "python")), fenster=not a.kein_fenster,
                pruefmodus=bool(PRUEFMODUS), projekt=bool(PROJEKT), betriebssystem=sys.platform)
    PORT = freier_port()
    server = ProtokollServer(("127.0.0.1", PORT), Dienst)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    vorschau_starten()
    adresse = werkstatt_adresse()
    if eine:
        instanz_schreiben(PORT)
        atexit.register(instanz_loeschen)
        # Gewollt, aber zeigt nicht hierher (Ordner verschoben, neues Zip)?
        # Dann neu - ausser eine andere, noch vorhandene Kopie hat sie
        # Neue Fassung? Einmal beim Start, abschaltbar - laden nur auf Klick
        if einstellungen_datei().get("update", True) is not False and \
                (not PRUEFMODUS or os.environ.get("SW_PRUEF_UPDATE_QUELLE")):
            threading.Thread(target=update_nachsehen, daemon=True).start()
        if a.nach_update:
            update_setzen(gerade=VERSION)
            PR.ereignis("update", schritt="eingespielt")

            def aufraeumen(alt=a.nach_update):
                time.sleep(20)
                UP.alt_wegraeumen(alt, WURZEL)
                UP.reste_wegraeumen(update_ordner())
            threading.Thread(target=aufraeumen, daemon=True).start()
        if einstellungen_datei().get("endung") is True:
            threading.Thread(target=lambda: EN.beim_start(
                WURZEL, True, symbol=EN.symbol_ablegen(S.ordner()), pruefmodus=bool(PRUEFMODUS)),
                daemon=True).start()

    print("[werkstatt] " + ("Projekt: " + PROJEKT["ordner"] if PROJEKT
                            else "Kein Projekt angegeben - die Werkstatt zeigt die Auswahl."))
    print("[werkstatt] " + adresse)
    print("[werkstatt] Reiter: " + huelle_adresse())
    if MODELLWEG is KC:
        print("[werkstatt] Modell ueber Codex (ChatGPT-Abo): " + (KC.programm() or "codex nicht gefunden"))
    if MODELLWEG is KY:
        print("[werkstatt] Modell ueber Antigravity CLI (Google-Konto): " + (KY.programm() or "agy nicht gefunden"))
    # Liegengebliebene Wegwerf-Heime der Antigravity CLI (enthalten Gespraeche)
    threading.Thread(target=KY.aufraeumen, daemon=True).start()
    if MODELLWEG is KA:
        print("[werkstatt] Modell ueber Claude Code (claude.ai-Abo): " +
              (KA.programm() or "claude nicht gefunden"))
    if a.kein_fenster:
        print("[werkstatt] Fenster nicht geoeffnet (--kein-fenster).")
    else:
        print("[werkstatt] Fenster: " + fenster_oeffnen(huelle_adresse()))
    if not a.kein_fenster or a.ende_mit_fenster:
        mit_fenster_enden()
        print("[werkstatt] Endet mit dem Fenster - oder mit Strg+C.", flush=True)
    else:
        print("[werkstatt] Beenden mit Strg+C.")

    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        print("\n[werkstatt] beendet.")


if __name__ == "__main__":
    main()
