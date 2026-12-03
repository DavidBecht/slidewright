"""doku_bilder.py -- Die Bilder der Doku (docs/bilder/) aus der echten Werkstatt.

    python werkzeug/doku_bilder.py [-o docs/bilder] [--ort <Ordner>]

Legt ein Beispielprojekt an (Unterlagen und ein kleiner Vortrag
„Verbindungen“), startet die Werkstatt ohne Fenster mit eigenem, leerem
Benutzerordner und dem nachgebauten Modell aus werkstatt/test/nachbau
(ohne Netz, ohne Schluessel, ohne Kosten), bedient sie wie ein Mensch und
nimmt jeden Zustand als PNG auf. So belegen die Bilder, was die Doku
behauptet - und lassen sich nach jeder Aenderung der Oberflaeche neu machen.

Das Projekt liegt unter einem neutralen Pfad (Vorgabe
C:\\Users\\Public\\Documents\\Slidewright-Beispiel), weil die Startseite
Pfade zeigt: Kein Pfad dieses Rechners soll in einem Bild stehen. Es wird
danach wieder entfernt.

Rueckgabewert 0, wenn alle Bilder entstanden sind; die Konsolenfehler der
Seite stehen in der Ausgabe.
"""

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, HIER)
sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
from cdp import Browser  # noqa: E402
import ablage as A  # noqa: E402

BREITE, HOEHE = 1440, 860
PROJEKT_NAME = "Netzwerktechnik"
VORTRAG = "vortraege/Verbindungen"

SKRIPT = """# Kapitel 3 · Verbindungen

Bevor ein Browser die erste Zeile einer Seite bekommt, passiert einiges:
Er fragt nach der Adresse (DNS), baut eine TCP-Verbindung auf und handelt
mit TLS die Schluessel aus. Erst dann geht die eigentliche Anfrage hinaus.

## 3.1 Der Handshake

TCP braucht fuer den Aufbau drei Nachrichten (SYN, SYN-ACK, ACK) - eine
Rundreise (RTT), bevor Daten fliessen koennen (RFC 9293, Abschnitt 3.5).

## 3.2 TLS 1.3

Der vollstaendige Handshake von TLS 1.3 kostet eine weitere RTT
(RFC 9846, Abschnitt 2). Wird die Verbindung wiederverwendet, entfallen
beide.
"""

UEBUNG = """# Uebung 3

1. Miss mit den Entwicklerwerkzeugen des Browsers, wie lange der erste
   Aufruf einer Seite dauert - und wie lange der zweite.
2. Erklaere den Unterschied mit dem Handshake.
"""

# Folie 2 - einmal so, wie sie im Vortrag steht, und einmal so, wie das
# (nachgebaute) Modell sie im Chat vorschlaegt
FOLIE2 = """{
    akt: 'Aufbau',
    kicker: 'Bevor die Seite kommt',
    titel: 'Drei Schritte bis zur ersten Zeile',
    lead: 'Jeder Schritt wartet auf eine Antwort aus dem Netz.',
    inhalt: '<div class="spalten drei">' +
      '<div class="karte" data-ab="1"><div class="nummer">1</div><h3>DNS</h3>' +
      '<p>Der Browser fragt, welche Adresse zum Namen gehört.</p></div>' +
      '<div class="karte" data-ab="2"><div class="nummer">2</div><h3>TCP</h3>' +
      '<p>SYN, SYN-ACK, ACK: eine Rundreise, bevor Daten fließen.</p></div>' +
      '<div class="karte betont" data-ab="3"><div class="nummer">3</div><h3>TLS 1.3</h3>' +
      '<p>Schlüssel aushandeln: noch eine Rundreise.</p></div>' +
      '</div>',
    notizen: 'Erst die Reihenfolge, dann die Zeiten. **Die Zahlen kommen auf der nächsten ' +
      'Folie** - dort kann man an der RTT drehen.',
    material: 'skript/kapitel-3.md (Abschnitt 3.1, 3.2)'
  }"""

