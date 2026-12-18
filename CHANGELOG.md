# Änderungen

## Noch nicht veröffentlicht

### Neu

- **Drei Gestaltungsvorlagen für neue Vorträge.** Beim Anlegen wählst du das
  Aussehen: *Slidewright* (hell, dunkle Titelfolie), *Tafel* (durchgehend
  dunkel) oder *Skript* (weiß mit Serifen). ‹ und › blättern durch die
  Musterfolien aller drei. Farben, Schrift, Knöpfe, Regler und auch die
  Zeichnungen der Bauteile folgen der Vorlage. Der Vortrag bekommt eine Kopie
  (`thema.css`), und das Modell sieht beim Bauen die Musterfolien. Bestehende
  Vorträge bleiben, wie sie sind.
- **Das Aussehen im Chat ändern.** „Mach die Vorlage grüner“, „rundere Knöpfe“:
  In einem Vortrag mit Gestaltungsvorlage ändert der Chat jetzt auch deren
  Farben, Schrift, Titelfolie, Knöpfe und Regler, für alle Folien auf einmal.
  Die Karte zeigt den Unterschied, der Probelauf misst jede Folie, und zu
  schwacher Kontrast steht dabei. Zurücknehmen geht über den Verlauf.
- **Eigene Gestaltungsvorlagen.** Im Blatt *Neuer Vortrag* legt *Eigene Vorlage
  anlegen* eine Kopie der gewählten Vorlage an. Sie öffnet sich mit sieben
  Musterfolien im Projekt *Vorlagen* (in deinem Benutzerordner unter
  `Slidewright\Vorlagen`) und lässt sich dort wie ein Vortrag bearbeiten.
  Danach steht sie bei jedem neuen Vortrag zur Auswahl.
- **Mehrere Schritte in einer Antwort.** Der Chat kann jetzt in einer Antwort
  Folien ändern, neue einfügen (auch ganz vorn) und Folien löschen, gemischt,
  bis zu 16 Schritte — etwa „ändere diese Folie und füge danach eine
  Titelfolie ein“. Die Karte nennt jeden Schritt, mit einem Diff je Folie.
- **Bestehende Regeln in eigen.css ändern.** Das Modell darf nicht mehr nur
  neue Klassen anhängen: Eine Regel mit demselben Selektor ersetzt die alte.
  Benutzen andere Folien die Klasse auch, nennt die Karte sie, und der
  Probelauf misst sie mit. Der Diff zeigt die ganze eigen.css.
- **CSS auch beim Bau eines ganzen Vortrags.** Jede Folie darf eigene Regeln
  für eigen.css mitbringen; geschrieben wird mit *Alle übernehmen*.

### Geändert

- **Keine aufblitzenden Terminalfenster mehr beim Start.** War die Antigravity
  CLI installiert, öffnete ihr Updater bei jeder Abfrage des Anmeldestands kurz
  ein Fenster. Slidewright schaltet ihn für die eigenen Aufrufe ab und fragt
  Antigravity nur noch, wenn du diesen Weg benutzt oder *Verbindung zum Modell*
  öffnest.
- **„Löschen?“ an einer Folie bleibt stehen,** auch wenn die Vorschau gerade
  neu lädt. Vorher verschwand die Rückfrage manchmal, und man musste ein drittes
  Mal klicken.
- **Ein neuer Vortrag beginnt immer mit einer Titelfolie.** Slidewright setzt
  sie jetzt selbst aus Titel und Untertitel — dunkel und mittig, ohne Anfrage an
  das Modell. Vorher war die erste Folie oft weiß und sah aus wie jede andere.
  In der Gliederung lässt sie sich umbenennen oder streichen.
- Neue Vorträge laden keine Webschriften mehr, sondern nehmen die Schriften des
  Systems — so sehen sie beim Bearbeiten aus wie veröffentlicht. In der Vorlage
  *Slidewright* sind Grün, Rot und Orange dunkler, damit sie lesbar sind.
- Genannte Folien und die Nachbarfolien gehen ganz an das Modell, ohne
  Zeichengrenze.
- **Neuer Ordner im Projektbaum.** Oben und an jedem Ordner gibt es einen
  eigenen Knopf, der nur einen leeren Ordner anlegt. Das „+“ für einen neuen
  Vortrag hat jetzt ein eigenes Zeichen — vorher legte es einen Vortrag an, wo
  man einen Ordner erwartete.

## 0.19.0 — 12. Dezember 2026

### Sicherheit

- **Bitte aktualisieren.** Wer einen zugeschickten Vortrag per Doppelklick
  auf seine `.slidewright`-Datei öffnete, konnte damit ein fremdes Programm
  starten: Lag im selben Ordner eine Datei wie `claude.bat`, nahm Windows sie
  statt des echten Claude Code, noch vor der Frage nach dem Vertrauen.
  Slidewright sucht Programme jetzt nie mehr im Ordner eines Vortrags.
  Gefunden bei der eigenen Prüfung; ein Fall, in dem das ausgenutzt wurde, ist
  nicht bekannt.

### Neu

- **PDF, Word, PowerPoint, Excel und LibreOffice als Material.** Das Modell
  liest und durchsucht jetzt auch `.pdf`, `.docx`, `.pptx` (mit Notizen),
  `.xlsx`, `.odt`, `.odp` und `.ods` — als Text, mit Seiten- und
  Foliennummern, sichtbar in der Leseliste wie jedes Lesen. Bilder und
  Zeichnungen darin sieht es nicht. Was nicht geht, bekommt einen Grund:
  eingescannte PDF, Dokumente mit Passwort, die alten Formate `.doc`, `.xls`,
  `.ppt`.
- **Löschen im Projektbaum.** Der Papierkorb an jeder Datei und jedem Ordner
  fragt einmal nach und verschiebt dann in den Papierkorb von Windows — nie
  endgültig. Ein offener Vortrag und seine Dateien bleiben.

### Geändert

- Der Projektbaum zeigt keine Dateigrößen mehr.

### Behoben

- Beim Bauen galten gute Folien manchmal als kaputt („window.FOLIEN fehlt“),
  und das Modell baute sie neu: Der Dienst wies Verbindungen ab, wenn mehrere
  Folien zugleich geprüft wurden.
- Ein veröffentlichter Vortrag warf in der Vorschau von SharePoint und
  OneDrive bei jedem Blättern einen Fehler.

## 0.18.0 — 10. Dezember 2026

### Neu

- **Vierter Weg zum Modell: die Antigravity CLI** (Gemini über das
  Google-Konto, kostenloser Plan mit Wochenrahmen). Abgeschottet über ein
  Wegwerf-Heim je Runde, Rechteregeln, eine Hook-Sperre vor jedem Werkzeug
  und eine Wache auf dem Strom; vom `sicherheits-pruefer` geprüft. Im
  Messlauf baute sie SQL-Folien mit `BAUTEIL.sql`.
- **Veröffentlichen auch bei den Folien** rechts in der Reiterleiste, wie
  beim Arbeitsblatt.
- **Vorbehalt sichtbar:** Die Karten Claude Code, Codex und Antigravity CLI
  nennen, dass die Nutzung über das Abo bzw. Konto ungeklärt ist.
- **Prüfbefund `ueberRand`** (kern-fassung 4): Nichts darf in den unteren
  Rand der Bühne ragen (Foliennummer, Steuerung).

### Behoben

- Die Prüfung maß Bauteil-Folien ohne ihre Bedienzeile und zählte die
  Verschiebung späterer Schritte mit.

## 0.17.0 — 9. Dezember 2026

### Neu

- **Die Tour.** Auf der Webseite zeigt eine Präsentation, was Slidewright
  kann und wie man es benutzt — selbst ein Slidewright-Vortrag. Erst echte
  Bauteile zum Bedienen (Gitterwelt, Latenz, Automat, SQL, UML), dann vier
  Rundgänge durch die Werkstatt, durch die man sich selbst klickt: vom Ordner
  zum Vortrag, auf eine Folie zeigen und ändern, eine Datei veröffentlichen,
  ein Arbeitsblatt. Auf Deutsch und Englisch; die Bilder entstehen mit
  `werkzeug/anleitung_bilder.py` aus der echten Werkstatt.
