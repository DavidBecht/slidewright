"""seite_bauen.py -- Die Projektseite (GitHub Pages) zusammensetzen.

    python werkzeug/seite_bauen.py [-o _site]

Englisch ist die Hauptsprache (Nutzer, 5. Dezember 2026: „die hauptsprache
soll nun auf englisch sein … github io mit oben im reiter sprachen und da
deutsch“), Deutsch steht unter de/. Jede Seite hat oben rechts den
Umschalter zur selben Seite in der anderen Sprache, dazu hreflang.

Was darin steht:
- seite/index.html (englisch), seite/de/index.html (deutsch), Stil - von Hand
- die Doku je Sprache als eigene Seiten, gesetzt beim Bauen mit
  werkstatt/ui/markdown.js (ueber werkzeug/doku_setzen.js und Node), damit
  der Text im HTML steht und nicht erst nach dem Laden per JavaScript:
    getting-started.html, building-a-talk.html, changelog.html, docs.html
    de/erste-schritte.html, de/vortrag-bauen.html, de/aenderungen.html, de/doku.html
- galerie.html: jedes Bauteil auf einer Folie, als eine Datei exportiert;
  beispiel.html: die Vorlage als eine Datei (beide mit deutschem Inhalt)
- Weiterleitungen von den alten Adressen (erste-schritte.html, doku.html,
  en/ …), damit Links und der Index von Google nicht ins Leere zeigen
- sitemap.xml, robots.txt; Titel, Beschreibung, canonical, Open Graph und
  hreflang je Seite (4. Dezember 2026: „sodass das Projekt in Google
  gefunden wird“)

Eine Bestaetigungsdatei der Google Search Console (google<code>.html) legt
man nach seite/ - sie wird mitkopiert.

Nur Standardbibliothek, dazu Node fuer die Doku (auf GitHub vorhanden,
lokal das aus VS Code wie bei js_pruefen.py).
"""

import argparse
import datetime
import html
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
BASIS = "https://davidbecht.github.io/slidewright/"
BILD = BASIS + "docs/bilder/werkstatt.png"

# Je Sprache: Praefix der Seiten, Beschriftungen der Leiste
SPRACHEN = {
    "en": {"ordner": "", "doku": "docs.html", "nav": ("Components", "Example", "Reference"),
           "anleitung": ("anleitung/en", "guide.html", "Tour",
                         "The Slidewright tour · what it can do and how to use it, to click through",
                         "Live components to operate, then click through the real workshop yourself: build a talk "
                         "from your material, point at a slide to change it, publish one file, create a worksheet."),
           "doku_titel": "Reference", "fuss": "Slidewright · free under the MIT license", "start": "Home",
           "uebersicht": ("Overview", "Docs for Slidewright: getting started, how a talk is built, changelog.",
                          "Everything you need to build interactive talks from your own material with Slidewright.")},
    "de": {"ordner": "de/", "doku": "doku.html", "nav": ("Bauteile", "Beispiel", "Referenz"),
           # Die Anleitung: ein Slidewright-Vortrag mit Bildern der echten Werkstatt (anleitung/de)
           "anleitung": ("anleitung/de", "anleitung.html", "Tour",
                         "Die Slidewright-Tour · was es kann und wie man es benutzt, zum Durchklicken",
                         "Echte Bauteile zum Bedienen, dann selbst durch die echte Werkstatt klicken: Vortrag aus "
                         "deinen Unterlagen bauen, auf eine Folie zeigen und ändern, eine Datei veröffentlichen, "
                         "ein Arbeitsblatt erzeugen."),
           "doku_titel": "Referenz", "fuss": "Slidewright · frei unter MIT-Lizenz", "start": "Start",
           "uebersicht": ("Übersicht", "Die Doku zu Slidewright: erste Schritte, Aufbau eines Vortrags, Änderungen.",
                          "Alles, um mit Slidewright interaktive Vorträge aus deinen eigenen Unterlagen zu bauen.")},
}

