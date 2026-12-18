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


def starten(tmp, waehler, extra=()):
    umgebung = dict(os.environ, PYTHONIOENCODING="utf-8",
                    APPDATA=os.path.join(tmp, "profil"), XDG_CONFIG_HOME=os.path.join(tmp, "profil"),
                    USERPROFILE=os.path.join(tmp, "heim"), SW_PRUEF_WAEHLER=waehler,
                    SW_PRUEF_PAPIERKORB=os.path.join(tmp, "papierkorb"))
    for n in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer"):
        umgebung.pop(n, None)
    p = subprocess.Popen([sys.executable, "-u", os.path.join(WURZEL, "host", "lokal", "werkstatt.py"),
                          "--kein-fenster", "--pruefmodus"] + list(extra), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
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


def doppelklick():
    """Doppelklick auf eine .slidewright (2. Dezember 2026, Scheibe D): Ein
    Ordner, dem noch nicht vertraut wird, fragt auf der Startseite - der Klick
    ist die Zustimmung; ein vertrautes Projekt oeffnet den Vortrag sofort."""
    import json as _j
    sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
    import ablage as A
    print("== Doppelklick auf eine .slidewright")
    tmp = tempfile.mkdtemp(prefix="slidewright-dk-")
    try:
        os.makedirs(os.path.join(tmp, "heim"))
        kurs = os.path.join(tmp, "arbeit", "Kurs")
        os.makedirs(kurs)
        A.projekt_setzen(kurs)
        vortrag = A.neuer_vortrag("vortraege/Doppel", WURZEL, titel="Doppel")
        A.projekt_setzen(None)
        datei = os.path.join(vortrag, "Doppel.slidewright")
        pruefe("der neue Vortrag hat seine .slidewright", os.path.isfile(datei))
        waehler = os.path.join(tmp, "waehler.txt")
        dienst, adresse = starten(tmp, waehler, ["--oeffnen", datei])
        try:
            with Browser() as b:
                b.oeffnen(adresse)
                b.warte("!document.getElementById('oeffnenkarte').hidden", 20)
                knoepfe = b.js("Array.prototype.map.call(document.querySelectorAll('#oeffnenknoepfe button'), "
                               "function (k) { return k.textContent; })")
                pruefe("nicht vertraut: die Startseite fragt - dieser Vortrag, vortraege/, das Projekt, Abbrechen",
                       len(knoepfe) == 4 and knoepfe[0] == "Nur diesem Vortrag vertrauen" and "Kurs" in knoepfe[2],
                       knoepfe)
                profil = os.path.join(tmp, "profil", "Slidewright", "projekte.json")
                pruefe("... und vertraut bis dahin niemandem",
                       not os.path.isfile(profil) or "Kurs" not in io.open(profil, encoding="utf-8").read())
                b.js("document.querySelector('#oeffnenknoepfe [data-wahl=\"2\"]').click()")
                b.warte("document.getElementById('vortragname') && "
                        "document.getElementById('vortragname').textContent === 'Doppel'", 25)
                pruefe("dem Projekt vertraut: der Vortrag ist offen", True)
                gemerkt = _j.loads(io.open(profil, encoding="utf-8").read())
                pruefe("... vertraut ist genau das gewaehlte Projekt",
                       [os.path.basename(x["pfad"]) for x in gemerkt["projekte"]] == ["Kurs"], gemerkt)
        finally:
            dienst.kill()
        # Ein zweiter Doppelklick: das Projekt ist jetzt vertraut - keine Frage mehr
        dienst, adresse = starten(tmp, waehler, ["--oeffnen", datei])
        try:
            with Browser() as b:
                b.oeffnen(adresse)
                b.warte("document.getElementById('vortragname') && "
                        "document.getElementById('vortragname').textContent === 'Doppel'", 25)
                pruefe("vertrautes Projekt: der Vortrag geht ohne Frage auf",
                       b.js("document.getElementById('oeffnenkarte').hidden"))
        finally:
            dienst.kill()
        # Kaputte und zu neue Dateien: eine Meldung, keine weisse Seite
        for name, inhalt in (("fremd", "kein json"),
                             ("zu neu", _j.dumps({"slidewright": "vortrag", "format": 1, "kern": 999}))):
            with io.open(datei, "w", encoding="utf-8") as f:
                f.write(inhalt)
            dienst, adresse = starten(tmp, waehler, ["--oeffnen", datei])
            try:
                with Browser() as b:
                    b.oeffnen(adresse)
                    b.warte("!document.getElementById('oeffnenkarte').hidden", 20)
                    pruefe("%s: eine Meldung statt eines Vortrags" % name,
                           "nicht öffnen" in b.js("document.getElementById('oeffnentitel').textContent")
                           and not b.js("document.querySelectorAll('#oeffnenknoepfe button').length"),
                           b.js("document.getElementById('oeffnentext').textContent"))
            finally:
                dienst.kill()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def agy_erst_im_blatt():
    """Antigravity wird beim Start nicht gefragt, erst im Blatt „Verbindung zum
    Modell“ (18. Dezember 2026: sein Updater oeffnete dabei ein Terminalfenster).
    Die Antworten des Dienstes zu /api/ki und /api/agy sind hier erdacht - ein
    echtes agy auf diesem Rechner wird nie gestartet."""
    print("== Antigravity: gefragt wird erst im Blatt")
    tmp = tempfile.mkdtemp(prefix="slidewright-ag-")
    os.makedirs(os.path.join(tmp, "heim"))
    dienst, adresse = starten(tmp, os.path.join(tmp, "waehler.txt"))
    try:
        with Browser() as b:
            b.ruf("Page.enable")
            b.ruf("Page.addScriptToEvaluateOnNewDocument", source="""(function () {
              var echt = window.fetch, stand = { angemeldet: false, pruefe: true };
              window.__agy = 0; window.__ki = 0;
              function json(o) { return Promise.resolve(new Response(JSON.stringify(o), { headers: { 'Content-Type': 'application/json' } })); }
              window.fetch = function (u, e) {
                var pfad = new URL(String(u && u.url || u), location.href).pathname;
                if (pfad === '/api/ki') { window.__ki++; return json({ weg: 'api', paket: true, schluessel: true, modell: 'm',
                  wege: [{ weg: 'api', name: 'A' }, { weg: 'agy', name: 'G' }], agy: stand }); }
                if (pfad === '/api/agy') { window.__agy++; stand = { angemeldet: true, art: 'Google-Konto', rahmen: 70 }; return json(stand); }
                return echt.apply(this, arguments);
              };
            })();""")
            # In der echten Huelle: Befehle nimmt die Werkstatt nur von ihr
            b.oeffnen(adresse.replace("/index.html", "/huelle.html"))
            w = "document.querySelector('#reiterrahmen iframe').contentWindow"
            b.warte("document.querySelector('#reiterrahmen iframe') && %s.HOST && %s.__ki > 0 && "
                    "%s.document.getElementById('b-agy').textContent === 'Antigravity'" % (w, w, w), 60)
            # Frueher fragte ein Zeitgeber nach 0,5 s von selbst. Dieser hier ist
            # spaeter gestellt und laenger - laeuft er ab, waere jener gelaufen
            b.js("new Promise(function (f) { %s.setTimeout(f, 600); })" % w)
            pruefe("nach dem Start: nicht gefragt, und kein „abgemeldet“ behauptet", b.js(w + ".__agy") == 0, b.js(w + ".__agy"))
            b.js("document.getElementById('ki-stand').click()")
            b.warte("/70 %/.test(" + w + ".document.getElementById('verbindungsliste').textContent)", 10)
            pruefe("das Blatt fragt genau einmal und zeigt den Stand", b.js(w + ".__agy") == 1, b.js(w + ".__agy"))
            pruefe("keine Ausnahme in der Werkstatt", not b.ausnahmen, b.ausnahmen)
    finally:
        dienst.kill()
        dienst.wait()
        shutil.rmtree(tmp, ignore_errors=True)


def eigene_vorlagen():
    """Eigene Gestaltungsvorlagen (Scheibe 3): anlegen, waehlen, aendern - und
    was mit einer kaputten oder fremden geschieht."""
    print("== Eigene Gestaltungsvorlagen (18. Dezember 2026)")
    tmp = tempfile.mkdtemp(prefix="slidewright-ev-")
    heim = os.path.join(tmp, "heim")
    projekt = os.path.join(tmp, "arbeit", "Kurs")
    os.makedirs(heim)
    os.makedirs(projekt)
    ordner = os.path.join(heim, "Slidewright", "Vorlagen")
    waehler = os.path.join(tmp, "waehler.txt")
    io.open(waehler, "w", encoding="utf-8").write(projekt)
    dienst, adresse = starten(tmp, waehler)
    basis = adresse.split("/werkstatt/")[0]
    token = urllib.parse.parse_qs(urllib.parse.urlparse(adresse).query)["t"][0]

    def ruf(daten):
        return json.loads(urllib.request.urlopen(urllib.request.Request(
            basis + "/api/projekt?t=%s&vortrag=" % token, data=json.dumps(daten).encode(),
            headers={"Content-Type": "application/json", "Origin": basis})).read())

    def lesen(*teile):
        return io.open(os.path.join(*teile), encoding="utf-8", newline="").read()
    try:
        with Browser() as b:
            b.oeffnen(adresse)
            b.warte("document.readyState === 'complete' && window.HOST", 60)
            b.js("document.getElementById('b-start-oeffnen').click()")
            b.warte("document.getElementById('startprojektname').textContent === 'Kurs'", 20)
            b.js("document.getElementById('b-start-vortrag').click()")
            b.warte("document.querySelectorAll('#themenwahl input').length === 3", 10)
            pruefe("bis dahin gibt es keinen Ordner fuer Vorlagen", not os.path.exists(os.path.join(heim, "Slidewright")))
            b.js("document.querySelector('#themenwahl input[value=skript]').click();"
                 "document.getElementById('vorlagenfeld').open = true;"
                 "document.getElementById('vorlagenname').value = 'Schule Blau';"
                 "document.getElementById('b-vorlage-neu').click()")
            b.warte("document.getElementById('vortragname') && document.getElementById('vortragname').textContent === 'Schule Blau' && "
                    "document.querySelectorAll('#folienliste li').length === 7", 30)
            v = os.path.join(ordner, "Schule Blau")
            pruefe("angelegt und im Projekt Vorlagen offen, mit sieben Musterfolien",
                   b.js("document.getElementById('projektname').textContent") == "Vorlagen" and
                   b.js("document.querySelectorAll('#folienliste li').length") == 7 and
                   "slidewright:thema 1 skript" in lesen(v, "thema.css"))
            pruefe("... der Chat aendert dort, er baut nicht neu", b.js("document.getElementById('b-chat').textContent") == "Senden")
            # Aendern wie der Chat es schreibt, dazu eine Klasse in eigen.css
            css = lesen(v, "thema.css").replace("--primaer: #1d4d68", "--primaer: #0b5394")
            io.open(os.path.join(v, "thema.css"), "w", encoding="utf-8", newline="").write(css)
            io.open(os.path.join(v, "eigen.css"), "a", encoding="utf-8", newline="").write("\n.schul-raster { gap: 9px; }\n")
            # Daneben: eine kaputte, eine mit nachladendem CSS, ein Ordner ohne Vorlage
            for name, t, e in (("Kaputt", css.replace("--lead:", "--laed:"), ""), ("Laedt", css, ".a { background: \\\\75rl(https://x.example/a.png) }")):
                shutil.copytree(v, os.path.join(ordner, name))
                io.open(os.path.join(ordner, name, "thema.css"), "w", encoding="utf-8", newline="").write(t)
                io.open(os.path.join(ordner, name, "eigen.css"), "w", encoding="utf-8", newline="").write(e)
            os.makedirs(os.path.join(ordner, "Leer"))
            b.js("document.getElementById('b-vortrag-neu').click()")
            b.warte("document.querySelectorAll('#themenwahl input').length === 6", 10)
            karten = b.js("Array.prototype.map.call(document.querySelectorAll('.themakarte'), function (k) {"
                          " return [k.querySelector('b').textContent, k.querySelector('input').disabled, !!k.querySelector('iframe').src]; })")
            pruefe("die Auswahl: die eigene waehlbar, die kaputten gesperrt und ohne Vorschau",
                   karten[3:] == [["Kaputt", True, False], ["Laedt", True, False], ["Schule Blau", False, True]], karten)
            pruefe("... mit Grund", "lead" in b.js("document.querySelectorAll('.themakarte')[3].textContent") and
                   "lädt etwas nach" in b.js("document.querySelectorAll('.themakarte')[4].textContent"))
            b.js("window.__da = 0; window.addEventListener('message', function (e) {"
                 " if (e.data && e.data.sw === 'stand' && e.source === document.querySelectorAll('.themakarte iframe')[5].contentWindow)"
                 " window.__da = e.data.folie; }); document.getElementById('b-thema-weiter').click()")
            b.warte("window.__da === 2", 20)
            pruefe("die Vorschau der eigenen laeuft und blaettert mit", True)
            # ... und zeigt ihre Farben - gefragt im Rahmen selbst (vorher kam das
            # CSS nie an, und sie sah aus wie die mitgelieferte erste)
            farben = []
            for z in b.ruf("Target.getTargets")["targetInfos"]:
                if z.get("type") == "iframe" and "themaschau.html" in z.get("url", ""):
                    s = b.ruf("Target.attachToTarget", targetId=z["targetId"], flatten=True)["sessionId"]
                    farben.append(b.ruf("Runtime.evaluate", _sitzung=s, expression="H.F.primaer",
                                        returnByValue=True)["result"].get("value"))
                    b.ruf("Target.detachFromTarget", sessionId=s)
            pruefe("... in ihren eigenen Farben", sorted(farben) == ["#0b5394", "#1d4d68", "#4b3fd4", "#86cdf5"], farben)
            b.ruhe(0.8)
            b.bild(os.path.join(tempfile.gettempdir(), "slidewright-eigene-vorlagen.png"))
            # Ein Vortrag damit, zurueck im Kurs
            b.js("document.getElementById('b-vortrag-zu').click()")
            ruf({"tun": "oeffnen", "pfad": projekt})
            r = ruf({"tun": "vortrag_neu", "rel": "vortraege/Test", "titel": "Test", "thema": "eigen:Schule Blau"})
            o = os.path.join(projekt, "vortraege", "Test")
            pruefe("ein Vortrag mit der eigenen Vorlage: Kopien von thema.css, eigen.css und Mustern",
                   "adresse" in r and lesen(o, "thema.css") == css and "schul-raster" in lesen(o, "eigen.css") and
                   lesen(o, ".slidewright", "muster.js") == lesen(v, "folien.js"), r)
            pruefe("... und eine Titelfolie, nicht die Muster", "slidewright:leer" in lesen(o, "folien.js"))
            t = json.loads(urllib.request.urlopen(basis + "/api/themen?t=%s&vortrag=" % token).read())
            pruefe("... beim naechsten Mal vorgewaehlt", t["gewaehlt"] == "eigen:Schule Blau", t["gewaehlt"])
            for daten, was in (({"tun": "vortrag_neu", "rel": "x", "thema": "eigen:../Vorlagen/Schule Blau"}, "Pfad als Name"),
                               ({"tun": "vortrag_neu", "rel": "x", "thema": "eigen:Kaputt"}, "kaputte Vorlage"),
                               ({"tun": "vortrag_neu", "rel": "x", "thema": "eigen:Leer"}, "kein Vortrag"),
                               ({"tun": "vorlage_neu", "name": "Schule Blau", "thema": "tafel"}, "gibt es schon"),
                               ({"tun": "vorlage_neu", "name": "../raus", "thema": "tafel"}, "Pfad als neuer Name"),
                               ({"tun": "vorlage_neu", "name": "", "thema": "tafel"}, "ohne Namen"),
                               ({"tun": "vorlage_neu", "name": "Neu", "thema": None}, "ohne Ausgangsvorlage"),
                               ({"tun": "vorlage_oeffnen", "name": "../../arbeit"}, "fremder Ordner")):
                pruefe("abgelehnt: " + was, bool(ruf(daten).get("fehler")))
            pruefe("... und nichts davon angelegt", not os.path.exists(os.path.join(projekt, "x")) and
                   sorted(os.listdir(ordner)) == ["Kaputt", "Laedt", "Leer", "Schule Blau"] and
                   sorted(os.listdir(os.path.dirname(ordner))) == ["Vorlagen"])
            r = ruf({"tun": "vorlage_oeffnen", "name": "Schule Blau"})
            pruefe("aendern oeffnet sie wieder", "adresse" in r, r)
            # Liegt dort etwas, dem nie vertraut wurde: erst fragen (N5)
            ruf({"tun": "oeffnen", "pfad": projekt})
            ruf({"tun": "vergessen", "pfad": os.path.realpath(ordner)})
            r = ruf({"tun": "vorlage_oeffnen", "name": "Schule Blau"})
            pruefe("nicht vertraut: eine Rueckfrage, die sagt, was der Klick bedeutet",
                   "Code der Vorlagen" in r.get("rueckfrage", "") and "adresse" not in r, r)
            pruefe("... bestaetigt: offen", "adresse" in ruf({"tun": "vorlage_oeffnen", "name": "Schule Blau", "bestaetigt": True}))
            pruefe("keine Ausnahme in der Werkstatt", not b.ausnahmen, b.ausnahmen)
    finally:
        dienst.kill()
        dienst.wait()
        shutil.rmtree(tmp, ignore_errors=True)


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
                # 60 s: auf einem GitHub-Laeufer mit drei Chrome zugleich reichten 20 nicht
                b.warte("document.readyState === 'complete' && window.HOST", 60)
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

            def vortrag_anlegen(knopf, name, ort=None, thema=None):
                b.js("document.getElementById('%s').click()" % knopf)
                b.warte("!document.getElementById('vortragfeld').hidden", 5)
                b.js("var f=document.getElementById('vortragneuname'); f.value=%s;"
                     "f.dispatchEvent(new Event('input'))" % json.dumps(name))
                if ort is not None:
                    b.js("var o=document.getElementById('vortragneuort'); o.value=%s;"
                         "o.dispatchEvent(new Event('input'))" % json.dumps(ort))
                b.warte("document.querySelectorAll('#themenwahl input').length === 3", 10)
                if thema:
                    b.js("document.querySelector('#themenwahl input[value=%s]').click()" % thema)
                vorschlag = b.js("document.getElementById('vortragneuort').value")
                b.js("document.getElementById('b-vortrag-anlegen').click()")
                return vorschlag

            print("== Neues Projekt: ein Dialog, Ordner waehlen oder dort anlegen (27. November 2026)")
            pruefe("ein Knopf fuer beides, kein Blatt mehr, das nach einem Namen fragt",
                   b.js("!document.getElementById('b-start-neu') && !document.getElementById('neufeld') && "
                        "/öffnen oder anlegen/.test(document.getElementById('b-start-oeffnen').textContent)"))
            projekt = os.path.join(arbeit, "Rechnerarchitektur")
            os.makedirs(projekt)                 # so legt ihn der Dialog mit „Neuer Ordner“ an
            waehle(projekt)
            b.js("document.getElementById('b-start-oeffnen').click()")
            warte_ohne_vortrag("Rechnerarchitektur")
            pruefe("der neue Ordner ist das Projekt, leer", os.listdir(projekt) == [], os.listdir(projekt))
            pruefe("ohne Vortrag: die Startseite mit dem Projekt",
                   b.js("!document.getElementById('startprojekt').hidden && "
                        "document.body.classList.contains('ohneprojekt')"))
            pruefe("... und ein Satz, dass es noch keinen gibt",
                   "noch keinen" in b.js("document.getElementById('startprojekthinweis').textContent"))
            os.makedirs(os.path.join(projekt, "skript"))
            io.open(os.path.join(projekt, "skript", "kapitel3.md"), "w", encoding="utf-8").write("# Pipelining\n")

            print("== Neuer Vortrag im Projekt")
            # Die Auswahl der Gestaltungsvorlage (18. Dezember 2026)
            b.js("document.getElementById('b-start-vortrag').click()")
            b.warte("document.querySelectorAll('#themenwahl input').length === 3", 10)
            pruefe("drei Vorlagen, die erste gewaehlt, jede ohne Herkunft gerahmt",
                   b.js("document.querySelector('#themenwahl input:checked').value") == "slidewright" and
                   b.js("Array.prototype.every.call(document.querySelectorAll('#themenwahl iframe'),"
                        "function (r) { return r.getAttribute('sandbox') === 'allow-scripts'; })"))
            # Wo jeder Rahmen gerade steht - gefragt, nicht aus der Anzeige geschlossen
            b.js("window.__steht = {}; window.addEventListener('message', function (e) {"
                 " if (!e.data || e.data.sw !== 'stand') return;"
                 " Array.prototype.forEach.call(document.querySelectorAll('#themenwahl iframe'), function (r, i) {"
                 "  if (r.contentWindow === e.source) window.__steht[i] = e.data.folie; }); })")
            alle_auf = lambda n: ("[0, 1, 2].every(function (i) { return window.__steht[i] === %d; })" % n)
            b.js("document.getElementById('b-thema-zurueck').click()")
            pruefe("‹ auf der ersten geht zur letzten Musterfolie",
                   b.js("document.getElementById('themafolie').textContent") == "7 / 7")
            # Geklickt, vielleicht bevor die Rahmen geladen waren: Sie stellen sich
            # trotzdem (vorher stand „2 / 7“ da und Folie 1 im Bild)
            for wohin in (7, 4):
                for _ in range((wohin - 7) % 7):
                    b.js("document.getElementById('b-thema-weiter').click()")
                try:
                    b.warte(alle_auf(wohin), 20)
                    gut = True
                except TimeoutError:
                    gut = False
                pruefe("... alle drei Rahmen zeigen Folie %d" % wohin, gut, b.js("JSON.stringify(window.__steht)"))
            b.ruhe(0.8)
            b.bild(os.path.join(tempfile.gettempdir(), "slidewright-themenwahl.png"))
            b.js("document.getElementById('b-vortrag-zu').click()")
            pruefe("Abbrechen raeumt die Rahmen weg", b.js("document.querySelectorAll('#themenwahl iframe').length") == 0)
            vorschlag = vortrag_anlegen("b-start-vortrag", "Pipelining", thema="tafel")
            pruefe("der Ort wird vorgeschlagen: vortraege/<Name>", vorschlag == "vortraege/Pipelining", vorschlag)
            warte_projekt("Rechnerarchitektur")
            erster = os.path.join(projekt, "vortraege", "Pipelining")
            pruefe("der Vortrag ist entstanden, ohne eigenes kern/, auch vortraege/ dazu",
                   os.path.isfile(os.path.join(erster, "index.html")) and
                   not os.path.lexists(os.path.join(erster, "kern")))
            pruefe("die gewaehlte Vorlage liegt als Kopie im Vortrag, mit den Musterfolien",
                   "slidewright:thema 1 tafel" in io.open(os.path.join(erster, "thema.css"), encoding="utf-8").read() and
                   os.path.isfile(os.path.join(erster, ".slidewright", "muster.js")))
            t = json.loads(urllib.request.urlopen(basis + "/api/themen?t=%s&vortrag=" % token).read())
            pruefe("... und ist beim naechsten Mal vorgewaehlt", t["gewaehlt"] == "tafel", t)
            antwort = json.loads(urllib.request.urlopen(urllib.request.Request(
                basis + "/api/projekt?t=%s&vortrag=" % token,
                data=json.dumps({"tun": "vortrag_neu", "rel": "vortraege/boese", "thema": "../skript"}).encode(),
                headers={"Content-Type": "application/json", "Origin": basis})).read())
            pruefe("ein unbekannter Name: abgelehnt, nichts angelegt",
                   "gibt es nicht" in antwort.get("fehler", "") and
                   not os.path.exists(os.path.join(projekt, "vortraege", "boese")), antwort)
            pruefe("die Unterlagen sind unberuehrt",
                   os.listdir(os.path.join(projekt, "skript")) == ["kapitel3.md"])
            b.warte_rahmen("document.querySelector('.folie.aktiv')", 20)
            pruefe("die Vorschau zeigt die Vorlage", b.js_rahmen("window.H.F.primaer") == "#86cdf5",
                   b.js_rahmen("window.H.F.primaer"))
            pruefe("die Vorschau laeuft (mit dem kern/ der Werkstatt), ohne die Hinweisseite",
                   b.js_rahmen("getComputedStyle(document.getElementById('ohne-slidewright')).display") == "none")
            k1 = kennung()
            v1 = b.js("document.getElementById('vorschau').src")
            # Auf den Zustand warten, nicht auf die Uhr: unter Last (pruefen.py -j 6)
            # stand die Kopfleiste hier noch leer
            try:
                b.warte("document.getElementById('vortragname').textContent === 'Pipelining'", 15)
            except TimeoutError:
                pass
            pruefe("die Kopfleiste nennt den Vortrag", b.js("document.getElementById('vortragname').textContent")
                   == "Pipelining", b.js("document.getElementById('vortragname').textContent"))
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

            print("== Titelfolie, Dateibaum, Quellen (27. November 2026)")
            text1 = io.open(os.path.join(erster, "folien.js"), encoding="utf-8").read()
            pruefe("der neue Vortrag hat eine Titelfolie mit seinem Namen, nicht die Beispiele",
                   "slidewright:leer" in text1 and text1.count("folien.push(") == 1 and "Pipelining" in text1)
            b.warte("document.body.classList.contains('chatoffen')", 10)
            pruefe("leer: unten gleich der Chat, der Knopf heisst „Vortrag bauen“",
                   b.js("document.getElementById('b-chat').textContent") == "Vortrag bauen" and
                   "Was soll dieser Vortrag zeigen" in b.js("document.getElementById('chateingabe').placeholder"))
            b.warte("document.querySelectorAll('#baum .bzeile').length > 0", 10)
            namen = lambda: b.js("Array.prototype.map.call(document.querySelectorAll('#baum .bzeile .btext'),"
                                 "function (n) { return n.textContent; })")
            pruefe("links der Dateibaum statt der Vortragsliste",
                   b.js("document.getElementById('explorer').offsetHeight > 0 && "
                        "document.getElementById('vortraege').offsetHeight === 0"))
            pruefe("... Ordner zuerst, der Weg zum offenen Vortrag aufgeklappt, er markiert",
                   namen()[:4] == ["skript", "vortraege", "Pipelining", "kern"] or
                   namen()[:3] == ["skript", "vortraege", "Pipelining"], namen())
            pruefe("... der offene Vortrag ist markiert",
                   b.js("document.querySelector('#baum .bzeile.hier .btext').textContent") == "Pipelining")
            b.js("document.querySelector('#baum .bzeile[data-rel=\"skript\"] .bname').click()")
            b.warte("document.querySelector('#baum .bzeile[data-rel=\"skript/kapitel3.md\"]')", 10)
            pruefe("ein Klick auf einen Ordner klappt ihn auf", "kapitel3.md" in namen(), namen())
            b.js("document.querySelector('#baum .bzeile[data-rel=\"skript/kapitel3.md\"] .bquelle').click()")
            quelldatei = os.path.join(erster, ".slidewright", "quellen.json")
            b.warte("document.querySelector('#baum .bzeile[data-rel=\"skript/kapitel3.md\"] .bquelle.an')", 10)
            pruefe("◎ markiert eine Quelle: gespeichert beim Vortrag",
                   json.load(io.open(quelldatei, encoding="utf-8")) == ["skript/kapitel3.md"])
            b.js("var f=document.getElementById('chateingabe'); f.value='Pipelining, 20 Minuten';"
                 "f.dispatchEvent(new Event('input'))")
            b.ruhe(0.5)
            # Ohne Weg zum Modell (hier kein Schluessel, kein Abo) nennt die
            # Zeile nur das Hindernis - die Anfrage selbst prueft test.html
            if not b.js("document.getElementById('sendezeile').classList.contains('gesperrt')"):
                pruefe("die Sendezeile nennt die Quelle - und plant den ganzen Vortrag",
                       "Quellen (1)" in b.js("document.getElementById('sendezeile').textContent") and
                       "Rahmen" in b.js("document.getElementById('sendezeile').textContent"),
                       b.js("document.getElementById('sendezeile').textContent"))
            b.js("var f=document.getElementById('chateingabe'); f.value=''; f.dispatchEvent(new Event('input'))")

            print("== Neuer Ordner im Baum (18. Dezember 2026)")
            pruefe("oben im Baum: ein Knopf fuer einen Ordner und einer fuer einen Vortrag, mit eigenen Zeichen",
                   b.js("!!document.getElementById('b-baum-ordner') && document.getElementById('b-baum-ordner').innerHTML !== "
                        "document.getElementById('b-baum-vortrag').innerHTML"))
            b.js("document.querySelector('#baum .bzeile[data-rel=\"skript\"] .bordner').click()")
            b.warte("!document.getElementById('ordnerfeld').hidden", 10)
            pruefe("der Ordner-Knopf an „skript“ schlaegt skript/ vor",
                   b.js("document.getElementById('ordnerneuort').value") == "skript/",
                   b.js("document.getElementById('ordnerneuort').value"))
            b.js("var f = document.getElementById('ordnerneuort'); f.value = 'skript/bilder'; "
                 "document.getElementById('b-ordner-anlegen').click()")
            b.warte("document.querySelector('#baum .bzeile[data-rel=\"skript/bilder\"]')", 10)
            neu_ordner = os.path.join(projekt, "skript", "bilder")
            pruefe("angelegt: ein leerer Ordner, kein Vortrag, und er steht im Baum",
                   os.path.isdir(neu_ordner) and os.listdir(neu_ordner) == [] and
                   not b.js("document.querySelector('#baum .bzeile[data-rel=\"skript/bilder\"]').classList.contains('vortrag')"),
                   os.listdir(neu_ordner) if os.path.isdir(neu_ordner) else None)
            os.rmdir(neu_ordner)
            b.js("document.getElementById('b-baum-neu').click()")
            b.warte("!document.querySelector('#baum .bzeile[data-rel=\"skript/bilder\"]')", 10)

            print("== Loeschen im Baum (12. Dezember 2026)")
            pruefe("keine Dateigroessen im Baum",
                   not b.js("document.querySelectorAll('#baum .bgroesse').length") and
                   not b.js("/\\d\\s?(B|KB|MB)\\b/.test(document.getElementById('baum').textContent)"),
                   b.js("document.getElementById('baum').textContent"))
            os.makedirs(os.path.join(tmp, "papierkorb"), exist_ok=True)
            os.makedirs(os.path.join(projekt, "skript", "alt"))
            for n in ("a.md", "b.md"):
                with io.open(os.path.join(projekt, "skript", "alt", n), "w", encoding="utf-8") as f:
                    f.write("# " + n)
            zeile = lambda rel: "document.querySelector('#baum .bzeile[data-rel=\"%s\"]')" % rel
            b.js("document.getElementById('b-baum-neu').click()")
            b.warte(zeile("skript/alt"), 10)
            b.js(zeile("skript/alt") + ".querySelector('.bname').click()")
            b.warte(zeile("skript/alt/a.md"), 10)
            b.js(zeile("skript/alt/a.md") + ".querySelector('.bquelle').click()")
            b.warte(zeile("skript/alt/a.md") + ".querySelector('.bquelle.an')", 10)
            b.js(zeile("skript/alt/a.md") + ".querySelector('.bname').click()")
            b.warte("document.querySelector('[data-ansicht=\"datei:skript/alt/a.md\"]')", 10)
            b.js(zeile("skript/alt") + ".querySelector('.bweg').click()")
            b.warte("document.querySelector('#baum .bfrage')", 10)
            pruefe("der erste Klick fragt nur, mit Name und Zahl",
                   "skript/alt“ mit 2 Dateien" in b.js("document.querySelector('#baum .bfrage').textContent") and
                   os.path.isdir(os.path.join(projekt, "skript", "alt")),
                   b.js("document.querySelector('#baum .bfrage').textContent"))
            if os.environ.get("SW_BILD"):
                b.bild(os.environ["SW_BILD"])
            b.js("document.querySelectorAll('#baum .bfrage button')[1].click()")
            def loeschen(**d):
                req = urllib.request.Request(basis + "/api/projekt?t=" + token, data=json.dumps(
                    dict(d, tun="loeschen", rel="skript/alt")).encode(), headers={"Content-Type": "application/json"})
                return json.loads(urllib.request.urlopen(req).read())
            marke = loeschen()["marke"]
            with io.open(os.path.join(projekt, "skript", "alt", "neu.md"), "w") as f:
                f.write("inzwischen dazugekommen")
            pruefe("ohne gueltige Marke wird nichts geloescht: erfunden, veraltet, oder nur „bestaetigt“",
                   "geändert" in loeschen(marke="x").get("fehler", "") and
                   "geändert" in loeschen(marke=marke).get("fehler", "") and
                   "marke" in loeschen(bestaetigt=True) and os.path.isdir(os.path.join(projekt, "skript", "alt")))
            os.remove(os.path.join(projekt, "skript", "alt", "neu.md"))
            pruefe("Abbrechen: nichts geschieht", not b.js("document.querySelectorAll('#baum .bfrage').length") and
                   os.path.isdir(os.path.join(projekt, "skript", "alt")))
            b.js(zeile("skript/alt") + ".querySelector('.bweg').click()")
            b.warte("document.querySelector('#baum .bfrage')", 10)
            b.js("document.querySelector('#baum .bfrage button').click()")
            b.warte("!" + zeile("skript/alt"), 10)
            pruefe("der zweite loescht: weg aus dem Projekt, im Papierkorb",
                   not os.path.exists(os.path.join(projekt, "skript", "alt")) and
                   len(os.listdir(os.path.join(tmp, "papierkorb"))) == 1)
            b.warte("!document.querySelector('[data-ansicht=\"datei:skript/alt/a.md\"]')", 10)
            for _ in range(40):
                if json.load(io.open(quelldatei, encoding="utf-8")) == ["skript/kapitel3.md"]:
                    break
                b.ruhe(0.1)
            pruefe("... der Reiter der Datei ist zu, die Quelle heraus, die andere bleibt",
                   json.load(io.open(quelldatei, encoding="utf-8")) == ["skript/kapitel3.md"])
            b.js(zeile("vortraege/Pipelining") + ".querySelector('.bweg').click()")
            b.warte("/Reiter schließen/.test(document.body.textContent)", 10)
            pruefe("der offene Vortrag bleibt, mit Satz", os.path.isfile(os.path.join(erster, "folien.js")) and
                   not b.js("document.querySelectorAll('#baum .bfrage').length"))

            def quellen_setzen(liste):
                req = urllib.request.Request(basis + "/api/quellen?t=%s&vortrag=%s" % (token, kennung()),
                                             data=json.dumps({"quellen": liste}).encode("utf-8"),
                                             headers={"Content-Type": "application/json"})
                return json.loads(urllib.request.urlopen(req).read())
            io.open(os.path.join(projekt, "skript", ".env"), "w").write("GEHEIM=1\n")
            for boese in ([".env"], ["skript/.env"], ["../x.md"], ["C:/Windows/win.ini"], ["skript"],
                          ["fehlt.md"], ["x"] * 31):
                pruefe("Quelle %s: abgelehnt" % str(boese)[:40], "fehler" in quellen_setzen(boese))
            pruefe("... die gespeicherte Liste blieb", json.load(io.open(quelldatei, encoding="utf-8")) ==
                   ["skript/kapitel3.md"])
            # Untergeschoben (.slidewright reist mit): Unsinn faellt still heraus
            gut_vorher = io.open(quelldatei, encoding="utf-8").read()
            io.open(quelldatei, "w", encoding="utf-8").write(json.dumps(
                [1, {"a": 1}, ["x"], None, "skript/kapitel3.md"] + ["fehlt%d.md" % i for i in range(5000)]))
            gelesen = json.loads(urllib.request.urlopen(
                basis + "/api/quellen?t=%s&vortrag=%s" % (token, kennung())).read())["quellen"]
            pruefe("untergeschobene quellen.json: nur die eine gueltige Quelle", gelesen == ["skript/kapitel3.md"],
                   gelesen[:5])
            io.open(quelldatei, "w", encoding="utf-8").write(gut_vorher)
            baum = lambda rel: json.loads(urllib.request.urlopen(
                basis + "/api/baum?t=%s&vortrag=%s&rel=%s" % (token, kennung(), urllib.parse.quote(rel))).read())
            pruefe("der Baum zeigt keine Punktdateien", ".env" not in [e["name"] for e in baum("skript")["eintraege"]])
            os.remove(os.path.join(projekt, "skript", ".env"))
            for boese in ("..", "../..", ".git", "skript/../..", "C:/Windows"):
                pruefe("Baum %s: abgelehnt" % boese, "fehler" in baum(boese))
            pruefe("der Baum mit fremder Kennung: 409",
                   code(basis + "/api/baum?t=%s&vortrag=fremd" % token) == 409)
            pruefe("kein Lesen gezaehlt: der Baum erscheint in keiner Leseliste", not b.ausnahmen, b.ausnahmen)

            # Seit 2. Dezember 2026 hat ein neuer Vortrag kein eigenes kern/: Per
            # Doppelklick zeigt er den Hinweis, weitergegeben wird die veroeffentlichte Datei
            print("== Per Doppelklick: der Hinweis statt einer weissen Seite")
            with Browser(zusatz=["--proxy-server=http://127.0.0.1:9", "--allow-file-access-from-files"]) as d:
                d.netz_mitschreiben()
                start = urllib.parse.urljoin("file:", urllib.request.pathname2url(os.path.join(erster, "index.html")))
                d.oeffnen(start)
                d.ruhe(1.5)
                pruefe("der Hinweis steht da, sichtbar, mit beiden Wegen (ansehen, bearbeiten)",
                       (d.js("getComputedStyle(document.getElementById('ohne-slidewright')).display"),
                        ".slidewright" in d.js("document.getElementById('ohne-slidewright').textContent"),
                        d.js("document.getElementById('ohne-slidewright').getBoundingClientRect().height") > 200),
                       ("flex", True, True))
                ordner_url = urllib.parse.urljoin("file:", urllib.request.pathname2url(erster)).lower()
                draussen = [u for u in d.anfragen if u.startswith("file:") and not u.lower().startswith(ordner_url)]
                pruefe("es laedt nichts von ausserhalb seines Ordners", not draussen, draussen)
                # Die Webschriften der Vorlage sind bekannt (CLAUDE.md, „Was im Weg steht“)
                pruefe("ins Netz nur die bekannten Webschriften",
                       not [u for u in d.anfragen if u.startswith("http") and "fonts.g" not in u], d.anfragen)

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
                   os.listdir(os.path.join(projekt, "skript")) == ["kapitel3.md"], os.listdir(os.path.join(projekt, "skript")))
            pruefe("... und neben dem Projekt auch nicht", not os.path.exists(os.path.join(arbeit, "draussen")))

            print("== Ein zweites Projekt mit vorhandenen Unterlagen, dann zurueck")
            zweiter = os.path.join(arbeit, "Zweiter")
            os.makedirs(os.path.join(zweiter, "skripten"))
            io.open(os.path.join(zweiter, "skripten", "kapitel1.md"), "w", encoding="utf-8").write("# Eins\n")
            waehle(zweiter)
            b.js("document.getElementById('b-projekt-oeffnen').click()")
            warte_ohne_vortrag("Zweiter")
            pruefe("vorhandene Unterlagen bleiben, wie sie sind",
                   os.listdir(zweiter) == ["skripten"] and os.listdir(os.path.join(zweiter, "skripten")) == ["kapitel1.md"])
            b.warte("document.querySelectorAll('#startbaum .bzeile').length > 0", 10)
            pruefe("... und stehen auf der Startseite im Baum",
                   b.js("document.querySelector('#startbaum .bzeile .btext').textContent") == "skripten")
            pruefe("das offene Projekt laesst sich nicht entfernen, das andere schon",
                   b.js("Array.prototype.map.call(document.querySelectorAll('#startliste .vergessen'),"
                        "function (k) { return k.disabled; }).join()") in ("true,false", "false,true"))
            def zeigen(pfad):
                req = urllib.request.Request(basis + "/api/projekt?t=%s" % token,
                                             data=json.dumps({"tun": "zeigen", "pfad": pfad}).encode("utf-8"),
                                             headers={"Content-Type": "application/json"})
                return json.loads(urllib.request.urlopen(req).read())
            pruefe("Im Explorer zeigen: ein Projekt aus der Liste", zeigen(zweiter).get("gezeigt"))
            pruefe("... ein beliebiger Pfad nicht", "fehler" in zeigen(os.path.join(tmp, "profil")) and
                   "fehler" in zeigen(r"C:\Windows") and "fehler" in zeigen(""))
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
            shutil.copytree(os.path.join(WURZEL, "kern"), os.path.join(desktop, "kern"))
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

            print("== Der Dienst ist weg (27. November 2026)")
            dienst.kill()
            dienst.wait()
            satz = b.js("HOST.lage().then(function () { return 'antwortet'; }, "
                        "function (e) { return String(e && e.message); })")
            pruefe("statt „Failed to fetch“ ein Satz, was zu tun ist",
                   "antwortet nicht mehr" in satz and "neu starten" in satz, satz)
    finally:
        dienst.kill()
        dienst.wait()
        shutil.rmtree(tmp, ignore_errors=True)

    doppelklick()
    eigene_vorlagen()
    agy_erst_im_blatt()
    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
