"""anleitung_bilder.py -- Die Bilder der Anleitung (anleitung/<sprache>/bilder.js) aus der echten Werkstatt.

    python werkzeug/anleitung_bilder.py [--sprache de|en] [--ort <Ordner>]

Die Anleitung ist ein Slidewright-Vortrag (Nutzer, 5. Dezember 2026: „die
Doku sollte mit Bildern einfach nur zeigen, wie man einen Vortrag und ein
Arbeitsblatt macht und es exportiert … mit interaktiven Bildern“). Ihre
Bilder entstehen hier: ein Beispielprojekt nur mit Unterlagen, die echte
Werkstatt ohne Fenster, das nachgebaute Modell aus werkstatt/test/nachbau
(ohne Netz, ohne Kosten) - und der ganze Weg wie ein Mensch: Projekt,
neuer Vortrag, Wunsch, Gliederung, Bau, Alle übernehmen, eine Folie
ändern, Veröffentlichen, Arbeitsblatt, Blatt und Lösung, Veröffentlichen.

Zu jedem Bild speichert es die Lage der Knöpfe und Felder, auf die die
Anleitung zeigt - so sitzen ihre Markierungen auch nach einer Änderung der
Oberfläche richtig. Ergebnis: anleitung/<sprache>/bilder.js mit
window.ANLEITUNG = {name: {src, b, h, p: {marke: [x, y, b, h]}}} (Bilder als
JPEG im Text, damit der Vortrag eine Datei bleibt).

Das Projekt liegt unter einem neutralen Pfad (kein Pfad dieses Rechners im
Bild) und wird danach entfernt. Rueckgabewert 0, wenn alle Bilder entstanden.
"""

import argparse
import base64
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
from cdp import Browser                                       # noqa: E402
import doku_bilder as D                                        # noqa: E402

BREITE, HOEHE = 1440, 860
RAHMEN = D.RAHMEN
im_rahmen = D.im_rahmen

GLIEDERUNG = {
    "antwort": "Vier Folien: ein Einstieg mit der Frage, die drei Schritte vor der ersten Zeile, "
               "die Wartezeit zum Drehen und eine Übung zum Schluss.",
    "titel": "Was passiert, bevor die Seite lädt?",
    # Die Titelfolie setzt die Werkstatt selbst daraus - ihr Plan unten wird nie gefragt
    "titelfolie": {"untertitel": "Vor der ersten Zeile laufen drei Schritte.", "notizen": "Mit der Frage einsteigen."},
    "folien": [
        {"titel": "Drei Schritte vor der ersten Zeile", "kernaussage": "DNS, TCP und TLS kommen vor der Anfrage.",
         "quellen": ["skript/kapitel-3.md (Zeilen 3-6)"]},
        {"titel": "Warum die erste Anfrage dreimal so lange dauert",
         "kernaussage": "Jeder Handshake kostet eine Rundreise.", "quellen": ["skript/kapitel-3.md (Zeilen 8-17)"]},
        {"titel": "Jetzt seid ihr dran", "kernaussage": "Die Zeiten selbst messen.", "quellen": ["uebungen/uebung-3.md"]},
    ]}

FOLIE_TITEL = """{
    klasse: 'nacht mitte',
    kurz: 'Titel',
    kicker: 'Netzwerktechnik · Kapitel 3',
    inhalt: '<p class="riesig">Was passiert, bevor<br>die <span class="hervor">Seite</span> lädt?</p>',
    notizen: 'Einstieg: Wer hat schon einmal auf eine weiße Seite gewartet? Worauf eigentlich?',
    material: 'skript/kapitel-3.md'
  }"""

FOLIE_SCHRITTE = """{
    kicker: 'Vor der ersten Zeile',
    titel: 'Drei Schritte vor der ersten Zeile',
    lead: 'Bevor der Browser die Seite anfragt, braucht er eine Adresse und eine sichere Leitung.',
    inhalt: '<div class="buehnenbild"><div class="kette">' +
      '<div class="station" data-ab="1"><b>1 · DNS</b><h3>Name → Adresse</h3><p>Wo wohnt der Server?</p></div>' +
      '<span class="kettenpfeil" data-ab="2">→</span>' +
      '<div class="station" data-ab="2"><b>2 · TCP</b><h3>Leitung auf</h3><p>eine Rundreise</p></div>' +
      '<span class="kettenpfeil" data-ab="3">→</span>' +
      '<div class="station" data-ab="3"><b>3 · TLS</b><h3>Schlüssel aus</h3><p>noch eine Rundreise</p></div>' +
      '<span class="kettenpfeil" data-ab="4">→</span>' +
      '<div class="station" data-ab="4"><b>GET</b><h3>Die Seite</h3><p>erst jetzt</p></div>' +
      '</div></div>',
    notizen: 'Die Reihenfolge ist fest: ohne Adresse keine Verbindung, ohne Verbindung keine Schlüssel.',
    material: 'skript/kapitel-3.md, Abschnitt 3'
  }"""

