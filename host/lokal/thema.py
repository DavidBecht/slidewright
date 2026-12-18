"""thema.py -- Gestaltungsvorlagen: lesen, pruefen, Kontrast rechnen.

Eine Vorlage ist eine thema.css (Farben, Schrift, Knoepfe, Regler,
Titelfolie). Ein neuer Vortrag bekommt eine Kopie davon und die Musterfolien
(ablage.neuer_vortrag) - was sich hier spaeter aendert, aendert alte Vortraege
nicht (Nutzer, 18. Dezember 2026; entworfen vom architekt).

Nur Standardbibliothek, schreibt nichts.
"""

import io
import os
import re

import css_regeln as CSS

HIER = os.path.dirname(os.path.abspath(__file__))
ORDNER = os.path.join(os.path.dirname(os.path.dirname(HIER)), "werkstatt", "themen")

# In dieser Reihenfolge in der Auswahl; die erste ist die Vorgabe
NAMEN = ("slidewright", "tafel", "skript")
SPRACHEN = ("de", "en")
GROESSE = 40_000

FARBEN = ("papier", "karte", "tinte", "leise", "lead", "linie", "primaer", "primaer-weich", "auf-primaer",
          "gut", "gut-weich", "schlecht", "schlecht-weich", "warn", "warn-weich",
          "nacht", "nacht-tinte", "nacht-leise", "nacht-akzent",
          "knopf-grund", "knopf-tinte", "knopf-rand",
          "code-grund", "code-tinte", "code-kom", "code-schl", "code-zahl", "code-txt", "code-reg")
UEBRIGE = ("thema", "serifenlos", "fest", "radius", "schatten", "knopf-radius",
           "nacht-hauch", "nacht-karte", "nacht-linie", "nacht-minikarte")
_KOPF = re.compile(r"/\* slidewright:thema 1 ([a-z][a-z0-9-]{0,39}) \*/\n")
_WURZEL = re.compile(r":root\s*\{([^{}]*)\}")
_HEX = re.compile(r"#[0-9a-fA-F]{6}")
_NIE = re.compile(r"@|url\s*\(|expression|image-set|!important|<|\\\\|"
                  r"(?<![\w-])(?:position|top|left|right|bottom|inset|transform)\s*:", re.I)


class ThemaFehler(Exception):
    """Diese Vorlage gibt es nicht oder sie hat nicht die verabredete Form."""


def _lesen(name):
    with io.open(os.path.join(ORDNER, name), encoding="utf-8") as f:
        return f.read(GROESSE + 1)


def css(name):
    """Die thema.css einer mitgelieferten Vorlage. Der Name wird gegen die
    Liste geprueft und nie als Pfad verwendet."""
    if name not in NAMEN:
        raise ThemaFehler("Diese Vorlage gibt es nicht.")
    return _lesen(NAMEN[NAMEN.index(name)] + ".css")


def muster(sprache):
    return _lesen("muster.%s.js" % (sprache if sprache in SPRACHEN else "de"))


def _ohne_kommentare(text):
    return re.sub(r"/\*.*?\*/", "", text, flags=re.S)


def werte(text):
    """{name: wert} aus dem einen :root-Block."""
    m = _WURZEL.search(_ohne_kommentare(text))
    aus = {}
    for teil in (m.group(1) if m else "").split(";"):
        name, _, wert = teil.partition(":")
        if name.strip():
            aus[name.strip()[2:]] = wert.strip()
    return aus


def form_pruefen(text):
    """Liste der Verstoesse gegen die Form einer thema.css - leer: gut."""
    fehler = []
    if len(text) > GROESSE:
        return ["zu gross"]
    if not _KOPF.match(text):
        fehler.append("die erste Zeile ist nicht /* slidewright:thema 1 <name> */")
    rumpf = _ohne_kommentare(text)
    if len(_WURZEL.findall(rumpf)) != 1:
        fehler.append("erwartet ist genau ein :root")
    m = _NIE.search(rumpf)
    if m:
        fehler.append("nicht erlaubt: " + m.group(0).strip())
    w = werte(text)
    if w.get("thema") != "1":
        fehler.append("--thema: 1 fehlt")
    for name in FARBEN:
        if not _HEX.fullmatch(w.get(name, "")):
            fehler.append("--%s ist keine Farbe #rrggbb" % name)
    for name in w:
        if name not in FARBEN + UEBRIGE:
            fehler.append("--%s kennt kern/ nicht" % name)
    return fehler