- **Eigene Folien als Vorbild.** Liegen gelungene Folien als `.js` in
  `%APPDATA%\Slidewright\vorbilder\`, nimmt das Modell sie als Vorbild für
  die Form — Bedienung, Aufbau, Rechnung —, nicht für den Inhalt. Im Messlauf
  hatte Codex damit auf 3 von 4 Folien etwas zum Bedienen statt auf einer.
- **Mehr Oberfläche auf Englisch.** Sendezeile, Bau eines Vortrags,
  Vorschläge, Veröffentlichen und Arbeitsblatt sind übersetzt (rund 100
  Texte mehr).
- **Englisch ist die Hauptsprache nach außen.** README, Webseite und Doku
  auf Englisch, Deutsch unter `/de/` mit einem Umschalter oben; die
  Arbeitsblätter haben eine eigene Seite in der Doku.

### Behoben

- Nach „Alle übernehmen“ hieß der Sendeknopf weiter „Vortrag bauen“, obwohl
  der Vortrag schon stand.
- Ein englisches Arbeitsblatt mit „Slide 2“ als Quelle meldete „Quelle nicht
  gelesen“ — „Slide N“ zählt jetzt wie „Folie N“.

## 0.16.0 — 5. Dezember 2026

### Neu

- **SQL als Bauteil.** `BAUTEIL.sql` zeigt eine kleine Tabelle und eine
  SELECT-Abfrage Klick für Klick: FROM, WHERE (je Zeile wahr, falsch oder
  *unbekannt*), GROUP BY, Ergebnis. Weitere Abfragen wählt das Publikum per
  Knopf, etwa `= NULL` gegen `IS NULL`. Das Ergebnis rechnet das Bauteil
  selbst — mit der Logik von SQL für NULL, geprüft gegen echtes SQLite.
- **Folien, an denen man drehen kann.** Steckt in einer Folie eine Größe, die
  sich ändern lässt — eine Formel, ein Parameter, eine Bedingung —, baut das
  Modell jetzt etwas zum Bedienen ein: einen Regler, Knöpfe oder ein
  Bauteil. Beim Bau eines ganzen Vortrags fragt eine Folie ohne Bedienung
  einmal nach. Das gilt für Claude und für Codex; im Messlauf hatten danach
  bei beiden 5 von 6 Folien etwas zum Bedienen (Codex vorher keine).
- **Die Oberfläche auf Englisch.** In den Einstellungen gibt es *Sprache der
  Oberfläche*: wie Windows, Deutsch oder English. Knöpfe, Menü, Blätter und
  die häufigsten Meldungen sind übersetzt; was noch fehlt, steht auf Deutsch.
- **Folien in der Sprache des Vortrags.** Aus englischem Material entsteht
  ein englischer Vortrag; ein deutscher Vortrag bleibt deutsch, auch wenn
  du auf Englisch fragst. Die Antwort an dich kommt in der Sprache deiner
  Frage.

## 0.15.3 — 4. Dezember 2026

### Behoben

- **Folien, die im Code entstehen, werden richtig gezählt.** Ein
  `folien.push(uebergang(…))` zählte bisher nicht als Folie — ab dort zeigte
  jede Nummer auf die falsche Folie, und eine Änderung über den Chat landete
  daneben (oder das Modell lehnte nach langem Suchen ab). Jetzt zählt jeder
  solche Aufruf; die Folie heißt in der Liste nach ihrem Aufruf, und das
  Modell kann sie ändern.
- Entstehen Folien so, dass sich nicht sicher zählen lässt (etwa in einer
  Schleife), sagt die Werkstatt das über der Folienliste und ändert keine
  einzelne Folie, statt die falsche zu treffen.

## 0.15.2 — 4. Dezember 2026

### Behoben

- **Nach dem Standby läuft Slidewright weiter.** Schlief der Rechner über
  Nacht, beendete sich Slidewright beim Aufwachen, das Fenster blieb leer
  offen und ✕ meldete „Das Fenster ließ sich nicht schließen“. Jetzt zählt
  das Aufwachen als Lebenszeichen. Endet Slidewright doch einmal von selbst,
  geht sein Fenster mit; und antwortet beim ✕ niemand mehr, steht da
  „Slidewright läuft nicht mehr“.

### Verbessert

- **Claude Desktop** steht im Blatt *Verbindung zum Modell* jetzt als Karte
  wie die anderen Wege — mit Punkt, Stand und denselben Knöpfen.

## 0.15.1 — 4. Dezember 2026

### Verbessert

- **Folien bauen sich auf.** Eine neue Inhaltsfolie erklärt jetzt Schritt
  für Schritt (Klick für Klick) oder nimmt ein passendes Bauteil — starr
  bleibt sie nur mit Grund, etwa eine Titel- oder Zusammenfassungsfolie.
  Kommt beim Bau eines ganzen Vortrags eine Inhaltsfolie ganz ohne Schritte
  zurück, wird sie einmal nachgefragt. Gilt für alle Wege zum Modell.
- **Codex denkt gründlicher** (hohe Denkstufe). Im Messlauf baute Codex
  danach 5 von 6 Folien mit Schritten statt keiner; eine Folie dauert dafür
  etwa 50 statt 30 Sekunden.
- **Claude Desktop** steht jetzt in der Mitte der Oberleiste als Anzeige
  (liest / angehalten, Klick öffnet die Liste) und im Blatt *Verbindung zum
  Modell* als eigener Abschnitt statt in den Einstellungen.

## 0.15.0 — 3. Dezember 2026

### Neu

- **Claude Desktop kann in Slidewright lesen.** Unter *Einstellungen →
  Claude Desktop* gibst du ein Projekt frei (mit zweitem Klick) und legst
  die Erweiterung ab; in Claude Desktop ziehst du `Slidewright.mcpb` unter
  *Einstellungen → Erweiterungen* hinein. Claude Desktop sieht dann die
  freigegebenen Projekte, ihre Vorträge und Unterlagen — nur lesend, nur
  solange Slidewright läuft, mit derselben Sperrliste wie jeder Weg zum
  Modell. Jedes Lesen erscheint sofort als Meldung und in der Liste im
  Blatt; *Anhalten* sperrt alles Weitere.
- *Vorbehalt:* Was Claude Desktop liest, geht an dein Claude-Konto, mit
  dessen Einstellungen, Erinnerungen und Konnektoren.

### Behoben

- Lange Blätter (Einstellungen) scrollen jetzt, statt unter der
  Fensterkante zu enden.

## 0.14.0 — 3. Dezember 2026

### Neu

- **Codex als Weg zum Modell** — mit deinem ChatGPT-Abo, neben der
  Anthropic-API und Claude Code. Wählbar oben in der Leiste und im Blatt
  *Verbindung zum Modell* (Verwenden, im Browser anmelden, abmelden), beim
  Start mit `--codex`. Gefunden wird Codex auch als Desktop-App aus dem
  Microsoft Store.
- Codex bekommt dieselben Grenzen wie Claude Code: keine Shell, keine
  Dateiänderung, keine Websuche, keine eigenen Einstellungen, Erweiterungen
  oder Unteragenten, ein leerer Arbeitsordner — gelesen wird nur über die
  Lesewerkzeuge von Slidewright, sichtbar in der Leseliste, und
  *ausprobieren* geht wie gewohnt. Versucht Codex trotzdem etwas anderes,
  wird die Runde sofort beendet und die Antwort verworfen.
- *Vorbehalt:* Ob OpenAI diese Nutzung des Abos erlaubt, ist wie beim
  claude.ai-Abo noch nicht geklärt (README).

## 0.13.3 — 3. Dezember 2026

### Behoben

- Nach 0.13.2 stand über der Oberleiste statt des hellen Streifens ein
  durchsichtiger Bereich mit Rand: Windows 11 zieht Rand und Schatten um das
  ganze Fenster, auch um die abgeschnittene Leiste von Edge. Das Fenster hat
  jetzt keinen Titel- und Größenrahmen-Stil mehr; über der Oberleiste ist
  nichts, und Klicks gehen an das Fenster dahinter.
- Maximieren ließ oben einen Streifen frei (die Seite begann 23 px unter dem
  Bildschirmrand). Die Werkstatt maximiert jetzt selbst: Die Seite füllt genau
  den Arbeitsbereich, die Taskleiste bleibt frei. Ziehen an der Oberleiste
  stellt die alte Größe wieder her.

## 0.13.2 — 3. Dezember 2026

### Behoben

- Über der Oberleiste der Werkstatt stand unter Windows 11 ein heller Streifen
  mit runden Ecken: der Hintergrund (Mica), den Windows hinter die Titelleiste
  von Edge legt. Er lag außerhalb des Fensterbereichs und blieb trotzdem
  sichtbar. Jetzt schaltet die Werkstatt ihn für ihr Fenster ab.
  `pruefe_fenster.py` vergleicht dafür die Punkte über der Seite mit dem
  Hintergrund (ohne die Korrektur: 55 von 72 anders, mit: keiner).
- `pruefe_fenster.py` prüfte „Schließen, wenn die Seite fragt“ seit 0.12.0
  ohne das eigene `Popen`-Objekt und konnte das Beenden von Edge so nie
  erreichen. Die Werkstatt selbst war nicht betroffen.

## 0.13.1 — 3. Dezember 2026

### Doku mit Bildern

- *Erste Schritte* zeigt die Werkstatt in Bildern: Startseite, Werkstatt,
  eine Antwort im Chat mit Diff, Bauteile, Menü *Datei*, Einstellungen.
  Aufgenommen mit `werkzeug/doku_bilder.py` aus der echten Werkstatt, an
  einem Beispielprojekt unter einem neutralen Pfad, mit nachgebautem Modell
  (ohne Netz, ohne Kosten) — neu zu machen nach jeder Änderung der
  Oberfläche.
- *Einen Vortrag bauen* ist für Außenstehende neu gefasst: Aufbau eines
  Vortrags, Werkstatt oder von Hand, Prüfen und PDF mit den heutigen
  Werkzeugen.
- Die Galerie (*Bauteile* auf der Projektseite) hat vier Folien mehr:
  `netz`, `backprop`, `gitterwelt` und `qlernen`, jeweils mit ihrem
  geprüften Beispiel.

### Behoben

- Ein Klick auf die `index.html` eines Vortrags oder auf `<Vortrag>.slidewright`
  im Projektbaum öffnet jetzt den Vortrag als Reiter. Vorher wollte der
  Dateibetrachter sie anzeigen und meldete „stammt nicht von Slidewright“
  bzw. „zeigt Slidewright nicht an“. Gehört die Datei zum offenen Vortrag,
  führt der Klick zu den Folien.
- Markdown: Fett um Code (`` **`code` kopieren** ``) stand als `**` im Text — im
  Dateibetrachter der Werkstatt und auf der Projektseite. Doppelte
  Backticks verlieren die Leerzeichen innen, wie in CommonMark.
- Auf der Projektseite zeigen Bilder und Links der Doku wirklich etwas: Links
  zwischen den Dokumenten bleiben auf der Seite, andere Dateien führen zu
  GitHub. Im Dateibetrachter der Werkstatt bleibt alles, wie es war (kein
  Netz, Bilder nur als Text).

## 0.13.0 — 2. Dezember 2026

### Öffentlich

Slidewright liegt jetzt unter
[github.com/DavidBecht/slidewright](https://github.com/DavidBecht/slidewright),
mit einer Seite (Doku, alle Bauteile zum Ausprobieren im Browser, ein
Beispielvortrag), automatischen Prüfungen auf Windows, Releases aus einem
Workflow, `SECURITY.md`, `CONTRIBUTING.md` und Vorlagen für Issues. Im README
steht der Vorbehalt: wer das Urheberrecht hält und ob der Weg über das
claude.ai-Abo erlaubt ist, ist noch offen.

### Neue Fassungen aus der Werkstatt

Anlass: „Slidewright starten, dann überprüfen auf neue Version und einen
Update-Knopf anbieten. Slidewright schließt sich, ein anderes Programm
tauscht die Dateien aus, Slidewright wird wieder gestartet.“

- Beim Start fragt die Werkstatt GitHub einmal nach dem neuesten Release
  (abschaltbar in den Einstellungen; ohne Kennung, ohne Zähler). Gibt es ein
  neueres, steht oben *Slidewright X ist da · Aktualisieren*.
- Ein Klick lädt das Zip und prüft es: **Ed25519-Signatur** (der private
  Schlüssel liegt offline beim Projektverantwortlichen, nie in CI),
  Prüfsumme, Aufbau. Dann schließt sich Slidewright, ein Helfer tauscht den
  Programmordner aus — scheitert etwas, bleibt die alte Fassung ganz — und
  startet die neue. Der alte Ordner wird danach weggeräumt.
- Nur für die portable Windows-Fassung in einem beschreibbaren Ordner; sonst
  führt der Knopf zur Seite des Releases.
- Edge startet nicht mehr mit dem Programmordner als Arbeitsordner (hielt
  ihn sonst fest).

### Behoben

- Der Dienst liefert `.js`, `.mjs`, `.css`, `.html` und Bilder mit festem
  Typ aus, statt die Windows-Registry zu fragen. Stand dort für `.mjs` oder
  `.js` etwas anderes (gesehen auf den Rechnern von GitHub), lud die
  PDF-Ansicht nicht und ein Probelauf meldete „keine Folien“.
- Claude Code abgemeldet: Endete es sofort, sagte die Werkstatt manchmal
  „keine Antwort geliefert“ statt „bitte anmelden“ — stderr war noch nicht
  ganz gelesen.

## 0.12.0 — 2. Dezember 2026

### Die eigene Endung: `<Vortrag>.slidewright`

Anlass: „Der kern ist ja in Slidewright. Warum muss der mitreisen? …
neue Dateiendung?“ Weitergegeben wird ein Vortrag als eine `.html`
(*Veröffentlichen*); der Arbeitsordner braucht sein eigenes `kern/` nicht.

- **Neue Vorträge haben kein eigenes `kern/` mehr.** Die `index.html` lädt
  weiter `kern/…`; fehlt der Ordner, liefert die Werkstatt ihr eigenes
  `kern/` aus, und Export, Arbeitsblatt, `vorschau.py` und
  `pdf_erzeugen.py` nehmen es ebenso. Ohne Slidewright geöffnet, zeigt die
  `index.html` einen Hinweis, wie man den Vortrag ansieht und bearbeitet
  (ausgeblendet von `kern/stil.css`). Ältere Vorträge mit eigenem `kern/`
  laufen unverändert.
- **Rückwärtskompatibel, geprüft.** `kern/vortrag.js` trägt eine
  `kern-fassung` (jetzt 2). `pruefe_kern_kompat.py` vergleicht die
  öffentliche Fläche — Helfer, Bauteile samt Optionen, Felder von Folie und
  Arbeitsblatt, CSS-Klassen — mit `werkstatt/test/kompat/flaeche.json`:
  Wegnehmen fällt durch, Hinzufügen verlangt eine höhere Fassung.
- **`<Ordner>.slidewright`** neben der `index.html`: nur
  `{"slidewright":"vortrag","format":1,"kern":N}` — kein Pfad, kein Titel.
  Entsteht mit jedem neuen Vortrag und beim ersten Speichern eines älteren.
  `kern` ist die Mindestfassung; ein Vortrag aus einem neueren Slidewright
  wird nicht geöffnet, sondern mit Satz abgelehnt.
- **Doppelklick öffnet Slidewright.** Liegt der Vortrag in einem
  vertrauten Projekt, geht er dort als Reiter auf. Sonst fragt die
  Startseite, welchem Ordner vertraut werden soll — dem Vortrag, seinem
  Elternordner oder dem Projekt über `vortraege/` —, mit Warnung, wenn die
  Datei aus dem Internet kommt. **Vertraut wird nie über die Datei.**
- **Eine Werkstatt je Benutzer.** Läuft schon eine, geht der Doppelklick
  an sie (`instanz.json` im Benutzerordner, eigenes Geheimnis, nie der
  Token): im selben Projekt ein neuer Reiter, sonst ein Angebot oben in der
  Leiste — nichts wechselt ungefragt.
- **Anmelden in Windows nur mit Zustimmung:** Schalter in den
  Einstellungen, nur für den eigenen Benutzer (HKCU), ohne Adminrechte, mit
  eigenem Dokumentsymbol. Der Start schreibt einen veralteten Befehl neu
  (Ordner verschoben, neues Zip), nimmt aber nie einer anderen vorhandenen
  Slidewright-Kopie oder einem fremden Programm die Endung.
  `werkstatt.py --endung-abmelden` nimmt sie wieder weg.
- **Zurückgestellt:** ältere Vorträge auf „ohne eigenes `kern/`“
  umstellen (löscht über den Schreibweg, braucht vorher eine eigene
  Prüfung).

### Schließen

Anlass: „Das Schließen geht nicht immer. Manchmal tut es nichts.“
Nachgestellt: Ein `beforeunload`-Dialog im Rahmen hielt das Fenster offen,
und ein verlorener Fenstergriff tat nichts. Jetzt fragt die Hülle selbst
(zweiter Klick, sichtbarer Hinweis), und bleibt das Fenster danach stehen,
beendet der Dienst nach 4 s den eigenen Edge-Prozess. Geprüft mit echtem
Edge in `pruefe_fenster.py`.

## 0.11.0 — 1. Dezember 2026

### Arbeitsblätter: schneller und besser, gemessen

Anlass: „Wie könnte man die Erzeugung schneller und qualitativ besser
machen?“ — eine Messreihe über das claude.ai-Abo, je Stand zwei Läufe mit
demselben OOP-Vortrag und Skriptum.

| | Ausgangsmessung | Befund PASST | dazu Vorbild, Prüfrunde |
| --- | --- | --- | --- |
| Entwurf | 181 / 209 s | 147 / 114 s | 131 / 131 s |
| davon Probeläufe | 12 / 13 s | 8 / 2 s | 4 / 4 s |
| ausprobiert | 6 / 6 | 4 / 1 | 2 / 2 |
| Token zurück | 20 100 / 23 000 | 16 500 / 13 400 | 15 500 / 15 600 |
| Prüfrunde danach | – | – | 30 / 39 s, 1 / 2 echte Hinweise |

- **Wohin die Zeit geht, steht jetzt im Protokoll** (Modell gegen
  Probeläufe, Blatt ganz oder nur als Änderung, Antwort „=ausprobiert“).
  Ergebnis: Über 90 % der Zeit ist das Modell, Chrome etwa 2 s je
  Ausprobieren — deshalb kein „Chrome warm halten“.
- **Der Befund sagt PASST.** Das Modell probierte sechsmal, um eine Schrift
  unter 7 pt, die es nicht ändern konnte (das UML ist für A4 zu breit, nicht
  zu hoch), und um die letzte Seite. Jetzt: unveränderte kleine Schrift ist
  „hinzunehmen“, die letzte Seite zählt nur unter 25 % Füllung.
- **Vorbilder:** Die Arbeitsblätter anderer Vorträge im Projekt (und mit ◎
  markierte Blätter) gehen als Vorbild für Ton und Dichte mit — nur die
  Pfade, gelesen wird sichtbar. Dazu Regel 3c, abgeleitet aus einem
  bewährten Arbeitsblatt: Ausgangslage, Tätigkeiten an einem Fall, Teile bauen
  aufeinander auf, dicht.
- **Prüfung gegen die Quellen:** Nach dem Entwurf prüft eine zweite, kurze
  Anfrage die Lösungen gegen die genannten Quellen, sucht zweite richtige
  Antworten und Mehrdeutiges. Sie hält das Übernehmen nicht auf; die
  Hinweise stehen auf der Karte, „Hinweise einarbeiten“ füllt nur das
  Eingabefeld. Die Sendezeile sagt vorher, dass sie folgt. In den Messläufen
  fand sie echte Schwächen (eine Frage nach „einer“ Zeile, wo zwei falsch
  sind; ein Begriff, der in den genannten Quellen nicht vorkommt).
- **Bewusst nicht gebaut:** Blatt erst planen, dann Aufgaben parallel —
  ein Blatt ist jetzt eine Runde von gut zwei Minuten, zwei Wellen zu je
  drei Aufgaben wären nicht schneller.

### Sicherheit

Vom `sicherheits-pruefer` geprüft (kein hoher, ein mittlerer, sieben
niedrige Befunde), nachgebessert:

- **Eine Weiterleitung direkt im Skript einer HTML-Datei blieb im Reiter
  unerkannt** (nachgestellt) — eine präparierte Datei mit der Marke von
  Slidewright hätte eine fremde Seite im Werkstattfenster zeigen können.
  Jetzt steht die Datei in einem inneren Rahmen; ein Wächter, den sie nicht
  sehen kann, bestätigt das echte Laden. Prüffälle: Weiterleitung im
  Skript, per `meta refresh`, verzögert — und dass eine echte Datei nicht
  angehalten wird.
- Die Prüfrunde: Ihre Leseliste bleibt bei der Runde (Regel 6), sie läuft
  nur, wenn die Sendezeile sie angekündigt hat, und nur über denselben Weg;
  beim Verwerfen hält sie an. „Hinweise einarbeiten“ gibt die Hinweise als
  Material mit, nicht als Wunsch.
- Ein Stopp wartet beim Blatt-Probelauf nicht mehr bis zu 120 s.

### Behoben

- Der Probelauf eines Blatts und der PDF-Druck hatten 25 s; unter Last
  scheiterte das Ausprobieren still. Jetzt 60 s.
- Die Weglenkungs-Erkennung im HTML-Reiter schlug unter Last fälschlich an.
- Das Protokoll zählte Lesevorgänge unter falschen Namen, also fast nie.
- `messlauf_bau.py` legte den Vortrag mit Vorlagefolien an — „Senden“
  änderte dann nur Folie 1, statt den Vortrag zu bauen.
- Gemessen: Eine Navigation per Skript lässt Chromes `--print-to-pdf` bis
  zur Frist hängen. Ein präpariertes `kern/` kann so ein PDF verhindern,
  aber nichts herausholen; die Prüfung zu H1 prüft jetzt ohne Navigation
  und verlangt beide PDF.

## 0.10.0 — 30. November 2026

### Reiter über der Bühne, Dateien ansehen

Anlass: „Man kommt aus dem Arbeitsblatt-Viewer nicht wieder zurück zum
Vortrag“ und „es nervt, dass man die [Dateien] nicht anklicken und öffnen
kann“.

- **Folien | Arbeitsblatt | Dateien** als Reiter über der Bühne. *Folien*
  ist immer da; ein Klick auf eine Folie links führt ebenfalls zurück.
- **Eine Datei im Projektbaum anklicken öffnet sie als Reiter:** Markdown
  gesetzt (Überschriften, Tabellen, Codeblöcke; umschaltbar auf Quelltext
  mit Zeilennummern), Text und Code mit Zeilennummern, Bilder, **PDF mit
  pdf.js** (6.5.438, Apache-2.0, im Zip unter `werkstatt/fremd/`) und
  veröffentlichte Dateien von Slidewright. Ansehen ist kein Lesen des
  Modells — es zählt nicht und steht in keiner Leseliste; gesperrte Dateien
  bleiben zu.
- **Extern öffnen** als Knopf (nie bei PDF): Word, PowerPoint, Excel,
  Bilder, Webseiten. **Fremde Webseiten** zeigt Slidewright nicht an, sie
  gehen nur extern auf. Nur Dokument- und Medienarten — nichts, was als
  Programm liefe.
- **Quellen auf dem Lösungsblatt sind Links:** „skript/k3.md (Zeilen
  45-77)“ öffnet das Skript und markiert genau diese Zeilen.
- Lädt ein Vortrag nicht `kern/vortrag.js` (eigene, ältere
  Ablaufsteuerung), sagt die Werkstatt, dass Auswahl und Ziehen dort nicht
  gehen, statt ins Leere zu klicken.

### Arbeitsblätter

- **Neue Fälle statt der Beispiele aus dem Vortrag** („er macht genau
  dieselben Beispiele wie im Vortrag, das macht keinen Sinn“). Ursache war
  eine Regel aus 0.9.0, die verlangte, Bauteile der Folien *mit denselben
  Optionen* aufs Blatt zu nehmen. Jetzt: dasselbe Konzept, aber andere
  Klassen, Wörter, Zahlen, anderer Code. Beim Ausprobieren meldet der
  Befund „wie im Vortrag (Aufgabe n, Folie m)“.
- **Schneller, ohne an Qualität zu verlieren.** Das Modell schrieb das
  ganze Blatt dreimal (zweimal zum Ausprobieren, einmal als Antwort) —
  Ausgabe ist das Langsame. Jetzt schickt ein zweites Ausprobieren nur die
  geänderten Aufgaben (`aenderung`), und die Antwort darf
  `"=ausprobiert"` sein: Übernommen wird dann genau die Fassung, deren
  Bild das Modell gesehen hat.
- **Auch als PDF veröffentlichen:** `<Ordner>-arbeitsblatt.pdf` und
  `-loesung.pdf` neben den HTML-Dateien, gedruckt im abgeschotteten
  Probelauf aus genau der geprüften HTML-Datei. Eine eigene PDF gleichen
  Namens bleibt. „PDF ansehen“ öffnet es gleich im Reiter.

### Sicherheit

Vom `sicherheits-pruefer` vor dem Release geprüft, nachgebessert:

- **Das PDF wird über den eigenen Dienst gedruckt, nicht von `file://`.**
  Sonst hätte präparierter Code im `kern/` eines weitergegebenen Projekts
  eine lokale Datei — bis zum Schlüssel — ins veröffentlichte PDF holen
  können. Ein Test legt genau das an.
