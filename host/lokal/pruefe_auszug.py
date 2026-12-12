"""pruefe_auszug.py -- Der Text aus PDF, Word, PowerPoint, Excel, LibreOffice.

    python host/lokal/pruefe_auszug.py

Baut jedes Dokument selbst (Bytes, keine Dateien aus dem Netz), liest es
ueber auszug.auszug() - also im eigenen Prozess wie im Betrieb - und ueber
lesen.Leser, samt Raendern: leer, eingescannt, Passwort, kaputt, Zip-Bombe,
DTD, Zeitgrenze. Rueckgabewert 0, wenn alles besteht.
"""

import io
import os
import shutil
import sys
import tempfile
import time
import zipfile

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import auszug as A                                            # noqa: E402

fehler = 0


def pruefe(name, bedingung, zusatz=""):
    global fehler
    if bedingung:
        print("OK   " + name)
    else:
        fehler += 1
        print("FEHL %s  -> %s" % (name, str(zusatz)[:300]))


# ------------------------------------------------------------ Dokumente

def pdf_bytes(seiten):
    """Ein kleines, gueltiges PDF: je Eintrag eine Seite mit diesem Text (ASCII)."""
    objekte = ["<< /Type /Catalog /Pages 2 0 R >>",
               "<< /Type /Pages /Count %d /Kids [%s] >>" % (
                   len(seiten), " ".join("%d 0 R" % (4 + 2 * i) for i in range(len(seiten)))),
               "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for i, t in enumerate(seiten):
        strom = "".join("BT /F1 12 Tf 72 %d Td (%s) Tj ET\n" % (700 - 20 * n, z)
                        for n, z in enumerate(t.splitlines()))
        objekte.append("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents %d 0 R "
                       "/Resources << /Font << /F1 3 0 R >> >> >>" % (5 + 2 * i))
        objekte.append("<< /Length %d >>\nstream\n%s\nendstream" % (len(strom) + 1, strom))
    aus, stellen = b"%PDF-1.4\n", []
    for i, o in enumerate(objekte):
        stellen.append(len(aus))
        aus += ("%d 0 obj\n%s\nendobj\n" % (i + 1, o)).encode("latin-1")
    xref = len(aus)
    aus += ("xref\n0 %d\n0000000000 65535 f \n" % (len(objekte) + 1)).encode()
    aus += b"".join(b"%010d 00000 n \n" % s for s in stellen)
    return aus + ("trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objekte) + 1, xref)).encode()


def zip_bytes(teile):
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w", zipfile.ZIP_DEFLATED) as z:
        for n, t in teile.items():
            z.writestr(n, t)
    return puffer.getvalue()


W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"


def word_bytes(koerper, mehr=None):
    return zip_bytes(dict({"word/document.xml": "<w:document %s><w:body>%s</w:body></w:document>" % (W, koerper)},
                          **(mehr or {})))


def absatz(text, vorn=""):
    return "<w:p>%s<w:r><w:t>%s</w:t></w:r></w:p>" % (vorn, text)


def rels(*eintraege):
    return "<Relationships>%s</Relationships>" % "".join(
        '<Relationship Id="%s" Type="%s%s" Target="%s"/>' % (i, REL, a, z) for i, a, z in eintraege)


def powerpoint_bytes():
    def folie(*texte):
        return '<p:sld xmlns:p="p" xmlns:a="a">%s</p:sld>' % "".join(
            "<p:sp><a:p><a:r><a:t>%s</a:t></a:r></a:p></p:sp>" % t for t in texte)
    return zip_bytes({
        # Die Reihenfolge steht in presentation.xml, nicht im Dateinamen
        "ppt/presentation.xml": '<p:presentation xmlns:p="p" %s><p:sldIdLst><p:sldId id="256" r:id="rId2"/>'
                                '<p:sldId id="257" r:id="rId1"/></p:sldIdLst></p:presentation>' % R,
        "ppt/_rels/presentation.xml.rels": rels(("rId1", "slide", "slides/slide1.xml"),
                                                ("rId2", "slide", "slides/slide2.xml")),
        "ppt/slides/slide1.xml": folie("Doppelt verkettet"),
        "ppt/slides/slide2.xml": folie("Stack", "LIFO"),
        "ppt/slides/_rels/slide2.xml.rels": rels(("rId1", "notesSlide", "../notesSlides/notesSlide1.xml")),
        "ppt/notesSlides/notesSlide1.xml": folie("Teller als Beispiel", "1")})


def excel_bytes():
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" ' + R
    return zip_bytes({
        "xl/workbook.xml": '<workbook %s><sheets><sheet name="Messung" sheetId="1" r:id="rId1"/></sheets></workbook>' % ns,
        "xl/_rels/workbook.xml.rels": rels(("rId1", "worksheet", "worksheets/sheet1.xml")),
        "xl/sharedStrings.xml": "<sst %s><si><t>Datum</t></si><si><r><t>Zei</t></r><r><t>t</t></r></si></sst>" % ns,
        "xl/styles.xml": '<styleSheet %s><numFmts><numFmt numFmtId="164" formatCode="dd/mm/yyyy"/>'
                         '<numFmt numFmtId="165" formatCode="0.00&quot; ms&quot;"/></numFmts><cellXfs><xf numFmtId="0"/>'
                         '<xf numFmtId="14"/><xf numFmtId="164"/><xf numFmtId="165"/></cellXfs></styleSheet>' % ns,
        "xl/worksheets/sheet1.xml": "<worksheet %s><sheetData>"
            '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="C1" t="s"><v>1</v></c></row>'
            '<row r="2"><c r="A2" s="1"><v>46368</v></c><c r="B2" s="2"><v>46368.5</v></c><c r="C2" s="3"><v>1.5</v></c>'
            '<c r="D2" t="b"><v>1</v></c><c r="E2" t="inlineStr"><is><t>direkt</t></is></c></row>'
            "</sheetData></worksheet>" % ns})


def odt_bytes():
    return zip_bytes({"content.xml":
        '<o:document-content xmlns:o="o" xmlns:t="t" xmlns:b="b"><o:body><o:text>'
        '<t:h t:outline-level="2">Listen</t:h><t:p>Knoten<t:s t:c="2"/>und <t:span>Zeiger</t:span>.</t:p>'
        '<b:table b:name="T1"><b:table-row><b:table-cell><t:p>O(1)</t:p></b:table-cell>'
        '<b:table-cell b:number-columns-repeated="16000"/></b:table-row></b:table>'
        "</o:text></o:body></o:document-content>"})


def scheitert(name, roh, endung, grund, frist=A.FRIST):
    try:
        t, _ = A.auszug(roh, endung, frist)
        pruefe(name, False, t)
    except A.AuszugFehler as e:
        pruefe("%s: %s" % (name, e), grund in str(e), e)


def main():
    print("== PDF")
    t, h = A.auszug(pdf_bytes(["Verkettete Liste\nKnoten und Zeiger", "Stack und Queue"]), ".pdf")
    pruefe("jede Seite mit Nummer, Text in Zeilen", "--- Seite 1 ---\nVerkettete Liste\nKnoten und Zeiger" in t and
           "--- Seite 2 ---\nStack und Queue" in t and h is None, (t, h))
    t, h = A.auszug(pdf_bytes(["Text", ""]), ".pdf")
    pruefe("eine Seite ohne Text wird genannt", "kein Text auf dieser Seite" in t and h == "1 Seite ohne Text", (t, h))
    scheitert("nur leere Seiten", pdf_bytes(["", ""]), ".pdf", "eingescannt")
    scheitert("kein PDF", b"das ist keins", ".pdf", "kein lesbares PDF")
    scheitert("leere Datei", b"", ".pdf", "kein lesbares PDF")
    import pypdf
    for passwort, geht in (("geheim", False), ("", True)):
        w = pypdf.PdfWriter(clone_from=io.BytesIO(pdf_bytes(["Verschluesselt"])))
        w.encrypt(user_password=passwort, owner_password="besitzer", algorithm="RC4-128")
        puffer = io.BytesIO()
        w.write(puffer)
        if geht:
            pruefe("nur mit Besitzerpasswort: lesbar wie in jedem Betrachter",
                   "Verschluesselt" in A.auszug(puffer.getvalue(), ".pdf")[0])
        else:
            scheitert("mit Passwort", puffer.getvalue(), ".pdf", "Passwort")

    print("== Word")
    koerper = (absatz("Verkettete Listen", '<w:pPr><w:pStyle w:val="berschrift1"/></w:pPr>') +
               absatz("Ein Knoten &lt;Node&gt; kennt den n\u00e4chsten.") +
               absatz("Add", "<w:pPr><w:numPr/></w:pPr>") +
               "<w:tbl><w:tr><w:tc>" + absatz("Stack") + "</w:tc><w:tc>" + absatz("LIFO") + absatz("Push") +
               "</w:tc></w:tr></w:tbl><w:p><w:del><w:r><w:delText>GELOESCHT</w:delText></w:r></w:del>"
               "<w:ins><w:r><w:t>eingefuegt</w:t><w:tab/><w:t>x</w:t></w:r></w:ins></w:p>")
    t, _ = A.auszug(word_bytes(koerper, {"word/footnotes.xml":
        '<w:footnotes %s><w:footnote w:type="separator" w:id="0">%s</w:footnote><w:footnote w:id="1">%s</w:footnote>'
        "</w:footnotes>" % (W, absatz("TRENNER"), absatz("Siehe Skript"))}), ".docx")
    pruefe("Ueberschrift, Absatz, Aufzaehlung", t.startswith("# Verkettete Listen\n") and
           "Ein Knoten <Node> kennt den n\u00e4chsten." in t and "\n- Add\n" in t, t)
    pruefe("Tabelle in Zeilen", "| Stack | LIFO / Push |" in t, t)
    pruefe("Geloeschtes (Aenderungen verfolgen) nicht, Eingefuegtes schon", "GELOESCHT" not in t and "eingefuegt\tx" in t, t)
    pruefe("Fussnote, ohne Trennlinie", "[1] Siehe Skript" in t and "TRENNER" not in t, t)
    scheitert("leeres Dokument", word_bytes(""), ".docx", "kein Text")
    scheitert("kein Zip", b"PK kaputt", ".docx", "kein lesbares Dokument")
    scheitert("Zip ohne Word", zip_bytes({"a.txt": "x"}), ".docx", "kein lesbares Dokument")
    scheitert("Office mit Passwort (OLE)", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 600, ".docx", "Passwort")
    for name, kod in (("UTF-8", "utf-8"), ("UTF-16", "utf-16")):
        roh = ('<?xml version="1.0" encoding="%s"?><!DOCTYPE d [<!ENTITY a "aaaa">]><d>&a;</d>' % kod).encode(kod)
        scheitert("DTD mit Entitaet (%s)" % name, zip_bytes({"word/document.xml": roh}), ".docx", "unzulaessiges XML")
    t0 = time.time()
    scheitert("Zip-Bombe", zip_bytes({"word/document.xml": b"<a>" + b" " * (A.TEIL_MAX + 10)}), ".docx", "zu gross")
    pruefe("... schnell abgelehnt", time.time() - t0 < 15, time.time() - t0)
    tief = 20000
    scheitert("20 000 Ebenen tief", word_bytes("<w:x>" * tief + "</w:x>" * tief), ".docx", "")

    print("== PowerPoint, Excel, LibreOffice")
    t, _ = A.auszug(powerpoint_bytes(), ".pptx")
    pruefe("Folien in der Reihenfolge der Praesentation, mit Notizen",
           t == "--- Folie 1 ---\nStack\nLIFO\nNotizen:\nTeller als Beispiel\n\n--- Folie 2 ---\nDoppelt verkettet\n", t)
    t, _ = A.auszug(excel_bytes(), ".xlsx")
    z = t.splitlines()
    pruefe("Tabelle mit Namen, Luecken bleiben Spalten", z[:2] == ["--- Tabelle \u201eMessung\u201c ---", "Datum\t\tZeit"], t)
    pruefe("ein Datum ist ein Datum, keine Zahl; 0.00\" ms\" ist keins", z[2] ==
           "2026-12-12\t2026-12-12 12:00\t1.5\tWAHR\tdirekt", z[2])
    pruefe("der 1. 1. 1900 und der 1. 3. 1900 (Excels 29. 2.)", (A._datum("1", False), A._datum("61", False)) ==
           ("1900-01-01", "1900-03-01"), (A._datum("1", False), A._datum("61", False)))
    t, _ = A.auszug(odt_bytes(), ".odt")
    pruefe("ODT: Ueberschrift, Leerzeichen, Auszeichnung, Tabelle ohne 16 000 leere Spalten",
           "## Listen\nKnoten  und Zeiger." in t and "\nO(1)\n" in t and len(t) < 120, t)

    print("== Angriffe (sicherheits-pruefer, 0.19.0)")
    def gepackt(art, inhalt):
        puffer = io.BytesIO()
        with zipfile.ZipFile(puffer, "w", art) as z:
            z.writestr("word/document.xml", inhalt)
        return puffer.getvalue()
    t0 = time.time()
    scheitert("bzip2: 200 MB Nullen in ein paar Bytes", gepackt(zipfile.ZIP_BZIP2, b"\0" * 200_000_000), ".docx",
              "unzulaessig gepackt")
    pruefe("... sofort", time.time() - t0 < 10, time.time() - t0)
    scheitert("55 MB winzige Elemente: an der Speichergrenze, nicht am Rechner",
              gepackt(zipfile.ZIP_DEFLATED, b"<a>" + b"<a/>" * 14_000_000 + b"</a>"), ".docx", "")
    zelle = "<b:table-cell b:number-columns-repeated='200'><t:p>%s</t:p></b:table-cell>" % ("x" * 100_000)
    t, _ = A.auszug(zip_bytes({"content.xml": "<o:d xmlns:o='o' xmlns:t='t' xmlns:b='b'><o:body><b:table>%s</b:table>"
                               "</o:body></o:d>" % (("<b:table-row>%s</b:table-row>" % zelle) * 100)}), ".ods")
    pruefe("wiederholte Riesenzellen bleiben unter der Grenze", len(t) <= A.TEXT_MAX, len(t))
    t, _ = A.auszug(word_bytes("<w:p><w:r><w:rPr><w:vanish/></w:rPr><w:t>GEHEIM</w:t></w:r><w:r><w:t>offen</w:t></w:r></w:p>"),
                    ".docx")
    pruefe("ausgeblendeter Text in Word geht nicht mit", "offen" in t and "GEHEIM" not in t, t)
    with zipfile.ZipFile(io.BytesIO(excel_bytes())) as z:
        teile = {n: z.read(n).decode() for n in z.namelist()}
    teile["xl/workbook.xml"] = teile["xl/workbook.xml"].replace('name="Messung"', 'name="Messung" state="veryHidden"')
    pruefe("ein ausgeblendetes Blatt ist gekennzeichnet", "(ausgeblendet) ---" in A.auszug(zip_bytes(teile), ".xlsx")[0])
    # Ein PDF mit JBIG2-Filter, jbig2dec.bat im Arbeitsordner und im PATH: Sie darf nie laufen
    falle = tempfile.mkdtemp(prefix="slidewright-falle-")
    vorher, umgebung = os.getcwd(), dict(os.environ)
    try:
        spur = os.path.join(falle, "spur.txt")
        with open(os.path.join(falle, "jbig2dec.bat"), "w") as f:
            f.write("@echo gelaufen > \"%s\"\r\n@echo jbig2dec 0.20\r\n" % spur)
        os.environ.pop("NoDefaultCurrentDirectoryInExePath", None)
        os.environ["PATH"] = falle + os.pathsep + os.environ.get("PATH", "")
        os.chdir(falle)
        roh = pdf_bytes(["x"]).replace(b"<< /Length", b"<< /Filter /JBIG2Decode /Length")
        if os.name == "nt":
            # Die Falle selbst pruefen: ohne unsere Vorkehrungen laeuft sie wirklich
            import subprocess
            subprocess.run([sys.executable, "-c", "import io,sys,pypdf\n"
                            "try: pypdf.PdfReader(io.BytesIO(sys.stdin.buffer.read())).pages[0].extract_text()\n"
                            "except Exception: pass"], input=roh, capture_output=True)
            pruefe("die Falle schnappt ohne Schutz zu (sonst prueft das hier nichts)", os.path.exists(spur))
            if os.path.exists(spur):
                os.remove(spur)
        try:
            A.auszug(roh, ".pdf")
        except A.AuszugFehler:
            pass
        pruefe("jbig2dec.bat aus dem Projekt laeuft nie", not os.path.exists(spur))
        import ki_abo as KA
        for n in ("claude", "codex", "agy"):
            with open(os.path.join(falle, n + ".bat"), "w") as f:
                f.write("@echo off\r\n")
        os.environ["PATH"] = "." + os.pathsep + os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "System32")
        pruefe("claude.bat, codex.bat, agy.bat im Arbeitsordner werden nicht gefunden, auch mit . im PATH",
               [KA.finden(n) for n in ("claude", "codex", "agy")] == [None] * 3)
    finally:
        os.chdir(vorher)
        os.environ.clear()
        os.environ.update(umgebung)
        shutil.rmtree(falle, ignore_errors=True)
    os.environ["SW_GEHEIM_TEST"] = "x"
    pruefe("das Kind erbt keine fremden Variablen", "SW_GEHEIM_TEST" not in A._umgebung() and
           not any("KEY" in k or "TOKEN" in k for k in A._umgebung()))

    print("== Grenzen")
    lang = pdf_bytes(["Zeile\n" * 60] * 3000)
    t0 = time.time()
    try:
        A.auszug(lang, ".pdf", halt=lambda: time.time() - t0 > 1)
        pruefe("Stopp beendet das Auslesen", False)
    except A.AuszugFehler as e:
        pruefe("Stopp beendet das Auslesen gleich (%.1f s)" % (time.time() - t0),
               "angehalten" in str(e) and time.time() - t0 < 4, e)
    scheitert("fremdes Format", b"x", ".exe", "nicht gelesen")
    scheitert("Zeitgrenze beendet den Prozess", pdf_bytes(["x"] * 3), ".pdf", "dauert zu lange", 0.01)

    print("== Ueber die Lesewerkzeuge")
    tmp = tempfile.mkdtemp(prefix="slidewright-auszug-")
    os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"] = os.path.join(tmp, "profil")
    import lesen as L
    try:
        p = os.path.join(tmp, "projekt")
        os.makedirs(p)
        for n, roh in (("listen.pdf", pdf_bytes(["Zeile eins\nStack LIFO", "Queue FIFO"])),
                       ("skript.docx", word_bytes(absatz("Der Stack im Skript"))),
                       ("alt.doc", b"\xd0\xcf\x11\xe0"), ("scan.pdf", pdf_bytes([""])),
                       ("notiz.md", b"stack in der Notiz\n")):
            with open(os.path.join(p, n), "wb") as f:
                f.write(roh)
        ereignisse = []
        le = L.Leser(p, protokoll=ereignisse.append)
        t = le.ausfuehren("lesen", {"pfad": "listen.pdf"})
        pruefe("lesen: der Text des PDF, gezaehlt wie jedes Lesen", "Stack LIFO" in t and
               ereignisse[-1]["art"] == "lesen" and ereignisse[-1]["zeichen"] == len(t), (t, ereignisse[-1:]))
        t0 = time.time()
        t = le.ausfuehren("lesen", {"pfad": "listen.pdf", "ab_zeile": 2, "bis_zeile": 3})
        pruefe("... ein Abschnitt, ohne es neu auszulesen", "Zeile eins\nStack LIFO" in t and "Queue" not in t
               and time.time() - t0 < 0.1, (t, time.time() - t0))
        for n, grund in (("alt.doc", ".docx"), ("scan.pdf", "eingescannt")):
            t = le.ausfuehren("lesen", {"pfad": n})
            pruefe("%s: abgelehnt mit Grund, steht in der Liste" % n, t.startswith("Nicht gelesen") and grund in t and
                   ereignisse[-1]["art"] == "abgelehnt" and grund in ereignisse[-1]["grund"], (t, ereignisse[-1]))
        t = le.ausfuehren("suchen", {"text": "stack"})
        pruefe("suchen findet Text in PDF und Word", "notiz.md:1" in t and "listen.pdf:3: Stack LIFO" in t and
               "skript.docx:1" in t, t)
        alt, L.SUCHE_DOKUMENTE_MAX = L.SUCHE_DOKUMENTE_MAX, 1
        t = le.ausfuehren("suchen", {"text": "gibtesnicht"})
        L.SUCHE_DOKUMENTE_MAX = alt
        pruefe("... und nennt Dokumente ohne Text", "scan.pdf (kein Text im PDF" in le.ausfuehren("suchen", {"text": "stack"}))
        pruefe("... und sagt, wenn Dokumente nicht durchsucht wurden", "2 von 3 Dokumenten" in t, t)
        eng = L.Leser(p, obergrenze=20)
        pruefe("die Obergrenze gilt auch fuer Dokumente", "Obergrenze" in eng.ausfuehren("lesen", {"pfad": "listen.pdf"})
               and eng.gelesen == 0)
        eng.halt.set()
        pruefe("angehalten: nichts wird ausgelesen", "angehalten" in eng.ausfuehren("lesen", {"pfad": "skript.docx"}))
        with open(os.path.join(p, "listen.pdf"), "wb") as f:
            f.write(pdf_bytes(["Ganz neu geschrieben"]))
        pruefe("ein geaendertes PDF wird neu gelesen", "Ganz neu" in le.ausfuehren("lesen", {"pfad": "listen.pdf"}))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
