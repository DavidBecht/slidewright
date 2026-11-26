# Einen Vortrag bauen

Anleitung für Claude-Instanzen und Menschen. **Wer eine Präsentation bauen
soll, liest diese Datei zuerst und schaut dann in `vorlage/`.**

Die Produktsicht — woran wir hier arbeiten, mit welchen Agenten — steht in
[`../CLAUDE.md`](../CLAUDE.md).

## Was das ist

Ein Gerüst für animierte Präsentationen, die **Webseiten** sind. Kein
PowerPoint, kein Node, kein Build, keine Abhängigkeit außer zwei
Google-Schriften. Doppelklick auf `index.html` genügt, offline läuft es auch
(dann greifen Segoe UI und Consolas).

Entstanden aus zwei Vorträgen, die beide produktiv gehalten werden:

| Vortrag | Pfad | was man dort abschauen kann |
| --- | --- | --- |
| Reinforcement Learning, 58 Folien | `../../dsai-4hif-skriptum/rl/script/vortrag/` | gemessene Kurven, echtes Q-Learning im Browser, Videoeinbindung |
| Instruction Set Architecture, 31 Folien | `../../../MegaCard/script/vorträge/01-1_ISA/` | Bitfelder, interaktiver Befehls-Dekoder, geprüfte Maschinenworte |

Beide laufen noch auf ihrer eigenen Kopie des Gerüsts. **Neue Vorträge
entstehen hier.**

```
Slidewright/
  CLAUDE.md          diese Datei
  README.md          dasselbe für Menschen, kürzer
  kern/              wird NIE je Vortrag angepasst
    stil.css         Design, Bühne, wiederkehrende Muster
    vortrag.js       Navigation, Schritte, Übersicht, Sprechzettel, Uhr, Druck
    helfer.js        window.H — Farben, Zeit, Diagramm, Bitreihe, Landkarte …
  vorlage/           lauffähiger Beispielvortrag, 9 Folien
    index.html  folien.js  bilder.js  eigen.css
  pdf_erzeugen.py    druckt Vorträge als PDF, ohne Browserfenster
```

## Die eine harte Regel

**An `kern/` wird nichts geändert, um einen einzelnen Vortrag zum Laufen zu
bringen.** Was ein Vortrag braucht, kommt in seine eigenen vier Dateien. Wenn
dasselbe Muster zum dritten Mal in einer `eigen.css` auftaucht, darf es nach
`kern/stil.css` hinauf — dann aber bewusst und für alle.

Grund: An `kern/` hängen alle Vorträge. Eine Anpassung „nur schnell für diese
eine Folie" bricht später einen anderen.

## Einen neuen Vortrag anlegen

1. **`vorlage/` kopieren**, als Schwesterordner von `kern/`:
   `cp -r vorlage/ 03_zustandsautomaten/`
   Die Pfade `../kern/…` in der `index.html` stimmen dann weiter.
   Soll der Vortrag in einem anderen Repository liegen, wandert `kern/` mit —
   ein Vortragsordner allein ist nicht lauffähig.
2. **`index.html`** anpassen: `<title>`, `<meta name="description">`. Sonst
   nichts; die Pfeilspitzen und das Gerüst bleiben, wie sie sind — besonders
   der kleine Lader am Dateiende, der `location.search` an jede Skriptdatei
   weiterreicht. Ohne ihn zeigt die Werkstatt nach dem Speichern die alte
   `folien.js` aus dem Cache.
3. **`folien.js`** neu schreiben. Das ist die eigentliche Arbeit.
4. **`bilder.js`** für die Zeichnungen zum Thema, **`eigen.css`** für die
   Klassen, die nur dieser Vortrag braucht. Beide dürfen leer bleiben.
5. **`README.md`** daneben: Aufbau, woher die Zahlen kommen, was gegenüber der
   Quelle ergänzt wurde.
6. **Im Browser durchklicken.** Siehe *Prüfen* weiter unten — das ist kein
   optionaler Schritt.

## Eine Folie

