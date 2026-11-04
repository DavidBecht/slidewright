# CLAUDE.md — Slidewright

Produktsicht. Wer hier arbeitet, liest diese Datei zuerst.

**Wer nur einen Vortrag bauen will, ist hier falsch** — das steht in
[`docs/vortrag-bauen.md`](docs/vortrag-bauen.md).

---

## Worum es geht

Slidewright macht **Erklärungen, an denen man drehen kann**. Das Werkstück ist
nicht die Folie, sondern eine laufende, parametrisierte Erklärung: der
Befehls-Dekoder, an dem man das Zielregister schiebt und die Bits wandern
sieht; die Lernkurve, deren Diskontfaktor man verstellt.

Das ist **kein KI-Präsentationswerkzeug**. In dieser Arena stehen Gamma,
Canva und Copilot mit Budgets, gegen die niemand anschreibt. Unsere Arena ist
schmaler und leerer: *komplizierte technische Dinge so erklären, dass das
Publikum sie selbst ausprobieren kann.*

**Zielgruppe in dieser Reihenfolge:** Developer Education und DevRel,
technisches Produktmarketing, danach erst Lehre. Lehre ist der Beweis, nicht
der Markt — die Vorträge aus dem Unterricht sind die Galerie, mit der das
Produkt verkauft wird.

**Geschäftsform:** offener Kern, bezahlte Werkstatt. `kern/` ist das Format
und bleibt frei; Geld verdienen die Werkstatt (Editor, KI-Schleife,
Vorschau), die Bauteilbibliothek und gehostete Erklärstücke mit
Nutzungszahlen.

Daraus folgen die Entscheidungen weiter unten. Wenn eine Aufgabe dieser
Richtung widerspricht, ist das ein Grund nachzufragen, nicht sie trotzdem zu
bauen.

## Die fünf harten Regeln

1. **`kern/` wird nie für einen einzelnen Vortrag oder Kunden geändert.** Was
   dort steht, tragen alle. Ein Muster darf nach `kern/` aufsteigen, wenn es
   zum dritten Mal in einer `eigen.css` auftaucht — bewusst und für alle.
2. **Die Präsentation bleibt eine statische Seite.** Doppelklick, kein Build,
   offline lauffähig. Werkzeug und Vortrag sind getrennte Dateien: Was einen
   API-Schlüssel oder einen lokalen Dienst braucht, kommt in `werkstatt.html`,
   nie in `index.html`.
3. **Kein API-Schlüssel im Repository, keiner im veröffentlichten Artefakt.**
   Der Schlüssel gehört dem Nutzer und lebt außerhalb des Projekts.
4. **Der Editor bearbeitet Struktur, keine Pixel.** Jede Aktion muss sich in
   einem Token des bestehenden Vokabulars ausdrücken lassen — Spalte, Schritt,
   Rahmen, Farbe. Kein freies Positionieren. Sobald der erste frei ziehbare
   Kasten drin ist, haben wir PowerPoint nachgebaut, inklusive der Folien, die
   aussehen wie PowerPoint.
5. **Zahlen werden geprüft, nicht ausgerechnet.** Was eine Folie behauptet —
   ein Opcode, eine Messkurve, eine Laufzeit — entsteht mit dem echten
   Werkzeug, und die Prüfung steht im README des Vortrags. Das ist der
   Unterschied zu allem, was aus einem Promptfenster fällt.

## Aufbau

```
kern/              das Format. Frei, stabil, von allen benutzt.
  stil.css         Bühne 1280 × 720, Design, wiederkehrende Muster
  vortrag.js       Navigation, Schritte, Sprechzettel, Uhr, Druck, Prüfbefund
  helfer.js        window.H — Farben, Zeit, Diagramm, Bitreihe, Landkarte
vorlage/           lauffähiger Beispielvortrag, zeigt jedes Bauteil einmal
werkzeug/
  pdf_erzeugen.py  Vortrag als PDF, headless
  vorschau.py      Folie als PNG, und --pruefen misst jede Folie
docs/
  vortrag-bauen.md die Anleitung zum Bauen eines Vortrags
.claude/
  agents/          die Rollen, siehe unten
  skills/          die wiederkehrenden Abläufe
```

## Qualitätslatte

Bevor etwas als fertig gilt:

- `python werkzeug/vorschau.py <vortrag> --pruefen` läuft ohne Befund.
  Das misst, was im Code unsichtbar ist: Folien, die unten aus der Bühne
  laufen, leere Folien, fehlende Sprechzettel.
- Klammerbilanz je geänderter `.js`-Datei stimmt. Ein fehlendes `}` macht die
  Seite weiß, **ohne** Meldung in der Konsole — das ist die teuerste Falle im
  Projekt.
- Die geänderte Folie wurde als PNG angesehen. Nicht „sollte passen".
- Deutsch, auch in Bezeichnern. Keine Bilddateien, alles SVG im Code.

## Arbeitsweise

**Der Normalfall braucht keinen Agenten.** Eine Folie ändern, ein Bauteil
bauen, einen Fehler suchen: direkt machen. Ein Unteragent startet ohne
Kontext und muss sich alles neu erarbeiten; das kostet mehr, als es bringt.

