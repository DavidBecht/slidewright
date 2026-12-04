"""pruefe_fenster.py -- fenster.py: das eigene Fenster ohne die Leiste von Edge.

    python host/lokal/pruefe_fenster.py           # mit echtem Edge-Fenster (kurz sichtbar,
                                                  # bewegt einmal den Mauszeiger)
    python host/lokal/pruefe_fenster.py --still   # nur, was ohne Fenster geht

Ohne --still: ein Edge-App-Fenster mit eigenem Profil, gefunden ueber eine
Marke im Titel; der Fensterbereich schneidet die Leiste von Edge ab und
umfasst genau die Seite; Maximieren, Wiederherstellen, Minimieren; Ziehen
folgt dem Mauszeiger; Groesse an der rechten unteren Ecke; Schliessen.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import fenster as FE   # noqa: E402

FEHLER = []


def pruefe(name, ist, soll=True):
    if ist == soll:
        print("OK   " + name)
    else:
        print("FEHL %s: %r statt %r" % (name, ist, soll))
        FEHLER.append(name)


def still():
    print("== Ohne Fenster")
    FE._erlaubt, FE._hwnd = False, None
    pruefe("ohne erlauben: nicht verfuegbar", FE.verfuegbar(), False)
    pruefe("... und finden tut nichts", FE.finden("a" * 20), False)
    FE.erlauben(True)
    pruefe("erlaubt (unter Windows): verfuegbar", FE.verfuegbar(), os.name == "nt")
    for marke in ("", "kurz", "a" * 65, "mit leerzeichen und mehr", None, 3, "ab-cd" * 5):
        pruefe("Marke %r: abgelehnt, ohne zu suchen" % (marke,), FE.finden(marke), False)
    pruefe("ohne gefundenes Fenster: nichts geht", (FE.bereich(800, 600), FE.minimieren(), FE.maximieren(),
                                                  FE.schliessen(), FE.ziehen("bewegen")), (False,) * 5)
    pruefe("unbekannte Kante: abgelehnt", FE.ziehen("quer"), False)
    pruefe("Start als Unsinn: kein Absturz ohne Fenster", FE.ziehen("bewegen", ["a", True]), False)
    pruefe("zum_ende ohne Erlaubnis/Prozess: tut nichts", FE.zum_ende(frist=0.1), False)
    pruefe("Stand ohne Fenster", FE.stand(), {"verfuegbar": os.name == "nt", "gefunden": False, "maximiert": False})
    FE.erlauben(True, "123")
    pruefe("eine PID als Text gilt nicht", FE._pid, None)
    FE._erlaubt = False


def bildpunkte(punkte):
    """Farben von Bildschirmpunkten (r, g, b), ohne fremde Bibliothek."""
    import ctypes
    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    dc = u.GetDC(0)
    try:
        aus = []
        for x, y in punkte:
            f = g.GetPixel(dc, x, y) & 0xFFFFFF
            aus.append((f & 0xFF, (f >> 8) & 0xFF, (f >> 16) & 0xFF))
        return aus
    finally:
        u.ReleaseDC(0, dc)


def echt():
    import ctypes
    import ctypes.wintypes as W
    u = ctypes.windll.user32
    g = ctypes.windll.gdi32
    edge = [p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if os.path.isfile(p)]
    if not edge:
        print("     (kein Edge - uebersprungen)")
        return
    print("== Mit echtem Edge-Fenster")
    profil = tempfile.mkdtemp(prefix="sw-fenster-")
    marke = "swpruefe" + str(os.getpid()) + "abcdefgh"
    seite = ("data:text/html,<title>%s</title><body style='margin:0;background:%%23123'>"
             "<div style='height:38px;background:orange'></div></body>" % marke)
    p = subprocess.Popen([edge[0], "--app=" + seite, "--user-data-dir=" + profil, "--window-size=900,600"]
                         + FE.EDGE_SCHALTER)
    try:
        FE.erlauben(True, p.pid, prozess=p)
        frist = time.time() + 20
        while time.time() < frist and not FE.finden(marke):
            pass
        pruefe("gefunden ueber die Marke im Titel, im eigenen Edge-Prozess", FE.gefunden(), True)
        if not FE.gefunden():
            return
        time.sleep(3)
        pruefe("frisches Profil: kein Anmelde- oder Sync-Dialog, nur das eine Fenster",
               len(FE.eigene_fenster()), 1)
        h0 = FE._hwnd
        pruefe("ein zweites finden bindet nicht um", (FE.finden("swandere" + "x" * 12), FE._hwnd), (True, h0))
        FE._pid = p.pid + 1
        pruefe("ein Fenster eines anderen Prozesses gilt nicht", FE.gefunden(), False)
        FE._pid = p.pid
        time.sleep(1.0)
        c = W.RECT()
        u.GetClientRect(FE._hwnd, ctypes.byref(c))
        # Die Seite ist die Client-Flaeche ohne die Leiste von Edge: hier
        # rechnet die Pruefung mit 40 px Leiste wie die Huelle mit innerHeight
        innen_b, innen_h = c.right, c.bottom - 40
        pruefe("Bereich setzen", FE.bereich(innen_b, innen_h), True)
        # Das erste Setzen nimmt Titel- und Rahmenstil weg, die Client-Flaeche
        # aendert sich; die Huelle misst danach neu (resize) - hier ebenso
        time.sleep(0.5)
        u.GetClientRect(FE._hwnd, ctypes.byref(c))
        innen_b, innen_h = c.right, c.bottom - 40
        pruefe("... ohne Titel- und Rahmenstil", u.GetWindowLongW(FE._hwnd, -16) & FE._TITEL_RAHMEN, 0)
        FE.bereich(innen_b, innen_h)
        rgn = g.CreateRectRgn(0, 0, 0, 0)
        art = u.GetWindowRgn(FE._hwnd, rgn)
        box = W.RECT()
        g.GetRgnBox(rgn, ctypes.byref(box))
        r = W.RECT()
        u.GetWindowRect(FE._hwnd, ctypes.byref(r))
        pkt = W.POINT(0, 0)
        u.ClientToScreen(FE._hwnd, ctypes.byref(pkt))
        pruefe("der Bereich ist genau die Seite: unten in der Client-Flaeche, so breit wie sie",
               (art != 0, box.right - box.left, box.bottom - box.top, box.top, box.left),
               (True, innen_b, innen_h, pkt.y - r.top + 40, pkt.x - r.left))
        # Was ausserhalb des Bereichs liegt, muss man wirklich nicht sehen: Die
        # Zahlen oben stimmten, als Windows 11 dort einen hellen Streifen zeigte
        # (Nutzer, 3. Dezember 2026). Punkte ueber der Seite gegen dieselben
        # Punkte bei minimiertem Fenster.
        u.SetForegroundWindow(FE._hwnd)
        time.sleep(1.0)
        punkte = [(r.left + 30 + i * (r.right - r.left - 60) // 23, r.top + j) for i in range(24)
                  for j in (0, 6, 16, 26) if r.top + j < r.top + box.top - 2]
        mit = bildpunkte(punkte)
        u.ShowWindow(FE._hwnd, 6)
        time.sleep(1.2)
        ohne = bildpunkte(punkte)
        u.ShowWindow(FE._hwnd, 9)
        time.sleep(1.0)
        anders = sum(1 for a, b in zip(mit, ohne) if max(abs(a[k] - b[k]) for k in range(3)) > 24)
        pruefe("ueber der Seite ist nichts zu sehen (kein Streifen von Edge oder Windows)",
               (len(punkte) > 0, anders <= len(punkte) // 10), (True, True))
        print("     %d von %d Punkten anders als der Hintergrund" % (anders, len(punkte)))
        FE.bereich(innen_b, innen_h)
        pruefe("Unsinn als Masse: kein Bereich", (FE.bereich(10, 10), FE.bereich("x", 5), FE.bereich(99999, 600)),
               (False, False, False))
        FE.maximieren()
        time.sleep(0.8)
        pruefe("maximieren", FE.maximiert(), True)
        # Die Seite fuellt genau den Arbeitsbereich - nicht das Fensterrechteck
        # (Nutzer, 3. Dezember 2026: die Seite begann maximiert 23 px tiefer)
        c2, pk2, rm = W.RECT(), W.POINT(0, 0), W.RECT()
        u.GetClientRect(FE._hwnd, ctypes.byref(c2))
        u.ClientToScreen(FE._hwnd, ctypes.byref(pk2))
        u.GetWindowRect(FE._hwnd, ctypes.byref(rm))
        FE.bereich(c2.right, c2.bottom - 40)        # wie die Huelle nach dem Groessenwechsel
        rg2 = g.CreateRectRgn(0, 0, 0, 0)
        u.GetWindowRgn(FE._hwnd, rg2)
        b2 = W.RECT()
        g.GetRgnBox(rg2, ctypes.byref(b2))
        w = FE._arbeitsbereich()
        pruefe("... die Seite fuellt genau den Arbeitsbereich",
               (rm.left + b2.left, rm.top + b2.top, rm.left + b2.right, rm.top + b2.bottom),
               (w.left, w.top, w.right, w.bottom))
        FE.maximieren()
        time.sleep(0.6)
        pruefe("... und wiederherstellen", FE.maximiert(), False)
        FE.minimieren()
        time.sleep(0.6)
        pruefe("minimieren", bool(u.IsIconic(FE._hwnd)), True)
        u.ShowWindow(FE._hwnd, 9)
        time.sleep(0.6)
        # Ziehen: Taste druecken, ziehen() folgt, Zeiger bewegen, loslassen
        u.GetWindowRect(FE._hwnd, ctypes.byref(r))
        vor = (r.left, r.top, r.right - r.left, r.bottom - r.top)
        x, y = r.left + 300, r.top + 60
        u.SetCursorPos(x, y)
        time.sleep(0.1)
        u.mouse_event(0x0002, 0, 0, 0, 0)
        pruefe("ziehen beginnt", FE.ziehen("bewegen", [x, y]), True)
        pruefe("... ein zweites Ziehen zugleich: nein", FE.ziehen("bewegen"), False)
        for k in range(1, 11):
            u.SetCursorPos(x + 6 * k, y + 4 * k)
            time.sleep(0.03)
        time.sleep(0.1)
        u.mouse_event(0x0004, 0, 0, 0, 0)
        time.sleep(0.3)
        u.GetWindowRect(FE._hwnd, ctypes.byref(r))
        pruefe("das Fenster ist dem Zeiger gefolgt, gleich gross",
               (abs(r.left - vor[0] - 60) <= 2, abs(r.top - vor[1] - 40) <= 2, r.right - r.left, r.bottom - r.top),
               (True, True, vor[2], vor[3]))
        # Groesse an der Ecke rechts unten
        x, y = r.right - 2, r.bottom - 2
        u.SetCursorPos(x, y)
        u.mouse_event(0x0002, 0, 0, 0, 0)
        FE.ziehen("ru", [x, y])
        for k in range(1, 9):
            u.SetCursorPos(x + 10 * k, y + 5 * k)
            time.sleep(0.03)
        time.sleep(0.1)
        u.mouse_event(0x0004, 0, 0, 0, 0)
        time.sleep(0.3)
        r2 = W.RECT()
        u.GetWindowRect(FE._hwnd, ctypes.byref(r2))
        pruefe("an der Ecke: groesser, Ecke oben links bleibt",
               (r2.left, r2.top, abs((r2.right - r2.left) - (r.right - r.left) - 80) <= 2,
                abs((r2.bottom - r2.top) - (r.bottom - r.top) - 40) <= 2), (r.left, r.top, True, True))
        print("     vorher %d x %d, nachher %d x %d, Bildschirm %d" % (r.right - r.left, r.bottom - r.top, r2.right - r2.left, r2.bottom - r2.top, u.GetSystemMetrics(0)))
        h = FE._hwnd
        pruefe("schliessen", FE.schliessen(), True)
        time.sleep(1.5)
        pruefe("... das Fenster ist weg", bool(u.IsWindow(h)), False)
    finally:
        FE._erlaubt, FE._hwnd = False, None
        p.kill()
        time.sleep(0.5)
        shutil.rmtree(profil, ignore_errors=True)


def schliessen_haengt():
    """Nutzer, 2. Dezember 2026: „das Schliessen geht nicht immer, manchmal tut
    es nichts“. Nachgestellt: eine Seite mit beforeunload-Abfrage (wie die
    Huelle mit Ungespeichertem) - WM_CLOSE allein liess das Fenster stehen und
    oeffnete einen Dialog. Und: ein verlorenes Handle."""
    import ctypes
    import ctypes.wintypes as W
    u = ctypes.windll.user32
    edge = [p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if os.path.isfile(p)]
    if not edge:
        print("     (kein Edge - uebersprungen)")
        return
    print("== Schliessen, wenn die Seite fragt oder das Handle fehlt")
    for fall in ("fragt", "ohne Handle", "Dienst endet"):
        profil = tempfile.mkdtemp(prefix="sw-fenster-zu-")
        marke = "swzu" + str(os.getpid()) + {"fragt": "abcdefgh", "ohne Handle": "ijklmnop"}.get(fall, "qrstuvwx")
        seite = ("data:text/html,<title>%s</title><p>x</p><script>addEventListener('beforeunload',"
                 "function(e){e.preventDefault();e.returnValue='';});</script>" % marke)
        p = subprocess.Popen([edge[0], "--app=" + seite, "--user-data-dir=" + profil, "--window-size=700,500"]
                             + FE.EDGE_SCHALTER)
        try:
            FE.erlauben(True, p.pid, prozess=p)   # wie werkstatt.py - ohne Popen beendet schliessen() nichts (0.12.0, N1)
            frist = time.time() + 20
            while time.time() < frist and not FE.finden(marke):
                pass
            if not FE.gefunden():
                pruefe("%s: Fenster gefunden" % fall, False)
                continue
            time.sleep(2)
            # beforeunload greift erst nach einer Geste in der Seite
            r = W.RECT()
            u.GetWindowRect(FE._hwnd, ctypes.byref(r))
            u.SetForegroundWindow(FE._hwnd)
            u.SetCursorPos(r.left + 200, r.top + 200)
            u.mouse_event(0x0002, 0, 0, 0, 0)
            u.mouse_event(0x0004, 0, 0, 0, 0)
            time.sleep(0.5)
            h = FE._hwnd
            if fall == "ohne Handle":
                FE._hwnd = None                    # wie nach einem verlorenen Handle
            if fall == "Dienst endet":
                # 4. Dezember 2026: Der Dienst endete nach dem Standby aus
                # Stille, Edge blieb offen - jetzt nimmt er es mit, auch wenn
                # die Seite fragt
                pruefe("%s: zum_ende nimmt das eigene Fenster mit" % fall, FE.zum_ende(frist=1.5), True)
            else:
                pruefe("%s: schliessen nimmt den Auftrag an" % fall, FE.schliessen(frist=1.5), True)
            ende = time.time() + 8
            while time.time() < ende and (u.IsWindow(h) or p.poll() is None):
                time.sleep(0.2)
            pruefe("%s: das Fenster ist weg und der eigene Edge-Prozess beendet" % fall,
                   (bool(u.IsWindow(h)), p.poll() is not None), (False, True))
        finally:
            FE._erlaubt, FE._hwnd = False, None
            if p.poll() is None:
                p.kill()
            time.sleep(0.5)
            shutil.rmtree(profil, ignore_errors=True)


def main():
    still()
    if "--still" not in sys.argv and os.name == "nt":
        echt()
        schliessen_haengt()
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not FEHLER else "%d FEHL" % len(FEHLER)))
    return 1 if FEHLER else 0


if __name__ == "__main__":
    sys.exit(main())