# --------------------------------------------- Aendern (Scheibe 3, 18.12.)

WERTE_MAX = 60
_LAENGE = re.compile(r"(?:[0-9]|[1-3][0-9]|40)px")
# Schriften: Namen des Systems, am Ende eine allgemeine - nie eine Datei
_SCHRIFT = re.compile(r"(?:(?:\"[A-Za-z0-9 -]{1,40}\"|[A-Za-z][A-Za-z0-9-]{0,40})\s*,\s*){0,8}"
                      r"(?:serif|sans-serif|monospace)")
_SCHATTEN = re.compile(r"none|(?:-?[0-9]{1,3}(?:px)? ){2,4}(?:#[0-9a-fA-F]{6}|"
                       r"rgba\([0-9]{1,3}, ?[0-9]{1,3}, ?[0-9]{1,3}, ?(?:0|1|0?\.[0-9]{1,3})\))")
_FORM = {"serifenlos": _SCHRIFT, "fest": _SCHRIFT, "radius": _LAENGE, "knopf-radius": _LAENGE,
         "schatten": _SCHATTEN, "nacht-hauch": _HEX, "nacht-karte": _HEX, "nacht-linie": _HEX,
         "nacht-minikarte": re.compile("none")}
# Klassen wie in eigen.css, dazu eine Ueberschrift oder ein Absatz darin
_SELEKTOR = re.compile(r"(?:\.[a-z][a-z0-9-]{0,40})+(?::hover)?"
                       r"(?:\s*>?\s*(?:(?:\.[a-z][a-z0-9-]{0,40})+|h1|h2|h3|p|b)(?::hover)?){0,3}")


def _regeln_pruefen(alt, regeln):
    """Was an den Regeln nicht geht. Ein Selektor ist erlaubt, wenn er genau so
    schon in der Vorlage steht (Knoepfe, Regler) oder aus Klassen besteht; die
    Angaben gehen durch dieselbe Pruefung wie in eigen.css."""
    t = regeln.strip()
    if len(t) > CSS.ANHANG_MAX:
        return ["Zu viel CSS."]
    if CSS.STEUER.search(t) or "/*" in t:
        return ["Keine Kommentare und keine unsichtbaren Zeichen im CSS."]
    treffer = list(CSS.REGEL.finditer(t))
    if not treffer or CSS.REGEL.sub("", t).strip():
        return ["Die Regeln haben nicht die Form .klasse { eigenschaft: wert; }."]
    if len(treffer) > CSS.REGELN_MAX:
        return ["Zu viele Regeln."]
    vorhanden = {CSS._selektor(b[0]) for b in CSS.bloecke(alt)}
    fehler = []
    for r in treffer:
        sel = r.group(1).strip()
        if CSS._selektor(sel) == ":root":
            fehler.append("Die Werte aus :root gehören ins Feld werte.")
        elif CSS._selektor(sel) not in vorhanden and not all(
                _SELEKTOR.fullmatch(" ".join(x.split())) for x in sel.split(",")):
            fehler.append("„%s“: nur Klassen, oder ein Selektor, der schon in der Vorlage steht." % sel[:60])
        fehler += CSS.pruefen(".x {" + r.group(2) + "}", set())
    return fehler


