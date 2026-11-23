"""pruefe_ki.py -- Prueft ki.py ohne Netz und ohne Paket.

    python host/lokal/pruefe_ki.py

Ein nachgebautes `anthropic`-Modul ersetzt das echte: Es merkt sich, womit
es gerufen wurde, und antwortet, wie der Test es will. So laesst sich
pruefen, was hinausginge und was mit jeder Antwortform passiert - ohne
einen Cent und ohne Schluessel. Rueckgabewert 0, wenn alles besteht.
"""

import os
import sys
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

    class APIStatusError(APIError):
        pass

    for name in ("AuthenticationError", "PermissionDeniedError", "NotFoundError",
                 "RateLimitError", "BadRequestError"):
        setattr(m, name, type(name, (APIStatusError,), {}))
    m.APIError, m.APIConnectionError, m.APIStatusError = (
        APIError, APIConnectionError, APIStatusError)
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
            ("Dienst gestoert", A.APIStatusError(geheim, 529), "gestoert"),
            ("keine Verbindung", A.APIConnectionError(geheim), "Verbindung")):
        satz = fehlt(ausnahme) or ""
        pruefe(name + ": eigener Satz", muss in satz, True)
        pruefe(name + ": Schluessel nicht im Satz", geheim[:12] in satz, False)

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
