# Änderungen

## 0.2.1 — 5. November 2026

**Das Tauri-Gehäuse ist gebaut und gelaufen.** Bisher war es Quelltext, den
nie ein Compiler gesehen hatte.

Auf dem Rechner ist kein Administrator angemeldet, die Visual-Studio-Build-
Tools fallen damit aus. Der Weg führte über MinGW-w64, das sich im
Benutzerordner installieren lässt: Rust 1.99.1, `stable-x86_64-pc-windows-gnu`,
WinLibs mit MSVCRT-Laufzeit. 4,4 MB, Fenster steht, Dienst antwortet.

Dabei kamen zwei Dinge heraus, die beide im Programm bleiben mussten:

- **`windres` zerbricht an „OneDrive - HTL-Rankweil".** Der Pfad geht
  unzitiert an gcc, das `-` wird zur Option. `bauen.py` baut deshalb in
  einen Ordner ohne Leerzeichen und sagt, wohin.
- **Tauris Anwendungsmanifest fällt beim Binden weg**, MinGWs
  Standardmanifest gewinnt. Ohne Gegenmaßnahme wäre die Werkstatt am
  HiDPI-Bildschirm unscharf. `main()` setzt das DPI-Bewusstsein jetzt
  selbst; nachgemessen am laufenden Prozess.

`bauen.py` erkennt beide Werkzeugketten, wählt selbst und nennt die fehlenden
Befehle. Die MSVC-Erkennung fragt `vswhere` nach dem Baustein
`VC.Tools.x86.x64` — ein Visual Studio ohne C++-Arbeitslast hatte sie vorher
fälschlich für einen Linker gehalten.

Offen: der **Installer** (`.msi`/`.exe`-Setup) braucht die Tauri-CLI, und der
Bau gegen **MSVC** ist noch nie gelaufen.

## 0.2.0 — 5. November 2026

Sechs Punkte aus der ersten Benutzung, der Reihe nach.

### Behoben: die Vorschau zeigte die alte Folie

Nach dem Speichern änderte sich die Folie scheinbar nicht. Die Werkstatt lud
`index.html?w=<Zeitstempel>` neu — `folien.js` ist aber eine eigene Anfrage
und kam aus dem Cache. Geschrieben wurde die ganze Zeit richtig.

Die `index.html` eines Vortrags reicht ihre Adresszeile jetzt an ihre
Skriptdateien weiter. Wer eine von Hand aufsetzt, muss den Lader am
Dateiende mitnehmen; `docs/vortrag-bauen.md` sagt das dazu.

### Element wählen: erst zeigen, dann wählen

Zeigen umrandet, was ein Klick treffen würde, Klicken hält es fest. Vorher
klickte man blind — welcher Kasten getroffen wird, sieht man einer Folie
nicht an.

Das Ergebnis steht jetzt **oben rechts im Eigenschaftenfeld** statt als
Einblendung am unteren Rand, von der je nach Fenstergröße nur ein Aufploppen
zu sehen war. Dazu ein Knopf *Im Code*, der die Folie im Editor aufschlägt.

### Sprechzettel in Markdown

`notizen` ist Markdown, gewandelt von `H.markdown()`. In `` `code` `` darf
endlich `<p class="riesig">` stehen statt `&lt;p&gt;`. Eingebettetes HTML
bleibt stehen, und ein Zettel, der mit einem HTML-Blockelement anfängt, geht
unverändert durch — **ältere Vorträge müssen nicht angefasst werden.**

### Sprechzettel unter der Folie

Wie in PowerPoint, mit **N** oder dem Knopf umschaltbar, standardmäßig
sichtbar. Gesetzt wird er im Vortrag und fertig an die Werkstatt geschickt.

### Der Parser kann jetzt mehrzeiligen Text

