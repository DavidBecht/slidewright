"""signieren.py -- Releases offline signieren (Ed25519). Nur fuer den Projektverantwortlichen.

    python werkzeug/signieren.py --neu                 einmal: Schluesselpaar anlegen
    python werkzeug/signieren.py dist/Slidewright-0.13.0-win64.zip
    python werkzeug/signieren.py --release v0.13.0 [--veroeffentlichen]

Der private Schluessel liegt in %USERPROFILE%\\.slidewright-signatur\\ (oder
--schluessel), **nie** im Repository, nie in CI, und wird nie ausgegeben.
Der oeffentliche gehoert in host/lokal/update.py (OEFFENTLICHER_SCHLUESSEL).

--release laedt das Zip aus dem Entwurf, den der Workflow „Release“ angelegt
hat (gh), vergleicht es mit einem lokal gebauten gleichen Namens (das Zip ist
reproduzierbar), signiert, laedt die .sig hoch - und mit --veroeffentlichen
wird der Entwurf zum Release. Erst dann bietet die Werkstatt es an.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, os.path.join(WURZEL, "host", "lokal"))
import ed25519                                                  # noqa: E402
import update                                                   # noqa: E402

ORDNER = os.path.join(os.path.expanduser("~"), ".slidewright-signatur")


def sha256(pfad):
    h = hashlib.sha256()
    with open(pfad, "rb") as f:
        for stueck in iter(lambda: f.read(1 << 20), b""):
            h.update(stueck)
    return h.hexdigest()


# Der private Schluessel mit Passphrase (sicherheits-pruefer 0.13.0, M3): scrypt
# leitet 64 Bytes ab, die ersten 32 maskieren den Schluessel (XOR), die
# zweiten 32 pruefen die Passphrase. Nur Standardbibliothek.
SCRYPT = {"n": 2 ** 15, "r": 8, "p": 1}


def _ableiten(passphrase, salz):
    return hashlib.scrypt(passphrase.encode("utf-8"), salt=salz, maxmem=64 * 1024 * 1024, dklen=64, **SCRYPT)


def verschluesselt(geheim, passphrase):
    salz = os.urandom(16)
    k = _ableiten(passphrase, salz)
    return "slidewright-signatur 1 scrypt %s %s %s\n" % (salz.hex(), bytes(a ^ b for a, b in zip(geheim, k[:32])).hex(),
                                                        k[32:].hex())


def entschluesselt(zeile, passphrase):
    teile = zeile.split()
    salz, maske, pruef = bytes.fromhex(teile[3]), bytes.fromhex(teile[4]), bytes.fromhex(teile[5])
    k = _ableiten(passphrase, salz)
    if k[32:] != pruef:
        sys.exit("[signieren] Falsche Passphrase.")
    return bytes(a ^ b for a, b in zip(maske, k[:32]))


def passphrase(zweimal=False):
    import getpass
    p = getpass.getpass("Passphrase fuer den Signierschluessel: ")
    if zweimal and getpass.getpass("Noch einmal: ") != p:
        sys.exit("[signieren] Die beiden Eingaben sind verschieden.")
    if zweimal and len(p) < 12:
        sys.exit("[signieren] Bitte mindestens 12 Zeichen.")
    return p


def schluessel_lesen(pfad):
    try:
        with open(pfad, encoding="ascii") as f:
            zeile = f.read().strip()
    except OSError:
        sys.exit("[signieren] Kein privater Schluessel unter %s - erst --neu." % pfad)
    if zeile.startswith("slidewright-signatur 1 scrypt "):
        return entschluesselt(zeile, passphrase())
    print("[signieren] WARNUNG: Der Schluessel liegt im Klartext - einmal --verschluesseln.")
    try:
        geheim = bytes.fromhex(zeile)
    except ValueError:
        sys.exit("[signieren] Der Schluessel in %s ist unlesbar." % pfad)
    if len(geheim) != 32:
        sys.exit("[signieren] Der Schluessel in %s hat nicht 32 Bytes." % pfad)
    return geheim


def verschluesseln(pfad):
    geheim = schluessel_lesen(pfad)
    with open(pfad, encoding="ascii") as f:
        if f.read().startswith("slidewright-signatur"):
            sys.exit("[signieren] Schon verschluesselt.")
    text = verschluesselt(geheim, passphrase(zweimal=True))
    neu = pfad + ".neu"
    with open(neu, "w", encoding="ascii") as f:
        f.write(text)
    os.replace(neu, pfad)
    print("[signieren] Verschluesselt: %s" % pfad)


def neu(pfad):
    if os.path.exists(pfad):
        sys.exit("[signieren] Es gibt schon einen Schluessel: %s - der bleibt." % pfad)
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    geheim = ed25519.neuer_schluessel()
    text = verschluesselt(geheim, passphrase(zweimal=True))
    fd = os.open(pfad, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as f:
        f.write(text)
    print("[signieren] Privater Schluessel: %s (sichern - z. B. auf einem Stick im Schrank)." % pfad)
    print("[signieren] Oeffentlicher Schluessel fuer host/lokal/update.py:")
    print(ed25519.oeffentlich(geheim).hex())


def signieren(zip_pfad, geheim):
    datei = os.path.basename(zip_pfad)
    m = re.fullmatch(r"Slidewright-(\d+\.\d+\.\d+)-win64\.zip", datei)
    if not m:
        sys.exit("[signieren] Unerwarteter Name: %s" % datei)
    version, sha = m.group(1), sha256(zip_pfad)
    update.zip_pruefen(zip_pfad, version)                       # VERSION im Zip = Name (N4)
    oeffentlich = ed25519.oeffentlich(geheim).hex()
    if oeffentlich != update.OEFFENTLICHER_SCHLUESSEL:
        sys.exit("[signieren] Dieser Schluessel passt nicht zu update.py - so signiert, nahme die Werkstatt "
                 "das Update nicht an.")
    signatur = ed25519.signieren(geheim, update.signatur_text(datei, version, sha))
    assert ed25519.pruefen(bytes.fromhex(oeffentlich), update.signatur_text(datei, version, sha), signatur)
    ziel = zip_pfad + ".sig"
    with open(ziel, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"format": update.SIG_FORMAT, "datei": datei, "version": version, "sha256": sha,
                   "signatur": signatur.hex()}, f, indent=2)
        f.write("\n")
    print("[signieren] %s  (sha256 %s)" % (ziel, sha))
    return ziel


def gh(*args):
    r = subprocess.run(["gh"] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit("[signieren] gh %s: %s" % (" ".join(args[:2]), (r.stderr or r.stdout).strip()[-500:]))
    return r.stdout


def release(tag, geheim, veroeffentlichen, ohne_vergleich=False):
    version = tag.lstrip("v")
    datei = "Slidewright-%s-win64.zip" % version
    tmp = tempfile.mkdtemp(prefix="slidewright-signieren-")
    gh("release", "download", tag, "--repo", update.REPO, "--pattern", datei, "--dir", tmp)
    geladen = os.path.join(tmp, datei)
    lokal = os.path.join(WURZEL, "dist", datei)
    if os.path.isfile(lokal):
        gleich = sha256(lokal) == sha256(geladen)
        print("[signieren] Vergleich mit dem lokalen Bau: %s" % ("gleich" if gleich else "VERSCHIEDEN"))
        if not gleich:
            sys.exit("[signieren] Das Zip aus CI ist nicht das lokal gebaute - nicht signiert. "
                     "Erst klaeren (anderer Stand? andere Sperre?).")
    elif not ohne_vergleich:
        # Ohne Vergleich waere die Signatur nur so gut wie CI (sicherheits-pruefer 0.13.0, M1)
        sys.exit("[signieren] Kein lokaler Bau zum Vergleich (dist/%s). Erst bauen: "
                 "python werkzeug/zip_bauen.py --nach-sperre - oder bewusst --ohne-vergleich." % datei)
    else:
        print("[signieren] --ohne-vergleich: signiert wird das Zip aus CI, ungeprueft.")
    sig = signieren(geladen, geheim)
    gh("release", "upload", tag, sig, "--repo", update.REPO, "--clobber")
    print("[signieren] Signatur hochgeladen.")
    if veroeffentlichen:
        gh("release", "edit", tag, "--repo", update.REPO, "--draft=false", "--latest")
        print("[signieren] %s ist veroeffentlicht - die Werkstatt bietet es beim naechsten Start an." % tag)
    else:
        print("[signieren] Noch Entwurf. Veroeffentlichen: gh release edit %s --draft=false --latest" % tag)


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("zip", nargs="?")
    a.add_argument("--neu", action="store_true")
    a.add_argument("--release", metavar="TAG")
    a.add_argument("--veroeffentlichen", action="store_true")
    a.add_argument("--ohne-vergleich", action="store_true", help="CI-Zip ohne lokalen Bau signieren (nicht empfohlen)")
    a.add_argument("--verschluesseln", action="store_true", help="einen Schluessel im Klartext mit Passphrase schuetzen")
    a.add_argument("--schluessel", default=os.path.join(ORDNER, "privat.ed25519"))
    x = a.parse_args()
    if x.neu:
        return neu(x.schluessel)
    if x.verschluesseln:
        return verschluesseln(x.schluessel)
    geheim = schluessel_lesen(x.schluessel)
    if x.release:
        return release(x.release, geheim, x.veroeffentlichen, x.ohne_vergleich)
    if not x.zip:
        a.error("ein Zip, --release oder --neu")
    signieren(x.zip, geheim)


if __name__ == "__main__":
    sys.exit(main())
