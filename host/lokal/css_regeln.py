"""css_regeln.py -- Was das Modell an eigen.css anhaengen darf.

Entschieden am 28. November 2026 (Nutzer, nach dem Vergleich mit Claude
Code und dem Urteil des architekt): Benannte Klassen in der eigen.css eines
Vortrags sind Vokabular und erlaubt (Regel 4) - Pixelkoordinaten nicht.
Das Modell darf mit einer Folie neue Klassen **anhaengen**, nie bestehende
Regeln aendern.

Dieselbe Pruefung steht in werkstatt/ki/ki.js (cssPruefen) - die
Oberflaeche sagt es gleich auf der Karte, hier ist das zweite Netz beim
Schreiben. Aendert sich eine, aendert sich die andere mit (beide werden in
den Pruefungen mit denselben Faellen gefuettert).

Streng mit Absicht:
- nur Klassen als Selektor, kleingeschrieben, mit > + ~ oder Leerzeichen
  dazwischen und einer Handvoll Zustaende; jeder Selektor braucht eine
  **neue** Klasse (nicht in stil.css, nicht schon in eigen.css) - so wirkt
  die Regel nachweislich auf keine andere Folie;
- keine Anfuehrungszeichen, kein #, kein !, kein @, kein Backslash, keine
  Kommentare; als Funktionen nur var calc minmax repeat min max clamp
  fit-content - also kein url(), keine Farbe ausser den Rollen var(--...);
- nicht position absolute/fixed/sticky, nicht top/left/right/bottom/inset,
  nicht transform/translate/rotate/scale, nicht content.
"""

import re

ANHANG_MAX = 4000
REGELN_MAX = 15

_KLASSE = r"\.[a-z][a-z0-9-]{0,40}"
_ZUSTAND = r"(?::(?:hover|focus|first-child|last-child|nth-child\((?:\d{1,3}|odd|even)\)))?"
_TEIL = "(?:%s)+%s" % (_KLASSE, _ZUSTAND)
# Kein + und ~: alle Folien sind Geschwister - ".neu ~ .folie" traefe jede spaetere (sicherheits-pruefer, M1)
SELEKTOR = re.compile(r"^%s(?:\s*>\s*%s|\s+%s){0,4}$" % (_TEIL, _TEIL, _TEIL))
REGEL = re.compile(r"([^{}]{1,400})\{([^{}]{0,1500})\}")
FUNKTIONEN = {"var", "calc", "minmax", "repeat", "min", "max", "clamp", "fit-content"}
VERBOTEN = {"top", "left", "right", "bottom", "inset", "inset-block", "inset-inline",
            "inset-block-start", "inset-block-end", "inset-inline-start", "inset-inline-end",
            "transform", "translate", "rotate", "scale", "content", "behavior", "-moz-binding"}
WERT = re.compile(r"^[a-zA-Z0-9 .,%()+\-*/]{1,200}$")
# Unsichtbare Zeichen (Steuerzeichen, Bidi, Nullbreiten) - aus Zahlen gebaut,
# damit keines davon selbst im Quelltext steht
_UNSICHTBAR = [(0x00, 0x08), (0x0B, 0x0C), (0x0E, 0x1F), (0x7F, 0x9F), (0xAD, 0xAD), (0x61C, 0x61C),
               (0x115F, 0x1160), (0x200B, 0x200F), (0x2028, 0x202E), (0x2060, 0x206F), (0x3164, 0x3164),
               (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF), (0xFFA0, 0xFFA0)]
STEUER = re.compile("[" + "".join("%s-%s" % (re.escape(chr(a)), re.escape(chr(b))) for a, b in _UNSICHTBAR) + "]")


def klassen_in(css):
    """Alle Klassennamen, die in einem Stylesheet vorkommen."""
    return set(re.findall(r"\.([A-Za-z_][\w-]*)", css or ""))


def pruefen(anhang, bekannt):
    """Liste von Saetzen, was nicht erlaubt ist - leer: in Ordnung.
    bekannt: die Klassen aus stil.css und der jetzigen eigen.css."""
    if not isinstance(anhang, str):
        return ["Das CSS ist kein Text."]
    t = anhang.strip()
    if not t:
        return []
    if len(t) > ANHANG_MAX:
        return ["Höchstens %d Zeichen CSS je Änderung." % ANHANG_MAX]
    if STEUER.search(t):
        return ["Das CSS enthält unsichtbare Steuerzeichen."]
    for zeichen, was in (("/*", "Kommentare"), ("<", "spitze Klammern"), ("\\", "Backslashes"),
                         ("@", "@-Regeln"), ("!", "!important"), ('"', "Anführungszeichen"),
                         ("'", "Anführungszeichen"), ("`", "Backticks"), ("#", "Farben als #-Wert (nur var(--…))")):
        if zeichen in t:
            return ["Im CSS sind keine %s erlaubt." % was]
    regeln = list(REGEL.finditer(t))
    if not regeln or REGEL.sub("", t).strip():
        return ["Das CSS besteht nicht nur aus Regeln der Form .klasse { eigenschaft: wert; }."]
    if len(regeln) > REGELN_MAX:
        return ["Höchstens %d Regeln je Änderung." % REGELN_MAX]
    fehler = []
    for r in regeln:
        for sel in r.group(1).split(","):
            sel = " ".join(sel.split())
            if not SELEKTOR.match(sel):
                fehler.append("„%s“: nur Klassen als Selektor (kleingeschrieben), keine Elemente, ids oder *." % sel[:60])
                continue
            neu = [k for k in re.findall(r"\.([a-z][a-z0-9-]*)", sel) if k not in bekannt]
            if not neu:
                fehler.append("„%s“: braucht eine neue Klasse - bestehende Regeln ändert das Modell nicht." % sel[:60])
        for d in r.group(2).split(";"):
            if not d.strip():
                continue
            if ":" not in d:
                fehler.append("„%s“ ist keine Angabe der Form eigenschaft: wert." % d.strip()[:60])
                continue
            name, wert = (x.strip() for x in d.split(":", 1))
            name = name.lower()
            if not re.match(r"^-?[a-z][a-z-]{0,40}$", name):
                fehler.append("„%s“ ist keine Eigenschaft." % name[:40])
            elif name in VERBOTEN:
                fehler.append("„%s“ ist nicht erlaubt - keine Pixelpositionen (Regel 4)." % name)
            elif name == "position" and wert.lower() not in ("relative", "static"):
                fehler.append("position: %s ist nicht erlaubt - keine Pixelpositionen (Regel 4)." % wert[:20])
            elif not WERT.match(wert):
                fehler.append("„%s: %s“: Wert mit Zeichen, die nicht erlaubt sind." % (name, wert[:40]))
            else:
                for f in re.findall(r"([a-zA-Z-]+)\(", wert):
                    if f.lower() not in FUNKTIONEN:
                        fehler.append("„%s(“ ist nicht erlaubt - nur %s." % (f, ", ".join(sorted(FUNKTIONEN))))
    return fehler[:8]


def anhaengen(alt, anhang):
    """Die neue eigen.css: die alte unveraendert, dann der Anhang."""
    alt = alt or ""
    return (alt.rstrip("\n") + "\n\n" if alt.strip() else "") + anhang.strip() + "\n"