# Die Doku: Schluessel, je Sprache (Quelle, Seite, Titel, Beschreibung)
DOKU = [
    ("start", {
        "en": ("docs/en/getting-started.md", "getting-started.html", "Getting started",
               "Download Slidewright, open a project and build your first interactive talk from your own "
               "material – with AI, step by step, as one HTML file."),
        "de": ("docs/erste-schritte.md", "erste-schritte.html", "Erste Schritte",
               "Slidewright laden, ein Projekt öffnen und den ersten interaktiven Vortrag aus deinen Unterlagen "
               "bauen – mit KI, Schritt für Schritt, als eine HTML-Datei.")}),
    ("bauen", {
        "en": ("docs/en/building-a-talk.md", "building-a-talk.html", "Building a talk",
               "How a Slidewright talk is built: slides in folien.js, steps with data-ab, components, "
               "speaker notes, printing as PDF – by hand or with the model."),
        "de": ("docs/vortrag-bauen.md", "vortrag-bauen.html", "Einen Vortrag bauen",
               "Wie ein Slidewright-Vortrag aufgebaut ist: Folien in folien.js, Schritte mit data-ab, Bauteile, "
               "Sprechzettel, Druck als PDF – von Hand oder mit dem Modell.")}),
    ("blatt", {
        "en": ("docs/en/worksheets.md", "worksheets.html", "Worksheets",
               "Worksheets from a talk with Slidewright: task types, components on paper, a source for every "
               "task, answer sheet and student version as HTML and PDF."),
        "de": ("docs/arbeitsblaetter.md", "arbeitsblaetter.html", "Arbeitsblätter",
               "Arbeitsblätter aus einem Vortrag mit Slidewright: Aufgabentypen, Bauteile auf Papier, Quelle je "
               "Aufgabe, Lösungsblatt und Schülerfassung als HTML und PDF.")}),
    ("aenderungen", {
        "en": ("CHANGELOG.en.md", "changelog.html", "Changelog",
               "What changed in each version of Slidewright."),
        "de": ("CHANGELOG.md", "aenderungen.html", "Änderungen",
               "Was sich in jeder Fassung von Slidewright geändert hat.")}),
]

# Alte Adressen (bis 5. Dezember 2026 war Deutsch die Hauptsprache) -> neu
WEITER = {"erste-schritte.html": "de/erste-schritte.html", "vortrag-bauen.html": "de/vortrag-bauen.html",
          "aenderungen.html": "de/aenderungen.html", "doku.html": "de/doku.html", "en/index.html": "./"}


def _schreibbar_und_nochmal(funktion, pfad, _fehler):
    """Fuer rmtree: Schreibschutz (OneDrive, frueherer Bau) weg, noch einmal."""
    os.chmod(pfad, stat.S_IWRITE)
    funktion(pfad)


def version():
    t = open(os.path.join(WURZEL, "host", "lokal", "werkstatt.py"), encoding="utf-8").read()
    return re.search(r'^VERSION = "([^"]+)"', t, re.M).group(1)


def node_finden():
    """(Befehl als Liste, Umgebung) - wie js_pruefen.py: ein Node im PATH oder
    das aus VS Code (dann mit ELECTRON_RUN_AS_NODE)."""
    sys.path.insert(0, HIER)
    import js_pruefen
    voll, args, umgebung = js_pruefen.node_finden()
    if not voll:
        return None, None
    return [voll] + list(args or []), umgebung


def gegenstueck(sprache, seite):
    """Dieselbe Seite in der anderen Sprache - Pfad ab der Wurzel der Seite."""
    andere = "de" if sprache == "en" else "en"
    if seite in ("", "index.html"):
        return SPRACHEN[andere]["ordner"] or "./"
    if seite == (SPRACHEN[sprache].get("anleitung") or (0, None))[1]:
        # Noch keine Anleitung in der anderen Sprache: dort die Doku
        a = SPRACHEN[andere].get("anleitung")
        return SPRACHEN[andere]["ordner"] + (a[1] if a else SPRACHEN[andere]["doku"])
    if seite == SPRACHEN[sprache]["doku"]:
        return SPRACHEN[andere]["ordner"] + SPRACHEN[andere]["doku"]
    for _, je in DOKU:
        if je[sprache][1] == seite:
            return SPRACHEN[andere]["ordner"] + je[andere][1]
    return SPRACHEN[andere]["ordner"] or "./"


