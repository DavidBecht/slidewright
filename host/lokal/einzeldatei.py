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


KERN_WERKSTATT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "kern")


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
    # Ein Vortrag ohne eigenes kern/ (seit 2. Dezember 2026): 'kern/…' kommt
    # aus dem kern/ der Werkstatt, das neben diesem Skript liegt
    if teile[0] == "kern" and len(teile) == 2 and not os.path.lexists(os.path.join(ordner, "kern")):
        kern = KERN_WERKSTATT
        voll = os.path.join(KERN_WERKSTATT, teile[1])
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


# Die Bloecke der Bauteilbibliothek (kern/bauteile.js): /* bauteil:x */ bis
# /* /bauteil:x */, wahlweise mit „/* braucht: y */“ direkt darunter
# Wer Bauteile so anspricht, dass der Name nicht dasteht, bekommt alle
BAUTEIL_DYNAMISCH = re.compile(r"\bBAUTEIL\s*\[|\bBAUTEIL\s*\.\s*(beispiel|namen|beschreibungen|pruefen)\b|"
                               r"[\[.]\s*['\"]BAUTEIL['\"]|\bBAUTEIL\b\s*[,;)=]")


BLOECKE_MAX = 64
BIBLIOTHEK_MAX = 2_000_000
_BLOCK_ANFANG = re.compile(r"^[ \t]*/\* bauteil:(\w{1,40}) \*/\r?$", re.M)
_BRAUCHT = re.compile(r"[ \t]*/\* braucht: ([\w, ]{1,200}) \*/\r?\n")


def _bloecke(code):
    """{name: (anfang, ende, [braucht])} - linear: Anfangsmarken per
    Zeilen-Regex ohne Rueckverweis, Endmarken per str.find (eine Regex mit
    .*? und Rueckverweis brauchte quadratisch lange - sicherheits-pruefer
    0.8.0, M4). None, wenn die Marken nicht sauber gepaart sind."""
    aus = {}
    pos = 0
    for m in _BLOCK_ANFANG.finditer(code):
        if len(aus) >= BLOECKE_MAX or m.start() < pos:
            return None
        name = m.group(1)
        ende_marke = "/* /bauteil:" + name + " */"
        e = code.find(ende_marke, m.end())
        if e < 0 or name in aus:
            return None
        nl = code.find("\n", e)
        ende = len(code) if nl < 0 else nl + 1
        zeile = code.find("\n", m.end())
        b = _BRAUCHT.match(code, zeile + 1) if zeile >= 0 else None
        braucht = [x.strip() for x in b.group(1).split(",") if x.strip()] if b else []
        aus[name] = (m.start(), ende, braucht)
        pos = ende
    return aus


def bauteile_kuerzen(code, quellen):
    """Laesst aus der Bauteilbibliothek die Bloecke weg, die keine der
    Quellen (folien.js, bilder.js …) aufruft - samt dem, was sie brauchen,
    behalten. Liefert (code, weggelassen). Im Zweifel bleibt alles: wird
    BAUTEIL anders als mit .name angesprochen, ist die Datei zu gross, oder
    passen die Marken nicht."""
    texte = "\n".join(quellen)
    if BAUTEIL_DYNAMISCH.search(texte) or len(code) > BIBLIOTHEK_MAX:
        return code, []
    # Jedes BAUTEIL muss ein BAUTEIL.name sein - sonst (BAUTEIL?.x, Aliase
    # ohne Semikolon) lieber alles behalten (sicherheits-pruefer 0.8.0, N5)
    if len(re.findall(r"\bBAUTEIL\b", texte)) != len(re.findall(r"\bBAUTEIL\s*\.\s*\w+", texte)):
        return code, []
    gefunden = _bloecke(code)
    if not gefunden:
        return code, []
    bloecke = {n: b[2] for n, b in gefunden.items()}
    behalten = set()
    stapel = [n for n in set(re.findall(r"\bBAUTEIL\s*\.\s*(\w+)", texte)) if n in bloecke]
    while stapel:
        n = stapel.pop()
        if n in behalten:
            continue
        behalten.add(n)
        stapel.extend(d for d in bloecke[n] if d in bloecke)
    weg = sorted(set(bloecke) - behalten)
    if not weg:
        return code, []
    teile, pos = [], 0
    for name, (a, e, _) in sorted(gefunden.items(), key=lambda x: x[1][0]):
        if name in weg:
            teile.append(code[pos:a])
            pos = e
    teile.append(code[pos:])
    return "".join(teile), weg


