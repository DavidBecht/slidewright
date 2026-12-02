# Erste Schritte

Slidewright ist eine Werkstatt für Vorträge, die laufen. Du hängst deine
Unterlagen an, baust im Chat einen Vortrag, zeigst auf der Folie auf das,
was anders werden soll — und gibst am Ende eine einzige `.html`-Datei weiter.

## 1 · Laden und starten (Windows)

1. Das Zip `Slidewright-<Version>-win64.zip` von der Seite *Releases* laden.
2. Auspacken — auch auf einen USB-Stick. Nicht in `C:\Programme`, dort darf
   nicht geschrieben werden, und das braucht Slidewright auch nicht.
3. `Slidewright.cmd` doppelklicken.

Keine Installation, kein Python, keine Adminrechte. Python, die Bibliotheken
und alles andere liegen im Ordner. Unter macOS und Linux: Repository klonen,
`pip install anthropic pypdf`, dann `python host/lokal/werkstatt.py`.

## 2 · Ein Projekt öffnen

Ein **Projekt** ist ein Ordner mit deinen Unterlagen — Skripten, Übungen,
Quelltext, anderen Vorträgen. *Projekt öffnen oder anlegen …* zeigt den
Ordnerdialog. Ihn zu öffnen heißt, ihm zu vertrauen: Das Modell darf darin
**lesen**. Geschrieben wird nur in die Vorträge darin, und jedes Lesen steht
während der Antwort mit Pfad und Zeichenzahl im Chat.

## 3 · Den Weg zum Modell wählen

Oben in der Leiste:

- **Anthropic-API** mit deinem eigenen Schlüssel. Er wird einmal
  eingetragen, liegt in deinem Benutzerordner und kommt nie zurück in die
  Oberfläche, in einen Vortrag oder ein Protokoll.
- **Claude Code** mit deinem claude.ai-Abo, wenn Claude Code installiert
  ist. Angemeldet wird im Browser; Slidewright nimmt nie Zugangsdaten
  entgegen. *Hinweis:* Ob dieser Weg den Bedingungen von Anthropic
  entspricht, ist noch nicht geklärt — siehe README.

## 4 · Einen Vortrag bauen

*Neuer Vortrag* legt im Projekt `vortraege/<Name>` an, mit einer
Titelfolie. Schreib in den Chat, was entstehen soll — etwa „15 Minuten zu
Kapitel 3 aus skript/k3.md, für die 3. Klasse“. Slidewright macht eine
Gliederung, die du bearbeiten kannst, baut Folie für Folie, probiert jede auf
der Bühne aus und zeigt dir den ganzen Vortrag zum Durchblättern. Erst
*Alle übernehmen* schreibt.

Danach: auf eine Folie zeigen (Wahlmodus), Text direkt ändern oder *Mit KI
anpassen*. Jede Änderung kommt als Karte mit Diff, *Übernehmen* oder
*Verwerfen*, und landet im Verlauf — zurücknehmbar.

## 5 · Weitergeben

*Datei → Veröffentlichen* schreibt `<Vortrag>.html` neben den Vortrag:
**eine** Datei mit allem darin, die per Doppelklick und offline läuft. Die
geht per Mail, Moodle oder Stick weiter. Ein Arbeitsblatt wird ebenso als
HTML und PDF veröffentlicht, Schüler- und Lösungsfassung getrennt.

## 6 · Doppelklick auf `.slidewright`

Jeder Vortrag hat eine Datei `<Vortrag>.slidewright`. Unter
*Einstellungen* kannst du Windows sagen, dass ein Doppelklick darauf
Slidewright öffnet — nur für deinen Benutzer, ohne Adminrechte. Liegt der
Vortrag in einem Projekt, dem du vertraust, geht er dort auf; sonst fragt
Slidewright vorher, welchem Ordner es vertrauen soll.

## Was nicht passiert

- Nichts wird gezählt, es gibt kein Konto und keinen Dienst von uns.
- Beim Start fragt Slidewright nur GitHub, ob es eine neue Fassung gibt
  (abschaltbar in den Einstellungen). Sonst geht nur an den Weg zum Modell,
  den du gewählt hast, etwas hinaus.
- Das Modell schreibt nie selbst. Jede Änderung geht über Prüfung, Diff und
  deinen Klick.