```js
folien.push({
  akt: 'Teil 2 · CISC und RISC',    // Beschriftung links unten, gruppiert die Übersicht
  karte: karte('cisc'),             // Landkarte oben rechts (Funktion oder HTML), optional
  kicker: 'Die Grundsatzfrage',     // Kleinzeile über dem Titel
  titel: 'Wie viel soll ein Befehl können?',
  lead: 'Ein Satz darunter.',
  inhalt: '<div class="buehnenbild">…</div>',   // Text ODER Funktion
  fuss: 'Quelle, klein und grau',
  notizen: 'Was gesagt wird. **Markdown.**',    // Sprechzettel, Taste N
  material: 'woher es kommt',                   // steht unter dem Sprechzettel
  kurz: 'Titelfolie',               // Name in der Übersicht, wenn es keinen titel gibt
  klasse: 'nacht mitte',            // nacht = dunkel, mitte = zentriert
  schritte: 3,                      // nur nötig, wenn mehr Klicks als data-ab verrät
  start: function (el) { … },       // beim Aufschlagen; gibt eine Stoppfunktion zurück
  schritt: function (el, n) { … }   // bei jedem Klick
});
```

Pflicht ist nichts. `data-ab="n"` an einem Element heißt: erscheint ab Klick
*n*. **Die Zahl der Schritte zählt die Engine selbst** aus dem höchsten
`data-ab`; `schritte` erhöht sie nur, wenn eine Folie Klicks braucht, die
`data-ab` nicht verrät.

### Der Sprechzettel ist Markdown

`notizen` wird von `H.markdown()` gesetzt. Es kann wenig, und das mit
Absicht: Absätze durch Leerzeilen, `#` bis `###`, `-` und `1.` für Listen,
`>` für Zitate, `**fett**`, `*kursiv*`, `` `code` `` und `[Text](Adresse)`.
HTML dazwischen bleibt stehen, `<kbd>N</kbd>` schreibt man also weiter so.

In `` `code` `` darf endlich `<p class="riesig">` stehen statt `&lt;p&gt;` —
dort wird maskiert, sonst nirgends.

Mehrere Absätze im Quelltext:

```js
notizen: '**So ist das gebaut:** `klasse: "nacht"` macht die Folie dunkel.\n\n' +
  'Zweiter Absatz. Die Werkstatt zeigt das als ein Textfeld und schreibt ' +
  'es auch wieder so zurück.',
```

**Alte Zettel bleiben.** Fängt der Text mit einem HTML-Blockelement an
(`<p>`, `<ul>`, `<div>` …), geht er unverändert durch. Ein Vortrag, dessen
Sprechzettel in HTML geschrieben sind, muss nicht angefasst werden.

`window.VORTRAG_DAUER = 50;` am Anfang der Datei stellt die Uhr.

## Was `kern/stil.css` schon kann

Erst hier nachsehen, bevor etwas Neues in `eigen.css` geschrieben wird.

**Aufbau** `.buehnenbild` (füllt den Platz unter dem Kopf, zentriert) ·
`.buehnenbild.mittig` (Spalte statt Zeile) · `.spalten.zwei/.drei/.vier/.fuenf`

**Text** `.riesig` `.gross` `.lead` `.kicker` `.fuss` `.fest` (Monospace) ·
`.hervor` `.gut` `.schlecht` `.warn` · `<mark>`

**Bausteine** `.karte` (+ `.betont`, `.gut-rand`, `.schlecht-rand`, darin
`.nummer`, `h3`, `p`, `p.bsp`) · `.vokabel` in `.vokabelliste` ·
`.merkzeile` in `.merkliste` · `.erklaerzeile` · `.vzeile` in
`.vergleichstabelle` (+ `.vkopf`, `.hebt`) · `.station` in `.kette` ·
`.zahlkarte` mit `.zahlgross` · `.zaesur` mit `.aufgabe` · `.dreierliste` ·
`.videokarte` · `.regel` in `.regler` · `pre.code` (+ `.mini`, `.klein`,
`.gross-code`; darin `.kom .schl .zahl .txt .reg`) · `.formel` · `.zeitknopf`

**Zeichnungen** `.kurve` zeichnet sich selbst, sobald sie `.gezeichnet`
bekommt (`H.zeichne(el)`) · `.ruhig` an einem `[data-ab]` blendet ein, ohne
zu verschieben

