"""pruefe_gehaeuse.py -- Haelt die Oberflaeche in einem armen Gehaeuse aus?

    python werkstatt/test/pruefe_gehaeuse.py

`vscode` und `tauri` sind eingefroren. Sie duerfen hinter der Oberflaeche
zurueckbleiben, aber nicht kaputtgehen - das steht so in CLAUDE.md und ist
der Grund, warum neue Faehigkeiten als *freiwillige* HOST-Funktionen kommen.

Diese Pruefung baut genau so ein armes Gehaeuse: ein host.js mit dem
Noetigsten und ohne unterlagenLesen, waehlen, imCodeOeffnen. Danach muss

  * die Folienliste trotzdem gefuellt sein (die Oberflaeche ist
    durchgelaufen, nicht auf halbem Weg gestorben),
  * der Unterlagenbereich ausgeblendet bleiben,
  * "Im Code" abgeschaltet sein.

Ohne das merkt niemand, dass ein eingefrorenes Gehaeuse kaputt ist, bis es
jemand oeffnet.
"""

import http.server
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, HIER)
from pruefe import browser_finden                            # noqa: E402

# Nur das Pflichtteil der Schnittstelle. Bewusst ohne alles Freiwillige.
ARMES_HOST_JS = """
window.HOST = {
  name: 'arm',
  vortragName: function () { return 'arm'; },
  vorschauUrl: function () { return '../../vorlage/index.html'; },
  lesen: function () { return fetch('folien.js').then(function (r) { return r.text(); }); },
  schreiben: function () { return Promise.reject(new Error('nur lesen')); }
};
"""

fehler = 0


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s%s" % (name, ("  -> " + str(zusatz)) if zusatz else ""))


def main():
    arbeit = tempfile.mkdtemp(prefix="slidewright-gehaeuse-")
    try:
        shutil.copytree(os.path.join(WURZEL, "werkstatt"),
                        os.path.join(arbeit, "werkstatt"))
        shutil.copytree(os.path.join(WURZEL, "kern"), os.path.join(arbeit, "kern"))
        shutil.copytree(os.path.join(WURZEL, "vorlage"),
                        os.path.join(arbeit, "vorlage"))
        ui = os.path.join(arbeit, "werkstatt", "ui")
        with open(os.path.join(ui, "host.js"), "w", encoding="utf-8") as f:
            f.write(ARMES_HOST_JS)
        # Die Oberflaeche liest folien.js neben sich
        shutil.copy2(os.path.join(WURZEL, "vorlage", "folien.js"), ui)

        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]

        class Still(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **k):
                super().__init__(*a, directory=arbeit, **k)

            def log_message(self, *a):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", port), Still)
        threading.Thread(target=server.serve_forever, daemon=True).start()

        adresse = "http://127.0.0.1:%d/werkstatt/ui/index.html" % port
        with tempfile.TemporaryDirectory(prefix="sw-gehaeuse-profil-") as profil:
            ergebnis = subprocess.run([
                browser_finden(), "--headless=new", "--disable-gpu",
                "--virtual-time-budget=8000", "--user-data-dir=" + profil,
                "--dump-dom", adresse,
            ], capture_output=True, text=True, encoding="utf-8", errors="replace")
        server.shutdown()
        dom = ergebnis.stdout or ""

        pruefe("die Seite kam ueberhaupt", "<body" in dom, (ergebnis.stderr or "")[:300])
        pruefe("kein Notfalltext statt der Oberflaeche",
               "Kein Gehäuse geladen" not in dom)

        # Die Folienliste wird erst am Ende von neuLesen() gefuellt. Steht sie
        # da, ist werkstatt.js durchgelaufen.
        eintraege = len(re.findall(r'<li[^>]*>\s*<b>\d+</b>', dom))
        pruefe("Folienliste ist gefuellt", eintraege >= 9, "%d Eintraege" % eintraege)

        material = re.search(r'<section id="material"([^>]*)>', dom)
        pruefe("Unterlagenbereich ist vorhanden", bool(material))
        pruefe("Unterlagenbereich bleibt ausgeblendet",
               bool(material) and "hidden" in material.group(1),
               material.group(1) if material else "")

        for knopf in ("b-verlauf", "b-schluessel"):
            m = re.search(r'<button id="' + knopf + r'"([^>]*)>', dom)
            pruefe(knopf + " bleibt ausgeblendet",
                   bool(m) and "hidden" in m.group(1),
                   m.group(1) if m else "fehlt ganz")

        pruefe("Sprechzettel und Felder sind trotzdem da",
               'id="zetteleingabe"' in dom and 'id="feldliste"' in dom)
        pruefe("der Chat ist da", 'id="chateingabe"' in dom)
    finally:
        shutil.rmtree(arbeit, ignore_errors=True)

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler
                          else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
