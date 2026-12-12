"""fenster.py -- Das Fenster der Werkstatt ohne die Titelleiste von Edge.

Nutzer, 28. November 2026: eine eigene obere Leiste mit Minimieren,
Maximieren, Schliessen, Menues, Reitern und dem Weg zum Modell.

Das Fenster ist Edge im App-Modus (`--app=`). Edge zeichnet seine
Titelleiste selbst, im Fenster - ein anderer Fensterstil aendert daran
nichts (gemessen). Was traegt (gemessen):
- Ein Fensterbereich (SetWindowRgn), der genau die Webseite umfasst: Die
  Leiste von Edge und der unsichtbare Groessenrahmen sind weg, die Leiste
  der Huelle ist die Titelleiste.
- Minimieren, Maximieren, Wiederherstellen, Schliessen ueber ShowWindow
  und WM_CLOSE.
- Ziehen und Groesse aendern: Die Huelle meldet den Druck auf die Leiste
  bzw. eine Kante, und ein Faden hier folgt dem Mauszeiger (GetCursorPos),
  bis die Taste losgelassen ist. Eine gepostete WM_NCLBUTTONDOWN wirkt
  ueber Prozessgrenzen nicht (gemessen).

Nur Windows, nur wenn die Werkstatt ihr Fenster selbst geoeffnet hat. Sonst
`verfuegbar() is False`, und die Huelle zeigt keine eigenen Fensterknoepfe -
die Leiste von Edge bleibt, wie sie ist. Nur Standardbibliothek (ctypes).
"""

import os
import threading
import time

AN = os.name == "nt"
if AN:
    import ctypes
    import ctypes.wintypes as W
    _u = ctypes.windll.user32
    _g = ctypes.windll.gdi32
    _u.GetWindowLongW.restype = ctypes.c_long
    _ENUM = ctypes.WINFUNCTYPE(ctypes.c_bool, W.HWND, W.LPARAM)

    # In echten Bildschirmpixeln rechnen: Die Huelle schickt innerWidth mal
    # devicePixelRatio. Ohne das rechnete Windows diesem Prozess bei 125 %
    # Skalierung alle Koordinaten um - den Fensterbereich aber nicht (gemessen).
    try:
        _u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))      # pro Monitor, v2
    except (AttributeError, OSError):
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except (AttributeError, OSError):
            pass

_hwnd = None
_erlaubt = False
_pid = None          # der Edge-Prozess, den die Werkstatt selbst gestartet hat
_zug = threading.Lock()
MIN_B, MIN_H = 720, 480


def erlauben(an=True, pid=None, prozess=None):
    """Die Werkstatt hat ihr Fenster selbst geoeffnet - nur dann. pid: der
    Edge-Prozess mit eigenem Profil; nur seine Fenster gelten (ein Fenster
    nur am Titel zu erkennen, traf auch einen normalen Browser, in dem
    jemand die Huelle geoeffnet hatte - sicherheits-pruefer, 0.6.9, M1)."""
    global _erlaubt, _pid, _proc
    _erlaubt = bool(an) and AN
    _pid = pid if isinstance(pid, int) and not isinstance(pid, bool) else None
    # Das Popen-Objekt bleibt: solange sein Handle offen ist, vergibt Windows
    # die PID nicht neu, und poll() sagt, ob Edge noch lebt (sicherheits-pruefer 0.12.0, N1)
    _proc = prozess if _pid is not None else None


_proc = None


def _prozess(h):
    p = W.DWORD()
    _u.GetWindowThreadProcessId(h, ctypes.byref(p))
    return p.value


def verfuegbar():
    return _erlaubt


def griff():
    """Das eigene Fenster (HWND) als Zahl - oder None. Damit ein Dialog von
    Windows davor steht, nicht dahinter."""
    return int(_hwnd) if _hwnd and verfuegbar() else None


def gefunden():
    # Auch der Prozess muss noch stimmen: Ein Handle kann nach dem Schliessen
    # neu vergeben werden (N1)
    return (bool(_hwnd) and AN and bool(_u.IsWindow(_hwnd)) and
            (_pid is None or _prozess(_hwnd) == _pid))


