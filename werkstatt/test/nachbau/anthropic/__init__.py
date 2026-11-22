"""Nachgebautes `anthropic` - NUR fuer werkstatt/test/pruefe_ki_oberflaeche.py.

Liegt mit Absicht nicht auf dem normalen Suchpfad: Der Prueflauf setzt
PYTHONPATH fuer den Dienst, den er startet, auf diesen Ordner. So laeuft
die ganze KI-Schleife durch die Oberflaeche - ohne Netz, ohne Schluessel,
ohne Kosten.

Die Antwort steht in der Datei aus SW_NACHBAU_ANTWORT (JSON-Text), die
Anfrage wird nach SW_NACHBAU_MITSCHRIFT geschrieben.
"""
import json
import os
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

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get_final_message(self):
        with open(os.environ["SW_NACHBAU_MITSCHRIFT"], "w", encoding="utf-8") as f:
            json.dump(self.k, f, ensure_ascii=False)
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
