"""png_lesen.py -- Ein PNG als Pixel lesen, ohne fremde Bibliothek.

Nur, was Chrome beim Bildschirmfoto schreibt: 8 Bit je Kanal, RGB oder
RGBA, ohne Zeilensprung. Fuer Pruefungen, die zwei Bilder mit Toleranz
vergleichen - Kantenglaettung auf Bruchteilen eines Pixels weicht
zwischen zwei Aufnahmen desselben Bildes leicht ab.
"""

import struct
import zlib


def lesen(roh):
    """(breite, hoehe, kanaele, bytes) - bytes Zeile fuer Zeile, ungefiltert."""
    if roh[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("kein PNG")
    i, daten, breite, hoehe, kanaele = 8, b"", 0, 0, 0
    while i < len(roh):
        n = struct.unpack(">I", roh[i:i + 4])[0]
        art, inhalt = roh[i + 4:i + 8], roh[i + 8:i + 8 + n]
        if art == b"IHDR":
            breite, hoehe, tiefe, farbe, _, _, zeilensprung = struct.unpack(">IIBBBBB", inhalt)
            if tiefe != 8 or farbe not in (2, 6) or zeilensprung:
                raise ValueError("nur 8 Bit RGB/RGBA ohne Zeilensprung")
            kanaele = 3 if farbe == 2 else 4
        elif art == b"IDAT":
            daten += inhalt
        i += 12 + n
    roh = zlib.decompress(daten)
    zl = breite * kanaele
    aus = bytearray(hoehe * zl)
    vorher = bytearray(zl)
    p = 0
    for y in range(hoehe):
        filt = roh[p]
        z = bytearray(roh[p + 1:p + 1 + zl])
        p += 1 + zl
        for x in range(zl):
            a = z[x - kanaele] if x >= kanaele else 0
            b = vorher[x]
            c = vorher[x - kanaele] if x >= kanaele else 0
            if filt == 1:
                z[x] = (z[x] + a) & 255
            elif filt == 2:
                z[x] = (z[x] + b) & 255
            elif filt == 3:
                z[x] = (z[x] + (a + b) // 2) & 255
            elif filt == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                z[x] = (z[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        aus[y * zl:(y + 1) * zl] = z
        vorher = z
    return breite, hoehe, kanaele, bytes(aus)


def abweichung(roh1, roh2, schwelle=40):
    """Anteil der Pixel, die in einem Kanal um mehr als schwelle abweichen
    (1.0, wenn die Bilder verschieden gross sind)."""
    b1, h1, k1, d1 = lesen(roh1)
    b2, h2, k2, d2 = lesen(roh2)
    if (b1, h1, k1) != (b2, h2, k2):
        return 1.0
    anders = 0
    for i in range(0, len(d1), k1):
        if any(abs(d1[i + j] - d2[i + j]) > schwelle for j in range(3)):
            anders += 1
    return anders / float(b1 * h1)
