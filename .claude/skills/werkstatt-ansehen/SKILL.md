---
name: werkstatt-ansehen
description: Startet die Werkstatt im lokalen Gehäuse ohne Fenster, nimmt die Oberfläche als PNG auf, prüft die Konsole und die Gehäuse-Tests, und sieht sich das Bild an. Verwenden nach jeder Änderung an werkstatt/ui/ (CSS, Markup, werkstatt.js) oder an host/lokal/, und bevor eine Oberflächenänderung als fertig gilt.
---

# Die Werkstatt ansehen

Das Gegenstück zu `/folie-pruefen`: Dort geht es um die Folien, hier um die
Oberfläche drumherum. Dieselbe Regel gilt — **das Bild wurde angesehen, nicht
„sollte passen“**.

Argument ist der Vortrag, mit dem die Werkstatt geöffnet wird. Ohne Argument:
`vorlage`. Arbeite vom Wurzelverzeichnis von Slidewright aus.

## 1 · Syntax

```bash
python werkzeug/js_pruefen.py
```

Zuerst. Ein fehlendes `}` in `werkstatt.js` macht die Werkstatt weiß, und
jedes Bild danach zeigt nur den Folgefehler. Meldet es eine Datei, ist hier
Schluss.

## 2 · Das Bild

```bash
python werkzeug/werkstatt_bild.py <vortrag> -g 1600x950 -g 1100x700
```

Startet `host/lokal/werkstatt.py --kein-fenster`, liest Adresse und Token
aus der Ausgabe, nimmt die Oberfläche je Größe als PNG auf und beendet den
Dienst. Die zwei Größen sind Absicht: Ein breites Fenster zeigt das
Zielbild, ein schmales zeigt, was abgeschnitten oder umgebrochen wird.

Rückgabewert 1 heißt: **Die Seite hat in die Konsole geschrieben.** Die
Werkstatt schreibt im Normalfall nichts — jede Zeile dort ist ein Befund.
Das Token des Dienstes wird in der Ausgabe geschwärzt; gib es auch sonst
nirgends weiter.

Starte den Dienst **nicht** von Hand im Hintergrund, um danach selbst Chrome
zu rufen — das Werkzeug räumt auf, ein vergessener Dienst nicht.

## 3 · Ansehen

Jedes PNG mit dem Read-Werkzeug öffnen. Worauf achten:

- **Etwas leer, wo etwas sein sollte?** Weiße oder schwarze Bühne,
  leere Folienliste, leere Felder — meist ein Fehler in `werkstatt.js`,
  den die Konsole aus Schritt 2 schon genannt hat.
- **Etwas sichtbar, das nicht da sein sollte?** Leere Pillen, Reste von
  ausgeblendeten Elementen, Meldungen im Ruhezustand.
- **Hält sich die Gestaltung an `CLAUDE.md` → „Wie die Oberfläche aussehen
  soll“?** Orange nur in der Bedienung, Violett nur auf der Folie, keine
  Schrift unter 11 px, Zustand nie nur durch Farbe.
- **Im schmalen Bild:** Läuft etwas aus dem Fenster, überlappt etwas,
  wird Text abgeschnitten, den man braucht?

Die Startseite ohne Projekt: `python werkzeug/werkstatt_bild.py --start`.

Ist eine bestimmte Ansicht betroffen (Verlauf, Schlüsselblatt, Chat-Reiter),
die beim Start nicht offen ist, sag das im Bericht — das Werkzeug zeigt nur
den Startzustand.

## 4 · Das Gehäuse

Wurde `host/lokal/` berührt:

```bash
python host/lokal/pruefe_unterlagen.py
python host/lokal/pruefe_verlauf.py
python host/lokal/pruefe_dienst.py
```

Wurde nur `werkstatt/ui/` berührt, reicht `pruefe_dienst.py`.

Wurde die KI-Schleife berührt — `werkstatt/ki/`, der Chat in
`werkstatt.js`, `host/lokal/ki.py`, die Proben im Dienst oder die
Fernsteuerung in `kern/vortrag.js`:

```bash
python host/lokal/pruefe_ki.py
python host/lokal/pruefe_ki_abo.py
python werkstatt/test/pruefe_ki_oberflaeche.py
```

Wurde die Auswahl oder die Felder rechts berührt:

```bash
python werkstatt/test/pruefe_auswahl.py
```

Wurden Projekte, Startseite oder die Auslieferung berührt:

```bash
python host/lokal/pruefe_projekte.py
python werkstatt/test/pruefe_projekte_oberflaeche.py
```

Wurde das Band unten oder die Anordnung berührt:

```bash
python werkstatt/test/pruefe_leiste.py
```

Der zweite der KI-Prüfungen steuert die echte Oberfläche mit einem nachgebauten SDK und
enthält die Angriffe, die schon einmal durchkamen (Schreiben beim
Anzeigen, Daten wegschicken, Code hinter dem Folienblock). Schlägt einer
davon an, ist das ein Befund der höchsten Stufe.

## 4a · Abdeckung (vor dem Abschluss einer Arbeit)

```bash
python werkzeug/abdeckung.py --zeilen
```

Lässt alle Prüfungen laufen und misst, welche Zeilen dabei nie liefen.
Liegt eine Datei unter ihrem Ziel oder ist neuer Code nie gelaufen: Test
dazu schreiben, nicht das Ziel senken.

## 5 · Die eingefrorenen Gehäuse

VS Code und Tauri lesen dieselbe `werkstatt/ui/index.html`. Sie lassen sich
hier nicht headless prüfen. Wurden ids in `index.html` geändert oder
entfernt, ist das ein Befund — `werkstatt.js` und das VS-Code-Gehäuse hängen
daran. Vor einem Release: einmal von Hand öffnen und ansehen, und das im
Bericht als offen vermerken.

## Bericht

Je Größe ein Satz, was zu sehen ist, dann die Befunde nach Schwere — mit dem
Bild als Beleg. Danach, was geprüft wurde (Syntax, Konsole, Gehäuse-Tests)
und was nicht (Ansichten außer dem Startzustand, VS Code, Tauri). Nenne die
PNG-Pfade vollständig.

Repariere nichts nebenbei, ohne es zu sagen.
