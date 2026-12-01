"""messlauf_blatt.py -- Dasselbe Arbeitsblatt in Slidewright und in Claude Code.

    python werkstatt/test/messlauf_blatt.py --wirklich
        --vortrag <Vortragsordner> --material <Datei> [--material-ziel skriptum/k.md]
        [--wunsch "..."] [--ziel <Ordner fuer Bilder und PDF>] [--nur-slidewright]

Anlass (Nutzer, 29. November 2026): „die Arbeitsblaetter von Slidewright
sind um einiges schlechter als die von Claude Code“. Das hier misst es:

- Zwei gleiche Wegwerf-Projekte in %TEMP%: der Vortrag unter vortraege/
  (ohne .slidewright, mit dem kern/ der Werkstatt), das Material unter
  --material-ziel (so, wie es das README des Vortrags nennt).
- A, Slidewright: durch die echte Oberflaeche, ueber das claude.ai-Abo,
  Arbeitsblatt-Ansicht auf, den Wunsch senden, uebernehmen.
- B, Claude Code: `claude -p` im Projektordner, derselbe Wunsch, dazu: als
  HTML zum Drucken auf A4, Blatt und Loesung - so, wie die Vorbilder im
  MegaCard-Skript entstanden sind.
- Danach jede entstandene Seite als PDF (Seitenzahl) und als Bild. Dauer,
  Token, Runden je Lauf.

Kostet: zwei Laeufe gegen die Limits des claude.ai-Abos. Ohne --wirklich
passiert nichts.
"""

import base64
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))
from cdp import Browser                                      # noqa: E402
sys.path.insert(0, HIER)
import messen as MS                                          # noqa: E402
sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))

WUNSCH = "Erstelle ein Arbeitsblatt für eine Unterrichtsstunde (45 Minuten) zu diesem Vortrag."