FOLIE_SCHRITTE_NEU = """{
    kicker: 'Vor der ersten Zeile',
    titel: 'Drei Schritte vor der ersten Zeile',
    lead: 'Erst Adresse, dann Leitung, dann Schlüssel - und erst dann die Seite.',
    inhalt: '<div class="buehnenbild"><div class="spalten drei">' +
      '<div class="karte" data-ab="1"><span class="nummer">1 · DNS</span><h3>Wo wohnt der Server?</h3>' +
      '<p>Der Name wird zur Adresse.</p></div>' +
      '<div class="karte" data-ab="2"><span class="nummer">2 · TCP</span><h3>Leitung auf</h3>' +
      '<p>Drei Nachrichten, eine Rundreise.</p></div>' +
      '<div class="karte" data-ab="3"><span class="nummer">3 · TLS</span><h3>Schlüssel aus</h3>' +
      '<p>Noch eine Rundreise.</p></div>' +
      '</div></div>',
    notizen: 'Die Reihenfolge ist fest: ohne Adresse keine Verbindung, ohne Verbindung keine Schlüssel.',
    material: 'skript/kapitel-3.md, Abschnitt 3'
  }"""

FOLIE_UEBUNG = """{
    klasse: 'nacht mitte',
    kurz: 'Übung',
    inhalt: '<div class="zaesur"><p class="riesig">Jetzt seid ihr dran.</p>' +
      '<p class="aufgabe">Übung 3, Aufgabe 1: den ersten und den zweiten Aufruf messen.</p></div>',
    notizen: 'Zehn Minuten. Die Entwicklerwerkzeuge zeigen die Zeiten unter „Netzwerk“.',
    material: 'uebungen/uebung-3.md'
  }"""

BLATT = {
    "fassung": 2,
    "kopf": {"kicker": "Netzwerktechnik · Kapitel 3", "titel": "Verbindungen", "untertitel": "Übung zum Vortrag"},
    "lernziele": ["Ich kann die Schritte vor einer Anfrage in die richtige Reihenfolge bringen.",
                  "Ich kann erklären, warum eine zweite Anfrage schneller ist."],
    "aufgaben": [
        {"titel": "Was zuerst?", "sozialform": "einzel", "minuten": 5, "quellen": ["Folie 2"],
         "teile": [{"typ": "reihenfolge", "schritte": ["TLS-Handshake", "GET /index.html", "DNS-Anfrage", "TCP-Handshake"],
                    "loesung": [3, 4, 1, 2]}]},
        {"titel": "Begriffe", "sozialform": "partner", "minuten": 6, "quellen": ["Folie 3"],
         "teile": [{"typ": "zuordnen", "links": ["DNS", "TCP", "TLS"],
                    "rechts": ["handelt die Schlüssel aus", "macht aus dem Namen eine Adresse",
                               "baut die Verbindung auf", "komprimiert die Seite"], "loesung": [1, 2, 0]},
                   {"typ": "luecken", "text": "Der Handshake von TCP braucht [[drei]] Nachrichten und kostet eine [[Rundreise]]."}]},
        {"titel": "Nachdenken", "sozialform": "gruppe", "minuten": 8, "quellen": ["Folie 3"],
         "teile": [{"typ": "frage", "text": "Warum ist der zweite Aufruf derselben Seite schneller?", "zeilen": 3,
                    "loesung": "Die Verbindung wird wiederverwendet - TCP- und TLS-Handshake fallen weg."}]}
    ],
    "mitnehmen": ["Vor jeder ersten Anfrage: DNS, TCP, TLS."]
}

# --- Englisch: dasselbe Beispiel. Die Wartezeit nicht mit BAUTEIL.latenz -
# dessen Beschriftungen („gesamt“, „angenommen“) sind noch deutsch (kern/,
# vorher zum architekt) -, sondern als Folie mit eigenem Regler.
SKRIPT_EN = """# Chapter 3 · Connections

Before a browser receives the first line of a page, a few things happen:
it asks for the address (DNS), opens a TCP connection and agrees on keys
with TLS. Only then does the actual request go out.

## 3.1 The handshake

TCP needs three messages to open a connection (SYN, SYN-ACK, ACK) - one
round trip (RTT) before data can flow (RFC 9293, section 3.5).

## 3.2 TLS 1.3

The full TLS 1.3 handshake costs one more RTT (RFC 9846, section 2). If the
connection is reused, both go away.
"""

UEBUNG_EN = """# Exercise 3

1. Use the browser's developer tools to measure how long the first request
   for a page takes - and how long the second one takes.
2. Explain the difference with the handshake.
"""