def anwenden(alt, werte, regeln):
    """(neue thema.css, [Fehler]). werte: [{name, wert}] fuer :root, regeln:
    CSS - derselbe Selektor ersetzt, sonst wird angehaengt. Bei einem Fehler
    ist der Text None; geschrieben wird hier nichts."""
    fehler = []
    if not isinstance(werte, list) or not isinstance(regeln, str) or len(werte) > WERTE_MAX:
        return None, ["Die Änderung der Vorlage hat nicht die verabredete Form."]
    if not werte and not regeln.strip():
        return None, ["Die Änderung ist leer."]
    text = alt
    gesehen = set()
    for w in werte:
        name = w.get("name") if isinstance(w, dict) else None
        wert = w.get("wert") if isinstance(w, dict) else None
        if not isinstance(name, str) or not isinstance(wert, str):
            return None, ["Jeder Wert braucht name und wert."]
        name, wert = re.sub("^--", "", name.strip()), wert.strip()
        form = _HEX if name in FARBEN else _FORM.get(name)
        if form is None:
            fehler.append("--%s gibt es nicht." % name[:40])
        elif name in gesehen:
            fehler.append("--%s steht zweimal da." % name)
        elif len(wert) > 300 or not form.fullmatch(wert):
            fehler.append("--%s: „%s“ geht so nicht." % (name, wert[:60]))
        else:
            gesehen.add(name)
            text = _wert_setzen(text, name, wert)
    if regeln.strip():
        fehler += _regeln_pruefen(alt, regeln)
    if fehler:
        return None, fehler[:8]
    if regeln.strip():
        text = CSS.einarbeiten(text, regeln)
    fehler = form_pruefen(text)
    if not fehler:
        w = werte_lesbar(text)
        fehler = ["Die Schrift wäre kaum zu lesen: " + x for x in w]
    return (None, fehler[:8]) if fehler else (text, [])


def _wert_setzen(text, name, wert):
    block = next(b for b in CSS.bloecke(text) if CSS._selektor(b[0]) == ":root")
    auf, zu = block[1] + 1, block[2]
    rumpf = text[auf:zu]
    m = re.search(r"(?m)^([ \t]*--%s[ \t]*:)[^;]*;" % re.escape(name), rumpf)
    if m:
        rumpf = rumpf[:m.start()] + m.group(1) + " " + wert + ";" + rumpf[m.end():]
    else:
        rumpf = rumpf.rstrip() + "\n  --%s: %s;\n" % (name, wert)
    return text[:auf] + rumpf + text[zu:]


def werte_lesbar(text):
    """Was gar nicht geht: Fliesstext unter 3:1. Alles darueber ist ein Hinweis
    (zu_schwach), kein Verbot."""
    return ["%s auf %s %.1f" % (v, h, kontrast(a, b)) for v, h, a, b, _ in paare(text)
            if v in ("tinte", "nacht-tinte") and h in ("papier", "karte", "nacht") and kontrast(a, b) < 3]


def kontrast(a, b):
    """Kontrast nach WCAG 2: 1 (gleich) bis 21 (schwarz auf weiss)."""
    def hell(h):
        teile = []
        for i in (1, 3, 5):
            c = int(h[i:i + 2], 16) / 255
            teile.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * teile[0] + 0.7152 * teile[1] + 0.0722 * teile[2]
    x, y = sorted((hell(a), hell(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def paare(text):
    """Was lesbar sein muss: [(Schrift, Grund, Farbe, Farbe, mindestens)]."""
    w = werte(text)
    aus = []

    def dazu(vorn, hinten, mindestens=4.5, farbe=None):
        aus.append((vorn, hinten, farbe or w[vorn], w[hinten], mindestens))
    for grund in ("papier", "karte"):
        for t in ("tinte", "leise", "lead", "primaer", "gut", "schlecht", "warn"):
            dazu(t, grund)
        dazu("knopf-rand", grund, 3)
    for rolle in ("primaer", "gut", "schlecht", "warn"):
        dazu(rolle, rolle + "-weich")
        dazu("tinte", rolle + "-weich")
    dazu("auf-primaer", "primaer")
    dazu("knopf-tinte", "knopf-grund")
    dazu("primaer", "knopf-grund")
    for t in ("nacht-tinte", "nacht-leise", "nacht-akzent"):
        dazu(t, "nacht")
    for rolle in ("gut", "schlecht", "warn"):
        # Auf der abgesetzten Folie darf eine Vorlage eine eigene Farbe nehmen
        m = re.search(r"\.nacht \.%s\s*\{\s*color:\s*(#[0-9a-fA-F]{6})" % rolle, text)
        dazu(rolle, "nacht", farbe=m.group(1) if m else None)
    for t in ("tinte", "kom", "schl", "zahl", "txt", "reg"):
        dazu("code-" + t, "code-grund")
    return aus


def zu_schwach(text):
    """Saetze zu jedem Paar, das sein Mindestmass nicht erreicht."""
    return ["%s auf %s: %.2f statt %.1f" % (v, h, kontrast(a, b), m)
            for v, h, a, b, m in paare(text) if kontrast(a, b) < m]
