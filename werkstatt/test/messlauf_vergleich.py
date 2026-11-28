"""messlauf_vergleich.py -- Derselbe Wunsch in Slidewright und in Claude Code.

    python werkstatt/test/messlauf_vergleich.py --wirklich
        --vortrag <Vortragsordner> --material <Datei oder Ordner>
        --folie 2 --wunsch "..." [--ziel <Ordner fuer die Bilder>]

Die Frage aus CLAUDE.md (*Was noch zu beweisen ist*): Warum macht jemand
Slidewright auf und nicht `claude` im Vortragsordner? Der Nutzer fand
(28. November 2026), dass Claude Code bessere Folien macht. Das hier misst
es, statt zu raten:

- Zwei gleiche Wegwerf-Projekte in %TEMP%: der Vortrag (ohne .slidewright,
  mit dem kern/ der Werkstatt) unter vortraege/, das Material unter skript/.
  Das Original bleibt unberuehrt.
- A, Slidewright: durch die echte Oberflaeche, ueber das claude.ai-Abo
  (Claude Code als Weg), auf der Folie den Wunsch senden, den Vorschlag
  uebernehmen.
- B, Claude Code: `claude -p` im Projektordner mit demselben Wunsch, Lesen,
  Aendern und Bash erlaubt - so, wie man es im Vortragsordner benutzt.
- Danach beide gerendert (die Folie bei Schritt 0 und mit allen Schritten,
  die Folie danach als Vergleich der Anordnung) und geprueft
  (vorschau.py --pruefen). Dauer und Token je Lauf.

Kostet: zwei Laeufe gegen die Limits des claude.ai-Abos. Ohne --wirklich
passiert nichts.
"""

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

TEXT_ENDUNGEN = (".md", ".txt", ".cs", ".py", ".java")