- „Extern öffnen“ startet nur, was geprüft wurde (kein 8.3-Kurzname, kein
  Verweis auf eine andere Endung).
- Eine HTML-Datei, die sich im Reiter wegleiten will, wird angehalten.
- Kleinere Grenzen: Quellen verlinken ohne Hänger, Zitate in Zitaten,
  Blob-Adressen freigegeben.
- **Prüfung:** `pruefe_ki_oberflaeche.py` wartete höchstens 15 s auf einen
  Probelauf, der bis 25 s brauchen darf — unter Last rot; jetzt 45 s.

## 0.9.0 — 30. November 2026

### Arbeitsblätter: Fassung 2

Anlass: „Die Arbeitsblätter von Slidewright sind um einiges schlechter als
die von Claude Code — es werden auch nicht die Dinge aus der
Bauteilbibliothek weiterverwendet.“ Nachgesehen, warum, und behoben:

- **Bauteile auf dem Blatt.** Ein Teil `abbildung` setzt ein Bauteil als
  Standbild — UML (`klassen`), Automat, Bitfeld, Speicherkarte, Pipeline,
  Zeitstrahl, Gitterwelt, Netz, Latenz —, auch halb aufgedeckt
  (`zeigen`), in der Lösung ganz. Das Modell nimmt die Bauteile der Folien
  mit denselben Optionen mit. Diagramme aus Strichen (`+---+`) werden
  abgelehnt.
- **Aufgaben mit Teilen a), b), c)**, jeder mit eigener Art. Neu: Code mit
  Syntaxfarben (hell, zum Hineinschreiben), Zuordnen, Kästen (Merke, Tipp,
  Wichtig), Selbsteinschätzung zu den Lernzielen.
- **Weniger halb leere Seiten.** Umgebrochen wird zwischen Teilen, mit
  „Fortsetzung“; das Modell sieht beim Ausprobieren jede Seite und bekommt
  „halb leer“, „Lösung länger als die Lücke“ und „Schrift unter 7 pt“
  gemeldet.
- **Das Modell sieht sein Blatt** (`ausprobieren` mit dem ganzen Blatt) —
  über das Abo kam das Blatt dabei zuerst nie an (derselbe Fehler wie
  früher bei `css`); jetzt reicht der MCP-Server jedes Feld der
  Werkzeugdefinition weiter.
- **Rückfragen meinen den angezeigten Vorschlag**, nicht das gespeicherte
  Blatt; der Vortrag geht bis 150 000 Zeichen ganz mit, darüber seine
  Texte; die Quellen aus dem README werden gelesen.
- Alte Blätter (Fassung 1) werden beim Setzen umgewandelt. Eine
  unveränderte alte `blatt.html` wird durch die neue ersetzt, eine eigene
  bleibt. Mit veraltetem `kern/` sagt die Werkstatt „erst kern/
  aktualisieren“.

### Für alle Runden

- **Gesendet wird erst, wenn der Vortrag geladen ist.** Vorher ging eine
  Runde, die zu früh abgeschickt wurde, still ohne Lesen und ohne
  Ausprobieren hinaus — gefunden im Messlauf.

### Messlauf gegen Claude Code

`werkstatt/test/messlauf_blatt.py`, OOP-Vortrag mit Skriptum, Wunsch
„Arbeitsblatt für eine Unterrichtsstunde (45 Minuten)“, beide über das
claude.ai-Abo, `claude-opus-5-5`, ein Lauf je Seite:

| | Slidewright 0.9.0 | Claude Code im Projektordner |
| --- | --- | --- |
| Dauer | 186 s | 305 s |
| Token hin (davon Cache) | 416 000 (354 000) | 3,28 Mio. (3,16 Mio.) |
| Seiten | 5 (nach 2× Ausprobieren, vorher 7) | 5 |
| UML als Bild | 3 | 2 |
| Quellen | Folie und Skriptum mit Zeilen | Folie und Skriptum-Abschnitt |

Ergebnis: gleichauf im Blatt, schneller und mit einem Achtel der Token.
Der Lauf vor den Korrekturen (ohne Lesen, ohne Ausprobieren) brauchte 6
Seiten mit einer halb leeren. Gleiche Schwäche auf beiden Seiten: ein
UML-Diagramm mit vier Klassen nebeneinander wird auf A4 unter 7 pt klein
— Slidewright meldet es, gelöst ist es nicht. Ein Lauf ist kein Beweis.

### Sicherheit (geprüft vom sicherheits-pruefer)

Kein hoher Befund. Behoben vor dem Release:
- Die Belege eines Bauteils (etwa ein Maschinenwort) standen im Quelltext
  der Schülerfassung — sie fallen dort jetzt weg.
- Eine eigene `blatt.html`, die sich nicht lesen lässt, blockierte das
  Übernehmen; ein veraltetes `kern/` gab beim Veröffentlichen eine weiße
  Seite statt eines Satzes.
- Präparierte Texte konnten den Satz des Codes und das Senden einer Frage
  zum Blatt um Sekunden aufhalten (begrenzte Ausdrücke).
- Bleibt, bewusst: `zeigen` blendet auf dem Schülerblatt aus — wer die
  Datei in der Konsole bedient, kann das Bauteil weiterschalten. Für ein
  Ergebnis, das geheim bleiben muss, eine Frage statt eines halben Bilds.

## 0.8.2 — 29. November 2026

### Sicherheit (geprüft vom sicherheits-pruefer)

Kein hoher Befund. Behoben vor dem Release:
- Der Vergleich vorher/nachher eines großen Blatts brauchte Gigabytes und
  konnte die Werkstatt abstürzen lassen. Jetzt bleiben gleiche Zeilen am
  Anfang und Ende draußen, und was dann noch zu groß ist, steht als „alles
  weg, alles neu“ da (gilt auch für Folien).