def finden(marke):
    """Das sichtbare Fenster, dessen Titel die Marke enthaelt (die Huelle
    setzt sie kurz als Titel). True, wenn gefunden."""
    global _hwnd
    if not (_erlaubt and isinstance(marke, str) and 16 <= len(marke) <= 64 and marke.isalnum()):
        return False
    if gefunden():
        return True                           # einmal gebunden, nie umgebunden
    treffer = []

    def rueckruf(h, _):
        n = _u.GetWindowTextLengthW(h)
        if n and _u.IsWindowVisible(h):
            b = ctypes.create_unicode_buffer(n + 1)
            _u.GetWindowTextW(h, b, n + 1)
            # Genau die Marke (Edge im App-Modus zeigt nur den Seitentitel),
            # und nur ein Fenster des eigenen Edge-Prozesses
            if b.value == marke and (_pid is None or _prozess(h) == _pid):
                treffer.append(h)
        return True

    for _ in range(20):                       # der Titel braucht einen Moment
        _u.EnumWindows(_ENUM(rueckruf), 0)
        if treffer:
            _hwnd = treffer[0]
            return True
        time.sleep(0.1)
    return False


def _rechtecke():
    r, c, p = W.RECT(), W.RECT(), W.POINT(0, 0)
    _u.GetWindowRect(_hwnd, ctypes.byref(r))
    _u.GetClientRect(_hwnd, ctypes.byref(c))
    _u.ClientToScreen(_hwnd, ctypes.byref(p))
    return r, c, p


def bereich(innen_b, innen_h):
    """Den Fensterbereich auf die Webseite setzen: innen_b x innen_h sind
    die Masse der Seite in Bildschirmpixeln (innerWidth/Height mal
    devicePixelRatio). Die Seite sitzt unten in der Client-Flaeche - darueber
    zeichnet Edge seine Leiste."""
    if not gefunden():
        return False
    try:
        innen_b, innen_h = int(innen_b), int(innen_h)
    except (TypeError, ValueError):
        return False
    # Erst die Stile: Ihr Wechsel verschiebt die Client-Flaeche um einen Punkt
    _ohne_hintergrund()
    _ohne_rahmen()
    r, c, p = _rechtecke()
    if not (50 <= innen_b <= c.right + 2 and 50 <= innen_h <= c.bottom + 2):
        return False
    global _seite
    links = p.x - r.left
    oben = p.y - r.top + (c.bottom - innen_h)
    # Wie die Seite im Fenster sitzt - fuers eigene Maximieren
    _seite = (links, oben, (r.right - r.left) - links - innen_b, (r.bottom - r.top) - oben - innen_h)
    rgn = _g.CreateRectRgn(links, oben, links + innen_b, oben + innen_h)
    return bool(_u.SetWindowRgn(_hwnd, rgn, True))


_seite = None          # (links, oben, rechts, unten): Abstand der Seite zum Fensterrand
_vor_max = None        # das Rechteck vor dem eigenen Maximieren, sonst None


def _ohne_hintergrund():
    """Den Hintergrund, den Windows 11 hinter die Titelleiste von Edge legt
    (Mica), abschalten: Er liegt ausserhalb des Fensterbereichs und bleibt
    trotzdem stehen - ein heller Streifen mit runden Ecken ueber der Leiste
    der Huelle (Nutzer, 3. Dezember 2026, gemessen: 90 % der Punkte darueber
    anders als der Hintergrund, danach keiner). Bei jedem Setzen des Bereichs,
    falls Edge ihn wieder einschaltet. DWMWA_NCRENDERING_POLICY hilft nicht,
    es macht ihn wieder sichtbar. Unter Windows 10 gibt es das Attribut nicht
    - dann ist der Aufruf wirkungslos."""
    try:
        keiner = ctypes.c_int(1)                       # DWMSBT_NONE
        ctypes.windll.dwmapi.DwmSetWindowAttribute(_hwnd, 38, ctypes.byref(keiner), 4)
    except (AttributeError, OSError):
        pass


_TITEL_RAHMEN = 0x00C00000 | 0x00040000     # WS_CAPTION | WS_THICKFRAME


