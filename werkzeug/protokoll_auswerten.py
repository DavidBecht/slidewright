"""protokoll_auswerten.py -- Was die Protokolle der Werkstatt sagen.

    python werkzeug/protokoll_auswerten.py               # Benutzerordner, 30 Tage
    python werkzeug/protokoll_auswerten.py --ordner X    # z. B. von einem anderen Rechner
    python werkzeug/protokoll_auswerten.py --tage 7 --json

Liest die Tagesdateien aus host/lokal/protokoll.py (nur Standardbibliothek)
und sagt:
- **Fehler**: Ausnahmen, Fehler der Oberflaeche, Fehlerantworten des
  Dienstes, scheiternde Runden - gruppiert, mit Anzahl, Fassung, zuletzt;
- **Nutzung**: Sitzungen, Runden je Weg, Dauer und Token, wie oft
  Vorschlaege uebernommen, verworfen, abgelehnt werden, Bauten;
- **Bedienung**: welche Knoepfe und Tasten wie oft - und welche Knoepfe aus
  werkstatt/ui/index.html nie gedrueckt wurden.
Die Protokolle verlassen den Rechner nie; wer sie hier auswertet, hat sie
selbst hergebracht.
"""

import argparse
import collections
import datetime
import io
import json
import os
import re
import statistics
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
UI = os.path.join(WURZEL, "werkstatt", "ui")


def benutzerordner():
    sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
    import schluessel as S
    return os.path.join(S.ordner(), "protokoll")


def lesen(ordner, tage):
    grenze = datetime.date.today() - datetime.timedelta(days=tage - 1)
    aus, kaputt = [], 0
    try:
        namen = sorted(os.listdir(ordner))
    except OSError:
        return aus, 0
    for name in namen:
        m = re.match(r"^(\d{4}-\d{2}-\d{2})\.jsonl$", name)
        if not m or datetime.date.fromisoformat(m.group(1)) < grenze:
            continue
        with io.open(os.path.join(ordner, name), encoding="utf-8", errors="replace") as f:
            for zeile in f:
                try:
                    e = json.loads(zeile)
                    if isinstance(e, dict) and "art" in e:
                        aus.append(e)
                except ValueError:
                    kaputt += 1
    return aus, kaputt


def knoepfe():
    """Alle Bedienelemente mit id aus den Seiten der Werkstatt."""
    ids = {}
    for seite in ("index.html", "huelle.html"):
        try:
            text = io.open(os.path.join(UI, seite), encoding="utf-8").read()
        except OSError:
            continue
        for m in re.finditer(r"<(button|select|input|summary|a)\b[^>]*\bid=\"([^\"]+)\"", text):
            ids[m.group(2).lower()] = (seite, m.group(1))
    return ids


def median(werte):
    werte = [w for w in werte if isinstance(w, (int, float))]
    return round(statistics.median(werte), 1) if werte else None