- Eine Lücke über 400 Zeichen in einer von Hand geänderten `blatt.js` wäre
  beim Veröffentlichen in der Schülerfassung geblieben — jetzt wird nicht
  veröffentlicht.
- Große abgelehnte Antworten werden bis 200 KB aufgehoben und ganz an das
  Modell zurückgegeben (vorher still nicht bzw. abgeschnitten).

### Arbeitsblatt: keine Grenzen mehr

Wieder scheiterte ein Blatt an einer Grenze, die das Modell nicht kannte:
eine Spaltenüberschrift mit mehr als 40 Zeichen. Jetzt gibt es bei
Arbeitsblättern keine Längen- und Mengengrenzen mehr — beliebig viele
Aufgaben, Spalten, Zeilen, Lernziele, Seiten, Zeichen. Geprüft wird nur
noch, was die Sache verlangt: jede Aufgabe nennt eine Quelle, eine Tabelle
hat etwas auszufüllen, eine Reihenfolge mindestens zwei Schritte, eine
Auswahl mindestens zwei Optionen, und die Lösung steht nur in `loesung` und
`[[ ]]`. Was bleibt, ist das Papier: Eine Aufgabe, die größer ist als eine
Seite, ist ein Befund.

## 0.8.1 — 29. November 2026

### Sicherheit (geprüft vom sicherheits-pruefer)

Kein hoher, kein mittlerer Befund. Behoben vor dem Release:
- „Korrigieren lassen“ zu einer Folie ging bei offener Blattansicht als
  Anfrage zum Blatt hinaus — die Ansicht schließt jetzt vorher.
- Ein Gehäuse ohne Arbeitsblatt zeigt für Blatt-Runden keine Knöpfe.
- Eine Lücke `[[…]]` hat höchstens 400 Zeichen; ein langer Text voller `[`
  wird schnell abgelehnt statt quadratisch lang geprüft.

### Arbeitsblatt: keine 400-Zeichen-Grenze mehr

Ein Arbeitsblatt mit der Aufgabe „aus einem Text Klassen ableiten und ein
UML zeichnen“ wurde abgelehnt: Der Text einer Frage durfte höchstens 400
Zeichen haben — und das Modell wusste es nicht. Jetzt haben der Text einer
Frage und die Anleitung keine eigene Grenze mehr (es zählen das ganze Blatt
und ob eine Aufgabe auf eine Seite passt), und die übrigen Grenzen stehen
in der Beschreibung, die das Modell bekommt.

### Arbeitsblatt: Neu prüfen und Korrigieren lassen

Ein abgelehntes Arbeitsblatt kostet keine Token mehr: Die Antwort wird
aufgehoben (in `.slidewright/chat.json`, wie bei Folien), auch nach einem
Neuladen.
- **Neu prüfen** prüft sie gegen den Stand von jetzt — ohne neue Anfrage.
- **Korrigieren lassen** schreibt den Wunsch ins Feld; beim Senden geht
  das abgelehnte Blatt einmal mit, und das Modell bessert es aus, statt
  neu anzufangen.

Die Runden zum Blatt stehen jetzt im Chatverlauf, mit „Arbeitsblatt ·“
davor.

## 0.8.0 — 29. November 2026

### Sicherheit (geprüft vom sicherheits-pruefer)

Kein hoher Befund. Behoben vor dem Release:
- Ein Feld `__proto__` im Arbeitsblatt hätte im Browser Text gezeigt, den
  keine Prüfung sah — und in der Schülerfassung behalten. Jetzt abgelehnt.
- Die Schülerfassung wurde aus der `blatt.html` im Projekt gebaut; lud die
  `blatt.js` anders, ging die Lösung mit. Jetzt immer aus der Vorlage der
  Werkstatt, mit Gegenprobe.
- Nach dem Veröffentlichen des Blatts sagt die Meldung, dass Lösung und
  `blatt.js` im Vortragsordner liegen und nicht mit hochgeladen werden
  dürfen.
- Das Kürzen der Bauteilbibliothek konnte bei einem präparierten `kern/`
  minutenlang rechnen; jetzt linear und begrenzt. Unklare Schreibweisen
  (`BAUTEIL?.x`, Aliase) behalten alle Bauteile, CRLF geht.
- *Im Explorer zeigen* startet den Explorer über seinen festen Pfad.
- Ein Vortrag namens `blatt` veröffentlicht nicht als `blatt.html`.
- Frühere Stände des Arbeitsblatts stehen im Verlauf und lassen sich
  zurücknehmen.
- Beim Präsentieren startet Senden in einem leeren Vortrag keinen ganzen
  Bau mehr (der liest im Projekt).

### Neu: Arbeitsblätter zum Vortrag

Knopf **Arbeitsblatt** (und *Datei → Arbeitsblatt …*): Über der Bühne
steht das Blatt des Vortrags, umschaltbar zwischen **Blatt** und
**Lösung**. Solange die Ansicht offen ist, fragt der Chat nach dem Blatt
statt nach der Folie — „3 Aufgaben, 30 Minuten, mit Lückentext“.
- Fünf Aufgabentypen nach dem Vorbild bewährter Arbeitsblätter: Tabelle zum
  Ausfüllen, Reihenfolge, Lückentext (auch Code), Ankreuzen, Frage mit
  Schreiblinien. Kopf mit Name/Klasse/Datum, Lernziele, „Das Wichtigste“,
  „Zum Mitnehmen“, Sozialform und Minuten je Aufgabe.
- Gesetzt auf A4, umgebrochen nie mitten in einer Aufgabe; Blatt und
  Lösung brechen gleich um. Ein Befund, wenn eine Aufgabe größer als eine
  Seite ist oder eine Musterlösung nicht in ihre Zeilen passt.
- Jede Aufgabe nennt ihre Quelle (Folie oder Datei mit Zeilen); sie steht
  klein auf dem Lösungsblatt. Die Karte warnt, wenn eine genannte Datei in
  der Runde nicht gelesen wurde.
- Das Blatt ist **Daten, kein Code**: `blatt.js` neben der `index.html`,
  `blatt.html` daneben läuft per Doppelklick (mit `#loesung` die Lösung).
  Geschrieben wird erst nach *Übernehmen*, der alte Stand kommt in den
  Verlauf.
- *Veröffentlichen* in der Ansicht legt zwei Dateien neben die
  `index.html`: `<Vortrag>-arbeitsblatt.html` (die Lösung ist **abgezogen**,
  nicht nur versteckt) und `<Vortrag>-loesung.html`. Drucken mit Strg+P.

Für ältere Vorträge bringt „kern/ aktualisieren“ die zwei neuen Dateien
(`kern/arbeitsblatt.js`, `kern/arbeitsblatt.css`) mit.

### Neu: Präsentieren aus der Werkstatt

**F5** (oder *Präsentieren*): die Bühne allein, Vollbild, Leertaste und
Pfeile blättern. **Strg+K** holt unten den Chat herauf — für eine
Kleinigkeit während des Vortrags. Gefragt wird dann nur auf Grundlage der
Präsentation: kein Lesen im Projekt, keine Quellen. Die Änderung geht
denselben Weg wie sonst (Probelauf, Diff, Klick). **Esc** schließt erst
den Chat, dann die Präsentation. Strg+K und Esc gehen auch, wenn man auf
die Folie geklickt hat.

### Neu: Bauteile `qlernen`, `backprop`, `bitfeld`, `pipeline`, `speicherkarte`

- **`qlernen`** — Q-Learning in derselben Gitterwelt wie `gitterwelt`:
  ε-gierig, mit Lernrate α, Klick für Klick nach 1, 10, 50, 200 Episoden,
  mit Lernkurve. Der Zufall kommt aus einer festen Saat — jeder Stand ist
  auf jedem Rechner und im PDF derselbe. Regler für α und ε, +1/+10/+100
  Episoden.
- **`backprop`** — Backpropagation an einem kleinen Netz: vorwärts, Fehler,
  δ Schicht für Schicht rückwärts, neue Gewichte, dann viele Epochen mit
  Lernkurve. Ein Klick auf ein Neuron zeigt seine Rechnung. Das Beispiel
  rechnet das bekannte 2-2-2-Netz nach (Fehler 0,298; neues Gewicht 0,359).
- **`bitfeld`** — ein Befehlswort oder Register als Bits, das Muster wie im
  Handbuch (`0000 11rd dddd rrrr`). Klick für Klick die Felder, am Ende Hex
  und Binär; Regler je Feld. `belege` rechnet Maschinenworte nach — alle
  mit avr-gcc geprüften Maschinenworte eines Vortrags zur Befehlssatzarchitektur stimmen.
- **`pipeline`** — Befehle in Stufen, Takt für Takt, mit und ohne
  Pipeline (k + n − 1 gegen n · k); wahlweise ein gemeinsamer Bus, dann
  wartet das Holen (Von Neumann gegen Harvard).
- **`speicherkarte`** — ein Adressraum als Band: Bereiche, Namen, Zugriff
  und Takte aus dem Material; eine Adresse zum Ziehen.

Keines kennt einen Chip oder Befehlssatz: Muster, Bereiche und Namen kommen
aus dem Vortrag (Regel 5).

### Geändert: Veröffentlichen legt die Datei neben die index.html

Statt eines Downloads liegt `<Vortrag>.html` jetzt im Vortragsordner, mit
*Im Explorer zeigen*. Eine eigene Datei mit diesem Namen wird nie
überschrieben — nur eine, die Slidewright selbst erzeugt hat.

### Geändert: Der Export lässt unbenutzte Bauteile weg

Eine veröffentlichte Datei enthält nur die Bauteile, die der Vortrag
aufruft (die Vorlage: 119 statt 250 KB). Spricht ein Vortrag `BAUTEIL`
anders an als mit `BAUTEIL.name(…)`, bleibt alles drin.

## 0.7.0 — 29. November 2026

### Sicherheit (geprüft vom sicherheits-pruefer)

Kein hoher Befund. Behoben vor dem Release:
- „Korrigieren lassen“ schickte sofort ab — jetzt steht der Wunsch im
  Feld, und die Sendezeile zeigt vorher, was mitgeht (auch der abgelehnte
  Vorschlag).
- Eine Antwort, die „Neu prüfen“ aus dem gespeicherten Verlauf holt, ist
  als solche gekennzeichnet; ebenso ein Wunsch aus dem Verlauf, den ↑
  zurückholt. Der Verlauf reist mit einem weitergegebenen Projekt mit.
- Der Sprechzettel konnte beim Blättern der Vorschau in die falsche Folie
  geschrieben werden; ein N tippte ein „n“ in den Zettel.
- Ein abgelehnter Vorschlag ging bei jeder weiteren Frage wieder mit —
  jetzt genau einmal.
- `gitterwelt` behauptete „stabil“, auch wenn die Werte bei γ = 1 ohne
  Ende wachsen; das steht jetzt da, und ein Beleg darauf ist ein Befund.
- Ein Stand aus dem Verlauf lässt sich während einer Frage nicht mehr
  zurückspielen.

### Neu: Bauteile `gitterwelt` und `netz`

Zwei Bauteile aus den Laboren eines Vortrags über Reinforcement Learning, allgemein gemacht:
- **`gitterwelt`** — ein Gitter mit Wänden und belohnten Feldern, als Text
  angegeben (`'S..#.'`). Klick für Klick die Wertiteration, am Ende die
  Politik und der Weg vom Start. Ein Regler für γ, ein Klick auf ein Feld
  zeigt seine vier Q-Werte und die Rechnung. Das Labyrinth des γ-Labors
  gibt genau die Zahlen von dort (Start 0,48 bei γ = 0,9; überall 1,00
  bei γ = 1).
- **`netz`** — ein kleines neuronales Netz (bis 4 Schichten, je bis 5
  Neuronen), Schicht für Schicht vorwärts gerechnet, mit Ziel auch der
  Fehler. Regler für die Eingaben, Wahl der Aktivierung, ein Klick auf ein
  Neuron zeigt seine Rechnung.

Beide rechnen jede Zahl selbst und prüfen `belege` aus dem Material nach.
Q-Learning mit Zufall und Backpropagation gehören noch nicht dazu.

### Behoben: Eine abgelehnte Antwort kostet keine Token mehr

Wer während einer Frage „kern/ aktualisieren“ klickte, bekam die Antwort
abgelehnt — geprüft wurde sie gegen den alten Stand, und die Token waren
weg. Jetzt:
- „kern/ aktualisieren“ ist gesperrt, solange eine Frage läuft.
- Eine abgelehnte oder veraltete Antwort hat **Neu prüfen**: dieselbe
  Antwort, gegen den Stand von jetzt geprüft, ohne neue Anfrage. Das geht
  auch nach einem Neustart (die letzten fünf werden aufgehoben).
- **Korrigieren lassen** schickt dem Modell den abgelehnten Vorschlag mit
  dem Grund, statt neu anzufangen.
- Fehlen die Bauteile, weil `kern/` veraltet ist, sagt das die Sendezeile
  schon vor dem Senden.

### Neu: Frühere Eingaben mit ↑ und ↓

