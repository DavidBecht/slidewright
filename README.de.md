# Slidewright – interaktive HTML-Präsentationen aus deinen Unterlagen

[![Prüfen](https://github.com/DavidBecht/slidewright/actions/workflows/pruefen.yml/badge.svg)](https://github.com/DavidBecht/slidewright/actions/workflows/pruefen.yml)
[![Release](https://img.shields.io/github/v/release/DavidBecht/slidewright?label=Release)](https://github.com/DavidBecht/slidewright/releases/latest)
[![Lizenz: MIT](https://img.shields.io/badge/Lizenz-MIT-blue.svg)](LICENSE)
[![Seite](https://img.shields.io/badge/Seite-Doku%20%26%20Bauteile-e06c3a)](https://davidbecht.github.io/slidewright/)
[![Windows](https://img.shields.io/badge/Windows-portabel-0078d4)](https://github.com/DavidBecht/slidewright/releases/latest)

**Slidewright ist ein freies Open-Source-Werkzeug (MIT) für interaktive
Präsentationen:** Aus deinen Skripten, deinem Quelltext und deinen Messdaten
baut es mit KI (Claude oder Codex) Vorträge mit Simulationen, die man im
Unterricht oder auf der Bühne bedienen kann — veröffentlicht als eine einzige
HTML-Datei, offline lauffähig, ohne Konto. Für Lehre, Developer Education und
technische Vorträge.

*English: [README.md](README.md) · Projektseite: [davidbecht.github.io/slidewright/de/](https://davidbecht.github.io/slidewright/de/)*

**Erklärungen, an denen man drehen kann.** Slidewright baut aus deinen
Unterlagen — Skripten, Quelltext, Messdaten — Vorträge, die laufen: der
Automat, in den das Publikum eigene Wörter tippt; die Wertiteration, deren
Diskontfaktor man verstellt; das UML-Diagramm, das Klasse für Klasse
aufgeht. Ein Vortrag ist eine Webseite; veröffentlicht ist er **eine**
`.html`-Datei, die per Doppelklick und offline läuft.

→ **[Bauteile im Browser ausprobieren](https://davidbecht.github.io/slidewright/galerie.html)**
· [Beispielvortrag](https://davidbecht.github.io/slidewright/beispiel.html)
· [Doku](https://davidbecht.github.io/slidewright/de/doku.html)
· [English](README.md)

## Laden und starten (Windows, portabel)

**Windows:** [neuestes Release](https://github.com/DavidBecht/slidewright/releases/latest)
→ `Slidewright-<Version>-win64.zip` auspacken (auch auf einen USB-Stick) →
`Slidewright.cmd` doppelklicken. Keine Installation, kein Python nötig,
keine Adminrechte. Neue Fassungen bietet die Werkstatt beim Start an.

**macOS, Linux, Entwicklung:**

```
git clone https://github.com/DavidBecht/slidewright
cd slidewright
python -m pip install anthropic pypdf
python host/lokal/werkstatt.py
```

Weiter mit [Erste Schritte](docs/erste-schritte.md).

## Was es ist: ein KI-Arbeitsplatz für Vorträge, die laufen

Ein Arbeitsplatz wie ein KI-Client, nur dass das Werkstück eine laufende
Präsentation daneben ist:

- **Unterlagen statt Prompt.** Ein Projekt ist ein Ordner mit deinem
  Material. Das Modell liest darin — jedes Lesen steht sofort mit Pfad und
  Zeichenzahl im Chat — und eine Zahl, die nur aus dem Modell kommt, ist ein
  Entwurf mit Fragezeichen.
- **Zeigen statt beschreiben.** Auf der Folie auf ein Element klicken, dann
  den Text selbst ändern oder dem Modell sagen, was anders werden soll.
- **Geprüfte Bauteile.** Automat, Zeitstrahl, Latenz, UML aus PlantUML,
  Bitfeld, Pipeline, Speicherkarte, Gitterwelt, Q-Lernen, neuronales Netz,
  Backpropagation — bedienbar, druckbar, mit Belegen, die Zahlen aus dem
  Material nachrechnen.
- **Jede Änderung ist umkehrbar.** Vorschlag → Probelauf in einem
  abgeschotteten Browser → Diff → Schnappschuss → dein Klick. Das Modell
  schreibt nie selbst.
- **Arbeitsblätter** aus dem Vortrag, mit neuen Fällen, Lösungsblatt und
  Quelle je Aufgabe, als HTML und PDF.

Zum Modell geht es über die **Anthropic-API mit deinem eigenen Schlüssel**
über **Claude Code mit deinem claude.ai-Abo**, über **Codex mit deinem
ChatGPT-Abo** oder über die **Antigravity CLI mit deinem Google-Konto**
(Gemini). Es gibt keinen Dienst von uns, kein Konto, keine Nutzungszahlen.

## Stand und Vorbehalt

Slidewright ist früh, und diese Fragen sind offen:

- **Urheberrecht:** Wer es hält, ist noch nicht abschließend geklärt. Die Lizenz ist MIT, siehe [LICENSE](LICENSE).
- **Der Weg über das claude.ai-Abo:** Anthropic verbietet Drittentwicklern,
  einen Claude.ai-Login in ihre Programme einzubauen oder Anfragen über die
  Abo-Zugangsdaten ihrer Nutzer zu leiten, erlaubt aber ausdrücklich, sich
  mit dem eigenen Abo im unveränderten Claude Code anzumelden
  ([Legal and compliance](https://code.claude.com/docs/en/legal-and-compliance)).
  Slidewright startet das unveränderte Claude Code unter deiner eigenen
  Anmeldung und berührt nie Zugangsdaten oder Token. Ob das als erlaubter
  oder verbotener Fall gilt, ist nicht geklärt; im schlimmsten Fall sperrt
  Anthropic das Konto. Bis zur Klärung ist der sichere Weg der eigene
  API-Schlüssel.
- **Der Weg über das ChatGPT-Abo:** Ob OpenAI erlaubt, Codex mit deiner
  eigenen ChatGPT-Anmeldung aus einem anderen Programm heraus zu rufen, ist
  ebenso ungeklärt und wird mit OpenAI geklärt; im schlimmsten Fall sperrt
  OpenAI das Konto.
- **Der Weg über das Google-Konto (Antigravity CLI):** dieselbe offene Frage
  mit Google, mit demselben schlimmsten Fall (ein gesperrtes Konto). Eine
  Antwort von Google im Entwicklerforum sagt, das unveränderte Programm unter
  eigener Anmeldung aufzurufen sei in Ordnung; Teil der Bedingungen ist das
  nicht. Anders als Claude Code und Codex lässt die Antigravity CLI ihre
  eingebauten Werkzeuge nicht abschalten. Slidewright sperrt jedes Werkzeug
  außer den eigenen Lesewerkzeugen mit einem Hook, bevor es läuft (auch
  Websuche und Unteragenten), und liest den Strom als zweite Schicht mit.

## Einen Vortrag halten (Tastatur, PDF)

| Taste | Wirkung |
| --- | --- |
| <kbd>→</kbd> <kbd>Leertaste</kbd> | nächster Schritt, dann nächste Folie |
| <kbd>←</kbd> | zurück |
| <kbd>↓</kbd> <kbd>↑</kbd> | ganze Folie vor und zurück |
| Zahl + <kbd>Enter</kbd> | zu dieser Folie springen |
| <kbd>N</kbd> | Sprechzettel |
| <kbd>T</kbd> | Uhr |
| <kbd>F</kbd> | Vollbild |
| <kbd>O</kbd> <kbd>Esc</kbd> | Übersicht aller Folien |

`index.html#14.5` ist Folie 14 mit fünf aufgebauten Schritten. Als PDF:
im Browser <kbd>Strg</kbd>+<kbd>P</kbd> (Querformat, Hintergrundgrafiken an)
oder `python werkzeug/pdf_erzeugen.py <vortrag>`.

## Aufbau des Repositorys

```
kern/        das Format: Bühne, Navigation, Helfer, Bauteile, Arbeitsblatt —
             landet in jedem veröffentlichten Vortrag, bleibt rückwärtskompatibel
werkstatt/   der Editor (Oberfläche, Anbindung ans Modell, Prüfungen)
host/lokal/  das Gehäuse: Python-Dienst, Fenster, Schreibweg, Lesewerkzeuge
vorlage/     ein Beispielvortrag, galerie/ jedes Bauteil auf einer Folie
werkzeug/    Prüfreihe, Zip-Bau, PDF, Vorschau, Projektseite
docs/        Anleitungen
CLAUDE.md    die Produktsicht: Ziel, harte Regeln, Fahrplan
```

## Mitmachen

Gern — siehe [CONTRIBUTING.md](CONTRIBUTING.md). Sicherheitslücken bitte
nach [SECURITY.md](SECURITY.md) melden. Es gilt der
[Verhaltenskodex](CODE_OF_CONDUCT.md).

## Lizenz

[MIT](LICENSE), für alles — auch `kern/`, das in jedem veröffentlichten
Vortrag steckt (der Lizenzhinweis reist im Kopfkommentar mit). Fremde Teile:
pdf.js (Apache-2.0) in der Werkstatt; im Zip Python (PSF) und die Pakete in
`DRITTE-LIZENZEN.txt`.
