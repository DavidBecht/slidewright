# Erste Schritte

Slidewright ist eine Werkstatt für Vorträge, die laufen. Du hängst deine
Unterlagen an, baust im Chat einen Vortrag, zeigst auf der Folie auf das,
was anders werden soll — und gibst am Ende eine einzige `.html`-Datei weiter.

Die Bilder auf dieser Seite stammen aus der echten Werkstatt, aufgenommen
mit `werkzeug/doku_bilder.py` an einem Beispielprojekt „Netzwerktechnik“.

## 1 · Laden und starten (Windows)

1. Das Zip `Slidewright-<Version>-win64.zip` von der Seite
   [*Releases*](https://github.com/DavidBecht/slidewright/releases) laden.
2. Auspacken — auch auf einen USB-Stick. Nicht in `C:\Programme`: Dort darf
   nicht geschrieben werden, und das braucht Slidewright auch nicht.
3. `Slidewright.cmd` doppelklicken.

Keine Installation, kein Python, keine Adminrechte. Python, die Bibliotheken
und alles andere liegen im Ordner. Unter macOS und Linux: Repository klonen,
`pip install anthropic pypdf`, dann `python host/lokal/werkstatt.py`.

## 2 · Ein Projekt öffnen

![Die Startseite mit dem Knopf „Projekt öffnen oder anlegen …“ und der Liste der letzten Projekte](bilder/startseite.png)
*Die Startseite. Unten stehen die Projekte, denen du schon vertraust.*

Ein **Projekt** ist ein Ordner mit deinen Unterlagen — Skripten, Übungen,
Quelltext, anderen Vorträgen. *Projekt öffnen oder anlegen …* zeigt den
Ordnerdialog von Windows. Ihn zu öffnen heißt, ihm zu vertrauen: Das Modell
darf darin **lesen**. Geschrieben wird nur in die Vorträge darin, und jedes
Lesen steht während der Antwort mit Pfad und Zeichenzahl im Chat. Gelesen
werden Text, Markdown und Quelltext, dazu der Text aus PDF, Word
(`.docx`), PowerPoint (`.pptx`), Excel (`.xlsx`) und LibreOffice — nicht die
Bilder darin, und kein eingescanntes PDF.

## 3 · Die Werkstatt

![Die Werkstatt: links Projekt und Folien, in der Mitte die Bühne mit einer laufenden Folie, unten der Chat](bilder/werkstatt.png)
*Links der Projektordner und die Folien, in der Mitte die Bühne, unten der Chat. Oben die offenen Vorträge als Reiter und der Weg zum Modell.*

- **Links** steht das Projekt als Dateibaum. Ein Vortrag öffnet sich mit
  einem Klick als Reiter. Der Papierkorb an einer Zeile verschiebt Datei oder
  Ordner nach einer Rückfrage in den Papierkorb von Windows. Darunter die
  Folien des offenen Vortrags.
- **In der Mitte** läuft die Folie, wie das Publikum sie sieht — mit
  Schritten (Klick oder →) und allem, woran man drehen kann. Im Bild der
  Regler für die RTT.
- **Unten** der Chat. Die Zeile ganz unten sagt **vor** dem Senden, was
  mitgeht: welches Modell, welche Teile mit wie vielen Zeichen, und welche
  Ordner gelesen werden dürfen.

## 4 · Den Weg zum Modell wählen

Oben in der Mitte der Leiste steht, über welchen Weg das Modell gefragt wird
— im Bild die *Anthropic-API* mit den letzten vier Zeichen des Schlüssels.
Ein Klick darauf öffnet die Wahl:

- **Anthropic-API** mit deinem eigenen Schlüssel. Er wird einmal
  eingetragen, liegt in deinem Benutzerordner und kommt nie zurück in die
  Oberfläche, in einen Vortrag oder ein Protokoll.
- **Claude Code** mit deinem claude.ai-Abo, wenn Claude Code installiert
  ist. Angemeldet wird im Browser; Slidewright nimmt nie Zugangsdaten
  entgegen. *Hinweis:* Ob dieser Weg den Bedingungen von Anthropic
  entspricht, ist noch nicht geklärt — siehe README.
- **Codex** mit deinem ChatGPT-Abo, wenn Codex installiert ist (die
  Desktop-App aus dem Microsoft Store oder die Kommandozeile). Angemeldet
  wird ebenso im Browser. Codex bekommt keine eigenen Werkzeuge — keine
  Shell, keine Dateiänderung, keine Websuche —, nur die Lesewerkzeuge von
  Slidewright. Für die Bedingungen von OpenAI gilt derselbe Hinweis.

## 5 · Einen Vortrag bauen und ändern

*Datei → Neuer Vortrag* legt im Projekt `vortraege/<Name>` an, mit einer
Titelfolie. Dabei wählst du das Aussehen: *Slidewright*, *Tafel* oder *Skript*;
mit ‹ und › siehst du die Musterfolien. Eine eigene Vorlage legst du dort mit
*Eigene Vorlage anlegen* an. Schreib in den Chat, was entstehen soll — etwa „15 Minuten zu
Kapitel 3 aus skript/kapitel-3.md, für Einsteiger“. Slidewright macht eine
Gliederung, die du bearbeiten kannst, baut Folie für Folie, probiert jede auf
der Bühne aus und zeigt dir den ganzen Vortrag zum Durchblättern. Erst
*Alle übernehmen* schreibt.

Danach änderst du einzelne Folien: auf eine Folie zeigen (Wahlmodus, oben im
Werkzeugkasten rechts), Text direkt ändern oder im Chat sagen, was anders
werden soll.

![Eine Antwort im Chat: Vorschlag für Folie 2 mit Befund des Probelaufs, Diff und den Knöpfen Übernehmen und Verwerfen](bilder/chat.png)
*Ein Wunsch zu Folie 2. Die Antwort ist eine Karte: was das Modell ändern will, ob der Entwurf auf der Bühne läuft und passt, und der Unterschied Zeile für Zeile.*

Jede Änderung kommt so als Karte mit Diff. Erst **Übernehmen** schreibt —
vorher legt Slidewright einen Schnappschuss an, *Datei → Verlauf* nimmt sie
wieder zurück. **Verwerfen** lässt alles, wie es war.

## 6 · Bauteile

![Die Bauteilbibliothek: links die Liste der Bauteile, rechts das Beispiel eines Automaten zum Ausprobieren](bilder/bauteile.png)
*Bauteile in der Leiste oben: jedes Bauteil mit einem laufenden Beispiel, zum Ausprobieren und als neue Folie einzufügen.*

Bauteile sind geprüfte Erklärstücke, an denen das Publikum drehen kann:
ein Automat, der Eingaben Zeichen für Zeichen liest, eine Zeitachse, ein
Ablauf mit Wartezeiten, ein UML-Klassendiagramm aus PlantUML, Bitfelder,
eine Pipeline, kleine neuronale Netze und andere. Das Modell kennt sie und
nimmt eines, wenn es passt; die Zahlen darin rechnet das Bauteil, nicht das
Modell.

## 7 · Weitergeben

![Das Menü Datei mit Neuer Vortrag, Präsentieren, Arbeitsblatt, Veröffentlichen und Verlauf](bilder/menue-datei.png)
*Das Menü Datei.*

*Datei → Veröffentlichen* schreibt `<Vortrag>.html` neben den Vortrag:
**eine** Datei mit allem darin, die per Doppelklick und offline läuft. Die
geht per Mail, Moodle oder Stick weiter. *Präsentieren* (F5) zeigt den
Vortrag im Vollbild direkt aus der Werkstatt. Ein *Arbeitsblatt* zum Vortrag
wird ebenso als HTML und PDF veröffentlicht, als Fassung ohne und als
Fassung mit Lösungen — mehr dazu unter [Arbeitsblätter](arbeitsblaetter.md).

## 8 · Einstellungen

![Die Einstellungen: Obergrenzen für das Lesen, Ausprobieren, Protokoll, Suche nach neuen Fassungen und Doppelklick auf .slidewright](bilder/einstellungen.png)
*Einstellungen in der Leiste oben. Alles gilt nur auf diesem Rechner und steht nie in einem Vortrag.*

- **Obergrenzen** für das Lesen gibt es von Haus aus keine; wer will, setzt
  eine je Anfrage oder je ganzem Vortrag.
- **Protokoll**: nur auf deinem Rechner, ohne Folientext, Prompt oder Pfade
  aus dem Projekt. Es wird nirgends hingeschickt.
- **Neue Fassung**: Beim Start fragt Slidewright GitHub nach dem neuesten
  Release. Geladen wird nur auf Klick, und nur ein Zip mit gültiger Signatur.
- **Doppelklick auf `.slidewright`**: Jeder Vortrag hat eine Datei
  `<Vortrag>.slidewright`. Mit dem Schalter öffnet ein Doppelklick darauf
  Slidewright — nur für deinen Benutzer, ohne Adminrechte. Liegt der Vortrag
  in einem Projekt, dem du vertraust, geht er dort auf; sonst fragt
  Slidewright vorher, welchem Ordner es vertrauen soll.

## Was nicht passiert

- Nichts wird gezählt, es gibt kein Konto und keinen Dienst von uns.
- Beim Start fragt Slidewright nur GitHub, ob es eine neue Fassung gibt
  (abschaltbar). Sonst geht nur an den Weg zum Modell, den du gewählt hast,
  etwas hinaus.
- Das Modell schreibt nie selbst. Jede Änderung geht über Probelauf, Diff
  und deinen Klick.

Wer Folien von Hand schreiben oder verstehen will, wie ein Vortrag aufgebaut
ist: [Einen Vortrag bauen](vortrag-bauen.md).