FOLIE2_NEU = FOLIE2.replace(
    "lead: 'Jeder Schritt wartet auf eine Antwort aus dem Netz.',",
    "lead: 'Warum wartet der Browser, bevor er fragen darf?',").replace(
    "'<p>Der Browser fragt, welche Adresse zum Namen gehört.</p></div>'",
    "'<p>Name → Adresse</p></div>'").replace(
    "'<p>SYN, SYN-ACK, ACK: eine Rundreise, bevor Daten fließen.</p></div>'",
    "'<p>SYN · SYN-ACK · ACK</p></div>'").replace(
    "'<p>Schlüssel aushandeln: noch eine Rundreise.</p></div>'",
    "'<p>Schlüssel aushandeln</p></div>'")


def folien_text():
    """Der Beispielvortrag: Titel, die Folie oben, Automat und Latenz aus
    der Galerie (dort vom faktenpruefer an den RFCs geprueft), Zaesur."""
    galerie = subprocess.run(["git", "show", "HEAD:galerie/folien.js"], cwd=WURZEL, capture_output=True,
                             text=True, encoding="utf-8", check=True).stdout

    def galerie_folie(titel):
        i = galerie.index("titel: '%s'" % titel)
        a = galerie.rindex("folien.push(", 0, i) + len("folien.push(")
        tiefe, j = 0, a
        while True:                      # die Klammern des Objekts (in den Folien steht keine in einer Zeichenkette)
            c = galerie[j]
            tiefe += c == "{"
            tiefe -= c == "}"
            j += 1
            if tiefe == 0:
                break
        return re.sub(r"akt: AKT,", "akt: 'Aufbau',", galerie[a:j]).replace(
            "kicker: 'BAUTEIL.automat · Kreis, Ereignisse',", "kicker: 'Zustände',").replace(
            "kicker: 'BAUTEIL.latenz · Regler und Phase',", "kicker: 'Dreh an der RTT',")

    teile = [
        """{
    klasse: 'nacht mitte',
    kurz: 'Titel',
    kicker: 'Netzwerktechnik · Kapitel 3',
    inhalt: '<p class="riesig">Was passiert, bevor<br>die <span class="hervor">Seite</span> lädt?</p>',
    notizen: 'Einstieg: Wer hat schon einmal auf eine weiße Seite gewartet? Worauf eigentlich?'
  }""",
        FOLIE2,
        galerie_folie("Eine Verbindung als Automat"),
        galerie_folie("Warum die erste Anfrage dreimal so lange dauert"),
        """{
    klasse: 'nacht mitte',
    kurz: 'Übung',
    inhalt: '<div class="zaesur"><p class="riesig">Jetzt seid ihr dran.</p>' +
      '<p class="aufgabe">Übung 3, Aufgabe 1: den ersten und den zweiten Aufruf messen.</p></div>',
    notizen: 'Zehn Minuten. Die Entwicklerwerkzeuge zeigen die Zeiten unter „Netzwerk“.'
  }""",
    ]
    return ("/* Verbindungen - Beispielvortrag fuer die Doku (werkzeug/doku_bilder.py). */\n\n"
            "(function () {\n  'use strict';\n\n  var folien = [];\n\n  window.VORTRAG_DAUER = 15;\n\n" +
            "".join("  folien.push(%s);\n\n" % t for t in teile) +
            "  window.FOLIEN = folien;\n})();\n")


def projekt_anlegen(ort):
    projekt = os.path.join(ort, PROJEKT_NAME)
    if os.path.exists(ort):
        shutil.rmtree(ort)
    for unter in ("skript", "uebungen"):
        os.makedirs(os.path.join(projekt, unter))
    io.open(os.path.join(projekt, "skript", "kapitel-3.md"), "w", encoding="utf-8").write(SKRIPT)
    io.open(os.path.join(projekt, "uebungen", "uebung-3.md"), "w", encoding="utf-8").write(UEBUNG)
    vortrag = A.neuer_vortrag(VORTRAG, WURZEL, projekt, titel="Verbindungen")
    io.open(os.path.join(vortrag, "folien.js"), "w", encoding="utf-8", newline="\n").write(folien_text())
    return projekt, vortrag