def kopf(titel, beschreibung, adresse, hreflang=None, typ="website"):
    """Die Zeilen im <head>, die Suchmaschinen und Link-Vorschauen lesen."""
    e = html.escape
    z = ['<title>%s</title>' % e(titel),
         '<meta name="description" content="%s">' % e(beschreibung),
         '<link rel="canonical" href="%s">' % e(adresse),
         '<meta property="og:type" content="%s">' % typ,
         '<meta property="og:site_name" content="Slidewright">',
         '<meta property="og:title" content="%s">' % e(titel),
         '<meta property="og:description" content="%s">' % e(beschreibung),
         '<meta property="og:url" content="%s">' % e(adresse),
         '<meta property="og:image" content="%s">' % BILD,
         '<meta name="twitter:card" content="summary_large_image">']
    for sprache, ziel in (hreflang or []):
        z.append('<link rel="alternate" hreflang="%s" href="%s">' % (sprache, e(ziel)))
    return "\n".join(z)


def sprachwahl(sprache, seite, zurueck):
    """Der Umschalter oben rechts: die Sprache dieser Seite markiert, die andere verlinkt."""
    andere = "de" if sprache == "en" else "en"
    ziel = zurueck + gegenstueck(sprache, seite)
    namen = {"en": "English", "de": "Deutsch"}
    teile = []
    for s in ("en", "de"):
        if s == sprache:
            teile.append('<span aria-current="true" lang="%s">%s</span>' % (s, namen[s]))
        else:
            teile.append('<a href="%s" hreflang="%s" lang="%s">%s</a>' % (html.escape(ziel), andere, andere, namen[s]))
    label = "Language" if sprache == "en" else "Sprache"
    return '<span class="sprachwahl" aria-label="%s">%s</span>' % (label, " | ".join(teile))


def leiste(sprache, seite, zurueck):
    s = SPRACHEN[sprache]
    return """<header class="kopf">
  <a class="marke" href="%s"><span class="punkt" aria-hidden="true"></span>Slidewright</a>
  <nav>
    <a href="%sgalerie.html">%s</a>
    <a href="%sbeispiel.html">%s</a>
    %s<a href="%s%s">%s</a>
    <a href="https://github.com/DavidBecht/slidewright">GitHub</a>
    %s
  </nav>
</header>""" % (zurueck + (s["ordner"] or "./"), zurueck, s["nav"][0], zurueck, s["nav"][1],
                '<a href="%s%s">%s</a>\n    ' % (zurueck + s["ordner"], s["anleitung"][1], s["anleitung"][2])
                if s.get("anleitung") else "",
                zurueck + s["ordner"], s["doku"], s["nav"][2], sprachwahl(sprache, seite, zurueck))


def hreflang_paar(sprache, seite):
    hier = BASIS + SPRACHEN[sprache]["ordner"] + seite
    dort = BASIS + gegenstueck(sprache, seite).lstrip("./") if gegenstueck(sprache, seite) != "./" else BASIS
    en, de = (hier, dort) if sprache == "en" else (dort, hier)
    return [("en", en), ("de", de), ("x-default", en)]


def doku_seite(sprache, titel, beschreibung, seite, inhalt):
    s = SPRACHEN[sprache]
    zurueck = "../" if s["ordner"] else ""
    nav = "\n".join('    <a href="%s"%s>%s</a>' % (je[sprache][1], ' aria-current="page"' if je[sprache][1] == seite else "",
                                                  html.escape(je[sprache][2])) for _, je in DOKU)
    return """<!doctype html>
<html lang="%s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
%s
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:">
<link rel="stylesheet" href="%sseite.css">
</head>
<body>
%s
<div class="doku">
  <nav aria-label="%s">
%s
  </nav>
  <article class="inhalt">
%s
  </article>
</div>
<footer class="fuss">
  <span>%s</span>
  <a href="%s">%s</a>
  <a href="https://github.com/DavidBecht/slidewright">GitHub</a>
</footer>
</body>
</html>
""" % (sprache, kopf(titel + " · Slidewright " + s["doku_titel"], beschreibung, BASIS + s["ordner"] + seite,
                     hreflang_paar(sprache, seite), typ="article"),
       zurueck, leiste(sprache, seite, zurueck), s["doku_titel"], nav, inhalt, s["fuss"],
       zurueck + (s["ordner"] or "./"), s["start"])


