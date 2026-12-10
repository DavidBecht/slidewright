"""pruefe_export.py -- Ein Vortrag als eine Datei: baut er, laeuft er, bleibt er still?

    python werkstatt/test/pruefe_export.py

Zwei Teile:

1. host/lokal/einzeldatei.py gegen eigens gebaute Vortraege (ohne Browser):
   was eingebettet wird, was abgelehnt wird, was nie mitgehen darf
   (werkstatt.json, .slidewright/, Pfade dieses Rechners).
2. Die exportierte Vorlage im Browser, allein in einem leeren Ordner:
   keine einzige Anfrage ausser an sich selbst, keine Ausnahme, gleich
   viele Folien, und jede Folie im Druckbild Pixel fuer Pixel wie das
   Original. Fuer beide ist das Netz gesperrt (Proxy ins Leere), damit
   die Webschrift des Originals den Vergleich nicht verfaelscht.

Rueckgabewert 0, wenn alles besteht.
"""

import base64
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
sys.path.insert(0, os.path.join(WURZEL, "werkzeug"))
sys.path.insert(0, HIER)
import einzeldatei as E                                       # noqa: E402
from cdp import Browser                                       # noqa: E402

fehler = 0


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s  -> %s" % (name, str(zusatz)[:300]))


def wirft(name, fn, enthaelt=""):
    try:
        fn()
    except E.ExportFehler as e:
        pruefe(name, enthaelt in str(e), str(e))
        return
    except Exception as e:                                    # noqa: BLE001
        pruefe(name, False, "falsche Ausnahme: %r" % e)
        return
    pruefe(name, False, "warf nicht")


def schreiben(pfad, text):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with io.open(pfad, "w", encoding="utf-8", newline="") as f:
        f.write(text)


LADER = """<script>
(function () {
  var q = location.search;
  [%s]
    .forEach(function (d) { document.write('<script src="' + d + q + '"><\\/script>'); });
})();
</script>"""


def vortrag(wurzel, name, kopf="", skripte=("folien.js",), folien="window.X = 1;", extra=None):
    ordner = os.path.join(wurzel, name)
    liste = ", ".join("'%s'" % s for s in skripte)
    schreiben(os.path.join(ordner, "index.html"),
              "<!doctype html>\n<html><head><meta charset=\"utf-8\"><title>T</title>%s</head>"
              "<body><p id=\"p\">x</p>\n%s\n</body></html>\n" % (kopf, LADER % liste))
    schreiben(os.path.join(ordner, "folien.js"), folien)
    for rel, text in (extra or {}).items():
        schreiben(os.path.join(ordner, rel), text)
    return ordner


def url(pfad):
    return urllib.parse.urljoin("file:", urllib.request.pathname2url(os.path.abspath(pfad)))