GLIEDERUNG_EN = {
    "antwort": "Four slides: an opening question, the three steps before the first line, the waiting time "
               "to play with, and an exercise at the end.",
    "titel": "What happens before the page loads?",
    "titelfolie": {"untertitel": "Three steps run before the first line.", "notizen": "Open with the question."},
    "folien": [
        {"titel": "Three steps before the first line", "kernaussage": "DNS, TCP and TLS come before the request.",
         "quellen": ["notes/chapter-3.md (lines 3-6)"]},
        {"titel": "Why the first request takes three times as long",
         "kernaussage": "Every handshake costs a round trip.", "quellen": ["notes/chapter-3.md (lines 8-17)"]},
        {"titel": "Your turn", "kernaussage": "Measure the times yourself.", "quellen": ["exercises/exercise-3.md"]},
    ]}

FOLIE_TITEL_EN = """{
    klasse: 'nacht mitte',
    kurz: 'Title',
    kicker: 'Networking · Chapter 3',
    inhalt: '<p class="riesig">What happens before<br>the <span class="hervor">page</span> loads?</p>',
    notizen: 'Opening: who has ever waited for a white page? Waited for what, exactly?',
    material: 'notes/chapter-3.md'
  }"""

FOLIE_SCHRITTE_EN = """{
    kicker: 'Before the first line',
    titel: 'Three steps before the first line',
    lead: 'Before the browser asks for the page, it needs an address and a secure line.',
    inhalt: '<div class="buehnenbild"><div class="kette">' +
      '<div class="station" data-ab="1"><b>1 · DNS</b><h3>Name → address</h3><p>Where does the server live?</p></div>' +
      '<span class="kettenpfeil" data-ab="2">→</span>' +
      '<div class="station" data-ab="2"><b>2 · TCP</b><h3>Line open</h3><p>one round trip</p></div>' +
      '<span class="kettenpfeil" data-ab="3">→</span>' +
      '<div class="station" data-ab="3"><b>3 · TLS</b><h3>Keys agreed</h3><p>one more round trip</p></div>' +
      '<span class="kettenpfeil" data-ab="4">→</span>' +
      '<div class="station" data-ab="4"><b>GET</b><h3>The page</h3><p>only now</p></div>' +
      '</div></div>',
    notizen: 'The order is fixed: no address, no connection; no connection, no keys.',
    material: 'notes/chapter-3.md, section 3'
  }"""

FOLIE_SCHRITTE_NEU_EN = """{
    kicker: 'Before the first line',
    titel: 'Three steps before the first line',
    lead: 'Address first, then the line, then the keys - and only then the page.',
    inhalt: '<div class="buehnenbild"><div class="spalten drei">' +
      '<div class="karte" data-ab="1"><span class="nummer">1 · DNS</span><h3>Where does the server live?</h3>' +
      '<p>The name becomes an address.</p></div>' +
      '<div class="karte" data-ab="2"><span class="nummer">2 · TCP</span><h3>Line open</h3>' +
      '<p>Three messages, one round trip.</p></div>' +
      '<div class="karte" data-ab="3"><span class="nummer">3 · TLS</span><h3>Keys agreed</h3>' +
      '<p>One more round trip.</p></div>' +
      '</div></div>',
    notizen: 'The order is fixed: no address, no connection; no connection, no keys.',
    material: 'notes/chapter-3.md, section 3'
  }"""

FOLIE_LATENZ_EN = """{
    kicker: 'Turn the RTT',
    titel: 'Why the first request takes three times as long',
    lead: 'The RTT is assumed - drag it. A new connection needs TCP and TLS first.',
    inhalt: '<div class="buehnenbild"><div class="spalten zwei">' +
      '<div class="regler"><label class="regel"><span class="regelkopf">RTT <i class="rtt-wert">20 ms</i></span>' +
      '<input type="range" class="rtt" min="1" max="300" value="20" aria-label="RTT in ms">' +
      '<span class="regeltext">assumed, not measured - drag to try a slow network</span></label></div>' +
      '<div class="spalten zwei">' +
      '<div class="karte zahlkarte" data-ab="1"><span class="zahlgross neu-wert">60 ms</span>' +
      '<p>new connection<br>TCP + TLS 1.3 + request = 3 RTT</p></div>' +
      '<div class="karte zahlkarte" data-ab="2"><span class="zahlgross alt-wert">20 ms</span>' +
      '<p>reused connection<br>only the request = 1 RTT</p></div>' +
      '</div></div></div>',
    start: function (el) {
      var r = el.querySelector('.rtt');
      function rechnen() {
        var v = parseInt(r.value, 10);
        el.querySelector('.rtt-wert').textContent = v + ' ms';
        el.querySelector('.neu-wert').textContent = (3 * v) + ' ms';
        el.querySelector('.alt-wert').textContent = v + ' ms';
      }
      r.addEventListener('input', rechnen);
      rechnen();
      return function () { r.removeEventListener('input', rechnen); };
    },
    notizen: 'A new connection needs 1 RTT for TCP and 1 RTT for the full TLS 1.3 handshake before the ' +
      'request goes out: 3 RTT until the answer - without DNS and server time. Reused: 1 RTT.\\n\\n' +
      'The 20 ms are assumed. Drag to 150 ms: the first request takes almost half a second.',
    material: 'notes/chapter-3.md; RFC 9293 section 3.5, RFC 9846 section 2'
  }"""