def auswerten(ereignisse):
    nach_art = collections.defaultdict(list)
    for e in ereignisse:
        nach_art[e["art"]].append(e)
    laeufe = {e.get("lauf") for e in ereignisse if e.get("lauf")}
    fassungen = collections.Counter(e.get("version") for e in nach_art["start"])

    # Fehler, gruppiert
    fehler = collections.Counter()
    zuletzt = {}
    for art in ("ausnahme", "ui_fehler", "http_fehler", "meldung"):
        for e in nach_art[art]:
            if art == "meldung" and e.get("stufe") != "schlecht":
                continue
            schluessel = (art, e.get("ort") or e.get("endpunkt") or e.get("datei") or "",
                          e.get("typ") or e.get("code") or "", (e.get("nachricht") or "")[:120],
                          e.get("stapel", "")[:160])
            fehler[schluessel] += 1
            zuletzt[schluessel] = e.get("zeit")
    runden = nach_art["runde"]
    for e in runden:
        if not e.get("ok"):
            schluessel = ("runde", e.get("weg") or "", e.get("fehlerart") or "", (e.get("fehler") or "")[:120], "")
            fehler[schluessel] += 1
            zuletzt[schluessel] = e.get("zeit")

    def rundenblock(liste):
        return {
            "anzahl": len(liste),
            "ok": sum(1 for e in liste if e.get("ok")),
            "dauer_median_s": median([e.get("dauer") for e in liste]),
            "token_ein_median": median([e.get("token_ein") for e in liste]),
            "token_aus_median": median([e.get("token_aus") for e in liste]),
            "gelesen_median": median([e.get("gelesen") for e in liste]),
            "mit_ausprobieren": sum(1 for e in liste if (e.get("ausprobiert") or 0) > 0),
            "mit_css": sum(1 for e in liste if e.get("mit_css")),
            # Seit 0.10.x: wohin die Zeit geht (Modell samt Lesen gegen Probelaeufe)
            "modell_median_s": median([e.get("modell_s") for e in liste if e.get("modell_s") is not None]),
            "probier_median_s": median([e.get("probier_s") for e in liste if e.get("probier_s") is not None]),
            "blatt_aenderung": sum(e.get("blatt_aenderung") or 0 for e in liste),
            "blatt_ganz": sum(e.get("blatt_ganz") or 0 for e in liste),
            "blatt_verweis": sum(1 for e in liste if e.get("blatt_verweis")),
            "fehlerarten": dict(collections.Counter(e.get("fehlerart") or "ohne" for e in liste if not e.get("ok"))),
        }

    karten = collections.Counter(e.get("ergebnis") for e in nach_art["karte"])
    aenderungen = collections.Counter(e.get("aenderung") for e in nach_art["karte"] if e.get("ergebnis") == "uebernommen")
    bauten = collections.Counter(e.get("schritt") for e in nach_art["bau"])
    klicks = collections.Counter(e.get("ziel") for e in nach_art["klick"] if e.get("ziel"))
    orte = collections.Counter(e.get("ort") for e in nach_art["klick"] if e.get("ort"))
    tasten = collections.Counter(e.get("taste") for e in nach_art["taste"] if e.get("taste"))
    alle = knoepfe()
    nie = sorted(k for k in alle if k not in klicks)
    schreiben = collections.Counter("%s/%s" % (e.get("ziel"), e.get("grund")) for e in nach_art["schreiben"])
    tage = collections.Counter((e.get("zeit") or "")[:10] for e in ereignisse)

    return {
        "zeitraum": [min(tage) if tage else None, max(tage) if tage else None],
        "ereignisse": len(ereignisse),
        "sitzungen": len(laeufe),
        "tage_mit_nutzung": len(tage),
        "fassungen": dict(fassungen),
        "fehler": [{"art": k[0], "wo": k[1], "typ": k[2], "nachricht": k[3], "stapel": k[4],
                    "anzahl": n, "zuletzt": zuletzt[k]} for k, n in fehler.most_common()],
        "runden": {
            "alle": rundenblock(runden),
            "api": rundenblock([e for e in runden if e.get("weg") == "api"]),
            "abo": rundenblock([e for e in runden if e.get("weg") == "abo"]),
            "codex": rundenblock([e for e in runden if e.get("weg") == "codex"]),
            "agy": rundenblock([e for e in runden if e.get("weg") == "agy"]),
            "bau": rundenblock([e for e in runden if e.get("bau")]),
            "einzeln": rundenblock([e for e in runden if not e.get("bau")]),
            "blatt": rundenblock([e for e in runden if e.get("blatt")]),
        },
        "probelaeufe": {"anzahl": len(nach_art["probelauf"]),
                        "dauer_median_s": median([e.get("dauer") for e in nach_art["probelauf"]]),
                        "mit_fehler": sum(1 for e in nach_art["probelauf"] if e.get("fehler"))},
        "karten": dict(karten),
        "uebernommen_nach_art": dict(aenderungen),
        "bauten": dict(bauten),
        "geschrieben": dict(schreiben),
        "klicks": klicks.most_common(),
        "bereiche": orte.most_common(),
        "tasten": tasten.most_common(),
        "knoepfe_nie": nie,
        "knoepfe_bekannt": len(alle),
        "beendet": dict(collections.Counter(e.get("grund") for e in nach_art["ende"])),
    }


