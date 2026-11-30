"""pruefe_leiste.py -- Das Band unten (der Chat) in der Hoehe ziehen, der Sprechzettel auf der Buehne.

    python werkstatt/test/pruefe_leiste.py

Gezogen wird mit echten Mausereignissen ueber das DevTools-Protokoll, nicht
mit nachgemachten Events - genau so, wie es ein Mensch tut. Geprueft:
Hoehe folgt der Maus, Buehne passt sich an, Grenzen nach oben und unten,
gemerkt und nach dem Neuladen, Doppelklick setzt zurueck,
Pfeiltasten, eingeklapptes Band, kleineres Fenster.

Kein Netz, kein Modell. Rueckgabewert 0, wenn alles besteht.
"""

import os
import re
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import pruefe_ki_oberflaeche as P                             # noqa: E402
from cdp import Browser                                       # noqa: E402

fehler = 0


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s  -> %s" % (name, str(zusatz)[:300]))


def nahe(name, ist, soll, spiel=3):
    pruefe(name, ist is not None and abs(ist - soll) <= spiel, "%r statt %r" % (ist, soll))


def hoehe(b):
    return b.js("Math.round(document.getElementById('untenraum').getBoundingClientRect().height)")


def buehne(b):
    return b.js("Math.round(document.getElementById('rahmen').getBoundingClientRect().height)")


def raumhoehe(b):
    return b.js("Math.round(document.getElementById('raum').getBoundingClientRect().height)")


def griff(b):
    """Mitte der Trennlinie in Seitenkoordinaten."""
    r = b.js("(function(){var r=document.getElementById('untengriff').getBoundingClientRect();"
             "return [r.left + r.width / 2, r.top + r.height / 2];})()")
    return r[0], r[1]


def maus(b, art, x, y, knopf="left", klicks=1):
    b.ruf("Input.dispatchMouseEvent", type=art, x=x, y=y, button=knopf,
          buttons=1 if art != "mouseReleased" else 0, clickCount=klicks)


def ziehen(b, dy, schritte=6):
    x, y = griff(b)
    maus(b, "mouseMoved", x, y)
    maus(b, "mousePressed", x, y)
    for i in range(1, schritte + 1):
        maus(b, "mouseMoved", x, y + dy * i / schritte)
        b.ruhe(0.03)
    maus(b, "mouseReleased", x, y + dy)
    b.ruhe(0.3)


def taste(b, key, shift=False):
    b.js("document.getElementById('untengriff').focus()")
    b.ruf("Input.dispatchKeyEvent", type="keyDown", key=key,
          code=key if key.startswith("Arrow") or key in ("Home", "End") else "Key" + key.upper(),
          windowsVirtualKeyCode={"ArrowUp": 38, "ArrowDown": 40, "Home": 36, "End": 35,
                                 "Enter": 13}.get(key, 0),
          modifiers=8 if shift else 0)
    b.ruf("Input.dispatchKeyEvent", type="keyUp", key=key)
    b.ruhe(0.2)


def gemerkt(b, reiter):
    return b.js("localStorage.getItem('slidewright.unten.%s')" % reiter)