FOLIE_UEBUNG_EN = """{
    klasse: 'nacht mitte',
    kurz: 'Exercise',
    inhalt: '<div class="zaesur"><p class="riesig">Your turn.</p>' +
      '<p class="aufgabe">Exercise 3, task 1: measure the first and the second request.</p></div>',
    notizen: 'Ten minutes. The developer tools show the times under “Network”.',
    material: 'exercises/exercise-3.md'
  }"""

BLATT_EN = {
    "fassung": 2,
    "kopf": {"kicker": "Networking · Chapter 3", "titel": "Connections", "untertitel": "Exercise for the talk"},
    "lernziele": ["I can put the steps before a request in the right order.",
                  "I can explain why a second request is faster."],
    "aufgaben": [
        {"titel": "What comes first?", "sozialform": "einzel", "minuten": 5, "quellen": ["Slide 2"],
         "teile": [{"typ": "reihenfolge", "schritte": ["TLS handshake", "GET /index.html", "DNS query", "TCP handshake"],
                    "loesung": [3, 4, 1, 2]}]},
        {"titel": "Terms", "sozialform": "partner", "minuten": 6, "quellen": ["Slide 3"],
         "teile": [{"typ": "zuordnen", "links": ["DNS", "TCP", "TLS"],
                    "rechts": ["agrees on the keys", "turns the name into an address",
                               "opens the connection", "compresses the page"], "loesung": [1, 2, 0]},
                   {"typ": "luecken", "text": "The TCP handshake needs [[three]] messages and costs one [[round trip]]."}]},
        {"titel": "Think about it", "sozialform": "gruppe", "minuten": 8, "quellen": ["Slide 3"],
         "teile": [{"typ": "frage", "text": "Why is the second request for the same page faster?", "zeilen": 3,
                    "loesung": "The connection is reused - the TCP and TLS handshakes go away."}]}
    ],
    "mitnehmen": ["Before every first request: DNS, TCP, TLS."]
}


def inhalt(sprache):
    """Alles, was das Beispiel in einer Sprache braucht."""
    if sprache == "en":
        return {
            "projekt": "Networking", "ordner": ("notes", "exercises"),
            "dateien": {"notes/chapter-3.md": SKRIPT_EN, "exercises/exercise-3.md": UEBUNG_EN},
            "vortrag": "Connections",
            "wunsch_bau": "A talk on chapter 3 from notes/chapter-3.md, 15 minutes, with the exercise at the end.",
            "wunsch_aendern": "The steps as cards with one sentence each.",
            "gliederung": GLIEDERUNG_EN,
            "folien": [
                ("Title slide with the guiding question, nothing to operate because it only opens.", FOLIE_TITEL_EN,
                 "notes/chapter-3.md"),
                ("The four steps click by click, nothing to operate because it is only the order.",
                 FOLIE_SCHRITTE_EN, "notes/chapter-3.md"),
                ("The waiting time with a slider for the RTT, computed on the slide.", FOLIE_LATENZ_EN,
                 "notes/chapter-3.md"),
                ("The exercise, nothing to operate because it leads to the task.", FOLIE_UEBUNG_EN,
                 "exercises/exercise-3.md")],
            "aendern": ("The steps are now three cards with one sentence each; the order stays.", FOLIE_SCHRITTE_NEU_EN),
            "blatt": BLATT_EN,
            "blatt_antwort": "Three tasks for 20 minutes: the order, matching terms and a question about the second "
                             "request.",
        }
    latenz = D.folien_text()
    i = latenz.index("titel: 'Warum die erste Anfrage dreimal so lange dauert'")
    a0 = latenz.rindex("folien.push(", 0, i) + len("folien.push(")
    a1 = latenz.index("});\n", i) + 1
    return {
        "projekt": D.PROJEKT_NAME, "ordner": ("skript", "uebungen"),
        "dateien": {"skript/kapitel-3.md": D.SKRIPT, "uebungen/uebung-3.md": D.UEBUNG},
        "vortrag": "Verbindungen",
        "wunsch_bau": "Ein Vortrag zu Kapitel 3 aus skript/kapitel-3.md, 15 Minuten, mit der Übung am Schluss.",
        "wunsch_aendern": "Die Schritte als Karten mit je einem Satz.",
        "gliederung": GLIEDERUNG,
        "folien": [
            ("Titelfolie mit der Leitfrage, ohne Bedienung, weil sie nur einleitet.", FOLIE_TITEL, "skript/kapitel-3.md"),
            ("Die vier Schritte Klick für Klick, ohne Bedienung, weil es nur die Reihenfolge ist.", FOLIE_SCHRITTE,
             "skript/kapitel-3.md"),
            ("Die Wartezeit mit einem Regler für die RTT.", latenz[a0:a1], "skript/kapitel-3.md"),
            ("Die Übung, ohne Bedienung, weil sie zur Aufgabe überleitet.", FOLIE_UEBUNG, "uebungen/uebung-3.md")],
        "aendern": ("Die Schritte stehen jetzt als drei Karten mit je einem Satz; die Reihenfolge bleibt.",
                    FOLIE_SCHRITTE_NEU),
        "blatt": BLATT,
        "blatt_antwort": "Drei Aufgaben für 20 Minuten: die Reihenfolge, Begriffe zuordnen und eine Frage zum "
                         "zweiten Aufruf.",
    }


