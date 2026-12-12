"""probelauf.py -- Einen Vorschlag laufen lassen, bevor er geschrieben wird.

Ein Vorschlag des Modells ist Code, den noch niemand uebernommen hat.
Lief er in einem Rahmen der Werkstatt, konnte er - trotz sandbox und CSP -
sich selbst zu einer fremden Adresse navigieren oder ueber WebRTC Pakete
schicken, und damit den Vortrag hinaustragen (Regel 6). Beides laesst sich
in einem Browserrahmen nicht abstellen.

Deshalb laeuft er hier: in einem eigenen Chrome ohne Fenster, mit eigenem
Profil, dessen Proxy ins Leere zeigt. Nur der eigene Dienst ist erreichbar,
alles andere scheitert schon beim Verbinden - auch Navigation, auch
Bilder, auch WebRTC (nur ueber den Proxy erlaubt, und den gibt es nicht).

Zurueck kommen der Pruefbefund der Engine und ein Bild der Folie.
"""

import base64
import html
import json
import os
import shutil
import subprocess
import tempfile

BROWSER = (
    os.environ.get("VORTRAG_BROWSER") or "",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Google\Chrome\Application\chrome.exe"),
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
)

# Ein Port, auf dem niemand lauscht: Jede Verbindung ueber den Proxy
# scheitert sofort.
TOTER_PROXY = "http://127.0.0.1:9"


def browser():
    for p in BROWSER:
        if p and os.path.isfile(p):
            return p
    return None