Im Chat holt ↑ die vorige Eingabe zurück, ↓ die nächste — ganz unten
steht wieder, was gerade getippt war. In einem mehrzeiligen Wunsch
bewegen die Pfeile weiter den Cursor.

### Geändert: Der Sprechzettel steht auf der Folie

Der Sprechzettel wird jetzt direkt unten auf der Bühne bearbeitet — wo
ihn auch die Präsentation zeigt: Knopf im Werkzeugkasten oder N, zu mit
✕, N oder Esc. Das Band unten ist nur noch der Chat.

### Neu: Projektbaum und Folien einzeln zuklappen

Ein Klick auf „Projekt“ oder „Folien“ klappt den Teil zu; der andere
bekommt die ganze Höhe.

### Neu: Schließknopf für Sprechzettel und Übersicht in der Präsentation

Beide hatten nur Tastenkürzel. Ältere Vorträge bekommen den Knopf über
„kern/ aktualisieren“.

## 0.6.9 — 28. November 2026

### Sicherheit (geprüft vom sicherheits-pruefer)

Kein hoher Befund. Behoben vor dem Release:
- Das Fenster der Werkstatt war nur am Titel zu erkennen — wer die
  Werkstatt in einem normalen Browser öffnete, hätte dessen Fenster
  zuschneiden oder schließen können. Jetzt hat das Fenster ein eigenes
  Edge-Profil, und nur Fenster genau dieses Prozesses gelten.
- „Projekt schließen“ ließ einen Verweis auf das alte Projekt stehen,
  „Neuer Ordner“ lief nicht unter der Sperre eines Projektwechsels.
- Fehlende Prüfungen für „Neuer Ordner“ (Verweise, in einem Vortrag,
  Steuerzeichen, Tiefe).

### Behoben: Kein Sync-Dialog von Edge

Das Fenster der Werkstatt hat ein eigenes Edge-Profil, das sich nicht
von selbst mit einem Schul- oder Firmenkonto anmeldet und nichts
synchronisiert.


### Neu: Eine eigene Oberleiste

Oben steht jetzt eine Leiste wie in einem Programm: Slidewright, die
Menüs *Datei* (Projekt öffnen oder anlegen, neuer Vortrag, neuer Ordner,
veröffentlichen, Verlauf, Projekt schließen, beenden), *Bauteile* und
*Einstellungen*, daneben die offenen Vorträge, in der Mitte die
Verbindung zum Modell mit grünem Punkt, wenn sie bereit ist, und rechts
Minimieren, Maximieren, Schließen. Die Leiste von Edge ist weg.

### Neu: Die Verbindung zum Modell an einer Stelle

Ein Klick auf die Verbindung in der Mitte zeigt alle Wege: Claude Code
(anmelden, abmelden, neu anmelden), den eigenen API-Schlüssel und —
noch nicht angebunden — ChatGPT, Codex und Gemini. Wechseln geht mit
einem Klick.

### Geändert: Werkzeugkasten an der Folie, Eigenschaften nur bei Auswahl

Wählen, eine Stelle nach vorn oder hinten und Entfernen stehen jetzt am
rechten Rand der Folie. Die Eigenschaften gehen auf, sobald etwas gewählt
ist, und wieder zu, wenn die Auswahl gelöst wird. Die „Markierung“ ist
weg.

### Neu: Mehrere Folien in einer Anfrage

„Folie 3 ordnen, Folie 2 ein privates Property, Folie 5 klarer“ geht
jetzt in einem Wunsch: Das Modell bekommt die genannten Folien mit und
schlägt alle Änderungen auf einer Karte vor — je Folie ein Abschnitt im
Diff und ein Bild aus dem Probelauf, übernommen mit einem Klick.

### Geändert: Ziehen am Rand

Ein gewähltes Element verschiebst du, indem du seinen Rand greifst: Er
leuchtet auf, und der Zeiger wird zum Verschiebe-Symbol.

### Geändert: „2× ausprobiert“ heißt jetzt, was es ist

„Entwurf 2× auf der Bühne angesehen · nichts aus dem Projekt gelesen“ —
das Modell hat seinen Entwurf gezeichnet und das Bild angesehen, bevor es
antwortete.

### Behoben: Das Modell hörte nach drei Versuchen auf

Die Beschreibung des Werkzeugs sagte ihm noch „höchstens 3 Mal“ — gilt
jetzt die Einstellung (Vorgabe 10).

## 0.6.8 — 28. November 2026

### Sicherheit (geprüft vom sicherheits-pruefer)

Kein hoher Befund. Behoben vor dem Release:
- Eine neue Klasse konnte mit `~` oder `+` alle späteren Folien treffen
  (`.neu ~ .folie`) — diese Verbinder sind jetzt gesperrt.
- Der Stand von `eigen.css` vor einem Anhang lag zwar im Ordner, stand
  aber nicht im Verlauf und ließ sich nicht zurücknehmen.
