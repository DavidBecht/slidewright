"""ki.py -- Der einzige Ort, an dem die Werkstatt ein Modell ruft.

Was gesendet wird, baut die Oberflaeche (werkstatt/ki/ki.js) und zeigt es
vorher an (Regel 6). Hier wird nur noch geschickt: mit dem Schluessel des
Nutzers, ueber das offizielle SDK, und mit einer Antwort in fester Form.

Zwei Auflagen aus CLAUDE.md:

1. Nur diese Datei importiert `anthropic`. Und zwar erst beim Aufruf -
   fehlt das Paket, startet die Werkstatt trotzdem, und die Oberflaeche
   sagt ruhig, was zu tun ist.
2. Der Schluessel verlaesst dieses Modul nicht. Er steht in keiner Antwort,
   keiner Fehlermeldung, keinem Protokoll. Fehler werden deshalb hier in
   eigene Saetze uebersetzt, statt den Text der Ausnahme weiterzureichen.

Die Antwort kommt als JSON nach einem Schema (output_config.format), nicht
als Prosa. Ein erzwungener Werkzeugaufruf waere die andere Form - auf
claude-opus-5-5 gibt tool_choice "tool"/"any" aber 400, und wo der Aufruf
nur dazu da waere, JSON zu bekommen, ist das Schema der direkte Weg.
"""

import json
import re
import threading

import schluessel as S

MODELL = "claude-opus-5-5"

# Die Antwort ist eine Folie und ein paar Saetze - grosszuegig, damit eine
# lange Folie nicht mitten im Code abbricht. Gestreamt wird ohnehin.
MAX_TOKENS = 32000

# Mehr geht nicht hinaus, egal was die Oberflaeche baut. Ein Netz gegen den
# Ordner voller Skripten, der versehentlich mit in die Anfrage rutscht.
MAX_ZEICHEN = 400_000

# Denken: adaptiv ist auf diesem Modell ohnehin an. Effort "high", weil
# eine Folie Code ist - start(), schritt(), SVG - und Fehler dort die
# Seite weiss machen.
AUFWAND = "high"

# Lehnt das Modell aus Sicherheitsgruenden ab, uebernimmt serverseitig ein
# anderes - nach Kategorie, ohne dass wir eine Liste pflegen.
AUSWEICHEN_BETA = "server-side-fallback-2026-07-01"


class KiFehler(Exception):
    """Ein Fehler mit einem Satz, den die Oberflaeche zeigen darf."""


class AnfrageFehler(Exception):
    """Die Anfrage selbst taugt nicht. Eigene Klasse statt ValueError: Ein
    ValueError aus dem SDK soll nicht mit seinem Text bis in die
    Oberflaeche durchrutschen."""


def _ohne_schluessel(text):
    """Vorsorglich: alles, was wie ein Schluessel aussieht, schwaerzen."""
    return re.sub(r"sk-ant-[A-Za-z0-9_\-]+", "sk-ant-…", str(text))


def _paket():
    try:
        import anthropic                                   # noqa: F401
        return anthropic
    except ImportError:
        return None


def stand():
    """Was die Oberflaeche wissen muss, bevor sie etwas anbietet.

    Nie der Schluessel - nur ob einer da ist. Den Rest (woher, letzte vier
    Zeichen) liefert schluessel.auskunft() an anderer Stelle.
    """
    paket = _paket()
    return {
        "paket": bool(paket),
        "paketversion": getattr(paket, "__version__", None) if paket else None,
        "schluessel": bool(S.lesen()),
        "modell": MODELL,
        "max_zeichen": MAX_ZEICHEN,
        "hinweis": None if paket else
            "Das Paket 'anthropic' fehlt. Einmal im Terminal: pip install anthropic "
            "- dann die Werkstatt neu starten.",
    }


def _pruefen(system, nachricht, schema):
    if not isinstance(system, str) or not isinstance(nachricht, str):
        raise AnfrageFehler("system und nachricht muessen Text sein.")
    if not isinstance(schema, dict) or schema.get("type") != "object":
        raise AnfrageFehler("Das Schema muss ein JSON-Objekt beschreiben.")
    zeichen = len(system) + len(nachricht)
    if zeichen > MAX_ZEICHEN:
        raise AnfrageFehler("Die Anfrage waere %d Zeichen lang, erlaubt sind %d."
                         % (zeichen, MAX_ZEICHEN))
    if not nachricht.strip():
        raise AnfrageFehler("Leere Nachricht.")


