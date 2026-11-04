---
name: folie-pruefen
description: Prüft einen Slidewright-Vortrag vollständig durch — Klammerbilanz, Überstand über die Bühne, leere Folien, fehlende Sprechzettel, PDF — und sieht sich die auffälligen Folien als Bild an. Verwenden nach jeder Änderung an Folien, an bilder.js oder an kern/, und bevor ein Vortrag gehalten oder ausgeliefert wird.
---

# Einen Vortrag durchprüfen

Argument ist der Ordnername des Vortrags, z.B. `01-1_ISA`. Ohne Argument:
alle Ordner neben `kern/`, die eine `index.html` haben.

Arbeite vom Wurzelverzeichnis von Slidewright aus.

## 1 · Klammerbilanz

Zuerst, vor allem anderen. Ein fehlendes `}` macht die Seite weiß, **ohne**
dass etwas in der Konsole steht — die teuerste Falle in diesem Projekt, und
alle weiteren Prüfungen melden dann nur Folgefehler.

Für jede geänderte `.js`-Datei: Strings, Vorlagenliterale und Kommentare
entfernen, dann `(`, `{`, `[` gegen ihre Gegenstücke zählen. Geht die Bilanz
nicht auf, ist hier Schluss — melde die Datei und hör auf.

## 2 · Der Prüflauf

```bash
python werkzeug/vorschau.py <vortrag> --pruefen
```

Lädt die Seite ohne Fenster, baut jede Folie vollständig auf und misst sie.
Gemeldet werden:

- **läuft N px aus der Bühne** — der häufigste Fehler. Die Bühne ist
  1280 × 720 und wächst nicht; was darunter steht, ist am Beamer weg.
- **zeigt nichts an** — fast immer ein Fehler in `start()` oder eine Folie,
  deren Inhalt nur ein Timer herstellt.
- **kein Sprechzettel / keine Materialangabe** — Konvention, kein Defekt,
  aber vor dem Halten zu füllen.

Rückgabewert ist 1, wenn es Befunde gibt.

## 3 · Die auffälligen Folien ansehen

Für jede gemeldete Folie und jede, die du geändert hast:

```bash
python werkzeug/vorschau.py <vortrag> <folie>
python werkzeug/vorschau.py <vortrag> <folie> -s <schritt>
```

Das PNG wirklich öffnen und anschauen. Das ist nicht optional: In diesem
Projekt sind so falsche Registeradressen, überlappende Feldbeschriftungen und
eine im Druck fehlende Kurve aufgefallen, die der Code alle nicht verraten
hat.

## 4 · Schritte rückwärts

Folien mit eigenem `schritt(el, n)` sind die häufigste Fehlerquelle: Die
Funktion muss aus **jedem** Zustand den richtigen herstellen, nicht nur
vorwärts. Prüfe bei solchen Folien einen mittleren Schritt und den letzten.

## 5 · Das PDF

```bash
python werkzeug/pdf_erzeugen.py <vortrag> -o <tempordner>
```

Seitenzahl muss der Folienzahl entsprechen, Seitengröße 960 × 540 pt. Dann
Folien mit `start()` stichprobenartig rastern und ansehen. Was nur ein Timer
herstellt, fehlt im PDF — das ist ein Fehler der Folie: Der Endzustand gehört
zusätzlich in `schritt(el, n)`, wie es Folie 4 der Vorlage vormacht.

## Bericht

Eine Zeile je Befund mit Foliennummer, nach Schwere sortiert, darunter in
zwei Sätzen Umfang und was sauber war. Wenn nichts zu beanstanden ist, nenne
trotzdem, was geprüft wurde — ein leerer Bericht ohne Umfang ist wertlos.

Repariere nichts nebenbei, ohne es zu sagen. Melde erst, dann frag, ob du es
beheben sollst — außer die Aufgabe lautete ausdrücklich auch auf Beheben.