def doku_bauen(ziel):
    node, umgebung = node_finden()
    if not node:
        sys.exit("[seite] Node fehlt - die Doku wird mit werkstatt/ui/markdown.js gesetzt.")
    for sprache, s in SPRACHEN.items():
        os.makedirs(os.path.join(ziel, s["ordner"] or "."), exist_ok=True)
        # Links auf Dokumente derselben Sprache bleiben auf der Seite
        seiten = {je[sprache][0]: je[sprache][1] for _, je in DOKU}
        bild_vor = "../" if s["ordner"] else ""
        with tempfile.TemporaryDirectory() as tmp:
            sj = os.path.join(tmp, "seiten.json")
            json.dump(seiten, open(sj, "w", encoding="utf-8"))
            for _, je in DOKU:
                quelle, name, titel, beschreibung = je[sprache]
                r = subprocess.run(node + [os.path.join(HIER, "doku_setzen.js"),
                                           os.path.join(WURZEL, "werkstatt", "ui", "markdown.js"),
                                           os.path.join(WURZEL, *quelle.split("/")), quelle, sj, bild_vor],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace", env=umgebung)
                if r.returncode != 0 or "<h1" not in r.stdout:
                    sys.exit("[seite] %s nicht gesetzt:\n%s" % (quelle, r.stderr[-1500:]))
                open(os.path.join(ziel, s["ordner"], name), "w", encoding="utf-8").write(
                    doku_seite(sprache, titel, beschreibung, name, r.stdout))
        t, b, text = s["uebersicht"]
        liste = "\n".join('<li><a href="%s"><strong>%s</strong></a> – %s</li>' % (
            je[sprache][1], html.escape(je[sprache][2]), html.escape(je[sprache][3])) for _, je in DOKU)
        inhalt = '<h1>%s</h1>\n<p>%s</p>\n<ul class="punkte">\n%s\n</ul>' % (s["doku_titel"], html.escape(text), liste)
        open(os.path.join(ziel, s["ordner"], s["doku"]), "w", encoding="utf-8").write(
            doku_seite(sprache, t, b, s["doku"], inhalt))


def weiterleitung(ziel, alt, neu):
    """Eine alte Adresse fuehrt zur neuen: meta refresh und canonical - ohne
    Skript; doku.html behaelt doku.js fuer die Anker von frueher."""
    tiefe = alt.count("/")
    rel = "../" * tiefe + (neu if neu != "./" else "")
    rel = rel or "./"
    skript = '<script src="doku.js"></script>\n' if alt == "doku.html" else ""
    pfad = os.path.join(ziel, *alt.split("/"))
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    open(pfad, "w", encoding="utf-8").write(
        '<!doctype html>\n<html lang="de">\n<head>\n<meta charset="utf-8">\n<title>Slidewright</title>\n'
        '<meta name="robots" content="noindex">\n<link rel="canonical" href="%s">\n'
        '<meta http-equiv="refresh" content="0; url=%s">\n%s</head>\n<body><p><a href="%s">%s</a></p></body>\n</html>\n'
        % (BASIS + (neu if neu != "./" else ""), rel, skript, rel, rel))


def export_kopf(pfad, titel, beschreibung, name):
    """Galerie und Beispiel sind exportierte Vortraege - Titel und
    Beschreibung fuer die Suche dazusetzen (nur auf der Seite, der Export
    selbst bleibt, wie er ist)."""
    t = open(pfad, encoding="utf-8").read()
    t, n = re.subn(r"<title>[^<]*</title>", lambda _m: kopf(titel, beschreibung, BASIS + name), t, count=1)
    if n != 1:
        sys.exit("[seite] %s: kein <title> gefunden" % name)
    open(pfad, "w", encoding="utf-8").write(t)


def platzhalter(pfad, werte):
    t = open(pfad, encoding="utf-8").read()
    for k, v in werte.items():
        t = t.replace("%" + k + "%", v)
    if re.search(r"%[A-Z]+%", t):
        sys.exit("[seite] %s: Platzhalter uebrig" % pfad)
    open(pfad, "w", encoding="utf-8").write(t)


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("-o", "--ziel", default=os.path.join(WURZEL, "_site"))
    ziel = os.path.abspath(a.parse_args().ziel)
    if os.path.isdir(ziel):
        shutil.rmtree(ziel, onexc=_schreibbar_und_nochmal)
    shutil.copytree(os.path.join(WURZEL, "seite"), ziel, copy_function=shutil.copyfile)
    werte = {"VERSION": version()}
    for p in ("index.html", os.path.join("de", "index.html")):
        platzhalter(os.path.join(ziel, p), werte)
    bilder = os.path.join(WURZEL, "docs", "bilder")
    if os.path.isdir(bilder):
        # Datei fuer Datei: copytree uebernaehme den Schreibschutz, den
        # OneDrive auf Ordner setzt - der naechste Bau scheiterte am Loeschen
        os.makedirs(os.path.join(ziel, "docs", "bilder"))
        for n in sorted(os.listdir(bilder)):
            if n.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                shutil.copyfile(os.path.join(bilder, n), os.path.join(ziel, "docs", "bilder", n))
    doku_bauen(ziel)
    adressen_anleitung = []
    for alt, neu in WEITER.items():
        weiterleitung(ziel, alt, neu)
    for ordner, name, titel, beschreibung in (
            ("galerie", "galerie.html", "Interactive components for presentations to try out · Slidewright",
             "State machine, timeline, latency, UML class diagram, bit field, pipeline, grid world, neural "
             "network, backpropagation, Q-learning, SQL query: interactive components for talks, to operate "
             "right in the browser (slides in German)."),
            ("vorlage", "beispiel.html", "Example: an interactive HTML talk · Slidewright",
             "An example talk from Slidewright as one single HTML file: steps, diagrams, speaker notes, "
             "runs offline (in German).")):
        r = subprocess.run([sys.executable, os.path.join(WURZEL, "host", "lokal", "einzeldatei.py"),
                            os.path.join(WURZEL, ordner), "-o", os.path.join(ziel, name)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            sys.exit("[seite] %s nicht exportiert:\n%s" % (ordner, (r.stderr or r.stdout)[-1500:]))
        export_kopf(os.path.join(ziel, name), titel, beschreibung, name)
    for sprache, s in SPRACHEN.items():
        if not s.get("anleitung"):
            continue
        quelle, name, _, titel, beschreibung = s["anleitung"]
        pfad = os.path.join(ziel, s["ordner"], name)
        r = subprocess.run([sys.executable, os.path.join(WURZEL, "host", "lokal", "einzeldatei.py"),
                            os.path.join(WURZEL, *quelle.split("/")), "-o", pfad],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            sys.exit("[seite] %s nicht exportiert:\n%s" % (quelle, (r.stderr or r.stdout)[-1500:]))
        export_kopf(pfad, titel, beschreibung, s["ordner"] + name)
        adressen_anleitung.append(s["ordner"] + name)
    heute = datetime.date.today().isoformat()
    adressen = ["", "de/"] + adressen_anleitung
    for sprache, s in SPRACHEN.items():
        adressen += [s["ordner"] + s["doku"]] + [s["ordner"] + je[sprache][1] for _, je in DOKU]
    adressen += ["galerie.html", "beispiel.html"]
    open(os.path.join(ziel, "sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        "".join("  <url><loc>%s%s</loc><lastmod>%s</lastmod></url>\n" % (BASIS, s, heute) for s in adressen) +
        "</urlset>\n")
    open(os.path.join(ziel, "robots.txt"), "w", encoding="utf-8").write(
        "User-agent: *\nAllow: /\n\nSitemap: %ssitemap.xml\n" % BASIS)
    open(os.path.join(ziel, ".nojekyll"), "w").close()
    print("[seite] " + ziel)
    for ordner, _, namen in sorted(os.walk(ziel)):
        for n in sorted(namen):
            p = os.path.join(ordner, n)
            print("  %-34s %8d" % (os.path.relpath(p, ziel).replace(os.sep, "/"), os.path.getsize(p)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