def bauen(ordner, seite_name="index.html", ersetzen=None, name=None, seite_text=None):
    """Baut die eine Datei. Liefert {html, name, eingebettet, entfernt,
    weggelassen}.

    seite_name: die Seite, deren Dateien eingebettet werden (blatt.html fuer
    das Arbeitsblatt); ersetzen: {Datei: Text} statt dem, was auf der Platte
    steht (die Schuelerfassung ohne Loesung) - jeder Eintrag muss genau
    einmal eingesetzt werden, sonst ExportFehler; name: der Dateiname;
    seite_text: die Seite selbst statt der auf der Platte (das Blatt kommt
    aus der Vorlage der Werkstatt, nie aus einer blatt.html im Projekt).

    eingebettet: die Dateien in der Reihenfolge, in der sie eingesetzt wurden
    entfernt: Verweise ins Netz, die herausgenommen wurden (Webschriften)
    weggelassen: Bauteile, die der Vortrag nicht benutzt (29. November 2026)
    """
    ordner = os.path.abspath(ordner)
    ersetzen = ersetzen or {}
    index = os.path.join(ordner, seite_name)
    if seite_text is not None:
        seite = seite_text
    elif not os.path.isfile(index):
        raise ExportFehler("Kein Vortrag (keine index.html)." if seite_name == "index.html"
                           else "Keine " + seite_name + ".")
    else:
        seite = _text(index)
    ersetzt = []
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
    # Die Bauteilbibliothek wird erst am Ende eingesetzt: Was sie behalten
    # muss, steht in den Dateien, die nach ihr kommen
    bibliothek = {}
    quellen = []

    def skripte(liste):
        aus = []
        for rel in liste:
            pfad = _lesen_erlaubt(ordner, rel)
            eingebettet.append(rel)
            text = ersetzen.get(rel.split("?")[0], None)
            if text is None:
                text = _text(pfad)
            else:
                ersetzt.append(rel.split("?")[0])
            if os.path.basename(rel.split("?")[0]) == "bauteile.js" and not bibliothek:
                marke = "\x00BAUTEILE\x00"
                bibliothek[marke] = text
                aus.append("<script>/* " + rel + " */\n" + marke + "\n</script>")
                continue
            # Der Renderer der Arbeitsblaetter spricht die Bibliothek dynamisch an
            # (B[t.bauteil]); welche Bauteile ein Blatt braucht, sagt blatt.js
            if os.path.basename(rel.split("?")[0]) != "arbeitsblatt.js":
                quellen.append(text)
            aus.append("<script>/* " + rel + " */\n" + _als_skript(text) + "\n</script>")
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

    if sorted(ersetzt) != sorted(ersetzen):
        raise ExportFehler("Die Seite laedt " + ", ".join(sorted(ersetzen)) + " nicht genau einmal - nichts "
                           "veroeffentlicht.")
    # Ein Arbeitsblatt nennt seine Bauteile im JSON ("bauteil": "klassen"), nicht als BAUTEIL.x
    if seite_name != "index.html":
        quellen = quellen + ["BAUTEIL." + n for q in quellen for n in re.findall(r'"bauteil"\s*:\s*"(\w{1,40})"', q)]
    weggelassen = []
    for marke, text in bibliothek.items():
        text, weggelassen = bauteile_kuerzen(text, quellen)
        seite = seite.replace(marke, _als_skript(text), 1)

    # 3 · Kein Pfad dieses Rechners darf in der Datei stehen
    for verraeter in {ordner, os.path.dirname(ordner), os.path.expanduser("~")}:
        for form in {verraeter, verraeter.replace("\\", "/"), verraeter.replace("\\", "\\\\")}:
            if len(form) > 3 and form in seite:
                raise ExportFehler("In einer der Dateien steht ein Pfad dieses Rechners - "
                                   "der wuerde mit veroeffentlicht.")

    kopf = (MARKE + " Erzeugt aus "
            + os.path.basename(ordner) + "/" + seite_name + ". Bearbeitet wird die " +
            ("folien.js" if seite_name == "index.html" else "blatt.js") +
            " im Vortragsordner, nicht diese Datei. -->\n")
    seite = re.sub(r"(<!doctype html>\s*)", lambda m: m.group(1) + kopf, seite, count=1, flags=re.I) \
        if re.match(r"\s*<!doctype", seite, re.I) else kopf + seite
    aus = {"html": seite, "name": os.path.basename(ordner) + ".html",
            "eingebettet": eingebettet, "entfernt": entfernt, "weggelassen": weggelassen}
    if name:
        aus["name"] = name
    return aus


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
    if e["weggelassen"]:
        print("[einzeldatei] unbenutzte Bauteile weggelassen: " + ", ".join(e["weggelassen"]))


if __name__ == "__main__":
    main()