def _chrome(port, args, frist=25):
    profil = tempfile.mkdtemp(prefix="slidewright-probelauf-")
    # Ein Vorschlag kann einen Download ausloesen (a.download + Blob) - der
    # landete sonst in ~/Downloads, mit freiem Namen und Inhalt. Hier geht
    # er ins Wegwerfprofil und verschwindet mit ihm.
    os.makedirs(os.path.join(profil, "Default"))
    with open(os.path.join(profil, "Default", "Preferences"), "w", encoding="utf-8") as f:
        json.dump({"download": {"default_directory": os.path.join(profil, "ablage"),
                                "prompt_for_download": False},
                   "savefile": {"default_directory": os.path.join(profil, "ablage")}}, f)
    try:
        return subprocess.run(
            [browser(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
             "--user-data-dir=" + profil,
             "--no-first-run", "--no-default-browser-check",
             "--disable-background-networking", "--disable-component-update",
             "--disable-sync", "--dns-prefetch-disable",
             # Alles ueber einen Proxy, den es nicht gibt - ausser dem
             # eigenen Dienst. <-loopback> nimmt die Sonderregel weg, nach
             # der 127.0.0.1 sonst immer direkt erreicht wird.
             "--proxy-server=" + TOTER_PROXY,
             "--proxy-bypass-list=<-loopback>;127.0.0.1:%d" % port,
             "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
             "--webrtc-ip-handling-policy=disable_non_proxied_udp",
             "--run-all-compositor-stages-before-draw",
             "--virtual-time-budget=8000"] + args,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=frist)   # normal sind es wenige Sekunden; haengt er, ist etwas faul
    finally:
        shutil.rmtree(profil, ignore_errors=True)


def pdf_drucken(port, seite):
    """Eine fertige HTML-Datei (Export von Slidewright) als PDF - mit
    demselben abgeschotteten Chrome wie jeder Probelauf: eigenes Profil,
    Proxy ins Leere. seite: Adresse auf dem eigenen Dienst ohne Host, mit
    ?probe= (dann gilt PROBE_CSP). Nie von file:// - dort haette Code aus
    dem kern/ eines Projekts lokale Dateien einbetten oder dorthin
    navigieren koennen, bis zum Schluessel im veroeffentlichten PDF
    (sicherheits-pruefer 0.10.0, H1). Von http aus laedt Chrome kein file:.
    Liefert die Bytes oder wirft."""
    if not browser():
        raise RuntimeError("Weder Chrome noch Edge gefunden.")
    ordner = tempfile.mkdtemp(prefix="slidewright-pdf-")
    try:
        ziel = os.path.join(ordner, "seite.pdf")
        url = "http://127.0.0.1:%d%s" % (port, seite)
        _chrome(port, ["--no-pdf-header-footer", "--print-to-pdf=" + ziel, url], frist=60)
        with open(ziel, "rb") as f:
            roh = f.read()
        if not roh.startswith(b"%PDF-"):
            raise RuntimeError("Kein PDF entstanden.")
        return roh
    finally:
        shutil.rmtree(ordner, ignore_errors=True)


def _pre(dom, kennung):
    marke = 'id="%s"' % kennung
    if marke not in dom:
        return None
    return html.unescape(dom.split(marke, 1)[1].split(">", 1)[1].split("</pre>", 1)[0])


def blatt_laufen(port, seite, halt=None):
    """Ein Arbeitsblatt (werkstatt/ui/blattprobe.html?probe=ID): erst der
    Befund des Renderers (Loesungsfassung), dann ein Bild aller Seiten
    untereinander. Liefert {befund, bild} oder wirft."""
    if not browser():
        raise RuntimeError("Weder Chrome noch Edge gefunden.")
    basis = "http://127.0.0.1:%d" % port
    # Mehr Zeit als eine Folie: ein Blatt hat mehrere Seiten, und auf einem
    # langsamen Rechner (gemessen unter Last, 1. Dezember 2026) reichten 25 s nicht
    pruef = _chrome(port, ["--window-size=900,1200", "--dump-dom", basis + seite + "&pruefen#loesung"], frist=60)
    dom = (pruef.stdout or "")[:4_000_000]
    befund = None
    marke = 'id="pruefbefund"'
    if marke in dom:
        roh = html.unescape(dom.split(marke, 1)[1].split(">", 1)[1].split("</script>", 1)[0])[:200_000]
        try:
            befund = json.loads(roh)
        except ValueError:
            befund = None
    # Angehalten zwischen den zwei Laeufen: nicht noch einmal bis zu 60 s
    # warten (sicherheits-pruefer 0.11.0, N6)
    if halt is not None and halt.is_set():
        return {"befund": befund, "bild": None}
    seiten = (befund or {}).get("seiten") or 1
    seiten = max(1, min(int(seiten) if isinstance(seiten, int) else 1, 12))
    bild = None
    ziel = tempfile.mkdtemp(prefix="slidewright-blattbild-")
    try:
        datei = os.path.join(ziel, "blatt.png")
        # A4 bei 96 dpi: 794 x 1123, dazu der Rand zwischen den Seiten
        _chrome(port, ["--window-size=860,%d" % (seiten * 1161 + 40), "--force-device-scale-factor=0.75",
                       "--screenshot=" + datei, basis + seite + "#loesung"], frist=60)
        if os.path.isfile(datei):
            with open(datei, "rb") as f:
                bild = "data:image/png;base64," + base64.b64encode(f.read()).decode()
    finally:
        shutil.rmtree(ziel, ignore_errors=True)
    return {"befund": befund, "bild": bild}


def laufen(port, seite, folie):
    """seite: Adresse der Probe ohne Host (".../index.html?probe=ID").
    folie: einsbasiert. Liefert {befunde, fehler, bild} oder wirft."""
    if not browser():
        raise RuntimeError("Weder Chrome noch Edge gefunden.")
    basis = "http://127.0.0.1:%d" % port

    # Weder Befund noch Fehler heisst: Chrome kam unter Last nicht dazu, nicht
    # „die Folie ist kaputt“. Einmal wiederholen - sonst kostet der Aussetzer
    # einen ganzen Versuch des Modells (gesehen auf den Laeufern, 0.18.0/0.19.0)
    for _ in range(2):
        pruef = _chrome(port, ["--dump-dom", basis + seite + "&pruefen#%d" % folie])
        # Was aus der Seite kommt, kommt von der Folie - die kann es aufblasen
        dom = (pruef.stdout or "")[:2_000_000]
        roh_befund = (_pre(dom, "pruefbefund") or "")[:200_000]
        roh_fehler = (_pre(dom, "prueffehler") or "")[:20_000]
        befunde = None
        if roh_befund:
            try:
                befunde = json.loads(roh_befund)
            except ValueError:
                befunde = None
        fehler = [z[:300] for z in roh_fehler.splitlines() if z.strip()][:50]
        if befunde is not None or fehler:
            break

    bild = None
    ziel = tempfile.mkdtemp(prefix="slidewright-probebild-")
    try:
        datei = os.path.join(ziel, "folie.png")
        _chrome(port, ["--window-size=1280,720", "--screenshot=" + datei,
                       basis + seite + "#%d.99" % folie])
        if os.path.isfile(datei):
            with open(datei, "rb") as f:
                bild = "data:image/png;base64," + base64.b64encode(f.read()).decode()
    finally:
        shutil.rmtree(ziel, ignore_errors=True)

    return {"befunde": befunde, "fehler": fehler, "bild": bild}