def wert(name, vorgabe=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else vorgabe


def projekt_anlegen(ort, vortrag, material, material_ziel):
    name = os.path.basename(os.path.normpath(vortrag))
    ziel = os.path.join(ort, "vortraege", name)
    shutil.copytree(vortrag, ziel, ignore=shutil.ignore_patterns(
        ".slidewright", "*.png", "*.pdf", "blatt.js", "blatt.html", "*-arbeitsblatt.html", "*-loesung.html"))
    if os.path.isdir(os.path.join(ziel, "kern")):
        for n in os.listdir(os.path.join(WURZEL, "kern")):
            shutil.copy2(os.path.join(WURZEL, "kern", n), os.path.join(ziel, "kern", n))
    m = os.path.join(ort, material_ziel)
    os.makedirs(os.path.dirname(m), exist_ok=True)
    shutil.copy2(material, m)
    return ziel


def lauf_slidewright(projekt, wunsch, profil):
    umgebung = dict(os.environ, PYTHONIOENCODING="utf-8", APPDATA=profil)
    dienst = subprocess.Popen(
        [sys.executable, "-u", os.path.join(WURZEL, "host", "lokal", "werkstatt.py"), projekt,
         "--kein-fenster", "--abo"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
        text=True, encoding="utf-8", errors="replace", env=umgebung)
    adresse = None
    for _ in range(40):
        m = re.search(r"(http://127\.0\.0\.1:\d+/\S+)", dienst.stdout.readline() or "")
        if m:
            adresse = m.group(1)
            break
    if not adresse:
        dienst.kill()
        raise RuntimeError("Der Dienst hat keine Adresse genannt.")
    aus = {}
    t0 = time.time()
    try:
        with Browser(breite=1600, hoehe=1000) as b:
            b.oeffnen(adresse)
            b.warte("document.querySelectorAll('#folienliste li').length > 0", 60)
            b.warte("!document.getElementById('b-blatt').hidden", 30)
            b.js("document.getElementById('b-blatt').click()")
            b.warte("!document.getElementById('blattansicht').hidden", 10)
            # Erst, wenn die Zeile das Lesen nennt - der erste Lauf sendete, bevor
            # lage() da war, und das Modell las nichts
            b.warte("/claude-opus/.test(document.getElementById('sendezeile').textContent) && "
                    "/darf lesen/.test(document.getElementById('sendezeile').textContent)", 120)
            aus["sendezeile"] = b.js("document.getElementById('sendezeile').textContent")
            b.js("var f=document.getElementById('chateingabe'); f.value=%s; document.getElementById('b-chat').click()"
                 % json.dumps(wunsch))
            print("[blatt] A: gesendet, wartet …")
            b.warte("document.querySelectorAll('.karte-blatt').length > 0 || "
                    "document.querySelectorAll('#chatverlauf .nachricht.fehler').length > 0", 2400)
            aus["dauer_s"] = round(time.time() - t0)
            if not b.js("document.querySelectorAll('.karte-blatt').length"):
                aus["fehler"] = b.js("Array.prototype.slice.call(document.querySelectorAll("
                                     "'#chatverlauf .nachricht.fehler')).pop().textContent")
                return aus
            k = "document.querySelector('.karte-blatt')"
            try:
                b.warte("!/Wird gesetzt/.test(%s.textContent)" % k, 120)
            except TimeoutError:
                pass
            # Die Pruefung gegen die Quellen laeuft danach (seit 1. Dezember 2026)
            t_pruef = time.time()
            try:
                b.warte("/Gegen die Quellen geprüft:|Prüfung nicht möglich/.test((%s.querySelector('.pruefung') || {})"
                        ".textContent || '')" % k, 900)
                aus["pruefung"] = b.js("%s.querySelector('.pruefung').textContent" % k)[:3000]
                aus["pruefung_dauer_s"] = round(time.time() - t_pruef)
            except TimeoutError:
                aus["pruefung"] = "(keine)"
            aus["karte"] = b.js("%s.textContent" % k)[:4000]
            aus["liste"] = b.js("Array.prototype.map.call(%s.querySelectorAll('.leseliste li'), function (l) {"
                                " return l.textContent; })" % k)
            knopf = ("Array.prototype.filter.call(%s.querySelectorAll('button'), function (x) {"
                     " return /^Übernehmen/.test(x.textContent); })[0]" % k)
            if b.js("!!%s && !%s.disabled" % (knopf, knopf)):
                b.js(knopf + ".click()")
                b.warte("/Übernommen/.test(%s.textContent)" % k, 30)
                aus["uebernommen"] = True
            else:
                aus["uebernommen"] = False
    finally:
        dienst.kill()
    return aus


def lauf_claude(projekt, rel_vortrag, wunsch):
    prompt = ("Im Ordner %s liegt ein Vortrag (Slidewright: folien.js, index.html, kern/, README.md mit den "
              "Quellen). %s Als HTML zum Drucken auf A4, zwei Dateien in %s: arbeitsblatt.html (für die "
              "Schüler) und arbeitsblatt_loesung.html (mit Lösungen)." % (rel_vortrag, wunsch, rel_vortrag))
    umgebung = dict(os.environ)
    umgebung.pop("ANTHROPIC_API_KEY", None)
    umgebung.pop("CLAUDECODE", None)
    t0 = time.time()
    r = subprocess.run(["claude", "-p", prompt, "--model", "claude-opus-5-5",
                        "--permission-mode", "acceptEdits",
                        "--allowedTools", "Read Edit Write Glob Grep Bash",
                        "--output-format", "json", "--no-session-persistence"],
                       cwd=projekt, env=umgebung, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=3600, shell=(os.name == "nt"))
    aus = {"dauer_s": round(time.time() - t0), "prompt": prompt}
    try:
        d = json.loads(r.stdout)
        aus["antwort"] = str(d.get("result") or "")[:3000]
        aus["nutzung"] = d.get("usage")
        aus["runden"] = d.get("num_turns")
        aus["kosten_usd"] = d.get("total_cost_usd")
    except ValueError:
        aus["roh"] = (r.stdout or "")[-2000:] + (r.stderr or "")[-1000:]
    return aus


def url(pfad, zusatz=""):
    return "file:///" + pfad.replace("\\", "/").replace(" ", "%20") + zusatz


def seite_messen(b, pfad, zusatz, ziel, name):
    """Oeffnet eine Seite, druckt sie als PDF (Seitenzahl) und nimmt ein Bild auf."""
    b.oeffnen(url(pfad, zusatz))
    b.ruhe(2)
    pdf = base64.b64decode(b.ruf("Page.printToPDF", preferCSSPageSize=True, printBackground=True)["data"])
    with open(os.path.join(ziel, name + ".pdf"), "wb") as f:
        f.write(pdf)
    seiten = len(re.findall(rb"/Type\s*/Page(?![s\w])", pdf))
    b.bild(os.path.join(ziel, name + ".png"))
    text = b.js("document.body.innerText") or ""
    return {"seiten_pdf": seiten, "zeichen": len(text),
            "svg": b.js("document.querySelectorAll('svg').length"),
            "ascii_zeichnung": bool(re.search(r"\+-{3,}\+|/_\\\\", text))}


def main():
    if "--wirklich" not in sys.argv:
        print(__doc__)
        print("Nichts gesendet.")
        return 0
    vortrag, material = wert("--vortrag"), wert("--material")
    material_ziel = wert("--material-ziel", os.path.join("skript", os.path.basename(material or "x")))
    wunsch = wert("--wunsch", WUNSCH)
    if not (vortrag and material):
        print("--vortrag und --material gehoeren dazu.")
        return 1
    tmp = tempfile.mkdtemp(prefix="slidewright-blatt-")
    ziel = wert("--ziel") or os.path.join(tmp, "bilder")
    os.makedirs(ziel, exist_ok=True)
    a_proj, b_proj = os.path.join(tmp, "A-slidewright"), os.path.join(tmp, "B-claude")
    a_vortrag = projekt_anlegen(a_proj, vortrag, material, material_ziel)
    b_vortrag = projekt_anlegen(b_proj, vortrag, material, material_ziel)
    vorher = set(os.listdir(b_vortrag))
    os.makedirs(os.path.join(tmp, "profil"))

    print("[blatt] A: Slidewright …")
    a = lauf_slidewright(a_proj, wunsch, os.path.join(tmp, "profil"))
    print(json.dumps(a, ensure_ascii=False, indent=1)[:5000])
    if "--nur-slidewright" in sys.argv:
        b = {"uebersprungen": True}
    else:
        print("[blatt] B: Claude Code …")
        b = lauf_claude(b_proj, os.path.relpath(b_vortrag, b_proj).replace("\\", "/"), wunsch)
    print(json.dumps(b, ensure_ascii=False, indent=1)[:4000])

    messung = {}
    with Browser(breite=900, hoehe=6000) as br:
        if os.path.isfile(os.path.join(a_vortrag, "blatt.html")):
            seite = os.path.join(a_vortrag, "blatt.html")
            messung["A-blatt"] = seite_messen(br, seite, "", ziel, "A-blatt")
            messung["A-loesung"] = seite_messen(br, seite, "#loesung", ziel, "A-loesung")
            br.oeffnen(url(seite, "?pruefen"))
            br.ruhe(2)
            messung["A-befund"] = json.loads(br.js("(document.getElementById('pruefbefund') || {}).textContent || '{}'"))
        neu = sorted(n for n in set(os.listdir(b_vortrag)) - vorher if n.endswith(".html"))
        for n in neu:
            messung["B-" + n] = seite_messen(br, os.path.join(b_vortrag, n), "", ziel, "B-" + n[:-5])
    print(json.dumps(messung, ensure_ascii=False, indent=1))
    runden = MS.runden(os.path.join(tmp, "profil"))
    MS.zeigen(runden)
    wie = None
    if os.path.isfile(os.path.join(a_vortrag, "blatt.js")):
        import ablage as AB
        import werkstatt as WS
        try:
            obj = AB.blatt_text_pruefen(io.open(os.path.join(a_vortrag, "blatt.js"), encoding="utf-8").read())
            wie = WS.blatt_wiederholungen(obj, io.open(os.path.join(a_vortrag, "folien.js"), encoding="utf-8").read())
            print("[blatt] wie im Vortrag: %s" % (wie or "nichts"))
            print("[blatt] Aufgaben: " + " | ".join(x.get("titel", "") for x in obj.get("aufgaben") or []))
        except Exception as f:                                   # noqa: BLE001
            print("[blatt] blatt.js nicht auswertbar: %r" % (f,))
    json.dump({"A": a, "B": b, "messung": messung, "runden": [MS.kurz(e) for e in runden], "wie": wie},
              io.open(os.path.join(tmp, "ergebnis.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[blatt] Bilder und PDF: " + ziel)
    print("[blatt] Projekte: " + tmp)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