# Wie oft das Modell in einer Runde nachschlagen darf, bevor abgebrochen
# wird. Jeder Aufruf schickt den ganzen bisherigen Verlauf noch einmal -
# mehr als das kostet, ohne dass die Folie besser wird.
WERKZEUG_RUNDEN_MAX = 25


def _werkzeuge_api():
    import lesen as L
    return [{"name": w["name"], "description": w["beschreibung"], "input_schema": w["parameter"]}
            for w in L.WERKZEUGE]


def anfragen(system, nachricht, schema, client=None, projekt=None, ereignis=None, halt=None,
             obergrenze=None, ausnehmen=None):
    """Schickt eine Anfrage und liefert die Antwort als Objekt.

    Rueckgabe: {antwort: dict, nutzung: {...}, modell, stop, anfrage_id, gelesen}
    Wirft AnfrageFehler bei unzulaessiger Eingabe, KiFehler bei allem, was
    unterwegs schiefgeht - beides mit einem Satz, der gezeigt werden darf.

    Mit `projekt` darf das Modell darin lesen: die Werkzeuge aus lesen.py,
    ausgefuehrt hier im Gehaeuse, in einer Schleife, bis das Modell die
    Antwort nach Schema gibt. `ereignis(e)` bekommt jedes Lesen sofort,
    `halt` (threading.Event) haelt an - vor dem naechsten Aufruf und vor
    dem naechsten Lesen.

    `client` nur fuer die Pruefung (pruefe_ki.py), sonst None.
    """
    _pruefen(system, nachricht, schema)

    anthropic = _paket()
    if anthropic is None:
        raise KiFehler(stand()["hinweis"])
    if client is None:
        schl = S.lesen()
        if not schl:
            raise KiFehler("Kein API-Schluessel hinterlegt. Oben in der Leiste "
                           "auf den Schluessel klicken und ihn eintragen.")
        client = anthropic.Anthropic(api_key=schl, max_retries=2, timeout=600)

    gelesen = []
    leser = None
    if projekt:
        import lesen as L

        def protokoll(e):
            gelesen.append(e)
            if ereignis:
                ereignis(e)
        leser = L.Leser(projekt, obergrenze=obergrenze, protokoll=protokoll, ausnehmen=ausnehmen)
        if halt is not None:
            leser.halt = halt                  # derselbe Stopp fuer Lesen und Aufruf

    verlauf = [{"role": "user", "content": nachricht}]
    summe = {"ein": 0, "aus": 0, "cache_gelesen": 0, "cache_geschrieben": 0}
    for _ in range(WERKZEUG_RUNDEN_MAX + 1):
        if halt is not None and halt.is_set():
            raise KiFehler("Angehalten.")
        fertig = _ein_aufruf(anthropic, client, system, verlauf, schema,
                             _werkzeuge_api() if leser else None, halt)
        n = fertig.usage
        summe["ein"] += getattr(n, "input_tokens", 0) or 0
        summe["aus"] += getattr(n, "output_tokens", 0) or 0
        summe["cache_gelesen"] += getattr(n, "cache_read_input_tokens", 0) or 0
        summe["cache_geschrieben"] += getattr(n, "cache_creation_input_tokens", 0) or 0
        if fertig.stop_reason != "tool_use" or leser is None:
            break
        # Das Modell will nachsehen: ausfuehren, Ergebnis zurueck, weiter.
        # Die Bloecke der Antwort gehen unveraendert zurueck - auch das
        # Denken, sonst verweigert die API die Fortsetzung.
        verlauf.append({"role": "assistant", "content": fertig.content})
        ergebnisse = []
        for b in fertig.content:
            if getattr(b, "type", "") != "tool_use":
                continue
            text = leser.ausfuehren(b.name, b.input)
            ergebnisse.append({"type": "tool_result", "tool_use_id": b.id, "content": text,
                               "is_error": text.startswith("Nicht gelesen")})
        if not ergebnisse:
            break
        verlauf.append({"role": "user", "content": ergebnisse})
    else:
        raise KiFehler("Das Modell wollte mehr als %d Mal nachschlagen - abgebrochen."
                       % WERKZEUG_RUNDEN_MAX)

    stop = fertig.stop_reason
    if stop == "refusal":
        art = getattr(getattr(fertig, "stop_details", None), "category", None)
        raise KiFehler("Das Modell hat abgelehnt" + (" (%s)." % art if art else "."))
    if stop == "max_tokens":
        raise KiFehler("Die Antwort wurde abgeschnitten - die Folie ist zu lang "
                       "fuer eine Antwort.")
    if stop == "tool_use":
        raise KiFehler("Das Modell wollte nachschlagen, durfte aber nicht.")

    text = next((b.text for b in fertig.content if getattr(b, "type", "") == "text"), "")
    try:
        antwort = json.loads(text)
    except ValueError:
        raise KiFehler("Die Antwort war kein gueltiges JSON.")

    return {
        "antwort": antwort,
        "nutzung": summe,
        "modell": getattr(fertig, "model", MODELL),
        "stop": stop,
        "anfrage_id": getattr(fertig, "_request_id", None),
        "gelesen": gelesen,
    }