## Was `window.H` kann (`kern/helfer.js`)

| Aufruf | wofür |
| --- | --- |
| `H.F` | die Farben als Hex — SVG kann keine CSS-Variablen lesen |
| `H.weich(farbe)` | der blasse Ton zu einer Signalfarbe |
| `H.folge([{bei, tu}])` · `H.takt(ms, tu)` · `H.stoppAlle([…])` | Zeitsteuerung, alle geben eine Stoppfunktion zurück |
| `H.zaehle(el, a, b, dauer)` | Zahl hochzählen |
| `H.neu(el)` · `H.einmal(el, name, tu)` | etwas genau einmal je Aufbau tun |
| `H.kasten({x, y, b, h, text, unter, rand, …})` | beschriftetes Rechteck |
| `H.pfeil(x1, y1, x2, y2, farbe, 'p')` | Pfeil mit Spitze |
| `H.diagramm({xMax, yMax, reihen, yTicks, …})` | Liniendiagramm |
| `H.zeichne(el, id)` · `H.loescheKurven(el)` | Kurven laufen lassen |
| `H.punktraster(n, spalten, farbe)` | n Punkte — zwei Zahlen vergleichen |
| `H.plaetze(n, {…})` · `H.faerbe(el, wahl, farbe)` | Reihe gleicher Felder, einzeln einfärbbar |
| `H.bitreihe(werte, {felder, nummern})` | Kästchenreihe mit Feldklammern |
| `H.landkarte(teile, aktiv)` | die kleine Karte oben rechts |
| `H.videokarte({id, titel, quelle})` | YouTube, öffnet einen neuen Tab |

## Bauteile (`kern/bauteile.js`)

Geprüfte Erklärstücke, an denen das Publikum drehen kann:
`BAUTEIL.automat` (ein endlicher Automat, das Publikum tippt eigene
Eingaben), `BAUTEIL.zeitstrahl` (Ereignisse auf einer Zeitachse; ein
Klick auf zwei zeigt den Abstand) und `BAUTEIL.latenz` (wofür eine
Wartezeit draufgeht: Nachrichten zwischen Beteiligten, ein Regler für die
RTT, Phasen zum Abschalten). Bei `latenz` stehen Ablauf und Dauern auf
der Folie, das Bauteil kennt kein Protokoll: eine Dauer, die von der RTT
abhängt, ist `faktor`; eine feste `dauer` braucht `quelle`, sonst zeigt
die Folie einen Befund. Ein Reglerwert ohne Quelle steht als „angenommen“
auf der Folie. Eine Folie setzt eines mit `inhalt:
function () { return BAUTEIL.automat({…}); }` ein und verdrahtet es mit
`start: BAUTEIL.start` und `schritt: BAUTEIL.schritt`; die Schritte zählt
das Bauteil selbst. Was jedes kann, steht in seiner Definition, Beispiele
in `galerie/`. Zahlen rechnet das Bauteil aus (Urteil, Abstände); mit
`belege` prüft es Angaben aus dem Material nach.

In der Werkstatt legt der Knopf neben „+“ im Folienbaum eine Folie mit
dem Beispiel eines Bauteils an — ohne Modell, zum Anpassen.

## Konventionen

- **Deutsch**, auch in Bezeichnern und Kommentaren. Das passt zum übrigen
  Code der HTL und liest sich im Unterricht besser.
- **Keine einzige Bilddatei.** Alles SVG im Code. Dann bleibt es am Beamer
  scharf, und ein Vortrag als eine Datei hat samt `kern/` rund 165 KB.
- **Der Sprechzettel ist Teil der Arbeit**, nicht Beiwerk. Dort steht, was
  gesagt wird, inklusive der Stellen, an denen die Quelle ungenau ist. Auf der
  Folie stehen Stichworte, im Sprechzettel die Sätze.
- **Zäsur-Folien** alle 15 bis 20 Minuten: dunkel, zentriert, „Jetzt seid ihr
  dran". Welche Aufgabe gemeint ist, steht im Sprechzettel — dann funktioniert
  der Vortrag auch ohne das Übungsmaterial.
- **Sparsam mit Schritten.** Zwei Tabellenzeilen dürfen sich einen Klick
  teilen. Zehn Klicks für eine Tabelle langweilen.
