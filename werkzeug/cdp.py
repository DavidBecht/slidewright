"""cdp.py -- Chrome ohne Fenster fernsteuern, ohne fremde Bibliothek.

Das DevTools-Protokoll spricht WebSocket, und Python bringt keinen
WebSocket-Client mit. Dieser hier kann genau so viel, wie die Pruefungen
brauchen: Verbindung oeffnen, Text senden, Text empfangen. Keine
Erweiterungen, kein TLS - es geht nur an 127.0.0.1.

    from cdp import Browser
    with Browser(breite=1600, hoehe=950) as b:
        b.oeffnen("http://127.0.0.1:8000/")
        b.js("document.title")
        b.bild("seite.png")

Ist SW_ABDECKUNG_JS gesetzt (ein Ordner), schreibt jeder Browser die
JavaScript-Abdeckung seiner Seiten dorthin - vor jedem oeffnen() und beim
Schliessen. werkzeug/abdeckung.py setzt das und wertet es aus.
"""

import base64
import json
import os
import socket
import struct
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request
import shutil

from vorschau import browser_finden


class WebSocket:
    """Ein WebSocket-Client nach RFC 6455, nur Textrahmen."""

    def __init__(self, adresse, frist=30):
        teile = urllib.parse.urlsplit(adresse)
        self.s = socket.create_connection((teile.hostname, teile.port), timeout=frist)
        schluessel = base64.b64encode(os.urandom(16)).decode()
        pfad = teile.path + ("?" + teile.query if teile.query else "")
        self.s.sendall((
            "GET %s HTTP/1.1\r\nHost: %s:%d\r\nUpgrade: websocket\r\n"
            "Connection: Upgrade\r\nSec-WebSocket-Key: %s\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
            % (pfad, teile.hostname, teile.port, schluessel)).encode())
        kopf = b""
        while b"\r\n\r\n" not in kopf:
            stueck = self.s.recv(1)
            if not stueck:
                raise ConnectionError("WebSocket: keine Antwort")
            kopf += stueck
        if b" 101 " not in kopf.split(b"\r\n", 1)[0]:
            raise ConnectionError("WebSocket abgelehnt: " + kopf.split(b"\r\n", 1)[0].decode())

    def _genau(self, n):
        daten = b""
        while len(daten) < n:
            stueck = self.s.recv(n - len(daten))
            if not stueck:
                raise ConnectionError("WebSocket geschlossen")
            daten += stueck
        return daten

    def senden(self, text):
        nutz = text.encode("utf-8")
        maske = os.urandom(4)
        n = len(nutz)
        if n < 126:
            kopf = struct.pack("!BB", 0x81, 0x80 | n)
        elif n < 65536:
            kopf = struct.pack("!BBH", 0x81, 0x80 | 126, n)
        else:
            kopf = struct.pack("!BBQ", 0x81, 0x80 | 127, n)
        # Ein Client muss maskieren
        maskiert = bytes(b ^ maske[i % 4] for i, b in enumerate(nutz))
        self.s.sendall(kopf + maske + maskiert)

    def empfangen(self):
        """Eine ganze Nachricht, Fortsetzungsrahmen zusammengesetzt."""
        teile = []
        while True:
            b1, b2 = self._genau(2)
            fin, art = b1 & 0x80, b1 & 0x0F
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack("!H", self._genau(2))[0]
            elif n == 127:
                n = struct.unpack("!Q", self._genau(8))[0]
            maske = self._genau(4) if b2 & 0x80 else None
            nutz = self._genau(n)
            if maske:
                nutz = bytes(b ^ maske[i % 4] for i, b in enumerate(nutz))
            if art == 0x8:
                raise ConnectionError("WebSocket vom Browser geschlossen")
            if art == 0x9:                                   # Ping -> Pong
                self.s.sendall(struct.pack("!BB", 0x8A, 0x80 | len(nutz)) + b"\0\0\0\0" + nutz)
                continue
            if art in (0x1, 0x0):
                teile.append(nutz)
                if fin:
                    return b"".join(teile).decode("utf-8")

    def zu(self):
        try:
            self.s.close()
        except OSError:
            pass


