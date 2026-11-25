"""messlauf_bau.py -- Ein ganzer Vortrag, echt gebaut, und was es kostet.

    python werkstatt/test/messlauf_bau.py --wirklich --abo   # ueber Claude Code
    python werkstatt/test/messlauf_bau.py --wirklich         # ueber den API-Schluessel

Ohne --wirklich passiert nichts. Mit: ein Wegwerf-Projekt in %TEMP% mit
einem kurzen Skript (hier geschrieben, keine echten Unterlagen), ein
leerer Vortrag darin, und durch die echte Oberflaeche: Wunsch, Gliederung,
auf fuenf Folien gekuerzt, bauen, uebernehmen. Gemessen wird je Anfrage,
was gelesen wurde (Zeichen, Vorgaenge), die Token und die Dauer - die
Zahlen fuer die Lesegrenze je Bau (CLAUDE.md, Regel 6, Fahrplan 6b).

Kostet: etwa sechs Anfragen an claude-opus-5-5 - mit --abo gegen die
Limits des claude.ai-Abos, sonst ueber das API-Konto des Schluessels.

Das Benutzerprofil von Slidewright (APPDATA) ist ein eigener Wegwerfordner:
Das Projekt landet nicht in der echten Projektliste, eine eingestellte
Lesegrenze gilt nicht. Die Anmeldung von Claude Code liegt im
Benutzerordner und bleibt, wie sie ist. Das Projekt bleibt zum Ansehen
liegen; der Pfad steht am Ende.
"""

import glob
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))
sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
from cdp import Browser                                      # noqa: E402

SKRIPT = """# Kapitel 3 - Pipelining

## Warum Pipelining

Ein einfacher Prozessor arbeitet einen Befehl nach dem anderen ab: holen,
dekodieren, ausfuehren, auf den Speicher zugreifen, zurueckschreiben. Erst
wenn der letzte Schritt fertig ist, beginnt der naechste Befehl. Die
meisten Teile des Prozessors stehen dabei die meiste Zeit still.

Pipelining teilt die Arbeit in Stufen und laesst mehrere Befehle
gleichzeitig durchlaufen - jeder in einer anderen Stufe, wie an einem
Fliessband. Ein einzelner Befehl wird dadurch nicht schneller fertig,
aber pro Takt wird (im besten Fall) ein Befehl fertig.

## Die fuenf Stufen

1. **IF** (Instruction Fetch): den Befehl aus dem Speicher holen.
2. **ID** (Instruction Decode): den Befehl dekodieren, Register lesen.
3. **EX** (Execute): rechnen, Adressen berechnen.
4. **MEM** (Memory Access): auf den Datenspeicher zugreifen.
5. **WB** (Write Back): das Ergebnis ins Register zurueckschreiben.

Zwischen den Stufen liegen Pipeline-Register, die das Zwischenergebnis
einen Takt lang festhalten.

## Hazards

Nicht jeder Befehl kann sofort starten. Drei Arten von Konflikten:

- **Strukturkonflikt**: Zwei Stufen brauchen gleichzeitig dieselbe
  Hardware, etwa einen gemeinsamen Speicher fuer Befehle und Daten.
- **Datenkonflikt**: Ein Befehl braucht ein Ergebnis, das der Befehl
  davor noch nicht zurueckgeschrieben hat.

      ADD R1, R2, R3
      SUB R4, R1, R5    ; braucht R1 - steht erst nach WB von ADD fest

- **Steuerkonflikt**: Nach einem Sprung ist nicht klar, welcher Befehl
  als naechster geholt werden soll.

## Gegenmittel

- **Forwarding**: Das Ergebnis aus EX oder MEM wird direkt an die
  naechste Rechnung weitergereicht, ohne auf WB zu warten.
- **Stall**: Die Pipeline wartet einen oder mehrere Takte (eine "Blase").
- **Sprungvorhersage**: Der Prozessor raet, wohin der Sprung geht, und
  verwirft die Arbeit, wenn er falsch geraten hat.

## Rechnen mit Takten

Ohne Pipeline braucht ein Befehl fuenf Takte, n Befehle also 5 * n
Takte. Mit fuenfstufiger Pipeline und ohne Konflikte braucht der erste
Befehl fuenf Takte, jeder weitere einen: 5 + (n - 1) Takte. Fuer
n = 100 sind das 104 statt 500 Takte.
"""

