"""messen.py -- Was die Messlaeufe gemeinsam auswerten.

Die Runden aus dem Protokoll des Wegwerfprofils (protokoll.py schreibt sie
mit, seit 1. Dezember 2026 auch, wohin die Zeit geht): Dauer, davon Modell
(samt Lesen) und Probelaeufe, Token, wie oft ausprobiert, beim Blatt ganz
oder nur als Aenderung, und ob die Antwort auf die ausprobierte Fassung
verwies.
"""

import glob
import json
import os


def runden(profil):
    """Alle Runden-Eintraege aus <profil>/Slidewright/protokoll/*.jsonl."""
    aus = []
    for datei in sorted(glob.glob(os.path.join(profil, "Slidewright", "protokoll", "*.jsonl"))):
        with open(datei, encoding="utf-8") as f:
            for zeile in f:
                try:
                    e = json.loads(zeile)
                except ValueError:
                    continue
                if e.get("art") == "runde":
                    aus.append(e)
    return aus


FELDER = ("dauer", "modell_s", "probier_s", "token_ein", "token_aus", "token_cache", "gelesen",
          "lesevorgaenge", "ausprobiert", "blatt_ganz", "blatt_aenderung", "blatt_verweis")


def kurz(e):
    return {k: e.get(k) for k in FELDER if e.get(k) is not None}


def zeigen(liste, titel="Runden (Protokoll)"):
    print("")
    print("[mess] " + titel)
    print("  %4s %7s %7s %7s %9s %7s %6s %5s %s" % ("Nr", "Dauer", "Modell", "Probe", "Tok ein", "aus",
                                                   "Lesen", "Prob", "Blatt ganz/Aend./=ausprobiert"))
    summe = {"dauer": 0.0, "modell_s": 0.0, "probier_s": 0.0, "token_ein": 0, "token_aus": 0}
    for i, e in enumerate(liste, 1):
        print("  %4d %6.0fs %6.0fs %6.0fs %9s %7s %6s %5s %s" % (
            i, e.get("dauer") or 0, e.get("modell_s") or 0, e.get("probier_s") or 0, e.get("token_ein"),
            e.get("token_aus"), e.get("lesevorgaenge"), e.get("ausprobiert"),
            "%s/%s/%s" % (e.get("blatt_ganz", "-"), e.get("blatt_aenderung", "-"),
                          "ja" if e.get("blatt_verweis") else "nein") if e.get("blatt") else ""))
        for k in summe:
            summe[k] += e.get(k) or 0
    print("  %4s %6.0fs %6.0fs %6.0fs %9d %7d" % ("zus.", summe["dauer"], summe["modell_s"], summe["probier_s"],
                                                 summe["token_ein"], summe["token_aus"]))
    return summe
