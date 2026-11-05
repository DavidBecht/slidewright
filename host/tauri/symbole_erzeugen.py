"""symbole_erzeugen.py -- Erzeugt die Programmsymbole fuer den Tauri-Bau.

Tauri braucht beim Packen icons/icon.png und unter Windows icons/icon.ico.
Ueblicherweise macht das `tauri icon` aus einer Vorlage - das braucht Node.
Hier entstehen sie direkt aus Python: ein gerundetes Quadrat im Hausviolett
mit einem hellen Balken, der an eine Folie erinnert.

    python host/tauri/symbole_erzeugen.py
"""

import os
import struct
import zlib

HIER = os.path.dirname(os.path.abspath(__file__))
ZIEL = os.path.join(HIER, "icons")

VIOLETT = (75, 63, 212)
HELL = (235, 232, 253)
WEISS = (255, 255, 255)


def zeichnen(kante):
    """Liefert die Bildpunkte als Liste von Zeilen mit je (r, g, b, a)."""
    radius = kante * 0.18
    rand = kante * 0.16
    balken_h = kante * 0.085
    bild = []
    for y in range(kante):
        zeile = []
        for x in range(kante):
            # Gerundetes Quadrat: ausserhalb der Rundung durchsichtig
            dx = max(radius - x, 0, x - (kante - 1 - radius))
            dy = max(radius - y, 0, y - (kante - 1 - radius))
            if dx * dx + dy * dy > radius * radius:
                zeile.append((0, 0, 0, 0))
                continue

            innen_x = rand <= x <= kante - rand
            # Drei Balken: Titel breit, zwei Zeilen schmaler
            oben = kante * 0.30
            farbe = VIOLETT
            if innen_x and oben <= y < oben + balken_h:
                farbe = WEISS
            elif rand <= x <= kante - rand * 1.9 and \
                    oben + balken_h * 2.1 <= y < oben + balken_h * 3.1:
                farbe = HELL
            elif rand <= x <= kante - rand * 3.0 and \
                    oben + balken_h * 3.8 <= y < oben + balken_h * 4.8:
                farbe = HELL
            zeile.append(farbe + (255,))
        bild.append(zeile)
    return bild


def png(bild):
    kante = len(bild)
    roh = b"".join(b"\x00" + bytes(v for p in zeile for v in p) for zeile in bild)

    def block(art, daten):
        return (struct.pack(">I", len(daten)) + art + daten +
                struct.pack(">I", zlib.crc32(art + daten) & 0xFFFFFFFF))

    return (b"\x89PNG\r\n\x1a\n"
            + block(b"IHDR", struct.pack(">IIBBBBB", kante, kante, 8, 6, 0, 0, 0))
            + block(b"IDAT", zlib.compress(roh, 9))
            + block(b"IEND", b""))


def ico(groessen):
    """ICO mit eingebetteten PNGs - seit Vista zulaessig und viel kuerzer
    als das alte BMP-Format."""
    bilder = [png(zeichnen(g)) for g in groessen]
    kopf = struct.pack("<HHH", 0, 1, len(bilder))
    versatz = len(kopf) + 16 * len(bilder)
    eintraege = b""
    for g, daten in zip(groessen, bilder):
        eintraege += struct.pack("<BBBBHHII",
                                 0 if g >= 256 else g, 0 if g >= 256 else g,
                                 0, 0, 1, 32, len(daten), versatz)
        versatz += len(daten)
    return kopf + eintraege + b"".join(bilder)


def main():
    os.makedirs(ZIEL, exist_ok=True)
    for kante, name in ((32, "32x32.png"), (128, "128x128.png"),
                        (256, "128x128@2x.png"), (512, "icon.png")):
        pfad = os.path.join(ZIEL, name)
        with open(pfad, "wb") as f:
            f.write(png(zeichnen(kante)))
        print("[symbole] %-16s %5d Byte" % (name, os.path.getsize(pfad)))

    pfad = os.path.join(ZIEL, "icon.ico")
    with open(pfad, "wb") as f:
        f.write(ico([16, 32, 48, 256]))
    print("[symbole] %-16s %5d Byte" % ("icon.ico", os.path.getsize(pfad)))


if __name__ == "__main__":
    main()
