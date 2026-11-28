"""pruefe_ki.py -- Prueft ki.py ohne Netz und ohne Paket.

    python host/lokal/pruefe_ki.py

Ein nachgebautes `anthropic`-Modul ersetzt das echte: Es merkt sich, womit
es gerufen wurde, und antwortet, wie der Test es will. So laesst sich
pruefen, was hinausginge und was mit jeder Antwortform passiert - ohne
einen Cent und ohne Schluessel. Rueckgabewert 0, wenn alles besteht.
"""

import os
import sys
import threading
import types

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)

fehler = 0


def pruefe(name, ist, soll):
    global fehler
    if ist == soll:
        print("OK   %-52s %s" % (name, ist))
    else:
        fehler += 1
        print("FEHL %-52s %s statt %s" % (name, ist, soll))


# ------------------------------------------------------- nachgebautes SDK

def nachbau():
    m = types.ModuleType("anthropic")
    m.__version__ = "nachbau"

    class APIError(Exception):
        def __init__(self, message="", status_code=0):
            super().__init__(message)
            self.message = message
            self.status_code = status_code

    class APIConnectionError(APIError):
        pass

    class APITimeoutError(APIConnectionError):
        pass

    class APIStatusError(APIError):
        pass

    for name in ("AuthenticationError", "PermissionDeniedError", "NotFoundError",
                 "RateLimitError", "BadRequestError"):
        setattr(m, name, type(name, (APIStatusError,), {}))
    m.APIError, m.APIConnectionError, m.APIStatusError = (
        APIError, APIConnectionError, APIStatusError)
    m.APITimeoutError = APITimeoutError
    m.Anthropic = lambda **k: None
    return m


class Block:
    def __init__(self, typ, text=""):
        self.type, self.text = typ, text


class Nachricht:
    def __init__(self, text, stop="end_turn", kategorie=None):
        self.content = [Block("thinking"), Block("text", text)]
        self.stop_reason = stop
        self.stop_details = types.SimpleNamespace(category=kategorie) if kategorie else None
        self.model = "claude-opus-5-5"
        self.usage = types.SimpleNamespace(input_tokens=1200, output_tokens=300,
                                           cache_read_input_tokens=1000,
                                           cache_creation_input_tokens=0)
        self._request_id = "req_pruefe"


class Strom:
    def __init__(self, antwort):
        self.antwort = antwort

    def __enter__(self):
        if isinstance(self.antwort, Exception):
            raise self.antwort
        return self

    def __exit__(self, *a):
        return False

    def get_final_message(self):
        return self.antwort


class Werkzeugruf:
    def __init__(self, nr, name, eingabe):
        self.type, self.id, self.name, self.input = "tool_use", "toolu_%d" % nr, name, eingabe


class Nachschlagen:
    """Eine Antwort, in der das Modell nachschlagen will."""
    def __init__(self, *rufe):
        self.content = [Block("thinking")] + [Werkzeugruf(i, n, e) for i, (n, e) in enumerate(rufe)]
        self.stop_reason = "tool_use"
        self.stop_details = None
        self.model = "claude-opus-5-5"
        self.usage = types.SimpleNamespace(input_tokens=100, output_tokens=20,
                                           cache_read_input_tokens=50, cache_creation_input_tokens=0)
        self._request_id = "req_n"


class Folge:
    """Mehrere Aufrufe nacheinander: jeder bekommt die naechste Antwort,
    und jeder Aufruf wird mitgeschrieben (als Kopie - der Verlauf waechst)."""
    def __init__(self, *antworten, halt_nach=None):
        self.antworten = list(antworten)
        self.aufrufe = []
        self.halt_nach = halt_nach
        aussen = self

        class Messages:
            def stream(self, **k):
                import copy
                aussen.aufrufe.append(copy.copy(k) | {"messages": list(k["messages"])})
                if aussen.halt_nach and len(aussen.aufrufe) == aussen.halt_nach[0]:
                    aussen.halt_nach[1].set()
                return Strom(aussen.antworten.pop(0) if len(aussen.antworten) > 1 else aussen.antworten[0])

        self.beta = types.SimpleNamespace(messages=Messages())


class Client:
    def __init__(self, antwort):
        self.gerufen = None
        aussen = self

        class Messages:
            def stream(self, **k):
                aussen.gerufen = k
                return Strom(antwort)

        self.beta = types.SimpleNamespace(messages=Messages())


