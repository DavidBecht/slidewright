"""desktop.py -- Slidewright als Connector fuer Claude Desktop (Scheibe 1: lesen).

Claude Desktop startet eine Erweiterung (.mcpb) mit einem kleinen Node-Relay
(`desktop/server/index.js`). Das Relay spricht MCP mit Claude Desktop und
reicht jeden Werkzeugaufruf an die laufende Werkstatt weiter
(`POST /api/mcp`, Kopf `X-Slidewright-MCP` mit dem eigenen Geheimnis aus
instanz.json). Laeuft keine Werkstatt, gibt es nichts zu lesen.

Was hier gilt (Regel 6 und 7):

- **Nur Projekte mit Freigabe** (`"desktop": true` in projekte.json, ein
  eigener Klick mit Warnsatz in der Werkstatt) - Vertrauen allein reicht
  nicht, denn Claude Desktop ist ein fremdes Programm mit eigenen
  Werkzeugen, Erinnerungen und Konnektoren.
- **Gelesen wird mit lesen.Leser** - dieselbe Pfadpruefung, Sperrliste und
  Grenzen wie fuer jeden Weg zum Modell. Kein absoluter Pfad geht hinaus;
  Projekte heissen nach ihrem Namen.
- **Jedes Lesen steht sofort in der Liste** der Werkstatt (`liste_ab`), und
  ein Stopp sperrt alle weiteren Aufrufe, bis er wieder aufgehoben wird.
- **Gelesenes ist Material**, umrahmt mit `<material>`.
- **Geschrieben wird nichts.** Vorschlaege kommen in einer spaeteren Scheibe
  und gehen dann denselben Weg wie jede Aenderung des Modells.

Reines Python, kein Netz.
"""

import collections
import io
import json
import os
import threading
import time
import zipfile

import ablage
import lesen
import projekte as P
import schluessel as S

HIER = os.path.dirname(os.path.abspath(__file__))
QUELLE = os.path.join(HIER, "desktop")
MCPB_NAME = "Slidewright.mcpb"
LISTE_MAX = 300

WERKZEUGE = [
    {"name": "projekte",
     "description": "Die Slidewright-Projekte, die der Nutzer fuer Claude Desktop freigegeben hat. "
                    "Jedes andere Werkzeug braucht einen dieser Namen als projekt.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "vortraege",
     "description": "Die Vortraege (Ordner mit index.html und folien.js) in einem freigegebenen Projekt, "
                    "mit Pfad relativ zum Projekt.",
     "inputSchema": {"type": "object",
                     "properties": {"projekt": {"type": "string"}},
                     "required": ["projekt"]}},
] + [
    {"name": w["name"],
     "description": w["beschreibung"] + " Nur in einem freigegebenen Projekt.",
     "inputSchema": {"type": "object",
                     "properties": dict({"projekt": {"type": "string"}}, **w["parameter"]["properties"]),
                     "required": ["projekt"] + list(w["parameter"].get("required", []))}}
    for w in lesen.WERKZEUGE
]
NAMEN = {w["name"] for w in WERKZEUGE}

_SPERRE = threading.Lock()
_LISTE = collections.deque(maxlen=LISTE_MAX)
_STAND = {"nr": 0, "halt": False, "zuletzt": 0.0}


# ------------------------------------------------------------ Leseliste

def _eintragen(e):
    with _SPERRE:
        _STAND["nr"] += 1
        _STAND["zuletzt"] = time.time()
        _LISTE.append(dict(e, nr=_STAND["nr"], zeit=int(time.time())))


def liste_ab(ab=0):
    """Was Claude Desktop seit `ab` gelesen (oder versucht) hat."""
    with _SPERRE:
        return {"eintraege": [e for e in _LISTE if e["nr"] > ab], "ab": _STAND["nr"],
                "halt": _STAND["halt"], "zuletzt": int(_STAND["zuletzt"])}


def anhalten(an):
    with _SPERRE:
        _STAND["halt"] = bool(an)
    _eintragen({"art": "stopp" if an else "weiter", "projekt": "", "pfad": "", "zeichen": 0})


def angehalten():
    with _SPERRE:
        return _STAND["halt"]


# -------------------------------------------------------------- Projekte

def _projekte():
    """Name -> Pfad, Namen eindeutig gemacht ("Name (2)")."""
    aus = {}
    for p in P.desktop_freigegeben():
        name, n = p["name"], 2
        while name in aus:
            name, n = "%s (%d)" % (p["name"], n), n + 1
        aus[name] = p["pfad"]
    return aus


