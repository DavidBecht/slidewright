# Die Werkstatt

Der Editor: Live-Vorschau, Folienliste, Textfelder, Sprechzettel — neben dem
Code, nicht statt ihm.

```
werkstatt/
  kern/folien_quelle.js   liest und ändert folien.js
  ui/                     die Oberfläche, kennt ihr Gehäuse nicht
  test/                   Prüfstand: test.html für den Parser,
                          fern.html für die Fernsteuerung
```

Die Oberfläche steht **einmal** in `ui/index.html`. Das VS-Code-Gehäuse
liest den Rumpf daraus und baut nur das Drumherum — CSP, Nonce, Adressen —
selbst. Es gibt keine zweite Fassung, die veralten könnte.

## Element wählen

*Element wählen* schaltet die Vorschau um: Zeigen umrandet, was ein Klick
treffen würde, Klicken hält es fest. Beides steht rechts oben unter
**Auswahl** — nicht als Einblendung, die wieder verschwindet. *Im Code*
schlägt die Folie im Editor auf.

Das Umranden ist keine Zierde: Welcher Kasten getroffen wird, sieht man
einer Folie nicht an. Karten liegen ineinander, SVG-Gruppen decken sich.

## Sprechzettel

Unter der Folie, wie in PowerPoint, mit **N** oder dem Knopf umschaltbar.
Gesetzt wird er im Vortrag selbst (`H.markdown()`) und fertig an die
Werkstatt geschickt — die Oberfläche kennt keinen Markdown-Wandler.
Geändert wird er rechts im Feld *Sprechzettel*, als Markdown.

## Drei Gehäuse, eine Oberfläche

| Gehäuse | starten | Stand |
| --- | --- | --- |
| **VS Code** | `python host/vscode/bauen.py`, dann *Slidewright: Werkstatt öffnen* | läuft |
| **lokal** | `python host/lokal/werkstatt.py <vortrag>` | läuft |
| **Tauri** | `python host/tauri/bauen.py` | Quelltext fertig, Bau ungeprüft |

`ui/werkstatt.js` weiß nicht, wo es läuft. Alles Äußere geht durch
`window.HOST`:

```js
HOST.name           'vscode' | 'lokal' | 'tauri'
HOST.vortragName()  Anzeigename
HOST.vorschauUrl()  Adresse der index.html des Vortrags
HOST.lesen()        -> Promise<string>   Inhalt von folien.js
HOST.schreiben(t)   -> Promise<void>     folien.js schreiben
HOST.dunkel()       -> bool              dunkles Thema?        (freiwillig)
HOST.beiAenderung(f) f rufen, wenn die Datei von außen geändert wurde
HOST.imCodeOeffnen(stelle)  im Editor aufschlagen              (freiwillig)
```

Jedes Gehäuse liefert sein eigenes `host.js` unter `/werkstatt/ui/host.js`
aus. Ein neues Gehäuse ist diese eine Datei plus das, was dahinter liegt.

## Was sie ändern darf

Felder, die im Quelltext **reiner Text** sind: `kicker`, `titel`, `lead`,
`fuss`, `notizen`, `material`, `kurz`, `klasse`, `akt`.

Reiner Text heißt: eine Zeichenkette — oder mehrere, nur mit `+` aneinander
gehängt. Ein langer Sprechzettel steht im Quelltext immer so da, und ihn
deswegen zu sperren wäre unsinnig; zusammengesetzt ist er nur wegen des
Zeilenumbruchs. Beim Zurückschreiben bricht die Werkstatt ihn wieder um,
damit die Datei lesbar bleibt.

Sobald etwas anderes als Text dabei ist — `'Seite ' + n`, eine Schablone,
ein Funktionsaufruf — wird der Wert angezeigt und als *nur im Code änderbar*
gekennzeichnet. Geraten wird nicht: lieber eine Funktion weniger als eine
zerstörte Datei.

Dazu: Folien umsortieren. Kommentarköpfe zwischen den Folien bleiben dabei
stehen; ob ein Kommentar zur Folie darunter gehört oder einen Abschnitt
überschreibt, lässt sich nicht entscheiden.

Alles andere — Inhalt, Zeichnungen, Animationen, Schritte — gehört in
`folien.js`. Das ist Absicht und steht als harte Regel 4 in `CLAUDE.md`:
**Der Editor bearbeitet Struktur, keine Pixel.**

## Drei Netze gegen die weiße Seite

Ein fehlendes `}` macht die Folienseite weiß, **ohne** Meldung in der
Konsole. Deshalb wird dieselbe Prüfung dreimal gemacht, in drei Sprachen:

1. `FQ.pruefen()` in der Oberfläche, vor dem Absenden
2. `bilanz_stimmt()` im Gehäuse, vor dem Schreiben (Python und Rust)
3. geschrieben wird erst eine Nebendatei, dann umbenannt

Dazu kommt in VS Code: Geschrieben wird über `WorkspaceEdit`, also greift
**Strg+Z** und die Änderung erscheint im git-Vergleich wie jede andere.

## Prüfen

```bash
python werkstatt/test/pruefe.py                       # Vorlage
python werkstatt/test/pruefe.py ../pfad/zu/folien.js  # und weitere
```

84 Prüfungen gegen echte Dateien, in zwei Durchgängen:

- **`test.html`** — Blockgrenzen, Felder lesen und setzen, mehrzeilige
  Sprechzettel hin und zurück, Umsortieren, zusammengesetzte Werte,
  Maskierungen, Klammern und `push`-Aufrufe in Zeichenketten und
  Kommentaren, reguläre Ausdrücke, kaputte Eingaben, `H.markdown()`.
- **`fern.html`** — das Nachrichtenprotokoll von `kern/vortrag.js`: Die
  Vorlage läuft in einem iframe, der Prüflauf bewegt einen echten
  Mauszeiger darin und sieht nach, ob Umranden, Auswählen und das
  Aufräumen danach stimmen.

Beides läuft im headless Chrome, weil es auf diesem Rechner kein Node gibt —
das Ergebnis landet im DOM und wird per `--dump-dom` zurückgelesen.

Syntax aller `.js`-Dateien:

```bash
python werkzeug/js_pruefen.py
```

Das benutzt das Node, das in VS Code steckt (`ELECTRON_RUN_AS_NODE=1`) —
genauer als Klammern zählen und ohne Installation.