- Das Protokoll ließ Pfade mit Leerzeichen (OneDrive), relative Pfade mit
  `\` und fremde Dateinamen teilweise stehen.
- Zwei Stellen, an denen ein unerwarteter Wert eine Runde beenden konnte.

Offen für später (niedrig): strengere Zeichenprüfung im CSS, negative
Abstände, Fehlerantworten fremder Anfragen bündeln, `HEAD` auf dem
Hauptport.

### Behoben: Über das Abo sah das Modell seine neuen Klassen nie

Beim Ausprobieren über Claude Code ging nur die Folie an die Werkstatt,
nicht das CSS — das Modell hielt den Weg für wirkungslos und machte die
Schrift kleiner oder brach Zeilen um. Im Vergleich mit Claude Code im
Vortragsordner danach: dieselbe Aufgabe in 55 statt 110 Sekunden, mit
einem Bruchteil der Token, und die bessere Folie.

### Behoben: Eine gute Folie galt beim Bau als gescheitert

Unter Last (drei Folien zugleich) wurde eine Probe verdrängt, deren
Probelauf noch wartete — die Folie meldete „baut sich nicht auf“. Jetzt
gilt eine Probe für genau ihren Probelauf, und ein leerer Probelauf ohne
Fehler wird einmal wiederholt.


### Neu: Das Modell darf eigene Klassen für eine Folie anlegen

Braucht eine Folie eine Anordnung, die es noch nicht gibt (eigene
Spalten, eine Breite, ein Abstand), schlägt das Modell neue Klassen für
`eigen.css` mit vor — auf der Karte als eigener Abschnitt, im Probelauf
schon wirksam, beim Übernehmen angehängt. Der alte Stand steht im
Verlauf als „eigen.css“ und lässt sich zurücknehmen. Bestehende
Regeln ändert es nie, und jede neue Klasse gilt nur für diese Folie.
Pixelpositionen (`position: absolute`, `top`/`left`, `transform`) sind
gesperrt — vorher wurde in solchen Fällen nur die Schrift kleiner.

### Neu: Ein Protokoll, nur auf diesem Rechner

Die Werkstatt schreibt mit, was passiert — Knöpfe, Runden, Dauer, Token,
Fehler —, je Tag eine Datei im Benutzerordner, nach 30 Tagen gelöscht.
Kein Folientext, kein Prompt, keine Pfade aus dem Projekt, und es wird
nirgends hingeschickt. Abschaltbar in den Einstellungen;
`python werkzeug/protokoll_auswerten.py` sagt, welche Fehler auftraten
und welche Knöpfe nie benutzt werden.

### Neu: Das Modell sieht seine Folie, bevor es antwortet

Das Modell kann einen Entwurf **ausprobieren**: Die Werkstatt zeichnet ihn
auf der echten Bühne und gibt ihm das Bild und den Befund zurück
(läuft hinaus, ragt in Titel oder Fußzeile, Fehler). Es bessert nach,
bevor ein Vorschlag zu dir kommt — von Haus aus höchstens zehnmal je
Anfrage, einstellbar unter *Einstellungen* (1 bis 30), beim
Bauen eines ganzen Vortrags je Folie. Geschrieben wird dabei nichts; jedes
Ausprobieren steht in der Liste der Runde.

### Behoben: `vorschau.py` zeigte ohne `-s` ein Mischbild

Ohne Schrittangabe stellte es Bauteile auf ihren Endstand, alles mit
`data-ab` blieb aber unsichtbar - etwa die Code-Zeilen neben einem
UML-Diagramm. Jetzt der echte Endstand mit allen Schritten. Der
PDF-Export war nicht betroffen.

### Geändert: Nur noch ein Knopf zum Senden

Den Knopf *Ganzer Vortrag* gibt es nicht mehr. Ein neuer Vortrag entsteht
über „+“; in einem leeren Vortrag baut *Senden* ihn ganz, sonst ändert es
die Folie.

## 0.6.7 — 28. November 2026

### Sicherheit (geprüft vom sicherheits-pruefer)

- Entfernen und Verschieben greifen keine Schablonen und keine
  Zeichenketten hinter einem `/` mehr an, und eine Selbstprüfung stellt
  sicher, dass sich nur Text ändert, nie Code.
- Ziehen in der Vorschau fragt im Werkstattfenster nach, bevor es
  schreibt — eine Folie kann so nicht selbst umsortieren.
- Entfernen nennt beim ersten Klick, was wegfällt.
- Ein Wagenrücklauf im Text macht beim Verschieben die Seite nicht mehr
  weiß; sehr große Folien frieren die Auswahl nicht mehr ein.

### Neu: Elemente entfernen und verschieben

An einem gewählten Element stehen jetzt *↑*, *↓* und *Entfernen*. Im
Wahlmodus lässt sich das gewählte Element auch ziehen — vor oder hinter
ein anderes, auch in die andere Spalte; ein Strich zeigt, wo es landet.
Geändert wird die Reihenfolge im Quelltext, nicht eine Position auf der
Folie. Was im Code entsteht (Bauteile, Helfer), geht über den Chat.
Ältere Vorträge bekommen das über „kern/ aktualisieren“.

### Geändert: Das Modell sieht die Nachbarfolien

Bei einer Änderung an einer Folie bekommt das Modell jetzt auch die
Folien davor und danach mit — „wie bei den anderen Folien“ funktioniert.
Die Sendezeile nennt sie als eigenen Teil.

### Geändert: UML Mitglied für Mitglied

`BAUTEIL.klassen` kann eine Klasse Zeile für Zeile aufdecken
(`aufdecken: "mitglieder"`), zeichnet die Trennstriche aus dem PlantUML
(etwa um den Konstruktor) und bläst eine einzelne Klasse nicht mehr auf.

### Behoben: Limits, Anmeldung und Verbindungsabbrüche

- Ist das Limit des claude.ai-Abos aufgebraucht (5 Stunden oder Woche),
  die Anmeldung abgelaufen oder das API-Guthaben leer, hält ein Bau an:
  Was fertig ist, bleibt, die übrigen Folien bleiben offen, und die Karte
  sagt warum — beim Limit auch, wann es wieder geht. Vorher scheiterte
  jede übrige Folie, und die Karte sagte „Fertig gebaut“.
- Bei abgelaufener Anmeldung oder fehlendem Schlüssel geht das Blatt
  zum Beheben gleich auf.
- Überlastung, Drosselung und Verbindungsabbrüche: Die Folie wird nach
  5, 15 und 30 Sekunden noch einmal gebaut, erst dann hält der Bau an.
- Ein Fehler mitten in einer Antwort der API wird verständlich gemeldet
  statt als „Unerwarteter Fehler“.

## 0.6.6 — 28. November 2026

### Sicherheit (geprüft vom sicherheits-pruefer)

- Ein PlantUML-Text mit einer sehr langen Zeile ließ das Bauteil
  `klassen` fast zwei Minuten rechnen — die Vorschau hing. Jetzt in
  Millisekunden, und Zeilen über 200 Zeichen sind ein Befund.
- Bauteil-Optionen namens `__proto__`, `constructor` oder `toString`
  galten als bekannt; jetzt sind sie eine unbekannte Option.
- Behoben: Die Karte eines Vorschlags nannte „ragt … px“ doppelt.

### Neu: `BAUTEIL.klassen` — UML-Klassendiagramme aus PlantUML

Ein Klassendiagramm, wie es im Skriptum als PlantUML steht, wird zum
Bauteil: Basisklassen oben, Klick für Klick eine Klasse dazu. Eine Klasse
anklicken zeigt, was sie selbst hat, was sie erbt, was sie überschreibt
und ob sie ein Interface erfüllt; ein Haken zeigt nur, was von außen
sichtbar ist. Alles wird aus dem Diagramm gerechnet. Was das Bauteil
nicht versteht, meldet es mit Zeilennummer.

### Behoben: Schrift in Bauteilen war immer 13 px

Größen und Hervorhebungen von Beschriftungen in Automat, Zeitstrahl und
Latenz kamen nie an. Jetzt stimmen sie; die Bauteile sind deutlich
besser lesbar. Ältere Vorträge bekommen das über „kern/ aktualisieren“.

### Neu: Die Bauteilbibliothek zum Ausprobieren

Der Knopf *Bauteile* in der Kopfleiste blendet über der Bühne alle
Bauteile ein. Jedes läuft auf seiner eigenen Folie und lässt sich dort
ausprobieren — durch die Schritte klicken, bedienen. Daneben steht, wofür
es passt und wofür nicht. *Als neue Folie einfügen* übernimmt genau diese
Folie in den Vortrag.

### Behoben: Inhalt, der über den Titel ragt, bleibt nicht mehr unbemerkt

Die Prüfung eines Vortrags (auch der Probelauf beim Bauen) sah nur, was
unten aus der Bühne lief. Ein zu hoher, mittig gesetzter Inhalt ragte
nach oben über Titel und Lead, ohne Befund. Jetzt wird das gemessen und
genannt, und beim Bau eines Vortrags wird die Folie dann ein zweites Mal
gebaut. Ältere Vorträge bekommen die neue Prüfung über „kern/
aktualisieren“.

### Behoben: `vorschau.py -o` schrieb neben den Vortrag

Mit absolutem Pfad landeten die Bilder neben dem Vortrag statt im Ziel.

## 0.6.5 — 27. November 2026

### Behoben: Seitenleisten docken am Chat an

In 0.6.4 lag die Folienliste bei hochgezogenem Chat ganz darunter — die
linke Leiste scrollte als Ganzes, sichtbar blieb nur der Projektbaum.
Jetzt enden beide Leisten an der Oberkante des Chats: Projektbaum und
Folienliste teilen sich links den Platz und scrollen je für sich, rechts
bleibt der Kopf beim Scrollen stehen. Der Chat lässt sich nur so weit
hochziehen, dass den Leisten 340 px bleiben.

## 0.6.4 — 27. November 2026

### Geändert: Seitenleisten in der Breite ziehen

Linke und rechte Leiste lassen sich an ihrer Innenkante breiter oder
schmaler ziehen; die Breite bleibt gemerkt. Wird der Chat unten höher,
verschwinden die Leisten nicht mehr darunter — sie werden kürzer und
lassen sich scrollen.

### Geändert: Man sieht, woran gebaut wird

Beim Bau eines Vortrags zeigt ein Balken mit einem Abschnitt je Folie,
was fertig ist und woran gerade gearbeitet wird; die laufenden Folien
sind in der Liste hervorgehoben. Ein fortgesetzter Bau baut gleich drei
Folien zugleich.

## 0.6.3 — 27. November 2026

### Geändert: Ein Vortrag baut sich schneller

Drei Folien entstehen jetzt zugleich statt nacheinander; die erste baut
allein und ist das Vorbild der übrigen. Und eine Folie liest nur noch den
Abschnitt des Skriptums, den die Gliederung ihr nennt, statt das ganze
Skriptum jedes Mal neu.

### Geändert: Der Chat ist ruhiger

Beim Bau eines Vortrags steht je Folie eine Zeile — ein Klick klappt
Bild, Hinweise und Knöpfe auf, ein zweiter zu. Ein Befund steht nur noch
da, wo es einen gibt. Die Leseliste einer Anfrage ist eine Zeile mit dem
jeweils letzten Lesen, die ganze Liste aufklappbar; das Bild in der Karte
einer Änderung ebenso.

### Behoben: Ein Bau brach mittendrin ab

0.6.2 beendete die Werkstatt, wenn sich ihr Fenster 5 Minuten nicht
meldete — auch mitten im Bau eines Vortrags („Zwischenstand nicht
gesichert: failed to fetch“). Jetzt beendet sie sich nie, solange eine
Anfrage ans Modell läuft, und wartet sonst 30 Minuten. Ist sie doch weg,
steht da, was zu tun ist; ein unterbrochener Bau lässt sich nach dem
Neustart fortsetzen.

## 0.6.2 — 27. November 2026

### Behoben: Die Werkstatt lief nach dem Schließen weiter

Wer das Fenster schloss, beendete nur das Fenster: Der Dienst dahinter
lief unsichtbar weiter, und der Ordner der Werkstatt ließ sich nicht mehr
löschen. Jetzt beendet sich die Werkstatt wenige Sekunden nach ihrem
Fenster von selbst.

## 0.6.1 — 27. November 2026

### Geändert: Ein Projekt ist der Ordner, den du im Dialog wählst

„Projekt öffnen oder anlegen …“ öffnet den Ordnerdialog: einen Ordner
wählen, in dem deine Unterlagen schon liegen, oder dort mit „Neuer
Ordner“ einen anlegen. Vorher legte „Neues Projekt“ immer einen leeren
Ordner an, und die Unterlagen kamen nicht hinein. In der Liste der
letzten Projekte entfernt ✕ einen Eintrag (der Ordner bleibt), und ein
Knopf zeigt den Ordner im Explorer — dort lässt er sich löschen.

## 0.6.0 — 27. November 2026

### Neu: Das Projekt als Dateibaum, und ein Vortrag entsteht im Chat

Links steht das ganze Projekt wie in VS Code: Ordner auf- und zuklappen,
ein Vortrag öffnet sich mit einem Klick, „+“ an einem Ordner legt dort
einen neuen an. Dateien, aus denen ein Vortrag entstehen soll, markiert
man mit ◎ — das Modell liest sie zuerst. Ein neuer Vortrag beginnt mit
einer Titelfolie; im Chat beschreibt man, was er zeigen soll, und die
Werkstatt baut ihn ganz: Gliederung, Folie für Folie, „Alle übernehmen“.
„Ordner öffnen“ steht jetzt vor „Neuer Projektordner“.

## 0.5.0 — 26. November 2026

Die Werkstatt sieht aus wie das Design-Template, und zum ersten Mal kann
sie ein Modell fragen.

### Behoben: Das Zip ließ sich nicht überall auspacken

Das Zip hatte über 3 500 Dateien, fast alle aus dem Paket `anthropic`,
mit Pfaden bis 160 Zeichen. Der Explorer brach beim Auspacken in einen
tiefen Ordner ab, und der erste Start dauerte bis zu 40 Sekunden, weil
der Virenscanner jede Datei einzeln prüfte. Jetzt liegen die Pakete
gebündelt in einer Datei: unter 100 Dateien, kein Pfad über 120 Zeichen,
der erste Start in wenigen Sekunden.

### Neu: Latenz zum Drehen

`BAUTEIL.latenz` zeigt, wofür eine Wartezeit draufgeht: Nachrichten
zwischen Browser, Server oder Datenbank als schräge Pfeile, Klick für
Klick, die Summe gerechnet. Das Publikum dreht an der RTT und sieht, wie
alles mitwächst, oder schaltet den Verbindungsaufbau ab. Eine Zahl, die
nicht aus dem Material stammt, steht als „angenommen“ auf der Folie.

### Neu: Ältere Vorträge bekommen die Bauteile

Ist das `kern/` eines Vortrags älter als das der Werkstatt, steht links
über den Folien ein Hinweis. Ein Klick fragt und nennt, was ersetzt wird,
der zweite bringt `kern/` auf den neuen Stand und trägt die Bauteile in
die `index.html` ein. `folien.js` bleibt, wie sie ist. Der alte Stand
liegt im Verlauf und lässt sich dort mit einem Klick zurückholen. Bricht
das Ersetzen mittendrin ab, weil eine Datei geöffnet ist, bleibt alles
beim alten Stand.

### Neu: Zeitstrahl, und Folien mit Bauteil ohne Chat

`BAUTEIL.zeitstrahl` legt Ereignisse auf eine Zeitachse und deckt sie
Klick für Klick auf, jedes mit dem Abstand zum vorigen. Das Publikum
klickt zwei Ereignisse an und sieht den Abstand dazwischen — gerechnet,
nicht abgeschrieben. Im Folienbaum legt ein neuer Knopf neben „+“ eine
Folie mit einem Bauteil an, fertig zum Anpassen, ganz ohne Modell.

### Behoben: Gebaute Folien, die aus der Bühne laufen

Beim Bauen eines ganzen Vortrags galt eine Folie, die zu hoch war, als
fertig — der Befund stand klein daneben, und „Alle übernehmen“ schrieb
sie so. Jetzt fragt die Werkstatt in diesem Fall von selbst ein zweites
Mal, mit dem Maß. Klappt das nicht, bleibt der erste Versuch mit Befund
stehen, und die Summenzeile sagt, wie viele Folien einen haben.

### Neu: Bauteile, die schon funktionieren

Die erste geprüfte Bauteilbibliothek: `BAUTEIL.automat` zeichnet einen
endlichen Automaten aus Zuständen und Übergängen, lässt ihn Klick für
Klick eine Eingabe abarbeiten und sagt am Ende selbst „angenommen“ oder
„abgelehnt“ — gerechnet vom Bauteil, nicht vom Modell. Das Publikum kann
eigene Eingaben eintippen. Das Modell kennt das Bauteil und setzt es ein,
statt eine Zeichnung zu erfinden; falsche Angaben zeigen auf der Folie,
was nicht stimmt, statt einer leeren Seite. Alle Beispiele stehen in
`galerie/`.

### Neu: Mehrere Vorträge als Reiter

Oben stehen die offenen Vorträge des Projekts als Reiter, wie in einer
Entwicklungsumgebung. Ein Klick auf einen Vortrag links öffnet ihn als
neuen Reiter, der Wechsel lädt nichts neu — Ungespeichertes und laufende
Fragen bleiben. ● heißt ungespeichert, ⟳ arbeitet; Schließen fragt dann
noch einmal. Strg+Bild auf/ab blättert durch die Reiter. Welche offen
waren, merkt sich die Werkstatt je Projekt. Gebaut wird ein ganzer
Vortrag in einem Reiter zur Zeit — auch wenn mehrere Reiter im selben
Augenblick fragen.

### Sicherer: Löschen, Einfügen, Schreiben

Eine Folie, die sich ihre Zeile mit anderem Code teilt, wird nicht mehr
über die Werkstatt gelöscht (es ginge Code mit verloren). Ein Vorschlag,
der heimlich eine zweite Folie anlegt, fällt durch. Und hat jemand die
`folien.js` inzwischen in einem Editor geändert, überschreibt die
Werkstatt das nicht mehr, sondern bittet ums Neuladen.

### Neu: Folien einfügen und löschen

Im Folienbaum legt „+“ eine neue Folie nach der aktuellen an, ✕ löscht
eine (zweiter Klick bestätigt). Im Chat kann das Modell jetzt auch eine
neue Folie direkt nach der aktuellen vorschlagen oder die aktuelle
löschen - die Karte sagt, was geschieht, der Unterschied zeigt die ganze
Folie. Alles mit Schnappschuss; die Foliennummern im Chatverlauf ziehen
mit.

### Neu: Ein ganzer Vortrag über den Chat

Wunsch eintippen, *Ganzer Vortrag*: Das Modell liest im Projekt und
schlägt eine Gliederung vor (Titel, Kernaussage, Quellen je Folie). Du
änderst, streichst, ordnest um, dann wird Folie für Folie gebaut - jede
im Probelauf geprüft, mit Bild. Durchblättern, einzelne neu machen oder
weglassen, Quelltext jeder Folie aufklappbar; erst *Alle übernehmen*
schreibt, mit Schnappschuss des alten Stands. Die README des Vortrags
bekommt einen Abschnitt *Quellen*. Ein unterbrochener Bau lässt sich nach
dem Neustart fortsetzen.

### Behoben: Der Probelauf sah Folien ohne Stil

Jede geprüfte Folie lief bisher ohne stil.css - das Bild auf der Karte
zeigte Times auf Weiß, und „passt auf die Bühne“ maß das Falsche.

### Neu: Einstellungen - keine Obergrenze fürs Lesen, außer du willst eine

Das Modell darf im Projekt von Haus aus unbegrenzt lesen; jedes Lesen
erscheint weiter sofort im Chat, *Stopp* hält an. Über das neue Blatt
*Einstellungen* (Kopfleiste) lassen sich zwei Obergrenzen setzen: je
Anfrage und je ganzem Vortrag. Sie gelten für alle Projekte auf diesem
Rechner und stehen nie in einem Vortrag. Die Sendezeile nennt, was gilt.

### Neu: Ein Projekt ist ein Ordner mit Unterlagen, Vorträge liegen darin

Ein Projekt ist jetzt der Ordner mit deinen Unterlagen — Skripten,
Übungen, anderen Vorträgen. Das Modell darf darin lesen; geschrieben wird
nur in die Vorträge darin. Links stehen die Vorträge des Projekts, ein
Klick öffnet einen anderen, „+“ legt einen neuen an (vorgeschlagen:
`vortraege/<Name>`, mit eigener Kopie von `kern/`). „Neues Projekt“ legt
einen leeren Ordner an. Ein Vortragsordner wie früher öffnet sich weiter
als sein eigenes Projekt. Die Felder *Unterlagen* und *Vorlagen* sind
weg — sie sind jetzt das Projekt selbst. Die Vorschau liefert nur den
Vortrag aus, nie die Unterlagen daneben.

### Neu, nur für den eigenen Rechner: das Modell über das Abo

Oben in der Kopfleiste wählbar: API-Schlüssel oder claude.ai-Abo über
Claude Code (gemerkt im Benutzerordner; `werkstatt.py --abo` startet gleich
damit). Ein Klick auf den gewählten Weg öffnet sein Blatt; bei Claude Code
mit Anmeldestand und *Im Browser anmelden* / *Abmelden* — Zugangsdaten
sieht die Werkstatt nie. Claude Code läuft dabei ohne jedes Werkzeug in einem leeren
Wegwerfordner; ruft es doch eines, wird abgebrochen und verworfen. Die
Sendezeile nennt den Weg. Nicht zur Weitergabe gedacht — siehe `CLAUDE.md`.
Erster echter Lauf der Schleife darüber: bestanden.

### Neu: Das Modell liest im Projekt

Beim Chat darf das Modell jetzt im offenen Projekt nachschlagen — Ordner
ansehen, Dateien lesen, suchen. Vorher nennt die Sendezeile den Rahmen
(welches Projekt, wie viel höchstens), während der Antwort erscheint jedes
Lesen sofort mit Pfad und Zeichen, ein Stopp hält die Runde an. Nie
gelesen: Punktdateien wie `.env`, Schlüssel- und Passwortdateien, Dateien,
die OneDrive nur online hält, Binärdateien; nichts außerhalb des
Projektordners, auch nicht über Verknüpfungen. Ein Baustein für jeden Weg
zum Modell (über MCP für Claude Code — und später Codex oder Gemini CLI).

### Neu: Projekte

Ein Projekt ist ein Ordner mit einem Vortrag, den man wählt und dem man
damit vertraut. `werkstatt.py` ohne Argument zeigt eine Startseite mit den
letzten Projekten; links oben in der Werkstatt steht das offene, ein Klick
zeigt die anderen. *Neues Projekt* legt einen Ordner mit den Dateien der
Vorlage und einer Kopie von `kern/` an — er läuft danach für sich, per
Doppelklick. Gewechselt wird im laufenden Dienst, mit neuer Vorschau; ein
alter Tab kann danach nicht mehr ins neue Projekt schreiben (409).
Laufwerke, Benutzer-, System- und Programmordner werden nie Projekt;
Desktop, Dokumente, Downloads nur nach Rückfrage. Die Liste liegt im
Benutzerordner, nie im Projekt.

**Sicherheit:** Bei einem Vortrag außerhalb von Slidewright ging bisher sein
ganzer Elternordner an die Vorschau (`/extern/`). Jetzt nur noch sein
eigener Ordner und `kern/`. Die Prüfung des `sicherheits-pruefer` fand
dazu fünf Lücken im neuen Code — ein Umweg über `..%2f` am Hauptport,
Netzwerkpfade in gemischter Schreibweise, „Neues Projekt“ in gesperrten
Ordnern, Proben über einen Wechsel hinweg, ein NUL im Pfad — alle behoben
und mit Prüffällen belegt.

### Neu: Slidewright als portabler Ordner

`python werkzeug/zip_bauen.py` baut `dist/Slidewright-<version>-win64.zip`
(etwa 20 MB): auspacken, `Slidewright.cmd` doppelklicken — kein Python
nötig, keine Installation, kein Adminrecht. Darin Python 3.15.2
(embeddable) mit allen Paketen. In den Programmordner wird nie
geschrieben; die Vorlage darin wird nur kopiert. Der Dateidialog ist jetzt
der des Explorers (ohne tkinter).

### Neu: Veröffentlichen — ein Vortrag als eine Datei

Ein Knopf in der Kopfleiste lädt den Vortrag als eine einzige `.html`
herunter: Stil und Skripte eingebettet, läuft per Doppelklick und offline.
Chat, Unterlagen, Verlauf und Pfade dieses Rechners gehen nicht mit;
Webschriften aus dem Netz werden entfernt und genannt. Geprüft: keine
einzige Netzanfrage beim Öffnen, jede Folie zeichen- und pixelgleich mit
dem Original. Auch ohne Werkstatt: `python host/lokal/einzeldatei.py`.

### Geändert: Farben nach `design_template/DESIGN.md`

Die Werkstatt hat die Palette aus `DESIGN.md`: Graphit in vier Stufen,
Kupfer als Akzent, Bernstein für Achtung, Blau nur für Messwerte, Diff mit
Rand links. Knöpfe mit feiner Kontur, Radien 4/8/12 px, keine weichen
Schatten. Jeder Kontrast ist nachgerechnet; auf Kupfer steht deshalb
dunkle Schrift. Nebenbei behoben: vier Stellen mit 10,5 px Schrift.

### Neu: Das Band unten lässt sich in der Höhe ziehen

Die Kante zwischen Bühne und Sprechzettel/Chat lässt sich mit der Maus
ziehen, mit den Pfeiltasten verschieben, per Doppelklick zurücksetzen.
Die Höhe wird je Reiter gemerkt; die Bühne behält immer mindestens 180 px,
auch wenn das Fenster kleiner wird.

### Neu: Abdeckung messen

`python werkzeug/abdeckung.py` lässt alle Prüfungen laufen und misst dabei,
welcher Code wirklich ausgeführt wird — JavaScript über Chrome, Python über
coverage.py, auch im Dienst als Unterprozess. Neue Prüfungen dazu:
`pruefe_werkstatt.py` (Klammerprüfung mit Kommentaren, Ausdrücken und
Schablonen, Vortragsnamen, gemerkter Weg, Dateidialog, Start mit falschen
Argumenten), Fehlerwege des Dienstes in `pruefe_dienst.py`, lange Felder
und Verschieben an ungültige Stellen in `test.html`. Behoben dabei: Die
erste Zeile eines umbrochenen Felds wurde zu lang.

### Behoben: Element wählen bei Tabellen

Eine gewählte Tabellenzeile zeigte nur ein Wort zum Ändern, der Rest stand
gesperrt darüber. Jetzt bekommt jedes Textstück ein eigenes Feld, in
Lesereihenfolge; was nicht eindeutig im Quelltext steht, steht gesperrt da
und sagt, warum. Gesucht wird nur noch in Zeichenketten — ein angeklicktes
Wort kann keinen Schlüssel und keine Variable mehr treffen. Anführungs-
zeichen, Backslash und `${` werden passend zur Zeichenkette maskiert,
`&` in Texten mit Entitäten wird zu `&amp;`.

### Neu: Eine Folie vom Modell ändern lassen

Im Reiter *Chat* sagen, was an der aktuellen Folie anders werden soll —
oder erst auf ein Element zeigen. Unter der Eingabe steht, **bevor**
gesendet wird, was hinausginge: Modell, Anleitung, Dateikopf, Folie,
Auswahl, Wunsch, je mit Zeichen. Unterlagen gehen in diesem Schritt nicht
mit, und das steht auch da.

Die Antwort ist eine **Karte**, kein Fließtext: was das Modell sagt, ob der
Vorschlag läuft (geprüft in einem versteckten Rahmen, bevor irgendetwas
geschrieben ist), die Folie klein im Endzustand, der Unterschied — und
*Übernehmen* oder *Verwerfen*. Übernehmen geht denselben Weg wie eine
Änderung von Hand, mit Schnappschuss; zurück über den Verlauf.

Rückfragen wie „kürzer" oder „nein, wie vorher" verstehen sich: Die
letzten Wechsel zur selben Folie gehen mit, sichtbar in der Sendezeile.
Der Chatverlauf liegt in `werkstatt.json` und ist beim nächsten Öffnen
wieder da — zum Nachlesen; übernehmen lässt sich davon nichts mehr.

Fehlt dem API-Konto Guthaben, sagt die Werkstatt das auf Deutsch und
dazu, dass ein claude.ai-Abo die API nicht abdeckt.

Abgelehnt wird ein Vorschlag, der Helfer erfindet (`H.zeitstrahl()`),
`style`-Attribute setzt, `document` statt `el` abfragt oder die Datei
zerbricht. Neue Zahlen sperren nicht, werden aber genannt.

Braucht einmal `pip install anthropic` und einen Schlüssel; ohne beides
läuft alles andere wie bisher.

### Neu: Aussehen nach dem Design-Template

Dunkel, Orange für die Bedienung (die Folien bleiben violett), Systemschrift.
Schlüssel und Unterlagen als Chips in der Kopfleiste, Seitenleisten
einklappbar (Strg+B, Strg+Alt+B). Am gewählten Element ein Rahmen mit
Etikett und eine Leiste *Text bearbeiten* · *Mit KI anpassen*. Markierten
Text einfärben (hervor, gut, schlecht, warn) im Feld der Auswahl und im
Folienkopf.

### Behoben

- **Nach jedem Speichern sprang die Vorschau auf Folie 1** — und die
  Werkstatt glaubte das auch, sodass die nächste Änderung in der falschen
  Folie gesucht wurde.
- **Die Sprechzettel-Vorschau zeigte bei jedem Start „Ungesetzt"** und den
  Zettel der Startfolie: Die Frist einer verlorenen ersten Anfrage
  überschrieb die richtige Anzeige.
- **Der Chat-Reiter zeigte weiter den Sprechzettel.**
- **Im kleinen Fenster blieben für die Folienliste anderthalb Zeilen.**
- **`vorschau.py --pruefen` sah bei einem Laufzeitfehler nur eine leere
  Seite.** Jetzt nennt es den Fehler mit Folie und Stelle — auch Fehler in
  `start()` und `schritt()`, die die Druckvorbereitung bisher stumm
  verschluckte.

### Sicherheit — vor dem ersten echten Lauf

Ein Angriffstest und der `sicherheits-pruefer` haben gefunden, was vor dem
ersten Modellaufruf zu sein hatte:

- **Ein Vorschlag konnte beim bloßen Anzeigen schreiben.** Seine Probe lief
  mit derselben Herkunft wie die Werkstatt. Jetzt abgeschottet, ohne Token,
  mit CSP ohne Netz.
- **Der Diff konnte Code verschweigen**, der hinter dem Folienblock
  eingeschmuggelt war. Jetzt wird abgelehnt, was über die Folie hinausreicht.
- **Bei einem Vortrag im Benutzerordner lag der Schlüssel unter `/extern/`
  offen**, ohne Token. Jetzt gehen Punktordner, Schlüsseldateien und
  `werkstatt.json` nie statisch hinaus, und der Host-Kopf wird geprüft.
- **Auch abgeschottet konnte ein Vorschlag noch senden** — per
  Selbstnavigation und WebRTC, an jeder CSP vorbei. Jetzt läuft ein
  Vorschlag gar nicht mehr in der Werkstatt, sondern im Gehäuse in einem
  Chrome ohne Netz; die Karte zeigt ein Bild der Folie.
- Der Diff ließ sich mit unsichtbaren Steuerzeichen fälschen; Ordnerlisten
  waren ohne Token lesbar; die Sendezeile verschwieg die Gliederung;
  Abschnitte im Prompt ließen sich fälschen; HTML im Sprechzettel lief
  ungefiltert in die Werkstatt (jetzt Erlaubnisliste, kein SVG, nichts
  von außen).
- **Ein übernommener Vorschlag lief mit allen Rechten der Werkstatt** —
  die Vorschau hatte denselben Ursprung. Jetzt kommt sie von einem zweiten
  Port, der Hauptport liefert keine Vortragsdateien mehr, und der
  Vorschau-Rahmen ist abgeschottet.
- Ein Vorschlag konnte im Probelauf eine Datei in `Downloads` legen; jetzt
  landet sie im Wegwerfprofil.

### Werkzeug

`python werkzeug/werkstatt_bild.py` nimmt die Werkstatt selbst als Bild auf
und meldet jede Zeile in der Konsole; der Skill `/werkstatt-ansehen` sagt,
worauf man im Bild achtet.

## 0.4.0 — 6. November 2026

Zwei Dinge, die vor der KI-Schleife dran waren: an echtem Material
arbeiten können, und ein Weg zurück.

### Neu: Vorträge außerhalb des Projekts

```bash
python host/lokal/werkstatt.py "…/anderes-repository/vortraege/mein-vortrag"
```

Bisher sah die Werkstatt nur Ordner neben `kern/` — also genau einen
Vortrag, die Vorlage. Jetzt nimmt sie auch einen Pfad.

Ausgeliefert wird dafür der **Elternordner** unter `/extern/`, nicht nur
der Vortrag: Eine `index.html` lädt ihre Engine über `../kern/` oder
`../gemeinsam/`, und ohne die Nachbarn bliebe die Vorschau weiß.
Geschrieben wird trotzdem nur die eine `folien.js` — der Schreibweg kennt
diesen Umweg nicht.

In der Kopfleiste steht dann „· extern", der volle Pfad hängt am Namen.

### Neu: Verlauf — das Rückgängig, das dieses Fenster nie hatte

**Vor jedem Schreiben** legt das Gehäuse den alten Stand weg, in
`<vortrag>/.slidewright/verlauf/`. Der Knopf *Verlauf* zeigt die Liste, zu
jedem Eintrag den Unterschied zum jetzigen Stand, und stellt ihn auf
Knopfdruck wieder her.

In VS Code besorgt das Strg+Z. Im eigenen Fenster gab es nichts dergleichen
— und harte Regel 7 verlangt, dass jede Modelländerung umkehrbar ist. Das
Netz muss vor dem ersten Modellaufruf stehen, nicht danach.

Das Wiederherstellen geht durch **denselben** Schreibweg wie alles andere,
ist also selbst wieder zurücknehmbar. Dieselbe Diff-Darstellung wird später
die Änderungskarte des Chats benutzen.

Aufgehoben werden die letzten 40. Ein Schreiben, das nichts ändert, legt
nichts weg — sonst wäre die Liste nach zehn Klicks unlesbar.

### Zwei Fehler, die der Prüfstand gefunden hat

- **Ein Schreiben ohne Änderung erzeugte einen Schnappschuss.** Jetzt
  passiert gar nichts, wenn der neue Text dem alten gleicht.
- **`/extern/../../irgendwas` beendete die Verbindung, statt 404 zu
  sagen.** Der Wächter gab einen Pfad mit NUL-Byte zurück, und daran wirft
  schon `os.path.isdir()`. Abgewiesen wird jetzt mit einem gültigen
  Dateinamen, den es nicht gibt.

### Prüfungen

**202** insgesamt, 50 neue: 25 für den Verlauf (reines Python) und 25 im
Dienst für Verlauf, Lage und den externen Vortrag — darunter, dass der
Nachbarordner ausgeliefert wird, aber nichts darüber.

## 0.3.1 — 6. November 2026

### Neu: der API-Schlüssel wird in der Oberfläche eingetragen

Oben in der Leiste steht, ob einer hinterlegt ist. Abgelegt wird er im
Benutzerprofil — `%APPDATA%\Slidewright\anthropic.schluessel`, unter Linux
und macOS `~/.config/slidewright/` —, nie im Projekt und nie in einem
Vortrag. `ANTHROPIC_API_KEY` hat Vorrang, und das Feld sagt es dazu.

**Dafür musste eine Regel genauer werden.** In `CLAUDE.md` stand „Der
Schlüssel erreicht den Browser nie". Beim Eintippen tut er das sehr wohl.
Richtig ist: Er geht **nur in eine Richtung**. Hinein — einmal, über
127.0.0.1, mit Token. Heraus nie: nicht in eine Antwort, nicht in ein
Protokoll, nicht in eine Fehlermeldung. Zu sehen gibt es nur, ob einer da
ist, woher er kommt und seine letzten vier Zeichen.

Der Prüflauf trägt einen erfundenen Schlüssel ein und sucht ihn danach in
jeder Antwort. Er läuft dabei gegen ein eigenes Benutzerprofil — ein
Prüflauf, der den echten Schlüssel überschreibt, wäre keiner.

Ohne Schlüssel läuft alles außer dem Chat, den es noch nicht gibt.

## 0.3.0 — 5. November 2026

Fahrplan 2: **Unterlagen und Vorlagen**, noch ganz ohne Modell. Erstes
Release, das nur das Python-Gehäuse betrifft — `vscode` und `tauri` sind
eingefroren und bleiben auf 0.2.1.

### Neu: das Material, aus dem ein Vortrag entsteht

Unter der Folienliste hängen jetzt **Unterlagen** (Ordner oder einzelne
Dateien) und **Vorlagen** (andere Vorträge als Vorbild). Ausgewählt wird
über den Dialog des Betriebssystems — der Browser darf echte Pfade nicht
erfahren, also wählt das Gehäuse.

Jede Zeile zeigt Dateizahl und **Zeichen**, der Haken entscheidet, was
mitginge, und die Summe steht oben in der Leiste. Zwei Ordner sind schnell
70 000 Zeichen.

**Das ist harte Regel 6, vorgezogen:** Vor dem Senden steht auf dem
Bildschirm, was gesendet wird. Die Anzeige entsteht, bevor es ein Modell
gibt, das etwas senden könnte — nachträglich angebaut wäre sie eine
Behauptung, so ist sie eine Eigenschaft.

Gespeichert in `<vortrag>/werkstatt.json`. Pfade unter der Wurzel werden
relativ abgelegt, damit die Datei übertragbar bleibt; eingecheckt werden
darf sie. Was nicht mehr am angegebenen Ort liegt, wird rot angezeigt und
nicht stillschweigend übergangen — ebenso, wenn wegen zu vieler oder zu
großer Dateien gekürzt wurde.

### Sicherheit: der Dienst braucht jetzt einen Token

Bisher las und schrieb der Dienst nur im Projektordner. Jetzt liest er
Unterlagen von überall auf der Platte — und ein Dienst auf `127.0.0.1` ist
von **jeder offenen Webseite** aus erreichbar.

Deshalb: Jeder `/api/`-Aufruf braucht den Token, der beim Start gewürfelt
und in die Adresse des Fensters gelegt wird; eine fremde `Origin` wird
abgewiesen. Die Prüfung sitzt an einer Stelle, vor der Verteilung auf die
Endpunkte, nicht in jedem einzelnen.

### Neu: zwei Prüfstände ohne Browser

| | |
| --- | --- |
| `host/lokal/pruefe_unterlagen.py` | 26 Prüfungen in einem Wegwerfordner |
| `host/lokal/pruefe_dienst.py` | 23 Prüfungen gegen den laufenden Dienst |

Zusammen mit den 84 im Browser sind das **133**. Der Dienst-Prüfstand fasst
die echte `folien.js` an und stellt sie samt `werkstatt.json` byte-genau
wieder her, auch wenn unterwegs etwas scheitert.

### Grenzen, bewusst gezogen

- Gelesen werden nur Textarten, die in einer Liste stehen. Ein PDF oder ein
  Bild wird nicht angefasst — es in einen Prompt zu kippen hilft niemandem.
- `node_modules`, `.git`, `target`, `__pycache__` und ihresgleichen werden
  übergangen.
- 300 Dateien je Unterlage, 200 000 Zeichen je Datei. Wird gekappt, steht
  es da.

## 0.2.1 — 5. November 2026

**Das Tauri-Gehäuse ist gebaut und gelaufen.** Bisher war es Quelltext, den
nie ein Compiler gesehen hatte.

Auf dem Rechner ist kein Administrator angemeldet, die Visual-Studio-Build-
Tools fallen damit aus. Der Weg führte über MinGW-w64, das sich im
Benutzerordner installieren lässt: Rust 1.99.1, `stable-x86_64-pc-windows-gnu`,
WinLibs mit MSVCRT-Laufzeit. 4,4 MB, Fenster steht, Dienst antwortet.

Dabei kamen zwei Dinge heraus, die beide im Programm bleiben mussten:

- **`windres` zerbricht an Ordnernamen wie „OneDrive - Firma".** Der Pfad geht
  unzitiert an gcc, das `-` wird zur Option. `bauen.py` baut deshalb in
  einen Ordner ohne Leerzeichen und sagt, wohin.
- **Tauris Anwendungsmanifest fällt beim Binden weg**, MinGWs
  Standardmanifest gewinnt. Ohne Gegenmaßnahme wäre die Werkstatt am
  HiDPI-Bildschirm unscharf. `main()` setzt das DPI-Bewusstsein jetzt
  selbst; nachgemessen am laufenden Prozess.

`bauen.py` erkennt beide Werkzeugketten, wählt selbst und nennt die fehlenden
Befehle. Die MSVC-Erkennung fragt `vswhere` nach dem Baustein
`VC.Tools.x86.x64` — ein Visual Studio ohne C++-Arbeitslast hatte sie vorher
fälschlich für einen Linker gehalten.

Offen: der **Installer** (`.msi`/`.exe`-Setup) braucht die Tauri-CLI, und der
Bau gegen **MSVC** ist noch nie gelaufen.

## 0.2.0 — 5. November 2026

Sechs Punkte aus der ersten Benutzung, der Reihe nach.

### Behoben: die Vorschau zeigte die alte Folie

Nach dem Speichern änderte sich die Folie scheinbar nicht. Die Werkstatt lud
`index.html?w=<Zeitstempel>` neu — `folien.js` ist aber eine eigene Anfrage
und kam aus dem Cache. Geschrieben wurde die ganze Zeit richtig.

Die `index.html` eines Vortrags reicht ihre Adresszeile jetzt an ihre
Skriptdateien weiter. Wer eine von Hand aufsetzt, muss den Lader am
Dateiende mitnehmen; `docs/vortrag-bauen.md` sagt das dazu.

### Element wählen: erst zeigen, dann wählen

Zeigen umrandet, was ein Klick treffen würde, Klicken hält es fest. Vorher
klickte man blind — welcher Kasten getroffen wird, sieht man einer Folie
nicht an.

Das Ergebnis steht jetzt **oben rechts im Eigenschaftenfeld** statt als
Einblendung am unteren Rand, von der je nach Fenstergröße nur ein Aufploppen
zu sehen war. Dazu ein Knopf *Im Code*, der die Folie im Editor aufschlägt.

### Sprechzettel in Markdown

`notizen` ist Markdown, gewandelt von `H.markdown()`. In `` `code` `` darf
endlich `<p class="riesig">` stehen statt `&lt;p&gt;`. Eingebettetes HTML
bleibt stehen, und ein Zettel, der mit einem HTML-Blockelement anfängt, geht
unverändert durch — **ältere Vorträge müssen nicht angefasst werden.**

### Sprechzettel unter der Folie

Wie in PowerPoint, mit **N** oder dem Knopf umschaltbar, standardmäßig
sichtbar. Gesetzt wird er im Vortrag und fertig an die Werkstatt geschickt.

### Der Parser kann jetzt mehrzeiligen Text

Dabei kam heraus, dass der Sprechzettel gar nicht änderbar war: Ein langer
Zettel steht im Quelltext als `'…' + '…' + '…'`, und das galt als
zusammengesetzter Wert. Tut es nicht mehr — Zeichenketten, die nur mit `+`
aneinanderhängen, sind ein Text. Beim Zurückschreiben bricht die Werkstatt
ihn wieder um, damit die Datei lesbar bleibt. `'Seite ' + n` bleibt gesperrt.

### Neu: Agent `designer`

Führt das Gestaltungssystem und **ändert** es, im Unterschied zum
`folien-kritiker`, der nur urteilt. Einziger, der `kern/stil.css` anfassen
darf.

### Dazu

- Die Oberfläche steht nur noch **einmal** in `werkstatt/ui/index.html`; das
  VS-Code-Gehäuse liest den Rumpf daraus, statt eine Kopie zu pflegen.
- Neuer Prüfstand `werkstatt/test/fern.html`: bewegt einen echten
  Mauszeiger über eine Folie im iframe und prüft das Nachrichtenprotokoll.
  **84 Prüfungen** insgesamt, vorher 49.
- Ein Vortrag in einem anderen Repository mit eigener Kopie von `kern/` ist
  auf den neuen Stand gezogen; er lief vorher auf einer älteren Kopie ohne
  Fernsteuerung und ließ sich darum nicht in der Werkstatt öffnen.

## 0.1.0 — 5. November 2026

Die erste Fassung mit Editor. Vorher gab es nur das Format und die
Werkzeuge auf der Kommandozeile.

### Neu: die Werkstatt

Folien neben dem Code bearbeiten — Live-Vorschau, Folienliste zum
Umsortieren, Textfelder für Titel, Kickerzeile, Einleitung, Sprechzettel und
Material.

Drei Gehäuse auf **einer** Oberfläche, die ihr Gehäuse nicht kennt:

| Gehäuse | Stand |
| --- | --- |
| **VS Code** (`host/vscode`) | läuft; `.vsix` ohne npm gepackt, Schreiben über `WorkspaceEdit`, also wirkt Strg+Z |
| **lokal** (`host/lokal`) | läuft; Python-Dienst plus Fenster ohne Adresszeile, braucht nur Python |
| **Tauri** (`host/tauri`) | Quelltext vollständig, **Bau noch ungeprüft** — auf dem Entwicklungsrechner ist kein Rust installiert |

### Neu: Fernsteuerung im Vortrag

`kern/vortrag.js` lässt sich über `postMessage` von außen bedienen und meldet
seinen Stand zurück. Das braucht die Werkstatt — und später die
Referentenansicht, weshalb es zum Vortrag gehört und nicht zum Werkzeug.

### Neu: Werkzeuge

| | |
| --- | --- |
| `werkzeug/js_pruefen.py` | Syntax aller `.js`, mit dem Node aus VS Code — kein Node zu installieren |
| `werkstatt/test/pruefe.py` | 49 Prüfungen für den Parser, im headless Chrome |

### Sicherheit gegen die weiße Seite

Ein fehlendes `}` macht eine Folienseite weiß, ohne Meldung in der Konsole.
Dieselbe Prüfung steht deshalb dreimal da — JavaScript, Python, Rust — und
geschrieben wird immer erst eine Nebendatei, dann umbenannt.

Der Parser erkennt reguläre Ausdrücke: Ein `/['"]/` im Quelltext sah vorher
wie der Anfang einer Zeichenkette aus, womit eine gültige `folien.js`
abgelehnt worden wäre.

### Grenzen, bewusst gezogen

- Nur Felder, die eine **einzelne Zeichenkette** sind, lassen sich ändern.
  Zusammengesetzte Werte werden angezeigt und als *nur im Code änderbar*
  gekennzeichnet — geraten wird nicht.
- Beim Umsortieren bleiben Kommentarköpfe zwischen den Folien stehen.
- Inhalt, Zeichnungen, Animationen und Schritte gehören weiter in
  `folien.js`. Der Editor bearbeitet Struktur, keine Pixel.
