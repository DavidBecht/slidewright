"""ed25519.py -- Ed25519 (RFC 8032) in reinem Python, ohne fremde Bibliothek.

Fuer die Signatur der Releases (Update, Schritt 3, 2. Dezember 2026): Die
Werkstatt prueft damit, dass ein geladenes Zip vom Projektverantwortlichen
freigegeben ist; werkzeug/signieren.py signiert damit offline.

Langsam (einige Millisekunden je Pruefung), aber nur ein paar hundert Bytes
werden signiert: die Zeile mit Name, Fassung und SHA-256 des Zips - nie das
Zip selbst. Nach der Referenz in RFC 8032, Abschnitt 6; die Testvektoren aus
Abschnitt 7.1 stehen in pruefe_update.py. Nicht zeitkonstant - fuer das
Signieren auf dem eigenen Rechner und das Pruefen oeffentlicher Daten genuegt das.
"""

import hashlib
import os

p = 2 ** 255 - 19
q = 2 ** 252 + 27742317777372353535851937790883648493
d = -121665 * pow(121666, p - 2, p) % p
_I = pow(2, (p - 1) // 4, p)


def _sha512(*teile):
    return hashlib.sha512(b"".join(teile)).digest()


def _addieren(P, Q):
    A = (P[1] - P[0]) * (Q[1] - Q[0]) % p
    B = (P[1] + P[0]) * (Q[1] + Q[0]) % p
    C = 2 * P[3] * Q[3] * d % p
    D = 2 * P[2] * Q[2] % p
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % p, G * H % p, F * G % p, E * H % p)


def _mal(s, P):
    Q = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            Q = _addieren(Q, P)
        P = _addieren(P, P)
        s >>= 1
    return Q


def _gleich(P, Q):
    return (P[0] * Q[2] - Q[0] * P[2]) % p == 0 and (P[1] * Q[2] - Q[1] * P[2]) % p == 0


def _x_aus(y, vorzeichen):
    if y >= p:
        return None
    x2 = (y * y - 1) * pow(d * y * y + 1, p - 2, p) % p
    if x2 == 0:
        return None if vorzeichen else 0
    x = pow(x2, (p + 3) // 8, p)
    if (x * x - x2) % p != 0:
        x = x * _I % p
    if (x * x - x2) % p != 0:
        return None
    if (x & 1) != vorzeichen:
        x = p - x
    return x


_gy = 4 * pow(5, p - 2, p) % p
_gx = _x_aus(_gy, 0)
G = (_gx, _gy, 1, _gx * _gy % p)


def _packen(P):
    zi = pow(P[2], p - 2, p)
    x, y = P[0] * zi % p, P[1] * zi % p
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _entpacken(s):
    if len(s) != 32:
        return None
    y = int.from_bytes(s, "little")
    vorzeichen = y >> 255
    y &= (1 << 255) - 1
    x = _x_aus(y, vorzeichen)
    if x is None:
        return None
    return (x, y, 1, x * y % p)


def _geheim_teile(geheim):
    if len(geheim) != 32:
        raise ValueError("Ein Ed25519-Schluessel hat 32 Bytes.")
    h = _sha512(geheim)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def oeffentlich(geheim):
    a, _ = _geheim_teile(geheim)
    return _packen(_mal(a, G))


def signieren(geheim, nachricht):
    a, praefix = _geheim_teile(geheim)
    A = _packen(_mal(a, G))
    r = int.from_bytes(_sha512(praefix, nachricht), "little") % q
    R = _packen(_mal(r, G))
    h = int.from_bytes(_sha512(R, A, nachricht), "little") % q
    s = (r + h * a) % q
    return R + int.to_bytes(s, 32, "little")


def pruefen(oeffentlicher, nachricht, signatur):
    """True nur, wenn die Signatur zu Schluessel und Nachricht passt."""
    if len(oeffentlicher) != 32 or len(signatur) != 64:
        return False
    A = _entpacken(oeffentlicher)
    R = _entpacken(signatur[:32])
    if A is None or R is None:
        return False
    # Ein Schluessel kleiner Ordnung bestaetigte fast alles (sicherheits-pruefer 0.13.0, N11)
    if _gleich(_mal(8, A), (0, 1, 1, 0)):
        return False
    s = int.from_bytes(signatur[32:], "little")
    if s >= q:
        return False
    h = int.from_bytes(_sha512(signatur[:32], oeffentlicher, nachricht), "little") % q
    return _gleich(_mal(s, G), _addieren(R, _mal(h, A)))


def neuer_schluessel():
    return os.urandom(32)