class Browser:
    """Chrome headless mit einer Seite, gesteuert ueber CDP."""

    def __init__(self, breite=1600, hoehe=950, zusatz=None):
        self.port = self._freier_port()
        self.profil = tempfile.mkdtemp(prefix="slidewright-cdp-")
        self.prozess = subprocess.Popen(
            [browser_finden(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
             "--remote-debugging-port=%d" % self.port, "--user-data-dir=" + self.profil,
             "--window-size=%d,%d" % (breite, hoehe)] + list(zusatz or []) + ["about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        adresse = None
        for _ in range(100):
            try:
                ziele = json.load(urllib.request.urlopen(
                    "http://127.0.0.1:%d/json" % self.port, timeout=2))
                seiten = [z for z in ziele if z.get("type") == "page"]
                if seiten:
                    adresse = seiten[0]["webSocketDebuggerUrl"]
                    break
            except OSError:
                pass
            time.sleep(0.1)
        if not adresse:
            self.zu()
            raise RuntimeError("Chrome meldet keine Seite")
        self.ws = WebSocket(adresse)
        self.nr = 0
        self.ausnahmen = []
        self.anfragen = []          # mit netz_mitschreiben(): jede Adresse, die die Seite holt
        self.ruf("Runtime.enable")
        self.ruf("Page.enable")
        # Ohne Fenster hat die Seite nie den Fokus - Eingabefelder brauchen ihn
        self.ruf("Emulation.setFocusEmulationEnabled", enabled=True)
        self.abdeckung = os.environ.get("SW_ABDECKUNG_JS")
        if self.abdeckung:
            self.ruf("Profiler.enable")
            self.ruf("Profiler.startPreciseCoverage", callCount=True, detailed=True)

    def abdeckung_sichern(self):
        """Die Abdeckung bis hierher ablegen - nur unsere eigenen Dateien."""
        if not self.abdeckung:
            return
        try:
            daten = self.ruf("Profiler.takePreciseCoverage")["result"]
        except (RuntimeError, OSError, ConnectionError):
            return
        daten = [d for d in daten if d.get("url", "").split("?")[0].endswith(".js")]
        if not daten:
            return
        os.makedirs(self.abdeckung, exist_ok=True)
        name = "cdp-%d-%d-%d.json" % (os.getpid(), self.port, int(time.time() * 1000))
        with open(os.path.join(self.abdeckung, name), "w", encoding="utf-8") as f:
            json.dump(daten, f)

    @staticmethod
    def _freier_port():
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]

    def ruf(self, methode, _sitzung=None, **werte):
        self.nr += 1
        nr = self.nr
        nachricht = {"id": nr, "method": methode, "params": werte}
        if _sitzung:
            nachricht["sessionId"] = _sitzung
        self.ws.senden(json.dumps(nachricht))
        while True:
            d = json.loads(self.ws.empfangen())
            if d.get("method") == "Network.requestWillBeSent":
                self.anfragen.append(d["params"]["request"]["url"])
            if d.get("method") == "Runtime.exceptionThrown":
                e = d["params"]["exceptionDetails"]
                self.ausnahmen.append((e.get("exception") or {}).get("description")
                                      or e.get("text", "") + " " + e.get("url", ""))
            if d.get("id") == nr:
                if "error" in d:
                    raise RuntimeError(d["error"].get("message"))
                return d.get("result", {})

    def netz_mitschreiben(self):
        """Ab jetzt landet jede Anfrage der Seite in self.anfragen."""
        self.ruf("Network.enable")

    def oeffnen(self, adresse):
        # Beim Wegnavigieren gaebe es die Abdeckung der alten Seite nicht mehr
        self.abdeckung_sichern()
        self.ruf("Page.navigate", url=adresse)

    def js(self, ausdruck):
        r = self.ruf("Runtime.evaluate", expression=ausdruck, awaitPromise=True,
                     returnByValue=True)
        if "exceptionDetails" in r:
            raise RuntimeError("JS: " + str(r["exceptionDetails"].get("exception", {})
                                            .get("description", r["exceptionDetails"]))[:500])
        return r.get("result", {}).get("value")

    def js_rahmen(self, ausdruck):
        """Wie js(), aber im ersten eingebetteten Rahmen der Seite.

        Die Vorschau der Werkstatt hat eine andere Herkunft - die Seite
        selbst darf nicht hineinsehen, und das soll so bleiben. Das
        DevTools-Protokoll darf. Ein abgeschotteter Rahmen (sandbox ohne
        allow-same-origin) laeuft in einem eigenen Prozess; an den haengt
        sich die Pruefung als eigenes Ziel. Sonst: eine isolierte Welt im
        Rahmen, mit Zugriff auf sein DOM."""
        ziele = self.ruf("Target.getTargets")["targetInfos"]
        rahmen = [z for z in ziele if z.get("type") == "iframe"]
        if rahmen:
            sitzung = self.ruf("Target.attachToTarget", targetId=rahmen[0]["targetId"],
                               flatten=True)["sessionId"]
            try:
                r = self.ruf("Runtime.evaluate", _sitzung=sitzung, expression=ausdruck,
                             awaitPromise=True, returnByValue=True)
            finally:
                try:
                    self.ruf("Target.detachFromTarget", sessionId=sitzung)
                except RuntimeError:
                    pass
            if "exceptionDetails" in r:
                raise RuntimeError("JS im Rahmen: " + str(r["exceptionDetails"].get("exception", {})
                                                         .get("description", r["exceptionDetails"]))[:500])
            return r.get("result", {}).get("value")
        baum = self.ruf("Page.getFrameTree")["frameTree"]
        kinder = baum.get("childFrames") or []
        if not kinder:
            raise RuntimeError("kein Rahmen in der Seite")
        welt = self.ruf("Page.createIsolatedWorld", frameId=kinder[0]["frame"]["id"],
                        worldName="pruefung")
        r = self.ruf("Runtime.evaluate", expression=ausdruck, contextId=welt["executionContextId"],
                     awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r:
            raise RuntimeError("JS im Rahmen: " + str(r["exceptionDetails"].get("exception", {})
                                                     .get("description", r["exceptionDetails"]))[:500])
        return r.get("result", {}).get("value")

    def warte_rahmen(self, bedingung, sekunden=10):
        frist = time.time() + sekunden
        while time.time() < frist:
            try:
                if self.js_rahmen("!!(" + bedingung + ")"):
                    return True
            except RuntimeError:
                pass
            time.sleep(0.15)
        raise TimeoutError("im Rahmen nicht erfuellt: " + bedingung)

    def warte(self, bedingung, sekunden=10):
        frist = time.time() + sekunden
        while time.time() < frist:
            try:
                if self.js("!!(" + bedingung + ")"):
                    return True
            except RuntimeError:
                pass
            time.sleep(0.15)
        raise TimeoutError("nicht erfuellt: " + bedingung)

    def ruhe(self, sekunden):
        """Zeit vergehen lassen und dabei Ereignisse abholen."""
        frist = time.time() + sekunden
        while time.time() < frist:
            self.js("1")
            time.sleep(0.1)

    def bild(self, pfad):
        with open(pfad, "wb") as f:
            f.write(base64.b64decode(self.ruf("Page.captureScreenshot", format="png")["data"]))
        return pfad

    def zu(self):
        if getattr(self, "ws", None):
            if getattr(self, "abdeckung", None):
                self.abdeckung_sichern()
            self.ws.zu()
        try:
            self.prozess.kill()
            self.prozess.wait(timeout=5)
        except Exception:
            pass
        shutil.rmtree(self.profil, ignore_errors=True)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.zu()
