"""seite_bauen.py -- Die Projektseite (GitHub Pages) zusammensetzen.

    python werkzeug/seite_bauen.py [-o _site]

Was darin steht:
- seite/: Startseite (deutsch, en/ englisch), Stil (von Hand, ohne Netz)
- die Doku als eigene Seiten (erste-schritte.html, vortrag-bauen.html,
  aenderungen.html) und doku.html als Uebersicht - gesetzt beim Bauen mit
  werkstatt/ui/markdown.js (ueber werkzeug/doku_setzen.js und Node), damit
  der Text im HTML steht und nicht erst nach dem Laden per JavaScript
- galerie.html: jedes Bauteil auf einer Folie, als eine Datei exportiert -
  zum Ausprobieren im Browser, ohne Slidewright
- beispiel.html: die Vorlage als eine Datei
- sitemap.xml, robots.txt; Titel, Beschreibung, canonical, Open Graph und
  hreflang je Seite (Nutzer, 4. Dezember 2026: „sodass das Projekt in Google
  gefunden wird“)

Eine Bestaetigungsdatei der Google Search Console (google<code>.html) legt
man einfach nach seite/ - sie wird mitkopiert.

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

# Die Doku: Quelle, Seite, Titel, Beschreibung
DOKU = [
    ("docs/erste-schritte.md", "erste-schritte.html", "Erste Schritte",
     "Slidewright laden, ein Projekt öffnen und den ersten interaktiven Vortrag aus deinen Unterlagen "
     "bauen – mit KI, Schritt für Schritt, als eine HTML-Datei."),
    ("docs/vortrag-bauen.md", "vortrag-bauen.html", "Einen Vortrag bauen",
     "Wie ein Slidewright-Vortrag aufgebaut ist: Folien in folien.js, Schritte mit data-ab, Bauteile, "
     "Sprechzettel, Druck als PDF – von Hand oder mit dem Modell."),
    ("CHANGELOG.md", "aenderungen.html", "Änderungen",
     "Was sich in jeder Fassung von Slidewright geändert hat."),
]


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


def kopf(titel, beschreibung, adresse, tiefe="", hreflang=None, typ="website"):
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


def doku_seite(titel, beschreibung, name, inhalt, aktiv):
    nav = "\n".join('    <a href="%s"%s>%s</a>' % (s, ' aria-current="page"' if s == aktiv else "", html.escape(t))
                    for _, s, t, _ in DOKU)
    return """<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
%s
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:">
<link rel="stylesheet" href="seite.css">
</head>
<body>
<header class="kopf">
  <a class="marke" href="./"><span class="punkt" aria-hidden="true"></span>Slidewright</a>
  <nav>
    <a href="galerie.html">Bauteile</a>
    <a href="beispiel.html">Beispiel</a>
    <a href="doku.html">Doku</a>
    <a href="https://github.com/DavidBecht/slidewright">GitHub</a>
  </nav>
</header>
<div class="doku">
  <nav aria-label="Dokumente">
%s
  </nav>
  <article class="inhalt">
%s
  </article>
</div>
<footer class="fuss">
  <span>Slidewright · frei unter MIT-Lizenz</span>
  <a href="./">Start</a>
  <a href="en/">English</a>
  <a href="https://github.com/DavidBecht/slidewright">GitHub</a>
</footer>
%s
</body>
</html>
""" % (kopf(titel + " · Slidewright Doku", beschreibung, BASIS + name, typ="article"), nav, inhalt,
       '<script src="doku.js"></script>' if name == "doku.html" else "")


def doku_bauen(ziel):
    node, umgebung = node_finden()
    if not node:
        sys.exit("[seite] Node fehlt - die Doku wird mit werkstatt/ui/markdown.js gesetzt.")
    seiten = {q: s for q, s, _, _ in DOKU}
    with tempfile.TemporaryDirectory() as tmp:
        sj = os.path.join(tmp, "seiten.json")
        json.dump(seiten, open(sj, "w", encoding="utf-8"))
        for quelle, name, titel, beschreibung in DOKU:
            r = subprocess.run(node + [os.path.join(HIER, "doku_setzen.js"),
                                os.path.join(WURZEL, "werkstatt", "ui", "markdown.js"),
                                os.path.join(WURZEL, *quelle.split("/")), quelle, sj],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", env=umgebung)
            if r.returncode != 0 or "<h1" not in r.stdout:
                sys.exit("[seite] %s nicht gesetzt:\n%s" % (quelle, r.stderr[-1500:]))
            open(os.path.join(ziel, name), "w", encoding="utf-8").write(
                doku_seite(titel, beschreibung, name, r.stdout, name))
    # doku.html: die Uebersicht - und alte Adressen doku.html#vortrag-bauen.md
    # fuehrt doku.js auf ihre Seite
    liste = "\n".join('<li><a href="%s"><strong>%s</strong></a> – %s</li>' % (s, html.escape(t), html.escape(b))
                      for _, s, t, b in DOKU)
    inhalt = ('<h1>Doku</h1>\n<p>Alles, um mit Slidewright interaktive Vorträge aus deinen eigenen '
              'Unterlagen zu bauen.</p>\n<ul class="punkte">\n%s\n</ul>' % liste)
    open(os.path.join(ziel, "doku.html"), "w", encoding="utf-8").write(
        doku_seite("Übersicht", "Die Doku zu Slidewright: erste Schritte, Aufbau eines Vortrags, Änderungen.",
                   "doku.html", inhalt, ""))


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
    for p in ("index.html", os.path.join("en", "index.html")):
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
    for ordner, name, titel, beschreibung in (
            ("galerie", "galerie.html", "Interaktive Bauteile für Präsentationen zum Ausprobieren · Slidewright",
             "Automat, Zeitstrahl, Latenz, UML-Klassendiagramm, Bitfeld, Pipeline, Gitterwelt, neuronales Netz, "
             "Backpropagation, Q-Learning: interaktive Bauteile für Vorträge, direkt im Browser bedienbar."),
            ("vorlage", "beispiel.html", "Beispiel: ein interaktiver HTML-Vortrag · Slidewright",
             "Ein Beispielvortrag aus Slidewright als eine einzige HTML-Datei: Schritte, Diagramme, "
             "Sprechzettel, offline lauffähig.")):
        r = subprocess.run([sys.executable, os.path.join(WURZEL, "host", "lokal", "einzeldatei.py"),
                            os.path.join(WURZEL, ordner), "-o", os.path.join(ziel, name)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            sys.exit("[seite] %s nicht exportiert:\n%s" % (ordner, (r.stderr or r.stdout)[-1500:]))
        export_kopf(os.path.join(ziel, name), titel, beschreibung, name)
    heute = datetime.date.today().isoformat()
    adressen = ["", "en/", "doku.html"] + [s for _, s, _, _ in DOKU] + ["galerie.html", "beispiel.html"]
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