def main():
    welt = P.Welt()
    dienst, adresse = P.dienst_starten(welt)
    try:
        with Browser(breite=1600, hoehe=1150) as b:
            b.oeffnen(adresse)
            b.warte("document.querySelectorAll('#folienliste li').length > 0", 20)
            b.warte_rahmen("document.querySelector('.folie.aktiv')", 20)
            b.ruhe(0.8)

            print("== Ziehen")
            vorgabe = hoehe(b)
            buehne_vorher = buehne(b)
            pruefe("die Trennlinie ist da und bedienbar",
                   b.js("document.getElementById('untengriff').getAttribute('role') === 'separator' && "
                        "document.getElementById('untengriff').tabIndex === 0"))
            ziehen(b, -150)
            nahe("150 px nach oben: das Band waechst um 150", hoehe(b), vorgabe + 150)
            pruefe("die Buehne gibt dafuer Platz ab", buehne(b) < buehne_vorher, (buehne(b), buehne_vorher))
            pruefe("gemerkt fuer den Chat",
                   gemerkt(b, "chat") == str(hoehe(b)), (gemerkt(b, "chat"), hoehe(b)))
            pruefe("nach dem Ziehen nichts mehr im Ziehmodus",
                   b.js("!document.body.classList.contains('ziehen')"))
            ziehen(b, 60)
            nahe("60 px nach unten: es schrumpft wieder", hoehe(b), vorgabe + 90)

            print("== Grenzen")
            ziehen(b, -3000)
            hoch = hoehe(b)
            pruefe("nach oben begrenzt: die Buehne bleibt mindestens 180 px",
                   buehne(b) >= 178, buehne(b))
            # Was zuerst greift: 180 px Buehne oder 340 px fuer die Seitenleisten
            nahe("... und genau an der Grenze: den Leisten bleiben 340 px", raumhoehe(b), 340, 3)
            pruefe("aria-valuemax stimmt mit der Grenze",
                   abs(int(b.js("document.getElementById('untengriff').getAttribute('aria-valuemax')")) - hoch) <= 2)
            ziehen(b, 3000)
            nahe("nach unten begrenzt: 90 px bleiben", hoehe(b), 90, 1)

            print("== Doppelklick setzt zurueck")
            x, y = griff(b)
            maus(b, "mousePressed", x, y, klicks=1)
            maus(b, "mouseReleased", x, y, klicks=1)
            maus(b, "mousePressed", x, y, klicks=2)
            maus(b, "mouseReleased", x, y, klicks=2)
            b.ruhe(0.3)
            nahe("zurueck auf die Vorgabe", hoehe(b), vorgabe, 2)
            pruefe("... und nichts mehr gemerkt", gemerkt(b, "chat") is None, gemerkt(b, "chat"))

            print("== Tastatur")
            taste(b, "ArrowUp")
            nahe("Pfeil hoch: 16 px mehr", hoehe(b), vorgabe + 16, 2)
            taste(b, "ArrowUp", shift=True)
            nahe("Umschalt+Pfeil hoch: 64 px mehr", hoehe(b), vorgabe + 80, 2)
            taste(b, "ArrowDown")
            nahe("Pfeil runter: 16 px weniger", hoehe(b), vorgabe + 64, 2)
            taste(b, "Home")
            nahe("Pos1: das Minimum", hoehe(b), 90, 1)
            taste(b, "End")
            nahe("Ende: das Maximum", raumhoehe(b), 340, 3)
            gleich_aria = b.js("+document.getElementById('untengriff').getAttribute('aria-valuenow')")
            nahe("aria-valuenow folgt", gleich_aria, hoehe(b), 2)

            print("== Der Sprechzettel steht auf der Buehne (29. November 2026)")
            pruefe("im Band nur noch der Chat, kein Reiter Sprechzettel",
                   b.js("document.querySelectorAll('#untenreiter .reiter').length === 1 && "
                        "!document.querySelector('.reiter[data-seite=zettel]') && "
                        "document.body.classList.contains('chatoffen') && "
                        "document.getElementById('chatverlauf').offsetHeight > 0"))
            pruefe("zu Beginn ist der Sprechzettel zu",
                   b.js("document.getElementById('zettelfeld').offsetHeight === 0"))
            b.js("document.getElementById('b-zettel').click()")
            b.ruhe(0.3)
            lage = b.js("(function(){var z=document.getElementById('zettelfeld').getBoundingClientRect(),"
                        "r=document.getElementById('rahmen').getBoundingClientRect(),"
                        "k=document.getElementById('werkzeugkasten').getBoundingClientRect();"
                        "return [z.height > 140, z.bottom <= r.bottom + 1, z.top >= r.top, z.right <= k.left + 1,"
                        "document.activeElement === document.getElementById('zetteleingabe'),"
                        "document.getElementById('b-zettel').getAttribute('aria-pressed')];})()")
            pruefe("Knopf im Werkzeugkasten: das Feld unten auf der Buehne, neben dem Kasten, mit Fokus",
                   lage == [True, True, True, True, True, "true"], lage)
            pruefe("... der Kopf nennt die Folie",
                   bool(re.search(r"Folie \d", b.js("document.getElementById('zettelkopf').textContent"))),
                   b.js("document.getElementById('zettelkopf').textContent"))
            b.js("document.getElementById('b-zettel-zu').click()")
            b.ruhe(0.2)
            pruefe("✕ schliesst es", b.js("document.getElementById('zettelfeld').offsetHeight === 0 && "
                                          "document.getElementById('b-zettel').getAttribute('aria-pressed') === 'false'"))
            b.js("document.body.focus()")
            b.ruf("Input.dispatchKeyEvent", type="keyDown", key="n", code="KeyN", text="n", windowsVirtualKeyCode=78)
            b.ruf("Input.dispatchKeyEvent", type="keyUp", key="n", code="KeyN")
            b.ruhe(0.3)
            pruefe("N oeffnet es, ohne ein n in den Zettel zu tippen",
                   b.js("document.getElementById('zettelfeld').offsetHeight > 0 && "
                        "!/^n/.test(document.getElementById('zetteleingabe').value)"),
                   b.js("document.getElementById('zetteleingabe').value")[:40])
            b.ruf("Input.dispatchKeyEvent", type="keyDown", key="Escape", code="Escape", windowsVirtualKeyCode=27)
            b.ruf("Input.dispatchKeyEvent", type="keyUp", key="Escape", code="Escape")
            b.ruhe(0.3)
            pruefe("Esc im Feld schliesst es", b.js("document.getElementById('zettelfeld').offsetHeight === 0"))
            # Die Folie wechselt, waehrend getippt wird: der Text darf nicht in
            # die neue Folie (sicherheits-pruefer, 0.7.0, N1)
            vorher = welt.text()
            b.js("document.getElementById('b-zettel').click()")
            b.ruhe(0.3)
            b.js("(function(){var f=document.getElementById('zetteleingabe'); f.focus(); f.value='FALSCHE FOLIE';})()")
            # Die Vorschau blaettert (wie es eine Folie oder die Fernsteuerung kann),
            # das Feld behaelt den Fokus
            b.js_rahmen("window.VORTRAG.zeige(2, 0)")
            b.ruhe(1.0)
            pruefe("... (das Feld hat noch den Fokus, der Kopf nennt Folie 3)",
                   b.js("document.activeElement === document.getElementById('zetteleingabe')") and
                   "Folie 3" in b.js("document.getElementById('zettelkopf').textContent"))
            b.js("document.getElementById('zetteleingabe').dispatchEvent(new Event('input'))")
            b.ruhe(0.6)
            b.js("document.getElementById('b-zettel-zu').click()")
            b.ruhe(1.5)
            pruefe("Folie gewechselt waehrend des Tippens: nichts in die neue Folie geschrieben",
                   "FALSCHE FOLIE" not in welt.text() and welt.text() == vorher,
                   "".join(__import__("difflib").unified_diff(vorher.splitlines(True), welt.text().splitlines(True), n=0))[:300])
            ziehen(b, -40)
            chat = hoehe(b)

            print("== Nach dem Neuladen")
            b.oeffnen(adresse)
            b.warte("document.querySelectorAll('#folienliste li').length > 0", 20)
            b.ruhe(0.8)
            nahe("der Chat kommt mit seiner Hoehe", hoehe(b), chat, 1)

            print("== Praesentieren (29. November 2026)")
            def druecke(key, code, vk, mod=0, text=None):
                b.ruf("Input.dispatchKeyEvent", type="keyDown", key=key, code=code, windowsVirtualKeyCode=vk,
                      modifiers=mod, **({"text": text} if text else {}))
                b.ruf("Input.dispatchKeyEvent", type="keyUp", key=key, code=code, windowsVirtualKeyCode=vk, modifiers=mod)
                b.ruhe(0.4)
            b.js("document.getElementById('chateingabe').value = 'Titel kuerzer'; "
                 "document.getElementById('chateingabe').dispatchEvent(new Event('input'))")
            # Auf den Zustand warten, nicht auf die Uhr: unter Last fragt die Sendezeile noch den Weg ab
            b.warte("document.getElementById('sendezeile').textContent.indexOf('darf lesen') >= 0", 20)
            vorher_zeile = b.js("document.getElementById('sendezeile').textContent")
            b.js("document.activeElement.blur(); document.body.focus()")
            druecke("F5", "F5", 116)
            lage = b.js("(function(){var r=document.getElementById('rahmen').getBoundingClientRect();"
                        "return [document.body.classList.contains('praesentieren'), Math.round(r.width), Math.round(r.height),"
                        " innerWidth, innerHeight, document.getElementById('werkzeugkasten').offsetHeight,"
                        " document.getElementById('b-praesentieren').getAttribute('aria-pressed')];})()")
            pruefe("F5: die Buehne fuellt das Fenster, ohne Werkzeugkasten",
                   lage[0] and lage[1] == lage[3] and lage[2] == lage[4] and lage[5] == 0 and lage[6] == "true", lage)
            pruefe("... der Chat ist zu (verdeckt)", b.js("(function(){var e=document.elementFromPoint(innerWidth/2, innerHeight-30);"
                                                     "return !document.getElementById('unten').contains(e);})()"))
            hash0 = b.js_rahmen("location.hash")
            druecke(" ", "Space", 32, text=" ")
            pruefe("Leertaste blaettert weiter", b.js_rahmen("location.hash") != hash0, (hash0, b.js_rahmen("location.hash")))
            # Strg+K aus der Vorschau (der Fokus liegt dort, wenn man auf die Folie geklickt hat)
            b.js_rahmen("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'k', ctrlKey: true, bubbles: true}))")
            b.ruhe(0.6)
            karte = b.js("(function(){var u=document.getElementById('unten').getBoundingClientRect();"
                         "return [document.body.classList.contains('praeschat'), u.height > 150, u.bottom <= innerHeight,"
                         " u.width < innerWidth, document.activeElement === document.getElementById('chateingabe')];})()")
            pruefe("Strg+K in der Vorschau: der Chat schwebt unten ueber der Folie, mit Fokus", karte == [True] * 5, karte)
            b.warte("document.getElementById('sendezeile').textContent.indexOf('nicht mit') >= 0", 20)
            zeile = b.js("document.getElementById('sendezeile').textContent")
            pruefe("beim Praesentieren liest die Runde nichts aus dem Projekt",
                   "darf lesen" in vorher_zeile and "darf lesen" not in zeile and "nicht mit" in zeile, (vorher_zeile, zeile))
            druecke("Escape", "Escape", 27)
            pruefe("Esc schliesst erst den Chat", b.js("document.body.classList.contains('praesentieren') && "
                                                       "!document.body.classList.contains('praeschat')"))
            druecke("k", "KeyK", 75, mod=2)
            pruefe("Strg+K in der Werkstatt oeffnet ihn wieder", b.js("document.body.classList.contains('praeschat')"))
            druecke("Escape", "Escape", 27)
            druecke("Escape", "Escape", 27)
            pruefe("... und das zweite Esc beendet die Praesentation",
                   b.js("!document.body.classList.contains('praesentieren') && "
                        "document.getElementById('werkzeugkasten').offsetHeight > 0"))
            b.ruhe(0.5)
            pruefe("die Sendezeile liest danach wieder", "darf lesen" in b.js("document.getElementById('sendezeile').textContent"))
            b.js("document.getElementById('b-praesentieren').click()")
            b.ruhe(0.4)
            b.js_rahmen("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'F5', bubbles: true}))")
            b.ruhe(0.6)
            pruefe("Knopf an, F5 aus der Vorschau wieder aus", b.js("!document.body.classList.contains('praesentieren')"))
            b.js_rahmen("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'k', ctrlKey: true, bubbles: true}))")
            b.ruhe(0.4)
            pruefe("ausserhalb der Praesentation reicht die Vorschau keine Tasten weiter",
                   b.js("!document.body.classList.contains('praeschat') && !document.body.classList.contains('praesentieren')"))
            b.js("document.getElementById('chateingabe').value = ''")

            print("== Eingeklappt")
            b.js("document.getElementById('b-unten').click()")
            b.ruhe(0.3)
            pruefe("eingeklappt: kein Band", hoehe(b) == 0, hoehe(b))
            ziehen(b, -100)
            pruefe("Ziehen klappt wieder auf", hoehe(b) > 0, hoehe(b))
            taste(b, "Enter")
            pruefe("Enter auf der Trennlinie klappt ein", hoehe(b) == 0, hoehe(b))
            taste(b, "Enter")
            pruefe("... und wieder auf", hoehe(b) > 0, hoehe(b))

            print("== Kleineres Fenster")
            taste(b, "End")
            b.ruf("Emulation.setDeviceMetricsOverride", width=1100, height=640,
                  deviceScaleFactor=1, mobile=False)
            b.ruhe(0.6)
            pruefe("die Buehne behaelt ihr Minimum", buehne(b) >= 176, buehne(b))
            b.ruf("Emulation.clearDeviceMetricsOverride")
            b.ruhe(0.4)

            print("== Die Seitenleisten (27. November 2026)")
            # Die Eigenschaften gehen erst mit einer Auswahl auf (28. November 2026)
            pruefe("ohne Auswahl: Eigenschaften zu, kein Aufklapper",
                   b.js("document.body.classList.contains('rechtszu') && "
                        "document.getElementById('b-rechts-auf').hidden && "
                        "document.getElementById('felder').offsetWidth === 0"))
            b.js("document.getElementById('b-wahl').click()")
            b.ruhe(0.3)
            b.js_rahmen("document.querySelector('.folie.aktiv h1, .folie.aktiv h2, .folie.aktiv p')"
                        ".dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true}))")
            b.warte("!document.body.classList.contains('rechtszu')", 10)
            pruefe("mit Auswahl: Eigenschaften auf, Werkzeuge frei",
                   b.js("document.getElementById('felder').offsetWidth > 100 && "
                        "!document.getElementById('b-wahl-weg').disabled"))
            b.js("document.getElementById('b-wahl-los').click()")
            b.ruhe(0.3)
            pruefe("Auswahl geloest: wieder zu, Entfernen gesperrt",
                   b.js("document.body.classList.contains('rechtszu') && document.getElementById('b-wahl-weg').disabled"))
            b.js("document.getElementById('b-wahl').click()")
            b.js("document.getElementById('b-rechts-auf').click()")      # fuer die Messungen hier: auf
            b.ruhe(0.3)
            # Ein hoher Chat: die Leisten werden kuerzer, nichts verschwindet darunter
            taste(b, "End")
            unter_kante = b.js("Math.round(document.getElementById('unten').getBoundingClientRect().top)")
            for leiste in ("liste", "felder"):
                r = b.js("(function(){var r=document.getElementById('%s').getBoundingClientRect();"
                         "return [Math.round(r.bottom), r.height];})()" % leiste)
                pruefe("%s endet an der Oberkante des Bands, nicht darunter" % leiste,
                       abs(r[0] - unter_kante) <= 2 and r[1] > 50, (r, unter_kante))
            # 0.6.4 liess die ganze linke Leiste scrollen: Die Folienliste lag
            # dann ganz unter dem Chat, sichtbar war nur der Projektbaum
            # (Nutzer, 27.11.). Gemessen wird jetzt, was man sieht.
            fl = b.js("(function(){var r=document.getElementById('folienliste').getBoundingClientRect();"
                      "return [Math.round(r.top), Math.round(r.bottom)];})()")
            pruefe("die Folienliste liegt ganz ueber dem Band, nicht darunter",
                   fl[0] >= 44 and fl[1] <= unter_kante and fl[1] - fl[0] >= 60, (fl, unter_kante))
            pruefe("die linke Leiste selbst scrollt nicht weg",
                   b.js("document.getElementById('liste').scrollHeight <= document.getElementById('liste').clientHeight + 1"))
            # Projektbaum und Folienliste klappen einzeln zu (29. November 2026)
            if b.js("!document.getElementById('explorer').hidden"):
                def hoch(i):
                    return b.js("Math.round(document.getElementById('%s').getBoundingClientRect().height)" % i)
                fl_vor, baum_vor = hoch("folienliste"), hoch("baum")
                b.js("document.getElementById('b-baum-klapp').click()")
                b.ruhe(0.2)
                pruefe("Projekt zugeklappt: der Baum ist weg, die Folien bekommen seinen Platz",
                       hoch("baum") == 0 and hoch("folienliste") > fl_vor + 20 and
                       b.js("document.getElementById('b-baum-klapp').getAttribute('aria-expanded')") == "false",
                       (fl_vor, hoch("folienliste")))
                b.js("document.getElementById('b-baum-klapp').click(); document.getElementById('b-folien-klapp').click()")
                b.ruhe(0.2)
                pruefe("Folien zugeklappt: die Liste ist weg, der Baum darf hoeher werden",
                       hoch("folienliste") == 0 and hoch("baum") >= baum_vor and
                       b.js("localStorage.getItem('slidewright.klapp.folien')") == "1", (baum_vor, hoch("baum")))
                b.js("document.getElementById('b-folien-klapp').click()")
                b.ruhe(0.2)
                pruefe("... wieder auf: wie vorher", hoch("folienliste") == fl_vor and hoch("baum") == baum_vor,
                       (hoch("folienliste"), hoch("baum")))
            else:
                pruefe("der Projektbaum steht in der Leiste", False)
            raum = b.js("Math.round(document.getElementById('raum').getBoundingClientRect().height)")
            pruefe("das Band laesst den Leisten mindestens 340 px", raum >= 338, raum)
            pruefe("rechts: der Kopf bleibt beim Scrollen stehen",
                   b.js("(function(){var f=document.getElementById('felder'); f.scrollTop = 99999;"
                        "var k=f.querySelector('.spaltenkopf').getBoundingClientRect(), r=f.getBoundingClientRect();"
                        "var ok = f.scrollTop > 0 && k.top >= r.top - 1 && k.top <= r.top + 2; f.scrollTop = 0; return ok;})()"))

            def breite(seite):
                return b.js("Math.round(document.getElementById('%s').getBoundingClientRect().width)"
                            % ("liste" if seite == "links" else "felder"))

            def quer(seite, dx, schritte=6):
                r = b.js("(function(){var r=document.getElementById('%sgriff').getBoundingClientRect();"
                         "return [r.left + r.width / 2, r.top + r.height / 2];})()" % seite)
                x, y = r
                maus(b, "mouseMoved", x, y)
                maus(b, "mousePressed", x, y)
                for i in range(1, schritte + 1):
                    maus(b, "mouseMoved", x + dx * i / schritte, y)
                    b.ruhe(0.03)
                maus(b, "mouseReleased", x + dx, y)
                b.ruhe(0.3)

            l0, r0 = breite("links"), breite("rechts")
            quer("links", 80)
            nahe("links nach rechts gezogen: die linke Leiste wird breiter", breite("links"), l0 + 80, 3)
            quer("rechts", -60)
            nahe("rechts nach links gezogen: die rechte Leiste wird breiter", breite("rechts"), r0 + 60, 3)
            pruefe("... gemerkt", b.js("localStorage.getItem('slidewright.breite.links')") == str(breite("links")) and
                   b.js("localStorage.getItem('slidewright.breite.rechts')") == str(breite("rechts")))
            quer("links", -900)
            nahe("nie schmaler als 180", breite("links"), 180, 1)
            quer("rechts", -2000)
            mitte = b.js("Math.round(document.getElementById('buehne').getBoundingClientRect().width)")
            pruefe("nie so breit, dass von der Buehne weniger als 360 bleibt", mitte >= 358, mitte)
            b.js("document.getElementById('rechtsgriff').dispatchEvent(new MouseEvent('dblclick', {bubbles: true}))")
            b.ruhe(0.3)
            nahe("Doppelklick: wieder die Vorgabe", breite("rechts"), 300, 1)
            b.js("document.getElementById('linksgriff').focus()")
            vor = breite("links")
            b.ruf("Input.dispatchKeyEvent", type="keyDown", key="ArrowRight", code="ArrowRight",
                  windowsVirtualKeyCode=39)
            b.ruf("Input.dispatchKeyEvent", type="keyUp", key="ArrowRight")
            b.ruhe(0.2)
            nahe("Pfeiltaste: 16 px breiter", breite("links"), vor + 16, 1)
            b.ruf("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter", windowsVirtualKeyCode=13)
            b.ruf("Input.dispatchKeyEvent", type="keyUp", key="Enter")
            b.ruhe(0.3)
            pruefe("Enter klappt die Leiste ein, der Griff verschwindet mit",
                   b.js("document.body.classList.contains('linkszu') && "
                        "document.getElementById('linksgriff').offsetWidth === 0"))
            b.js("document.getElementById('b-links-auf').click()")
            b.ruhe(0.3)
            pruefe("... und wieder auf: mit der gemerkten Breite", breite("links") == vor + 16, breite("links"))
            b.oeffnen(adresse)
            b.warte("document.querySelectorAll('#folienliste li').length > 0", 20)
            b.ruhe(0.8)
            pruefe("nach dem Neuladen: dieselbe Breite", breite("links") == vor + 16, breite("links"))

            bild = os.path.join(tempfile.gettempdir(), "slidewright-leiste.png")
            b.ruhe(0.4)
            ziehen(b, 200)
            x, y = griff(b)
            maus(b, "mouseMoved", x, y)
            b.ruhe(0.3)
            b.bild(bild)
            print("     Bild: " + bild)

            pruefe("keine Ausnahme in der Werkstatt", not b.ausnahmen, b.ausnahmen)
    finally:
        dienst.kill()
        welt.weg()

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler
                          else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