def rect_js(sel, rahmen):
    """[x, y, b, h] eines Elements im Bild - im sichtbaren Rahmen oder in der Huelle.
    "text:<regex>" sucht einen Knopf nach seiner Aufschrift (der letzte, der passt)."""
    if sel.startswith("text:"):
        such = ("Array.prototype.filter.call(d.querySelectorAll('button'), function (x) {"
                " return x.offsetWidth > 0 && %s.test(x.textContent.trim()); }).pop()" % sel[5:])
    else:
        such = "d.querySelector(%s)" % json.dumps(sel)
    if not rahmen:
        return ("(function(){var d=document, e=%s; if(!e) return null; var r=e.getBoundingClientRect();"
                "return [r.left, r.top, r.width, r.height].map(Math.round);})()" % such)
    return ("(function(){var f=Array.prototype.slice.call(document.querySelectorAll('#reiterrahmen iframe'))"
            ".filter(function(x){return x.offsetWidth>0;})[0]; if(!f) return null; var d=f.contentDocument, e=%s;"
            "if(!e) return null; var a=f.getBoundingClientRect(), r=e.getBoundingClientRect();"
            # Im Chat nur, was davon zu sehen ist (die Karte kann unter dem Eingabefeld weiterlaufen)
            "var c=e.closest('#chatverlauf'), o=r.top, u=r.bottom; if(c){var k=c.getBoundingClientRect();"
            " o=Math.max(o,k.top); u=Math.min(u,k.bottom);} if(u<=o) return null;"
            "return [a.left+r.left, a.top+o, r.width, u-o].map(Math.round);})()" % such)


def knopf_js(text_re):
    """Ein Knopf im Rahmen nach seiner Aufschrift - fuer die Bau-Karte."""
    return ("Array.prototype.filter.call(document.querySelectorAll('button'), function (x) {"
            " return %s.test(x.textContent); }).pop()" % text_re)


