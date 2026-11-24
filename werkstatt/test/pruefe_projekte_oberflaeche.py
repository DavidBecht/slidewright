"""pruefe_projekte_oberflaeche.py -- Projekte durch die echte Oberflaeche.

    python werkstatt/test/pruefe_projekte_oberflaeche.py

Startet die Werkstatt ohne Projekt, mit eigenem Benutzerprofil und eigenem
Benutzerordner in einem Wegwerfordner. Der Ordnerdialog des Betriebssystems
wird durch eine Datei ersetzt (SW_PRUEF_WAEHLER): Was darin steht, ist die
Auswahl.

Geprueft: Startseite, neues Projekt aus der Vorlage (mit kern/ darin, laeuft
per Doppelklick), Wechsel ueber die Liste, alte Kennung bekommt 409, neue
Vorschau je Projekt, Rueckfrage bei einem Sammelordner, Ablehnungen,
Abbrechen, Vergessen, ungespeicherte Aenderungen halten den Wechsel auf.
Rueckgabewert 0, wenn alles besteht.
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
import urllib.error
import urllib.parse
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))
from cdp import Browser                                       # noqa: E402

fehler = 0


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s  -> %s" % (name, str(zusatz)[:300]))


def starten(tmp, waehler):
    umgebung = dict(os.environ, PYTHONIOENCODING="utf-8",
                    APPDATA=os.path.join(tmp, "profil"), XDG_CONFIG_HOME=os.path.join(tmp, "profil"),
                    USERPROFILE=os.path.join(tmp, "heim"), SW_PRUEF_WAEHLER=waehler)
    for n in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer"):
        umgebung.pop(n, None)
    p = subprocess.Popen([sys.executable, "-u", os.path.join(WURZEL, "host", "lokal", "werkstatt.py"),
                          "--kein-fenster", "--pruefmodus"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace", env=umgebung)
    for _ in range(40):
        m = re.search(r"(http://127\.0\.0\.1:\d+/werkstatt/ui/index\.html\S*)", p.stdout.readline() or "")
        if m:
            return p, m.group(1)
    p.kill()
    sys.exit("[pruefe] Der Dienst hat keine Adresse genannt.")


def code(url):
    try:
        with urllib.request.urlopen(url, timeout=10) as a:
            return a.status
    except urllib.error.HTTPError as e:
        return e.code


def main():
    tmp = tempfile.mkdtemp(prefix="slidewright-pjo-")
    heim = os.path.join(tmp, "heim")
    arbeit = os.path.join(tmp, "arbeit")
    os.makedirs(arbeit)
    os.makedirs(os.path.join(heim, "Desktop"))
    waehler = os.path.join(tmp, "auswahl.txt")
    io.open(waehler, "w").write("")

    def waehle(pfad):
        io.open(waehler, "w", encoding="utf-8").write(pfad or "")

    dienst, adresse = starten(tmp, waehler)
    basis = adresse.split("/werkstatt/")[0]
    token = urllib.parse.parse_qs(urllib.parse.urlparse(adresse).query)["t"][0]
    try:
        with Browser() as b:
            def laden(url):
                b.oeffnen(url)
                b.warte("document.readyState === 'complete' && window.HOST", 20)
                b.ruhe(0.6)

            def kennung():
                return urllib.parse.parse_qs(urllib.parse.urlparse(b.js("location.href")).query).get(
                    "vortrag", [""])[0]

            def warte_projekt(name):
                b.warte("document.getElementById('projektname').textContent === %s" % json.dumps(name), 20)
                b.warte("document.querySelectorAll('#folienliste li').length > 0", 20)

            print("== Ohne Projekt: die Startseite")
            laden(adresse)
            pruefe("die Startseite steht da", b.js("!document.getElementById('startseite').hidden && "
                                                    "document.body.classList.contains('ohneprojekt')"))
            pruefe("keine Buehne, kein Band unten",
                   b.js("document.getElementById('raum').offsetHeight === 0 && "
                        "document.getElementById('unten').offsetHeight === 0"))
            pruefe("kein Veroeffentlichen, kein Element waehlen",
                   b.js("document.getElementById('b-export').offsetHeight === 0 && "
                        "document.getElementById('b-wahl').offsetHeight === 0"))
            pruefe("noch keine Projekte: ein Satz dazu", b.js("!document.getElementById('startleer').hidden"))
            pruefe("ohne Projekt: folien.js gibt 409",
                   code(basis + "/api/folien?t=%s&vortrag=" % token) == 409)
            pruefe("keine Ausnahme auf der Startseite", not b.ausnahmen, b.ausnahmen)

            def warte_ohne_vortrag(name):
                b.warte("document.getElementById('startprojektname').textContent === %s" % json.dumps(name), 20)

            def vortrag_anlegen(knopf, name, ort=None):
                b.js("document.getElementById('%s').click()" % knopf)
                b.warte("!document.getElementById('vortragfeld').hidden", 5)
                b.js("var f=document.getElementById('vortragneuname'); f.value=%s;"
                     "f.dispatchEvent(new Event('input'))" % json.dumps(name))
                if ort is not None:
                    b.js("var o=document.getElementById('vortragneuort'); o.value=%s;"
                         "o.dispatchEvent(new Event('input'))" % json.dumps(ort))
                vorschlag = b.js("document.getElementById('vortragneuort').value")
                b.js("document.getElementById('b-vortrag-anlegen').click()")
                return vorschlag

            print("== Neues Projekt: ein leerer Ordner fuer Unterlagen (6a)")
            waehle(arbeit)
            b.js("document.getElementById('b-start-neu').click()")
            pruefe("das Blatt fragt nach dem Namen", b.js("!document.getElementById('neufeld').hidden"))
            b.js("var f=document.getElementById('neuname'); f.value='Rechnerarchitektur';"
                 "document.getElementById('b-neu-anlegen').click()")
            warte_ohne_vortrag("Rechnerarchitektur")
            projekt = os.path.join(arbeit, "Rechnerarchitektur")
            pruefe("der Ordner ist entstanden, leer", os.listdir(projekt) == [], os.listdir(projekt))
            pruefe("ohne Vortrag: die Startseite mit dem Projekt",
                   b.js("!document.getElementById('startprojekt').hidden && "
                        "document.body.classList.contains('ohneprojekt')"))
            pruefe("... und ein Satz, dass es noch keinen gibt",
                   "noch keinen" in b.js("document.getElementById('startprojekthinweis').textContent"))
            os.makedirs(os.path.join(projekt, "skript"))
            io.open(os.path.join(projekt, "skript", "kapitel3.md"), "w", encoding="utf-8").write("# Pipelining\n")

            print("== Neuer Vortrag im Projekt")
            vorschlag = vortrag_anlegen("b-start-vortrag", "Pipelining")
            pruefe("der Ort wird vorgeschlagen: vortraege/<Name>", vorschlag == "vortraege/Pipelining", vorschlag)
            warte_projekt("Rechnerarchitektur")
            erster = os.path.join(projekt, "vortraege", "Pipelining")
            pruefe("der Vortrag ist entstanden, mit kern/, auch vortraege/ dazu",
                   os.path.isfile(os.path.join(erster, "kern", "vortrag.js")))
            pruefe("die Unterlagen sind unberuehrt",
                   os.listdir(os.path.join(projekt, "skript")) == ["kapitel3.md"])
            b.warte_rahmen("document.querySelector('.folie.aktiv')", 20)
            pruefe("die Vorschau laeuft (mit kern/ aus dem Vortrag)", True)
            k1 = kennung()
            v1 = b.js("document.getElementById('vorschau').src")
            pruefe("die Kopfleiste nennt den Vortrag", b.js("document.getElementById('vortragname').textContent")
                   == "Pipelining")
            pruefe("links: das Projekt und seine Vortraege, der offene markiert",
                   b.js("document.getElementById('projektname').textContent") == "Rechnerarchitektur" and
                   b.js("Array.prototype.map.call(document.querySelectorAll('#vortragliste .pname'),"
                        "function (n) { return n.textContent; }).join()") == "Pipelining" and
                   b.js("document.querySelector('#vortragliste li.hier .projektwahl').disabled"))
            lage = json.loads(urllib.request.urlopen(basis + "/api/lage?t=%s&vortrag=%s" % (token, k1)).read())
            pruefe("lage: Vortrag, Projekt und Ablage getrennt",
                   (lage["name"], lage["projekt"], os.path.normcase(lage["ordner"])) ==
                   ("Pipelining", "Rechnerarchitektur", os.path.normcase(os.path.realpath(erster))), lage)
            vb = v1.split("/projekt/")[0]
            pruefe("die Vorschau liefert nur die Ablage, nie die Unterlagen",
                   code(vb + "/projekt/../../skript/kapitel3.md") == 404 and
                   code(vb + "/projekt/%2e%2e/%2e%2e/skript/kapitel3.md") == 404)

            print("== Der neue Vortrag laeuft per Doppelklick, fuer sich")
            with Browser(zusatz=["--proxy-server=http://127.0.0.1:9", "--allow-file-access-from-files"]) as d:
                d.netz_mitschreiben()
                start = urllib.parse.urljoin("file:", urllib.request.pathname2url(os.path.join(erster, "index.html")))
                d.oeffnen(start)
                d.warte("document.querySelectorAll('.folie').length > 0", 20)
                d.ruhe(0.8)
                ordner_url = urllib.parse.urljoin("file:", urllib.request.pathname2url(erster)).lower()
                draussen = [u for u in d.anfragen if u.startswith("file:") and not u.lower().startswith(ordner_url)]
                pruefe("es laedt nichts von ausserhalb seines Ordners", not draussen, draussen)
                pruefe("ohne Ausnahme", not d.ausnahmen, d.ausnahmen)

            print("== Ein zweiter Vortrag, dann zurueck ueber die Liste")
            vortrag_anlegen("b-vortrag-neu", "Cache")
            b.warte("document.getElementById('vortragname').textContent === 'Cache'", 20)
            b.warte("document.querySelectorAll('#folienliste li').length > 0", 20)
            k2 = kennung()
            v2 = b.js("document.getElementById('vorschau').src")
            pruefe("neue Kennung", k2 and k2 != k1, (k1, k2))
            pruefe("neue Vorschau auf einem anderen Port",
                   urllib.parse.urlparse(v1).port != urllib.parse.urlparse(v2).port, (v1, v2))
            pruefe("die alte Kennung bekommt 409 - ein alter Tab schreibt nicht hinein",
                   code(basis + "/api/folien?t=%s&vortrag=%s" % (token, k1)) == 409)
            namen = b.js("Array.prototype.map.call(document.querySelectorAll('#vortragliste .pname'),"
                         "function (n) { return n.textContent; })")
            pruefe("die Liste: beide Vortraege", namen == ["Cache", "Pipelining"], namen)
            # Ungespeichertes haelt den Wechsel auf
            b.js("document.getElementById('speicherstand').classList.add('offen')")
            b.js("document.querySelectorAll('#vortragliste .projektwahl')[1].click()")
            b.ruhe(1)
            pruefe("mit ungespeicherten Aenderungen kein Wechsel",
                   kennung() == k2 and "ungespeichert" in b.js("document.getElementById('meldung').textContent"))
            b.js("document.getElementById('speicherstand').classList.remove('offen')")
            b.js("document.querySelectorAll('#vortragliste .projektwahl')[1].click()")
            b.warte("document.getElementById('vortragname').textContent === 'Pipelining'", 20)
            pruefe("ueber die Liste zurueck zum ersten", kennung() not in (k1, k2))
            abgelehnt = []
            for ort in ("vortraege/Pipelining", "skript", "../draussen", "vortraege/Pipelining/innen", "vortraege/NUL"):
                vorher = kennung()
                vortrag_anlegen("b-vortrag-neu", "x", ort)
                b.ruhe(1.2)
                meldung = b.js("document.getElementById('meldung').textContent")
                if kennung() != vorher or not meldung:
                    abgelehnt.append((ort, meldung))
            pruefe("abgelehnt mit Satz, ohne Wechsel: gibt es schon, Unterlagen, hinaus, in einem Vortrag, NUL",
                   not abgelehnt, abgelehnt)
            pruefe("... und in skript/ ist nichts entstanden",
                   os.listdir(os.path.join(projekt, "skript")) == ["kapitel3.md"])
            pruefe("... und neben dem Projekt auch nicht", not os.path.exists(os.path.join(arbeit, "draussen")))

            print("== Ein zweites Projekt, dann zurueck - mit dem zuletzt offenen Vortrag")
            waehle(arbeit)
            b.js("document.getElementById('b-projekt-neu').click()")
            b.js("var f=document.getElementById('neuname'); f.value='Zweiter';"
                 "document.getElementById('b-neu-anlegen').click()")
            warte_ohne_vortrag("Zweiter")
            pruefe("ohne Vortrag: keine Kennung in der Adresse", kennung() == "")
            b.js("document.getElementById('b-projekt').click()")
            b.ruhe(0.5)
            namen = b.js("Array.prototype.map.call(document.querySelectorAll('#startliste .pname'),"
                         "function (n) { return n.textContent; })")
            pruefe("die Liste: neuestes zuerst", namen[:2] == ["Zweiter", "Rechnerarchitektur"], namen)
            b.js("document.querySelectorAll('#startliste .projektwahl')[1].click()")
            b.warte("document.getElementById('vortragname').textContent === 'Pipelining'", 20)
            pruefe("zurueck: der Vortrag, der zuletzt offen war", True)
            erster_vortrag = erster
            erster = projekt          # fuer die Pruefungen unten: das Projekt

            print("== Ein Sammelordner braucht einen zweiten Klick")
            desktop = os.path.join(heim, "Desktop")
            for d_ in ("index.html", "folien.js", "eigen.css", "bilder.js"):
                shutil.copyfile(os.path.join(erster_vortrag, d_), os.path.join(desktop, d_))
            shutil.copytree(os.path.join(erster_vortrag, "kern"), os.path.join(desktop, "kern"))
            waehle(desktop)
            b.js("document.getElementById('b-projekt').click()")
            b.ruhe(0.3)
            b.js("document.getElementById('b-projekt-oeffnen').click()")
            b.warte("!document.getElementById('rueckfeld').hidden", 10)
            frage = b.js("document.getElementById('rueckfrage').textContent")
            pruefe("die Rueckfrage nennt den Ordner", "Desktop" in frage, frage)
            b.js("document.getElementById('b-rueck-nein').click()")
            b.ruhe(0.5)
            pruefe("Abbrechen: nichts geoeffnet", kennung() and b.js("document.getElementById('projektname').textContent")
                   == "Rechnerarchitektur")
            b.js("document.getElementById('b-projekt').click()")
            b.ruhe(0.3)
            b.js("document.getElementById('b-projekt-oeffnen').click()")
            b.warte("!document.getElementById('rueckfeld').hidden", 10)
            b.js("document.getElementById('b-rueck-ja').click()")
            warte_projekt("Desktop")
            pruefe("bestaetigt: geoeffnet", True)

            print("== Was abgelehnt wird")
            # Mit index.html darin: Abgelehnt wird trotzdem - als Benutzerordner
            io.open(os.path.join(heim, "index.html"), "w").write("<p>x</p>")
            for pfad, erwartet in ((heim, "Benutzerordner"),
                                   (os.path.join(tmp, "gibtsnicht"), "gibt es nicht")):
                waehle(pfad)
                vorher = kennung()
                b.js("document.getElementById('b-projekt').click()")
                b.ruhe(0.3)
                b.js("document.getElementById('b-projekt-oeffnen').click()")
                b.ruhe(1.2)
                meldung = b.js("document.getElementById('meldung').textContent")
                pruefe("%s: ein Satz, kein Wechsel" % os.path.basename(pfad),
                       erwartet in meldung and kennung() == vorher, meldung)
            waehle("")
            vorher = kennung()
            b.js("document.getElementById('b-projekt').click()")
            b.ruhe(0.3)
            b.js("document.getElementById('b-projekt-oeffnen').click()")
            b.ruhe(1)
            pruefe("Dialog abgebrochen: nichts passiert", kennung() == vorher)

            print("== Vergessen")
            b.js("document.getElementById('b-projekt').click()")
            b.ruhe(0.4)
            idx = b.js("Array.prototype.map.call(document.querySelectorAll('#projektliste .pname'),"
                       "function (n) { return n.textContent; }).indexOf('Zweiter')")
            b.js("document.querySelectorAll('#projektliste .vergessen')[%d].click()" % idx)
            b.ruhe(0.8)
            namen = b.js("Array.prototype.map.call(document.querySelectorAll('#projektliste .pname'),"
                         "function (n) { return n.textContent; })")
            pruefe("aus der Liste genommen", "Zweiter" not in namen, namen)
            pruefe("... der Ordner bleibt", os.path.isdir(os.path.join(arbeit, "Zweiter")))
            liste = json.load(io.open(os.path.join(tmp, "profil", "Slidewright", "projekte.json"), encoding="utf-8"))
            pruefe("die Liste liegt im Benutzerprofil", [p["name"] for p in liste["projekte"]][:2] ==
                   ["Desktop", "Rechnerarchitektur"], liste)
            pruefe("... samt dem zuletzt offenen Vortrag",
                   [p.get("aktiv") for p in liste["projekte"] if p["name"] == "Rechnerarchitektur"]
                   == ["vortraege/Pipelining"], liste)
            pruefe("in keinem Projekt liegt eine Vertrauensdatei",
                   not any(os.path.exists(os.path.join(d_, "projekte.json"))
                           for d_ in (erster, erster_vortrag, desktop, os.path.join(arbeit, "Zweiter"))))
            bild = os.path.join(tempfile.gettempdir(), "slidewright-projekte.png")
            b.js("document.getElementById('projektwahl').hidden && document.getElementById('b-projekt').click()")
            b.ruhe(0.6)
            pruefe("die Liste ist fuer das Bild offen", b.js("!document.getElementById('projektwahl').hidden"))
            b.bild(bild)
            print("     Bild: " + bild)
            pruefe("keine Ausnahme in der Werkstatt", not b.ausnahmen, b.ausnahmen)
    finally:
        dienst.kill()
        dienst.wait()
        shutil.rmtree(tmp, ignore_errors=True)

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
