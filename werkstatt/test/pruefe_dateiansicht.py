"""pruefe_dateiansicht.py -- Reiter ueber der Buehne und der Dateibetrachter.

    python werkstatt/test/pruefe_dateiansicht.py

Anlass (Nutzer, 30. November 2026): „man kommt aus dem Arbeitsblatt-Viewer
nicht wieder zurueck zum Vortrag“, „es nervt, dass man die [Dateien] nicht
anklicken und oeffnen kann“; PDF in Slidewright mit pdf.js, fremde
HTML-Dateien nur extern, „Extern oeffnen“ nur als Knopf und nicht bei PDF.

Eine Wegwerfkopie der Vorlage mit Markdown (darin ein <script>), Text, SVG
(darin ein <script>), PDF, einem Export von Slidewright, einer fremden
Webseite, einer .docx, einer gesperrten .pem und einem Arbeitsblatt, dessen
Quelle auf Zeilen im Skript zeigt. Durch die echte Oberflaeche geklickt.

Kein Netz, kein Modell. Rueckgabewert 0, wenn alles besteht.
"""

import base64
import io
import json
import os
import subprocess
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, HIER)
import pruefe_ki_oberflaeche as P                             # noqa: E402
import pruefe_blatt as PB                                     # noqa: E402
from cdp import Browser                                       # noqa: E402

fehler = 0


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s  -> %s" % (name, str(zusatz)[:300]))


MARKDOWN = ("# Kapitel 3\n\nText mit **fett**, `code` und <script>window.top.boese = 1</script>.\n\n"
            "## Tabelle\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n```csharp\nclass A { }\n```\n\n"
            "- eins\n- zwei\n\n[Notizen](notizen.txt) und [Netz](https://example.org)\n\n"
            + "\n".join("Absatz in Zeile %d\n" % i for i in range(20, 60)))


def welt_anlegen():
    welt = P.Welt()
    v = welt.vortrag
    os.makedirs(os.path.join(v, "skript"))

    def schreiben(rel, text, art="w"):
        with io.open(os.path.join(v, rel), art, **({} if "b" in art else {"encoding": "utf-8", "newline": ""})) as f:
            f.write(text)
    schreiben("skript/k3.md", MARKDOWN)
    schreiben("skript/notizen.txt", "a\n<b>b</b>\nc\n")
    schreiben("bild.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100">'
                          '<rect width="200" height="100" fill="#4b3fd4"/><script>top.boese = 2</script></svg>')
    schreiben("fremd.html", "<h1>fremd</h1><script>top.boese = 3</script>")
    schreiben("brief.docx", b"PK\x03\x04", "wb")
    # Eine Datei mit gefaelschter Marke, die sich wegleitet (sicherheits-pruefer 0.10.0, M2)
    schreiben("weg.html", "<!doctype html><!-- Slidewright: ein Vortrag als eine Datei. -->"
                          "<p>weg</p><script>setTimeout(function () { location.href = "
                          "'data:text/html,<p>draussen</p>'; }, 300)</script>")
    # Weiterleitung direkt im Skript und per meta refresh (sicherheits-pruefer 0.11.0, M1)
    schreiben("sofort.html", "<!doctype html><!-- Slidewright: ein Vortrag als eine Datei. -->"
                             "<p>sofort</p><script>location.href = 'data:text/html,<p>draussen</p>';</script>")
    schreiben("refresh.html", "<!doctype html><!-- Slidewright: ein Vortrag als eine Datei. -->"
                              "<meta http-equiv=\"refresh\" content=\"0; url=data:text/html,<p>draussen</p>\"><p>r</p>")
    # Zitat in Zitat ohne Ende (N4)
    schreiben("tief.md", ">" * 3000 + " ganz unten\n")
    schreiben("geheim.pem", "-----BEGIN PRIVATE KEY-----\n")
    # Ein zweiter Vortrag mit seiner .slidewright daneben (Nutzer, 3. Dezember
    # 2026: index.html und .slidewright im Baum sollen den Vortrag oeffnen)
    os.makedirs(os.path.join(v, "vortraege", "Zweiter"))
    for n in ("index.html", "folien.js"):
        schreiben("vortraege/Zweiter/" + n, io.open(os.path.join(v, n), encoding="utf-8", newline="").read())
    schreiben("vortraege/Zweiter.slidewright", '{"slidewright":"vortrag","format":1,"kern":1}')
    blatt = json.loads(json.dumps(PB.BLATT2))
    blatt["aufgaben"][0]["quellen"] = ["Folie 4", "skript/k3.md (Zeilen 30-34)"]
    schreiben("blatt.js", "/* slidewright:blatt 1 */\nBLATT.setze(" + json.dumps(blatt, ensure_ascii=False) + ");\n")
    subprocess.run([sys.executable, os.path.join(WURZEL, "host", "lokal", "einzeldatei.py"), v, "-o",
                    os.path.join(v, "probe.html")], check=True, capture_output=True)
    with Browser() as b:
        b.oeffnen("file:///" + os.path.join(v, "index.html").replace("\\", "/") + "?druck")
        b.ruhe(1.5)
        schreiben("probe.pdf", base64.b64decode(b.ruf("Page.printToPDF", printBackground=True)["data"]), "wb")
    return welt


