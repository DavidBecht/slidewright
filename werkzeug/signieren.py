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


def schluessel_lesen(pfad):
    try:
        with open(pfad, encoding="ascii") as f:
            geheim = bytes.fromhex(f.read().strip())
    except (OSError, ValueError):
        sys.exit("[signieren] Kein privater Schluessel unter %s - erst --neu." % pfad)
    if len(geheim) != 32:
        sys.exit("[signieren] Der Schluessel in %s hat nicht 32 Bytes." % pfad)
    return geheim


def neu(pfad):
    if os.path.exists(pfad):
        sys.exit("[signieren] Es gibt schon einen Schluessel: %s - der bleibt." % pfad)
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    geheim = ed25519.neuer_schluessel()
    fd = os.open(pfad, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as f:
        f.write(geheim.hex() + "\n")
    print("[signieren] Privater Schluessel: %s (sichern - z. B. auf einem Stick im Schrank)." % pfad)
    print("[signieren] Oeffentlicher Schluessel fuer host/lokal/update.py:")
    print(ed25519.oeffentlich(geheim).hex())


def signieren(zip_pfad, geheim):
    datei = os.path.basename(zip_pfad)
    m = re.fullmatch(r"Slidewright-(\d+\.\d+\.\d+)-win64\.zip", datei)
    if not m:
        sys.exit("[signieren] Unerwarteter Name: %s" % datei)
    update.zip_pruefen(zip_pfad)
    version, sha = m.group(1), sha256(zip_pfad)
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


def release(tag, geheim, veroeffentlichen):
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
    else:
        print("[signieren] Kein lokaler Bau zum Vergleich (dist/%s) - signiert wird das Zip aus CI." % datei)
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
    a.add_argument("--schluessel", default=os.path.join(ORDNER, "privat.ed25519"))
    x = a.parse_args()
    if x.neu:
        return neu(x.schluessel)
    geheim = schluessel_lesen(x.schluessel)
    if x.release:
        return release(x.release, geheim, x.veroeffentlichen)
    if not x.zip:
        a.error("ein Zip, --release oder --neu")
    signieren(x.zip, geheim)


if __name__ == "__main__":
    sys.exit(main())
