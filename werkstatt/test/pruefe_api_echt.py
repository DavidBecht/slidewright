"""pruefe_api_echt.py -- Die KI-Schleife gegen die echte API. KOSTET GELD.

    python werkstatt/test/pruefe_api_echt.py --wirklich
    python werkstatt/test/pruefe_api_echt.py --wirklich --abo   # ueber Claude Code
    python werkstatt/test/pruefe_api_echt.py --wirklich --codex # ueber Codex (ChatGPT-Abo)
    python werkstatt/test/pruefe_api_echt.py --wirklich --agy   # ueber die Antigravity CLI (Google-Konto)

Ohne --wirklich passiert nichts. Mit: zwei Anfragen an claude-opus-5-5 ueber
die echte Oberflaeche, auf einer Wegwerfkopie der Vorlage, mit dem Schluessel,
den die Werkstatt benutzt (ANTHROPIC_API_KEY oder der in der Oberflaeche
eingetragene). Abgerechnet wird ueber das API-Konto dieses Schluessels.

Geprueft wird, was die anderen Pruefungen mit einem nachgebauten SDK nicht
koennen: dass das echte Modell in der verabredeten Form antwortet, dass sein
Vorschlag die Pruefungen besteht und laeuft, und dass eine Rueckfrage
("noch kuerzer") ueber <bisher> ihren Bezug findet.

Mit --abo laeuft dasselbe ueber Claude Code und das eigene claude.ai-Abo
(werkstatt.py --abo, host/lokal/ki_abo.py) - zaehlt gegen die Limits des
Abos statt gegen API-Guthaben. Mit --codex ebenso ueber Codex und das
ChatGPT-Abo (host/lokal/ki_codex.py), mit --agy ueber die Antigravity CLI und
das Google-Konto (host/lokal/ki_agy.py) - zaehlt gegen den Wochenrahmen.

Rueckgabewert: 0 bestanden, 1 Befund, 2 nicht pruefbar (kein Schluessel,
kein Guthaben, kein Netz) - das letzte ist kein Fehler der Werkstatt.
"""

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
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))
sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
from cdp import Browser                                       # noqa: E402

fehler = 0


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s  -> %s" % (name, str(zusatz)[:400]))