def reiter(b):
    return b.js("Array.prototype.map.call(document.querySelectorAll('#ansichten .an-name'), "
                "function (x) { return x.textContent; })")


def aktiv(b):
    return b.js("(document.querySelector('#ansichten [aria-selected=true]') || {}).dataset.ansicht")


def baum_klick(b, name):
    return b.js("(function () { var x = Array.prototype.filter.call(document.querySelectorAll('.bzeile .btext'), "
                "function (x) { return x.textContent === %s; })[0]; if (!x) return false; x.click(); return true; })()"
                % json.dumps(name))


def rahmen_doc(ausdruck):
    """Ein Ausdruck im Dokument des Rahmens im Betrachter (ohne Skripte, gleiche Herkunft)."""
    return ("(function () { var f = document.querySelector('#da-rumpf iframe'); var doc = f && f.contentDocument; "
            "return doc ? (%s) : null; })()" % ausdruck)


def main():
    welt = welt_anlegen()
    dienst, adresse = P.dienst_starten(welt)
    try:
        with Browser(breite=1500, hoehe=950) as b:
            b.oeffnen(adresse)
            b.warte("document.querySelectorAll('#folienliste li').length > 0", 20)
            b.warte("document.querySelectorAll('.bzeile .btext').length > 2", 20)

            print("== Reiter ueber der Buehne")
            pruefe("Folien und Arbeitsblatt stehen da", reiter(b) == ["Folien", "Arbeitsblatt"], reiter(b))
            pruefe("Folien ist aktiv", aktiv(b) == "folien", aktiv(b))
            b.js("document.querySelector('#ansichten [data-ansicht=blatt]').click()")
            b.warte("!document.getElementById('blattansicht').hidden", 10)
            pruefe("Arbeitsblatt-Reiter oeffnet das Blatt", aktiv(b) == "blatt", aktiv(b))
            b.js("document.querySelector('#ansichten [data-ansicht=folien]').click()")
            b.warte("document.getElementById('blattansicht').hidden", 10)
            pruefe("Folien-Reiter fuehrt zurueck", aktiv(b) == "folien" and b.js("document.getElementById('vorschau').offsetHeight") > 100)
            b.js("document.getElementById('b-blatt').click()")
            b.warte("!document.getElementById('blattansicht').hidden", 10)
            b.js("document.querySelectorAll('#folienliste li')[2].click()")
            b.warte("document.getElementById('blattansicht').hidden", 10)
            pruefe("eine Folie anklicken schliesst das Blatt", aktiv(b) == "folien", aktiv(b))

            print("== Dateien aus dem Baum")
            pruefe("gesperrte .pem ist nicht anklickbar",
                   b.js("Array.prototype.some.call(document.querySelectorAll('.bzeile .bname'), function (n) { "
                        "return n.textContent.indexOf('geheim.pem') >= 0 && !n.classList.contains('ansehbar'); })"))
            b.js("window._pem = null; HOST.datei('geheim.pem').then(function (d) { window._pem = d; })")
            b.warte("window._pem", 10)
            pruefe("... und der Dienst gibt sie nicht heraus", "fehler" in b.js("window._pem") and
                   "BEGIN" not in json.dumps(b.js("window._pem")), b.js("window._pem"))
            b.js("window._raus = null; HOST.datei('../index.html').then(function (d) { window._raus = d; })")
            b.warte("window._raus", 10)
            pruefe("aus dem Projekt hinaus: abgelehnt", "fehler" in b.js("window._raus"), b.js("window._raus"))

            baum_klick(b, "skript")
            b.warte("Array.prototype.some.call(document.querySelectorAll('.bzeile .btext'), "
                    "function (x) { return x.textContent === 'k3.md'; })", 10)
            baum_klick(b, "k3.md")
            b.warte(rahmen_doc("!!doc.querySelector('main.md h1')"), 10)
            pruefe("Markdown: ein Reiter mit dem Dateinamen", reiter(b)[-1] == "k3.md" and aktiv(b) == "datei:skript/k3.md",
                   (reiter(b), aktiv(b)))
            pruefe("Markdown: Ueberschrift, Tabelle, Codeblock gesetzt",
                   b.js(rahmen_doc("doc.querySelector('h1').textContent === 'Kapitel 3' && !!doc.querySelector('table td') "
                                   "&& !!doc.querySelector('pre code')")))
            pruefe("Markdown: <script> steht als Text da, nicht als Element",
                   b.js(rahmen_doc("!doc.querySelector('main script') && doc.body.textContent.indexOf('<script>') >= 0")))
            pruefe("Markdown: ein Link ins Netz ist kein Link",
                   b.js(rahmen_doc("!doc.querySelector('a[href^=http]') && !!doc.querySelector('.md-link')")))
            pruefe("Extern oeffnen steht bei Markdown da", not b.js("document.getElementById('b-da-extern').hidden"))
            b.js("document.getElementById('b-da-quelltext').click()")
            b.warte(rahmen_doc("!!doc.querySelector('main.zl')"), 10)
            pruefe("Quelltext: mit Zeilennummern",
                   b.js(rahmen_doc("doc.querySelectorAll('main.zl > div').length")) == MARKDOWN.count("\n")
                   and b.js(rahmen_doc("doc.querySelector('main.zl .n').textContent")) == "1",
                   b.js(rahmen_doc("doc.querySelectorAll('main.zl > div').length")))
            b.js("document.getElementById('b-da-gesetzt').click()")
            b.warte(rahmen_doc("!!doc.querySelector('main.md')"), 10)
            b.js(rahmen_doc("doc.querySelector('a[data-rel]').click()"))
            b.warte("(document.querySelector('#ansichten [aria-selected=true]') || {}).dataset.ansicht === 'datei:skript/notizen.txt'", 10)
            pruefe("ein Link auf eine Datei im Projekt oeffnet sie", True)
            b.warte(rahmen_doc("!!doc.querySelector('main.zl')"), 10)
            pruefe("Text: <b> ist Text", b.js(rahmen_doc("!doc.querySelector('main b') && doc.body.textContent.indexOf('<b>b</b>') >= 0")))

            baum_klick(b, "bild.svg")
            b.warte("!!document.querySelector('#da-rumpf img') && document.querySelector('#da-rumpf img').naturalWidth > 0", 10)
            pruefe("SVG als Bild, 200 x 100", "200 × 100" in b.js("document.getElementById('da-stand').textContent"),
                   b.js("document.getElementById('da-stand').textContent"))

            baum_klick(b, "probe.pdf")
            b.warte("/Seiten/.test(document.getElementById('da-stand').textContent) || "
                    "/PDF:/.test(document.getElementById('da-stand').textContent)", 30)
            pruefe("PDF: mit pdf.js gezeichnet, 9 Seiten", "9 Seiten" in b.js("document.getElementById('da-stand').textContent"),
                   b.js("document.getElementById('da-stand').textContent"))
            pruefe("PDF: kein Extern oeffnen", b.js("document.getElementById('b-da-extern').hidden"))
            pruefe("PDF: Rahmen ohne Herkunft", b.js("document.querySelector('#da-rumpf iframe').getAttribute('sandbox')") == "allow-scripts")

            baum_klick(b, "probe.html")
            b.warte("document.querySelector('#da-rumpf iframe[data-art=html]')", 10)
            b.ruhe(3)
            pruefe("HTML von Slidewright: laeuft im Reiter (abgeschottet)",
                   b.js("document.querySelector('#da-rumpf iframe').getAttribute('sandbox')") == "allow-scripts")
            pruefe("... und wird nicht als Weiterleitung angehalten (Waechter bestaetigt)",
                   not b.js("!!document.querySelector('#da-rumpf .da-meldung')") and
                   b.js("!!document.querySelector('#da-rumpf iframe[data-art=html]')"))

            baum_klick(b, "weg.html")
            b.warte("/andere Seite/.test((document.querySelector('#da-rumpf .da-meldung') || {}).textContent || '')", 15)
            pruefe("eine Datei, die sich wegleitet: die Anzeige haelt an, der Rahmen ist weg",
                   not b.js("!!document.querySelector('#da-rumpf iframe')"))
            for name in ("sofort.html", "refresh.html"):
                baum_klick(b, name)
                b.warte("/andere Seite/.test((document.querySelector('#da-rumpf .da-meldung') || {}).textContent "
                        "|| '')", 15)
                pruefe("Weiterleitung (%s): angehalten, kein Rahmen" % name,
                       not b.js("!!document.querySelector('#da-rumpf iframe')"))
            baum_klick(b, "tief.md")
            b.warte(rahmen_doc("!!doc.querySelector('main.md blockquote')"), 15)
            pruefe("3000 Zitate ineinander: gesetzt, ohne Absturz",
                   "ganz unten" in b.js(rahmen_doc("doc.body.textContent")))
            baum_klick(b, "fremd.html")
            b.warte("/Slidewright/.test((document.querySelector('#da-rumpf .da-meldung') || {}).textContent || '')", 10)
            pruefe("fremde Webseite: nicht angezeigt, nur extern",
                   "nicht von Slidewright" in b.js("document.querySelector('#da-rumpf .da-meldung').textContent")
                   and not b.js("document.getElementById('b-da-extern').hidden")
                   and not b.js("!!document.querySelector('#da-rumpf iframe')"))
            baum_klick(b, "brief.docx")
            b.warte("/nicht an/.test((document.querySelector('#da-rumpf .da-meldung') || {}).textContent || '')", 10)
            pruefe(".docx: Extern oeffnen", not b.js("document.getElementById('b-da-extern').hidden"))
            b.ruhe(1)
            pruefe("kein Skript aus Markdown, SVG oder fremder Seite lief", b.js("window.boese") is None, b.js("window.boese"))

            print("== Reiter schliessen, zurueck")
            n = len(reiter(b))
            b.js("document.querySelector('#ansichten [aria-selected=true] .an-zu').click()")
            pruefe("✕ schliesst den Reiter und fuehrt zu den Folien", len(reiter(b)) == n - 1 and aktiv(b) == "folien",
                   (reiter(b), aktiv(b)))
            pruefe("... die Vorschau ist sichtbar", b.js("document.getElementById('dateiansicht').hidden") and
                   b.js("document.getElementById('vorschau').offsetHeight") > 100)

            print("== Quelle auf dem Loesungsblatt")
            b.js("document.querySelector('#ansichten [data-ansicht=blatt]').click()")
            b.warte("!document.getElementById('blattansicht').hidden", 10)
            b.js("document.getElementById('b-bl-loesung').click()")
            q = ("(function () { var d = document.getElementById('bl-rahmen').contentDocument; "
                 "return d && d.querySelector('.bl-quelle a[data-rel]'); })()")
            b.warte("!!" + q, 45)   # unter der Last von pruefen.py -j 6 brauchte das Setzen mehr als 15 s
            pruefe("die Quelle ist ein Link mit Zeilen", b.js(q + ".dataset.rel") == "skript/k3.md" and
                   b.js(q + ".dataset.ab") == "30", b.js(q + ".textContent"))
            b.js(q + ".click()")
            b.warte("(document.querySelector('#ansichten [aria-selected=true]') || {}).dataset.ansicht === 'datei:skript/k3.md'", 10)
            b.warte(rahmen_doc("!!doc.querySelector('.markiert')"), 10)
            pruefe("... oeffnet das Skript und markiert die Zeilen 30-34",
                   b.js(rahmen_doc("Array.prototype.map.call(doc.querySelectorAll('.markiert'), function (x) "
                                   "{ return +x.dataset.von; })")) == [30, 32, 34],
                   b.js(rahmen_doc("Array.prototype.map.call(doc.querySelectorAll('.markiert'), function (x) "
                                   "{ return x.dataset.von + '-' + x.dataset.bis; })")))
            pruefe("keine Ausnahme in der Werkstatt", b.ausnahmen == [], b.ausnahmen)

            print("== index.html und .slidewright oeffnen den Vortrag")
            n = len(reiter(b))
            baum_klick(b, "index.html")
            b.warte("(document.querySelector('#ansichten [aria-selected=true]') || {}).dataset.ansicht === 'folien'", 10)
            pruefe("index.html des offenen Vortrags fuehrt zu den Folien, kein Datei-Reiter",
                   aktiv(b) == "folien" and len(reiter(b)) == n and
                   b.js("document.getElementById('dateiansicht').hidden"), (aktiv(b), reiter(b)))
            baum_klick(b, "vortraege")
            b.warte("Array.prototype.some.call(document.querySelectorAll('.bzeile .btext'), "
                    "function (x) { return x.textContent === 'Zweiter.slidewright'; })", 10)
            pruefe(".slidewright sagt, dass sie den Vortrag oeffnet",
                   "öffnet ihn" in b.js("Array.prototype.filter.call(document.querySelectorAll('.bzeile .bname'), "
                                        "function (x) { return x.textContent.indexOf('Zweiter.slidewright') >= 0; })"
                                        "[0].title"))
            vorher = b.js("location.href")
            baum_klick(b, "Zweiter.slidewright")
            b.warte("location.href !== %s && !!document.querySelector('.bzeile.vortrag.hier')" % json.dumps(vorher), 30)
            pruefe("... und oeffnet vortraege/Zweiter",
                   b.js("(document.querySelector('.bzeile.vortrag.hier') || {dataset: {}}).dataset.rel")
                   == "vortraege/Zweiter",
                   b.js("(document.querySelector('.bzeile.vortrag.hier') || {dataset: {}}).dataset.rel"))
            b.warte("document.querySelectorAll('#folienliste li').length > 0", 20)
            pruefe("... mit seinen Folien", b.js("document.querySelectorAll('#folienliste li').length") > 0)
    finally:
        dienst.kill()
        welt.weg()
    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