def ausgeben(a, kaputt):
    print("Protokoll %s bis %s - %d Ereignisse, %d Sitzungen an %d Tagen%s" % (
        a["zeitraum"][0], a["zeitraum"][1], a["ereignisse"], a["sitzungen"], a["tage_mit_nutzung"],
        ", %d Zeilen unlesbar" % kaputt if kaputt else ""))
    print("Fassungen: " + ", ".join("%s (%d)" % (k, n) for k, n in a["fassungen"].items()))
    print()
    print("== Fehler (%d Arten)" % len(a["fehler"]))
    for f in a["fehler"][:40]:
        print("  %4d×  %-11s %-22s %-14s %s" % (f["anzahl"], f["art"], str(f["wo"])[:22], str(f["typ"])[:14],
                                                 f["nachricht"][:90]))
        if f["stapel"]:
            print("         ↳ " + f["stapel"][:140])
    print()
    print("== Runden")
    for name, r in a["runden"].items():
        if r["anzahl"]:
            print("  %-8s %4d, davon ok %d · Dauer %s s · Token %s hin / %s zurück · gelesen %s · "
                  "ausprobiert in %d · mit CSS %d · Fehler %s" % (
                      name, r["anzahl"], r["ok"], r["dauer_median_s"], r["token_ein_median"],
                      r["token_aus_median"], r["gelesen_median"], r["mit_ausprobieren"], r["mit_css"],
                      r["fehlerarten"] or "-"))
            if r["modell_median_s"] is not None:
                print("           davon Modell %s s, Probeläufe %s s · Blatt ganz %d, nur Änderung %d, "
                      "Antwort =ausprobiert %d" % (r["modell_median_s"], r["probier_median_s"], r["blatt_ganz"],
                                                   r["blatt_aenderung"], r["blatt_verweis"]))
    print("  Probeläufe %(anzahl)d, Dauer %(dauer_median_s)s s, mit Fehler %(mit_fehler)d" % a["probelaeufe"])
    print()
    print("== Vorschläge")
    print("  Karten: " + ", ".join("%s %d" % kv for kv in a["karten"].items()))
    k = a["karten"]
    if k.get("vorschlag"):
        print("  übernommen %.0f %% der Vorschläge" % (100.0 * k.get("uebernommen", 0) / k["vorschlag"]))
    print("  übernommen nach Art: " + (", ".join("%s %d" % kv for kv in a["uebernommen_nach_art"].items()) or "-"))
    print("  Bauten: " + (", ".join("%s %d" % kv for kv in a["bauten"].items()) or "-"))
    print("  geschrieben: " + (", ".join("%s %d" % kv for kv in a["geschrieben"].items()) or "-"))
    print()
    print("== Bedienung")
    print("  oft:  " + ", ".join("%s %d" % kv for kv in a["klicks"][:25]))
    print("  Bereiche: " + ", ".join("%s %d" % kv for kv in a["bereiche"][:12]))
    print("  Tasten: " + (", ".join("%s %d" % kv for kv in a["tasten"][:15]) or "-"))
    print("  nie gedrückt (%d von %d Knöpfen mit id): %s" % (len(a["knoepfe_nie"]), a["knoepfe_bekannt"],
                                                         ", ".join(a["knoepfe_nie"]) or "-"))
    print()
    print("Beendet: " + ", ".join("%s %d" % kv for kv in a["beendet"].items()))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--ordner", help="Ordner mit den Tagesdateien (Vorgabe: Benutzerordner von Slidewright)")
    p.add_argument("--tage", type=int, default=30)
    p.add_argument("--json", action="store_true", help="alles als JSON")
    a = p.parse_args()
    ordner = a.ordner or benutzerordner()
    ereignisse, kaputt = lesen(ordner, a.tage)
    if not ereignisse:
        print("Kein Protokoll in %s (letzte %d Tage)." % (ordner, a.tage))
        return 1
    erg = auswerten(ereignisse)
    if a.json:
        json.dump(erg, sys.stdout, ensure_ascii=False, indent=1)
        print()
    else:
        ausgeben(erg, kaputt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
