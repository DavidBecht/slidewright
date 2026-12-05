# Arbeitsblätter

Zu jedem Vortrag macht Slidewright ein **Arbeitsblatt** für die Übung danach:
auf A4 gesetzt, in zwei Fassungen — das Blatt für die Klasse und das
Lösungsblatt mit der Quelle jeder Aufgabe. Beides geht als HTML und als PDF
hinaus.

## Ein Blatt erzeugen

1. Im offenen Vortrag oben **Arbeitsblatt** wählen (oder *Datei →
   Arbeitsblatt …*). Über der Bühne geht die Ansicht des Blatts auf, mit
   dem Umschalter **Blatt | Lösung**.
2. Gibt es noch keins: *Arbeitsblatt aus diesem Vortrag erzeugen …* — oder
   unten im Chat sagen, was darauf soll, etwa „3 Aufgaben, 30 Minuten, mit
   Lückentext und einer Zuordnung“. Solange die Ansicht offen ist, fragt der
   Chat nach dem Blatt, nicht nach der Folie.
3. Das Modell liest den Vortrag, sein README und — wie sonst auch — die
   Unterlagen im Projekt; jedes Lesen steht im Chat. Es probiert jeden
   Entwurf aus und sieht die gesetzten Seiten als Bild, bevor es antwortet.
4. Die Antwort ist eine Karte: neue und geänderte Aufgaben, Befund des
   Satzes, Quellen, der Unterschied in `blatt.js`. **Übernehmen** schreibt,
   vorher entsteht ein Schnappschuss.

Danach änderst du es im Chat wie eine Folie: „Aufgabe 2 kürzer“, „eine
Tabelle statt der Auswahl“, „mehr Platz zum Schreiben“.

## Was auf einem Blatt stehen kann

Oben ein Kopf (Kicker, Titel, Untertitel), **Lernziele** („Ich kann …“) und
auf Wunsch Kästen (*wichtig*, *merke*, *tipp*). Dann die Aufgaben. Jede hat
Titel, Sozialform (Einzel, Partner, Gruppe), Minuten, eine Anleitung — auch
eine längere Fallbeschreibung — und **Teile**, die untereinander stehen
(a, b, c …). Jeder Teil hat einen Typ:

| Typ | was es ist |
| --- | --- |
| `tabelle` | Tabelle mit Lücken in den Zellen |
| `reihenfolge` | Schritte in gemischter Reihenfolge, zu nummerieren |
| `luecken` | Lückentext, mit oder ohne Wortkasten |
| `code` | Quelltext mit Syntaxfarben, mit Lücken oder zum Lesen |
| `auswahl` | eine oder mehrere richtige Antworten ankreuzen |
| `frage` | offene Frage mit Schreiblinien und einer Musterantwort |
| `zuordnen` | Begriffe links, Erklärungen rechts (A, B, C …), auch mit Ablenkern |
| `kasten` | ein *merke*/*tipp*/*wichtig* mitten in der Aufgabe |
| `abbildung` | ein Bauteil als Bild auf Papier (siehe unten) |

Am Ende auf Wunsch **Zum Mitnehmen** (Sätze) und eine **Selbsteinschätzung**
aus den Lernzielen.

### Bauteile auf Papier

Eine Abbildung ist ein Bauteil als Standbild, ohne Bedienung: ein
UML-Klassendiagramm (`klassen`), ein Automat, ein Bitfeld, eine
Speicherkarte, eine Pipeline, ein Zeitstrahl, eine Gitterwelt, ein Netz, ein
Ablauf mit Wartezeiten. `zeigen` sagt, wie weit es aufgebaut ist; fragt die
Aufgabe nach dem Endstand, zeigt das Blatt einen früheren Schritt und das
Lösungsblatt alles (`"loesung": { "zeigen": "ende" }`). Was ein Bauteil
rechnet, ist geprüft — auch auf dem Blatt. Ein Diagramm aus Strichen
(`+---+`, `|…|`) lehnt die Werkstatt ab.