def _ein_aufruf(anthropic, client, system, verlauf, schema, werkzeuge, halt=None):
    """Ein Aufruf der API, mit den Fehlern in Saetzen fuer die Oberflaeche.

    halt bricht auch einen laufenden Aufruf ab: Ein Waechter schliesst den
    Strom, sobald angehalten wird - ein denkendes Modell braucht sonst eine
    Minute, bis der Stopp wirkt."""
    k = dict(
        model=MODELL,
        max_tokens=MAX_TOKENS,
        # Die Anleitung aendert sich zwischen zwei Fragen nicht - sie
        # darf im Cache liegen. Was sich aendert, steht in der Nachricht.
        system=[{"type": "text", "text": system,
                 "cache_control": {"type": "ephemeral"}}],
        messages=verlauf,
        thinking={"type": "adaptive"},
        output_config={
            "effort": AUFWAND,
            "format": {"type": "json_schema", "schema": schema},
        },
        betas=[AUSWEICHEN_BETA],
        fallbacks="default",
    )
    if werkzeuge:
        k["tools"] = werkzeuge
    try:
        with client.beta.messages.stream(**k) as strom:
            fertig_ = threading.Event()
            if halt is not None:
                def waechter():
                    while not fertig_.is_set():
                        if halt.wait(0.2):
                            try:
                                strom.close()
                            except Exception:          # noqa: BLE001
                                pass
                            return
                threading.Thread(target=waechter, daemon=True).start()
            try:
                return strom.get_final_message()
            finally:
                fertig_.set()
    except Exception as e:
        if halt is not None and halt.is_set():
            raise KiFehler("Angehalten.")
        _uebersetzen(anthropic, e)


def _uebersetzen(anthropic, e):
    """Ein Fehler der API als Satz fuer die Oberflaeche - nie mit Schluessel."""
    try:
        raise e
    except anthropic.AuthenticationError:
        raise KiFehler("Der Schluessel wurde abgelehnt. Ist er noch gueltig?")
    except anthropic.PermissionDeniedError:
        raise KiFehler("Der Schluessel darf dieses Modell nicht benutzen.")
    except anthropic.NotFoundError:
        raise KiFehler("Modell %s nicht gefunden." % MODELL)
    except anthropic.RateLimitError:
        raise KiFehler("Zu viele Anfragen gerade - kurz warten und noch einmal.")
    except anthropic.BadRequestError as e:
        # Der haeufigste Fall bei Leuten mit einem claude.ai-Abo: Das Abo
        # deckt die API nicht ab, das API-Konto hat kein Guthaben.
        if "credit balance" in str(getattr(e, "message", "")).lower():
            raise KiFehler("Das API-Konto zu diesem Schluessel hat kein Guthaben. "
                           "Aufladen in der Anthropic-Console unter Plans & Billing - "
                           "ein claude.ai-Abo deckt API-Aufrufe nicht ab.")
        # Die Meldung der API nennt, was an der Anfrage nicht passt; den
        # Schluessel enthaelt sie nicht. Gekuerzt, falls sie lang wird.
        raise KiFehler("Die API lehnt die Anfrage ab: " +
                       _ohne_schluessel(getattr(e, "message", ""))[:300])
    except anthropic.APIStatusError as e:
        if getattr(e, "status_code", 0) >= 500:
            raise KiFehler("Der Dienst ist gerade gestoert (%s). Spaeter noch einmal."
                           % e.status_code)
        raise KiFehler("Die API meldet Fehler %s." % getattr(e, "status_code", "?"))
    except anthropic.APIConnectionError:
        raise KiFehler("Keine Verbindung zur API. Ist der Rechner online?")
