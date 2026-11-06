"""pruefe_dienst.py -- Prueft den laufenden Dienst von aussen.

    python host/lokal/pruefe_dienst.py [vortrag]

Startet werkstatt.py in einem eigenen Prozess, spricht ueber HTTP mit ihm
und raeumt hinterher auf. Geprueft wird, was von aussen sichtbar ist:
Zugang, Schreibweg, Unterlagen. Rueckgabewert 0, wenn alles besteht.

Der Schreibtest fasst die echte folien.js an und stellt sie danach
byte-genau wieder her - deshalb laeuft er zuletzt und in einem finally.
"""

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
VORTRAG = sys.argv[1] if len(sys.argv) > 1 else "vorlage"

fehler = 0


def pruefe(name, ist, soll):
    global fehler
    if ist == soll:
        print("OK   %-46s %s" % (name, ist))
    else:
        fehler += 1
        print("FEHL %-46s %s statt %s" % (name, ist, soll))


class Dienst:
    def __init__(self, profil):
        # Der Dienst bekommt ein eigenes Benutzerprofil. Sonst wuerde der
        # Schluesseltest den echten Schluessel ueberschreiben - und ein
        # Prueflauf, der Daten des Nutzers zerstoert, ist keiner.
        umgebung = dict(os.environ)
        umgebung["APPDATA"] = profil
        umgebung["XDG_CONFIG_HOME"] = profil
        umgebung.pop("ANTHROPIC_API_KEY", None)

        self.prozess = subprocess.Popen(
            [sys.executable, "-u", os.path.join(HIER, "werkstatt.py"),
             VORTRAG, "--kein-fenster"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", env=umgebung)
        self.basis = None
        self.token = None
        for _ in range(40):
            zeile = self.prozess.stdout.readline()
            if not zeile:
                break
            m = re.search(r"(http://127\.0\.0\.1:\d+)\S*?[?&]t=([\w\-]+)", zeile)
            if m:
                self.basis, self.token = m.group(1), m.group(2)
                break
        if not self.basis:
            self.prozess.kill()
            sys.exit("[dienst] keine Adresse gemeldet")

    def ruf(self, pfad, token=True, daten=None, art=None, kopf=None):
        frage = "?vortrag=" + urllib.parse.quote(VORTRAG)
        if token:
            frage += "&t=" + (self.token if token is True else token)
        if art:
            frage += "&art=" + art
        anfrage = urllib.request.Request(
            self.basis + pfad + frage,
            data=daten.encode("utf-8") if daten is not None else None,
            method="POST" if daten is not None else "GET",
            headers=kopf or {})
        try:
            with urllib.request.urlopen(anfrage, timeout=10) as a:
                return a.status, a.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            return e.code, ""

    def aus(self):
        self.prozess.terminate()


def main():
    profil = tempfile.mkdtemp(prefix="slidewright-profil-")
    d = Dienst(profil)
    datei = os.path.join(WURZEL, VORTRAG, "folien.js")
    vorher = io.open(datei, encoding="utf-8", newline="").read()
    einstellungen = os.path.join(WURZEL, VORTRAG, "werkstatt.json")
    einst_vorher = (io.open(einstellungen, encoding="utf-8").read()
                    if os.path.isfile(einstellungen) else None)
    try:
        print("== Zugang")
        pruefe("ohne Token", d.ruf("/api/folien", token=False)[0], 403)
        pruefe("mit falschem Token", d.ruf("/api/folien", token="falsch")[0], 403)
        pruefe("mit richtigem Token", d.ruf("/api/folien")[0], 200)
        pruefe("fremde Herkunft",
               d.ruf("/api/folien", kopf={"Origin": "https://beispiel.invalid"})[0], 403)
        pruefe("unbekannter Endpunkt", d.ruf("/api/gibtsnicht")[0], 404)
        # Die Oberflaeche selbst braucht keinen Token
        pruefe("Oberflaeche ohne Token",
               d.ruf("/werkstatt/ui/host.js", token=False)[0], 200)

        print("")
        print("== Unterlagen")
        code, roh = d.ruf("/api/unterlagen")
        pruefe("Bestand abrufbar", code, 200)
        b = json.loads(roh)
        pruefe("Bestand hat die erwarteten Felder",
               sorted(b.keys()),
               ["grenzen", "summe", "summe_aktiv", "unterlagen", "vorlagen"])

        neu = json.dumps({
            "unterlagen": [{"pfad": "kern", "aktiv": True},
                           {"pfad": "gibtsnicht", "aktiv": True}],
            "vorlagen": [{"pfad": VORTRAG}],
        })
        code, roh = d.ruf("/api/unterlagen", daten=neu)
        pruefe("Unterlagen speicherbar", code, 200)
        b = json.loads(roh)
        pruefe("zwei Unterlagen zurueck", len(b["unterlagen"]), 2)
        pruefe("kern/ hat Zeichen", b["unterlagen"][0]["zeichen"] > 1000, True)
        pruefe("fehlender Pfad als fehlend gemeldet", b["unterlagen"][1]["da"], False)
        pruefe("Vorlage erkannt", b["vorlagen"][0]["da"], True)
        pruefe("Summe ist die der vorhandenen",
               b["summe"] == b["unterlagen"][0]["zeichen"], True)

        code, roh = d.ruf("/api/unterlagen",
                          daten=json.dumps({"unterlagen": [{"pfad": "kern",
                                                            "aktiv": False}]}))
        pruefe("inaktiv zaehlt nicht zur aktiven Summe",
               json.loads(roh)["summe_aktiv"], 0)

        pruefe("Unsinn wird abgelehnt", d.ruf("/api/unterlagen", daten="[]")[0], 400)
        pruefe("kein JSON wird abgelehnt", d.ruf("/api/unterlagen", daten="xx")[0], 400)

        print("")
        print("== Schluessel")
        # Gegen einen Wegwerfordner, damit nichts Echtes angefasst wird
        code, roh = d.ruf("/api/schluessel")
        pruefe("Stand abrufbar", code, 200)
        stand = json.loads(roh)
        pruefe("Stand nennt die Umgebungsvariable",
               stand["umgebungsname"], "ANTHROPIC_API_KEY")
        pruefe("Stand enthaelt keinen Schluesselwert",
               all(k in ("da", "quelle", "endung", "datei_da", "umgebung_da",
                         "umgebungsname", "ablage") for k in stand), True)

        erfunden = "sk-ant-pruefe-" + "x" * 40
        code, roh = d.ruf("/api/schluessel",
                          daten=json.dumps({"schluessel": erfunden}))
        pruefe("eintragen geht", code, 200)
        neu = json.loads(roh)
        pruefe("danach ist einer da", neu["da"], True)
        pruefe("nur die letzten vier Zeichen kommen zurueck",
               neu["endung"], erfunden[-4:])
        pruefe("der Wert selbst kommt NICHT zurueck",
               erfunden not in roh, True)
        pruefe("auch kein Teilstueck davon", erfunden[:20] not in roh, True)

        code, roh = d.ruf("/api/schluessel")
        pruefe("er kommt auch beim Abfragen nicht zurueck",
               erfunden not in roh, True)

        pruefe("leerer Schluessel wird abgelehnt",
               d.ruf("/api/schluessel", daten=json.dumps({"schluessel": ""}))[0], 400)
        pruefe("zu kurzer wird abgelehnt",
               d.ruf("/api/schluessel", daten=json.dumps({"schluessel": "sk-x"}))[0],
               400)
        pruefe("einer mit Leerraum wird abgelehnt",
               d.ruf("/api/schluessel",
                     daten=json.dumps({"schluessel": "sk-ant-" + "y" * 30 + " z"}))[0],
               400)
        pruefe("ohne Token kein Eintragen",
               d.ruf("/api/schluessel", token=False,
                     daten=json.dumps({"schluessel": erfunden}))[0], 403)

        code, roh = d.ruf("/api/schluessel", daten=json.dumps({"loeschen": True}))
        pruefe("loeschen geht", code, 200)
        pruefe("danach ist keiner mehr da", json.loads(roh)["datei_da"], False)

        print("")
        print("== Schreibweg (unveraendert)")
        pruefe("gueltige folien.js", d.ruf("/api/folien", daten=vorher)[0], 204)
        pruefe("kaputte folien.js",
               d.ruf("/api/folien", daten="folien.push({ titel: 'x' ")[0], 400)
        pruefe("leere folien.js", d.ruf("/api/folien", daten="  ")[0], 400)
    finally:
        # Immer zurueckstellen, auch wenn oben etwas geworfen hat
        io.open(datei, "w", encoding="utf-8", newline="").write(vorher)
        if einst_vorher is None:
            if os.path.isfile(einstellungen):
                os.remove(einstellungen)
        else:
            io.open(einstellungen, "w", encoding="utf-8",
                    newline="").write(einst_vorher)
        d.aus()
        shutil.rmtree(profil, ignore_errors=True)

    jetzt = io.open(datei, encoding="utf-8", newline="").read()
    pruefe("folien.js steht wieder wie vorher", jetzt == vorher, True)
    pruefe("werkstatt.json steht wieder wie vorher",
           os.path.isfile(einstellungen) == (einst_vorher is not None), True)

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler
                          else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
