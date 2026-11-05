# Slidewright Werkstatt für VS Code

Folien eines Slidewright-Vortrags neben dem Code bearbeiten: Live-Vorschau,
Folienliste zum Umsortieren, Textfelder für Titel, Kickerzeile, Einleitung
und Sprechzettel.

## Installieren

```bash
python host/vscode/bauen.py
```

Baut die `.vsix` und installiert sie. Ohne `code` im Pfad gibt das Skript den
Befehl aus, mit dem man sie von Hand installiert. `--entwickeln` kopiert
stattdessen direkt nach `~/.vscode/extensions` — praktisch beim Ändern.

Es braucht **kein Node und kein npm**: Die Erweiterung ist CommonJS ohne
Abhängigkeiten, und eine `.vsix` ist ein ZIP in der OPC-Form, das Python
genauso schreiben kann wie `vsce`.

## Benutzen

Eine `folien.js` öffnen, dann in der Befehlspalette **Slidewright: Werkstatt
öffnen** — oder das Vorschausymbol oben rechts im Editor.

| Befehl | tut |
| --- | --- |
| Slidewright: Werkstatt öffnen | Editor neben dem Code |
| Slidewright: Vortrag prüfen | `werkzeug/vorschau.py --pruefen` im Terminal |
| Slidewright: Vortrag als PDF | `werkzeug/pdf_erzeugen.py` im Terminal |

**Strg+Z wirkt.** Geschrieben wird über `WorkspaceEdit`, nicht am Editor
vorbei — jede Änderung der Werkstatt landet auf demselben Rückgängig-Stapel
wie das Tippen und erscheint im git-Vergleich wie jede andere.

## Was die Werkstatt nicht kann

Nur Felder, die im Quelltext eine einzelne Zeichenkette sind, lassen sich
hier ändern. Ein zusammengesetzter Wert (`'Text ' + variable`) wird angezeigt
und als *nur im Code änderbar* gekennzeichnet — geraten wird nicht.

Inhalt, Animationen und Schritte gehören weiter in `folien.js`. Das ist
Absicht: Der Editor bearbeitet Struktur, keine Pixel.

Beim Umsortieren bleiben Kommentarköpfe zwischen den Folien an ihrer Stelle.
Ob ein Kommentar zur Folie darunter gehört oder einen Abschnitt überschreibt,
lässt sich nur raten.

## Einstellungen

| Einstellung | Standard | wofür |
| --- | --- | --- |
| `slidewright.python` | `python` | womit die Werkzeuge in `werkzeug/` starten |
