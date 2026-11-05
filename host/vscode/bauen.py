"""bauen.py -- Packt die VS-Code-Erweiterung, ohne Node und ohne vsce.

    python host/vscode/bauen.py              # .vsix bauen und installieren
    python host/vscode/bauen.py --nur-vsix   # nur packen
    python host/vscode/bauen.py --entwickeln # direkt in den Erweiterungsordner

Warum von Hand: Auf diesem Rechner gibt es kein npm. Eine .vsix ist aber nur
ein ZIP in der OPC-Form, und die Erweiterung selbst ist reines CommonJS ohne
Abhaengigkeiten - zu buendeln gibt es also nichts. Das Ergebnis ist dasselbe,
das vsce liefern wuerde.

Die Oberflaeche aus werkstatt/ wird dabei in die Erweiterung kopiert: Eine
.vsix muss fuer sich allein lauffaehig sein. Quelle bleibt werkstatt/ -
in host/vscode/ wird nichts von Hand geaendert.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(os.path.dirname(HIER))

CONTENT_TYPES = """<?xml version="1.0" encoding="utf-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="json" ContentType="application/json"/>
  <Default Extension="js" ContentType="application/javascript"/>
  <Default Extension="css" ContentType="text/css"/>
  <Default Extension="html" ContentType="text/html"/>
  <Default Extension="md" ContentType="text/markdown"/>
  <Default Extension="png" ContentType="image/png"/>
  <Default Extension="vsixmanifest" ContentType="text/xml"/>
</Types>
"""

MANIFEST = """<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">
  <Metadata>
    <Identity Language="en-US" Id="{name}" Version="{version}" Publisher="{publisher}"/>
    <DisplayName>{anzeige}</DisplayName>
    <Description xml:space="preserve">{beschreibung}</Description>
    <Tags>slidewright,presentation,slides</Tags>
    <Categories>Other</Categories>
    <GalleryFlags>Public</GalleryFlags>
  </Metadata>
  <Installation>
    <InstallationTarget Id="Microsoft.VisualStudio.Code"/>
  </Installation>
  <Dependencies/>
  <Assets>
    <Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/>
    <Asset Type="Microsoft.VisualStudio.Services.Content.Details" Path="extension/README.md" Addressable="true"/>
  </Assets>
</PackageManifest>
"""


def xml_text(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def zusammenstellen():
    """Stellt extension/ zusammen: Erweiterung plus Kopie der Oberflaeche.

    In einem frischen Temp-Ordner, nicht im Projekt: OneDrive haelt
    Unterordner mitunter noch kurz fest, und ein halb geloeschter Baurest
    waere schlimmer als gar keiner.
    """
    ziel = os.path.join(tempfile.mkdtemp(prefix="slidewright-vsix-"), "extension")
    os.makedirs(ziel)

    for name in ("package.json", "extension.js"):
        shutil.copy2(os.path.join(HIER, name), ziel)

    # host.js der Erweiterung wandert neben die Oberflaeche
    shutil.copytree(os.path.join(WURZEL, "werkstatt", "ui"), os.path.join(ziel, "ui"))
    shutil.copytree(os.path.join(WURZEL, "werkstatt", "kern"), os.path.join(ziel, "kern"))
    shutil.copy2(os.path.join(HIER, "host.js"), os.path.join(ziel, "ui", "host.js"))
    # Die eigenstaendige index.html braucht die Erweiterung nicht - sie baut
    # das HTML selbst, damit die CSP und die Ressourcenadressen stimmen.
    os.remove(os.path.join(ziel, "ui", "index.html"))

    shutil.copy2(os.path.join(HIER, "README.md"), ziel)
    return ziel


def vsix_schreiben(ziel, daten):
    paket = os.path.join(HIER, "%s-%s.vsix" % (daten["name"], daten["version"]))
    with zipfile.ZipFile(paket, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("extension.vsixmanifest", MANIFEST.format(
            name=daten["name"], version=daten["version"], publisher=daten["publisher"],
            anzeige=xml_text(daten["displayName"]), beschreibung=xml_text(daten["description"])))
        for ordner, _, dateien in os.walk(ziel):
            for d in dateien:
                voll = os.path.join(ordner, d)
                innen = "extension/" + os.path.relpath(voll, ziel).replace(os.sep, "/")
                z.write(voll, innen)
    return paket


def entwicklerinstallation(ziel, daten):
    """Ordner direkt in .vscode/extensions legen - laedt nach dem Neustart."""
    name = "%s.%s-%s" % (daten["publisher"], daten["name"], daten["version"])
    pfad = os.path.join(os.path.expanduser("~"), ".vscode", "extensions", name)
    shutil.rmtree(pfad, ignore_errors=True)
    shutil.copytree(ziel, pfad)
    return pfad


def main():
    p = argparse.ArgumentParser(description="VS-Code-Erweiterung bauen.")
    p.add_argument("--nur-vsix", action="store_true", help="packen, nicht installieren")
    p.add_argument("--entwickeln", action="store_true",
                   help="in ~/.vscode/extensions kopieren statt .vsix installieren")
    a = p.parse_args()

    with open(os.path.join(HIER, "package.json"), encoding="utf-8") as f:
        daten = json.load(f)

    ziel = zusammenstellen()
    dateien = sum(len(d) for _, _, d in os.walk(ziel))
    paket = vsix_schreiben(ziel, daten)
    mb = os.path.getsize(paket) / 1024.0
    print("[bauen] %s  (%d Dateien, %.0f KB)" % (os.path.basename(paket), dateien, mb))

    if a.entwickeln:
        pfad = entwicklerinstallation(ziel, daten)
        print("[bauen] Entwicklerinstallation: " + pfad)
        print("[bauen] VS Code neu starten, dann: Slidewright: Werkstatt öffnen")
        return 0

    if a.nur_vsix:
        print("[bauen] Installieren mit:")
        print("        code --install-extension \"%s\"" % paket)
        return 0

    code = shutil.which("code") or shutil.which("code.cmd")
    if not code:
        print("[bauen] 'code' nicht im Pfad. Installieren mit:")
        print("        code --install-extension \"%s\"" % paket)
        return 0
    ergebnis = subprocess.run([code, "--install-extension", paket, "--force"],
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace")
    print((ergebnis.stdout or "").strip())
    if ergebnis.returncode != 0:
        print((ergebnis.stderr or "").strip(), file=sys.stderr)
        return 1
    print("[bauen] Installiert. VS Code neu laden, dann in der Befehlspalette:")
    print("        Slidewright: Werkstatt öffnen")
    return 0


if __name__ == "__main__":
    sys.exit(main())
