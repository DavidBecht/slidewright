"""pruefe_sprache.py -- Die Sprache der Oberflaeche (4. Dezember 2026).

    python werkstatt/test/pruefe_sprache.py

- werkzeug/texte_pruefen.py: beide Dateien gueltig, HTML und de.js gleich,
  jedes T('…') hat einen Text, Platzhalter und Marken gleich.
- Der Dienst (echt, eigener Benutzerordner): ohne Einstellung im
  Pruefmodus Deutsch, sprache = en / de / auto ueber /api/einstellungen,
  Unsinn abgelehnt, die Adressen tragen die Sprache.
- Die Oberflaeche in Chrome: auf Englisch die Knoepfe, Platzhalter,
  Tooltips und Texte aus dem Code englisch, <html lang="en">; auf Deutsch
  wie bisher. Keine Ausnahme in der Konsole.

Rueckgabewert 0: alles bestanden.
"""

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))
from cdp import Browser                                       # noqa: E402

FEHLER = []


def pruefe(name, ist, soll=True):
    ok = ist == soll
    print(("OK   " if ok else "FEHL ") + name + ("" if ok else "  -> %r" % (ist,)))
    if not ok:
        FEHLER.append(name)


def starten(profil, projekt):
    umg = dict(os.environ, APPDATA=profil, PYTHONIOENCODING="utf-8")
    d = subprocess.Popen([sys.executable, "-u", os.path.join(WURZEL, "host", "lokal", "werkstatt.py"), projekt,
                          "--kein-fenster", "--pruefmodus"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", env=umg)
    for _ in range(80):
        m = re.search(r"\[werkstatt\] (http://127\.0\.0\.1:\d+/\S+)", d.stdout.readline() or "")
        if m:
            return d, m.group(1)
    d.kill()
    raise RuntimeError("Der Dienst hat keine Adresse genannt.")


def api(adresse, pfad, daten=None):
    basis, t = adresse.split("/werkstatt/")[0], re.search(r"[?&]t=([^&]+)", adresse).group(1)
    rq = urllib.request.Request(basis + "/api/" + pfad + "?t=" + t,
                                data=json.dumps(daten).encode() if daten is not None else None,
                                headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(rq) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, None


def oberflaeche(b, adresse):
    b.oeffnen(adresse)
    b.warte("document.querySelectorAll('#folienliste li').length > 0", 40)
    # Auf die Vorschau warten, nicht auf die Uhr: die Schrittanzeige kommt mit ihrer ersten Meldung
    b.warte("/\d/.test(document.getElementById('schrittanzeige').textContent)", 40)
    return b.js("""(function () {
      function t(s) { var e = document.querySelector(s); return e ? e.textContent.trim() : null; }
      return { lang: document.documentElement.lang, senden: t('#b-chat'), export: t('#b-export'),
               platz: document.getElementById('chateingabe').placeholder,
               titel: document.getElementById('b-praesentieren').title,
               schritt: t('#schrittanzeige'), liste: t('#listehinweis'),
               verbindung: t('#verbindungsfeld h2'), sprache: window.SPRACHE };
    })()""")


def main():
    print("== Die beiden Dateien")
    r = subprocess.run([sys.executable, os.path.join(WURZEL, "werkzeug", "texte_pruefen.py")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    print("   " + "\n   ".join(r.stdout.strip().splitlines()[-3:]))
    pruefe("texte_pruefen.py: alles stimmt", r.returncode, 0)

    tmp = tempfile.mkdtemp(prefix="sw-sprache-")
    try:
        profil = os.path.join(tmp, "profil")
        os.makedirs(profil)
        projekt = os.path.join(tmp, "Kurs", "vortraege", "Probe")
        shutil.copytree(os.path.join(WURZEL, "vorlage"), projekt,
                        ignore=shutil.ignore_patterns(".slidewright", "werkstatt.json"))
        dienst, adresse = starten(profil, projekt)
        try:
            print("== Der Dienst")
            pruefe("ohne Einstellung im Pruefmodus: Deutsch in der Adresse", "&sprache=de" in adresse, True)
            st, g = api(adresse, "einstellungen")
            pruefe("Einstellungen nennen sprache und sprache_jetzt", (g or {}).get("sprache"), "auto")
            pruefe("... sprache_jetzt de", (g or {}).get("sprache_jetzt"), "de")
            st, g = api(adresse, "einstellungen", {"sprache": "fr"})
            pruefe("eine unbekannte Sprache: abgelehnt", st, 400)
            st, g = api(adresse, "einstellungen", {"sprache": ["en"]})
            pruefe("eine Liste statt einer Sprache: abgelehnt", st, 400)
            st, g = api(adresse, "einstellungen", {"sprache": "en"})
            pruefe("sprache en: gespeichert", ((g or {}).get("sprache"), (g or {}).get("sprache_jetzt")), ("en", "en"))
            gemerkt = json.load(io.open(os.path.join(profil, "Slidewright", "einstellungen.json"), encoding="utf-8"))
            pruefe("... im Benutzerordner gemerkt", gemerkt.get("sprache"), "en")
            st, r = api(adresse, "reiter")
            pruefe("die Adressen der Reiter tragen die neue Sprache",
                   bool(r) and all("&sprache=en" in x["adresse"] for x in r["reiter"]) and "&sprache=en" in r["start"],
                   True)
            with Browser(1400, 900) as b:
                print("== Die Oberflaeche auf Englisch")
                o = oberflaeche(b, adresse.replace("&sprache=de", "&sprache=en"))
                pruefe("html lang en, SPRACHE en", (o["lang"], o["sprache"]), ("en", "en"))
                pruefe("Knopf aus dem HTML englisch", o["export"], "Publish")
                pruefe("Knopf, den der Code setzt, englisch", o["senden"], "Send")
                pruefe("Platzhalter englisch", o["platz"], "What should change?")
                pruefe("Tooltip englisch", o["titel"].startswith("Present: the stage alone"), True)
                pruefe("Schrittanzeige aus dem Code mit Werten", (o["schritt"] or "")[:10], "Slide 1 / ")
                pruefe("Hinweis unter der Folienliste", o["liste"], "Arrows move the slide, ✕ deletes it.")
                pruefe("Blatt im HTML (versteckt) auch englisch", o["verbindung"], "Connection to the model")
                pruefe("keine Ausnahme in der Seite", b.js("window.__fehler || null"), None)
                print("== Zurueck auf Deutsch")
                st, g = api(adresse, "einstellungen", {"sprache": "auto"})
                pruefe("auto: Einstellung weg, im Pruefmodus Deutsch",
                       ((g or {}).get("sprache"), (g or {}).get("sprache_jetzt")), ("auto", "de"))
                o = oberflaeche(b, adresse)
                pruefe("Deutsch wie bisher",
                       (o["lang"], o["export"], o["senden"], o["platz"], (o["schritt"] or "")[:7]),
                       ("de", "Veröffentlichen", "Senden", "Was soll geändert werden?", "Folie 1"))
                o = oberflaeche(b, adresse.replace("&sprache=de", "&sprache=xx"))
                pruefe("eine Sprache ohne Datei: Deutsch als Rueckfall, kein Name statt Text",
                       (o["export"], o["senden"]), ("Veröffentlichen", "Senden"))
        finally:
            dienst.kill()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not FEHLER else "%d FEHL" % len(FEHLER)))
    return 1 if FEHLER else 0


if __name__ == "__main__":
    sys.exit(main())
