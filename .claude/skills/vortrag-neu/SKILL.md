---
name: vortrag-neu
description: Legt einen neuen Vortrag aus der Vorlage an und baut ihn aus einer Quelle auf — Skript, Dokumentation, Produktbeschreibung. Verwenden, wenn eine neue Präsentation entstehen soll; für einzelne Folien in einem bestehenden Vortrag nicht nötig.
---

# Einen neuen Vortrag anlegen

Argument ist das Thema oder der Pfad der Quelle, aus der der Vortrag
entsteht.

Lies zuerst [`docs/vortrag-bauen.md`](../../../docs/vortrag-bauen.md) —
dort stehen das Folienobjekt, das CSS-Vokabular, die Helfer und die Fallen.
Diese Anleitung beschreibt nur den Ablauf darüber.

## 1 · Die Quelle lesen, bevor der Ordner entsteht

Lies die Quelle ganz. Suche parallel nach dem, was dazugehört: Arbeitsblatt,
Übungen, Messdaten, Beispielcode, Datenblatt. Der ISA-Vortrag ist gut
geworden, weil das Arbeitsblatt dabei war — die Zäsur-Folien zeigen auf
seine Aufgaben.

## 2 · Den roten Faden finden, bevor du Folien schreibst

Ein Vortrag braucht **eine Sache, die sich durchzieht**. Beim ISA-Vortrag ist
es ein einziges Maschinenwort: Folie 1 stellt es hin, Folie 2 zerlegt es,
Folie 3 zeigt dasselbe auf x86, Folie 28 findet es in echter
Compiler-Ausgabe wieder.

Leg fest, bevor du anfängst:

- der rote Faden in einem Satz
- vier bis sechs Teile mit Namen, daraus wird die Landkarte
- wo die Zäsuren liegen (alle 15 bis 20 Minuten)
- **welche eine Folie interaktiv ist** — die, die man sich merkt
- welche Behauptungen mit dem echten Werkzeug zu prüfen sind

Lass dir das bestätigen, bevor dreißig Folien entstehen.

## 3 · Anlegen

```bash
cp -r vorlage/ <ordnername>/
```

Als Schwesterordner von `kern/`, sonst stimmen die `../kern/`-Pfade nicht.
In `index.html` nur `<title>` und `<meta name="description">` ändern.

## 4 · Schreiben

`folien.js` neu, `bilder.js` für die Zeichnungen zum Thema, `eigen.css` für
das, was nur dieser Vortrag braucht. Die Vorlage daneben offen lassen: Ihre
neun Folien führen jedes Bauteil vor und erklären es im Sprechzettel.

Zwei Dinge, die den Unterschied machen:

- **Der Sprechzettel ist Teil der Arbeit.** Auf der Folie Stichworte, im
  Sprechzettel die Sätze — inklusive der Stellen, an denen die Quelle
  ungenau oder falsch ist.
- **Zahlen prüfen, nicht ausrechnen.** Jedes Maschinenwort, jeder Messwert
  entsteht mit dem echten Werkzeug. Bei größeren Mengen davon: den Agenten
  `faktenpruefer` holen.

## 5 · README dazu

Aufbau mit Folienzahlen je Abschnitt, woher die Zahlen kommen und wie man sie
nachprüft, was gegenüber der Quelle ergänzt oder korrigiert wurde.

## 6 · Prüfen

Mit `/folie-pruefen`, vollständig. Danach `folien-kritiker` über die
fertigen Folien schauen lassen — der Prüflauf findet, was kaputt ist, nicht
was schlecht ist.

## Bericht

Roter Faden, Gliederung mit Folienzahlen, welche Folie interaktiv ist, was
geprüft wurde und mit welchem Ergebnis, und was du gegenüber der Quelle
geändert hast.