def _ohne_rahmen():
    """Titel- und Groessenrahmen-Stil weg (Nutzer, 3. Dezember 2026, nach
    0.13.2: „eine transparente Leiste mit Rand drueber“). Windows 11 zeichnet
    Rand und Schatten um das ganze Fensterrechteck - auch um die
    abgeschnittene Leiste von Edge. Ohne diese Stile nicht mehr (gemessen);
    der Bereich ueber der Seite ist dann leer und laesst Klicks durch. Ziehen
    und Groesse aendern machen wir ohnehin selbst. Nur wenn noch gesetzt -
    das Umschalten loest ein neues Setzen des Bereichs aus."""
    try:
        stil = _u.GetWindowLongW(_hwnd, -16)            # GWL_STYLE
        if stil & _TITEL_RAHMEN:
            _u.SetWindowLongW(_hwnd, -16, stil & ~_TITEL_RAHMEN)
            # SWP_NOSIZE | NOMOVE | NOZORDER | NOACTIVATE | FRAMECHANGED
            _u.SetWindowPos(_hwnd, 0, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020)
    except (AttributeError, OSError):
        pass


def _arbeitsbereich():
    """Der Arbeitsbereich (ohne Taskleiste) des Bildschirms mit dem Fenster."""
    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", W.DWORD), ("rcMonitor", W.RECT), ("rcWork", W.RECT), ("dwFlags", W.DWORD)]
    mon = _u.MonitorFromWindow(_hwnd, 2)               # MONITOR_DEFAULTTONEAREST
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if not _u.GetMonitorInfoW(mon, ctypes.byref(mi)):
        return None
    return mi.rcWork


def minimieren():
    if not gefunden():
        return False
    _u.ShowWindow(_hwnd, 6)
    return True


def maximieren():
    """Maximieren oder, wenn schon maximiert, wiederherstellen.

    Selbst, nicht mit SW_MAXIMIZE (Nutzer, 3. Dezember 2026: „das Vollbild
    spart diese [Leiste] nicht aus“): Windows maximiert das Fensterrechteck,
    die Seite sass darin unter der unsichtbaren Leiste von Edge, 23 px unter
    dem Bildschirmrand - und ohne Titelstil deckte es die Taskleiste zu.
    Jetzt wird das Fenster so gelegt, dass genau die Seite den Arbeitsbereich
    fuellt; was darueber und daneben liegt, ist ausserhalb des Bereichs."""
    global _vor_max
    if not gefunden():
        return False
    if _u.IsZoomed(_hwnd):                              # von Windows maximiert (Win+Pfeil)
        _u.ShowWindow(_hwnd, 9)
        return True
    if _vor_max is not None:
        a = _vor_max
        _vor_max = None
        _u.SetWindowPos(_hwnd, 0, a[0], a[1], a[2], a[3], 0x0004 | 0x0010)
        return True
    w = _arbeitsbereich()
    if w is None or _seite is None:
        _u.ShowWindow(_hwnd, 3)
        return True
    r = W.RECT()
    _u.GetWindowRect(_hwnd, ctypes.byref(r))
    _vor_max = (r.left, r.top, r.right - r.left, r.bottom - r.top)
    links, oben, rechts, unten = _seite
    _u.SetWindowPos(_hwnd, 0, w.left - links, w.top - oben, (w.right - w.left) + links + rechts,
                    (w.bottom - w.top) + oben + unten, 0x0004 | 0x0010)
    return True


def maximiert():
    return gefunden() and (bool(_u.IsZoomed(_hwnd)) or _vor_max is not None)


def nach_vorn():
    """Das Fenster nach vorn holen (ein Doppelklick auf eine .slidewright ging
    an diese laufende Werkstatt). Die zweite Werkstatt hat vorher
    AllowSetForegroundWindow gerufen - sonst blinkt nur die Taskleiste."""
    if not gefunden():
        return False
    if _u.IsIconic(_hwnd):
        _u.ShowWindow(_hwnd, 9)                           # SW_RESTORE
    return bool(_u.SetForegroundWindow(_hwnd))


def vorn_erlauben():
    """In der zweiten Werkstatt: jedem erlauben, sein Fenster nach vorn zu holen."""
    if AN:
        try:
            _u.AllowSetForegroundWindow(-1)               # ASFW_ANY
        except (AttributeError, OSError):
            pass


