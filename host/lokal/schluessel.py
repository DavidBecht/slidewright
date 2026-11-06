"""schluessel.py -- Den API-Schluessel des Nutzers verwahren.

Der Schluessel gehoert dem Nutzer, nicht dem Projekt. Er liegt deshalb
nie im Vortragsordner und nie im Repository, sondern

  1. in der Umgebungsvariablen ANTHROPIC_API_KEY, oder
  2. in einer Datei im Benutzerprofil, dort eingetragen ueber die
     Oberflaeche.

Die Umgebung gewinnt. Wer sie gesetzt hat, hat das absichtlich getan - und
die Oberflaeche sagt es dazu, damit niemand einen Schluessel eintraegt und
sich wundert, warum ein anderer benutzt wird.

**Die Richtung ist entscheidend.** Eintragen heisst: einmal vom Browser zum
Dienst. Zurueck geht er nie - weder in eine Antwort, noch in ein Protokoll,
noch in eine Fehlermeldung. Was die Oberflaeche zu sehen bekommt, ist
`auskunft()`: ob einer da ist, woher er kommt, und die letzten vier
Zeichen. Mehr braucht man nicht, um zu erkennen, ob der richtige liegt.
"""

import io
import os
import stat

UMGEBUNG = "ANTHROPIC_API_KEY"
DATEINAME = "anthropic.schluessel"


def ordner():
    """Wo der Schluessel liegt. Pro Betriebssystem der uebliche Ort."""
    if os.name == "nt":
        basis = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(basis, "Slidewright")
    basis = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config")
    return os.path.join(basis, "slidewright")


def pfad():
    return os.path.join(ordner(), DATEINAME)


def aus_datei():
    try:
        with io.open(pfad(), encoding="utf-8") as f:
            return f.read().strip() or None
    except OSError:
        return None


def aus_umgebung():
    return (os.environ.get(UMGEBUNG) or "").strip() or None


def lesen():
    """Der Schluessel, der tatsaechlich benutzt wird - oder None.

    Nur fuer den Aufruf an die API. Dieser Wert darf das Gehaeuse nicht
    verlassen.
    """
    return aus_umgebung() or aus_datei()


def pruefen(wert):
    """Liefert einen Grund, warum das kein Schluessel sein kann - oder None.

    Absichtlich nachsichtig: Schluesselformate aendern sich, und ein
    Werkzeug, das einen gueltigen Schluessel ablehnt, ist schlimmer als
    eines, das einen falschen durchlaesst - der faellt beim ersten Aufruf
    ohnehin auf.
    """
    if not wert or not wert.strip():
        return "Leer."
    wert = wert.strip()
    if len(wert) < 20:
        return "Zu kurz - sieht nach einem abgeschnittenen Einfuegen aus."
    if any(c in wert for c in "\r\n\t "):
        return "Enthaelt Leerraum - vermutlich zu viel mitkopiert."
    return None


def warnung(wert):
    """Ein Hinweis, der nicht am Speichern hindert."""
    if wert and not wert.strip().startswith("sk-ant-"):
        return "Faengt nicht mit sk-ant- an. Gespeichert ist er trotzdem."
    return None


def schreiben(wert):
    """Legt den Schluessel im Benutzerprofil ab. Wirft bei Unsinn."""
    grund = pruefen(wert)
    if grund:
        raise ValueError(grund)
    wert = wert.strip()
    os.makedirs(ordner(), exist_ok=True)
    ziel = pfad()
    vorlaeufig = ziel + ".neu"
    with io.open(vorlaeufig, "w", encoding="utf-8", newline="\n") as f:
        f.write(wert + "\n")
    try:
        # Nur fuer den Besitzer lesbar. Unter Windows wirkungslos, dort
        # schuetzt das Benutzerprofil selbst - deshalb kein Aufheben darum.
        os.chmod(vorlaeufig, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass
    os.replace(vorlaeufig, ziel)
    return auskunft()


def loeschen():
    try:
        os.remove(pfad())
    except OSError:
        pass
    return auskunft()


def auskunft():
    """Was die Oberflaeche erfahren darf. Nie der Schluessel selbst.

    `endung` sind die letzten vier Zeichen - genug, um zwei Schluessel
    auseinanderzuhalten, zu wenig, um etwas damit anzufangen.
    """
    umgebung = aus_umgebung()
    datei = aus_datei()
    benutzt = umgebung or datei
    return {
        "da": bool(benutzt),
        "quelle": "umgebung" if umgebung else ("datei" if datei else None),
        "endung": benutzt[-4:] if benutzt else None,
        "datei_da": bool(datei),
        "umgebung_da": bool(umgebung),
        "umgebungsname": UMGEBUNG,
        "ablage": pfad(),
    }
