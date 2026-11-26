---
name: bauteil-neu
description: Legt ein neues interaktives Erklärbauteil an — Zeichnung, Bedienung, Demofolie und Prüfung — nach den Hauskonventionen. Verwenden, wenn eine Erklärung etwas braucht, an dem das Publikum drehen kann, und es das noch nicht gibt.
---

# Ein neues Bauteil anlegen

Ein Bauteil ist der Kern dessen, wofür es dieses Projekt gibt: eine
Zeichnung, an der man etwas verstellt und dabei etwas lernt. Der
Befehls-Dekoder und die Q-Learning-Spielwiese sind die Vorbilder.

Argument ist, was das Bauteil erklären soll.

## 1 · Erst nachsehen, ob es das schon gibt

- `kern/helfer.js` — `diagramm`, `bitreihe`, `punktraster`, `plaetze`,
  `landkarte`, `kasten`, `pfeil`
- `kern/stil.css` — besonders `.regler`/`.regel` für Schieberegler
- die `bilder.js` der bestehenden Vorträge

Oft ist das neue Bauteil eine Zusammensetzung aus vorhandenen. Das ist das
bessere Ergebnis.

## 2 · Die eine Frage festlegen

Schreib in einem Satz auf: **Was begreift jemand, wenn er daran dreht, das er
vorher nicht begriffen hat?** Wenn sich das nicht beantworten lässt, ist es
Dekoration — dann lieber eine gute statische Zeichnung.

Gute Bauteile haben einen **Kipppunkt**: eine Stelle, an der das Verhalten
umschlägt. Beim Diskontfaktor der Spielwiese liegt er bei γ ≈ 0,75, wo der
Agent von der kleinen zur großen Belohnung wechselt. Suche den Kipppunkt und
lege die Regler so, dass man ihn findet.

## 3 · Wohin es gehört

**In die Bibliothek `kern/bauteile.js`** (Fahrplan 7), wenn es fachübergreifend
taugt und das Modell es benutzen soll — wie `BAUTEIL.automat`. Dann gilt
zusätzlich:

- eine Definition mit `definiere(name, {…})` zwischen den Markern
  `/* bauteil:name */ … /* /bauteil:name */`: `beschreibung` (Zweck, passt,
  passt nicht, Schritte, Bedienung), `optionen` als JSON Schema (nur Struktur
  — keine Koordinaten, keine freien Farben), `pruefe(o)` für Querbezüge,
  `stufen`, `zeichne`, `stand(wurzel, o, n, spiel)` als reine Funktion von n,
  `bedienen` mit Stoppfunktion, und ein `beispiel` als ganzes Folienobjekt;
- keine id, kein `document.`, keine Timer, kein Netz, kein Zufall;
- eine Demofolie in `galerie/` mit Quelle in deren README;
- `werkstatt/test/pruefe_bauteile.py` und die Fälle in `test.html` erweitern;
- veröffentlichte Optionen nie umbenennen — ein Bruch ist ein neuer Name.

**In die `bilder.js` des Vortrags**, wenn es zum Thema gehört — Gitterwelt,
Registerdatei.

**Nach `kern/helfer.js`** nur, wenn es in jedem Fach vorkommt und es dort
zum dritten Mal gebraucht wird. Harte Regel 1 aus `CLAUDE.md`: Was in `kern/`
steht, tragen alle Vorträge für immer.

## 4 · Bauen

- Liefert HTML-Text zurück, keine DOM-Knoten. Alles SVG im Code, keine
  Bilddatei.
- Jedes ansprechbare Element bekommt eine id oder ein `data-`-Attribut.
- Farben aus `H.F`, nicht selbst gewählt — SVG kann keine CSS-Variablen
  lesen, deshalb gibt es die Tabelle.
- Teile der Zeichnung, die nacheinander erscheinen, bekommen `data-ab="n"`
  **und** `class="ruhig"`, sonst wandern sie herein und das Bild wackelt.
- Bedienelemente kommen in einen Behälter mit `class="kein-klick"`, sonst
  blättert ein Zug am Regler die Folie weiter.
- `start(el)` hängt die Ereignisse ein und gibt eine **Stoppfunktion**
  zurück.
- Den Endzustand zusätzlich in `schritt(el, n)` herstellen, sonst fehlt das
  Bauteil im PDF: Die Druckvorbereitung ruft `start()` und sofort dessen
  Stoppfunktion.
- Jede Abfrage `el.querySelector(...)`, nie `document.querySelector(...)`.

## 5 · Demofolie dazu

Ein Bauteil ohne Folie, die es vorführt, ist unfertig. Die Folie braucht
einen Sprechzettel, der sagt, **welche drei Einstellungen man im Vortrag
zeigt und was dabei zu sehen ist** — so wie Folie 25 des ISA-Vortrags die
Reihenfolge ADD, LDI, RJMP vorgibt.

## 6 · Prüfen

```bash
python werkzeug/vorschau.py <vortrag> --pruefen
python werkzeug/vorschau.py <vortrag> <demofolie>
```

Das Bild ansehen. Mindestens drei Reglerstellungen durchgehen, darunter beide
Enden und den Kipppunkt. Prüfen, dass das Bauteil auch im PDF erscheint.

## Bericht

Was das Bauteil erklärt, welche Frage es beantwortet, wo es liegt, welche
drei Einstellungen man im Vortrag zeigt — und was du geprüft hast.