UEBUNG = """# Uebung 4

1. Wie viele Takte brauchen 20 Befehle mit fuenfstufiger Pipeline ohne Konflikte?
2. Zeichne die Pipeline fuer ADD R1,R2,R3 / SUB R4,R1,R5 mit und ohne Forwarding.
"""


def main():
    if "--wirklich" not in sys.argv:
        print(__doc__)
        print("Nichts gesendet. Mit --wirklich laeuft der Messlauf und zaehlt gegen Abo bzw. Konto.")
        return 0
    abo = "--abo" in sys.argv
    import ablage as A

    tmp = tempfile.mkdtemp(prefix="slidewright-messlauf-")
    projekt = os.path.join(tmp, "Rechnerarchitektur")
    os.makedirs(os.path.join(projekt, "skript"))
    os.makedirs(os.path.join(projekt, "uebungen"))
    io.open(os.path.join(projekt, "skript", "pipelining.md"), "w", encoding="utf-8").write(SKRIPT)
    io.open(os.path.join(projekt, "uebungen", "uebung4.md"), "w", encoding="utf-8").write(UEBUNG)
    A.projekt_setzen(projekt)
    vortrag = A.neuer_vortrag("vortraege/Pipelining", WURZEL)
    profil = os.path.join(tmp, "profil")
    os.makedirs(profil)
    umgebung = dict(os.environ, PYTHONIOENCODING="utf-8", APPDATA=profil)
    dienst = subprocess.Popen(
        [sys.executable, "-u", os.path.join(WURZEL, "host", "lokal", "werkstatt.py"),
         projekt, "--kein-fenster"] + (["--abo"] if abo else []),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
        text=True, encoding="utf-8", errors="replace", env=umgebung)
    adresse = None
    for _ in range(40):
        m = re.search(r"(http://127\.0\.0\.1:\d+/\S+)", dienst.stdout.readline() or "")
        if m:
            adresse = m.group(1)
            break
    if not adresse:
        dienst.kill()
        print("[mess] Der Dienst hat keine Adresse genannt.")
        return 1

    knopf = ("Array.prototype.filter.call(document.querySelectorAll('.karte-bau button'), function (x) {"
             " return %s.test(x.textContent); })[0]")
    t_start = time.time()
    try:
        with Browser() as b:
            b.oeffnen(adresse)
            b.warte("document.querySelectorAll('#folienliste li').length > 0", 30)
            b.js("document.querySelector('.reiter[data-seite=chat]').click()")
            b.warte("/claude-opus/.test(document.getElementById('sendezeile').textContent)", 60)
            wunsch = ("Ein Vortrag zu skript/pipelining.md für eine dritte Klasse HTL, 15 Minuten, "
                      "mit einer Folie zur Übung aus uebungen/.")
            b.js("var e=document.getElementById('chateingabe'); e.value=%s;"
                 "document.getElementById('b-bau').click()" % json.dumps(wunsch))
            print("[mess] Gliederung …")
            b.warte("document.querySelectorAll('.karte-bau .gliederung li').length > 0 || "
                    "/^Keine Gliederung|Das Gehäuse/.test(document.querySelector('.karte-bau .text').textContent)", 900)
            n = b.js("document.querySelectorAll('.karte-bau .gliederung li').length")
            print("[mess] Gliederung: %d Folien nach %.0f s" % (n, time.time() - t_start))
            print("       " + b.js("document.querySelector('.karte-bau .text').textContent"))
            if not n:
                return 1
            for z in b.js("Array.prototype.map.call(document.querySelectorAll('.karte-bau .gliederung li'),"
                          "function (l) { return l.querySelector('.gtitel').value + ' | ' +"
                          " l.querySelector('.gquellen').textContent; })"):
                print("         " + z)
            while b.js("document.querySelectorAll('.karte-bau .gliederung li').length") > 5:
                b.js("var l=document.querySelectorAll('.karte-bau .gliederung li');"
                     "l[l.length-2].querySelector('.gtasten button:last-child').click()")
                b.ruhe(0.2)
            print("[mess] auf 5 Folien gekuerzt (die vorletzten gestrichen, Schluss bleibt); bauen …")
            t_bau = time.time()
            b.js(knopf % "/^Folien bauen/" + ".click()")
            b.warte("!document.querySelector('.karte-bau .bau-laeuft, .karte-bau .bau-offen') && "
                    "Array.prototype.some.call(document.querySelectorAll('.karte-bau button'), function (x) {"
                    " return /^Alle übernehmen/.test(x.textContent); })", 3600)
            print("[mess] gebaut nach %.0f s" % (time.time() - t_bau))
            stand = json.load(io.open(sorted(glob.glob(os.path.join(vortrag, ".slidewright", "bau", "*.json")),
                                             key=os.path.getmtime)[-1], encoding="utf-8"))
            bild = os.path.join(tmp, "bau-karte.png")
            b.js("document.querySelector('.karte-bau').scrollIntoView()")
            b.bild(bild)
            if not b.js(knopf % "/^Alle übernehmen/" + ".disabled"):
                b.js(knopf % "/^Alle übernehmen/" + ".click()")
                b.warte("document.querySelector('.karte-bau .wer').textContent.indexOf('übernommen') > 0 || "
                        "/läuft nicht/.test(document.querySelector('.karte-bau .text').textContent)", 300)
            print("[mess] " + b.js("document.querySelector('.karte-bau .text').textContent"))
    finally:
        dienst.kill()
        dienst.wait()

    def zeile(name, gelesen, nutzung, ms, status=""):
        z = sum(e.get("zeichen") or 0 for e in gelesen if e.get("art") != "abgelehnt")
        v = sum(1 for e in gelesen if e.get("art") in ("lesen", "liste", "suchen"))
        nu = nutzung or {}
        print("  %-34s %8d %4d %8d %6d %8d %4d %6.0f  %s" % (
            name[:34], z, v, nu.get("ein", 0), nu.get("aus", 0), nu.get("cache_gelesen", 0),
            nu.get("anfragen", 0), (ms or 0) / 1000, status))
        return z, nu

    print("")
    print("  %-34s %8s %4s %8s %6s %8s %4s %6s" % ("Anfrage", "Zeichen", "Lese", "Tok ein", "aus",
                                                  "Cache", "Anf", "s"))
    g = stand.get("gliederung") or {}
    summe_z, summe_ein, summe_aus, summe_anf = 0, 0, 0, 0
    z, nu = zeile("Gliederung", g.get("gelesen") or [], g.get("nutzung"), g.get("ms"))
    summe_z += z
    summe_ein += nu.get("ein", 0)
    summe_aus += nu.get("aus", 0)
    summe_anf += nu.get("anfragen", 0)
    for i, f in enumerate(stand["folien"]):
        z, nu = zeile("Folie %d: %s" % (i + 1, f["titel"]), f.get("gelesen") or [], f.get("nutzung"),
                      f.get("ms"), f.get("status", ""))
        summe_z += z
        summe_ein += nu.get("ein", 0)
        summe_aus += nu.get("aus", 0)
        summe_anf += nu.get("anfragen", 0)
    print("  %-34s %8d %4s %8d %6d %8s %4d %6.0f" % ("zusammen", summe_z, "", summe_ein, summe_aus, "",
                                                    summe_anf, time.time() - t_start))
    print("")
    print("[mess] Skript: %d Zeichen, Uebung: %d Zeichen" % (len(SKRIPT), len(UEBUNG)))
    print("[mess] Projekt zum Ansehen: " + projekt)
    print("[mess] Bild der Karte: " + bild)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
