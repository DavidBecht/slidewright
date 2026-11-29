"""einzeldatei.py -- Ein Vortrag als eine einzige .html-Datei.

    python host/lokal/einzeldatei.py <vortragsordner> [-o ziel.html]

Liest die index.html eines Vortrags und bettet ein, was sie laedt:
Stylesheets (kern/stil.css, eigen.css) als <style>, Skripte (helfer.js,
bilder.js, folien.js, vortrag.js) als <script>, in derselben Reihenfolge.
Heraus kommt eine Datei, die per Doppelklick und offline laeuft (Regel 2)
und sich per Mail, Moodle oder Stick weitergeben laesst.

Was nicht mitgeht: alles aus der Werkstatt. Der Export liest nur, was die
index.html selbst laedt - kein werkstatt.json, kein .slidewright/, keine
Unterlagen, kein Chat. Verweise ins Netz (Webschriften) werden entfernt
und genannt: Eine veroeffentlichte Datei soll beim Oeffnen niemanden
fragen. Der Lizenzhinweis in den Koepfen von kern/ bleibt, wie MIT es
verlangt.

Gelesen wird nur aus dem Vortragsordner und aus dem kern/ daneben. Eine
index.html, die anderswo Dateien laedt, wird abgelehnt statt still
ausgeliefert.

Nur Ausgabe: Bearbeitet wird weiter folien.js, die exportierte Datei wird
nie zurueckgelesen. Kein Netz, keine fremde Bibliothek. Die Werkstatt legt
sie neben die index.html (ablage.veroeffentlichen, 29. November 2026);
ueberschrieben wird dort nur eine Datei, die mit MARKE beginnt.
"""

import html
import os
import re
import sys

# Was eine index.html nachladen darf, damit der Export es einbetten kann
ENDUNGEN = (".js", ".css")
GROESSE_MAX = 20 * 1024 * 1024        # je Datei - ein Vortrag ist Text


# Erkennungszeichen einer Datei, die Slidewright selbst erzeugt hat - nur
# eine solche ueberschreibt ablage.veroeffentlichen
MARKE = "<!-- Slidewright: ein Vortrag als eine Datei."


class ExportFehler(Exception):
    """Mit einem Satz, den die Oberflaeche zeigen darf."""


def _unterhalb(pfad, basis):
    pfad = os.path.normcase(os.path.realpath(pfad))
    basis = os.path.normcase(os.path.realpath(basis))
    return pfad == basis or pfad.startswith(basis.rstrip(os.sep) + os.sep)


def _lesen_erlaubt(ordner, rel):
    """Der Pfad einer eingebetteten Datei - oder ExportFehler.

    Erlaubt: unterhalb des Vortragsordners, oder unterhalb von ../kern/.
    Nur .js und .css, keine Punktdateien, nichts Absolutes, kein Netz."""
    if re.match(r"^[a-z][a-z0-9+.-]*:", rel, re.I) or rel.startswith("//"):
        raise ExportFehler("Verweis ins Netz: " + rel)
    sauber = rel.split("?")[0].split("#")[0]
    if not sauber.lower().endswith(ENDUNGEN):
        raise ExportFehler("Nur .js und .css lassen sich einbetten: " + rel)
    if os.path.isabs(sauber) or sauber.startswith(("/", "\\")):
        raise ExportFehler("Absoluter Pfad: " + rel)
    teile = sauber.replace("\\", "/").split("/")
    if any(t.startswith(".") and t != ".." for t in teile):
        raise ExportFehler("Punktdatei oder -ordner: " + rel)
    voll = os.path.normpath(os.path.join(ordner, sauber))
    kern = os.path.join(os.path.dirname(os.path.abspath(ordner)), "kern")
    if not (_unterhalb(voll, ordner) or _unterhalb(voll, kern)):
        raise ExportFehler("Liegt ausserhalb von Vortrag und kern/: " + rel)
    if not os.path.isfile(voll):
        raise ExportFehler("Datei fehlt: " + rel)
    if os.path.getsize(voll) > GROESSE_MAX:
        raise ExportFehler("Zu gross zum Einbetten: " + rel)
    return voll


def _text(pfad):
    with open(pfad, encoding="utf-8", newline="") as f:
        return f.read()


def _als_skript(code):
    """JavaScript, das sicher zwischen <script> und </script> steht.

    `</script` beendete den Block mitten im Code, `<!--` schaltete den
    Parser in einen Sonderzustand. `<\\/` und `<\\!--` bedeuten in einer
    Zeichenkette, einem regulaeren Ausdruck und einem Kommentar dasselbe."""
    code = re.sub(r"</(script)", r"<\\/\1", code, flags=re.I)
    return code.replace("<!--", "<\\!--")


def _als_stil(css):
    return re.sub(r"</(style)", r"<\\/\1", css, flags=re.I)


# Die Vortraege laden ihre Skripte mit document.write, damit die Adresszeile
# (?w=Zeitstempel) mitwandert - siehe die index.html der Vorlage. Erkannt
# wird genau dieses Muster: eine Liste von Pfaden, dann forEach + write.
LADER = re.compile(
    r"<script>\s*\(function\s*\(\)\s*\{\s*var\s+q\s*=\s*location\.search;\s*"
    r"\[(?P<liste>[^\]<]{0,4000})\]\s*\.forEach\(function\s*\(d\)\s*\{\s*"
    r"document\.write\([^;]{0,400}\);\s*\}\);\s*\}\)\(\);\s*</script>",
    re.S)
SKRIPT_SRC = re.compile(r"<script\b[^>]*\bsrc\s*=\s*([\"'])(?P<src>[^\"']+)\1[^>]*>\s*</script>", re.I)
LINK = re.compile(r"<link\b[^>]*>", re.I)
ATTR = re.compile(r"""([a-zA-Z-]+)\s*=\s*(["'])(.*?)\2""", re.S)


