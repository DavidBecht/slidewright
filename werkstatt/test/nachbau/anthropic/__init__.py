"""Nachgebautes `anthropic` - NUR fuer werkstatt/test/pruefe_ki_oberflaeche.py.

Liegt mit Absicht nicht auf dem normalen Suchpfad: Der Prueflauf setzt
PYTHONPATH fuer den Dienst, den er startet, auf diesen Ordner. So laeuft
die ganze KI-Schleife durch die Oberflaeche - ohne Netz, ohne Schluessel,
ohne Kosten.

Die Antwort steht in der Datei aus SW_NACHBAU_ANTWORT (JSON-Text), die
Anfrage wird nach SW_NACHBAU_MITSCHRIFT geschrieben.

Nachschlagen: Steht in SW_NACHBAU_LESEN eine Datei mit einer JSON-Liste
von Aufrufen ([{name, eingabe, pause?}]), will das Modell vor der Antwort
jeden davon - einen je Aufruf der API, mit `pause` Sekunden davor.

Ganzer Vortrag (6b): Steht in SW_NACHBAU_BAU eine Datei
{gliederung: {...}, folien: {"1": {...}, ...}}, antwortet das Modell auf
eine Anfrage nach Gliederung mit `gliederung` und auf "Zu bauen ist
Folie N" mit `folien[N]` - erkannt am Schema der Anfrage. Ein zweiter
Versuch (die Anfrage hat einen Block <bisher-...>) bekommt `folien["N+"]`,
falls es den gibt.

Fehler (28. November 2026): Hat folien[N] ein Feld `wirft` ("ueberlastet",
"guthaben", "verbindung"), wirft der Aufruf die passende Ausnahme des SDK
- mit `einmal: true` nur beim ersten Mal, danach kommt die Antwort.
"""
import re
import json
import os
import time
import types

__version__ = "nachbau"


class APIError(Exception):
    def __init__(self, message="", status_code=0):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class APIConnectionError(APIError):
    pass


class APIStatusError(APIError):
    pass


class AuthenticationError(APIStatusError):
    pass


class PermissionDeniedError(APIStatusError):
    pass


class NotFoundError(APIStatusError):
    pass


class RateLimitError(APIStatusError):
    pass


class BadRequestError(APIStatusError):
    pass