SCHLIESSEN_FRIST = 4.0      # s - danach wird der eigene Edge-Prozess beendet


def _prozess_beenden(pid):
    """Den eigenen Edge-Prozess beenden (eigenes Profil - nie den Browser des
    Nutzers). Mit seinen Kindern; taskkill liegt fest unter System32."""
    if not (AN and isinstance(pid, int) and pid > 0):
        return False
    taskkill = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskkill.exe")
    try:
        import subprocess
        r = subprocess.run([taskkill, "/PID", str(pid), "/T", "/F"], capture_output=True, timeout=10)
        return r.returncode == 0
    except (OSError, ValueError, Exception):   # noqa: BLE001 - dann eben nicht
        return False


def schliessen(frist=None):
    """Das Fenster schliessen (Nutzer, 2. Dezember 2026: „das Schliessen geht
    nicht immer, manchmal tut es nichts“). Gemessen: Hat die Seite eine
    beforeunload-Abfrage, bleibt das Fenster nach WM_CLOSE offen und ein
    Dialog erscheint - im zugeschnittenen Fenster leicht uebersehen. Und war
    das Handle verloren, geschah gar nichts. Jetzt: WM_CLOSE an das Fenster
    (oder, ohne Handle, an jedes Fenster des eigenen Edge-Prozesses); steht
    es nach `frist` Sekunden noch, wird der eigene Edge-Prozess beendet. Die
    Huelle fragt vorher selbst, ob Ungespeichertes verloren gehen darf."""
    if not (_erlaubt and AN):
        return False
    frist = SCHLIESSEN_FRIST if frist is None else frist
    ziele = [_hwnd] if gefunden() else eigene_fenster()
    for h in ziele:
        _u.PostMessageW(h, 0x0010, 0, 0)                  # WM_CLOSE
    pid = _pid
    if not ziele and not pid:
        return False

    proc = _proc

    def nachsehen():
        time.sleep(frist)
        # Nur ein Edge, das nachweislich noch laeuft - nie eine PID, die
        # inzwischen einem anderen Prozess gehoeren koennte
        lebt = proc is not None and proc.poll() is None and getattr(proc, "pid", None) == pid
        offen = [h for h in ziele if _u.IsWindow(h) and _prozess(h) == pid] if ziele else [True]
        if offen and lebt and _pid == pid:
            _prozess_beenden(pid)
    threading.Thread(target=nachsehen, daemon=True).start()
    return True


def zum_ende(frist=2.0):
    """Der Dienst endet aus Stille (Nutzer, 4. Dezember 2026): das eigene
    Fenster mitnehmen. WM_CLOSE, und steht der eigene Edge-Prozess nach
    `frist` Sekunden noch, wird er beendet. Nur das Edge, das die Werkstatt
    selbst gestartet hat und das nachweislich noch laeuft. Wartet (anders
    als schliessen), weil der Dienst gleich danach endet."""
    if not (_erlaubt and AN):
        return False
    pid, proc = _pid, _proc
    if not (proc is not None and pid and getattr(proc, "pid", None) == pid and proc.poll() is None):
        return False
    ziele = [_hwnd] if gefunden() else eigene_fenster()
    for h in ziele:
        _u.PostMessageW(h, 0x0010, 0, 0)                  # WM_CLOSE
    ende = time.time() + frist
    while time.time() < ende:
        if proc.poll() is not None:
            return True
        time.sleep(0.1)
    return _prozess_beenden(pid) if proc.poll() is None else True


# Ein frisches Edge-Profil meldet sich auf einem Rechner mit Schul- oder
# Firmenkonto von selbst an und legt einen Sync-Dialog ueber die Werkstatt
# (gesehen am 28. November 2026). Diese Schalter verhindern das - das Profil
# der Werkstatt soll nichts synchronisieren.
EDGE_SCHALTER = ["--no-first-run", "--no-default-browser-check",
                 "--disable-features=msImplicitSignin,msEdgeSyncConsent,msSigninFirstRun"]


def eigene_fenster():
    """Alle sichtbaren Fenster des eigenen Edge-Prozesses (fuer die Pruefung)."""
    if not (AN and _pid):
        return []
    aus = []

    def rueckruf(h, _):
        if _u.IsWindowVisible(h) and _prozess(h) == _pid:
            aus.append(h)
        return True
    _u.EnumWindows(_ENUM(rueckruf), 0)
    return aus