def dienst_starten(tmp, ort, projekt, antwort):
    # Der Benutzerordner der Werkstatt liegt mit am neutralen Ort: Die
    # Einstellungen nennen den Ort des Protokolls
    profil = os.path.join(ort, "AppData", "Roaming")
    heim = os.path.join(tmp, "heim")
    os.makedirs(heim, exist_ok=True)
    umgebung = dict(os.environ)
    for n in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer", "SW_PRUEF_WAEHLER"):
        umgebung.pop(n, None)
    umgebung.update({
        "PYTHONPATH": os.path.join(WURZEL, "werkstatt", "test", "nachbau"),
        "PYTHONIOENCODING": "utf-8",
        "APPDATA": profil, "XDG_CONFIG_HOME": profil, "USERPROFILE": heim,
        "ANTHROPIC_API_KEY": "sk-ant-beispiel-" + "x" * 26 + "a9f2",
        "SW_NACHBAU_ANTWORT": antwort,
        "SW_NACHBAU_MITSCHRIFT": os.path.join(tmp, "mitschrift.json"),
    })
    p = subprocess.Popen([sys.executable, "-u", os.path.join(WURZEL, "host", "lokal", "werkstatt.py"),
                          projekt, "--kein-fenster"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", env=umgebung)
    frist = time.time() + 30
    while time.time() < frist:
        m = re.search(r"Reiter: (http://127\.0\.0\.1:\d+/werkstatt/ui/huelle\.html\S*)", p.stdout.readline() or "")
        if m:
            return p, m.group(1)
    p.kill()
    sys.exit("[doku_bilder] Der Dienst hat keine Adresse genannt.")


# Der sichtbare Rahmen der Huelle hat dieselbe Herkunft - hineingreifen geht
RAHMEN = ("(Array.prototype.slice.call(document.querySelectorAll('#reiterrahmen iframe'))"
          ".filter(function (f) { return f.offsetWidth > 0; })[0] || {}).contentWindow")


def im_rahmen(ausdruck):
    # document als Parameter, nicht als var: das wuerde gehoben und
    # verdeckte das document der Huelle schon beim Suchen des Rahmens
    return "(function (w) { if (!w) return null; return (function (document, window) { " \
           "return (%s); })(w.document, w); })(%s)" % (ausdruck, RAHMEN)


def weiter(b, n):
    """n Klicks auf den Knopf unter der Buehne - bis zum Endstand der Folie."""
    for _ in range(n):
        b.js(im_rahmen("document.getElementById('b-weiter').click()"))
        b.ruhe(0.5)


def band(b, oben):
    """Das Band unten an der Trennlinie hoeher ziehen (wie mit der Maus)."""
    b.js(im_rahmen("(function () { var g = document.getElementById('untengriff');"
                   "function ev(art, y) { g.dispatchEvent(new window.PointerEvent(art, {button: 0, clientY: y,"
                   " pointerId: 7, bubbles: true})); }"
                   "var y = g.getBoundingClientRect().top; ev('pointerdown', y); ev('pointermove', %d);"
                   "return true; })()" % oben))
    b.ruhe(0.4)
    b.js(im_rahmen("(function () { var g = document.getElementById('untengriff');"
                   "g.dispatchEvent(new window.PointerEvent('pointerup', {button: 0, clientY: %d, pointerId: 7,"
                   " bubbles: true})); return true; })()" % oben))
    b.ruhe(0.6)


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("-o", "--ziel", default=os.path.join(WURZEL, "docs", "bilder"))
    a.add_argument("--ort", default=r"C:\Users\Public\Documents\Slidewright-Beispiel")
    x = a.parse_args()
    os.makedirs(x.ziel, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="slidewright-doku-")
    projekt, vortrag = projekt_anlegen(x.ort)
    antwort = os.path.join(tmp, "antwort.json")
    io.open(antwort, "w", encoding="utf-8").write(json.dumps({
        "antwort": "Ich habe die Karten auf Stichworte gekürzt und den Lead als Frage gestellt. "
                   "Die Reihenfolge und die Quellen bleiben.",
        "art": "aendern", "folie": FOLIE2_NEU, "css": "", "weitere": []}, ensure_ascii=False))
    dienst, huelle = dienst_starten(tmp, x.ort, projekt, antwort)
    bilder = []
    fehler = []

    def bild(b, name):
        b.ruhe(0.8)
        pfad = os.path.join(x.ziel, name)
        b.bild(pfad)
        bilder.append(pfad)
        print("[doku_bilder] " + os.path.relpath(pfad, WURZEL))

    try:
        with Browser(BREITE, HOEHE) as b:
            b.oeffnen(huelle)
            b.warte("document.readyState === 'complete'", 30)
            # Der Vortrag als Reiter: mit dem Projekt oeffnet sich sein einziger Vortrag
            try:
                b.warte(im_rahmen("document.querySelectorAll('#folienliste li').length === 5"), 40)
            except TimeoutError:
                b.bild(os.path.join(x.ziel, "fehler.png"))
                print(b.js("JSON.stringify(Array.prototype.map.call(document.querySelectorAll('iframe'),"
                           "function (f) { return [f.src.split('?')[0], f.offsetWidth]; }))"))
                print(b.js(im_rahmen("document.querySelectorAll('#folienliste li').length")))
                raise
            b.warte(im_rahmen("document.getElementById('sendezeile') && "
                              "document.getElementById('sendezeile').textContent.indexOf('→') >= 0"), 30)

            # 1 - die Werkstatt: Projekt links, Folie auf der Buehne, Chat unten
            b.js(im_rahmen("document.querySelectorAll('#folienliste li')[3].click()"))
            b.ruhe(2.5)
            weiter(b, 6)
            bild(b, "werkstatt.png")

            # 2 - ein Wunsch im Chat, die Antwort als Karte mit Diff
            b.js(im_rahmen("document.querySelectorAll('#folienliste li')[1].click()"))
            b.ruhe(1.5)
            weiter(b, 3)
            b.js(im_rahmen("(function(){var r=document.querySelector('.reiter[data-seite=chat]');"
                           "if (r) r.click(); var f=document.getElementById('chateingabe');"
                           "f.value='Die Karten nur mit Stichworten, und der Lead als Frage.';"
                           "document.getElementById('b-chat').click(); return true;})()"))
            b.warte(im_rahmen("document.querySelectorAll('.karte-ki').length > 0"), 60)
            try:
                b.warte(im_rahmen("/befund (gut|warn|schlecht)/.test("
                                  "(document.querySelector('.karte-ki .befund') || {}).className || '')"), 60)
            except TimeoutError:
                fehler.append("chat: kein Befund des Probelaufs")
            # Die Zeile mit Modell und Token nennt hier das nachgebaute Modell
            # ("nachbau") - sie gehoert nicht ins Bild
            b.js(im_rahmen("Array.prototype.forEach.call(document.querySelectorAll('.kifuss'),"
                           "function (e) { e.style.visibility = 'hidden'; })"))
            band(b, 300)
            b.js(im_rahmen("(function () { var v = document.getElementById('chatverlauf');"
                           "var k = document.querySelector('.karte-ki');"
                           "v.scrollTop = k.offsetTop - v.offsetTop - 8; return true; })()"))
            bild(b, "chat.png")

            # 3 - die Bauteilbibliothek (Band unten eingeklappt, sonst verdeckt es sie)
            b.js(im_rahmen("document.getElementById('b-unten').click()"))
            b.js("document.getElementById('m-bauteile').click()")
            b.ruhe(3)
            bild(b, "bauteile.png")
            b.js(im_rahmen("(document.getElementById('b-sf-zu') || {click: function(){}}).click()"))

            # 4 - Einstellungen
            b.js("document.getElementById('m-einstellungen').click()")
            b.ruhe(1.5)
            bild(b, "einstellungen.png")
            b.js(im_rahmen("(document.getElementById('b-einstellungen-zu') || {click: function(){}}).click()"))

            # 5 - das Menue Datei
            b.js("document.getElementById('m-datei').click()")
            b.ruhe(0.6)
            bild(b, "menue-datei.png")
            b.js("document.getElementById('m-datei').click()")
            b.ruhe(0.4)

            # 6 - die Startseite (Projekt geschlossen; die Liste nennt den neutralen Pfad)
            b.js(im_rahmen("window.postMessage && 0"))
            b.js("document.getElementById('m-datei').click()")
            b.ruhe(0.5)
            b.js("document.querySelector('[data-befehl=\"projekt-schliessen\"]').click()")
            b.ruhe(4)
            bild(b, "startseite.png")
            fehler += ["JS: " + str(e)[:200] for e in b.ausnahmen]
    finally:
        dienst.kill()
        dienst.wait(timeout=10)
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(x.ort, ignore_errors=True)
    for f in fehler:
        print("[doku_bilder] FEHL " + f)
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