## Die Regeln dahinter

- **Neue Fälle, nicht die Beispiele des Vortrags.** Das Blatt übt mit
  anderen Zahlen, Klassen, Abfragen — sonst schreibt die Klasse nur ab.
  Erlaubt ist ein neuer Fall, wenn seine Lösung aus der genannten Quelle
  folgt. *ausprobieren* meldet „wie im Vortrag“, wenn ein Beispiel gleich
  aussieht.
- **Jede Aufgabe nennt ihre Quelle** („Folie 3“, „skript/k3.md (Zeilen
  10-40)“). Auf dem Lösungsblatt steht sie klein unter der Aufgabe, in der
  Werkstatt als Link, der die Datei an dieser Stelle öffnet.
- **Eine Lösung steht nur an zwei Stellen:** im Feld `loesung` und in einer
  Lücke `[[…]]`. Die Schülerfassung entsteht, indem beides abgezogen wird —
  nicht durch Ausblenden. Eine Lücke behält dabei ihre Länge, beide Fassungen
  brechen gleich um.
- **Seiten setzt der Satz**, umgebrochen wird zwischen zwei Teilen, nie
  mitten in einem (mit Fortsetzungszeile). Eine Aufgabe muss auf eine Seite
  passen.

## Prüfen

Beim Ausprobieren und vor dem Übernehmen setzt die Werkstatt das Blatt und
nennt Befunde: eine Seite, die nur halb voll ist, eine Musterlösung, die
länger ist als ihre Lücke oder ihre Linien, Schrift unter 7 pt, eine Aufgabe
größer als eine Seite. Übernommen wird erst, wenn das Blatt passt.

## Weitergeben

*Veröffentlichen* in der Ansicht des Blatts legt neben die `index.html`:

```
<Vortrag>-arbeitsblatt.html   <Vortrag>-arbeitsblatt.pdf   für die Klasse
<Vortrag>-loesung.html        <Vortrag>-loesung.pdf        für dich
```

Die Schülerfassung wird aus dem geprüften Blatt neu geschrieben, und eine
Gegenprobe sucht jede Lösung darin — steht eine drin, wird nicht
veröffentlicht. Die PDF sind das Druckbild genau dieser HTML-Dateien.

*Bekannte Grenze:* Eine Abbildung mit `zeigen` blendet die späteren Schritte
nur aus. Wer die Schülerdatei in den Entwicklerwerkzeugen des Browsers
bedient, kann den Endstand des Bauteils sehen. Gib im Zweifel das PDF weiter.

## Das Format

Das Blatt liegt als `blatt.js` neben `folien.js` — reine Daten, kein Code:

```js
/* slidewright:blatt 1 */
BLATT.setze({
  "fassung": 2,
  "kopf": { "titel": "Abfragen mit WHERE" },
  "lernziele": ["Ich kann Zeilen mit WHERE filtern."],
  "aufgaben": [{
    "titel": "Wer bleibt übrig?",
    "sozialform": "partner",
    "minuten": 10,
    "quellen": ["Folie 4"],
    "teile": [
      { "typ": "luecken", "text": "Mit [[WHERE]] filtert man Zeilen, mit [[IS NULL]] fehlende Werte." },
      { "typ": "frage", "text": "Warum liefert stadt = NULL nie eine Zeile?", "zeilen": 2,
        "loesung": "Ein Vergleich mit NULL ist unbekannt, und WHERE behält nur wahr." }
    ]
  }]
});
```

Die Werkstatt schreibt die Datei immer genau in dieser Form und prüft sie
beim Schreiben. Von Hand ändern geht, solange die Form bleibt; gesetzt wird
sie von `kern/arbeitsblatt.js` über `blatt.html`, die die Werkstatt beim
ersten Übernehmen anlegt.