def wert(name, vorgabe=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else vorgabe


def projekt_anlegen(ort, vortrag, material):
    name = os.path.basename(os.path.normpath(vortrag))
    ziel = os.path.join(ort, "vortraege", name)
    shutil.copytree(vortrag, ziel, ignore=shutil.ignore_patterns(".slidewright", "*.png", "*.pdf"))
    # Das kern/ der Werkstatt - beide Laeufe mit denselben Bauteilen
    if os.path.isdir(os.path.join(ziel, "kern")):
        for n in os.listdir(os.path.join(WURZEL, "kern")):
            shutil.copy2(os.path.join(WURZEL, "kern", n), os.path.join(ziel, "kern", n))
    os.makedirs(os.path.join(ort, "skript"))
    quellen = [material] if os.path.isfile(material) else [
        os.path.join(material, n) for n in sorted(os.listdir(material)) if n.endswith(TEXT_ENDUNGEN)]
    for q in quellen:
        shutil.copy2(q, os.path.join(ort, "skript", os.path.basename(q)))
    return ziel


def lauf_slidewright(projekt, folie, wunsch, profil):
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
            b.js("document.querySelectorAll('#folienliste li')[%d].click()" % (folie - 1))
            b.ruhe(1)
            b.js("document.querySelector('.reiter[data-seite=chat]').click()")
            b.warte("/claude-opus/.test(document.getElementById('sendezeile').textContent)", 120)
            aus["sendezeile"] = b.js("document.getElementById('sendezeile').textContent")
            karten = b.js("document.querySelectorAll('.karte-ki').length")
            fehler = b.js("document.querySelectorAll('#chatverlauf .nachricht.fehler').length")
            b.js("var f=document.getElementById('chateingabe'); f.value=%s; document.getElementById('b-chat').click()"
                 % json.dumps(wunsch))
            print("[vergleich] A: gesendet, wartet …")
            b.warte("document.querySelectorAll('.karte-ki').length > %d || "
                    "document.querySelectorAll('#chatverlauf .nachricht.fehler').length > %d" % (karten, fehler), 1500)
            aus["dauer_s"] = round(time.time() - t0)
            if b.js("document.querySelectorAll('.karte-ki').length") <= karten:
                aus["fehler"] = b.js("Array.prototype.slice.call(document.querySelectorAll('#chatverlauf .nachricht.fehler')).pop().textContent")
                return aus
            k = "document.querySelectorAll('.karte-ki')[%d]" % karten
            try:
                b.warte("!%s.querySelector('.befund') || /befund (gut|warn|schlecht)/.test(%s.querySelector('.befund').className)"
                        % (k, k), 120)
            except TimeoutError:
                pass
            aus["karte"] = b.js("%s.textContent" % k)[:3000]
            aus["liste"] = b.js("Array.prototype.map.call(%s.querySelectorAll('.leseliste li'), function (l) {"
                                " return l.textContent; })" % k)
            aus["befund"] = b.js("(%s.querySelector('.befund') || {}).textContent || ''" % k)
            knopf = ("Array.prototype.filter.call(%s.querySelectorAll('button'), function (x) {"
                     " return /^Übernehmen/.test(x.textContent); })[0]" % k)
            if b.js("!!%s && !%s.disabled" % (knopf, knopf)):
                b.js(knopf + ".click()")
                b.ruhe(4)
                aus["uebernommen"] = True
            else:
                aus["uebernommen"] = False
    finally:
        dienst.kill()
    return aus


def lauf_claude(projekt, rel_vortrag, folie, titel, wunsch):
    prompt = ("Im Ordner %s liegt ein Vortrag (Slidewright: folien.js, index.html, kern/). "
              "Ändere Folie %d („%s“): %s" % (rel_vortrag, folie, titel, wunsch))
    umgebung = dict(os.environ)
    umgebung.pop("ANTHROPIC_API_KEY", None)
    umgebung.pop("CLAUDECODE", None)
    t0 = time.time()
    r = subprocess.run(["claude", "-p", prompt, "--model", "claude-opus-5-5",
                        "--permission-mode", "acceptEdits",
                        "--allowedTools", "Read Edit Write Glob Grep Bash",
                        "--output-format", "json", "--no-session-persistence"],
                       cwd=projekt, env=umgebung, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=2400, shell=(os.name == "nt"))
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


def rendern(vortrag, folie, ziel, name):
    os.makedirs(ziel, exist_ok=True)
    bilder = {}
    for art, extra in (("alle", []), ("schritt0", ["-s", "0"])):
        unter = os.path.join(ziel, name + "-" + art)
        subprocess.run([sys.executable, os.path.join(WURZEL, "werkzeug", "vorschau.py"), vortrag, str(folie)] + extra +
                       ["-o", unter], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        bilder[art] = unter
    nachbar = os.path.join(ziel, name + "-nachbar")
    subprocess.run([sys.executable, os.path.join(WURZEL, "werkzeug", "vorschau.py"), vortrag, str(folie + 1),
                    "-o", nachbar], capture_output=True, text=True, encoding="utf-8", errors="replace",
                   env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    bilder["nachbar"] = nachbar
    p = subprocess.run([sys.executable, os.path.join(WURZEL, "werkzeug", "vorschau.py"), vortrag, "--pruefen"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    return bilder, (p.stdout or "")[-1500:]


def main():
    if "--wirklich" not in sys.argv:
        print(__doc__)
        print("Nichts gesendet.")
        return 0
    vortrag, material = wert("--vortrag"), wert("--material")
    folie, wunsch = int(wert("--folie", "2")), wert("--wunsch")
    if not (vortrag and material and wunsch):
        print("--vortrag, --material und --wunsch gehoeren dazu.")
        return 1
    tmp = tempfile.mkdtemp(prefix="slidewright-vergleich-")
    ziel = wert("--ziel") or os.path.join(tmp, "bilder")
    a_proj, b_proj = os.path.join(tmp, "A-slidewright"), os.path.join(tmp, "B-claude")
    a_vortrag = projekt_anlegen(a_proj, vortrag, material)
    b_vortrag = projekt_anlegen(b_proj, vortrag, material)
    titel = re.findall(r"titel: '([^']*)'", io.open(os.path.join(a_vortrag, "folien.js"), encoding="utf-8").read())
    titel = titel[folie - 1] if len(titel) >= folie else "?"
    os.makedirs(os.path.join(tmp, "profil"))
    _, vorher = rendern(a_vortrag, folie, ziel, "0-vorher")
    print("[vergleich] vorher:\n" + vorher)

    print("[vergleich] A: Slidewright …")
    a = lauf_slidewright(a_proj, folie, wunsch, os.path.join(tmp, "profil"))
    print(json.dumps(a, ensure_ascii=False, indent=1)[:4000])
    print("[vergleich] B: Claude Code …")
    rel = os.path.relpath(b_vortrag, b_proj).replace("\\", "/")
    b = lauf_claude(b_proj, rel, folie, titel, wunsch)
    print(json.dumps(b, ensure_ascii=False, indent=1)[:4000])

    _, a_pruef = rendern(a_vortrag, folie, ziel, "A-slidewright")
    _, b_pruef = rendern(b_vortrag, folie, ziel, "B-claude")
    print("[vergleich] A pruefen:\n" + a_pruef)
    print("[vergleich] B pruefen:\n" + b_pruef)
    json.dump({"A": a, "B": b, "A_pruefen": a_pruef, "B_pruefen": b_pruef},
              io.open(os.path.join(tmp, "ergebnis.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[vergleich] Bilder: " + ziel)
    print("[vergleich] Projekte: " + tmp)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
