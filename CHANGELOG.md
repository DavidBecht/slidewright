# Änderungen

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