- **Zahlen nachprüfen, nicht ausrechnen.** Wo ein Vortrag Zahlen,
  Maschinenworte oder Messwerte zeigt, werden sie mit dem echten Werkzeug
  erzeugt (Compiler, Disassembler, Messskript) und die Prüfung im README
  festgehalten. Der ISA-Vortrag macht das vor.

## Fallen, die schon zugeschnappt sind

- **`schritt(el, n)` muss aus jedem Zustand den richtigen herstellen** — erst
  alles zurücksetzen, dann den Stand für *n* aufbauen. Sonst stimmt es beim
  Zurückblättern nicht und im PDF auch nicht.
- **`start()` muss aufräumen.** Was es zurückgibt, wird beim Verlassen
  aufgerufen. Ohne Stoppfunktion läuft ein `setInterval` den ganzen Vortrag
  weiter.
- **Bedienelemente brauchen `class="kein-klick"`** am Behälter. Ein Klick
  irgendwo auf der Bühne blättert weiter; ein Zug am Schieberegler, der
  außerhalb losgelassen wird, erzeugt genau so einen Klick.
- **Mehrere Folien dürfen dieselben SVG-ids tragen** (`zelle-0`, `reg-24`).
  Das ist geduldet, aber **jede Abfrage muss `el.querySelector(...)` sein**,
  nie `document.querySelector(...)`.
- **Umlaute**: in `folien.js` als echte Zeichen (die Datei ist UTF-8), in
  SVG-Text ebenso. Nicht „ae" schreiben — das sieht man am Beamer.
  In *Kommentaren* ist ASCII üblich, das ist Geschmackssache und harmlos.
- **`.ruhig`** an Zeichnungsteilen mit `data-ab`, sonst wandern Kästen beim
  Einblenden herein und das Bild wackelt.
- **Die Bühne ist 1280 × 720 und wächst nicht.** Kopf (kicker + titel + lead)
  kostet etwa 150 px, Polster oben und unten 114 px. Für das Bild bleiben rund
  450 px. Was nicht passt, wird unten abgeschnitten — das sieht man nur im
  Browser, nicht im Code.

## Prüfen

Durchklicken ist Pflicht, mindestens die komplexen Folien. **Claudes
Chrome-Erweiterung öffnet keine `file://`-Adressen**, deshalb:

```bash
python -m http.server 8731 --bind 127.0.0.1     # im Ordner über dem Vortrag
# dann http://127.0.0.1:8731/<vortrag>/index.html
```

Ohne Pipe starten — ein `| head` bringt den Server beim ersten Puffer um.

Im Browser springt `window.VORTRAG.zeige(index, 'ende')` auf eine Folie im
Endzustand (`index` ist nullbasiert, die Anzeige einsbasiert). Nach einer
Dateiänderung mit `location.replace(url + '?v=' + Date.now())` neu laden,
sonst liefert der Cache die alte Datei.

Ohne Browser hilft wenigstens eine Klammerbilanz je `.js`-Datei — ein
fehlendes `}` lässt die Seite leer, ohne dass etwas in der Konsole steht.

## Als PDF

```bash
python werkzeug/pdf_erzeugen.py              # alle Vorträge in diesem Ordner
python werkzeug/pdf_erzeugen.py 01-1_ISA     # nur einer
```

Startet Chrome oder Edge ohne Fenster, eine Folie pro Seite, 1280 × 720.
Im Browser tut es `Strg+P` genauso.

Damit das vollständig wird, baut `vortrag.js` vorher **jede** Folie einmal auf
— im Browser bei `beforeprint`, von der Kommandozeile über `?druck` an der
Adresse. Dabei wird `start()` aufgerufen und seine Stoppfunktion sofort
danach, und `schritt(el, n)` einmal mit dem letzten Schritt.

**Daraus folgt eine Falle:** Was erst ein Timer aus `start()` herstellt, ist
im PDF nicht da — die Stoppfunktion räumt den Timer ja weg. Wer eine
verzögerte Animation braucht, stellt den Endzustand zusätzlich in
`schritt(el, n)` her. Folie 4 der Vorlage macht genau das vor.