class _Strom:
    def __init__(self, k):
        self.k = k
        self.zu = False

    def close(self):
        """Wie das echte SDK: der laufende Strom bricht ab."""
        self.zu = True

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get_final_message(self):
        schema_roh = json.dumps((self.k.get("output_config") or {}).get("format") or {})
        if '"urteil"' in schema_roh:
            # Die Pruefung eines Arbeitsblatts (1. Dezember 2026): eigene
            # Mitschrift, eigene Antwort - sonst ueberschriebe sie die Anfrage,
            # die eine Pruefung gerade nachsehen will
            with open(os.environ["SW_NACHBAU_MITSCHRIFT"] + ".pruefung", "w", encoding="utf-8") as f:
                json.dump({"system": self.k.get("system"), "messages": [m for m in self.k["messages"] if isinstance(m.get("content"), str)]}, f, ensure_ascii=False, default=str)
            antwort = os.environ["SW_NACHBAU_ANTWORT"] + ".pruefung"
            text = open(antwort, encoding="utf-8").read() if os.path.isfile(antwort) else \
                json.dumps({"urteil": "gut", "hinweise": []})
            return types.SimpleNamespace(
                content=[types.SimpleNamespace(type="text", text=text)],
                stop_reason="end_turn", stop_details=None, model="nachbau", _request_id="req_p",
                usage=types.SimpleNamespace(input_tokens=300, output_tokens=40,
                                            cache_read_input_tokens=0, cache_creation_input_tokens=0))
        # Kam ein Bild zurueck (Werkzeug ausprobieren)? Fuer die Pruefung mitschreiben
        for m in self.k["messages"]:
            if isinstance(m.get("content"), list):
                for b in m["content"]:
                    inhalt = b.get("content") if isinstance(b, dict) else None
                    if isinstance(inhalt, list) and any(isinstance(x, dict) and x.get("type") == "image" for x in inhalt):
                        bild = [x for x in inhalt if x.get("type") == "image"][0]["source"]
                        with open(os.environ["SW_NACHBAU_MITSCHRIFT"] + ".bild", "w", encoding="utf-8") as f:
                            json.dump({"text": inhalt[0].get("text"), "media_type": bild.get("media_type"),
                                       "laenge": len(bild.get("data") or "")}, f)
        plan = []
        datei = os.environ.get("SW_NACHBAU_LESEN")
        if datei and os.path.isfile(datei) and self.k.get("tools"):
            with open(datei, encoding="utf-8") as f:
                plan = json.load(f)
        schon = sum(1 for m in self.k["messages"] if m["role"] == "assistant")
        if schon < len(plan):
            schritt = plan[schon]
            ende = time.time() + float(schritt.get("pause", 0))
            while time.time() < ende:
                if self.zu:
                    raise APIConnectionError("Strom geschlossen")
                time.sleep(0.05)
            return types.SimpleNamespace(
                content=[types.SimpleNamespace(type="tool_use", id="toolu_%d" % schon,
                                               name=schritt["name"], input=schritt["eingabe"])],
                stop_reason="tool_use", stop_details=None, model="nachbau", _request_id="req_n",
                usage=types.SimpleNamespace(input_tokens=500, output_tokens=20,
                                            cache_read_input_tokens=0, cache_creation_input_tokens=0))
        k = dict(self.k)
        k["messages"] = [m if isinstance(m["content"], str) else
                         {"role": m["role"], "content": "[%d Bloecke]" % len(m["content"])}
                         for m in self.k["messages"]]
        k["tools"] = [t["name"] for t in self.k.get("tools") or []]
        with open(os.environ["SW_NACHBAU_MITSCHRIFT"], "w", encoding="utf-8") as f:
            json.dump(k, f, ensure_ascii=False)
        text = None
        bau = os.environ.get("SW_NACHBAU_BAU")
        schema = json.dumps((self.k.get("output_config") or {}).get("format") or {})
        if bau and os.path.isfile(bau):
            with open(bau, encoding="utf-8") as f:
                plan = json.load(f)
            letzte = self.k["messages"][0]["content"]
            letzte = letzte if isinstance(letzte, str) else ""
            if '"kernaussage"' in schema:
                text = json.dumps(plan["gliederung"], ensure_ascii=False)
            elif '"quellen"' in schema:
                m = re.search(r"Zu bauen ist Folie (\d+)", letzte)
                nr = m.group(1) if m else ""
                if "<bisher-" in letzte and nr + "+" in plan["folien"]:
                    nr += "+"
                # Eine Folie braucht Zeit (zum Pruefen, dass mehrere zugleich laufen)
                time.sleep(float(plan.get("warte", 0)))
                # Was der Auftrag zu den Quellen sagt, wird mitgeschrieben
                with open(os.environ["SW_NACHBAU_MITSCHRIFT"] + "." + (nr or "x"), "w", encoding="utf-8") as f:
                    f.write(letzte)
                eintrag = dict(plan["folien"].get(nr, {"antwort": "?", "folie": "", "quellen": []}))
                wirft = eintrag.pop("wirft", None)
                einmal = eintrag.pop("einmal", False)
                if wirft:
                    marke = os.environ["SW_NACHBAU_MITSCHRIFT"] + ".geworfen." + nr
                    if not (einmal and os.path.exists(marke)):
                        open(marke, "w").close()
                        if wirft == "ueberlastet":
                            raise APIStatusError("Overloaded", 529)
                        if wirft == "guthaben":
                            raise BadRequestError("Your credit balance is too low to access the API.", 400)
                        raise APIConnectionError("Verbindung weg")
                text = json.dumps(eintrag, ensure_ascii=False)
        if text is None:
            with open(os.environ["SW_NACHBAU_ANTWORT"], encoding="utf-8") as f:
                text = f.read()
        return types.SimpleNamespace(
            content=[types.SimpleNamespace(type="text", text=text)],
            stop_reason="end_turn", stop_details=None, model="nachbau",
            _request_id="req_nachbau",
            usage=types.SimpleNamespace(input_tokens=1000, output_tokens=100,
                                        cache_read_input_tokens=0,
                                        cache_creation_input_tokens=0))


class _Nachrichten:
    def stream(self, **k):
        return _Strom(k)


class Anthropic:
    def __init__(self, **k):
        self.beta = types.SimpleNamespace(messages=_Nachrichten())