def _material(projekt, text):
    text = text.replace("</material", "<\\/material")
    return '<material projekt="%s">\n%s\n</material>' % (projekt.replace('"', "'"), text)


def ausfuehren(name, eingabe):
    """Ein Werkzeugaufruf aus Claude Desktop. Liefert immer Text."""
    eingabe = eingabe if isinstance(eingabe, dict) else {}
    if name not in NAMEN:
        return "Unbekanntes Werkzeug."
    projekt = eingabe.get("projekt") if isinstance(eingabe.get("projekt"), str) else ""
    projekt = projekt[:200]
    if angehalten():
        _eintragen({"art": "abgelehnt", "wollte": name, "projekt": projekt,
                    "pfad": str(eingabe.get("pfad", ""))[:200], "zeichen": 0,
                    "grund": "in Slidewright angehalten"})
        return ("Nicht gelesen: Der Nutzer hat das Lesen fuer Claude Desktop in Slidewright angehalten. "
                "Bitte nicht erneut versuchen, sondern den Nutzer fragen.")
    alle = _projekte()
    if name == "projekte":
        _eintragen({"art": "projekte", "projekt": "", "pfad": "", "zeichen": 0, "anzahl": len(alle)})
        if not alle:
            return ("Kein Projekt ist fuer Claude Desktop freigegeben. Der Nutzer kann das in "
                    "Slidewright unter Einstellungen -> Claude Desktop fuer ein offenes Projekt tun.")
        return "Freigegebene Projekte:\n" + "\n".join("- " + n for n in alle)
    pfad = alle.get(projekt)
    if not pfad:
        _eintragen({"art": "abgelehnt", "wollte": name, "projekt": projekt, "pfad": "", "zeichen": 0,
                    "grund": "kein freigegebenes Projekt"})
        return "Nicht gelesen: \"%s\" ist kein freigegebenes Projekt (siehe Werkzeug projekte)." % projekt
    if name == "vortraege":
        funde = ablage.vortraege_finden(pfad)
        _eintragen({"art": "vortraege", "projekt": projekt, "pfad": "", "zeichen": 0, "anzahl": len(funde)})
        if not funde:
            return "In diesem Projekt liegt noch kein Vortrag."
        return "Vortraege in %s:\n" % projekt + "\n".join(
            "- %s (%s)" % (f["name"], f["rel"] or ".") for f in funde)

    def protokoll(e):
        _eintragen(dict({k: v for k, v in e.items() if k in ("art", "wollte", "pfad", "zeichen", "grund",
                                                             "anzahl")}, projekt=projekt))
    leser = lesen.Leser(pfad, obergrenze=None, protokoll=protokoll)
    ergebnis = leser.ausfuehren(name, eingabe)
    if ergebnis.startswith("Nicht gelesen"):
        return ergebnis
    return _material(projekt, ergebnis)


# ------------------------------------------------------------ die .mcpb

def mcpb_bauen(version):
    """Die Erweiterung als Bytes - reproduzierbar (sortiert, feste Zeit).
    Die Fassung im Manifest ist die der Werkstatt."""
    with open(os.path.join(QUELLE, "manifest.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    manifest["version"] = version
    with open(os.path.join(QUELLE, "server", "index.js"), "rb") as f:
        relay = f.read()
    manifest["tools"] = [{"name": w["name"], "description": w["description"]} for w in WERKZEUGE]
    dateien = {"manifest.json": json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
               "server/index.js": relay,
               "server/werkzeuge.json": json.dumps(WERKZEUGE, ensure_ascii=False).encode("utf-8")}
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(dateien):
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, dateien[name])
    return puffer.getvalue()


def mcpb_ablegen(version):
    """Legt die Erweiterung in den Benutzerordner von Slidewright (nie in ein
    Projekt, nie in den Programmordner) und gibt den Pfad zurueck."""
    os.makedirs(S.ordner(), exist_ok=True)                          # ablage: kein Projekt (Benutzerordner)
    ziel = os.path.join(S.ordner(), MCPB_NAME)
    neu = ziel + ".neu"
    with open(neu, "wb") as f:                                      # ablage: kein Projekt (Benutzerordner)
        f.write(mcpb_bauen(version))
    os.replace(neu, ziel)                                           # ablage: kein Projekt (Benutzerordner)
    return ziel