KANTEN = ("bewegen", "l", "r", "o", "u", "lo", "ro", "lu", "ru")


def ziehen(art="bewegen", start=None):
    """Dem Mauszeiger folgen, solange die linke Taste gedrueckt ist: das
    Fenster bewegen oder an einer Kante seine Groesse aendern. Kehrt sofort
    zurueck; ein Faden folgt. Ein maximiertes Fenster wird beim Ziehen erst
    wiederhergestellt, unter dem Zeiger."""
    if not gefunden() or art not in KANTEN or not _zug.acquire(blocking=False):
        return False

    def folgen():
        try:
            p0 = W.POINT()
            _u.GetCursorPos(ctypes.byref(p0))
            # Wo gedrueckt wurde (die Seite meldet es mit) - sonst ginge, was
            # sich zwischen Druck und Anfrage schon bewegt hat, verloren.
            # Nur, wenn es plausibel nah ist (mehrere Bildschirme, Skalierung)
            if (isinstance(start, (list, tuple)) and len(start) == 2 and
                    all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in start) and
                    abs(start[0] - p0.x) < 120 and abs(start[1] - p0.y) < 120):
                p0 = W.POINT(int(start[0]), int(start[1]))
            if art == "bewegen" and _u.IsZoomed(_hwnd):
                r = W.RECT()
                _u.GetWindowRect(_hwnd, ctypes.byref(r))
                anteil = (p0.x - r.left) / max(1, r.right - r.left)
                _u.ShowWindow(_hwnd, 9)
                time.sleep(0.05)
                r2 = W.RECT()
                _u.GetWindowRect(_hwnd, ctypes.byref(r2))
                b2 = r2.right - r2.left
                _u.SetWindowPos(_hwnd, 0, int(p0.x - anteil * b2), max(0, p0.y - 12), 0, 0, 0x0001 | 0x0004 | 0x0010)
            global _vor_max
            if _vor_max is not None:
                # Selbst maximiert: beim Bewegen die alte Groesse unter dem
                # Zeiger, an einer Kante ab der jetzigen Groesse weiter
                a, _vor_max = _vor_max, None
                if art == "bewegen":
                    r = W.RECT()
                    _u.GetWindowRect(_hwnd, ctypes.byref(r))
                    anteil = (p0.x - r.left) / max(1, r.right - r.left)
                    oben = p0.y - (r.top + (_seite[1] if _seite else 0))
                    _u.SetWindowPos(_hwnd, 0, int(p0.x - anteil * a[2]),
                                    p0.y - oben - (_seite[1] if _seite else 0), a[2], a[3], 0x0004 | 0x0010)
            r0 = W.RECT()
            _u.GetWindowRect(_hwnd, ctypes.byref(r0))
            ende = time.time() + 120
            while _u.GetAsyncKeyState(0x01) & 0x8000 and time.time() < ende:
                pt = W.POINT()
                _u.GetCursorPos(ctypes.byref(pt))
                dx, dy = pt.x - p0.x, pt.y - p0.y
                links, oben, rechts, unten = r0.left, r0.top, r0.right, r0.bottom
                if art == "bewegen":
                    links, oben, rechts, unten = links + dx, oben + dy, rechts + dx, unten + dy
                else:
                    if "l" in art:
                        links = min(links + dx, rechts - MIN_B)
                    if "r" in art:
                        rechts = max(rechts + dx, links + MIN_B)
                    if "o" in art:
                        oben = min(oben + dy, unten - MIN_H)
                    if "u" in art:
                        unten = max(unten + dy, oben + MIN_H)
                _u.SetWindowPos(_hwnd, 0, links, oben, rechts - links, unten - oben, 0x0004 | 0x0010)
                time.sleep(0.008)
        finally:
            _zug.release()

    try:
        threading.Thread(target=folgen, daemon=True).start()
    except BaseException:
        _zug.release()                        # sonst bliebe die Sperre fuer immer belegt (N2)
        raise
    return True


def stand():
    return {"verfuegbar": verfuegbar(), "gefunden": gefunden(), "maximiert": maximiert()}