def bis_ende(b):
    """Weiter bis zum letzten Schritt der Folie - nie auf die naechste."""
    for _ in range(20):
        t = b.js(im_rahmen("document.getElementById('schrittanzeige').textContent")) or ""
        m = re.search(r"(\d+) / (\d+)$", t.strip())
        if not re.search("Schritt|Step", t) or (m and m.group(1) == m.group(2)):
            return
        b.js(im_rahmen("document.getElementById('b-weiter').click()"))
        b.ruhe(0.5)


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--sprache", default="de", choices=("de", "en"))
    a.add_argument("--ort", help="wo das Beispielprojekt entsteht (neutral; Vorgabe je Sprache)")
    a.add_argument("--texte", help="den sichtbaren Text jedes Bildes als JSON hierher (zum Finden fehlender Uebersetzungen)")
    x = a.parse_args()
    # Der Pfad steht auf der Startseite im Bild - also in der Sprache der Anleitung
    x.ort = x.ort or (r"C:\Users\Public\Documents\Slidewright-Guide" if x.sprache == "en"
                      else r"C:\Users\Public\Documents\Slidewright-Anleitung")
    ziel = os.path.join(WURZEL, "anleitung", x.sprache)
    os.makedirs(ziel, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="slidewright-anleitung-")
    # Das Projekt: nur Unterlagen, noch kein Vortrag
    I = inhalt(x.sprache)
    projekt = os.path.join(x.ort, I["projekt"])
    if os.path.exists(x.ort):
        shutil.rmtree(x.ort)
    for unter in I["ordner"]:
        os.makedirs(os.path.join(projekt, unter))
    for name, text in I["dateien"].items():
        io.open(os.path.join(projekt, *name.split("/")), "w", encoding="utf-8").write(text)
    # Das nachgebaute Modell: Bau nach Plan, Antworten aus einer Datei
    plan = os.path.join(tmp, "bau.json")
    json.dump({"warte": 0.5, "gliederung": I["gliederung"], "folien": {
        str(n + 1): {"antwort": f[0], "folie": f[1], "quellen": [f[2]]} for n, f in enumerate(I["folien"])}},
        io.open(plan, "w", encoding="utf-8"), ensure_ascii=False)
    antwort = os.path.join(tmp, "antwort.json")
    io.open(antwort, "w", encoding="utf-8").write(json.dumps({
        "antwort": I["aendern"][0], "art": "aendern", "folie": I["aendern"][1], "css": "", "weitere": []},
        ensure_ascii=False))
    os.environ["SW_NACHBAU_BAU"] = plan
    # Die Sprache der Oberflaeche: die Einstellung im Benutzerordner der Aufnahme
    profil = os.path.join(x.ort, "AppData", "Roaming", "Slidewright")
    os.makedirs(profil, exist_ok=True)
    io.open(os.path.join(profil, "einstellungen.json"), "w", encoding="utf-8").write(
        json.dumps({"sprache": x.sprache}))
    texte = {}
    dienst, huelle = D.dienst_starten(tmp, x.ort, projekt, antwort)
    ergebnis = {}
    fehler = []

    def bild(b, name, marken):
        b.ruhe(0.9)
        roh = base64.b64decode(b.ruf("Page.captureScreenshot", format="jpeg", quality=82)["data"])
        p = {}
        for k, (sel, rahmen) in marken.items():
            r = b.js(rect_js(sel, rahmen))
            if r:
                p[k] = r
            else:
                fehler.append("%s: Marke %s (%s) nicht gefunden" % (name, k, sel))
        texte[name] = (b.js("document.body.innerText") or "") + "\n----\n" + (b.js(im_rahmen("document.body.innerText")) or "")
        gross = b.js("[innerWidth, innerHeight]")
        ergebnis[name] = {"src": "data:image/jpeg;base64," + base64.b64encode(roh).decode(),
                          "b": gross[0], "h": gross[1], "p": p}
        print("[anleitung] %s  %d KB  %s" % (name, len(roh) // 1024, ", ".join(sorted(p))))

    def rahmen(ausdruck):
        return b.js(im_rahmen(ausdruck))

    try:
        with Browser(BREITE, HOEHE) as b:
            b.oeffnen(huelle)
            b.warte("document.readyState === 'complete'", 30)
            b.warte(im_rahmen("!!document.getElementById('b-start-vortrag') && "
                              "document.getElementById('b-start-vortrag').offsetWidth > 0"), 40)
            # 1 - das Projekt ist offen: links die Unterlagen, „Neuer Vortrag“
            bild(b, "projekt", {"baum": ("#startbaum", True), "neu": ("#b-start-vortrag", True)})

            # 2 - der Dialog „Neuer Vortrag“
            rahmen("document.getElementById('b-start-vortrag').click()")
            b.warte(im_rahmen("!document.getElementById('vortragfeld').hidden"), 10)
            rahmen("(function(){var e=document.getElementById('vortragneuname'); e.value=" + json.dumps(I["vortrag"]) + ";"
                   "e.dispatchEvent(new Event('input', {bubbles: true})); return true;})()")
            bild(b, "neuer-vortrag", {"name": ("#vortragneuname", True), "anlegen": ("#b-vortrag-anlegen", True)})

            # 3 - der leere Vortrag: im Chat sagen, was er zeigen soll
            rahmen("document.getElementById('b-vortrag-anlegen').click()")
            b.warte(im_rahmen("document.getElementById('b-chat') && /Vortrag bauen|Build talk/.test("
                              "document.getElementById('b-chat').textContent)"), 40)
            b.ruhe(1.5)
            rahmen("(function(){var f=document.getElementById('chateingabe');"
                   "f.value=" + json.dumps(I["wunsch_bau"]) + ";"
                   "f.dispatchEvent(new Event('input', {bubbles: true})); return true;})()")
            bild(b, "wunsch", {"eingabe": ("#chateingabe", True), "bauen": ("#b-chat", True)})

            # 4 - die Gliederung
            rahmen("document.getElementById('b-chat').click()")
            b.warte(im_rahmen("document.querySelectorAll('.karte-bau .gliederung li').length === 4"), 60)
            D.band(b, 260)
            b.js(im_rahmen("(" + knopf_js("/^Folien bauen|^Build slides/") + ").scrollIntoView({block:'end'})"))
            b.ruhe(0.6)
            bild(b, "gliederung", {"titel": (".karte-bau .gliederung li:last-child", True),
                                   "bauen": ("text:/^Folien bauen|^Build slides/", True)})

            # 5 - gebaut: Folie für Folie, dann „Alle übernehmen“
            b.js(im_rahmen("(" + knopf_js("/^Folien bauen|^Build slides/") + ").click()"))
            b.warte(im_rahmen("!!(" + knopf_js("/^Alle übernehmen|^Apply all/") + ")"), 180)
            b.ruhe(1)
            b.js(im_rahmen("(" + knopf_js("/^Alle übernehmen|^Apply all/") + ").scrollIntoView({block:'end'})"))
            bild(b, "gebaut", {"liste": (".karte-bau .bauliste", True),
                               "alle": ("text:/^Alle übernehmen|^Apply all/", True)})

            # 6 - der Vortrag steht: Folien links, die Bühne
            b.js(im_rahmen("(" + knopf_js("/^Alle übernehmen|^Apply all/") + ").click()"))
            b.warte(im_rahmen("document.querySelectorAll('#folienliste li').length === 4 && "
                              "!/slidewright:leer/.test('')"), 60)
            b.ruhe(2)
            rahmen("document.getElementById('b-unten').click()")
            for _ in range(20):
                rahmen("document.querySelectorAll('#folienliste li')[2].click()")
                b.ruhe(1)
                if b.js(im_rahmen("/^(Folie|Slide) 3 /.test(document.getElementById('schrittanzeige').textContent)")):
                    break
            bis_ende(b)
            bild(b, "vortrag", {"folien": ("#folienliste", True), "buehne": ("#rahmen", True)})

            # 7 - zeigen statt beschreiben: im Wahlmodus ein Element der Folie anklicken
            #     (die Vorschau ist abgeschottet - ein echter Mausklick ueber das DevTools-Protokoll)
            for _ in range(20):
                rahmen("document.querySelectorAll('#folienliste li')[1].click()")
                b.ruhe(1)
                if b.js(im_rahmen("/^(Folie|Slide) 2 /.test(document.getElementById('schrittanzeige').textContent)")):
                    break
            bis_ende(b)
            rahmen("document.getElementById('b-wahl').classList.contains('an') || document.getElementById('b-wahl').click()")
            b.ruhe(0.5)
            v = b.js(rect_js("#rahmen iframe", True))
            # die zweite Station der Kette: etwa 39 % der Breite, 59 % der Hoehe der Folie
            mx, my = v[0] + v[2] * 0.39, v[1] + v[3] * 0.59
            b.ruf("Input.dispatchMouseEvent", type="mouseMoved", x=mx, y=my, button="none", buttons=0)
            for art, knoepfe in (("mousePressed", 1), ("mouseReleased", 0)):
                b.ruf("Input.dispatchMouseEvent", type=art, x=mx, y=my, button="left", buttons=knoepfe, clickCount=1)
            try:
                b.warte(im_rahmen("document.getElementById('b-wahl-ki').offsetWidth > 0 && "
                                  "!document.getElementById('a-auswahl').hidden"), 15)
            except TimeoutError:
                fehler.append("auswahl: kein Element gewaehlt")
            bild(b, "auswahl", {"wahl": ("#b-wahl", True), "ki": ("#b-wahl-ki", True),
                                "text": ("#b-wahl-text", True), "felder": ("#a-auswahl", True)})

            # 8 - „Mit KI anpassen“: die Auswahl geht als Chip in den Chat, dazu der Wunsch
            rahmen("document.getElementById('b-wahl-ki').click()")
            b.ruhe(0.8)
            rahmen("(function(){var f=document.getElementById('chateingabe'); f.value=" +
                   json.dumps(I["wunsch_aendern"]) + "; f.dispatchEvent(new Event('input', {bubbles: true}));"
                   " return true;})()")
            D.band(b, 420)
            bild(b, "chip", {"chip": ("#chatauswahl", True), "eingabe": ("#chateingabe", True),
                             "senden": ("#b-chat", True)})
            rahmen("document.getElementById('b-chat').click()")
            b.warte(im_rahmen("document.querySelectorAll('.karte-ki').length > 0"), 60)
            try:
                b.warte(im_rahmen("/befund (gut|warn|schlecht)/.test("
                                  "(document.querySelector('.karte-ki .befund') || {}).className || '')"), 60)
            except TimeoutError:
                fehler.append("aendern: kein Befund des Probelaufs")
            rahmen("Array.prototype.forEach.call(document.querySelectorAll('.kifuss'),"
                   "function (e) { e.style.visibility = 'hidden'; })")
            D.band(b, 300)
            rahmen("document.querySelector('.karte-ki .knoepfe .speichern').scrollIntoView({block: 'end'})")
            bild(b, "aendern", {"karte": (".karte-ki", True), "uebernehmen": (".karte-ki .knoepfe .speichern", True),
                                "eingabe": ("#chateingabe", True)})
            rahmen("document.querySelector('.karte-ki .knoepfe .speichern').click()")
            b.ruhe(3)

            # 8 - veröffentlichen: Datei → Veröffentlichen
            b.js("document.getElementById('m-datei').click()")
            b.ruhe(0.6)
            bild(b, "veroeffentlichen", {"datei": ("#m-datei", False),
                                         "veroeffentlichen": ("[data-befehl=\"veroeffentlichen\"]", False)})
            b.js("document.querySelector('[data-befehl=\"veroeffentlichen\"]').click()")
            b.warte(im_rahmen("/da/.test(document.getElementById('meldung').className)"), 30)
            b.ruhe(0.3)
            bild(b, "veroeffentlicht", {"meldung": ("#meldung", True)})

            # 9 - Arbeitsblatt: die leere Ansicht
            io.open(antwort, "w", encoding="utf-8").write(json.dumps({
                "antwort": I["blatt_antwort"], "art": "blatt", "blatt": json.dumps(I["blatt"], ensure_ascii=False)},
                ensure_ascii=False))
            b.js("document.getElementById('m-datei').click()")
            b.ruhe(0.5)
            b.js("document.querySelector('[data-befehl=\"arbeitsblatt\"]').click()")
            b.warte(im_rahmen("!!document.getElementById('b-bl-erzeugen') && "
                              "document.getElementById('b-bl-erzeugen').offsetWidth > 0"), 30)
            bild(b, "blatt-leer", {"erzeugen": ("#b-bl-erzeugen", True)})

            # 10 - der Knopf füllt den Wunsch nur vor - gesendet wird selbst (die Sendezeile zeigt vorher, was mitgeht)
            rahmen("document.getElementById('b-bl-erzeugen').click()")
            b.ruhe(1)
            bild(b, "blatt-wunsch", {"eingabe": ("#chateingabe", True), "senden": ("#b-chat", True)})
            rahmen("document.getElementById('b-chat').click()")
            b.warte(im_rahmen("!!document.querySelector('.karte-blatt .knoepfe .speichern') && "
                              "!document.querySelector('.karte-blatt .knoepfe .speichern').disabled"), 120)
            rahmen("Array.prototype.forEach.call(document.querySelectorAll('.kifuss'),"
                   "function (e) { e.style.visibility = 'hidden'; })")
            D.band(b, 300)
            rahmen("document.querySelector('.karte-blatt .knoepfe .speichern').scrollIntoView({block: 'end'})")
            bild(b, "blatt-karte", {"karte": (".karte-blatt", True), "uebernehmen": (".karte-blatt .knoepfe .speichern", True)})

            # 11 - übernommen: das Blatt, dann die Lösung
            rahmen("document.querySelector('.karte-blatt .knoepfe .speichern').click()")
            b.warte(im_rahmen("!!document.querySelector('#bl-rahmen') && document.getElementById('bl-leer').hidden"), 60)
            rahmen("document.getElementById('b-unten').click()")
            b.ruhe(2.5)
            bild(b, "blatt", {"umschalter": ("#b-bl-blatt", True), "loesung": ("#b-bl-loesung", True),
                              "seite": ("#bl-rahmen", True)})
            rahmen("document.getElementById('b-bl-loesung').click()")
            b.ruhe(2.5)
            bild(b, "loesung", {"loesung": ("#b-bl-loesung", True), "seite": ("#bl-rahmen", True),
                                "veroeffentlichen": ("#b-bl-veroeffentlichen", True)})

            # 12 - das Blatt veröffentlichen
            rahmen("document.getElementById('b-bl-veroeffentlichen').click()")
            b.warte(im_rahmen("/da/.test(document.getElementById('meldung').className)"), 90)
            b.ruhe(0.3)
            bild(b, "blatt-veroeffentlicht", {"meldung": ("#meldung", True)})
            fehler += ["JS: " + str(e)[:200] for e in b.ausnahmen]
    finally:
        dienst.kill()
        dienst.wait(timeout=10)
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(x.ort, ignore_errors=True)
    io.open(os.path.join(ziel, "bilder.js"), "w", encoding="utf-8", newline="\n").write(
        "/* Die Bilder der Anleitung - erzeugt von werkzeug/anleitung_bilder.py, nicht von Hand aendern. */\n"
        "window.ANLEITUNG = " + json.dumps(ergebnis, ensure_ascii=False) + ";\n")
    print("[anleitung] %s  %d KB" % (os.path.relpath(os.path.join(ziel, "bilder.js"), WURZEL),
                                     os.path.getsize(os.path.join(ziel, "bilder.js")) // 1024))
    if x.texte:
        io.open(x.texte, "w", encoding="utf-8").write(json.dumps(texte, ensure_ascii=False, indent=1))
    for f in fehler:
        print("[anleitung] FEHL " + f)
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