def main():
    if "--wirklich" not in sys.argv:
        print(__doc__)
        print("Nichts gesendet. Mit --wirklich laeuft der Test und kostet Geld.")
        return 0

    abo = "--abo" in sys.argv
    codex = "--codex" in sys.argv
    agy = "--agy" in sys.argv
    import ki
    import ki_abo
    import ki_codex
    import ki_agy
    stand = ki_abo.stand() if abo else ki_codex.stand() if codex else ki_agy.stand() if agy else ki.stand()
    codex = codex or agy                  # ab hier gleich behandelt: ein CLI-Weg mit Anmeldung
    if (abo or codex) and not stand["paket"]:
        print("[api] " + stand["hinweis"])
        return 2
    if not stand["paket"]:
        print("[api] Das Paket anthropic fehlt: pip install anthropic")
        return 2
    if (abo or codex) and not stand["schluessel"]:
        print("[api] " + str(stand["hinweis"]))
        return 2
    if not stand["schluessel"]:
        print("[api] Kein Schluessel - in der Werkstatt eintragen oder ANTHROPIC_API_KEY setzen.")
        return 2

    ordner = tempfile.mkdtemp(prefix="slidewright-api-")
    shutil.copytree(os.path.join(WURZEL, "kern"), os.path.join(ordner, "kern"))
    vortrag = os.path.join(ordner, "probe")
    shutil.copytree(os.path.join(WURZEL, "vorlage"), vortrag,
                    ignore=shutil.ignore_patterns(".slidewright", "werkstatt.json"))
    quelle = os.path.join(vortrag, "folien.js")
    umgebung = dict(os.environ, PYTHONIOENCODING="utf-8")
    dienst = subprocess.Popen(
        [sys.executable, "-u", os.path.join(WURZEL, "host", "lokal", "werkstatt.py"),
         vortrag, "--kein-fenster"] + (["--abo"] if abo else ["--agy"] if agy else ["--codex"] if codex else []),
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
        print("[api] Der Dienst hat keine Adresse genannt.")
        return 1

    ergebnis = 0
    try:
        with Browser() as b:
            b.oeffnen(adresse)
            b.warte("document.querySelectorAll('#folienliste li').length > 0", 20)
            b.warte_rahmen("document.querySelector('.folie.aktiv')", 20)
            b.ruhe(1)
            for _ in range(20):
                b.js("document.querySelectorAll('#folienliste li')[1].click()")
                try:
                    b.warte_rahmen("document.querySelector('.folie.aktiv').getAttribute('data-nr')==='2'", 1.5)
                    break
                except TimeoutError:
                    pass
            b.ruhe(0.5)
            b.js("document.querySelector('.reiter[data-seite=chat]').click()")
            b.warte("/claude-opus|Codex|Antigravity/.test(document.getElementById('sendezeile').textContent)", 30)

            def frage(text, nr):
                b.js("var f=document.getElementById('chateingabe'); f.value=%s;"
                     "f.dispatchEvent(new Event('input'))" % json.dumps(text))
                b.ruhe(0.5)
                print("     Sendezeile: " + b.js("document.getElementById('sendezeile').textContent"))
                t0 = time.time()
                b.js("document.getElementById('b-chat').click()")
                # Eine Antwort mit Denken kann dauern
                b.warte("document.querySelectorAll('.karte-ki').length > %d || "
                        "document.querySelector('#chatverlauf .nachricht.fehler')" % nr, 300)
                print("     Antwort nach %.0f s" % (time.time() - t0))
                f = b.js("(function(){var e=document.querySelector('#chatverlauf .nachricht.fehler');"
                         "return e ? e.textContent : '';})()")
                if f:
                    return None, f
                k = "document.querySelectorAll('.karte-ki')[%d]" % nr
                try:
                    b.warte("!%s.querySelector('.befund') || /befund (gut|warn|schlecht)/.test("
                            "%s.querySelector('.befund').className)" % (k, k), 60)
                except TimeoutError:
                    pass
                return k, None

            print("== Erste Frage")
            vorher = io.open(quelle, encoding="utf-8").read()
            k, f = frage("Kürze die Einleitung dieser Folie auf höchstens sechs Wörter.", 0)
            if f:
                print("[api] " + f)
                nicht_pruefbar = re.search(r"credit|Guthaben|Schluessel|Verbindung|online|gestoert|angemeldet|Nutzungslimit", f, re.I)
                return 2 if nicht_pruefbar else 1
            satz = b.js(k + ".querySelector('.text') ? " + k + ".querySelector('.text').textContent : ''")
            befund = b.js(k + ".querySelector('.befund') ? " + k + ".querySelector('.befund').textContent : ''")
            print("     Modell: " + satz)
            print("     Befund: " + befund)
            print("     Nutzung: " + b.js(k + ".querySelector('.kifuss').textContent"))
            pruefe("das Modell macht einen Vorschlag", b.js(k + ".querySelector('.kidiff') !== null"),
                   befund or satz)
            pruefe("der Vorschlag besteht die Pruefung und laeuft",
                   "ohne Fehler" in befund or "Probelauf:" in befund, befund)
            pruefe("ein Bild der Folie", b.js(k + ".querySelector('.probebild img') !== null"))
            diff = b.js("Array.prototype.map.call(" + k + ".querySelectorAll('.kidiff .dazu, .kidiff .weg'),"
                        "function(z){return z.textContent}).join('\\n')")
            print("     Diff:\n       " + diff.replace("\n", "\n       "))
            pruefe("der Diff betrifft die Einleitung", "lead:" in diff, diff)
            pruefe("vor dem Klick ist nichts geschrieben", io.open(quelle, encoding="utf-8").read() == vorher)
            if b.js(k + ".querySelector('.knoepfe .speichern') && !" + k + ".querySelector('.knoepfe .speichern').disabled"):
                b.js(k + ".querySelector('.knoepfe .speichern').click()")
                b.ruhe(2.5)
                nachher = io.open(quelle, encoding="utf-8").read()
                pruefe("Uebernehmen schreibt", nachher != vorher)
                m = re.search(r"lead: '([^']*)'", nachher[nachher.find("Karten, die nacheinander"):])
                lead = m.group(1) if m else ""
                print("     neue Einleitung: " + lead)
                pruefe("hoechstens sechs Woerter", 0 < len(lead.split()) <= 6, lead)

            print("== Rueckfrage, nur ueber <bisher> verstaendlich")
            k2, f = frage("Noch kürzer, bitte.", 1)
            if f:
                print("[api] " + f)
                return 1
            befund = b.js(k2 + ".querySelector('.befund') ? " + k2 + ".querySelector('.befund').textContent : ''")
            print("     Modell: " + b.js(k2 + ".querySelector('.text') ? " + k2 + ".querySelector('.text').textContent : ''"))
            print("     Befund: " + befund)
            print("     Nutzung: " + b.js(k2 + ".querySelector('.kifuss').textContent"))
            diff2 = b.js("Array.prototype.map.call(" + k2 + ".querySelectorAll('.kidiff .dazu'),"
                         "function(z){return z.textContent}).join('\\n')")
            print("     Diff (dazu): " + diff2)
            pruefe("die Rueckfrage zielt wieder auf die Einleitung", "lead:" in diff2, diff2)
            pruefe("keine Ausnahme in der Werkstatt", not b.ausnahmen, b.ausnahmen)
            gespeichert = json.load(io.open(os.path.join(vortrag, ".slidewright", "chat.json"), encoding="utf-8"))
            pruefe("beide Runden stehen im Chatverlauf", len(gespeichert.get("chat", [])) == 2,
                   gespeichert.get("chat"))

            print("== Eine neue Folie dahinter (6c: art einfuegen)")
            k3, f = frage("Füge direkt nach dieser Folie eine neue Folie ein, die nur den Titel "
                          "„Zwischenfrage“ und einen einzeiligen lead trägt.", 2)
            if f:
                print("[api] " + f)
                return 1
            kopf3 = b.js(k3 + ".querySelector('.wer').textContent")
            print("     Karte: " + kopf3)
            print("     Modell: " + b.js(k3 + ".querySelector('.text') ? " + k3 + ".querySelector('.text').textContent : ''"))
            print("     Befund: " + b.js(k3 + ".querySelector('.befund') ? " + k3 + ".querySelector('.befund').textContent : ''"))
            pruefe("das Modell waehlt einfuegen", kopf3 == "Neue Folie nach Folie 2", kopf3)
            vorher3 = io.open(quelle, encoding="utf-8").read().count("folien.push(")
            ja3 = k3 + ".querySelector('.knoepfe .speichern')"
            b.warte("!" + ja3 + " || !" + ja3 + ".disabled", 60)
            if b.js("!!" + ja3 + " && !" + ja3 + ".disabled"):
                b.js(ja3 + ".click()")
                b.warte("document.querySelectorAll('#folienliste li').length === %d" % (vorher3 + 1), 20)
                neu3 = io.open(quelle, encoding="utf-8").read()
                pruefe("uebernommen: eine Folie mehr, mit dem Titel",
                       neu3.count("folien.push(") == vorher3 + 1 and "Zwischenfrage" in neu3)
            else:
                pruefe("der Vorschlag laesst sich uebernehmen", False, "Knopf gesperrt")
    finally:
        dienst.kill()
        shutil.rmtree(ordner, ignore_errors=True)

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return ergebnis or (1 if fehler else 0)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