def main():
    sys.modules["anthropic"] = nachbau()
    import ki as K
    import anthropic as A

    SCHEMA = {"type": "object", "properties": {"antwort": {"type": "string"}},
              "required": ["antwort"], "additionalProperties": False}

    print("== Eingabe")
    for name, args in (("system kein Text", (1, "n", SCHEMA)),
                       ("Schema kein Objekt", ("s", "n", {"type": "array"})),
                       ("leere Nachricht", ("s", "   ", SCHEMA)),
                       ("zu lang", ("s", "x" * (K.MAX_ZEICHEN + 1), SCHEMA))):
        try:
            K.anfragen(*args, client=Client(Nachricht("{}")))
            pruefe(name + " wird abgelehnt", False, True)
        except K.AnfrageFehler:
            pruefe(name + " wird abgelehnt", True, True)

    print("")
    print("== Was hinausgeht")
    c = Client(Nachricht('{"antwort": "gut"}'))
    e = K.anfragen("Anleitung", "Folie 2", SCHEMA, client=c)
    k = c.gerufen
    pruefe("Modell", k["model"], "claude-opus-5-5")
    pruefe("adaptives Denken", k["thinking"], {"type": "adaptive"})
    pruefe("Antwort nach Schema",
           k["output_config"]["format"], {"type": "json_schema", "schema": SCHEMA})
    pruefe("Aufwand gesetzt", k["output_config"]["effort"], "high")
    pruefe("Ausweichen bei Ablehnung", (k["fallbacks"], k["betas"]),
           ("default", ["server-side-fallback-2026-07-01"]))
    pruefe("Anleitung im Cache", k["system"][0]["cache_control"], {"type": "ephemeral"})
    pruefe("kein erzwungener Werkzeugaufruf", "tool_choice" in k, False)
    pruefe("Nachricht als einzige Benutzerrolle",
           k["messages"], [{"role": "user", "content": "Folie 2"}])

    print("")
    print("== Was zurueckkommt")
    pruefe("Antwort gelesen", e["antwort"], {"antwort": "gut"})
    pruefe("Nutzung gezaehlt", (e["nutzung"]["ein"], e["nutzung"]["aus"],
                                e["nutzung"]["cache_gelesen"]), (1200, 300, 1000))
    pruefe("Anfrage-Kennung dabei", e["anfrage_id"], "req_pruefe")

    def fehlt(antwort):
        try:
            K.anfragen("s", "n", SCHEMA, client=Client(antwort))
            return None
        except K.KiFehler as f:
            return str(f)

    pruefe("Ablehnung wird ein Satz mit Kategorie",
           "(cyber)" in (fehlt(Nachricht("", "refusal", "cyber")) or ""), True)
    pruefe("abgeschnittene Antwort wird erkannt",
           "abgeschnitten" in (fehlt(Nachricht('{"antw', "max_tokens")) or ""), True)
    pruefe("kaputtes JSON wird erkannt",
           "JSON" in (fehlt(Nachricht("kein json")) or ""), True)

    print("")
    print("== Fehler unterwegs")
    geheim = "sk-ant-GEHEIM-" + "z" * 30
    for name, ausnahme, muss in (
            ("abgelehnter Schluessel", A.AuthenticationError(geheim, 401), "abgelehnt"),
            ("zu viele Anfragen", A.RateLimitError(geheim, 429), "warten"),
            ("Dienst ueberlastet", A.APIStatusError(geheim, 529), "ueberlastet"),
            ("keine Verbindung", A.APIConnectionError(geheim), "Verbindung")):
        satz = fehlt(ausnahme) or ""
        pruefe(name + ": eigener Satz", muss in satz, True)
        pruefe(name + ": Schluessel nicht im Satz", geheim[:12] in satz, False)

    # Jede Art, damit die Oberflaeche weiss, was zu tun ist (Nutzer, 28.11.:
    # Re-Login, Limits, Verbindungsabbrueche)
    def art(ausnahme):
        try:
            K.anfragen("s", "n", SCHEMA, client=Client(ausnahme))
            return None
        except K.KiFehler as f:
            return f.art, str(f)

    def mit(ausnahme, **felder):
        for k, v in felder.items():
            setattr(ausnahme, k, v)
        return ausnahme

    class Kopf:
        def __init__(self, werte):
            self.headers = werte

    for name, ausnahme, soll, muss in (
            ("abgelehnter Schluessel", A.AuthenticationError(geheim, 401), "schluessel", "abgelehnt"),
            ("Modell verboten", A.PermissionDeniedError(geheim, 403), "schluessel", "darf"),
            ("kein Guthaben", A.BadRequestError("Your credit balance is too low", 400), "guthaben", "Guthaben"),
            ("429", A.RateLimitError(geheim, 429), "drossel", "warten"),
            ("429 mit retry-after", mit(A.RateLimitError(geheim, 429), response=Kopf({"retry-after": "37"})),
             "drossel", "etwa 37 s"),
            ("529 ueberlastet", A.APIStatusError(geheim, 529), "ueberlastet", "ueberlastet"),
            ("500", A.APIStatusError(geheim, 500), "ueberlastet", "gestoert (500)"),
            ("Fehler im Strom: overloaded (Status 200)",
             mit(A.APIStatusError(geheim, 200), body={"type": "error", "error": {"type": "overloaded_error"}}),
             "ueberlastet", "ueberlastet"),
            ("Fehler im Strom: unbekannte Art",
             mit(A.APIStatusError(geheim, 200), body={"type": "error", "error": {"type": "seltsam_error"}}),
             "verbindung", "seltsam_error"),
            ("Fehler im Strom ohne Status", A.APIError(geheim), "verbindung", "brach"),
            ("413", A.APIStatusError(geheim, 413), None, "zu gross"),
            ("Zeitueberschreitung", A.APITimeoutError(geheim), "verbindung", "rechtzeitig"),
            ("keine Verbindung", A.APIConnectionError(geheim), "verbindung", "online"),
            ("Socket riss ab", ConnectionResetError(geheim), "verbindung", "ConnectionResetError"),
            ("httpx mitten im Strom", type("RemoteProtocolError", (Exception,), {"__module__": "httpx"})(geheim),
             "verbindung", "RemoteProtocolError")):
        r = art(ausnahme) or (None, "")
        pruefe(name + ": Art " + str(soll), r[0], soll)
        pruefe(name + ": Satz nennt „" + muss + "“", muss in r[1], True)
        pruefe(name + ": Schluessel nicht im Satz", geheim[:12] in r[1], False)
    r = art(Nachricht('{"a', "model_context_window_exceeded")) or (None, "")
    pruefe("Kontextfenster voll: eigener Satz statt „kein JSON“", "Kontextfenster" in r[1], True)

    # Kein Guthaben: ein eigener Satz, der sagt, was zu tun ist
    satz = fehlt(A.BadRequestError("Your credit balance is too low to access the Anthropic API.", 400)) or ""
    pruefe("kein Guthaben: sagt, wo man auflaedt", "Plans & Billing" in satz and "Abo" in satz, True)

    # Die Meldung einer 400 geht mit - aber gekuerzt und ohne Schluessel
    satz = fehlt(A.BadRequestError("schema ungueltig bei " + geheim + " " + "x" * 500, 400)) or ""
    pruefe("400: Grund der API steht im Satz", "schema ungueltig" in satz, True)
    pruefe("400: Schluessel geschwaerzt", geheim[8:20] in satz, False)
    pruefe("400: gekuerzt", len(satz) < 400, True)

    # Was keine bekannte Ausnahme ist, laeuft weiter zum Dienst - der nennt
    # nur den Typ (werkstatt.py, _ki)
    try:
        K.anfragen("s", "n", SCHEMA, client=Client(RuntimeError(geheim)))
        pruefe("unbekannte Ausnahme laeuft weiter", False, True)
    except RuntimeError:
        pruefe("unbekannte Ausnahme laeuft weiter", True, True)
    except K.KiFehler:
        pruefe("unbekannte Ausnahme laeuft weiter", False, True)

    print("")
    print("== Ausprobieren: das Modell sieht seine Folie (28. November 2026)")
    gerufen = []

    def probieren(e):
        gerufen.append(e)
        return "Probelauf: passt.", "QUJD"

    c = Folge(Nachschlagen(("ausprobieren", {"folie": "{ titel: 'x' }"})),
              Nachricht('{"antwort": "ok", "folie": "{}"}'))
    e = K.anfragen("S", "n", SCHEMA, client=c, probieren=probieren)
    pruefe("ohne Projekt, mit probieren: nur das Werkzeug ausprobieren",
           [w["name"] for w in c.aufrufe[0]["tools"]], ["ausprobieren"])
    pruefe("das Werkzeug bekommt den Entwurf", gerufen, [{"folie": "{ titel: 'x' }"}])
    erg = c.aufrufe[1]["messages"][-1]["content"][0]
    pruefe("zurueck gehen Befund und Bild", [b["type"] for b in erg["content"]], ["text", "image"])
    pruefe("... das Bild als PNG", erg["content"][1]["source"],
           {"type": "base64", "media_type": "image/png", "data": "QUJD"})
    pruefe("... und es ist kein Fehler", erg["is_error"], False)
    pruefe("die Antwort kommt danach an", e["antwort"]["antwort"], "ok")
    c = Folge(Nachschlagen(("ausprobieren", {"folie": "{}"})), Nachricht('{"antwort": "ok", "folie": "{}"}'))
    K.anfragen("S", "n", SCHEMA, client=c, probieren=lambda e: ("Nicht ausprobiert: zu oft.", None))
    erg = c.aufrufe[1]["messages"][-1]["content"][0]
    pruefe("ohne Bild: nur Text, als Fehler markiert", ([b["type"] for b in erg["content"]], erg["is_error"]),
           (["text"], True))
    c = Folge(Nachschlagen(("ausprobieren", {"folie": "{}", "weitere": [{"nr": 3, "folie": "{}"}]})),
              Nachricht('{"antwort": "ok", "folie": "{}"}'))
    K.anfragen("S", "n", SCHEMA, client=c, probieren=lambda e: ("Folie 2: passt\nFolie 3: passt", ["QUJD", "REVG"]))
    erg = c.aufrufe[1]["messages"][-1]["content"][0]
    pruefe("weitere Folien: ein Bild je Folie (28.11.)",
           [(b["type"], b.get("source", {}).get("data")) for b in erg["content"]],
           [("text", None), ("image", "QUJD"), ("image", "REVG")])
    c = Folge(Nachricht('{"antwort": "ok", "folie": "{}"}'))
    K.anfragen("S", "n", SCHEMA, client=c)
    pruefe("ohne probieren und ohne Projekt: kein einziges Werkzeug", "tools" in c.aufrufe[0], False)
    import threading as faden              # main() importiert threading weiter unten selbst
    halt = faden.Event()
    halt.set()

    def nie(e):
        raise AssertionError("darf nicht laufen")
    try:
        K.anfragen("S", "n", SCHEMA, client=Folge(Nachschlagen(("ausprobieren", {"folie": "{}"}))),
                   probieren=nie, halt=halt)
        pruefe("angehalten: nicht ausprobiert", False, True)
    except K.KiFehler as f:
        pruefe("angehalten: nicht ausprobiert", f.art, "angehalten")

    print("")
    print("== Nachschlagen im Projekt (Werkzeugschleife)")
    import tempfile
    import shutil
    import threading
    projekt = tempfile.mkdtemp(prefix="slidewright-ki-lesen-")
    os.makedirs(os.path.join(projekt, "skript"))
    open(os.path.join(projekt, "skript", "a.md"), "w", encoding="utf-8").write("Sieben Stufen.\n")
    open(os.path.join(projekt, ".env"), "w").write("GEHEIM-ENV")
    try:
        live = []
        c = Folge(Nachschlagen(("liste", {"pfad": ""})),
                  Nachschlagen(("lesen", {"pfad": "skript/a.md"}), ("lesen", {"pfad": ".env"})),
                  Nachricht('{"antwort": "sieben"}'))
        e = K.anfragen("S", "Wie viele Stufen?", SCHEMA, client=c, projekt=projekt, ereignis=live.append)
        pruefe("drei Aufrufe: zweimal nachschlagen, dann die Antwort", len(c.aufrufe), 3)
        pruefe("die Antwort", e["antwort"], {"antwort": "sieben"})
        pruefe("jeder Aufruf bietet die drei Lesewerkzeuge an",
               [[t["name"] for t in a["tools"]] for a in c.aufrufe], [["liste", "lesen", "suchen"]] * 3)
        pruefe("... und verlangt weiter die Antwort nach Schema",
               all(a["output_config"]["format"]["type"] == "json_schema" for a in c.aufrufe), True)
        zweiter = c.aufrufe[1]["messages"]
        pruefe("der zweite Aufruf: Frage, Antwort des Modells, Ergebnis",
               [m["role"] for m in zweiter], ["user", "assistant", "user"])
        pruefe("die Bloecke des Modells gehen unveraendert zurueck (auch das Denken)",
               zweiter[1]["content"][0].type, "thinking")
        erg = c.aufrufe[2]["messages"][-1]["content"]
        pruefe("zwei Ergebnisse, zu den richtigen Aufrufen",
               [x["tool_use_id"] for x in erg], ["toolu_0", "toolu_1"])
        pruefe("das Gelesene", "Sieben Stufen" in erg[0]["content"] and erg[0]["is_error"] is False, True)
        pruefe("das Gesperrte als Fehler, ohne Inhalt",
               erg[1]["is_error"] is True and "GEHEIM" not in erg[1]["content"], True)
        pruefe("jedes Lesen live und in der Rueckgabe",
               ([x["art"] for x in live], [x["art"] for x in e["gelesen"]]),
               (["liste", "lesen", "abgelehnt"], ["liste", "lesen", "abgelehnt"]))
        pruefe("die Nutzung ist die Summe aller Aufrufe",
               (e["nutzung"]["ein"], e["nutzung"]["aus"]), (100 + 100 + 1200, 20 + 20 + 300))
        pruefe("ohne Projekt: keine Werkzeuge angeboten",
               "tools" in (lambda c2: (K.anfragen("S", "n", SCHEMA, client=c2), c2.aufrufe[0])[1])(
                   Folge(Nachricht('{"antwort": "x"}'))), False)
        try:
            K.anfragen("S", "n", SCHEMA, client=Folge(Nachschlagen(("liste", {"pfad": ""}))))
            pruefe("ohne Projekt nachschlagen wollen: Fehler", False, True)
        except K.KiFehler as f:
            pruefe("ohne Projekt nachschlagen wollen: Fehler", "durfte aber nicht" in str(f), True)
        try:
            K.anfragen("S", "n", SCHEMA, client=Folge(Nachschlagen(("liste", {"pfad": ""}))), projekt=projekt)
            pruefe("endlos nachschlagen: nach %d abgebrochen" % K.WERKZEUG_RUNDEN_MAX, False, True)
        except K.KiFehler as f:
            pruefe("endlos nachschlagen: nach %d abgebrochen" % K.WERKZEUG_RUNDEN_MAX, "mehr als" in str(f), True)
        halt = threading.Event()
        c = Folge(Nachschlagen(("liste", {"pfad": ""})), Nachricht('{"antwort": "x"}'), halt_nach=(1, halt))
        try:
            K.anfragen("S", "n", SCHEMA, client=c, projekt=projekt, halt=halt)
            pruefe("Stopp: kein weiterer Aufruf", False, True)
        except K.KiFehler as f:
            pruefe("Stopp: kein weiterer Aufruf", ("Angehalten" in str(f), len(c.aufrufe)), (True, 1))
        # Ein laufender Aufruf wird abgebrochen, nicht abgewartet
        class Langsam:
            def __init__(self):
                self.zu = False

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def close(self):
                self.zu = True

            def get_final_message(self):
                import time as t
                ende = t.time() + 20
                while t.time() < ende:
                    if self.zu:
                        raise A.APIConnectionError("geschlossen")
                    t.sleep(0.05)
                return Nachricht('{"antwort": "zu spaet"}')
        langsam = types.SimpleNamespace(beta=types.SimpleNamespace(
            messages=types.SimpleNamespace(stream=lambda **k: Langsam())))
        halt = threading.Event()
        threading.Timer(0.5, halt.set).start()
        import time as zeit
        t0 = zeit.time()
        try:
            K.anfragen("S", "n", SCHEMA, client=langsam, projekt=projekt, halt=halt)
            pruefe("Stopp mitten im Aufruf: abgebrochen", False, True)
        except K.KiFehler as f:
            pruefe("Stopp mitten im Aufruf: abgebrochen, nicht abgewartet",
                   ("Angehalten" in str(f), zeit.time() - t0 < 5), (True, True))
        knapp = Folge(Nachschlagen(("lesen", {"pfad": "skript/a.md"})), Nachricht('{"antwort": "x"}'))
        e = K.anfragen("S", "n", SCHEMA, client=knapp, projekt=projekt, obergrenze=3)
        pruefe("die Obergrenze gilt auch hier",
               [x["art"] for x in e["gelesen"]], ["abgelehnt"])
    finally:
        shutil.rmtree(projekt, ignore_errors=True)

    print("")
    print("== Ohne Paket")
    sys.modules["anthropic"] = None            # import schlaegt fehl
    s = K.stand()
    pruefe("Stand sagt: Paket fehlt", s["paket"], False)
    pruefe("und was zu tun ist", "pip install anthropic" in (s["hinweis"] or ""), True)
    try:
        K.anfragen("s", "n", SCHEMA)
        pruefe("Anfrage ohne Paket wird ein Satz", False, True)
    except K.KiFehler as f:
        pruefe("Anfrage ohne Paket wird ein Satz", "pip install" in str(f), True)

    print("")
    print("ERGEBNIS: " + ("alle Pruefungen bestanden" if not fehler
                          else "%d fehlgeschlagen" % fehler))
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