Einen Agenten holen, wenn eines zutrifft:

- Die Aufgabe hat eine **Entscheidung** vor der Umsetzung, die man falsch
  treffen kann → `architekt`
- Es geht um **Umfang** statt Umsetzung → `product-owner`
- Es ist eine **unabhängige Prüfung** mit frischem Blick → `folien-kritiker`,
  `faktenpruefer`, `sicherheits-pruefer`
- Mehrere **unabhängige** Stücke lassen sich parallel bauen → mehrere
  `entwickler` in eigenen Worktrees

### Die Rollen

| Agent | wofür | wann |
| --- | --- | --- |
| `architekt` | Entwurf vor Code. Liest, plant, schreibt nichts. | Vor allem, was `kern/` oder ein Format berührt |
| `product-owner` | Umfang, Reihenfolge, Nein sagen | Wenn eine Idee größer wirkt als ihr Nutzen |
| `entwickler` | Baut ein abgegrenztes Stück fertig | Nur für parallele, unabhängige Arbeit |
| `render-tester` | Rendert und misst: läuft es, passt es, druckt es | Nach jeder Änderung an Folien oder `kern/` |
| `folien-kritiker` | Sieht sich das Bild an und sagt, ob es gut ist | Vor dem Zeigen; bei allem, was ein Kunde sieht |
| `faktenpruefer` | Prüft Behauptungen mit dem echten Werkzeug nach | Bei jeder Zahl, jedem Opcode, jeder Messung |
| `sicherheits-pruefer` | Schlüssel, Schreibzugriffe, veröffentlichtes Artefakt | Vor jedem Release der Werkstatt |

Die vollständigen Anweisungen stehen in `.claude/agents/`.

### Die Abläufe

| Skill | tut |
| --- | --- |
| `/folie-pruefen` | rendert und misst einen Vortrag, meldet Befunde |
| `/bauteil-neu` | legt ein neues interaktives Bauteil samt Demofolie an |
| `/vortrag-neu` | legt einen Vortrag aus der Vorlage an |

## Fahrplan

Die Reihenfolge ist nach Nutzen pro Aufwand sortiert, nicht nach Reiz.

**1 · Was das Vortragen besser macht.** Referentenansicht auf dem zweiten
Bildschirm, Zeichnen auf der Folie während des Vortrags, Korrekturspur
(Taste drücken, wenn eine Stelle im echten Unterricht nicht gezündet hat).
Billig, sofort spürbar, unabhängig von allem anderen.

**2 · Live-Vorschau mit Klick-zur-Zeile.** Als VS-Code-Panel oder als lokale
Python-Werkstatt. Ab hier fühlt sich das Schreiben wie ein Editor an. Das
Gehäuse ist eine offene Architekturfrage — `architekt` fragen, bevor Code
entsteht.

**3 · Eigenschaftenfeld.** Element anklicken, rechts Spalte / Schritt /
Rahmen / Text ändern, zurückschreiben. Siehe harte Regel 4.

**4 · Die KI-Schleife.** Auswahl plus Anweisung, Antwort als vollständiges
Folienobjekt, Validierung im versteckten iframe **vor** dem Schreiben, Diff,
dann speichern. Schlüssel vom Nutzer, nie von uns.

**5 · Bauteilbibliothek.** Das, was verkauft wird: Zustandsautomat,
Netzwerkanfrage mit Latenz, Indexvergleich, Speicherlayout, Zeitstrahl. Jedes
mit Demofolie und Prüfung.

Noch nicht entschieden: Gehäuse für Stufe 2 (VS Code / lokales Python /
Tauri), Lizenzgrenze zwischen `kern/` und Werkstatt, Hosting.

## Was im Weg steht

- **Das Zurückschreiben** ist das eigentliche Problem jedes Editors, nicht die
  Oberfläche. Einheit der Bearbeitung ist das **Folienobjekt**, nicht der
  DOM-Knoten: Das Modell bekommt den ganzen Quelltext der Folie und gibt ihn
  ganz zurück. Dafür braucht jeder `folien.push({…})`-Block eine Marke.
- **Mehrere Folien tragen dieselben SVG-ids.** Geduldet, aber jede Abfrage
  muss `el.querySelector(...)` sein, nie `document.querySelector(...)`.
- **`schritt(el, n)` muss aus jedem Zustand den richtigen herstellen.** Erst
  zurücksetzen, dann aufbauen — sonst stimmt es beim Zurückblättern nicht und
  im PDF auch nicht.
- **Was nur ein Timer in `start()` herstellt, fehlt im PDF.** Die
  Druckvorbereitung ruft `start()` und sofort dessen Stoppfunktion. Endzustand
  zusätzlich in `schritt()` herstellen; Folie 4 der Vorlage macht das vor.
- **Claudes Chrome-Erweiterung öffnet keine `file://`-Adressen.** Deshalb
  `werkzeug/vorschau.py` statt Browsersteuerung — das ist der schnellere Weg,
  nicht der Notbehelf.