def teil_ohne_browser(tmp):
    print("== Bauen und Ablehnen (ohne Browser)")
    schreiben(os.path.join(tmp, "kern", "k.js"), "window.K = 'kern';")
    schreiben(os.path.join(tmp, "kern", "k.css"), "body { color: red; }")

    o = vortrag(tmp, "gut", kopf='<link rel="stylesheet" href="../kern/k.css">'
                '<link rel="stylesheet" href="eigen.css">'
                '<link href="https://fonts.googleapis.com/css2?family=X" rel="stylesheet">',
                skripte=("../kern/k.js", "folien.js"),
                folien="var s = '</script><script>alert(1)</script>'; var t = '<!-- x';",
                extra={"eigen.css": "p { margin: 0; } /* </style> */",
                       "werkstatt.json": '{"chat": [{"wunsch": "GEHEIMER-CHAT"}]}',
                       ".slidewright/verlauf/a.js": "GEHEIMER-SCHNAPPSCHUSS"})
    e = E.bauen(o)
    h = e["html"]
    pruefe("eingebettet in Reihenfolge",
           e["eingebettet"] == ["../kern/k.css", "eigen.css", "../kern/k.js", "folien.js"], e["eingebettet"])
    pruefe("Webschrift entfernt und genannt",
           "googleapis" not in h and any("googleapis" in u for u in e["entfernt"]), e["entfernt"])
    pruefe("kein <link> und kein src= mehr", "<link" not in h and "src=" not in h.replace('src="\' + d', ""))
    pruefe("</script> im Code wird entschaerft", "<\\/script><script>alert(1)<\\/script>" in h, h[-600:])
    pruefe("<!-- im Code wird entschaerft", "<\\!-- x" in h)
    pruefe("</style> im Stil wird entschaerft", "<\\/style>" in h)
    pruefe("werkstatt.json geht nicht mit", "GEHEIMER-CHAT" not in h)
    pruefe(".slidewright/ geht nicht mit", "GEHEIMER-SCHNAPPSCHUSS" not in h)
    pruefe("Name nach dem Ordner", e["name"] == "gut.html", e["name"])
    pruefe("ein Kopf sagt, woher die Datei kommt", "Erzeugt aus gut/index.html" in h)

    wirft("ohne index.html", lambda: E.bauen(os.path.join(tmp, "kern")), "index.html")
    o = vortrag(tmp, "fehlt", skripte=("gibtsnicht.js",))
    wirft("eine fehlende Datei", lambda: E.bauen(o), "fehlt")
    o = vortrag(tmp, "raus", skripte=("../../geheim.js",))
    schreiben(os.path.join(os.path.dirname(tmp), "geheim.js"), "x")
    wirft("ausserhalb von Vortrag und kern/", lambda: E.bauen(o), "ausserhalb")
    os.remove(os.path.join(os.path.dirname(tmp), "geheim.js"))
    o = vortrag(tmp, "nachbar", skripte=("../gut/folien.js",))
    wirft("ein Nachbarvortrag ist nicht kern/", lambda: E.bauen(o), "ausserhalb")
    o = vortrag(tmp, "punkt", skripte=(".slidewright/verlauf/a.js",),
                extra={".slidewright/verlauf/a.js": "x"})
    wirft("aus einem Punktordner", lambda: E.bauen(o), "Punkt")
    o = vortrag(tmp, "art", skripte=("werkstatt.json",), extra={"werkstatt.json": "{}"})
    wirft("nur .js und .css", lambda: E.bauen(o), ".js und .css")
    o = vortrag(tmp, "abs", skripte=("/etc/x.js",))
    wirft("absoluter Pfad", lambda: E.bauen(o), "Absolut")
    o = vortrag(tmp, "netzskript", skripte=("https://cdn.example/x.js",))
    wirft("ein Skript aus dem Netz im Lader", lambda: E.bauen(o), "Netz")
    o = vortrag(tmp, "icon", kopf='<link rel="icon" href="i.png">')
    wirft("ein Symbol, das nicht eingebettet wird", lambda: E.bauen(o), "icon")
    o = vortrag(tmp, "bild", folien="1;")
    schreiben(os.path.join(o, "index.html"),
              io.open(os.path.join(o, "index.html"), encoding="utf-8").read()
              .replace('<p id="p">x</p>', '<img src="bild.png">'))
    wirft("ein Bild, das nicht eingebettet wird", lambda: E.bauen(o), "src/href")
    o = vortrag(tmp, "fremdlader")
    schreiben(os.path.join(o, "index.html"),
              "<html><body><script>var l=['folien.js'];for(var i in l)"
              "document.write('<script src=\"'+l[i]+'\"></scr'+'ipt>');</script></body></html>")
    wirft("ein Lader, den der Export nicht kennt", lambda: E.bauen(o), "nicht kennt")
    o = vortrag(tmp, "leer")
    schreiben(os.path.join(o, "index.html"), "<html><body><p>nichts</p></body></html>")
    wirft("eine index.html ohne Dateien", lambda: E.bauen(o), "keine Dateien")
    o = vortrag(tmp, "pfad", folien="var p = %r;" % os.path.join(tmp, "pfad"))
    wirft("ein Pfad dieses Rechners in folien.js", lambda: E.bauen(o), "Pfad dieses Rechners")
    o = vortrag(tmp, "schlicht")
    schreiben(os.path.join(o, "index.html"),
              '<!doctype html><html><body><script src="folien.js"></script>'
              '<script src="https://cdn.example/y.js"></script></body></html>')
    e = E.bauen(o)
    pruefe("schlichtes <script src> wird eingebettet", e["eingebettet"] == ["folien.js"], e)
    pruefe("... ein Skript aus dem Netz entfernt und genannt",
           e["entfernt"] == ["https://cdn.example/y.js"] and "cdn.example" not in e["html"], e["entfernt"])
    o = vortrag(tmp, "leerliste", skripte=())
    wirft("ein Lader ohne Dateien", lambda: E.bauen(o), "nennt keine Dateien")
    o = vortrag(tmp, "andererlink", kopf='<link rel="author" href="leute.txt">')
    wirft("ein anderer Verweis auf eine Datei bleibt nicht still stehen", lambda: E.bauen(o), "src/href")

    print("== Als Kommandozeile")
    import subprocess
    skript = os.path.join(WURZEL, "host", "lokal", "einzeldatei.py")
    ziel = os.path.join(tmp, "cli.html")
    r = subprocess.run([sys.executable, skript, os.path.join(tmp, "gut"), "-o", ziel],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    pruefe("baut die Datei", r.returncode == 0 and os.path.isfile(ziel), r.stdout + r.stderr)
    pruefe("nennt, was eingebettet und was entfernt wurde",
           "eingebettet:" in r.stdout and "entfernt (Netz)" in r.stdout, r.stdout)
    r = subprocess.run([sys.executable, skript, os.path.join(tmp, "fehlt")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=tmp)
    pruefe("ein Fehler: Rueckgabewert und ein Satz", r.returncode != 0 and "fehlt" in r.stderr, r.stderr)
    r = subprocess.run([sys.executable, skript, os.path.join(tmp, "gut")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=tmp)
    pruefe("ohne -o: <name>.html im aktuellen Ordner", os.path.isfile(os.path.join(tmp, "gut.html")),
           r.stdout + r.stderr)

    o = vortrag(tmp, "gross")
    with open(os.path.join(o, "folien.js"), "wb") as f:
        f.truncate(E.GROESSE_MAX + 1)
    wirft("eine Datei ueber der Grenze", lambda: E.bauen(o), "gross")


def druckbild(b, adresse):
    """Alle Folien untereinander, wie im PDF: ?druck stellt jede in ihren
    Endzustand, die Druckansicht stapelt sie. Ohne die Druckansicht zeigte
    das Bild nur die erste Folie - ein Vergleich, der fast nichts prueft."""
    b.ruf("Emulation.setEmulatedMedia", media="print")
    b.oeffnen(adresse)
    b.warte("document.querySelectorAll('.folie').length > 0", 20)
    b.ruhe(1.5)
    # Eine CSS-Animation, die beim Bild an einer etwas anderen Stelle steht,
    # machte sonst Pixel verschieden, die nichts mit dem Export zu tun haben.
    # In beiden Fassungen gleich: Animationen und Uebergaenge an ihr Ende.
    b.js("(function(){var s=document.createElement('style');"
         "s.textContent='*,*::before,*::after{animation-duration:0s!important;"
         "animation-delay:0s!important;transition:none!important}';"
         "document.head.appendChild(s);})()")
    b.ruhe(0.5)
    anzahl = b.js("document.querySelectorAll('.folie').length")
    inhalt = b.js("Array.prototype.map.call(document.querySelectorAll('.folie'),"
                  "function (f) { return f.outerHTML; })")
    hoehe = b.js("Math.ceil(document.documentElement.scrollHeight)")
    b.ruf("Emulation.setDeviceMetricsOverride", width=1280, height=min(hoehe, 16000),
          deviceScaleFactor=1, mobile=False)
    b.ruhe(0.5)
    bild = base64.b64decode(b.ruf("Page.captureScreenshot", format="png",
                                  captureBeyondViewport=True)["data"])
    b.ruf("Emulation.clearDeviceMetricsOverride")
    b.ruf("Emulation.setEmulatedMedia", media="")
    return anzahl, bild, hoehe, inhalt


def teil_bauteile():
    print("== Unbenutzte Bauteile fallen weg (29. November 2026)")
    code = io.open(os.path.join(WURZEL, "kern", "bauteile.js"), encoding="utf-8", newline="").read()
    alle = re.findall(r"/\* bauteil:(\w+) \*/", code)
    e = E.bauen(os.path.join(WURZEL, "vorlage"))
    pruefe("die Vorlage benutzt keines: alle weg", sorted(e["weggelassen"]) == sorted(alle), e["weggelassen"])
    pruefe("... aber der gemeinsame Rahmen bleibt", "window.BAUTEIL" in e["html"] and "bauteil:" not in e["html"])
    k, weg = E.bauteile_kuerzen(code, ["BAUTEIL.qlernen({})"])
    pruefe("qlernen behaelt gitterwelt", sorted(set(alle) - set(weg)) == ["gitterwelt", "qlernen"], weg)
    for dyn in ("BAUTEIL['netz']({})", "var B = BAUTEIL; B.netz()", "window['BAUTEIL'].netz()",
                "BAUTEIL.beispiel('netz')", "f(BAUTEIL)", "BAUTEIL . namen()"):
        pruefe("dynamisch angesprochen, alles bleibt: " + dyn, E.bauteile_kuerzen(code, [dyn]) == (code, []))
    pruefe("ohne Marken bleibt alles", E.bauteile_kuerzen("var x = 1;", ["BAUTEIL.netz()"]) == ("var x = 1;", []))
    # sicherheits-pruefer 0.8.0, N5 und M4
    for dyn in ("BAUTEIL?.netz({})", "const B = BAUTEIL\nB.netz({})", "x = [BAUTEIL]"):
        pruefe("unklar angesprochen, alles bleibt: " + dyn.replace("\n", " "), E.bauteile_kuerzen(code, [dyn]) == (code, []))
    crlf = code.replace("\n", "\r\n")
    k2, weg2 = E.bauteile_kuerzen(crlf, ["BAUTEIL.qlernen({})"])
    pruefe("mit CRLF wird genauso gekuerzt", sorted(set(alle) - set(weg2)) == ["gitterwelt", "qlernen"] and
           "/* bauteil:netz */" not in k2 and "\r\n" in k2, weg2)
    import time as _t
    boese = "/* bauteil:a */\n" * 60000
    t0 = _t.time()
    pruefe("60 000 offene Marken: nichts gekuerzt", E.bauteile_kuerzen(boese, ["BAUTEIL.a()"]) == (boese, []))
    pruefe("... und schnell (unter einer Sekunde)", _t.time() - t0 < 1.0, _t.time() - t0)
    viele = "".join("/* bauteil:b%d */\nx\n/* /bauteil:b%d */\n" % (i, i) for i in range(65))
    pruefe("mehr als 64 Bloecke: nichts gekuerzt", E.bauteile_kuerzen(viele, ["BAUTEIL.b1()"]) == (viele, []))
    gross = code + "/*" + "x" * E.BIBLIOTHEK_MAX + "*/"
    pruefe("groesser als 2 MB: nichts gekuerzt", E.bauteile_kuerzen(gross, ["BAUTEIL.netz()"]) == (gross, []))
    pruefe("ein Leerzeichen im Aufruf zaehlt mit",
           "netz" not in E.bauteile_kuerzen(code, ["BAUTEIL . netz({})"])[1])
    pruefe("ein Kommentar mit dem Namen haelt ihn (lieber zu viel als zu wenig)",
           "netz" not in E.bauteile_kuerzen(code, ["// BAUTEIL.netz kommt spaeter"])[1])


def teil_im_browser(tmp):
    print("== Die exportierte Vorlage im Browser")
    e = E.bauen(os.path.join(WURZEL, "vorlage"))
    allein = os.path.join(tmp, "allein")
    os.makedirs(allein)
    datei = os.path.join(allein, e["name"])
    with io.open(datei, "w", encoding="utf-8", newline="") as f:
        f.write(e["html"])
    pruefe("der Ordner enthaelt nur die eine Datei", os.listdir(allein) == [e["name"]])

    gesperrt = ["--proxy-server=http://127.0.0.1:9", "--proxy-bypass-list=<-loopback>",
                "--allow-file-access-from-files"]
    with Browser(breite=1280, hoehe=720, zusatz=gesperrt) as b:
        b.netz_mitschreiben()
        b.oeffnen(url(datei))
        b.warte("document.querySelector('.folie.aktiv')", 20)
        b.ruhe(1.5)
        fremd = [u for u in b.anfragen if u != url(datei) and not u.startswith("data:")]
        pruefe("beim Oeffnen keine einzige Anfrage ausser an sich selbst", not fremd, fremd)
        pruefe("keine Ausnahme beim Oeffnen", not b.ausnahmen, b.ausnahmen)
        # Einmal durch alle Folien und Schritte
        for _ in range(60):
            b.js("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', bubbles: true}))")
            b.ruhe(0.05)
        b.ruhe(1)
        fremd = [u for u in b.anfragen if u != url(datei) and not u.startswith("data:")]
        pruefe("auch beim Durchblaettern keine Anfrage", not fremd, fremd)
        pruefe("auch beim Durchblaettern keine Ausnahme", not b.ausnahmen, b.ausnahmen)
        pruefe("am Ende auf der letzten Folie",
               b.js("document.querySelector('.folie.aktiv').getAttribute('data-nr') == "
                    "document.querySelectorAll('.folie').length"))

        # Wie in der Vorschau von SharePoint und OneDrive: die Datei als srcdoc
        # in einem abgeschotteten Rahmen (Herkunft null). Dort wirft
        # history.replaceState - vor 0.18.1 bei jedem Schritt, und Uebersicht
        # und Fernsteuerung fielen mit aus (Nutzer, 10. Dezember 2026).
        lauscher = ("<script>window.addEventListener('error',function(e){parent.postMessage({fehler:String(e.message)},'*')});"
                    "window.addEventListener('unhandledrejection',function(e){parent.postMessage({fehler:'promise: '+e.reason},'*')});"
                    "window.addEventListener('message',function(e){if(e.data!=='weiter')return;"
                    "document.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}));"
                    "document.dispatchEvent(new KeyboardEvent('keydown',{key:'f',bubbles:true}));"
                    "var a=document.querySelector('.folie.aktiv');parent.postMessage({nr:a&&a.getAttribute('data-nr'),"
                    "n:document.querySelectorAll('.folie').length,"
                    "markiert:document.querySelectorAll('#uebersicht .aktuell, .uebersicht .aktuell').length},'*')});</script>")
        inhalt = e["html"].replace("<head>", "<head>" + lauscher, 1)
        rahmen = os.path.join(tmp, "sharepoint.html")
        with io.open(rahmen, "w", encoding="utf-8") as f:
            f.write("<!doctype html><meta charset=utf-8><body><script>window.FEHLER=[];window.STAND=null;"
                    "addEventListener('message',function(e){if(e.data.fehler)FEHLER.push(e.data.fehler);"
                    "if(e.data.nr!==undefined)STAND=e.data});</script>"
                    "<iframe id=r sandbox='allow-scripts' width=1280 height=720></iframe><script>"
                    "document.getElementById('r').srcdoc=" + json.dumps(inhalt).replace("</", "<\\/") + ";</script>")
        b.oeffnen(url(rahmen))
        b.ruhe(2)
        for _ in range(60):
            b.js("document.getElementById('r').contentWindow.postMessage('weiter','*')")
            b.ruhe(0.05)
        b.ruhe(1)
        stand = b.js("window.STAND")
        pruefe("abgeschottet als srcdoc (SharePoint): keine Ausnahme beim Durchblaettern",
               b.js("window.FEHLER.length") == 0 and stand is not None, b.js("window.FEHLER.slice(0,3)"))
        pruefe("... und am Ende auf der letzten Folie", stand and stand["nr"] == str(stand["n"]), stand)

        n_export, bild_export, h_export, dom_export = druckbild(b, url(datei) + "?druck")
        n_orig, bild_orig, h_orig, dom_orig = druckbild(
            b, url(os.path.join(WURZEL, "vorlage", "index.html")) + "?druck")
        anders = [i + 1 for i, (x, y) in enumerate(zip(dom_export, dom_orig)) if x != y]
        pruefe("jede Folie zeichengleich wie im Original", not anders and dom_export,
               "abweichend: Folie " + ", ".join(map(str, anders)))
        pruefe("gleich viele Folien wie das Original", n_export == n_orig and n_export > 0,
               (n_export, n_orig))
        # Das Bild muss wirklich alle Folien zeigen, sonst prueft der
        # Vergleich nur die erste
        pruefe("das Druckbild zeigt alle Folien untereinander",
               h_export >= n_export * 600 and h_export == h_orig, (h_export, h_orig, n_export))
        gleich = hashlib.sha256(bild_export).digest() == hashlib.sha256(bild_orig).digest()
        ziel = os.path.join(tempfile.gettempdir(), "slidewright-export")
        os.makedirs(ziel, exist_ok=True)
        for name, bild in (("export.png", bild_export), ("original.png", bild_orig)):
            with open(os.path.join(ziel, name), "wb") as f:
                f.write(bild)
        pruefe("alle Folien im Druckbild Pixel fuer Pixel wie das Original", gleich,
               "Bilder in " + ziel)
        print("     Bilder: " + ziel)


def teil_werkstatt(tmp):
    """Der Knopf in der echten Werkstatt: Klick, neben die index.html, vergleichen."""
    print("== Der Knopf in der Werkstatt")
    import json
    import pruefe_ki_oberflaeche as P
    welt = P.Welt()
    # Was nie mitgehen darf, liegt im Vortragsordner bereit
    schreiben(os.path.join(welt.vortrag, "werkstatt.json"),
              json.dumps({"chat": [{"folie": 1, "wunsch": "GEHEIMER-CHAT"}]}))
    dienst, adresse = P.dienst_starten(welt)
    ablage = os.path.join(tmp, "downloads")
    os.makedirs(ablage)
    try:
        # Ohne Token geht nichts
        basis = adresse.split("/werkstatt/")[0]
        try:
            urllib.request.urlopen(basis + "/api/export?vortrag=probe", timeout=10)
            code = 200
        except urllib.error.HTTPError as e:
            code = e.code
        pruefe("Export ohne Token: 403", code == 403, code)
        token = urllib.parse.parse_qs(urllib.parse.urlparse(adresse).query)["t"][0]
        try:
            urllib.request.urlopen(basis + "/api/export?vortrag=../kern&t=" + token, timeout=10)
            code = 200
        except urllib.error.HTTPError as e:
            code = e.code
        pruefe("Export mit fremder Kennung: 409", code == 409, code)
        for frage, erwartet in (("?vortrag=probe", 403), ("?vortrag=../kern&t=" + token, 409)):
            try:
                urllib.request.urlopen(urllib.request.Request(basis + "/api/veroeffentlichen" + frage,
                                                              data=b"{}", method="POST"), timeout=10)
                code = 200
            except urllib.error.HTTPError as e:
                code = e.code
            pruefe("Veroeffentlichen %s: %d" % ("ohne Token" if erwartet == 403 else "mit fremder Kennung", erwartet),
                   code == erwartet, code)

        with Browser() as b:
            try:
                b.ruf("Browser.setDownloadBehavior", behavior="allow", downloadPath=ablage)
            except RuntimeError:
                b.ruf("Page.setDownloadBehavior", behavior="allow", downloadPath=ablage)
            b.oeffnen(adresse)
            # Unter Last auf dem Laeufer von GitHub dauerte das mehr als 20 s
            b.warte("document.querySelectorAll('#folienliste li').length > 0", 60)
            b.warte("!document.getElementById('b-export').hidden", 20)
            pruefe("der Knopf ist da", True)

            # Mit ungespeicherten Aenderungen wird nicht exportiert
            datei = os.path.join(welt.vortrag, "probe.html")
            b.js("document.getElementById('speicherstand').classList.add('offen')")
            b.js("document.getElementById('b-export').click()")
            b.ruhe(1)
            pruefe("ungespeichert: nichts geschrieben, ein Satz dazu",
                   not os.path.exists(datei) and "ungespeichert" in b.js("document.getElementById('meldung').textContent"),
                   b.js("document.getElementById('meldung').textContent"))
            b.js("document.getElementById('speicherstand').classList.remove('offen')")

            # Seit 29. November 2026: neben die index.html, nicht herunterladen
            b.js("document.getElementById('b-export').click()")
            for _ in range(100):
                if os.path.isfile(datei):
                    break
                b.ruhe(0.1)
            pruefe("probe.html neben der index.html", os.path.isfile(datei), os.listdir(welt.vortrag))
            pruefe("nichts heruntergeladen", not os.listdir(ablage), os.listdir(ablage))
            if os.path.isfile(datei):
                inhalt = io.open(datei, encoding="utf-8", newline="").read()
                pruefe("genau die gebaute Datei", inhalt == E.bauen(welt.vortrag)["html"])
                pruefe("ohne Chat", "GEHEIMER-CHAT" not in inhalt)
                pruefe("traegt die Marke im Kopf", E.MARKE in inhalt[:600])
            b.warte("document.getElementById('b-meldeknopf')", 5)
            meldung = b.js("document.getElementById('meldung').textContent")
            print("     Meldung: " + meldung)
            pruefe("die Meldung nennt Name, Groesse und die entfernten Webschriften",
                   "probe.html" in meldung and "KB" in meldung and "Netz entfernt" in meldung, meldung)
            b.js("document.getElementById('b-meldeknopf').click()")
            b.ruhe(0.8)
            pruefe("Im Explorer zeigen: kein Fehler", "schlecht" not in b.js("document.getElementById('meldung').className"),
                   b.js("document.getElementById('meldung').textContent"))

            # Seit 9. Dezember 2026 steht Veroeffentlichen auch rechts in der
            # Reiterleiste ueber den Folien (wie beim Arbeitsblatt) - nur dort
            sichtbar = ("(function(){var k=document.getElementById('b-folien-veroeffentlichen');"
                        "return !!k && k.offsetHeight > 0 && !k.disabled;})()")
            b.warte(sichtbar, 10)
            pruefe("Veroeffentlichen steht in der Reiterleiste ueber den Folien", b.js(sichtbar))
            if b.js("!!document.querySelector('#ansichten [data-ansicht=blatt]')"):
                b.js("document.querySelector('#ansichten [data-ansicht=blatt]').click()")
                b.warte("!document.getElementById('blattansicht').hidden", 10)
                pruefe("... beim Arbeitsblatt nicht (dort hat es seinen eigenen)",
                       not b.js("!!document.getElementById('b-folien-veroeffentlichen')"))
                b.js("document.querySelector('#ansichten [data-ansicht=folien]').click()")
                b.warte(sichtbar, 10)

            # Ein zweites Mal ersetzt die eigene Datei - ueber den Knopf in der Reiterleiste
            schreiben(os.path.join(welt.vortrag, "folien.js"),
                      io.open(os.path.join(welt.vortrag, "folien.js"), encoding="utf-8").read() + "\n// zweite Fassung\n")
            b.js("document.getElementById('b-folien-veroeffentlichen').click()")
            for _ in range(100):
                if "zweite Fassung" in io.open(datei, encoding="utf-8").read():
                    break
                b.ruhe(0.1)
            pruefe("ein zweites Veroeffentlichen ersetzt die Datei",
                   "zweite Fassung" in io.open(datei, encoding="utf-8").read())

            # Eine eigene Datei des Nutzers mit diesem Namen bleibt
            schreiben(datei, "<!doctype html><p>Meine eigene Seite</p>")
            b.ruhe(2.8)
            b.js("document.getElementById('b-export').click()")
            b.warte("document.getElementById('meldung').className.indexOf('schlecht') >= 0", 10)
            pruefe("eine eigene probe.html bleibt unangetastet",
                   io.open(datei, encoding="utf-8").read() == "<!doctype html><p>Meine eigene Seite</p>")
            pruefe("... mit einem Satz dazu", "eigene" in b.js("document.getElementById('meldung').textContent"),
                   b.js("document.getElementById('meldung').textContent"))
            pruefe("keine Ausnahme in der Werkstatt", not b.ausnahmen, b.ausnahmen)
    finally:
        dienst.kill()
        welt.weg()


def teil_ohne_kern(tmp):
    """Ein Vortrag ohne eigenes kern/ (seit 2. Dezember 2026): Der Export nimmt
    das kern/ der Werkstatt, die Datei laeuft fuer sich und zeigt keinen
    Hinweis; vorschau.py misst ihn ueber eine Wegwerfkopie mit kern/."""
    import subprocess
    import ablage as A
    print("== Ein Vortrag ohne eigenes kern/")
    projekt = os.path.join(tmp, "ohnekern")
    os.makedirs(projekt)
    A.projekt_setzen(projekt)
    try:
        v = A.neuer_vortrag("vortraege/Ohne", WURZEL, titel="Ohne kern")
    finally:
        A.projekt_setzen(None)
    pruefe("angelegt ohne kern/", not os.path.lexists(os.path.join(v, "kern")))
    e = E.bauen(v)
    html = e["html"]
    pruefe("Export: helfer.js, vortrag.js und stil.css der Werkstatt eingebettet",
           "window.H = (function" in html and "kern-fassung:" in html and "#ohne-slidewright" in html,
           e.get("eingebettet"))
    ziel = os.path.join(tmp, "ohne-kern.html")
    with io.open(ziel, "w", encoding="utf-8", newline="") as f:
        f.write(html)
    with Browser(zusatz=["--proxy-server=http://127.0.0.1:9"]) as b:
        b.oeffnen(url(ziel))
        b.warte("document.querySelectorAll('.folie').length > 0", 15)
        pruefe("... die Datei laeuft fuer sich, der Hinweis ist unsichtbar",
               b.js("getComputedStyle(document.getElementById('ohne-slidewright')).display") == "none"
               and not b.ausnahmen, b.ausnahmen)
    r = subprocess.run([sys.executable, os.path.join(WURZEL, "werkzeug", "vorschau.py"), v, "--pruefen"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    # Die leere Titelfolie hat keine Materialangabe - ein richtiger Befund (Rueckgabe 1);
    # entscheidend ist, dass gemessen wurde und nicht die Hinweisseite
    pruefe("vorschau.py --pruefen misst ihn (Wegwerfkopie mit kern/)",
           "Folie  1" in r.stdout and "Bindet die index.html" not in (r.stdout + r.stderr), (r.stdout + r.stderr)[-400:])
    pruefe("... und legt im Vortragsordner kein kern/ an", not os.path.lexists(os.path.join(v, "kern")))


def main():
    tmp = tempfile.mkdtemp(prefix="slidewright-export-")
    try:
        teil_ohne_browser(os.path.join(tmp, "werk"))
        teil_ohne_kern(tmp)
        teil_bauteile()
        teil_im_browser(tmp)
        teil_werkstatt(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