def bauen(ordner):
    """Baut die eine Datei. Liefert {html, name, eingebettet, entfernt}.

    eingebettet: die Dateien in der Reihenfolge, in der sie eingesetzt wurden
    entfernt: Verweise ins Netz, die herausgenommen wurden (Webschriften)
    """
    ordner = os.path.abspath(ordner)
    index = os.path.join(ordner, "index.html")
    if not os.path.isfile(index):
        raise ExportFehler("Kein Vortrag (keine index.html).")
    seite = _text(index)
    eingebettet = []
    entfernt = []

    # 1 · Stylesheets und Verweise ins Netz
    def link_ersetzen(m):
        tag = m.group(0)
        attr = {a.lower(): w for a, _, w in ATTR.findall(tag)}
        rel = attr.get("rel", "").lower()
        href = html.unescape(attr.get("href", ""))
        if re.match(r"^(https?:)?//", href, re.I):
            if href not in entfernt:
                entfernt.append(href)
            return ""
        if "stylesheet" in rel:
            pfad = _lesen_erlaubt(ordner, href)
            eingebettet.append(href)
            return "<style>/* " + href + " */\n" + _als_stil(_text(pfad)) + "\n</style>"
        if rel in ("icon", "shortcut icon", "apple-touch-icon", "manifest", "preload", "prefetch"):
            raise ExportFehler("Diese index.html verweist auf eine Datei, die der Export "
                               "nicht einbettet (" + rel + "): " + href)
        return tag
    seite = LINK.sub(link_ersetzen, seite)

    # 2 · Skripte: der Lader mit document.write, und schlichte <script src>
    def skripte(liste):
        aus = []
        for rel in liste:
            pfad = _lesen_erlaubt(ordner, rel)
            eingebettet.append(rel)
            aus.append("<script>/* " + rel + " */\n" + _als_skript(_text(pfad)) + "\n</script>")
        return "\n".join(aus)

    def lader_ersetzen(m):
        liste = re.findall(r"""['"]([^'"]+)['"]""", m.group("liste"))
        if not liste:
            raise ExportFehler("Der Skript-Lader der index.html nennt keine Dateien.")
        return skripte(liste)
    seite, n_lader = LADER.subn(lader_ersetzen, seite)

    def src_ersetzen(m):
        src = html.unescape(m.group("src"))
        if re.match(r"^(https?:)?//", src, re.I):
            if src not in entfernt:
                entfernt.append(src)
            return ""
        return skripte([src])
    seite = SKRIPT_SRC.sub(src_ersetzen, seite)

    # Was jetzt noch nachladen will, kennt der Export nicht - lieber
    # ablehnen als eine Datei ausgeben, die beim Oeffnen leer bleibt
    rest = re.sub(r"<script>/\* [^*]+ \*/.*?</script>", "", seite, flags=re.S)
    if re.search(r"document\.write\([^)]*<script|<script\b[^>]*\bsrc\s*=", rest, re.I):
        raise ExportFehler("Diese index.html laedt Skripte auf eine Weise, die der Export "
                           "nicht kennt. Erwartet: <script src> oder der Lader der Vorlage.")
    if not eingebettet:
        raise ExportFehler("Die index.html laedt keine Dateien - nichts einzubetten.")
    if re.search(r"""\b(src|href)\s*=\s*["'](?!#|data:|javascript:void)[^"']+["']""",
                 re.sub(r"<(script|style)>.*?</\1>", "", seite, flags=re.S), re.I):
        raise ExportFehler("Die index.html verweist noch auf eine Datei (src/href), die "
                           "der Export nicht einbettet.")

    # 3 · Kein Pfad dieses Rechners darf in der Datei stehen
    for verraeter in {ordner, os.path.dirname(ordner), os.path.expanduser("~")}:
        for form in {verraeter, verraeter.replace("\\", "/"), verraeter.replace("\\", "\\\\")}:
            if len(form) > 3 and form in seite:
                raise ExportFehler("In einer der Dateien steht ein Pfad dieses Rechners - "
                                   "der wuerde mit veroeffentlicht.")

    kopf = (MARKE + " Erzeugt aus "
            + os.path.basename(ordner) + "/index.html. Bearbeitet wird die folien.js "
            "im Vortragsordner, nicht diese Datei. -->\n")
    seite = re.sub(r"(<!doctype html>\s*)", lambda m: m.group(1) + kopf, seite, count=1, flags=re.I) \
        if re.match(r"\s*<!doctype", seite, re.I) else kopf + seite
    return {"html": seite, "name": os.path.basename(ordner) + ".html",
            "eingebettet": eingebettet, "entfernt": entfernt}


def main():
    import argparse
    a = argparse.ArgumentParser(description="Ein Vortrag als eine .html-Datei.")
    a.add_argument("ordner")
    a.add_argument("-o", "--ziel")
    args = a.parse_args()
    try:
        e = bauen(args.ordner)
    except ExportFehler as f:
        sys.exit("[einzeldatei] " + str(f))
    ziel = args.ziel or os.path.join(os.getcwd(), e["name"])
    with open(ziel, "w", encoding="utf-8", newline="") as f:
        f.write(e["html"])
    print("[einzeldatei] %s (%d KB)" % (ziel, (len(e["html"].encode("utf-8")) + 1023) // 1024))
    print("[einzeldatei] eingebettet: " + ", ".join(e["eingebettet"]))
    for u in e["entfernt"]:
        print("[einzeldatei] entfernt (Netz): " + u)


if __name__ == "__main__":
    main()