Dabei kam heraus, dass der Sprechzettel gar nicht änderbar war: Ein langer
Zettel steht im Quelltext als `'…' + '…' + '…'`, und das galt als
zusammengesetzter Wert. Tut es nicht mehr — Zeichenketten, die nur mit `+`
aneinanderhängen, sind ein Text. Beim Zurückschreiben bricht die Werkstatt
ihn wieder um, damit die Datei lesbar bleibt. `'Seite ' + n` bleibt gesperrt.

### Neu: Agent `designer`

Führt das Gestaltungssystem und **ändert** es, im Unterschied zum
`folien-kritiker`, der nur urteilt. Einziger, der `kern/stil.css` anfassen
darf.

### Dazu

- Die Oberfläche steht nur noch **einmal** in `werkstatt/ui/index.html`; das
  VS-Code-Gehäuse liest den Rumpf daraus, statt eine Kopie zu pflegen.
- Neuer Prüfstand `werkstatt/test/fern.html`: bewegt einen echten
  Mauszeiger über eine Folie im iframe und prüft das Nachrichtenprotokoll.
  **84 Prüfungen** insgesamt, vorher 49.
- `script/vorträge/gemeinsam/` im MegaCard-Repository ist auf den Stand von
  `kern/` gezogen. Der ISA-Vortrag lief vorher auf einer älteren Kopie ohne
  Fernsteuerung und ließ sich darum nicht in der Werkstatt öffnen.

## 0.1.0 — 5. November 2026

Die erste Fassung mit Editor. Vorher gab es nur das Format und die
Werkzeuge auf der Kommandozeile.

### Neu: die Werkstatt

Folien neben dem Code bearbeiten — Live-Vorschau, Folienliste zum
Umsortieren, Textfelder für Titel, Kickerzeile, Einleitung, Sprechzettel und
Material.

Drei Gehäuse auf **einer** Oberfläche, die ihr Gehäuse nicht kennt:

| Gehäuse | Stand |
| --- | --- |
| **VS Code** (`host/vscode`) | läuft; `.vsix` ohne npm gepackt, Schreiben über `WorkspaceEdit`, also wirkt Strg+Z |
| **lokal** (`host/lokal`) | läuft; Python-Dienst plus Fenster ohne Adresszeile, braucht nur Python |
| **Tauri** (`host/tauri`) | Quelltext vollständig, **Bau noch ungeprüft** — auf dem Entwicklungsrechner ist kein Rust installiert |

### Neu: Fernsteuerung im Vortrag

`kern/vortrag.js` lässt sich über `postMessage` von außen bedienen und meldet
seinen Stand zurück. Das braucht die Werkstatt — und später die
Referentenansicht, weshalb es zum Vortrag gehört und nicht zum Werkzeug.

### Neu: Werkzeuge

| | |
| --- | --- |
| `werkzeug/js_pruefen.py` | Syntax aller `.js`, mit dem Node aus VS Code — kein Node zu installieren |
| `werkstatt/test/pruefe.py` | 49 Prüfungen für den Parser, im headless Chrome |

### Sicherheit gegen die weiße Seite

Ein fehlendes `}` macht eine Folienseite weiß, ohne Meldung in der Konsole.
Dieselbe Prüfung steht deshalb dreimal da — JavaScript, Python, Rust — und
geschrieben wird immer erst eine Nebendatei, dann umbenannt.

Der Parser erkennt reguläre Ausdrücke: Ein `/['"]/` im Quelltext sah vorher
wie der Anfang einer Zeichenkette aus, womit eine gültige `folien.js`
abgelehnt worden wäre.

### Grenzen, bewusst gezogen

- Nur Felder, die eine **einzelne Zeichenkette** sind, lassen sich ändern.
  Zusammengesetzte Werte werden angezeigt und als *nur im Code änderbar*
  gekennzeichnet — geraten wird nicht.
- Beim Umsortieren bleiben Kommentarköpfe zwischen den Folien stehen.
- Inhalt, Zeichnungen, Animationen und Schritte gehören weiter in
  `folien.js`. Der Editor bearbeitet Struktur, keine Pixel.
