"""pruefe_reiter.py -- Mehrere Vortraege als Reiter (Fahrplan 6d), durch die echte Huelle.

    python werkstatt/test/pruefe_reiter.py

Startet die Werkstatt mit eigenem Benutzerprofil und Benutzerordner in einem
Wegwerfordner, auf einem leeren Projekt, legt zwei Vortraege an und oeffnet
die Huelle (huelle.html). Geprueft: ein Rahmen je Vortrag mit eigener
Kennung und eigener Vorschau, Wechsel laedt nichts neu, ein dritter Vortrag
aus der Liste eines Rahmens wird ein Reiter (und ein offener nicht doppelt),
Strg+Bild ab, ● und Schliessen mit zweitem Klick, danach 409 und keine
Vorschau mehr, gemerkte Reiter, Projektwechsel nur, wenn kein anderer
Reiter Ungespeichertes hat. Rueckgabewert 0, wenn alles besteht.
"""

import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import threading
import tempfile
import urllib.error
import urllib.parse
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))
from cdp import Browser                                       # noqa: E402
sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
import ki_codex as KC                                         # noqa: E402
import ki_agy as KY                                           # noqa: E402

fehler = 0


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s  -> %s" % (name, str(zusatz)[:300]))


def starten(tmp, projekt, zusatz=(), mehr_umgebung=None):
    umgebung = dict(os.environ, PYTHONIOENCODING="utf-8",
                    APPDATA=os.path.join(tmp, "profil"), XDG_CONFIG_HOME=os.path.join(tmp, "profil"),
                    USERPROFILE=os.path.join(tmp, "heim"))
    for n in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer", "SW_PRUEF_WAEHLER"):
        umgebung.pop(n, None)
    umgebung.update(mehr_umgebung or {})
    p = subprocess.Popen([sys.executable, "-u", os.path.join(WURZEL, "host", "lokal", "werkstatt.py"),
                          projekt, "--kein-fenster"] + list(zusatz), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace", env=umgebung)
    for _ in range(40):
        m = re.search(r"Reiter: (http://127\.0\.0\.1:\d+/werkstatt/ui/huelle\.html\S*)", p.stdout.readline() or "")
        if m:
            # Die Ausgabe weiter lesen: Ist die Pipe voll, blockiert der Dienst beim
            # naechsten print - auch vor os._exit, und endet dann nie (GitHub,
            # 9. Dezember 2026: dreimal „endet nicht“, der Grund stand im Log)
            p.ausgabe = []
            threading.Thread(target=lambda: [p.ausgabe.append(z) for z in p.stdout], daemon=True).start()
            return p, m.group(1)
    p.kill()
    sys.exit("[pruefe] Der Dienst hat keine Adresse genannt.")


def ruf(basis, token, pfad, daten=None):
    anfrage = urllib.request.Request(
        basis + pfad + ("&" if "?" in pfad else "?") + "t=" + token,
        data=json.dumps(daten).encode("utf-8") if daten is not None else None,
        method="POST" if daten is not None else "GET",
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(anfrage, timeout=15) as a:
            return a.status, a.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except OSError:
        return 0, ""


def main():
    tmp = tempfile.mkdtemp(prefix="slidewright-reiter-")
    os.makedirs(os.path.join(tmp, "heim"))
    projekt = os.path.join(tmp, "arbeit", "kurs")
    anderes = os.path.join(tmp, "arbeit", "anderes")
    os.makedirs(projekt)
    os.makedirs(anderes)
    io.open(os.path.join(projekt, "skript.md"), "w", encoding="utf-8").write("# Skript\n")
    # Ein zweites Projekt, dem schon vertraut wird - fuer den Wechsel ueber die Liste
    os.makedirs(os.path.join(tmp, "profil", "Slidewright"))
    io.open(os.path.join(tmp, "profil", "Slidewright", "projekte.json"), "w", encoding="utf-8").write(
        json.dumps({"version": 2, "projekte": [{"pfad": os.path.realpath(anderes), "name": "anderes",
                                                 "zuletzt": "2026-11-25T10:00:00"}]}))

    dienst, huelle = starten(tmp, projekt)
    basis = huelle.split("/werkstatt/")[0]
    token = urllib.parse.parse_qs(urllib.parse.urlparse(huelle).query)["t"][0]
    try:
        for rel in ("vortraege/Alpha", "vortraege/Beta"):
            code, roh = ruf(basis, token, "/api/projekt?vortrag=", {"tun": "vortrag_neu", "rel": rel})
            pruefe("Vortrag angelegt: " + rel, code == 200 and "adresse" in json.loads(roh or "{}"), roh)

        with Browser() as b:
            R = "document.querySelectorAll('#reiterrahmen > iframe')"

            def rahmen(i, ausdruck):
                return b.js("(function(){var d=%s[%d].contentWindow; with (d) { return %s; }})()" % (R, i, ausdruck))

            def sichtbar():
                return b.js("Array.prototype.findIndex.call(%s, function (f) { return !f.hidden; })" % R)

            def tabs():
                return b.js("Array.prototype.map.call(document.querySelectorAll('.reiter-tab'),"
                            "function (t) { return (t.classList.contains('hier') ? '*' : '') +"
                            " t.querySelector('.reiter-name').textContent + "
                            "(t.querySelector('.reiter-marke') ? t.querySelector('.reiter-marke').textContent : ''); })")

            def bereit(i):
                b.warte("%s[%d] && %s[%d].contentDocument && %s[%d].contentDocument.querySelectorAll("
                        "'#folienliste li').length > 0" % (R, i, R, i, R, i), 30)

            print("== Die Huelle mit zwei Vortraegen")
            b.oeffnen(huelle)
            b.warte("document.querySelectorAll('.reiter-tab').length === 2", 20)
            bereit(0)
            bereit(1)
            pruefe("zwei Reiter, der zuletzt angelegte ist aktiv", tabs() == ["Alpha", "*Beta"], tabs())
            pruefe("ein Rahmen je Vortrag, nur der aktive sichtbar",
                   b.js(R + ".length") == 2 and sichtbar() == 1, (b.js(R + ".length"), sichtbar()))
            k0 = rahmen(0, "HOST.vortragName()")
            k1 = rahmen(1, "HOST.vortragName()")
            pruefe("jeder Rahmen hat seine eigene Kennung", k0 and k1 and k0 != k1, (k0, k1))
            v0, v1 = rahmen(0, "HOST.vorschauUrl()"), rahmen(1, "HOST.vorschauUrl()")
            pruefe("... und seine eigene Vorschau (eigener Port)",
                   v0.split("/projekt/")[0] != v1.split("/projekt/")[0], (v0, v1))
            for v in (v0, v1):
                vb = v.split("/projekt/")[0]
                c1, t1 = ruf(vb, "x", "/projekt/index.html")
                c2, _ = ruf(vb, "x", "/projekt/folien.js")
                c3, _ = ruf(vb, "x", "/projekt/kern/stil.css")
                pruefe("die Vorschau %s liefert index.html, folien.js und kern/" % vb, (c1, c2, c3) == (200, 200, 200),
                       (c1, c2, c3, t1[:200]))
            # Der Name kommt aus HOST.lage() - unter Last (pruefen.py) spaeter: warten, nicht raten
            frist = time.time() + 15
            while time.time() < frist and not (rahmen(0, "document.getElementById('vortragname').textContent") and
                                               rahmen(1, "document.getElementById('vortragname').textContent")):
                time.sleep(0.2)
            pruefe("im Rahmen steht sein Vortrag", (rahmen(0, "document.getElementById('vortragname').textContent"),
                   rahmen(1, "document.getElementById('vortragname').textContent")) == ("Alpha", "Beta"))
            pruefe("die Vorschau im Rahmen hat ihre Buehnengroesse (kein CSS der Huelle schlaegt durch)",
                   rahmen(1, "document.getElementById('vorschau').offsetWidth") == 1280,
                   rahmen(1, "document.getElementById('vorschau').offsetWidth"))
            pruefe("der Rahmen weiss, dass er eingebettet ist",
                   rahmen(0, "document.body.classList.contains('eingebettet')"))
            pruefe("beide Kennungen gelten zugleich",
                   ruf(basis, token, "/api/folien?vortrag=" + k0)[0] == 200 and
                   ruf(basis, token, "/api/folien?vortrag=" + k1)[0] == 200)

            print("== Wechsel laedt nichts neu")
            rahmen(1, "(window.__marke = 'bleibt')")
            b.js("document.querySelectorAll('.reiter-tab .reiter-wahl')[0].click()")
            b.ruhe(0.5)
            pruefe("Klick auf Alpha: Alpha sichtbar", sichtbar() == 0 and tabs()[0] == "*Alpha", tabs())
            b.js("document.querySelectorAll('.reiter-tab .reiter-wahl')[1].click()")
            b.ruhe(0.5)
            pruefe("zurueck zu Beta: derselbe Rahmen, nicht neu geladen", rahmen(1, "window.__marke") == "bleibt")
            rahmen(1, "document.body.dispatchEvent(new KeyboardEvent('keydown', {key: 'PageDown', ctrlKey: true, bubbles: true}))")
            b.ruhe(0.5)
            pruefe("Strg+Bild ab im Rahmen: der naechste Reiter", tabs()[0] == "*Alpha", tabs())
            profil = json.load(io.open(os.path.join(tmp, "profil", "Slidewright", "projekte.json"), encoding="utf-8"))
            eintrag = [p for p in profil["projekte"] if os.path.basename(p["pfad"]) == "kurs"][0]
            pruefe("gemerkt: beide Reiter, der aktive", (eintrag.get("reiter"), eintrag.get("aktiv")) ==
                   (["vortraege/Alpha", "vortraege/Beta"], "vortraege/Alpha"), eintrag)

            print("== Ein dritter Vortrag aus der Liste eines Rahmens")
            rahmen(0, "document.getElementById('b-vortrag-neu').click()")
            b.ruhe(0.3)
            rahmen(0, "(function(){var n=document.getElementById('vortragneuname'); n.value='Gamma';"
                      "n.dispatchEvent(new Event('input')); document.getElementById('vortragneuort').value="
                      "'vortraege/Gamma'; document.getElementById('b-vortrag-anlegen').click();})()")
            b.warte("document.querySelectorAll('.reiter-tab').length === 3", 20)
            bereit(2)
            pruefe("ein neuer Reiter, aktiv, die anderen bleiben", tabs() == ["Alpha", "Beta", "*Gamma"], tabs())
            pruefe("... Alpha und Beta nicht neu geladen", rahmen(1, "window.__marke") == "bleibt")
            b.warte("%s[1].contentDocument.querySelector('#vortragliste li.offen')" % R, 10)
            pruefe("die Liste in Beta zeigt Alpha und Gamma als offen",
                   rahmen(1, "document.querySelectorAll('#vortragliste li.offen').length") == 2)
            rahmen(2, "Array.prototype.filter.call(document.querySelectorAll('#vortragliste .pname'),"
                      "function (n) { return n.textContent === 'Alpha'; })[0].parentNode.click()")
            b.ruhe(1)
            pruefe("ein schon offener Vortrag aus der Liste: kein zweiter Reiter, nur dorthin",
                   tabs() == ["*Alpha", "Beta", "Gamma"], tabs())

            print("== Ungespeichert und Schliessen")
            rahmen(1, "(document.getElementById('speicherstand').className = 'offen')")
            b.warte("document.querySelectorAll('.reiter-tab')[1].querySelector('.reiter-marke.ungespeichert')", 5)
            pruefe("Beta traegt ●", tabs()[1] == "Beta●", tabs())
            bild = os.path.join(tempfile.gettempdir(), "slidewright-reiter.png")
            b.ruhe(1)
            b.bild(bild)
            print("     Bild: " + bild)

            zu = "document.querySelectorAll('.reiter-tab')[1].querySelector('.reiter-zu')"
            b.js(zu + ".click()")
            b.ruhe(0.3)
            pruefe("✕ auf Beta mit ●: fragt erst", b.js(zu + ".textContent") == "Schließen?" and len(tabs()) == 3)
            b.js(zu + ".click()")
            b.warte("document.querySelectorAll('.reiter-tab').length === 2", 10)
            pruefe("der zweite Klick schliesst: Alpha und Gamma bleiben",
                   [t.strip("*") for t in tabs()] == ["Alpha", "Gamma"], tabs())
            pruefe("die Kennung von Beta gilt nicht mehr (409)",
                   ruf(basis, token, "/api/folien?vortrag=" + k1)[0] == 409)
            vor = v1.split("/projekt/")[0]
            pruefe("... und ihre Vorschau liefert nichts mehr",
                   ruf(vor, "x", "/projekt/folien.js")[0] in (0, 404), ruf(vor, "x", "/projekt/folien.js"))
            pruefe("Alpha gilt weiter", ruf(basis, token, "/api/folien?vortrag=" + k0)[0] == 200)
            profil = json.load(io.open(os.path.join(tmp, "profil", "Slidewright", "projekte.json"), encoding="utf-8"))
            eintrag = [p for p in profil["projekte"] if os.path.basename(p["pfad"]) == "kurs"][0]
            pruefe("gemerkt: nur noch Alpha und Gamma", eintrag.get("reiter") == ["vortraege/Alpha", "vortraege/Gamma"],
                   eintrag)

            print("== Ein Projektwechsel wartet auf die anderen Reiter")
            rahmen(0, "(document.getElementById('speicherstand').className = 'offen')")
            b.warte("document.querySelectorAll('.reiter-tab')[0].querySelector('.reiter-marke.ungespeichert')", 5)
            b.js("window.__huelle = 'alt'")

            def anderes_oeffnen():
                rahmen(1, "document.getElementById('b-projekt').click()")
                try:
                    b.warte("%s[1].contentDocument.querySelectorAll('#projektliste .pname').length >= 2" % R, 10)
                except TimeoutError:
                    print("     Liste: " + str(rahmen(1, "Array.prototype.map.call(document.querySelectorAll("
                                                     "'#projektliste .pname'), function (n) { return n.textContent; })")))
                    print("     " + open(os.path.join(tmp, "profil", "Slidewright", "projekte.json"),
                                         encoding="utf-8").read()[:600])
                    raise
                rahmen(1, "Array.prototype.filter.call(document.querySelectorAll('#projektliste .pname'),"
                          "function (n) { return n.textContent === 'anderes'; })[0].parentNode.click()")

            anderes_oeffnen()
            b.ruhe(1.5)
            pruefe("Alpha hat ●: Gamma wechselt das Projekt nicht, und sagt warum",
                   b.js("window.__huelle") == "alt" and
                   rahmen(1, "document.body.textContent.indexOf('„Alpha“ ist noch etwas ungespeichert') >= 0"),
                   rahmen(1, "document.body.textContent.slice(-300)"))
            pruefe("... der Dienst ist beim alten Projekt", ruf(basis, token, "/api/folien?vortrag=" + k0)[0] == 200)
            # Schliessen mit Ungespeichertem (2. Dezember 2026): die Huelle fragt
            # selbst, sichtbar am Knopf - nicht der Browser in einem eigenen Dialog
            b.js("document.getElementById('f-zu').click()")
            b.ruhe(0.3)
            pruefe("Schliessen mit ●: erst ein sichtbarer Hinweis, nichts geschlossen",
                   (b.js("!document.getElementById('schliessenhinweis').hidden"),
                    "noch einmal klicken" in b.js("document.getElementById('schliessenhinweis').textContent"),
                    b.js("document.getElementById('f-zu').classList.contains('fragt')"),
                    "Alpha" in b.js("document.getElementById('f-zu').title"), len(tabs())),
                   (True, True, True, True, 2))
            b.warte("document.getElementById('schliessenhinweis').hidden", 8)
            pruefe("... nach 4 s zurueck, ohne zu schliessen", len(tabs()) == 2 and
                   not b.js("document.getElementById('f-zu').classList.contains('fragt')"))
            rahmen(0, "(document.getElementById('speicherstand').className = '')")
            b.warte("!document.querySelector('.reiter-marke.ungespeichert')", 5)
            anderes_oeffnen()
            b.warte("window.__huelle !== 'alt' && document.readyState === 'complete'", 20)
            b.warte("document.querySelector('#reiterrahmen > iframe') && document.querySelector('#reiterrahmen > iframe')"
                    ".contentDocument && document.querySelector('#reiterrahmen > iframe').contentDocument"
                    ".getElementById('startprojektname') && document.querySelector('#reiterrahmen > iframe')"
                    ".contentDocument.getElementById('startprojektname').textContent === 'anderes'", 20)
            pruefe("ohne ●: die Huelle laedt neu, das andere Projekt ohne Vortrag zeigt seine Startseite",
                   b.js("document.querySelectorAll('.reiter-tab').length") == 0 and
                   b.js("document.getElementById('reiterleiste').hidden"))
            pruefe("die alten Kennungen gelten nicht mehr",
                   ruf(basis, token, "/api/folien?vortrag=" + k0)[0] == 409)
            pruefe("keine Ausnahme in Huelle und Rahmen", not b.ausnahmen, b.ausnahmen)

            print("== Die Oberleiste (28. November 2026)")
            F = "document.querySelector('#reiterrahmen > iframe').contentDocument"
            pruefe("die Reiter stehen in der Oberleiste, neben Marke und Menue",
                   b.js("!!document.querySelector('#oberleiste .ol-links #reiterleiste') && "
                        "!!document.querySelector('#oberleiste .ol-links #menue')"))
            pruefe("ohne eigenes Fenster: keine Fensterknoepfe, kein Beenden, keine Kanten",
                   b.js("document.getElementById('fensterknoepfe').hidden && document.getElementById('m-beenden').hidden"
                        " && document.getElementById('kanten').hidden"))
            pruefe("... und der Dienst bietet keines an", ruf(basis, token, "/api/fenster?vortrag=")[0], 404)
            b.warte("document.getElementById('ki-text').textContent !== '…'", 30)
            pruefe("in der Mitte: der Weg zum Modell, mit Punkt",
                   b.js("document.getElementById('ki-text').textContent.length > 3 && "
                        "!!document.querySelector('#oberleiste .ol-mitte #ki-punkt')"))
            pruefe("der Rahmen zeigt keine eigene Kopfleiste", b.js(F + ".getElementById('leiste').offsetHeight") == 0)
            b.js("document.getElementById('m-datei').click()")
            pruefe("Datei: das Menue geht auf", not b.js("document.getElementById('m-datei-liste').hidden"))
            b.js("document.querySelector('[data-befehl=\"ordner-neu\"]').click()")
            b.warte(F + " && !" + F + ".getElementById('ordnerfeld').hidden", 10)
            pruefe("... Neuer Ordner: das Blatt im Rahmen, das Menue zu",
                   b.js("document.getElementById('m-datei-liste').hidden"))
            b.js("(function(d){d.getElementById('ordnerneuort').value='unterlagen/kapitel4';"
                 "d.getElementById('b-ordner-anlegen').click();})(" + F + ")")
            b.warte(F + ".getElementById('ordnerfeld').hidden", 10)
            pruefe("... angelegt, als leerer Ordner im Projekt",
                   os.path.isdir(os.path.join(anderes, "unterlagen", "kapitel4")) and
                   not os.listdir(os.path.join(anderes, "unterlagen", "kapitel4")))
            for rel, grund in (("../draussen", "taugt nicht"), ("kern", "taugt nicht"), ("unterlagen/kapitel4", "gibt es schon"),
                               (".versteckt", "taugt nicht"), ("CON", "taugt nicht")):
                code, roh = ruf(basis, token, "/api/projekt?vortrag=", {"tun": "ordner_neu", "rel": rel})
                pruefe("Ordner %r: abgelehnt (%s)" % (rel, grund), grund in roh, roh[:160])
            pruefe("... und draussen ist nichts entstanden", not os.path.exists(os.path.join(tmp, "arbeit", "draussen")))
            b.js("document.getElementById('m-einstellungen').click()")
            b.ruhe(0.5)
            pruefe("Einstellungen: das Blatt im Rahmen", b.js("!" + F + ".getElementById('einstellfeld').hidden"))
            b.js(F + ".getElementById('b-einstellungen-zu').click()")
            b.js("document.getElementById('ki-stand').click()")
            b.ruhe(0.5)
            pruefe("der Weg zum Modell: das Blatt mit allen Verbindungen, die noch nicht angebundenen ausgegraut",
                   b.js(F + ".querySelectorAll('#verbindungsliste li').length") == 5 and
                   {"ChatGPT"} <= set(b.js("Array.prototype.map.call(" + F + ".querySelectorAll("
                                                    "'#verbindungsliste li.aus b'), function (x) { return x.textContent; })")))
            # Codex ist seit 0.14.0 angebunden: ausgegraut nur, wenn es hier fehlt
            # Auf den Stand warten, nicht auf die Uhr: Unter Last kommt der Stand
            # von Codex erst nach dem Oeffnen des Blatts (4. Dezember 2026)
            codex_aus = "Array.prototype.some.call(" + F + ".querySelectorAll('#verbindungsliste li.aus b'), "                         "function (x) { return x.textContent === 'Codex'; })"
            try:
                b.warte("(%s) === %s" % (codex_aus, "false" if KC.programm() else "true"), 15)
            except TimeoutError:
                pass
            pruefe("Codex steht im Blatt, angebunden genau dann, wenn es installiert ist",
                   b.js(codex_aus) == (not KC.programm()))
            # Die Antigravity CLI seit 0.18.0 ebenso
            agy_aus = codex_aus.replace("'Codex'", "'Antigravity CLI'")
            try:
                b.warte("(%s) === %s" % (agy_aus, "false" if KY.programm() else "true"), 15)
            except TimeoutError:
                pass
            pruefe("Antigravity CLI steht im Blatt, angebunden genau dann, wenn agy installiert ist",
                   b.js(agy_aus) == (not KY.programm()))
            b.js(F + ".getElementById('b-verbindung-zu').click()")
            b.js("window.__huelle = 'vor dem Schliessen'")
            b.js("document.getElementById('m-datei').click()")
            b.js("document.querySelector('[data-befehl=\"projekt-schliessen\"]').click()")
            b.warte("window.__huelle !== 'vor dem Schliessen' && document.readyState === 'complete'", 20)
            b.warte(F + " && " + F + ".body && " + F + ".body.classList.contains('ohneprojekt')", 20)
            pruefe("Projekt schliessen: die Startseite ohne Projekt", True)
            pruefe("keine Ausnahme dabei", not b.ausnahmen, b.ausnahmen)

            print("== Der Dienst endet mit seinem Fenster (27. November 2026)")
            # Ein zweiter Dienst wie aus Slidewright.cmd, nur mit kurzen Fristen:
            # 5 s nach dem Abschied (echt: 8), 30 s ohne Zeichen, 30 s ohne erstes
            # Zeichen. Mit 2 s endete er unter Last beim Neuladen, bevor sich die
            # Seite wieder meldete (10. Dezember 2026)
            d2, huelle2 = starten(tmp, projekt, ["--pruefmodus", "--ende-mit-fenster"],
                                  {"SW_PRUEF_LEBEN": "5,30,30"})
            try:
                b.oeffnen(huelle2)
                b.warte("document.readyState === 'complete'", 20)
                b.ruhe(1.5)
                pruefe("das Fenster ist offen: der Dienst laeuft", d2.poll() is None)
                b.js("location.reload()")
                b.ruhe(4)
                pruefe("neu laden (wie beim Projektwechsel): der Dienst bleibt", d2.poll() is None)
                b.oeffnen("about:blank")
                # Auf das Ende warten, nicht auf die Uhr - der Laeufer von GitHub
                # brauchte im Dezember 2026 mehr als 10 s (dreimal rot, lokal grün)
                for _ in range(160):
                    if d2.poll() is not None:
                        break
                    time.sleep(0.25)
                time.sleep(0.5)                 # der Lesefaden holt die letzten Zeilen
                rest = "".join(d2.ausgabe)
                pruefe("Fenster zu: der Dienst endet von selbst, mit Grund",
                       d2.poll() == 0 and "beendet: Fenster geschlossen" in rest, (d2.poll(), rest[-200:]))
                logdatei = os.path.join(tmp, "profil", "Slidewright", "werkstatt.log")
                pruefe("... und der Grund steht in werkstatt.log (pythonw hat keine Konsole)",
                       os.path.isfile(logdatei) and "beendet: Fenster geschlossen" in
                       io.open(logdatei, encoding="utf-8").read())
            finally:
                if d2.poll() is None:
                    d2.kill()
    finally:
        dienst.kill()
        shutil.rmtree(tmp, ignore_errors=True)
        if os.path.exists(tmp):
            print("     Hinweis: Reste in " + tmp)

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
