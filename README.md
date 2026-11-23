# Slidewright <!-- omit in toc -->

Animierte Präsentationen, die **Webseiten** sind. Kein PowerPoint, kein Node,
kein Build.

```
start vorlage\index.html          Windows
```

Doppelklick genügt. Offline läuft es auch — dann fehlen nur die
Google-Schriften, und Segoe UI und Consolas springen ein.

- [Steuerung](#steuerung)
- [Die Dateien](#die-dateien)
- [Einen Vortrag anlegen](#einen-vortrag-anlegen)
- [Als PDF](#als-pdf)
- [Woher es kommt](#woher-es-kommt)

---

## Steuerung

| Taste | Wirkung |
| --- | --- |
| <kbd>→</kbd> <kbd>Leertaste</kbd> | nächster Schritt, dann nächste Folie |
| <kbd>←</kbd> | zurück |
| <kbd>↓</kbd> <kbd>↑</kbd> | ganze Folie vor und zurück |
| Zahl + <kbd>Enter</kbd> | zu dieser Folie springen |
| <kbd>R</kbd> | Animation der Folie noch einmal |
| <kbd>N</kbd> | **Sprechzettel** — was zu sagen ist, Folie für Folie |
| <kbd>T</kbd> | Uhr einblenden |
| <kbd>F</kbd> | Vollbild |
| <kbd>O</kbd> <kbd>Esc</kbd> | Übersicht aller Folien |

Klick ins Bild geht weiter, Shift-Klick zurück. Am Touchgerät wischen.

> **Die Adresszeile merkt sich die Stelle.** `index.html#14` ist Folie 14,
> `index.html#14.5` dieselbe Folie mit allen fünf Schritten aufgebaut.
> Praktisch zum Proben einer einzelnen Stelle.

## Die Dateien

```
kern/              wird nie je Vortrag angepasst
  stil.css         Design, feste Bühne 1280 × 720, auf das Fenster skaliert
  vortrag.js       Navigation, Schritte, Übersicht, Sprechzettel, Uhr, Druck
  helfer.js        window.H — Farben, Zeitsteuerung, Diagramm, Bitreihe …
vorlage/           lauffähiger Beispielvortrag, neun Folien
  index.html       Gerüst und Pfeilspitzen
  folien.js        die Folien — hier steckt die Arbeit
  bilder.js        Zeichnungen zum Thema
  eigen.css        was nur dieser Vortrag braucht
werkstatt/         der Editor: Vorschau, Folienliste, Textfelder
host/              die Gehäuse — vscode, lokal, tauri
werkzeug/          pdf_erzeugen.py, vorschau.py, js_pruefen.py
docs/              die ausführliche Anleitung zum Bauen eines Vortrags
CLAUDE.md          Produktsicht: Ziel, Architektur, Agenten, Arbeitsweise
```

## Folien bearbeiten

Die **Werkstatt** zeigt die Folie live neben dem Code, listet alle Folien zum
Umsortieren und macht die Textfelder direkt änderbar:

```bash
python host/lokal/werkstatt.py           # als eigenes Fenster: zeigt die Projekte
python host/lokal/werkstatt.py vorlage   # gleich die Vorlage öffnen
python host/vscode/bauen.py              # VS-Code-Erweiterung bauen und installieren
```

**Projekte:** Ein Projekt ist ein Ordner mit einem Vortrag. Links oben in
der Werkstatt stehen die letzten; *Neues Projekt* legt einen Ordner mit
den Dateien der Vorlage und einer Kopie von `kern/` an — der läuft danach
auch ohne Werkstatt per Doppelklick. Einen Ordner zu öffnen heißt, ihm zu
vertrauen; Laufwerke, der Benutzerordner und Systemordner gehen nicht,
Desktop, Dokumente und Downloads nur mit einer Rückfrage.

In VS Code dann in der Befehlspalette: **Slidewright: Werkstatt öffnen**.
Mehr dazu in [`werkstatt/README.md`](werkstatt/README.md).

### Veröffentlichen: ein Vortrag als eine Datei

In der Werkstatt oben *Veröffentlichen* — heraus kommt `<vortrag>.html`,
eine einzige Datei mit allem darin. Sie läuft per Doppelklick und
offline und lässt sich per Mail, Moodle oder Stick weitergeben. Chat,
Unterlagen und Verlauf gehen nicht mit. Ohne Werkstatt:

```
python host/lokal/einzeldatei.py vorlage -o vorlage.html
```

Webschriften aus dem Netz (die Vorlage lädt Inter von Google Fonts)
werden dabei entfernt; die Folien nehmen dann die Systemschrift.

### Mit einem Modell

Im eigenen Fenster kann die Werkstatt eine Folie von Claude ändern lassen.
Einmalig:

```bash
pip install anthropic
```

Dann oben in der Leiste auf **Schlüssel** klicken und einen eigenen
API-Schlüssel von Anthropic eintragen. Er bleibt im Benutzerprofil, nie im
Projekt, und die Werkstatt zeigt danach nur noch seine letzten vier Zeichen.

**Ein claude.ai-Abo reicht dafür nicht.** API-Aufrufe laufen über das
Guthaben des API-Kontos in der Anthropic-Console (*Plans & Billing*),
getrennt vom Abo. Fehlt Guthaben, sagt die Werkstatt genau das.

Im Reiter **Chat** sagen, was an der aktuellen Folie anders werden soll.
Unter der Eingabe steht, **bevor** etwas gesendet wird, was hinausginge und
wie viele Zeichen das sind. Die Antwort ist ein Vorschlag mit Unterschied
und kleiner Vorschau; geschrieben wird erst, wenn du *Übernehmen* drückst,
und zurück geht es über *Verlauf*. Unter jeder Antwort stehen die
verbrauchten Token — was sie kosten, steht in der Preisliste von Anthropic.
Der Chatverlauf liegt in `werkstatt.json` neben dem Vortrag und ist beim
nächsten Öffnen wieder da.

Ohne Paket oder Schlüssel funktioniert alles andere wie bisher.

Die neun Folien der Vorlage zeigen jedes Bauteil einmal, und im Sprechzettel
(<kbd>N</kbd>) steht jeweils, wie die Folie gebaut ist. Das ist gleichzeitig
Beispiel und Nachschlagewerk — beim Anlegen eines echten Vortrags lohnt es
sich, die Vorlage daneben offen zu lassen.

## Einen Vortrag anlegen

`vorlage/` kopieren, als Schwesterordner von `kern/`:

```bash
cp -r vorlage/ 03_zustandsautomaten/
```

Dann `index.html` den Titel geben und `folien.js` neu schreiben. Alles
Weitere — der Folienaufbau, die fertigen CSS-Klassen, die Helfer, die
Konventionen und die Fallen — steht in [`docs/vortrag-bauen.md`](docs/vortrag-bauen.md).

Soll der Vortrag in einem anderen Repository liegen, wandert `kern/` mit:
Ein Vortragsordner allein ist nicht lauffähig.

## Als PDF

```bash
python werkzeug/pdf_erzeugen.py              # alle Vorträge in diesem Ordner
python werkzeug/pdf_erzeugen.py 01-1_ISA     # nur einer
```

Eine Folie pro Seite, 1280 × 720 Pixel, alle Aufbauschritte eingeblendet,
Seitenzahl unten links; Bedienknöpfe und Sprechzettel bleiben weg. Das Skript
startet Chrome oder Edge ohne Fenster — findet es keinen von beiden, hilft der
Pfad in der Umgebungsvariablen `VORTRAG_BROWSER`.

Im Browser tut es <kbd>Strg</kbd>+<kbd>P</kbd> genauso. Querformat und
„Hintergrundgrafiken drucken" einschalten.

## Woher es kommt

Aus zwei Vorträgen, die beide weiter gehalten werden und noch auf ihrer
eigenen Kopie des Gerüsts laufen:

| Vortrag | Pfad |
| --- | --- |
| Reinforcement Learning, 58 Folien | `HIF/dsai-4hif-skriptum/rl/script/vortrag/` |
| Instruction Set Architecture, 31 Folien | `MegaCard/script/vorträge/01-1_ISA/` |

Aus dem ersten stammen das Design, die Ablaufsteuerung und die Diagramme, aus
dem zweiten die aufgeräumte Trennung zwischen Gerüst und Vortrag, die
Landkarte, die Bitreihe und die Druckvorbereitung. **Neue Vorträge entstehen
hier.**
