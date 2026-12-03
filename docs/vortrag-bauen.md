# Einen Vortrag bauen

Wie ein Slidewright-Vortrag aufgebaut ist — für alle, die Folien von Hand
schreiben, verstehen wollen, was die Werkstatt erzeugt, oder einen Vortrag
ohne Werkstatt weitergeben. **Wer nur loslegen will, liest zuerst
[Erste Schritte](erste-schritte.md).**

Die Werkstatt liest den Abschnitt *Eine Folie* bis *Fallen* dieser Datei
mit, wenn sie das Modell fragt — was hier steht, gilt also für Hand und
Modell gleich.

## Was das ist

Ein Vortrag ist eine **Webseite**: kein PowerPoint, kein Node, kein Build.
Er besteht aus vier kleinen Dateien und dem gemeinsamen `kern/`:

```
mein-vortrag/
  index.html     das Gerüst: lädt kern/ und die drei Dateien darunter
  folien.js      die Folien - das ist die eigentliche Arbeit
  bilder.js      Zeichnungen zum Thema (darf leer sein)
  eigen.css      Klassen, die nur dieser Vortrag braucht (darf leer sein)
  README.md      woher die Zahlen kommen
  mein-vortrag.slidewright   Doppelklick öffnet ihn in Slidewright

kern/            gehört zu Slidewright, wird nie je Vortrag angepasst
  stil.css       Bühne 1280 × 720, Design, wiederkehrende Muster
  vortrag.js     Navigation, Schritte, Übersicht, Sprechzettel, Uhr, Druck
  helfer.js      window.H - Farben, Zeit, Diagramm, Bitreihe, Landkarte …
  bauteile.js    window.BAUTEIL - geprüfte Bauteile zum Drehen
```

**Weitergegeben** wird nicht dieser Ordner, sondern die Datei, die
*Datei → Veröffentlichen* daneben schreibt: `<Vortrag>.html`, eine einzige
Datei mit `kern/` und allem darin. Die läuft per Doppelklick und offline.
Den Arbeitsordner öffnet man mit Slidewright; ohne zeigt die `index.html`
nur einen Hinweis.

## Die eine harte Regel

**An `kern/` wird nichts geändert, um einen einzelnen Vortrag zum Laufen zu
bringen.** Was ein Vortrag braucht, kommt in seine eigenen Dateien. Wenn
dasselbe Muster zum dritten Mal in einer `eigen.css` auftaucht, darf es nach
`kern/stil.css` hinauf — dann aber bewusst und für alle.

Grund: An `kern/` hängen alle Vorträge. Eine Anpassung „nur schnell für diese
eine Folie" bricht später einen anderen.

## Einen neuen Vortrag anlegen

**In der Werkstatt:** *Datei → Neuer Vortrag* (oder „+“ an einem Ordner im
Projektbaum). Es entsteht `vortraege/<Name>` mit einer Titelfolie; den Rest
baut der Chat, oder du schreibst `folien.js` selbst.

**Von Hand**, im geklonten Repository: `vorlage/` neben `kern/` kopieren,
etwa nach `mein-vortrag/`. Die Vorlage lädt `../kern/…`, das stimmt dann.

1. **`index.html`** anpassen: `<title>`, `<meta name="description">`. Sonst
   nichts — besonders der kleine Lader am Dateiende bleibt, der
   `location.search` an jede Skriptdatei weiterreicht. Ohne ihn zeigt die
   Werkstatt nach dem Speichern die alte `folien.js` aus dem Cache.
2. **`folien.js`** neu schreiben. Das ist die eigentliche Arbeit.
3. **`bilder.js`** für die Zeichnungen zum Thema, **`eigen.css`** für die
   Klassen, die nur dieser Vortrag braucht. Beide dürfen leer bleiben.
4. **`README.md`** daneben: Aufbau, woher die Zahlen kommen, was gegenüber
   der Quelle ergänzt wurde.
5. **Durchklicken.** Siehe *Prüfen* weiter unten — das ist kein optionaler
   Schritt.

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

Geprüfte Erklärstücke, an denen das Publikum drehen kann — etwa
`BAUTEIL.automat` (ein endlicher Automat, das Publikum tippt eigene
Eingaben), `BAUTEIL.zeitstrahl` (Ereignisse auf einer Zeitachse; ein
Klick auf zwei zeigt den Abstand) und `BAUTEIL.latenz` (wofür eine
Wartezeit draufgeht: Nachrichten zwischen Beteiligten, ein Regler für die
RTT, Phasen zum Abschalten). Dazu `klassen` (UML aus PlantUML), `bitfeld`,
`pipeline`, `speicherkarte`, `gitterwelt`, `qlernen`, `netz` und `backprop`. Bei `latenz` stehen Ablauf und Dauern auf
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

- **Deutsch**, auch in Bezeichnern und Kommentaren — so sprechen Code und
  Folie dieselbe Sprache.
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
  festgehalten.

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

Durchklicken ist Pflicht, mindestens die komplexen Folien. In der Werkstatt
läuft jeder Vorschlag vorher im **Probelauf** (Chrome ohne Netz): Die Karte
sagt, ob die Folie läuft und auf die Bühne passt. Von Hand:

```bash
python werkzeug/vorschau.py mein-vortrag --pruefen   # misst jede Folie
python werkzeug/vorschau.py mein-vortrag 4           # Folie 4 als PNG
python werkzeug/js_pruefen.py                        # Syntax aller .js
```

`--pruefen` findet, was im Code unsichtbar ist: Folien, die unten aus der
Bühne laufen oder oben über den Titel, leere Folien, fehlende Sprechzettel.
Ein fehlendes `}` lässt die Seite leer, ohne dass etwas in der Konsole steht —
deshalb `js_pruefen.py`.

Im Browser springt `window.VORTRAG.zeige(index, 'ende')` auf eine Folie im
Endzustand (`index` ist nullbasiert, die Anzeige einsbasiert).

## Als PDF

```bash
python werkzeug/pdf_erzeugen.py mein-vortrag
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
