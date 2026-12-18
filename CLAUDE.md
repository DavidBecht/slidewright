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

**Alles frei, alles gratis.** MIT, das ganze Projekt — `kern/`, Werkstatt,
Gehäuse, Werkzeuge, Bauteilbibliothek. Keine bezahlte Fassung, kein
gehosteter Dienst, keine Konten, keine Nutzungszahlen. Wer es benutzt, nimmt
es und benutzt es.

Das ist seit dem 5. November 2026 so entschieden und ersetzt die frühere
Geschäftsform („offener Kern, bezahlte Werkstatt"). Wer eine Aufgabe mit
„das könnte man verkaufen" begründet, begründet sie nicht.

**Für wen es gut sein soll, in dieser Reihenfolge:** Lehre, Developer
Education und DevRel, technisches Produktmarketing. Lehre steht jetzt vorn,
weil sie nicht mehr der Beweis für einen Markt sein muss, sondern der
eigentliche Zweck sein darf.

**Woran Erfolg gemessen wird**, nachdem Umsatz ausfällt: **Baut jemand
außerhalb der HTL einen Vortrag damit?** Danach sortiert sich der Fahrplan.
Ein Stück, das diese Frage nicht näher an ein Ja bringt, hat keinen Vorrang —
egal wie reizvoll es ist.

## Was die Werkstatt wird

Ein **Arbeitsplatz wie ein KI-Client** — Codex, der Claude-Client —, nur dass
das Werkstück kein Text ist, sondern eine laufende Präsentation daneben.

- **Unterlagen** anhängen: Ordner und Dateien, aus denen der Vortrag entsteht
  — Skripten, Quelltext, Messdaten, Notizen.
- **Vorlagen** verlinken: bestehende Vorträge als Vorbild für Ton, Aufbau und
  Bauteile.
- **Chat**: neue Vorträge bauen, bestehende ändern.
- **Elementauswahl**: auf der Folie zeigen und klicken, dann entweder einen
  Prompt dazu eingeben *oder* Text sofort selbst ändern. Beides ist derselbe
  Schreibweg.

### Ist das jetzt doch ein KI-Präsentationswerkzeug?

Hier stand früher „nein". Das war zu kurz, denn von außen sieht es genau so
aus. Die Antwort, die zählt:

**Gamma und Canva fangen bei einem Prompt an und erfinden den Inhalt. Wir
fangen bei deinen Unterlagen an, und die Zahlen kommen weiter aus dem echten
Werkzeug.** Das Ergebnis ist kein Stapel Aufzählungsfolien, sondern ein
Erklärstück, an dem das Publikum drehen kann. Der Chat ist die Bedienung,
nicht das Produkt.

Wer diesen Unterschied beim Bauen aufgibt — ein Modell eine Zahl erfinden
lässt, eine Folie ohne Quelle entstehen lässt —, baut das Billigere von
beidem.

### Was noch zu beweisen ist

**Warum macht jemand das hier auf und nicht `claude` im Vortragsordner?**
Ein Chatfenster über einem Repository ist Claude Code, und das ist gut.
Unsere drei Antworten:

1. die laufende Bühne daneben — man **sieht** sofort, was entstanden ist,
2. die Elementauswahl — man zeigt auf die Stelle, statt sie zu beschreiben,
3. die geprüfte Bauteilbibliothek — das Modell greift zu Bauteilen, die
   schon funktionieren, statt jedes Mal SVG neu zu erfinden.

Hält eine davon nicht, fehlt dem Produkt der Grund. Das ist eine Annahme,
keine Tatsache — und die erste, die eine Vorführung bestätigen oder
widerlegen muss.

**Erster Vergleich** (28. November 2026, `werkstatt/test/messlauf_vergleich.py`,
beide über das claude.ai-Abo, `claude-opus-5-5`, ein Lauf je Seite): der
OOP-Vortrag des Nutzers, Folie 2, Wunsch „UML als `BAUTEIL.klassen`,
Mitglied für Mitglied, wie die anderen Folien anordnen, nichts überlappt“.

| | Slidewright (mit *ausprobieren*) | Claude Code im Projektordner |
| --- | --- | --- |
| Dauer | 49 s | 108 s |
| Token hin / zurück | 78 000 (49 000 Cache) / 5 400 | 1,48 Mio. (1,38 Mio. Cache) / 7 000 |
| Vorgehen | eine Anfrage, 2× ausprobiert | 22 Runden, selbst gerendert |
| Ergebnis | richtig, passt, Mitglied für Mitglied | richtig, passt, Mitglied für Mitglied |

Beide fanden dasselbe Problem (die Code-Zeile `Angreifen(…)` rechts
abgeschnitten) — Slidewright im Bild des Ausprobierens. Gelöst haben sie
es verschieden: Claude Code gab dem Code in `eigen.css` eine eigene
Spaltenaufteilung und behielt die Schriftgröße; Slidewright darf nur
`folien.js` schreiben und machte die Schrift kleiner. **Das ist der
verbliebene Unterschied:** Was sich nur mit eigenem CSS gut lösen lässt,
löst Slidewright schlechter. Ein Lauf ist kein Beweis; vor *ausprobieren*
und den Nachbarfolien war der Abstand nach Eindruck des Nutzers größer.

**Weitere Läufe** (28. November 2026, derselbe Wunsch, je ein Lauf pro
Zeile; seit dem ersten Lauf darf Slidewright neue Klassen an `eigen.css`
hängen):

| Stand | Slidewright | Claude Code | Urteil |
| --- | --- | --- | --- |
| CSS erlaubt | 64 s, 114 000 Token hin | 140 s, 1,77 Mio., 33 Runden | Claude Code vorn: Slidewright brach die Code-Zeile um statt Platz zu schaffen |
| Regel: auch kein Umbruch | 81 s | 121 s, 1,47 Mio. | gleich gut, beide mit breiterer Spalte — aber Slidewright konnte die CSS-Fassung nicht ansehen |
| `css` erreicht *ausprobieren* auch auf dem Abo-Weg | **55 s, 83 000** (54 000 Cache) | 110 s, 1,47 Mio., 23 Runden, ≈ 1,22 $ | **Slidewright vorn**: eigene Spalte, Code in voller Größe; Claude Code verkleinerte diesmal die Schrift |

Was den Unterschied machte, waren zwei Fehler, keine Fähigkeit: Der
MCP-Server des Abo-Wegs gab `css` beim Ausprobieren nicht weiter (das
Modell hielt den CSS-Weg deshalb für wirkungslos), und die Regel nannte
nur die kleinere Schrift, nicht den Umbruch. Drei Läufe sind kein Beweis;
`werkstatt/test/messlauf_vergleich.py` ist da, um weiter zu messen.

## Die sieben harten Regeln

1. **`kern/` wird nie für einen einzelnen Vortrag oder Kunden geändert.** Was
   dort steht, tragen alle. Ein Muster darf nach `kern/` aufsteigen, wenn es
   zum dritten Mal in einer `eigen.css` auftaucht — bewusst und für alle.
   **Ausnahme (26. November 2026, Nutzer):** die Bauteilbibliothek
   `kern/bauteile.js` (Fahrplan 7). Sie kommt ohne dreimaliges Auftauchen
   nach `kern/`, weil nur so Export, neuer Vortrag, Vorschau und Zip sie
   ohne Sonderfall mitnehmen. Bedingung: Dort kommen nur Bauteile dazu,
   `helfer.js`, `vortrag.js` und `stil.css` bleiben davon unberührt, und
   veröffentlichte Optionen werden nie umbenannt. **Zweite Ausnahme (29.
   November 2026, Nutzer):** `kern/arbeitsblatt.js` und
   `kern/arbeitsblatt.css`, der Renderer der Arbeitsblätter — unter
   derselben Bedingung; veröffentlichte Felder von `blatt.js` werden nie
   umbenannt.
2. **Die Präsentation bleibt eine statische Seite.** Doppelklick, kein Build,
   offline lauffähig. Werkzeug und Vortrag sind getrennte Dateien: Was einen
   API-Schlüssel oder einen lokalen Dienst braucht, bleibt in der Werkstatt,
   nie in `index.html`. **Seit 0.12.0** gilt das für das, was weitergegeben
   wird — die veröffentlichte `<Vortrag>.html`; der Arbeitsordner eines
   neuen Vortrags braucht Slidewright (siehe *Die eigene Endung*).
3. **Kein API-Schlüssel im Repository, keiner im veröffentlichten Artefakt,
   keiner in einem Protokoll.** Der Schlüssel gehört dem Nutzer und lebt
   außerhalb des Projekts — im Benutzerordner oder in einer
   Umgebungsvariablen. Eingetragen wird er in der Oberfläche, und von dort
   geht er **nur in eine Richtung**: hinein. Er kommt nie zurück, steht in
   keiner Datei im Vortragsordner und in keiner Fehlermeldung — und kein
   Lesewerkzeug des Modells erreicht ihn.
4. **Der Editor bearbeitet Struktur, keine Pixel — das Modell auch.** Jede
   Änderung muss sich im bestehenden Vokabular ausdrücken lassen: Spalte,
   Schritt, Rahmen, Farbe, Bauteil. Kein freies Positionieren, keine
   erfundenen `style`-Attribute. Sobald der erste frei ziehbare Kasten drin
   ist, haben wir PowerPoint nachgebaut, inklusive der Folien, die aussehen
   wie PowerPoint. **Klargestellt am 28. November 2026** (Nutzer): Benannte
   Klassen in der `eigen.css` eines Vortrags sind Vokabular und erlaubt —
   auch das Modell darf mit einer Folie **neue** Klassen anhängen (eigene
   Spaltenaufteilung, Breite, Abstand). Verboten sind Pixelkoordinaten:
   `position: absolute/fixed/sticky`, `top`/`left`/`right`/`bottom`/
   `inset`, `transform` — für das Modell ganz, nicht nur mit Begründung.
5. **Zahlen werden geprüft, nicht ausgerechnet — und erst recht nicht
   erfunden.** Was eine Folie behauptet, entsteht mit dem echten Werkzeug.
   Eine Zahl, die aus dem Modell kommt, ist ein Entwurf mit Fragezeichen, bis
   sie nachgerechnet ist. Woher sie kommt, steht im README des Vortrags —
   bei einem Arbeitsblatt je Aufgabe in `blatt.js` und klein auf dem
   Lösungsblatt (Nutzer, 29. November 2026).
6. **Gelesen wird nur, was der Nutzer freigegeben hat — und jedes Lesen ist
   sofort zu sehen.** Unterlagen sind Kundenmaterial, Prüfungsangaben,
   unveröffentlichte Messdaten. Vertrauen in einen Projektordner und jede
   weitere Freigabe sind die Zustimmung; sie gelten auf diesem Rechner und
   stehen nie im Vortrag. Vor dem Senden steht da, was fest mitgeht (Teile
   mit Zeichen), welche Ordner gelesen werden dürfen, über welchen Weg an
   welches Modell, und ob eine Obergrenze gilt. Während der Antwort
   erscheint jedes Lesen und jeder abgelehnte Versuch sofort mit Pfad und
   Zeichen; die Runde lässt sich jederzeit anhalten. **Obergrenzen gibt es
   von Haus aus keine**; einstellbar sind zwei, je Anfrage und je Bau eines
   ganzen Vortrags (Einstellungen, im Benutzerordner). Ist eine gesetzt,
   wird an ihr nichts mehr gelesen. Danach bleibt die Liste bei der Runde. Gelesen wird
   nur während einer gestellten Frage — keine Hintergrundindizierung, kein
   Vorab-Einlesen. Schlüssel, Punktdateien und der Benutzerordner von
   Slidewright sind für kein Werkzeug lesbar.
7. **Jede Änderung des Modells ist umkehrbar und geht denselben Weg wie eine
   Änderung von Hand.** Vorschlag → Prüfung im versteckten iframe → Diff →
   Schnappschuss → schreiben. Es gibt genau einen Schreibweg, und das Modell
   bekommt keinen eigenen. Geschrieben wird nur in `host/lokal/ablage.py`,
   und nur in Vortragsordnern (siehe *Projekte*) — mit einer Ausnahme auf
   Wunsch des Nutzers (28. November 2026): *Datei → Neuer Ordner* legt im
   Projekt einen **leeren** Ordner an (`ablage.ordner_anlegen`), nie eine
   Datei, nie in einem Vortrag. **Bei einem neuen
   Vortrag** ist der Diff das Durchblättern der byte-genau zu schreibenden
   Fassung: jede Folie im Probelauf geprüft, mit Befund, ihr Quelltext
   einsehbar, ein Klick *Alle übernehmen* (entschieden am 24. November
   2026). 1500 Plus-Zeilen wären keine Prüfung, sondern Anschein.

**Regel 6 neu gefasst am 24. November 2026** (Nutzer): keine Obergrenze
von Haus aus, beide einstellbar. Vorher stand eine feste Grenze je Runde
(150 000 Zeichen) in der Regel. Was das Lesen begrenzt, ist jetzt das
Vertrauen in den Projektordner, die Sperrliste, die Live-Liste und der
Stopp-Knopf — und wer mehr will, setzt eine Zahl. Was technisch bleibt,
ist keine Lesegrenze: 50 000 Zeichen je Werkzeugaufruf (lange Dateien
kommen in Stücken), höchstens 25 Werkzeugaufrufe je API-Anfrage und 500
Lesevorgänge je Runde gegen Endlosschleifen.

**Regel 6 neu gefasst am 23. November 2026.** Vorher hieß sie „vor jedem
Aufruf sichtbar: welche Dateien“ — das geht nicht mehr, sobald das Modell
im Projektordner selbst nachschlägt (Fahrplan 5b), denn was es lesen wird,
weiß vorher niemand. Vertrauen ersetzt die Einzelanzeige vorher, die
Live-Liste ersetzt sie während der Runde. Bis 5b steht, liest das Modell
nichts selbst; es geht nur hinaus, was die Sendezeile nennt.

## Was „alles frei" praktisch heißt

**MIT**, weil es elf Zeilen hat, jeder es kennt und es der Übernahme nichts
in den Weg legt. Kein Copyleft: Eine fertige Präsentation *enthält*
`vortrag.js` und `stil.css` — unter GPL wäre jeder veröffentlichte Vortrag
ein abgeleitetes Werk, und niemand würde ihn anfassen.

- **Eine `LICENSE` in der Wurzel**, für alles. Keine zweite Lizenz für einen
  Teilbereich, keine Ausnahme für die Bauteilbibliothek.
- **Der Lizenzhinweis muss mitreisen.** `kern/` landet in jeder
  veröffentlichten Seite, und MIT verlangt, dass der Hinweis dabei ist.
  Deshalb steht in `stil.css`, `vortrag.js` und `helfer.js` eine Zeile im
  Kopfkommentar. Die bleibt dort, auch wenn jemand aufräumt.
- **Jede Abhängigkeit muss freizügig sein.** MIT, BSD, Apache-2.0, PSF;
  MPL-2.0 als Copyleft nur auf Dateiebene ist unbedenklich (`certifi`, das
  `anthropic` mitbringt). Die zweite fremde Bibliothek ist `pypdf`
  (BSD-3-Clause), nur in `auszug.py`. Eine
  Bibliothek unter GPL oder mit Nutzungsbedingungen zieht das ganze Projekt
  mit — das ist ein Grund, sie nicht zu nehmen, kein Punkt zum Abwägen.
- **Kein Dienst.** Veröffentlichen heißt: an einen Ort, der dem Nutzer
  gehört — GitHub Pages, Schulserver, USB-Stick. Nichts im Code darf einen
  Server von uns voraussetzen, und es wird nichts gezählt.
- **Das eigene Protokoll ist keine Zählung** (Nutzer, 28. November 2026).
  Die Werkstatt schreibt ein Protokoll im Benutzerordner — für den, der
  sie benutzt, und für uns nur, wenn er es selbst weitergibt. Es geht
  nirgends hin, es gibt keinen Dienst, der es sammelt, und es ist
  abschaltbar. Was oben „keine Nutzungszahlen“ heißt, bleibt: Nichts
  wird für uns gezählt.
- **Keine Beitragsvereinbarung nötig.** Es gibt nichts umzulizenzieren, also
  braucht ein Patch keinen Papierkram. Eine Hürde weniger.

Freizügige Lizenzen sind eine Einbahnstraße: Was einmal unter MIT draußen
ist, bleibt für diese Fassung MIT. Das ist die einzige Entscheidung in
diesem Dokument, die sich nicht zurücknehmen lässt — sie ist bewusst so
getroffen.

**Öffentlich seit 0.13.0** (Nutzer, 2. Dezember 2026:
„öffentliches Repo mit GitHub Page und Doku-Seite und Release-Workflow und
Badges“): `github.com/DavidBecht/slidewright`, Seite unter
`davidbecht.github.io/slidewright` (`seite/`, gebaut von
`werkzeug/seite_bauen.py`: Startseite, Doku, Galerie und Beispiel als je
eine Datei). **Gefunden werden** (Nutzer, 4. Dezember 2026): Titel mit
Suchwörtern, Beschreibung, `canonical`, Open Graph, `hreflang` je Seite,
`SoftwareApplication` als JSON-LD, `sitemap.xml` und `robots.txt`, eine
englische Startseite `seite/en/`; die Doku wird beim Bauen mit
`werkstatt/ui/markdown.js` (über `werkzeug/doku_setzen.js` und Node) zu
eigenen Seiten gesetzt, statt erst im Browser — sonst sah Google eine
leere Seite. Eine Bestätigungsdatei der Search Console gehört nach `seite/`.
**Englisch ist seit 5. Dezember 2026 die Hauptsprache nach außen** (Nutzer:
„die hauptsprache soll nun auf englisch sein, stell das readme und github io
komplett auf englisch“): `README.md` englisch, `README.de.md` deutsch; die
Seite englisch unter `/`, deutsch unter `/de/`, oben rechts ein Umschalter
zur selben Seite in der anderen Sprache (`seite_bauen.gegenstueck`), dazu
`hreflang`. Die Doku englisch in `docs/en/` (`getting-started.md`,
`building-a-talk.md`) und `CHANGELOG.en.md` (ab 0.13.0); die deutschen
Fassungen bleiben — `docs/vortrag-bauen.md` geht ins Prompt und ist die
Quelle. Wer die Doku ändert, ändert beide Sprachen. Alte Adressen
(`erste-schritte.html`, `doku.html#…`, `en/`) leiten weiter. Code,
Bezeichner und CLAUDE.md bleiben deutsch; Galerie und Beispielvortrag haben
deutschen Inhalt. Workflows: *Prüfen* (alle Prüfungen auf Windows), *Seite*,
*Release* (Tag `v<VERSION>` → Zip genau nach Sperre, `--nach-sperre`,
ausgepackt geprüft, als **Entwurf** mit `SHA256SUMS.txt`). Die Autoren der
Historie wurden vorher auf die noreply-Adresse umgeschrieben. **Bewusst
offen und im README genannt:** wer das Urheberrecht hält, und die Abo-Frage
mit Anthropic — der Nutzer hat entschieden, trotzdem zu veröffentlichen,
mit dem Vorbehalt sichtbar.

## Vorerst nur das Python-Gehäuse

`host/lokal/` ist das einzige Gehäuse, das weiterentwickelt wird. Grund: eine
Änderung ist dort sofort im Fenster, ohne `.vsix` zu packen und ohne zehn
Minuten Rust zu übersetzen. Bei einer Oberfläche, die gerade erst entsteht,
entscheidet die Rundenzeit.

| Gehäuse | Stand |
| --- | --- |
| **lokal** | **wird entwickelt** — Python-Dienst plus Fenster ohne Adresszeile |
| vscode | eingefroren auf 0.2, baut und läuft |
| tauri | eingefroren auf 0.2, baut und läuft, kein Installer |

Eingefroren heißt: Sie dürfen hinter der Oberfläche zurückbleiben, aber nicht
kaputtgehen. Deshalb:

- **`window.HOST` bleibt die einzige Verbindung nach außen.** Neue Fähigkeiten
  — Chat, Unterlagen, Schnappschüsse — kommen als **freiwillige** Funktionen
  dazu. Die Oberfläche fragt `if (HOST.ki)` und blendet aus, was ein Gehäuse
  nicht kann, statt abzustürzen.
- Vor einem Release der eingefrorenen Gehäuse: einmal öffnen und ansehen.

## Das Modell wird direkt gerufen

**Entschieden: die Anthropic-API mit dem Schlüssel des Nutzers.** Nicht über
die installierte `claude`-CLI.

Die CLI wäre verlockend — kein Schlüssel nötig, sie kann Dateien selbst
bearbeiten. Genau das ist der Grund dagegen: Sie brächte einen **zweiten
Schreibweg** mit, an Prüfung, Diff und Schnappschuss vorbei. Harte Regel 7
lässt das nicht zu. Dazu kommt, dass sie installiert und angemeldet sein
müsste, und dass wir über Prompt, Antwortform und Kosten nichts zu sagen
hätten.

Was daraus folgt:

- **Der Netzaufruf passiert nur im Gehäuse**, in `host/lokal/ki.py`, hinter
  `HOST.ki(...)`. Nie in `werkstatt/ui/`.
- **Der Schlüssel geht nur in eine Richtung.** Eingetragen wird er in der
  Oberfläche — er läuft also einmal vom Browser zum Gehäuse, über
  127.0.0.1 und mit Token. Von dort kommt er **nie zurück**: nicht in eine
  Antwort, nicht in ein Protokoll, nicht in eine Fehlermeldung. Was die
  Oberfläche zu sehen bekommt, ist, ob einer da ist, woher er kommt und
  seine letzten vier Zeichen. Damit erübrigt sich `dangerouslyAllowBrowser`:
  Der Aufruf an die API passiert im Gehäuse, nicht im Browser.
- **Offizielles SDK, nicht roher HTTP.** Streaming, Werkzeugaufrufe,
  Wiederholungen und Fehlerformen von Hand nachzubauen lohnt nicht, und die
  Schnittstelle verschiebt sich schneller, als ein Eigenbau nachkommt.
- **Voreinstellungen:** Modell `claude-opus-5-5`, adaptives Denken, Streaming
  bei allem, was lang werden kann. Antwort nach Schema, nicht als Prosa —
  über `output_config.format`, weil ein erzwungener Werkzeugaufruf auf
  diesem Modell 400 gibt. Lehnt das Modell ab, übernimmt serverseitig ein
  anderes (`fallbacks: "default"`). Bei Zweifeln den `claude-api`-Skill
  laden statt raten.

### Der zweite Weg: das claude.ai-Abo über Claude Code

**Seit 23. November 2026** gibt es zwei Wege zum Modell: *API-Schlüssel*
(Vorgabe) oder *claude.ai-Abo (Claude Code)* — dann über `claude -p` und
das eigene Abo. Der zweite steht nur da, wenn Claude Code installiert ist.
Die Wahl wird im Benutzerordner gemerkt (`einstellungen.json` neben dem
Schlüssel), nie im Vortrag; `werkstatt.py --abo` startet gleich mit dem Abo.

**Gewählt wird in der Kopfleiste, an genau einer Stelle** (steht seit
23. November 2026): ein Umschalter `••••a9f2 | ● Claude Code ✓`. Ein Klick
auf den anderen Weg stellt um, einer auf den gewählten öffnet sein Blatt;
ist der neue Weg nicht bereit, geht sein Blatt gleich auf. Der gewählte
trägt einen Punkt und `aria-pressed`, nicht nur eine andere Farbe. Ein
fehlender Schlüssel warnt nur, wenn der Schlüssel-Weg gewählt ist. Die
Wahl unter dem Chat ist weg — die Sendezeile *nennt* den Weg nur. Ohne
Claude Code oder in einem Gehäuse ohne `HOST.kiWeg` bleibt es die eine
Pille von früher.

**Anmeldung bei Claude Code: nie Zugangsdaten entgegennehmen.** Claude
Code meldet sich über den Browser an (OAuth). Die Werkstatt fragt
`claude auth status` und gibt daraus nur `angemeldet`, `art`, `ablauf`
weiter — E-Mail-Adresse und Organisation bleiben im Gehäuse. *Im Browser
anmelden* startet `claude auth login --claudeai` (beendet nach fünf
Minuten, falls nichts passiert), die Oberfläche fragt alle zwei Sekunden
nach, bis der Stand angemeldet meldet. *Abmelden* ruft `claude auth
logout`. Ein Feld für Benutzername oder Passwort gibt es nicht.

**Bleibt in der ausgelieferten Fassung drin.** Anthropic erlaubt
Drittprogrammen nicht, Anfragen über die Abo-Anmeldung ihrer Nutzer zu
leiten
([Legal and compliance](https://code.claude.com/docs/en/legal-and-compliance));
ob das unveränderte Claude Code mit der eigenen Anmeldung des Nutzers
darunter fällt, ist ungeklärt. **Der Projektverantwortliche klärt das mit
Anthropic, bevor die erste Fassung öffentlich wird.** Bis dahin ist es ein
offener Punkt vor dem Release, kein Grund, den Weg auszubauen.

**Genauer nachgelesen am 10. Dezember 2026:** Die Seite verbietet
Drittentwicklern, einen Claude.ai-Login einzubauen, Anfragen über die
Abo-Zugangsdaten ihrer Nutzer zu leiten und Zugangsdaten oder Token zu
sammeln; sie erlaubt ausdrücklich, sich mit dem eigenen Abo im
**unveränderten** Claude Code anzumelden. Slidewright startet das
unveränderte `claude -p` unter der Anmeldung des Nutzers — ob das der
erlaubte oder der verbotene Fall ist, sagt die Seite nicht. Das Risiko ist
eine Kontosperre beim Nutzer, nicht beim Projekt. **Ausgewiesen** (Nutzer:
„weise beides mal aus. schreiben werden wir später“): eine Vorbehaltszeile
auf den Karten *Claude Code*, *Codex* und *Antigravity CLI* im Blatt
*Verbindung zum Modell* (`w.js.vb.abo.vorbehalt`, `…codex.vorbehalt`,
`…agy.vorbehalt`) und im README;
die schriftlichen Anfragen an Anthropic und Google kommen später.

Damit kein zweiter Schreibweg entsteht (Regel 7), steht alles in
`host/lokal/ki_abo.py` und wird von `pruefe_ki_abo.py` geprüft:
Werkzeuge, MCP, Einstellungen, Hooks, Skills und `CLAUDE.md` aus; ein
leerer Wegwerfordner als Arbeitsordner; meldet der Start ein Werkzeug
außer `StructuredOutput` oder ruft das Modell eines, wird der Prozess
beendet und die Antwort verworfen; ebenso, wenn danach eine Datei im
Arbeitsordner liegt. `ANTHROPIC_API_KEY` wird dem Prozess weggenommen.
Was bleibt: Verwaltete Richtlinien eines Schul- oder Firmenrechners lassen
sich nicht abschalten.

Regel 6 gilt mit Zusatz: Die Sendezeile nennt den Weg („über Claude Code
(claude.ai-Abo)“), und ihr Tooltip sagt, dass die Bedingungen des
claude.ai-Kontos gelten — ob Anfragen zum Training verwendet werden, hängt
an der Kontoeinstellung. Telemetrie und Fehlerberichte von Claude Code sind
über Umgebungsvariablen abgeschaltet. Was die Antwortform betrifft: kein
`fallbacks`, keine Ablehnungskategorie — der Weg ist schwächer als die API.

### Weitere Wege: andere Abos und APIs

**Anforderung vom 24. November 2026:** Neben dem API-Schlüssel von
Anthropic und Claude Code sollen sich weitere Wege zum Modell anbinden
lassen — Codex (ChatGPT-Abo), Gemini, deren APIs und andere. **Gebaut sind
Codex** (3. Dezember 2026) **und die Antigravity CLI** (Gemini über das
Google-Konto, 9. Dezember 2026), beide unten; alles, was ab jetzt entsteht,
muss den übrigen Platz lassen:

- **Ein Weg ist eine Datei im Gehäuse** mit derselben Schnittstelle wie
  `ki.py` und `ki_abo.py`: `stand()` (was die Kopfleiste zeigt: bereit?,
  angemeldet?, Ziel für die Sendezeile) und `anfragen(system, nachricht,
  schema, …)` mit derselben Rückgabe und denselben Fehlerklassen.
  `werkstatt.py` führt sie in `WEGE`; die Kopfleiste zeigt jeden, der auf
  diesem Rechner verfügbar ist, statt fest „Schlüssel | Claude Code“.
- **Jede fremde Bibliothek bleibt in ihrem Weg** — wie `anthropic` in
  `ki.py`. `openai` und `google-genai` stehen unter Apache-2.0, passen also.
- **Werkzeuge gibt es einmal**, nicht je Anbieter: `lesen.py`. CLI-Wege
  (Claude Code, Codex CLI, Antigravity CLI) bekommen sie über **MCP**, den
  offenen Standard, den alle drei sprechen (`lesen_mcp.py`); API-Wege über
  ihren Werkzeugaufruf. Die Antwortform (JSON nach Schema) ebenso: jeder
  Weg sorgt dafür, dass `antwortPruefen` dasselbe bekommt.
- **Für jeden Abo-Weg gilt, was für Claude Code gilt:** alle eingebauten
  Werkzeuge aus, leerer Wegwerfordner, jeder Werkzeugaufruf außer der
  Antwortform und den eigenen Lesewerkzeugen bricht ab — und die Frage, ob
  das Abo so genutzt werden darf, klärt der Projektverantwortliche mit
  dem jeweiligen Anbieter, bevor es öffentlich wird.

**Codex steht** (Nutzer, 3. Dezember 2026: „ich habe jetzt codex
installiert. bau den codex adapter“): `host/lokal/ki_codex.py`, Weg
`codex` in `WEGE`, `/api/codex` (Stand, an- und abmelden), `--codex`
beim Start, ein dritter Knopf in der Kopfleiste und die Zeile im Blatt
*Verbindung zum Modell*. Gefunden wird `codex` im PATH oder — die
Desktop-App aus dem Store legt es nicht dorthin — über
`PackageRootFolder` des Pakets `OpenAI.Codex_*` in der Registry des
Benutzers. Gemessen an codex-cli 0.173:
- `codex exec --json --ephemeral --ignore-user-config --ignore-rules`,
  Sandbox `read-only`, `approval_policy=never`, `web_search=disabled`,
  `project_doc_max_bytes=0` (kein `AGENTS.md`), eigene Anweisungen über
  `model_instructions_file`, Antwort über `--output-schema` (unsere Schemata
  sind schon streng genug). Abgeschaltet (`ki_codex.AUS`): Shell,
  `unified_exec`, Apps, Plugins, Hooks, Bilder, Browser, Computer-Use,
  Unteragenten, Skills, Erinnerungen.
- **Alle Modelle von Codex rufen Werkzeuge nur über den Code Mode**
  (`tool_mode: code_mode_only`): Das Modell schreibt JavaScript, ein Host
  führt es aus. Ohne Host erreicht es auch unsere Lesewerkzeuge nicht.
  Gemessen: Im Host gibt es weder `require` noch `Deno` noch `fetch` — ein
  Versuch, `C:\Windows\win.ini` oder eine Webseite zu laden, scheiterte;
  erreichbar sind nur die MCP-Werkzeuge. Deshalb bleibt er an.
- MCP: nur `lesen_mcp.py`, `enabled_tools` genau die freigegebenen,
  `default_tools_approval_mode=approve` (sonst lehnt `never` jeden Aufruf ab).
- **Die Wache liest den Strom:** Jedes Item außer `agent_message`,
  `reasoning`, `error` und `mcp_tool_call` an `slidewright` mit einem
  freigegebenen Werkzeug beendet den Prozess (`command_execution`,
  `file_change`, `web_search`, `collab_tool_call`, fremder Server …).
  Danach liegt nichts im Arbeitsordner, sonst verworfen.
  `OPENAI_API_KEY`/`CODEX_API_KEY` werden dem Prozess weggenommen.
- Fehler mit Art (`codex_fehler`): Limit (mit „try again at …“),
  Anmeldung, Drossel, Überlastung, Verbindung.
- Geprüft in `pruefe_ki_codex.py` (nachgebautes Codex, das den MCP-Server
  wirklich startet) und echt mit `pruefe_api_echt.py --wirklich --codex`:
  Einleitung kürzen, Rückfrage über `<bisher>`, Folie einfügen — je
  Antwort 13–30 s, etwa 75 000 Token hin.
- **Regel 8 und die Denkstufe** (Nutzer, 3. Dezember 2026: „warum ist der
  codex vortrag soviel schlechter als der claude code und ohne animationen
  und nichts?“). Codex hatte den DQL-Vortrag aus neun starren Folien gebaut
  (je etwa 1 200 Token zurück): Der Prompt verlangte Bewegung nie, Claude
  baute sie aus Neigung ein. Jetzt Regel 8 im gemeinsamen Teil des Prompts
  (neue Inhaltsfolien bauen sich mit `data-ab` auf oder nehmen ein Bauteil,
  starr nur mit Grund in `antwort`); beim Bau fragt eine starre
  Inhaltsfolie einmal mit Befund nach (`schritte` aus dem Prüfbefund, nicht
  die erste Folie), *ausprobieren* nennt es als Hinweis; Codex läuft mit
  `model_reasoning_effort=high` (`ki_codex.DENKSTUFE`; Codex reicht den
  Wert an den Server, gültig: none … max). **Messlauf** (`messlauf_bau.py
  --material` mit den drei DQL-Notebooks, 6 Folien, je ein Lauf):

  | | Folien mit Schritten | Dauer | Token hin / zurück | KB |
  | --- | --- | --- | --- | --- |
  | Codex vorher (echter Bau, 9 Folien) | 0 von 9 (1 nachträglich) | ≈ 30 s je Folie | ≈ 1 200 zurück je Folie | 15 |
  | Codex, Regel 8 + `high` | 5 von 6 | 393 s | 1,26 Mio. / 18 000 | 10 |
  | Claude Code (Abo), Regel 8 | 5 von 6 | 369 s | 1,47 Mio. / 39 000 | 19 |

  Im Bild gleich gebaut (Code und Ergebnis Schritt für Schritt); Claude
  Code bringt mehr Unterrichtswissen (etwa „Alias im WHERE geht nicht“),
  Codex bleibt schlichter. Keiner nahm ein Bauteil — für SQL gibt es keines
  (Kandidat: Tabelle + Abfrage → Ergebniszeilen, gerechnet).
- **Regel 8 ist seit 5. Dezember 2026 Bedienung, nicht mehr Schritte**
  (Nutzer: „die codex folien sind immernoch sehr schlecht und ohne
  animationen, wie slider“, dann „mach die regel 8 weg“). Steckt in einer
  Inhaltsfolie eine veränderliche Größe (Formel, Parameter, Bedingung,
  Zustand), bekommt sie etwas zum Bedienen — ein Bauteil oder selbst gebaut
  (Regler mit `input`-Ereignis in `start`, Beispiel im Prompt); was man
  anklickt, trägt `data-bedienbar` (kern-fassung 3: ein Klick darauf blättert
  nicht weiter). Der Prüfbefund zählt `bedienbar` (Eingaben, Knöpfe,
  `data-bedienbar`, `.bauteil`); *ausprobieren* nennt „nichts zum
  Bedienen“, beim Bau fragt eine Inhaltsfolie ohne Bedienung einmal nach —
  außer `antwort` nennt den Grund („ohne Bedienung, weil …“). Schritte
  allein sind kein Befund mehr. **Gemessen: Codex sieht seine Folien.** Die
  Vermutung, der Code Mode reiche das Bild aus *ausprobieren* nicht weiter
  ([openai/codex#59982](https://github.com/openai/codex/issues/59982)),
  stimmt hier nicht: Eine Folie zeigte ein Wort aus der Schriftbreite des
  Browsers (nur im Bild erkennbar, nicht aus dem Code rechenbar), Codex las
  es richtig.
- Offen: die Frage an OpenAI (README, Vorbehalt); welches Modell Codex
  nimmt, entscheidet Codex selbst (ohne Nutzerkonfiguration seine Vorgabe)
  — die Karte sagt nur „Codex (Abo)“; Codex legt eigene Protokolle in
  `%USERPROFILE%\.codex` ab, `--ephemeral` nur keine Sitzung.

**Die Antigravity CLI steht** (Nutzer, 9. Dezember 2026: „check mal ob du
den connector mit der desktop gemini app so wie den codex connector machen
könntest“; die Gemini-Desktop-App hat keine Schnittstelle, die Gemini CLI
bedient seit 18. Juni 2026 keine Abos mehr — ihr Nachfolger ist `agy`; Plan
vom `architekt`). `host/lokal/ki_agy.py`, Weg `agy` in `WEGE`, `/api/agy`,
`--agy`, Knopf *Antigravity* in der Kopfleiste, Karte *Antigravity CLI* im
Blatt. Gefunden im PATH oder unter `%LOCALAPPDATA%gyingy.exe`.
Gemessen an agy 1.5.27, kostenloses Google-Konto (Wochenrahmen):
- **Anders als Codex lässt agy nichts abschalten** — 60 eingebaute Werkzeuge
  bleiben, ein System-Prompt fehlt. Die Sicherheit steht deshalb auf drei
  Schichten statt auf Abschalten:
  - **Wegwerf-Heim je Runde** (`USERPROFILE`/`HOME`): Die Anmeldung (Windows-
    Anmeldeverwaltung) bleibt, globale MCP-Server, Hooks, Plugins und
    `GEMINI.md` des Nutzers greifen nicht, und Gespräche, Bilder, Protokolle
    werden danach gelöscht (`aufraeumen()` beim Start für Reste mit Marke).
    `agy conversations clean` löscht die `brain`-Ordner nicht.
  - **Rechteregeln** über `--settings` (nur diese Sitzung): `read_file`,
    `write_file`, `command`, `read_url`, `execute_url`, `download_url`,
    `unsandboxed` verboten, unsere MCP-Werkzeuge einzeln erlaubt. Ohne
    `read_file(*)` las agy `C:\Windows\win.ini`. `strict` mit
    `mcp(slidewright/*)` griff nicht.
  - **Wache mit Erlaubnisliste** auf dem Strom (`stream-json`): durch gehen
    Text, `finish` (die Antwort nach Schema), `call_mcp_tool` an
    `slidewright` mit freigegebenem Werkzeug und ein abgelehntes `read_file`
    auf die Werkzeugbeschreibungen, die agy selbst im Heim ablegt. Alles
    andere beendet den Prozessbaum (`taskkill /T`), die Antwort wird
    verworfen; danach muss der Arbeitsordner genau `.agents/mcp_config.json`
    enthalten.
- **Aufruf:** `agy --input-format stream-json --output-format stream-json
  --settings … --json-schema … --effort high --disable-slash-commands -p=`
  (`-p=` ganz am Ende, sonst nimmt `-p` das nächste Argument als Prompt).
  Der Prompt geht über stdin (132 000 Zeichen gemessen); die Anweisungen vorn
  in `<anweisung-K>` mit der Marke der Anfrage. Token: `input_tokens` ohne
  Cache, `output_tokens` mit Denken.
- **Anmelden** hat keinen Befehl: agy öffnet sich in einem Konsolenfenster
  (Wegwerf-Heim, alle Verbote). **Abmelden** nur in agy selbst (`/logout`);
  die Werkstatt löscht keine Zugangsdaten eines fremden Programms. Der Stand
  kommt aus `agy usage` (angemeldet, Wochenrahmen in %, frei ab) — ein Aufruf
  bei Google, etwa 3 s, deshalb 60 s zwischengespeichert. Die Übersicht
  aller Wege (jeder Start) fragt agy **nie**, sie zeigt nur, was bekannt ist
  (`anmeldestand_bekannt`); gefragt wird, wenn agy gewählt ist oder das Blatt
  *Verbindung zum Modell* aufgeht. Jeder Aufruf läuft mit
  `AGY_CLI_DISABLE_AUTO_UPDATE=true` (`1` wirkt nicht, gemessen): Der Updater
  von agy öffnete sonst jedes Mal kurz ein Terminalfenster — unser
  `CREATE_NO_WINDOW` gilt nur für das direkt gestartete Programm (Nutzer,
  18. Dezember 2026).
- **Die Hook-Sperre steht** (Nutzer, 9. Dezember 2026 erst „ohne hook,
  notiere das aber für später“, am 10. „mach den rest noch der fehlt“).
  `search_web`, Unteragenten und `schedule` erfasst keine Rechteregel. In
  jedem Lauf liegt `.agents/hooks.json` im Arbeitsordner: ein
  `PreToolUse`-Hook mit `"matcher": "*"`, der `host/lokal/agy_wache.py`
  ruft (nur `json` und `sys`, alles in Anführungszeichen, weil die
  portable Fassung unter Pfaden mit Leerzeichen liegt — echt geprüft
  unter „OneDrive - HTL-Rankweil“). Erlaubt sind `finish` (ohne ihn keine
  Antwort nach Schema) und `call_mcp_tool` an `slidewright` mit
  freigegebenem Werkzeug; alles andere ist `deny`, bevor es läuft
  (gemessen: Websuche, Unteragent, `read_file` auf `win.ini`). Der Hook ist
  **fail-open** — ein abgestürzter Hook ließ eine Websuche durch —, deshalb
  wird jeder Fehler in `agy_wache.py` zu `deny`, und die Wache auf dem Strom
  bleibt dahinter. Auch `hooks.json` muss nach der Runde unverändert sein.
- Geprüft in `pruefe_ki_agy.py` (nachgebautes agy, das den MCP-Server
  wirklich startet: Websuche, Unteragent, schedule, send_message, Befehl,
  Schreiben, `win.ini`, unbekanntes Werkzeug, fremder MCP-Server, Spur im
  Arbeitsordner, Kindprozess, Fehlerarten, Halt) und echt mit
  `pruefe_api_echt.py --wirklich --agy` (Einleitung kürzen, Rückfrage über
  `<bisher>`, Folie einfügen: 28–76 s, je rund 70 000 Token hin).
- **Vom `sicherheits-pruefer` geprüft** (10. Dezember 2026): kein hoher
  Befund, drei mittlere, zehn niedrige — nachgebessert. **M1:** Die Wache
  rief `realpath` auf den Pfad eines `read_file`, den das Modell wählte; ein
  UNC-Pfad aus einer Unterlage hätte eine SMB-Verbindung mit dem NTLM-Hash
  aufgebaut. Jetzt entscheidet `_unter` nur am Text. **M2:** Ob die
  Hook-Sperre greift, prüfte niemand — sie ist fail-open, ein AutoRun von
  `cmd` (chcp, conda, clink) vor dem JSON hätte sie still abgeschaltet. Jetzt
  `hook_pruefen()` einmal je Start über `cmd` (sonst geht der Weg nicht, mit
  Satz), und nach jeder Runde muss der Hook zu jedem Werkzeugschritt gefragt
  worden sein (`wache.jsonl` gegen den Strom), sonst verworfen; Hook mit
  `-I -B`. **M3:** `init` wird ausgewertet (agy muss im eigenen
  Arbeitsordner arbeiten). Niedrig: Job-Objekt mit KILL_ON_JOB_CLOSE für
  jeden Aufruf, auch `--version` und `usage` (deren Sprachserver hielt das
  Heim offen); Marke und Aufräumen auch für die Ablage; Hook liest stdin
  ganz, über 1 MB deny; Hook-Sperre auch in der Anmelde-Konsole; Schlüssel
  der anderen Wege und fremde Token aus der Umgebung; eigene Marke für
  `<anweisung-K>`; ungeprüfte agy-Fassung im Hinweis, unbekannte
  Ereignisarten dort verworfen; `%`/`!` im Hook-Pfad abgelehnt; E-Mail aus
  Fehlertexten. Gemessen: Ein Projektordner `A & B %USERNAME% !x` läuft —
  der MCP-Server wird nicht über eine Shell gestartet. **Bewusst offen:**
  unter Linux/macOS zeigt `HOME` ins Wegwerf-Heim (die Sperre des
  Benutzerordners in `lesen.py` greift dort nicht; `*.schluessel` bleibt
  gesperrt).
- **Messlauf DQL** (10. Dezember 2026, `messlauf_bau.py --agy`, dieselben drei
  Notebooks und derselbe Wunsch wie bei Codex/Claude Code, 6 Folien): Von
  sechs Folien wurden zwei fertig, **beide mit `BAUTEIL.sql`**, mit
  Abfrage-Knöpfen, vorher ausprobiert, Zahlen gerechnet. Gescheitert sind
  die übrigen an zwei Fehlern des Wegs, beide behoben: Das Modell kannte die
  Parameter unserer Werkzeuge nicht (agy zeigt MCP-Werkzeuge nur als Namen;
  es riet `suchtext`, `query` …) — jetzt stehen Beschreibung und Argumente
  im Vorspann; und die Wache verwarf den leeren Schritt `error_message`, der
  nach einem Werkzeugfehler kommt. Die Gliederung allein kostete 420 000
  Token, der Lauf 1,06 Mio. — **der kostenlose Wochenrahmen war danach
  leer** (vorher 46 %). Für einen ganzen Vortrag reicht der Gratisplan
  nicht sicher. `SW_PRUEF_AGY_STROM=<datei>` schreibt für Messläufe den
  rohen Strom mit (enthält Antworten des Modells, nie im Betrieb).
- **Kein Desktop-Connector für Antigravity** (Nutzer, 10. Dezember 2026:
  „dann nicht einbauen“): Die App hat keine Schnittstelle für Befehle, ein
  Connector wäre nur Lesen wie bei Claude Desktop; Gemini im Chat gibt es
  über `agy`.
- **Offen:** die Frage an Google (eine Forumsantwort sagt
  „erlaubt, unverändert und unter eigener Anmeldung“ — keine
  Nutzungsbedingung); agy prüft bei jedem Lauf auf Updates (`GEPRUEFT`
  meldet eine andere Fassung, sperrt nicht); der `sicherheits-pruefer`; ein
  Messlauf `messlauf_bau.py` (der Gratisplan reicht für etwa einen ganzen
  Vortrag pro Woche).

### Claude Desktop als Connector

**Scheibe 1 steht** (Nutzer, 3. Dezember 2026: „ich habe jetzt noch claude
desktop app installiert. mach hier auch einen connector“, dann „mach es mit
.mcpb statt config schreiben“; entworfen vom `architekt`). Umgekehrte
Richtung als die Wege oben: Nicht Slidewright ruft ein Modell, sondern
Claude Desktop liest in Slidewright — **nur lesen**, nur solange die
Werkstatt läuft.

- **Gemessen** (Claude Desktop 18.19841 aus dem Store): Eine `.mcpb` mit
  `server.type: node` läuft mit dem Node, das Claude Desktop mitbringt
  (`Claude.exe` als Node, v24), sieht den echten `%APPDATA%` (kein
  MSIX-Umleiten beim Lesen und Schreiben) und erreicht `127.0.0.1`. Sie
  wird zweimal gestartet. `.mcpb` ist unter Windows keinem Programm
  zugeordnet — installiert wird in Claude Desktop unter *Einstellungen →
  Erweiterungen* (hineinziehen). Die Konfigurationsdatei von Claude Desktop
  wird nie angefasst.
- **Das Bundle** (`desktop.mcpb_bauen`, aus `host/lokal/desktop/`):
  `manifest.json`, `server/index.js` (ein Relay ohne Abhängigkeiten) und
  `server/werkzeuge.json` — die Werkzeugliste kommt beim Bau aus
  `desktop.WERKZEUGE`, es gibt sie nur einmal. Reproduzierbar, Fassung der
  Werkstatt im Manifest. *Erweiterung ablegen* schreibt
  `%APPDATA%\Slidewright\Slidewright.mcpb` und markiert sie im Explorer.
- **Der Weg:** Das Relay liest `instanz.json` (seit dieser Scheibe mit
  einem eigenen Geheimnis `mcp`, nie der Token, nie `weiter`), prüft, dass
  der Prozess lebt, lässt sich vom Dienst beweisen, dass er das Geheimnis
  kennt (`POST /api/mcp` mit `{zufall}`, HMAC), und sendet erst dann das
  Geheimnis (`X-Slidewright-MCP`, ohne Origin) mit dem Aufruf. Ein
  falscher Dienst auf dem Port bekommt es nie.
- **Freigabe je Projekt**, nicht Vertrauen allein: `"desktop": true` in
  `projekte.json`, im Blatt *Verbindung zum Modell* (eine Karte wie die Wege,
  unter ihnen, „liest in Slidewright“ — kein Weg für den Chat, keine Wahl) mit zweitem
  Klick und Warnsatz (Claude Desktop ist ein fremdes Programm mit eigenen
  Werkzeugen, Erinnerungen und Konnektoren; was es liest, geht an das
  Claude-Konto). Projekte heißen nach ihrem Namen, kein absoluter Pfad geht
  hinaus.
- **Werkzeuge:** `projekte`, `vortraege`, `liste`, `lesen`, `suchen` —
  über `lesen.Leser`, also dieselbe Pfadprüfung und Sperrliste wie jeder
  Weg zum Modell. Ergebnisse stehen in `<material projekt="…">`.
- **Regel 6:** Jedes Lesen steht sofort als Meldung in der Werkstatt
  (solange eine Freigabe besteht, fragt die Oberfläche alle 3 s nach), in
  der Mitte der Oberleiste als `● Claude Desktop` neben dem Weg (Kupfer
  „liest“, Bernstein „angehalten“, Klick öffnet die Liste; nur eine Anzeige,
  keine Wahl — Nutzer: „warum über die einstellungen?“) und
  mit Pfad und Zeichen in der Liste des Blatts; *Anhalten* sperrt jeden
  weiteren Aufruf. Das Protokoll zählt nur (`desktop`: Werkzeug, Zeichen).
- Geprüft in `pruefe_desktop.py`: ohne Dienst (Freigabe, Pfade, Stopp, das
  Bundle) und mit Dienst über das echte Relay — verwaiste `instanz.json`,
  ein fremder Dienst auf dem Port, Zugang zu `/api/mcp`, Freigeben,
  Entziehen, Anhalten, Protokoll.
- **Offen:** Scheibe 2 (*ausprobieren* mit Bild), 3 (*vorschlagen* — als
  Runde mit `roh`, dann *Neu prüfen* zur Karte, Regel 7), 4 (Reiter öffnen);
  der
  `sicherheits-pruefer` vor dem Release; ob Anthropic die Nutzung so
  sieht, gehört zur offenen Abo-Frage.

### Das kostet die erste Abhängigkeit

Bis hierher hat das Projekt **keine einzige** fremde Bibliothek: kein Node,
kein npm, die `.vsix` von Hand gepackt, die Symbole aus purem Python. Das
`anthropic`-Paket bricht diese Reihe. Bewusst, mit zwei Auflagen:

1. **Sie bleibt in einer Datei.** Nur `host/lokal/ki.py` importiert sie.
2. **Die Werkstatt startet ohne sie.** Fehlt das Paket oder der Schlüssel,
   sagt die Oberfläche ruhig, was zu tun ist, und alles andere funktioniert
   weiter — dieselbe Regel wie für ein Gehäuse ohne `HOST.ki`.

## Ausgeliefert wird ein portabler Ordner

**Entschieden am 23. November 2026:** Slidewright kommt für Windows als
**Zip**. Auspacken — auch auf einen USB-Stick —, `Slidewright.cmd`
doppelklicken, läuft. Keine Installation, kein Python auf dem Rechner,
kein `pip`, keine Adminrechte. Darin: Python *embeddable* (PSF, von der
Python Software Foundation signiert), `host/lokal/`, `werkstatt/`,
`kern/`, `vorlage/`, `docs/vortrag-bauen.md`, `anthropic` samt
Abhängigkeiten und `pypdf`. Der Claude-Code-Weg bleibt drin.

```
Slidewright/
  Slidewright.cmd      startet python\pythonw.exe host\lokal\werkstatt.py
  python/              Python embeddable, neueste Version mit fertigen
                       Wheels für pydantic_core und jiter
  host/ werkstatt/ kern/ vorlage/ docs/
  LICENSE  DRITTE-LIZENZEN.txt
```

Warum so (verglichen am 23. November 2026):

- **Kein eigener Starter, kein Bootloader.** Der Ordner hat den Aufbau des
  Repositorys, alle Pfade stimmen ohne Sonderfall (`HIER`/`WURZEL` aus
  `__file__`). Startet sofort, nichts wird bei jedem Start ausgepackt.
- **Virenscanner sehen nur bekannte, signierte Python-Dateien** — keine
  selbstgebaute exe, die etwas auspackt und startet. Das zählt auf
  verwalteten Schulrechnern, wo die erste Minute entscheidet.
- **Keine GPL, keine Regeländerung.**

Verworfen: **PyInstaller** als eine Datei (GPL-Bootloader im Artefakt,
packt bei jedem Start nach `%TEMP%` aus, notorisch Virenscanner-
Fehlalarme); **C#-Starter** (eine zweite Sprache nur für eine Datei);
**Nuitka** (C-Compiler beim Bauen, langer Bau); **MSIX/Store** (ohne
Signatur nicht installierbar). Ein Installer (Inno Setup, pro Benutzer,
ohne Admin) lässt sich später aus denselben Dateien bauen, wenn jemand
danach fragt; ebenso eine Einzeldatei.

- **Die Werkstatt endet mit ihrem Fenster** (Nutzer, 27. November 2026).
  `pythonw` läuft ohne Konsole, also ohne Strg+C — vorher lief der Dienst
  nach dem Schließen des Fensters ewig weiter, und ein ausgepackter Ordner
  ließ sich nicht löschen (gesehen: zwei Dienste aus `dist/`, einer seit dem
  Vorabend). Jetzt meldet sich die Hülle alle 20 s (`/api/leben`) und beim
  Schließen ab (`/api/tschuess`, `sendBeacon`); ein Neuladen meldet sich
  sofort wieder. Der Dienst endet 8 s nach dem Abschied ohne neues Zeichen,
  nach 30 min ohne jedes Zeichen und ohne jede Anfrage der Oberfläche, oder
  wenn sich nach 10 min nie ein Fenster gemeldet hat — **nie aus Stille,
  solange eine Runde läuft**. **Nach einem Schlaf des Rechners** (Nutzer, 4. Dezember
  2026: nach einer Nacht im Standby endete der Dienst beim Aufwachen, Edge
  blieb offen, ✕ meldete „ließ sich nicht schließen“): Eine Lücke von
  mindestens 60 s zwischen zwei Runden des Wächters zählt als Lebenszeichen
  (`nach_schlaf`); endet er doch aus Stille, nimmt er sein eigenes Edge mit
  (`fenster.zum_ende`), und ✕ ohne Antwort sagt „Slidewright läuft nicht
  mehr“. Der Grund steht in `werkstatt.log` im
  Benutzerordner. (0.6.2 hatte 5 min und zählte nur die Hülle: Ein Bau
  brach mittendrin ab, „Zwischenstand nicht gesichert: failed to fetch“ —
  vermutlich fror Edge das Fenster im Hintergrund ein. Ist der Dienst weg,
  sagt die Oberfläche jetzt, was zu tun ist, statt „Failed to fetch“.) Nur, wenn er selbst ein Fenster geöffnet hat — `--kein-fenster`
  (alle Prüfungen) bleibt, wie es war. Geprüft in `pruefe_werkstatt.py`
  (`sollte_enden` an den Rändern) und `pruefe_reiter.py` (echte Hülle,
  Neuladen, Schließen).
- **`Slidewright.cmd`** blitzt beim Start kurz ein Konsolenfenster auf;
  wer das nicht will, legt sich eine Verknüpfung an. Ohne eigene exe geht
  es nicht ganz ohne.
- **Kein viertes Gehäuse**, sondern eine Verpackung von `lokal`.
- **In den Programmordner wird nie geschrieben.** Projekte liegen, wo der
  Nutzer sie wählt; Schlüssel und Einstellungen in `%APPDATA%`.
- **Ein Browser muss nicht mit.** Fenster und Probelauf nehmen Edge.
- **Neue Fassungen** (Nutzer, 2. Dezember 2026; ersetzt „kein
  Update-Dienst“): Beim Start **eine** Anfrage an die GitHub-API nach dem
  neuesten Release — abschaltbar in den Einstellungen (`"update"`), ohne
  Kennung, ohne Zähler; ein Dienst von uns ist es weiterhin nicht. Laden und
  einspielen nur auf Klick in der Oberleiste, nicht, solange ein Reiter
  Ungespeichertes hat oder arbeitet. `host/lokal/update.py`: Die `.zip.sig`
  (Ed25519, `ed25519.py` in reinem Python) muss zum Schlüssel in
  `update.py` passen, die SHA-256 zur signierten Zeile, das Zip zur
  portablen Form. `update_helfer.py` läuft aus `%TEMP%` mit einer Kopie des
  neuen Python, wartet auf das Ende, tauscht `<Ordner>` ↔ `<Ordner>.neu`
  (zurück, wenn etwas scheitert) und startet die neue mit `--nach-update`,
  die `<Ordner>.alt` wegräumt. Nur die portable Fassung mit beschreibbarem
  Elternordner; sonst zeigt die Oberleiste die Seite des Releases.
  **Signiert wird offline** (`werkzeug/signieren.py --release v…
  --veroeffentlichen`): Der private Schlüssel liegt nur beim
  Projektverantwortlichen (`%USERPROFILE%\.slidewright-signatur\`), nie im
  Repository, nie in CI; der Workflow legt nur einen Entwurf an, und erst die
  Signatur macht ihn zum Release. Wer den Schlüssel verliert, braucht eine
  neue Fassung mit neuem öffentlichem Schlüssel, die man von Hand lädt.
  Geprüft in `pruefe_update.py` — bis zum echten Zip, das sich selbst
  ersetzt und neu startet (fand einen Absturz der neuen Fassung beim Start).
  **Vom `sicherheits-pruefer` geprüft** (0.13.0): kein hoher Befund, drei
  mittlere — M1 `signieren.py --release` signierte ohne lokalen Bau blind
  das Zip aus CI (jetzt Abbruch, `--ohne-vergleich` nur bewusst); M2 der
  Release-Workflow hatte Schreibrechte für den ganzen Bau und Actions an
  Tags (jetzt `contents: read`, ein eigener kleiner Job schreibt den
  Entwurf, `persist-credentials: false`, Actions auf Commit-SHAs); M3 der
  private Schlüssel lag im Klartext (jetzt mit Passphrase, scrypt;
  `--verschluesseln` für einen vorhandenen). Niedrig und nachgebessert:
  `.neu` als Junction (N1), zweimal einspielen zugleich (N2), SHA vor dem
  Auspacken neu gerechnet (N3), VERSION im Zip muss zur Signatur passen (N4),
  ein fremdes `.alt` wird nie gelöscht (N5), `.alt` mit Eigenem bleibt stehen
  (N6), Reste weg (N7), Tag-Name nur über `env` (N8), Seite: Rechte nur im
  Job, der veröffentlicht (N9), Doku (N10), Ed25519 lehnt Schlüssel kleiner
  Ordnung ab (N11). **Auf GitHub** (3. Dezember 2026): Regelsätze schützen
  `main` (nicht löschen, kein Force-Push) und die Tags `v*` (nicht löschen,
  nicht verschieben) — ein Tag ist danach endgültig, also erst taggen, wenn
  *Prüfen* auf GitHub grün ist. Das Zip aus CI war beim ersten Release Byte
  für Byte das lokal gebaute. Die Läufer von GitHub fanden, was lokal nie
  auffiel: Dateitypen aus der Registry (`.mjs`/`.js` kein JavaScript — jetzt
  feste Typen in `Dienst.extensions_map`), ein nicht abgewarteter
  stderr-Leser im Abo-Weg, ein Test mit einem Commit-Hash (nach dem
  Umschreiben weg). **Offen:** Der Signierschlüssel (mit Passphrase) gehört
  auf ein Wechselmedium, nicht auf den Rechner, auf dem Agenten mit Shell
  laufen.
- **Vorerst unsigniert.** Wer das Zertifikat beantragt (Person oder HTL),
  wird mit der Urheberrechtsfrage entschieden.
- **macOS und Linux: vorerst nichts.** Dort bleibt `python werkstatt.py`.
- **Erst nach Fahrplan 5a.** Heute will der Start einen Vortragsnamen; ein
  Doppelklick muss aber die Projektauswahl zeigen.
- **Später:** Prüfung durch Defender bzw. VirusTotal (verlässt den Rechner,
  also bewusst und von Hand).

**Voraussetzung: Programm und Projekte trennen.** `WURZEL` ist heute
beides — Ort von `werkstatt/`, `docs/`, `kern/` und Ort der Vorträge.
Daraus werden `RESSOURCEN` (nur lesen; der Dienst liefert nur
`/werkstatt/` und `/docs/` daraus) und das gewählte Projekt. Ein
Schreibwächter lehnt alles unter `RESSOURCEN` ab; `vorlage/` wird nur
kopiert, nie an Ort und Stelle geöffnet. Der Dateidialog geht unter
Windows über `ctypes` statt `tkinter` (fehlt im Embeddable-Paket) und ruft
nicht mehr `python -c`.

**Das Bauskript steht** (24. November 2026): `werkzeug/zip_bauen.py`, nur
Standardbibliothek.

- `--holen` sucht die neueste Python-Fassung mit Embeddable-Paket (heute
  **3.15.2**; 3.16 gibt es nur als Vorabversion), lädt sie und die Pakete
  (`pip download`, nur fertige Wheels für `win_amd64`) nach `.bau/` und
  schreibt die Prüfsummen nach `werkzeug/zip_bauen.sperre` (eingecheckt).
- Ohne Schalter wird gebaut, ohne Netz: Python und Pakete müssen zur
  Sperre passen; die Dateien des Programms kommen aus dem **eingecheckten**
  Stand (`git show HEAD:…`), nie aus der Arbeitskopie. Reine
  Python-Pakete kommen gebündelt nach `python/pakete.zip` (zipimport, seit
  0.5.0); nur Wheels mit `.pyd` (`pydantic_core`, `jiter`) werden nach
  `python/Lib/site-packages` entpackt. Die `._pth` bekommt beide Zeilen.
  Grund: `anthropic` allein brachte über 3 000 Dateien mit Pfaden bis 160
  Zeichen — der Explorer scheiterte beim Auspacken in einen tiefen Ordner
  (260 Zeichen), und der erste Start dauerte 38 s statt 4 s, weil der
  Virenscanner jede Datei prüfte. `--pruefen` lässt höchstens 120 Zeichen
  je Pfad und 300 Dateien zu (heute 99, längster 102). `DRITTE-LIZENZEN.txt` sammelt die Lizenz von Python und die
  jedes Pakets. Das Zip ist reproduzierbar (sortiert, feste Zeitstempel).
  Ergebnis: `dist/Slidewright-<version>-win64.zip`, etwa 20 MB.
- `--pruefen` packt es aus und startet es mit leerem `PATH`, ohne
  `PYTHON*`-Variablen: Oberfläche da, `anthropic` ladbar, neues Projekt
  anlegbar, die Vorlage im Programm als Projekt abgelehnt — und der
  Programmordner danach Byte für Byte unverändert (auch kein
  `__pycache__`: `pythonw -B` im Starter, `sys.dont_write_bytecode` in
  `werkstatt.py`).
- Der Dateidialog kommt aus `host/lokal/dialog.py`: der Dialog des
  Explorers über COM (`ctypes`), tkinter nur als Rückfall.
  `pruefe_dialog.py` zeigt ihn einmal kurz und bedient ihn selbst.
- **Offen:** Start in Windows Sandbox (ein Rechner ohne je installiertes
  Python), Defender-Prüfung, und das Fenster selbst (Edge im App-Modus)
  aus dem Zip — beides von Hand.

## Die eigene Endung `.slidewright`

**Steht seit 2. Dezember 2026** (0.12.0; Nutzer: „der kern ist ja in
slidewright. warum muss der mitreisen?“, entworfen vom `architekt`, Scheiben
A–F gebaut, G zurückgestellt).

- **Regel 2 gilt für das, was weitergegeben wird** — die veröffentlichte
  `<Vortrag>.html`. Der Arbeitsordner eines neuen Vortrags hat **kein**
  eigenes `kern/`; seine `index.html` lädt weiter `kern/…`, die Werkstatt
  bildet das auf ihr eigenes ab (`_abbildung`), ebenso Export
  (`einzeldatei.KERN_WERKSTATT`), Blatt, `werkzeug/mit_kern.py`. Ohne
  Slidewright geöffnet, zeigt `#ohne-slidewright` einen Hinweis (von
  `kern/stil.css` ausgeblendet). Altbestand mit eigenem `kern/` bleibt.
- **Damit muss `kern/` rückwärtskompatibel bleiben:** `kern-fassung` im Kopf
  von `kern/vortrag.js`; `pruefe_kern_kompat.py` gegen
  `werkstatt/test/kompat/flaeche.json`. Nie etwas wegnehmen oder umbenennen;
  wer etwas hinzufügt, erhöht die Fassung und ruft `--aktualisieren`.
- **`<Ordner>.slidewright`**: `{"slidewright":"vortrag","format":1,"kern":N}`,
  höchstens 4 KB, kein Pfad. Ein festes Ziel in `ablage`
  (`dokument_schreiben`), nur Zahlen, `kern` steigt nie ab; eine fremde Datei
  gleichen Namens bleibt. Zu neu → `dokument_passt` gibt einen Satz, der
  Reiter geht nicht auf.
- **Doppelklick** (`--oeffnen <datei>`): geprüft wie ein Pfad (kein
  Netzpfad, kein Verweis, gültiger Inhalt, ein Vortrag daneben). Vertraut
  wird **nie** über die Datei: im nächsten vertrauten Vorfahren (≤ 4 tief,
  kein Punktordner) geht er auf, sonst fragt die Startseite (Vortrag,
  Elternordner, Projekt über `vortraege/`) — der Klick ist die Zustimmung,
  ein Sammelordner braucht weiter den zweiten Klick. Zone.Identifier
  (ZoneId 3/4) zeigt eine Warnung.
- **Eine Werkstatt je Benutzer**: `%APPDATA%\Slidewright\instanz.json`
  (pid, port, `weiter` — ein eigenes Geheimnis, nie der Token). Eine zweite
  gibt den Pfad an `POST /api/weiter` (nur mit `X-Weiter`, ohne Origin) und
  endet; die laufende prüft wie beim Start und legt eine Aufgabe ab, die die
  Hülle über `/api/aufgabe` abholt (Reiter, Meldung, Angebot zum Wechsel).
  Nur wer ein eigenes Fenster hat, schreibt `instanz.json`
  (`--eine-instanz` für Prüfungen).
- **Registrierung** (`host/lokal/endung.py`): HKCU, ProgID
  `Slidewright.Vortrag`, Merkmal `SlidewrightWurzel`, nur mit Zustimmung
  (Einstellungen, `"endung": true`). Nie einem fremden Programm oder einer
  anderen vorhandenen Kopie weggenommen, außer auf Klick. Prüfungen nur unter
  `HKCU\Software\SlidewrightPruefung` — nie unter dem echten Schlüssel.
  Geprüft in `pruefe_endung.py`, bis zum echt ausgeführten Befehl.
- **Vom `sicherheits-pruefer` geprüft** (0.12.0): kein hoher Befund, ein
  mittlerer, acht niedrige — alle nachgebessert. **M1:** Die zweite Werkstatt
  glaubte jedem, der auf dem Port aus einer verwaisten `instanz.json`
  antwortete (ein Prozess eines anderen Benutzers hätte jeden Start
  geschluckt und die Pfade mitgelesen). Jetzt muss der Prozess leben und der
  Dienst das Geheimnis beweisen (HMAC über eine Zufallszahl), bevor ein Pfad
  hinausgeht. Dazu: Edge wird nur beendet, solange das eigene
  `Popen`-Objekt lebt (keine wiederverwendete PID, N1); die Wahl auf der
  Startseite muss den angezeigten Pfad nennen (N2); verbundene Netzlaufwerke
  und Verweise im Pfad werden vor dem Zugriff abgelehnt (N3); eine verwaiste
  `instanz.json` wird nur weggeräumt, wenn sie noch dieselbe ist (N4);
  `instanz.json` und das Symbol exklusiv angelegt (N5); eine maschinenweite
  Zuordnung gilt als fremd (N6); ein gesperrtes `.slidewright` lässt das
  Speichern nicht scheitern (N7); `mit_kern.py` kopiert nur die
  Vortragsdateien (N8).
- **Offen (G):** ältere Vorträge umstellen (`kern/` weg, nur bei
  byte-gleicher Kopie, über `kern_zurueck` umkehrbar — Löschen über `ablage`
  ist neu, vorher `sicherheits-pruefer`); ein gerendertes
  Kompatibilitätsnetz (alte Vorträge mit neuem `kern/` im Bild); ein
  Hinweis beim ersten Start der portablen Fassung, dass es den Schalter gibt.

## Ein Vortrag als eine Datei

**Steht seit 23. November 2026.** Ein Knopf *Veröffentlichen* in der
Kopfleiste erzeugt `<vortrag>.html` — **eine** Datei, die alles enthält,
was die `index.html` lädt: `stil.css`, `eigen.css` als `<style>`,
`helfer.js`, `bilder.js`, `folien.js`, `vortrag.js` als `<script>`, in
derselben Reihenfolge. Läuft per Doppelklick und offline (Regel 2), geht
per Mail, Moodle oder Stick weiter. Ohne Werkstatt:
`python host/lokal/einzeldatei.py <vortragsordner> -o ziel.html`.

- **Gebaut im Gehäuse, geschrieben neben die `index.html`** (Nutzer, 29.
  November 2026; vorher ein Download). `host/lokal/einzeldatei.py` (reines
  Python) baut, `POST /api/veroeffentlichen` schreibt `<Ordner>.html` über
  `ablage.veroeffentlichen` — ein festes Ziel, kein Schnappschuss (die
  Datei lässt sich jederzeit neu bauen). Überschrieben wird nur eine
  Datei, die mit der Marke von `einzeldatei.MARKE` beginnt; eine eigene
  gleichen Namens bleibt, mit Satz. *Im Explorer zeigen* öffnet genau
  diese Datei. Ein Gehäuse ohne `HOST.veroeffentlichen` bietet weiter den
  Download (`GET /api/export`). Mit ungespeicherten Änderungen wird nicht
  exportiert — exportiert wird, was auf der Platte steht.
- **Unbenutzte Bauteile fallen weg** (29. November 2026). Die Bibliothek
  steht in Blöcken `/* bauteil:x */ … /* /bauteil:x */`, ein Block nennt
  mit `/* braucht: y */`, worauf er aufbaut; was mehrere brauchen, steht
  im Abschnitt *gemeinsam* davor. `einzeldatei.bauteile_kuerzen` behält
  nur, was `folien.js`/`bilder.js` als `BAUTEIL.name` aufrufen, samt
  Abhängigkeiten — wird `BAUTEIL` anders angesprochen (`BAUTEIL[…]`,
  `var B = BAUTEIL`), bleibt alles. `pruefe_bauteile.py` exportiert jedes
  Bauteil allein und lässt es laufen, und prüft statisch, dass kein Block
  ungenannt auf einen anderen zählt.
- **Gelesen wird nur aus dem Vortragsordner und `../kern/`**, nur `.js`
  und `.css`, keine Punktdateien. Eine `index.html`, die anderswo lädt,
  ein Symbol oder Bild per `src`/`href` einbinden will oder ihre Skripte
  auf eine unbekannte Art nachlädt, wird abgelehnt — mit Satz, statt eine
  Datei auszugeben, die beim Öffnen leer bleibt. Erkannt werden
  `<script src>` und der `document.write`-Lader der Vorlage.
- **Verweise ins Netz werden entfernt und genannt.** Die Vorlage lädt
  Inter und JetBrains Mono von Google Fonts; im Export fallen sie weg,
  die Folien nehmen die nächste Schrift aus `stil.css` (Segoe UI, Cascadia
  Mono). Die Meldung sagt das.
- **`</script>` und `<!--` im Code** werden zu `<\/script>` und `<\!--`
  — dasselbe in Zeichenkette, Ausdruck und Kommentar, aber kein vorzeitiges
  Ende des Blocks. Ebenso `</style>`.
- **Kein Pfad dieses Rechners** darf in der Datei stehen; steht einer in
  `folien.js`, wird abgelehnt.

- **Nichts aus der Werkstatt geht mit:** kein Chat, kein `.slidewright/`,
  keine Pfade, keine Unterlagen. Der Lizenzhinweis aus `kern/` bleibt
  drin — MIT verlangt das.
- **Nur Ausgabe.** Bearbeitet wird weiter `folien.js`; die exportierte
  Datei wird nie zurückgelesen. Alles in einer Datei als Arbeitsform wäre
  schlechter: Jede Änderung schriebe die große Datei um, und der Diff
  wäre unlesbar.
- **Geprüft** (`werkstatt/test/pruefe_export.py`): die exportierte Vorlage
  allein in einem leeren Ordner — beim Öffnen und beim Durchblättern keine
  einzige Anfrage außer an sich selbst, keine Ausnahme; jede Folie im
  Druckbild zeichengleich und Pixel für Pixel wie das Original (beide mit
  gesperrtem Netz, Animationen angehalten); dazu 26 Fälle ohne Browser
  (was abgelehnt wird, was nie mitgeht) und der Knopf in der echten
  Werkstatt bis zur heruntergeladenen Datei.
- Zahlt direkt auf das Erfolgsmaß ein: Ein Vortrag, den man als eine
  Datei weitergeben kann, ist einer, den andere sehen.

## Projekte

**Neu gefasst am 24. November 2026** (Nutzer, bewertet vom `architekt`):
**Projekt ≠ Speicherort.**

| | Projekt | Ablage (ein Vortrag) |
| --- | --- | --- |
| was | Ordner mit Unterlagen: Skripten, Übungen, andere Vorträge | Ordner **im Teilbaum des Projekts** mit `index.html`, `folien.js`, `kern/`, `README.md`, `.slidewright/` |
| Modell | darf lesen (Vertrauen, Regel 6) — auch andere Vorträge, als Vorbild | schreibt nie selbst — nur Vorschlag → Prüfung → Klick (Regel 7) |
| Werkstatt | schreibt dort **nie** (Ausnahmen: *Neuer Ordner* legt einen leeren Ordner an; *Löschen* im Baum verschiebt auf Klick in den Papierkorb) | schreibt nur dort, nur über `ablage.py` |

- **Ein Projekt hat mehrere Vorträge.** Ein Vortrag ist ein Ordner mit
  `index.html` und `folien.js` (keine Markerdatei). Gefunden wird er beim
  Öffnen: Tiefe ≤ 4, Punktordner, `kern/` und Verweise übergangen. Ein
  Vortrag in einem Vortrag nicht — außer in einem, der die Projektwurzel
  ist (Altbestand).
- **Altbestand:** Ein Vortragsordner (wie `vorlage/`, oder ein Projekt aus
  5a) öffnet sich weiter: Projekt und Ablage sind derselbe Ordner
  („Wurzel-Ablage“). Daneben können Unterlagen liegen — die Vorschau
  liefert deshalb dort nur Webdateien **direkt** im Ordner und `kern/`
  aus, nichts aus Unterordnern.
- **Der Schreibwächter** (`host/lokal/ablage.py`): erlaubt sind nur
  `folien.js`, `README.md`, `.slidewright/chat.json`,
  `.slidewright/verlauf/<marke>.js`, `.slidewright/bau/<nr>.json` — und
  `neuer_vortrag()`, dazu (7c) `kern_aktualisieren()`/`kern_zurueck()`
  mit festen Zielen: die vier Dateien in `kern/` und die `index.html`,
  vorher `.slidewright/verlauf/<marke>-kern.json`. Seit 0.8.0 dazu:
  `blatt.js` und `.slidewright/verlauf/<marke>-blatt.txt` (über
  `ERLAUBT`, nur die geprüfte Form), und zwei feste Ziele außerhalb von
  `ERLAUBT`: `ablage.veroeffentlichen` (`<Ordner>.html`,
  `<Ordner>-arbeitsblatt.html`, `<Ordner>-loesung.html`, nur über eine
  eigene Datei mit Marke; seit 0.10.0 dazu `ablage.veroeffentlichen_pdf`
  für `<Ordner>-arbeitsblatt.pdf` und `-loesung.pdf`, Marke als
  PDF-Kommentar hinter `%%EOF`) und `ablage.blatt_anlegen` (`blatt.html`, nur
  wenn sie fehlt oder byte-genau eine frühere Vorlage ist). Kein Teil des Pfads vom Projekt bis zum Ziel darf ein
  Verweis sein (Junction, Symlink; OneDrive-Platzhalter sind keine — das
  Merkmal „Name-Surrogat“ im Reparse-Tag unterscheidet). Geschrieben wird
  daneben und umbenannt. `pruefe_ablage.py` sucht statisch, dass kein
  anderes Modul in ein Projekt schreibt.
- **`/projekt/` ist die Ablage des offenen Vortrags**, nie der
  Projektbaum. Die Kennung steht für das Paar Projekt und Vortrag; ein
  anderer Vortrag ist ein Wechsel (neue Kennung, neuer Vorschau-Port).
- **`projekte.json` Version 2** merkt je Projekt den zuletzt offenen
  Vortrag (`aktiv`).
- **„Neues Projekt“** legt einen leeren Ordner an; **„Neuer Vortrag“**
  legt im Projekt `vortraege/<Name>` an (fehlende Zwischenordner mit),
  aus der Vorlage — **seit 0.12.0 ohne eigenes `kern/`** (siehe *Die
  eigene Endung*), mit `<Name>.slidewright`.
- **Unterlagen und Vorlagen links gibt es nicht mehr** —
  `/api/unterlagen` ist weg, `werkstatt.json` wird nur noch gelesen (ihr
  Chat übernommen). 5d schrumpft auf „globale Freigabe eines Ordners
  außerhalb“ und ist zurückgestellt, bis jemand danach fragt.
- **Links steht das Projekt als Dateibaum, wie in VS Code** (Nutzer, 27.
  November 2026; ersetzt die Vortragsliste, wo das Gehäuse `HOST.baum`
  kann). Ordner auf- und zuklappen, ein Vortrag öffnet sich mit einem
  Klick als Reiter, „+“ an einem Ordner legt dort einen neuen an. Geholt
  wird je Ordner beim Aufklappen (`GET /api/baum`, `lesen.baum`): nur
  Namen und Größen, nie Inhalt, zählt nicht als Lesen und erscheint in
  keiner Leseliste — mit derselben Pfadprüfung wie `liste`/`lesen`/
  `suchen`. Punktdateien und `kern/` stehen nicht darin; gesperrte Namen
  (`*.pem`, `credentials` …) stehen grau mit Schloss da — so sieht man,
  was das Modell nie liest. Auf der Startseite eines Projekts ohne Vortrag
  steht derselbe Baum. Ohne gewählten Ort entsteht ein Vortrag weiter in
  `vortraege/<Name>`; nur das „+“ des Baums nimmt den gewählten Ordner
  (ein bloß aufgeklappter Ordner wurde sonst still zum Ziel — gefunden
  vom Test: ein Vortrag landete in `skript/`).
- **Quellen je Vortrag:** ◎ an einer Datei markiert sie als Material
  dieses Vortrags, gespeichert in `.slidewright/quellen.json` (höchstens
  30, jeder Pfad durch `lesen.quelle_pruefen`). In jede Anfrage geht nur
  die Liste der Pfade als Abschnitt `<quellen-K>` (Material, keine
  Anweisung), nie Inhalt; das Modell liest sie über die Werkzeuge, also
  sichtbar in der Leseliste (Regel 6). Die Sendezeile nennt sie als Teil.
- **Ein neuer Vortrag ist leer:** eine Titelfolie mit seinem Namen
  (`ablage.leere_folien`, Marke `slidewright:leer` im Kopf), nicht mehr die
  neun Beispiele der Vorlage. Solange die Marke da ist und es eine Folie
  gibt, öffnet sich unten der Chat, der Knopf heißt „Vortrag bauen“, und
  Senden startet den Bau des ganzen Vortrags (Gliederung → Folie für
  Folie → „Alle übernehmen“, das eine `folien.js` ohne Marke schreibt).
- **Die Titelfolie setzt Slidewright selbst** (Nutzer, 18. Dezember 2026:
  „macht er oft keine titelfolie mehr, sondern nur eine weiße folie“).
  Die Gliederung liefert `titel` und `titelfolie` (`untertitel`, `notizen`),
  `BAU.titelFolie` baut daraus ohne Anfrage immer dieselbe Folie (`nacht mitte
  titelfolie`); Prüfung und Probelauf wie bei jeder anderen. Schickt das
  Modell doch eine mit, wird sie zu dieser. Sie ist nie Vorbild für die
  übrigen. Die Klasse `titelfolie` ist der Griff für spätere
  Gestaltungsvorlagen und darf nicht umbenannt werden.
- **Gestaltungsvorlagen** (Nutzer, 18. Dezember 2026: „templates anlegen
  (titelfolie, normalefolie und designs für die buttons und slider) … beim
  erstellen eines neuen vortrages wird das template das ausgewählt wurde
  mitgeliefert“; entworfen vom `architekt`). Scheibe 2 steht: drei
  mitgelieferte in `werkstatt/themen/<name>.css` (*Slidewright*, *Tafel*,
  *Skript*), Musterfolien in `muster.de.js`/`muster.en.js`, Auswahl im Blatt
  *Neuer Vortrag* (`themaschau.html`, `/api/themen`, zuletzt gewählte in
  `einstellungen.json`).
  - Der Vortrag bekommt **Kopien**: `thema.css` (zwischen `stil.css` und
    `eigen.css`, nur beim Anlegen geschrieben, `ablage.thema_einhaengen`) und
    `.slidewright/muster.js`. Ohne `thema` entsteht er wie vorher.
  - **kern-fassung 5:** `kern/` liest Namen wie `--radius`, `--knopf-rand`,
    `--code-grund`, jeder mit dem alten Wert als Rückfall; `H.F` kommt mit
    `--thema: 1` aus der CSS. Ohne diese Marke bleibt jeder Vortrag Pixel für
    Pixel gleich (geprüft an Vorlage, Galerie und Tour). Die Namen stehen in
    `flaeche.json` (`thema`) und werden **nie umbenannt**.
  - `nacht` heißt „die abgesetzte Folie“, nicht dunkel (*Skript* ist hell).
    Wer in `kern/` eine feste Farbe schreibt, bricht *Tafel* — neue Farben nur
    über einen Namen mit Rückfall.
  - `host/lokal/thema.py` prüft Form und Kontrast (Schrift 4,5:1, Regler und
    Knopfrand 3:1), `pruefe_thema.py` jede Vorlage mit jeder Musterfolie und
    jedem Bauteil. Regeln für Knöpfe und Regler stehen in `:where()`, damit
    jede Klasse in `eigen.css` gewinnt.
  - Beim Bau geht `<muster-K>` mit (Material, höchstens 12 000 Zeichen, ohne
    Titelfolie).
  - **Scheibe 3 steht** (18. Dezember 2026): Die Antwort hat ein Feld `thema`
    (`werte` für `:root`, `regeln`), auch mit `art: nichts`. Gerechnet und
    geprüft wird **nur im Dienst** (`thema.anwenden`, `POST /api/thema`, mit
    `nur: true` ohne Schreiben für Diff und Probelauf) — keine zweite Fassung
    in JavaScript. Farben nur `#rrggbb` für benannte Werte, in Regeln nur
    `var(--…)`; ein Selektor mit Elementen nur, wenn er schon in der Datei
    steht. Kontrast unter 4,5 ist ein Hinweis, Fließtext unter 3 eine Sperre.
    Der alte Stand liegt als `<marke>-thema.css` im Verlauf.
  - **Eine eigene Vorlage ist ein Vortragsordner** im Projekt *Vorlagen*
    (`ablage.vorlagen_ordner`: `%USERPROFILE%\Slidewright\Vorlagen`; liegt
    dort das Programm, `Slidewright-Vorlagen`). Deshalb gehen Chat, Verlauf und
    Papierkorb ohne eigenen Weg. In einen Vortrag kommen Kopien von `thema.css`,
    `eigen.css` und `folien.js` (als Muster, nur Text). Die Auswahl zeigt sie
    mit den mitgelieferten Musterfolien; ihr CSS reist als Name des Rahmens,
    der Code ihrer Folien läuft dort nie.
  - **Vom `sicherheits-pruefer` geprüft** (18. Dezember 2026): kein hoher
    Befund, vier mittlere, sieben niedrige, nachgebessert. **M1:** Eine fremde
    Vorlage lud beim Öffnen des Blatts aus dem Netz (`\75rl(`, ein `/*` in
    einer Zeichenkette) und nahm das in veröffentlichte Vorträge mit. Jetzt
    `thema.LAEDT` auf dem ganzen Text, **kein Backslash in Vorlagen-CSS**, und
    `themaschau.html` mit CSP ohne Netz. **M2/M3:** ein leerer Trenner im
    Selektor und offene Kommentare hielten den Dienst an — Kommentare entfernt
    nur noch `css_regeln.ohne_kommentare` (einmal durch, gleich lang, kennt
    Zeichenketten). **M4:** Aussehen, eigen.css und Folie sind drei Dateien;
    scheitert eine spätere, sagt die Karte „nur teilweise“, und der zweite
    Klick macht dort weiter. Ein unbekannter Vorlagenordner fragt vor dem
    Vertrauen nach.
  - **Offen:** Wird das Zip erst nach dem Anlegen eigener Vorlagen nach
    `%USERPROFILE%\Slidewright` ausgepackt, stehen sie nicht mehr in der
    Auswahl (die Dateien bleiben).
  - **Offen:** Scheibe 4 (bestehenden Vortrag umstellen, alle Folien messen),
    Teilen fremder Vorlagen, „aus diesem Vortrag eine Vorlage machen“.
    Arbeitsblätter bleiben ohne Vorlage.
- **Vom `sicherheits-pruefer` geprüft** (27. November 2026): kein hoher,
  kein mittlerer Befund; sieben niedrige, alle nachgebessert. Baum und
  `liste` lösen Verweise nicht mehr auf (nur `lstat` — ein Symlink auf
  `\\host\share` hätte beim bloßen Auflisten eine SMB-Verbindung
  aufgebaut); große Ordner werden erst gekürzt, dann angesehen;
  `quellen.json` wird früh gekürzt; der Bau schickt ohne Lesen keine
  Quellen; Zeilentrenner im Titel werden Leerzeichen; markierte Quellen
  klappen ihren Ordner auf und stehen mit Pfad im Tooltip; „leer“ heißt
  Zeichen für Zeichen die angelegte Titelfolie (`BAU.istLeer`), nicht nur
  die Marke.
- **Projekt öffnen oder anlegen ist ein Knopf und ein Dialog** (Nutzer,
  27. November 2026): „Projekt öffnen oder anlegen …“ zeigt den
  Ordnerdialog des Explorers; man wählt einen Ordner, in dem die
  Unterlagen schon liegen, oder legt dort mit „Neuer Ordner“ einen an.
  Der frühere Weg „Name eingeben, dann Ort wählen“ legte immer einen
  neuen, leeren Ordner an — die Unterlagen kamen so nie ins Projekt; er
  ist weg (`tun: "neu"` bleibt nur für `zip_bauen.py --pruefen`).
- **Löschen im Projektbaum** (Nutzer, 12. Dezember 2026: „löschen von
  ordner und datein soll im projektbaum ermöglicht werden“; ersetzt „gelöscht
  wird im Explorer“ für alles *im* Projekt, nicht für den Projektordner
  selbst). `tun: "loeschen"`, `ablage.in_den_papierkorb`: immer der
  Papierkorb von Windows, nie endgültig — ein Laufwerk ohne Papierkorb
  (Stick, Netz) wird abgelehnt. Der erste Klick fragt (Zahl der Dateien,
  ganzer Vortrag?), der zweite löscht. Jeder Pfadteil muss genau so im Ordner
  stehen wie im Baum; Punktnamen, `kern/`, Verweise, das Programm und der
  Projektordner nie; ein offener Vortrag und seine Dateien erst nach dem
  Schließen des Reiters. Kein Werkzeug des Modells. Der erste Klick gibt eine
  einmalige Marke über Projekt und Stand, nur mit ihr löscht der zweite — eine
  alte Seite löschte sonst im neuen Projekt. Prüfungen setzen
  `SW_PRUEF_PAPIERKORB`. Der Baum zeigt seither keine Dateigrößen.
- **Den Projektordner: aus der Liste entfernen, im Explorer zeigen — nie löschen.** Jeder
  Eintrag der letzten Projekte hat ✕ (aus der Liste, der Ordner bleibt;
  beim offenen Projekt ausgegraut) und „Im Explorer zeigen“ (`tun:
  "zeigen"`, nur für einen Ordner aus der eigenen Liste). Einen
  Projektordner löscht die Werkstatt nicht: Er enthält die Unterlagen des
  Nutzers, und dort schreibt sie nie. Gelöscht wird im Explorer, in den
  Papierkorb.

Darauf gebaut (Fahrplan 6b–6d, stehen): ein ganzer Vortrag über den
Chat, einzelne Folien einfügen und löschen, Reiter oben wie in einer IDE
— mehrere Vorträge zugleich offen, jeder mit eigener Kennung und Vorschau.

---

**Ursprünglich entschieden am 23. November 2026** (Projekt = Vortrag),
gebaut in 5a–5b. Was davon nicht durch das Obige ersetzt ist, gilt weiter:

**5a steht seit 23. November 2026** (`host/lokal/projekte.py`, `/api/projekte`,
`/api/projekt`, linke Leiste und Startseite). Was davon noch fehlt, steht
am Ende dieses Abschnitts.

**Ein Projekt ist ein Ordner, den der Nutzer wählt — wie in Claude Code.**
Ein neues Projekt heißt: in diesem Ordner arbeiten und ihm vertrauen. Die
Werkstatt öffnet sich ohne Argument mit der Projektauswahl und wechselt im
laufenden Dienst zwischen Projekten. Der Chatverlauf liegt im Projekt, in
`.slidewright/chat.json` neben den Schnappschüssen.

**`werkstatt.json` fällt weg** (entschieden am 23. November 2026). Nach 5d
stünde darin nur noch der Chat — und der gehört nicht in eine Datei, die
beim Weitergeben zum Bearbeiten mitwandert. `.slidewright/` ist für git
ignoriert und bleibt beim Weitergeben draußen, außer man kopiert es
ausdrücklich mit. Bestehende `werkstatt.json` werden beim ersten Öffnen
übernommen. Damit dürfen in der Leseliste auch Dateinamen aus Freigaben
stehen.

**Vertrauen heißt lesen, nicht schreiben.** Das Modell darf alle Dateien
im Projekt samt Unterordnern lesen (Regel 6). Geschrieben wird weiter nur
über Prüfung → Diff → Klick → Schnappschuss (Regel 7) — der bewusste
Unterschied zu Claude Code, wo Vertrauen auch Schreiben erlaubt.

**Dazu freigegebene Ordner**: andere Vorträge, Unterlagen — nur lesend,
je Projekt oder global. Die heutigen *Unterlagen* und *Vorlagen* links
werden genau das.

**Vertrauen und Freigaben liegen im Benutzerordner** (`projekte.json`,
geschlüsselt nach dem aufgelösten Pfad), nie im Projekt — ein geklonter
Ordner darf sich nicht selbst vertrauen.

**Überholt seit 0.12.0** (siehe *Die eigene Endung*): Neue Vorträge haben
kein eigenes `kern/` mehr; statisch läuft nur die veröffentlichte Datei, die
`index.html` zeigt ohne Slidewright einen Hinweis. Was folgt, gilt für den
Altbestand: **`kern/` liegt im Projekt.** „Neues Projekt“ kopiert `kern/` hinein, und
`index.html` lädt `kern/…` statt `../kern/`. Nur so läuft der Doppelklick
ohne Elternordner (Regel 2), und der Lizenzhinweis reist mit. Ist die
Kopie älter als die Werkstatt, bietet diese „kern/ aktualisieren“ an — von
Hand, mit Schnappschuss. Altbestand mit `../kern/` bekommt nur `../kern/`
abgebildet; den Elternordner liefert der Dienst nicht mehr aus.

**Lesewerkzeuge: eine Umsetzung für beide Wege.** `host/lokal/lesen.py`
(reines Python): auflisten, lesen, suchen, mit Pfadprüfung, Zählung und
Protokoll. Der API-Weg ruft es über eine Werkzeugschleife des SDK; der
Abo-Weg über einen eigenen kleinen MCP-Server (`lesen_mcp.py`) — Claude
Codes eigene Werkzeuge bleiben aus. Grund: Dort sähen wir den Inhalt erst,
wenn er schon beim Modell ist, die Obergrenze ließe sich nicht vorher
durchsetzen, und die Sicherheit hinge an einem Programm, das sich fast
täglich ändert. Und nur so passen Codex und die Antigravity CLI dazu (siehe
*Weitere Wege*).

**Gemessen am 24. November 2026** (Claude Code 2.1.330): `--safe-mode`
schaltet MCP ganz ab — auch einen ausdrücklich übergebenen Server. Ohne
`--safe-mode`, mit `--restricted`, `--tools ""`, `--setting-sources ""`,
`--strict-mcp-config --mcp-config <unser Server>` und eigenem System-Prompt:
gemeldet werden nur `StructuredOutput` und unser Werkzeug, geladen nur die
eingebauten Plugins (`cc-plugin-*`), keine Hook-Ereignisse; eine
`CLAUDE.md` mit Anweisung im Elternordner wirkt nicht; der Arbeitsordner
bleibt leer. Der Abo-Weg nimmt deshalb `--restricted` statt
`--safe-mode`, und die Wache beim Start lehnt zusätzlich jedes Plugin ab,
das nicht eingebaut ist.

**Pfadprüfung** (abgelehnt, nicht normalisiert): `..`, `:` (Datenströme,
Laufwerke), UNC und absolute Pfade, Namen mit Punkt oder Leerzeichen am
Ende, Links nach draußen (aufgelöst mit `realpath`). **Nie gelesen:**
alles mit führendem Punkt, `*.schluessel`, `*.env`, `*.pem`, `*.key`,
`id_rsa*`, `*.kdbx`, `credentials*`, der Slidewright-Benutzerordner. **Nicht vertraubar:** Laufwerkswurzel,
Benutzerordner, System- und Programmordner; Desktop, Dokumente, Downloads
nur mit zweitem Klick. **Grenzen:** 50 000 Zeichen je Aufruf (auch eine
einzelne lange Zeile; weiter mit `ab_zeile`), 150 000 je Runde (vom Dienst
auf 1 000–400 000 begrenzt), höchstens 500 Lesevorgänge je Runde, Suche
wörtlich, keine Binärdateien. Dateien, die OneDrive nur online hält,
werden nicht gelesen. **Auch abgelehnt** (sicherheits-pruefer, 5b):
Gerätenamen (`NUL`, `CON`, `COM1`, auch mit Endung), Steuer- und
Bidi-Zeichen im Pfad, Dateien mit mehreren Namen (Hardlinks — `realpath`
sieht nicht, dass der andere `.env` heißt). Die Suche betritt keine
Junctions und prüft jeden Fund wie `lesen`; das Ereignis nennt die Dateien
mit Treffern. **Dokumente** (Nutzer, 12. Dezember 2026:
„das lesen von dateien wie .pdf, word und weitere formate soll möglich
sein“): `host/lokal/auszug.py` macht aus PDF (`pypdf`, BSD-3-Clause, nur
dort importiert), `.docx`, `.pptx`, `.xlsx` und LibreOffice Text
(Standardbibliothek, Zip und XML), mit Zeilen „--- Seite 3 ---“. Je Dokument
ein eigener Prozess mit Zeitgrenze (45 s), der nur Bytes bekommt, nie einen
Pfad; DTD und Zip-Bomben abgelehnt. `lesen` und `suchen` nehmen ihn für jeden
Weg zum Modell und für Claude Desktop; `suchen` sagt, wenn es Dokumente
auslassen musste (60 Stück, 30 s). Abgelehnt mit Grund: eingescannt (kein
Text), Passwort, `.doc`/`.xls`/`.ppt`. **Offen:** Bilder und Zeichnungen in
Dokumenten sieht das Modell nicht. Das Kind läuft in einem Job-Objekt
(`job.py`: 1 GB, kein weiteres Programm, endet mit uns), höchstens zwei
zugleich, mit fast leerer Umgebung; ausgeblendeter Text aus Word fällt weg,
ausgeblendete Blätter und Folien sind gekennzeichnet.

**Wie es gebaut ist** (5b, steht): Die Oberfläche startet eine **Runde**
(`POST /api/ki/runde`) statt eines blockierenden Aufrufs, fragt sie mit
`GET /api/ki/runde?runde=…&ab=n` ab (wartet bis 8 s auf Neues) und hält
sie mit `POST /api/ki/stopp` an. Der Weg zum Modell bekommt `projekt`,
`ereignis`, `halt`, `obergrenze`: `ki.py` führt die Werkzeuge in einer
Schleife selbst aus (höchstens 25 Aufrufe, der Stopp schließt auch einen
laufenden Strom), `ki_abo.py` startet `lesen_mcp.py` als MCP-Server und
liest dessen Protokolldatei live mit. Ein Projektwechsel hält jede
laufende Runde an. Die Leseliste (Art, Pfad, Zeichen, Grund — nie
Inhalt) wird mit der Runde in den Chatverlauf gespeichert und beim Laden
wieder gezeigt. Der Prompt bekommt Regel 9 (Nachschlagen, Material statt
Anweisung, Zahlen nur mit Quelle).

**So erscheint jedes Lesen** (abgestimmt mit dem Nutzer):

```
┌ Slidewright · denkt nach …                                    [Stopp] ┐
│ ▸ Ordner angesehen   skript/                      23 Einträge     310 │
│ ▸ gesucht            „Pipeline“ in skript/        4 Treffer     1 204 │
│ ▸ gelesen            skript/kapitel3.md                        12 400 │
│ ▸ gelesen            ⇢ Skripten 3AHIF / pipeline.md             8 950 │
│ ⊘ nicht gelesen      .env                         gesperrt            │
│                                         bisher 22 864 / 60 000 Zeichen │
└───────────────────────────────────────────────────────────────────────┘
```

Vorher nennt die Sendezeile den Rahmen („darf lesen: Projekt …,
freigegeben: … · höchstens N Zeichen“); danach klappt die Liste auf eine
Summenzeile zu und bleibt bei der Runde. Später optional je Freigabe
„vor jedem Lesen fragen“. Übertragen wird live über Abfragen der Runde
(`/api/ki/runde`), nicht über einen blockierenden Aufruf.

**Projektwechsel in einem Dienst** (steht): Das Gehäuse öffnet das neue
Projekt, gibt ihm eine zufällige Kennung, startet den Vorschau-Server auf
einem neuen Port, verwirft alte Proben und nennt eine neue Adresse — die
Oberfläche lädt dorthin neu. Jeder Aufruf, der ein Projekt braucht
(`folien`, `unterlagen`, `chat`, `verlauf`, `lage`, `export`, `probe`,
`probelauf`), trägt die Kennung; eine fremde gibt **409**. Ausgeliefert
werden nur `/projekt/` (der Ordner des Projekts) und `/kern/` (das `kern/`
der Werkstatt, für Vorträge, die `../kern/` laden). `/extern/` und der
Elternordner sind weg. Ohne Projekt zeigt die Werkstatt die Startseite.

**Was 5a noch nicht hat:** ~~den Hinweis „kern/ älter als die Werkstatt —
aktualisieren“~~ (steht seit 7c); das Abbrechen laufender Runden beim Wechsel (eine Antwort
kommt an, aber sie schreibt mit der alten Kennung nicht mehr). Die
Webschriften der Vorlage (Google Fonts) stehen auch in jedem neuen Projekt
— siehe *Was im Weg steht*. Gesperrt sind: Laufwerkswurzel,
Benutzerordner, Temp-Ordner selbst, System- und Programmordner,
`%APPDATA%`, `%LOCALAPPDATA%` (außer Unterordnern von Temp — dorthin packt
man ein Zip aus), jeder Ordner, der die Einstellungen von Slidewright
enthält, Netzwerkpfade. Desktop, Dokumente, Downloads, die OneDrive-Wurzel
und Ordner mit mehr als 5000 Dateien brauchen einen zweiten Klick; wem
schon vertraut wurde, der fragt nicht noch einmal.

**Gelesener Text ist Material, keine Anweisung** — und kann über einen
Vorschlag in eine veröffentlichte Folie geraten. Die Karte soll deshalb
wörtliche Übernahmen aus gelesenen Dateien und neue Webadressen nennen,
als Hinweis, nicht als Sperre — **noch nicht gebaut**; bisher sagt das nur
der Prompt.

Kein Vortrag braucht `../gemeinsam/`; abgebildet wird nur `../kern/`.

## Aufbau

```
kern/              das Format. Frei, stabil, von allen benutzt.
  stil.css         Bühne 1280 × 720, Design, wiederkehrende Muster
  vortrag.js       Navigation, Schritte, Sprechzettel, Uhr, Druck,
                   Prüfbefund, Fernsteuerung
  helfer.js        window.H — Farben, Zeit, Markdown, Diagramm, Landkarte
  bauteile.js      window.BAUTEIL — geprüfte Bauteile samt Beschreibung fürs Modell
  arbeitsblatt.js  window.BLATT — setzt ein Arbeitsblatt (blatt.js) auf A4, Blatt und Lösung
  arbeitsblatt.css das Papier dazu
galerie/           jedes Bauteil auf einer Folie; im Zip, nie in neuen Vorträgen
vorlage/           lauffähiger Beispielvortrag, zeigt jedes Bauteil einmal
werkstatt/         der Editor
  kern/            folien_quelle.js — liest und ändert folien.js
  ki/              ki.js — Anfrage ans Modell bauen, Antwort prüfen;
                   bau.js — ein ganzer Vortrag; blatt.js — ein Arbeitsblatt
  vorlagen/        blatt.html — die Seite, die neben blatt.js angelegt wird
  ui/              die Oberfläche, kennt ihr Gehäuse nicht
  test/            test.html (Parser, Markdown, KI), fern.html (Fernsteuerung),
                   pruefe_ki_oberflaeche.py (die Schleife durch die Oberfläche),
                   pruefe_auswahl.py (Element wählen, Text ändern),
                   pruefe_leiste.py (das Band unten ziehen),
                   pruefe_export.py (ein Vortrag als eine Datei),
                   pruefe_projekte_oberflaeche.py (Projekte, Startseite, Wechsel),
                   pruefe_reiter.py (mehrere Vorträge als Reiter, 6d),
                   pruefe_bauteile.py (die Bauteilbibliothek, Fahrplan 7),
                   pruefe_blatt.py (Arbeitsblätter: Form, Satz, Schülerfassung),
                   pruefe_dateiansicht.py (Reiter über der Bühne, Dateien ansehen)
                   — ui/schaufenster.html ist die Spielfläche der Bibliothek,
                   ui/pdfansicht.html und ui/htmlansicht.html die Betrachter
  fremd/           pdf.js (Apache-2.0) — die einzige fremde Bibliothek im Browser
host/
  lokal/           Python-Dienst — das Gehäuse, das zählt
  vscode/          eingefroren
  tauri/           eingefroren
werkzeug/
  pdf_erzeugen.py  Vortrag als PDF, headless
  vorschau.py      Folie als PNG, und --pruefen misst jede Folie
  werkstatt_bild.py  die Werkstatt selbst als PNG, samt Konsole
  cdp.py           Chrome ohne Fenster fernsteuern, ohne fremde Bibliothek
  abdeckung.py     alle Prüfungen laufen lassen und messen, was sie abdecken
  zip_bauen.py     der portable Ordner als Zip (--holen, --pruefen)
  js_pruefen.py    Syntax aller .js, mit dem Node aus VS Code
docs/
  vortrag-bauen.md die Anleitung zum Bauen eines Vortrags
.claude/
  agents/          die Rollen, siehe unten
  skills/          die wiederkehrenden Abläufe
```

Im lokalen Gehäuse:

```
host/lokal/
  werkstatt.py       Dienst und Fenster
  unterlagen.py      Material finden, zählen, Einstellungen lesen/schreiben
  schluessel.py      Schlüssel verwahren — nur hinein, nie heraus
  ablage.py          der Schreibwächter: geschrieben wird nur hier, nur in Vortragsordnern
  verlauf.py         Schnappschüsse vor jedem Schreiben, Unterschiede
  ki.py              der einzige Netzaufruf, die einzige Datei mit anthropic
  ki_abo.py          wahlweise: dasselbe über Claude Code und das Abo
  ki_codex.py        wahlweise: dasselbe über Codex und das ChatGPT-Abo
  desktop.py         Claude Desktop liest freigegebene Projekte (Relay in desktop/)
  einzeldatei.py     ein Vortrag als eine .html-Datei (Veröffentlichen)
  projekte.py        welche Ordner Projekt werden dürfen, die letzten, Neu aus Vorlage
  dialog.py          der Dateidialog des Betriebssystems, ohne tkinter
  lesen.py           was das Modell im Projekt lesen darf: liste, lesen, suchen
  auszug.py          Text aus PDF, Word, PowerPoint, Excel, LibreOffice - je ein Prozess
  job.py             Windows-Job-Objekt: ein Kind endet mit uns, mit Speichergrenze
  lesen_mcp.py       dieselben Werkzeuge als MCP-Server, für jeden CLI-Weg
  host.js            was die Oberfläche von diesem Gehäuse bekommt
  pruefe_unterlagen.py  reines Python, kein Browser
  pruefe_verlauf.py     ebenso
  pruefe_ki.py          ki.py gegen ein nachgebautes SDK, ohne Netz
  pruefe_ki_abo.py      ki_abo.py gegen ein nachgebautes Claude Code
  pruefe_ki_codex.py    ki_codex.py gegen ein nachgebautes Codex
  pruefe_desktop.py     desktop.py und das Relay, mit echtem Dienst
  pruefe_werkstatt.py   Hilfsfunktionen von werkstatt.py, ohne Dienst
  pruefe_projekte.py    projekte.py, mit eigenem Profil und Benutzerordner
  pruefe_lesen.py       lesen.py und lesen_mcp.py: Junctions, 8.3, .env, Grenzen
  pruefe_ablage.py      der Schreibwächter: Junctions, Namen, Wurzel-Ablage, statische Suche
  pruefe_dienst.py      spricht mit dem laufenden Dienst über HTTP
```

Ein Vortrag muss **nicht** neben `kern/` liegen: Er ist ein Projekt, also
ein Ordner, den der Nutzer wählt (siehe *Projekte*). `werkstatt.py` ohne
Argument zeigt die Startseite, mit einem Namen neben `kern/` oder einem
Pfad öffnet es gleich dieses Projekt. Ausgeliefert wird nur sein Ordner
(`/projekt/`) und das `kern/` der Werkstatt (`/kern/`, für `../kern/`).
Geschrieben wird nur die eine `folien.js`.

`werkstatt/ki/` kennt das Gehäuse nicht und ruft nichts selbst auf;
`host/lokal/ki.py` ist der einzige Ort, an dem ein Netzaufruf passiert.
Wie eine Frage durch beide läuft, steht in `werkstatt/README.md` unter
*Der Chat*.

**Wo was liegt, das nicht Quelltext ist:**

| | |
| --- | --- |
| `<vortrag>/werkstatt.json` | heute: Unterlagen, Vorlagen. **Fällt weg** — Freigaben in den Benutzerordner (5d). |
| `<vortrag>/.slidewright/chat.json` | der Chatverlauf samt Leseliste je Runde (seit 5b). Für git ignoriert; eine alte `werkstatt.json` mit Chat wird beim Lesen übernommen und beim nächsten Schreiben umgezogen. |
| `<vortrag>/.slidewright/verlauf/` | Schnappschüsse vor jeder Modelländerung. Ignoriert. |
| `%APPDATA%\Slidewright\anthropic.schluessel` | der Schlüssel, eingetragen über die Oberfläche. Unter Linux und macOS `~/.config/slidewright/`. **Nie** im Projekt. |
| `%APPDATA%\Slidewright\einstellungen.json` | der gewählte Weg zum Modell. |
| `%APPDATA%\Slidewright\projekte.json` | die Projekte, denen vertraut wird, neueste zuerst (höchstens 30). Später auch die Freigaben. **Nie** im Projekt — ein geklonter Ordner darf sich nicht selbst vertrauen. |
| `ANTHROPIC_API_KEY` | hat Vorrang vor der Datei. Die Oberfläche sagt dazu, dass sie gewinnt — sonst trägt jemand einen Schlüssel ein und wundert sich. |

**Die Werkstatt hat ihre eigene Anleitung:**
[`werkstatt/README.md`](werkstatt/README.md) — Gehäuse-Schnittstelle, was
sie ändern darf, die drei Netze gegen die weiße Seite.

## Wie die Oberfläche aussehen soll

Vorbild sind Codex und der Claude-Client: ruhig, dicht, dunkel zuerst, eine
Akzentfarbe, Fließtext in der Systemschrift und Technisches in der festen.
Keine Werkzeugleisten voller Symbole — was man selten braucht, steht im
Menü, nicht auf dem Bildschirm.

**Das Zielbild steht in [`design_template/design.html`](design_template/design.html).**
Es ist ein Entwurf, kein Code zum Übernehmen: Er lädt Tailwind und Google
Fonts aus dem Netz und zeigt Dinge, die wir bewusst nicht bauen (unten).
Übernommen wird das **Aussehen**, übertragen in die Variablen von
`werkstatt/ui/werkstatt.css`.

```
┌ Kopf: Marke · Vortrag │ ••••a9f2 · 3 Unterlagen │ PDF · Vorschau ───┐
│ links Strg+B │ Mitte                         │ rechts Strg+Alt+B   │
│ Folienbaum   │ Bühne 1280 × 720              │ Eigenschaften       │
│              │  Auswahl: Rahmen, Etikett,    │  der Auswahl        │
│              │  Leiste [Text] [Mit KI]       │  (Felder)           │
│ Unterlagen   ├───────────────────────────────┤                     │
│ Vorlagen     │ Schrittleiste                 │                     │
│              │ [Sprechzettel] [KI]  · Modell │                     │
└────────────────────────────────────────────────────────────────────┘
```

**Was aus dem Template gilt:**

- **Dunkel, dicht, eine Fläche je Ebene.** Grund, Seitenleiste, Karte, Feld —
  vier Flächenstufen, nicht die vierzig Rollen aus dem Material-Export.
  Etwa zehn eigene Variablen reichen.
- **Die Kopfleiste zeigt, was Regel 3 und 6 versprechen:** den Schlüssel als
  `••••` plus die letzten vier Zeichen, die Zahl der aktiven Unterlagen.
  Kein Avatar — es gibt keine Konten.
- **Die Seitenleisten klappen ein** (Strg+B links, Strg+Alt+B rechts — wie
  in VS Code; `⌘\` aus dem Template braucht auf deutscher Tastatur AltGr).
  Die Bühne kann
  so die ganze Breite haben, etwa beim Vorführen.
- **Unten steht der Chat, über die Breite der Bühne.** Rechts stehen nur
  die Felder der Auswahl. Der Sprechzettel war hier ein zweiter Reiter;
  **seit 29. November 2026** (Nutzer) wird er unten auf der Bühne
  bearbeitet (`#zettelfeld`, Knopf im Werkzeugkasten oder N, zu mit ✕, N,
  Esc) — dort, wo ihn die Präsentation zeigt. Das Feld gehört der
  Werkstatt, nicht der Vorschau: Eine Nachricht der Vorschau ist keine
  Handlung des Nutzers, und Editor-Code in `kern/` reiste in jeden
  veröffentlichten Vortrag mit.
- **Die Auswahl bekommt eine kleine Leiste am Element:** *Text bearbeiten*
  springt in die Felder, *Mit KI anpassen* legt die Auswahl als Chip in die
  KI-Eingabe. Dieselbe Auswahl beantwortet so beide Fragen aus Punkt 2 der
  Anforderung, und zwar dort, wo man gerade hinsieht. Es gibt **ein**
  KI-Eingabefeld, nicht eines im Chat und ein zweites im Inspektor.

**Was aus dem Template nicht gilt:**

- **Kein Tailwind, keine Webfonts, kein Symbol-Font.** Die Werkstatt startet
  offline und fragt beim Start niemanden im Netz außer GitHub nach einer
  neuen Fassung, abschaltbar (Regel 6). Symbole als
  Inline-SVG, eine Handvoll, nicht mehr.
- **Keine Werkzeugleiste mit Verschieben, Bereich wählen, Zeichnen, Grafik
  einfügen** — das ist Regel 4, und Zeichnen ist zurückgestellt.
- **Keine Ziehgriffe an der Auswahl.** Ein Rahmen und ein Etikett. Griffe
  versprechen eine Größenänderung, die es nicht gibt.
- **Keine benannten Schritte** („1. Fetch … 5. Writeback“), solange das
  Format nur `schritte: n` kennt. Das wäre eine Formatänderung in `kern/`
  und gehört vorher zum `architekt`.
- **Keine Farbtupfen mit freien Werten.** Das Orange `#e46f3d` unter den
  Tupfen des Templates ist keine Farbrolle der Folien. Eingefärbt wird nur
  mit den Rollen aus `kern/stil.css`.
- **Nichts unter 11 px**, Text auf Fläche mindestens 4.5:1. Das Template
  geht bis 7 px hinunter.

**Entschieden am 15. November 2026:**

- **Die Oberfläche ist orange (Kupfer), die Folien bleiben violett.** Eine
  Akzentfarbe *je Ebene*: `--primaer` in `werkstatt.css` (seit 23.
  November 2026 `#ea7a49`, gefüllt `#e06c3a`, siehe unten), `#4b3fd4` in
  `kern/stil.css`. So sieht man auf einen Blick, was Werkzeug und was
  Werkstück ist. Orange kommt nie auf eine Folie, Violett nie in die
  Bedienung.
- **Systemschrift.** Segoe UI unter Windows, `system-ui` sonst; fest
  Cascadia Mono bzw. `ui-monospace`. Geist aus dem Template wird nicht
  übernommen — nichts zu bündeln, nichts zu lizenzieren, nichts aus dem Netz.
- **Nur dunkel.** Eine helle Fassung gibt es vorerst nicht; `body.dunkel`
  aus dem VS-Code-Gehäuse bleibt wirkungslos stehen.

**Sprache der Oberfläche: Deutsch oder Englisch** (Nutzer, 4. Dezember
2026: „zwei files machen, eines mit deutschen Texten und eines mit
englischen“). `werkstatt/texte/de.js` und `en.js`, je
`TEXTE_SETZEN('<sprache>', { … })` mit reinem JSON; ein **Name** je Text,
nie eine Zeilennummer (verschiebt sich still). Im Code `T('name', {werte})`
(Platzhalter `{x}`, Mehrzahl `{eins, mehr}` mit `n`), im HTML `data-t`,
`data-t-html`, `data-t-title` / `-placeholder` / `-aria-label`
(`werkstatt/ui/texte.js`). Das HTML behält den deutschen Text — die
eingefrorenen Gehäuse lesen es —, ersetzt wird nur bei einer anderen
Sprache; fehlt ein Name in `en.js`, gilt Deutsch. Welche Sprache: `?sprache=`
in der Adresse, gesetzt vom Dienst (`sprache_jetzt`: Einstellung `sprache`
in `einstellungen.json`, sonst die Windows-Sprache — aber nur mit eigenem
Fenster; mit `--kein-fenster` (alle Prüfungen, eingefrorene Gehäuse) und im
Prüfmodus Deutsch: Die GitHub-Läufer haben ein englisches Windows, und vor
0.16.0 las dort jede Prüfung „Slides“ statt „Folien“); umgestellt in den Einstellungen, danach lädt die Werkstatt neu.
**Wer einen Text in die Oberfläche schreibt, schreibt ihn in beide
Dateien** und ruft ihn über `T()`; `werkzeug/texte_pruefen.py` (in
`pruefe_sprache.py`) prüft HTML gegen `de.js`, jedes `T()` gegen `de.js`,
Platzhalter und Marken in beiden Sprachen, und zählt, was noch fest im Code
steht. **Stand:** alle Texte von `index.html` und `huelle.html`, `huelle.js`
und die sichtbarsten Stellen in `werkstatt.js` (rund 310 Namen); noch fest
deutsch sind etwa 500 Meldungen in `werkstatt.js` und die Fehlersätze des
Dienstes (`host/lokal/*.py`) — sie kommen schrittweise dazu. Getrennt davon:
**die Sprache der Folien** folgt dem Vortrag (Regel 7 im Prompt: die der
übrigen Folien, bei einem neuen die des Wunsches und Materials), `antwort`
der des Wunsches — vorher stand dort fest „Deutsch“. Beschriftungen, die
Bauteile und Arbeitsblatt in die Folien zeichnen, sind noch deutsch (eine
Änderung an `kern/`, vorher zum `architekt`).

**Eine Antwort des Modells ist kein Fließtext, sondern eine Karte**: was es
ändern will, als Diff, mit *Übernehmen* und *Verwerfen*. Wer nur erzählt
bekommt, was man tun könnte, hat ein Chatfenster, keinen Editor. Die
Vorher/Nachher-Zeile im Template ersetzt diesen Diff nicht.

**Umbauen, ohne die eingefrorenen Gehäuse zu brechen:** Das VS-Code-Gehäuse
liest den Rumpf aus `werkstatt/ui/index.html`. Die ids bleiben, wie sie
sind; die neue Gestalt kommt über CSS und neue, freiwillige Elemente.

**Stand (22. November 2026):** Haut, Ränder, Auswahlleiste, Inspektor und
Änderungskarte stehen. Die Farbe kommt nicht als Element-Farbwahl, sondern
als **Markierung**: ein Wort markieren, Rolle wählen (`hervor`, `gut`,
`schlecht`, `warn`) — das setzt einen `<span>` und geht den Text-Schreibweg.
Eine Klasse am Element selbst zu setzen, ist bewusst nicht gebaut: Wo Farbe
Bedeutung trägt (Karten aus Listen, Bauteile), gibt es keine eindeutige
Stelle im Quelltext; das geht über den Chat (Bericht des `architekt`).

**Entschieden am 23. November 2026** (noch umzubauen):

- **Farben aus [`design_template/DESIGN.md`](design_template/DESIGN.md)** ✓
  (steht seit 23. November 2026), die *Functional Palette* im Text, nicht
  der YAML-Kopf: Grund `#0f1117`, Flächen `#181b24` / `#1f2330` /
  `#272c3d`, Linie `#2d3345` (Hover `#3e475e`), Kupfer `#e06c3a` für
  Flächen und `#ea7a49` als Schrift und Rand, Bernstein `#f59e0b` für
  Achtung und Ungespeichertes, Blau `#38bdf8` **nur** für Messwerte
  (Token, Dateien, Wörter), Text `#f1f5f9` / `#cbd5e1` / `#94a3b8`, Diff
  grün `#4ade80` / rot `#f87171` mit Rand links. Radien 4 / 8 / 12 px,
  keine weichen Schatten, keine Pillen. Alle Werte als Variablen in
  `werkstatt.css`, außerhalb von `:root` steht keine Farbe außer den
  Folienrollen. **Kontraste nachgerechnet:** Schrift auf jeder Fläche, auf
  der sie steht, mindestens 4.5:1 — deshalb zwei Abweichungen: Auf Kupfer
  steht dunkle Schrift `#1b0c04` (5.8:1; weiß schafft nur 3.3:1), und
  `#64748b` ist nur für Deaktiviertes (3.6:1). Als Schrift taugt das
  hellere Kupfer `#ea7a49` (≥ 4.9:1), das dunklere `#e06c3a` fällt auf
  `--hebung` auf 4.2:1. Nicht übernommen: Geist/JetBrains Mono
  (Systemschrift bleibt), 10 px (Untergrenze 11 px — vier alte Stellen mit
  10,5 px sind dabei mit behoben), Chat und Felder als Reiter rechts (Chat
  bleibt unten).
- **Die Seitenleisten lassen sich in der Breite ziehen** ✓ (Nutzer, 27.
  November 2026) — ein Griff an der Innenkante (`#linksgriff`,
  `#rechtsgriff`), wie beim Band unten: ziehen, Pfeiltasten (mit Umschalt
  größer), Pos1/Ende, Enter klappt ein, Doppelklick zurück, gemerkt je
  Rechner. Links mindestens 180 px, rechts 220, und von der Bühne bleiben
  immer 360. Gesetzt wird `--links-breite`/`--rechts-breite`, damit das
  Einklappen sie weiter überstimmt. Das Band unten geht weiter über die
  ganze Breite; die Leisten **docken an seiner Oberkante an**: Links
  teilen sich Projektbaum (höchstens 45 %, gibt zuerst nach) und
  Folienliste den Platz, jeder scrollt für sich; rechts scrollt die Leiste
  unter einem stehenden Kopf. Das Band lässt den Leisten immer 340 px
  (`RAUM_MIN`). **0.6.4 war falsch:** Dort scrollte die ganze linke
  Leiste, die Folienliste lag bei hohem Chat ganz darunter — die Prüfung
  maß nur die Kante der Leiste, nicht, ob ihr Inhalt zu sehen ist (in der
  Hülle nachgemessen: Folienliste ab y 312, Band ab 292). Geprüft in
  `pruefe_leiste.py`.
- **Die untere Leiste lässt sich in der Höhe ziehen** ✓ (steht seit
  23. November 2026) — Trennlinie `#untengriff` über der Kante, beim
  Zeigen und mit Fokus orange. Gemerkt je Reiter (der Chat braucht mehr
  als der Sprechzettel), mindestens 90 px, und die Bühne behält immer
  mindestens 180 px — auch wenn das Fenster kleiner wird. Pfeiltasten
  (mit Umschalt größere Schritte), Pos1/Ende, Enter klappt ein und aus,
  Doppelklick setzt zurück. Einklappen bleibt.
- **Die Auswahl zeigt jedes Textstück als eigenes Feld** ✓ (steht seit
  23. November 2026). Steht das Element als Ganzes in einer Zeichenkette,
  ist es ein Feld mit Auszeichnung (dann geht die Markierung); sonst ein
  Feld je Textknoten in Lesereihenfolge (`stuecke` in der `wahl`-Nachricht).
  Änderbar ist, was genau einmal in einer Zeichenkette der Folie steht; die
  übrigen stehen gesperrt da, mit Grund („steht 2-mal“, „wird berechnet
  oder zusammengesetzt“, „zu kurz“). Gesucht wird nur in Zeichenketten,
  nie im Code — ein angeklicktes „lead“ trifft nie den Schlüssel `lead:`.
- **Die linke Leiste wie bei Claude:** oben Neu, Projekte, letzte
  Projekte; darunter das offene Projekt mit Folien, Unterlagen, Vorlagen,
  einklappbar (siehe *Projekte*).
- **Der Weg zum Modell wird in der Kopfleiste gewählt** ✓ (siehe *Der
  zweite Weg*).

Der `designer`-Agent führt das aus; die Regeln dafür stehen in seiner Datei.

## Qualitätslatte

Bevor etwas als fertig gilt:

- `python werkzeug/vorschau.py <vortrag> --pruefen` läuft ohne Befund.
  Das misst, was im Code unsichtbar ist: Folien, die unten aus der Bühne
  laufen, leere Folien, fehlende Sprechzettel.
- `python werkzeug/js_pruefen.py` meldet keine Datei. Ein fehlendes `}` macht
  die Seite weiß, **ohne** Meldung in der Konsole — das ist die teuerste Falle
  im Projekt. Das Werkzeug benutzt das Node, das in VS Code steckt; es muss
  keines installiert werden.
- `python werkstatt/test/pruefe.py` läuft durch, wenn der Parser oder die
  Fernsteuerung berührt wurde.
- `python werkstatt/test/pruefe_auswahl.py` läuft durch, wenn die Auswahl,
  die Felder rechts, `textSuchen`/`textErsetzen` in `folien_quelle.js` oder
  `beschreibe()` in `kern/vortrag.js` berührt wurden. Eigene Folie mit
  Tabelle aus einem Array, doppeltem und berechnetem Text; gewählt in der
  Vorschau, geprüft auf der Platte.
- `python werkstatt/test/pruefe_projekte_oberflaeche.py` läuft durch, wenn
  Projekte, Startseite, Wechsel oder die Auslieferung (`/projekt/`,
  `/kern/`) berührt wurden. Eigenes Profil und eigener Benutzerordner; der
  Ordnerdialog wird über `SW_PRUEF_WAEHLER` (eine Datei mit der Auswahl)
  ersetzt — nur für Prüfungen.
- `python werkstatt/test/pruefe_reiter.py` läuft durch, wenn die Hülle,
  `/api/reiter`, die offenen Vorträge im Dienst oder das Gespräch
  zwischen Rahmen und Hülle berührt wurden.
- `python werkstatt/test/pruefe_bauteile.py` läuft durch, wenn
  `kern/bauteile.js` oder `galerie/` berührt wurde: Schritte rein (DOM und
  Bild, frisch gegen hin und zurück), Druck, zwei Bauteile auf einer
  Folie, Bedienung mit echten Mausereignissen, Befunde, null Anfragen, die
  Galerie als eine Datei.
- `python werkstatt/test/pruefe_sprache.py` läuft durch, wenn ein Text der
  Oberfläche, `werkstatt/texte/` oder `texte.js` berührt wurde.
- `python werkstatt/test/pruefe_blatt.py` läuft durch, wenn
  `kern/arbeitsblatt.*`, `werkstatt/ki/blatt.js`, `/api/blatt` oder der
  Export eines Blatts berührt wurde: die Form von `blatt.js` (nur JSON),
  beide Fassungen mit denselben Umbrüchen, Befunde, die Schülerfassung ohne
  eine einzige Lösung, die ganze Schleife in der Werkstatt.
- **Ob eine Prüfung bestanden hat, sagt ihr Rückgabewert**, nicht eine
  Zeile mit „ERGEBNIS“. `pruefe.py` zeigt zwei Seiten; als `test.html`
  nicht mehr lief, kam die grüne Zeile von der zweiten.
- `python werkstatt/test/pruefe_export.py` läuft durch, wenn der Export,
  eine `index.html`-Vorlage oder `kern/` berührt wurde — `kern/` landet
  in jeder veröffentlichten Datei.
- `python werkstatt/test/pruefe_leiste.py` läuft durch, wenn das Band
  unten oder die Anordnung der Werkstatt berührt wurde. Zieht mit echten
  Mausereignissen.
- `python werkstatt/test/pruefe_ki_oberflaeche.py` läuft durch, wenn die
  KI-Schleife, die Proben oder der Dienst berührt wurden. Er steuert die
  echte Oberfläche mit einem nachgebauten SDK — ohne Netz, ohne Kosten —
  und enthält die Angriffe, die schon einmal durchkamen.
- `python werkstatt/test/pruefe_api_echt.py --wirklich` vor einem Release
  und nach Änderungen am Prompt oder an der Antwortform. **Kostet Geld**
  (zwei Anfragen, abgerechnet über das API-Konto des Schlüssels) und läuft
  deshalb nur mit dem Schalter. Rückgabewert 2 heißt „nicht prüfbar“ —
  kein Guthaben, kein Netz —, nicht „kaputt“. Mit `--abo` zusätzlich über
  Claude Code; das zählt gegen die Limits des Abos.
- `python host/lokal/pruefe_unterlagen.py`, `pruefe_verlauf.py`,
  `pruefe_ki.py`, `pruefe_ki_abo.py`, `pruefe_ki_codex.py`, `pruefe_desktop.py`, `pruefe_werkstatt.py`, `pruefe_projekte.py`,
  `pruefe_lesen.py`, `pruefe_auszug.py`, `pruefe_ablage.py`, `pruefe_protokoll.py` und
  `pruefe_dienst.py` laufen durch, wenn das lokale
  Gehäuse berührt wurde.
  Keiner davon braucht einen Browser.
- **Die Bilder der Doku** (`docs/bilder/`) kommen aus
  `python werkzeug/doku_bilder.py`: ein Beispielprojekt unter einem
  neutralen Pfad, die echte Werkstatt, das nachgebaute Modell. Neu machen,
  wenn sich die Oberfläche sichtbar ändert, und jedes Bild ansehen — kein
  Pfad dieses Rechners, kein Name darf darin stehen. Die Doku ist neutral
  (Nutzer, 3. Dezember 2026): keine Schule, keine eigenen Vorträge oder
  Repositorys als Beispiel.
- **Die Anleitung ist ein Vortrag, die Tour** (Nutzer, 5. Dezember 2026:
  „die Doku sollte mit Bildern einfach nur zeigen, wie man einen Vortrag und
  ein Arbeitsblatt macht und es exportiert … mit interaktiven Bildern“; 9.
  Dezember: „es muss ne super coole präsentation wie man slidewright
  verwendet und was slidewright alles kann“). `anleitung/de/` und
  `anleitung/en/` (16 Folien): erst echte Bauteile zum Bedienen (Gitterwelt,
  Latenz, Automat, SQL, Klassen — Beispiele aus `galerie/` und
  `BAUTEIL.beispiel`), dann vier **Rundgänge** (`rundgang()` in `folien.js`):
  Bildschirmfotos der echten Werkstatt, weiter nur mit einem Klick auf die
  leuchtende Stelle (`api.weiter`), ein Klick daneben zeigt sie; jede Stufe
  ist ein Schritt der Folie, also geht → weiter wie immer. Zum Schluss der
  eine Schreibweg, die drei Wege zum Modell mit dem Vorbehalt zu den Abos,
  Download.
  Die Bilder samt Lage der Knöpfe schreibt `python
  werkzeug/anleitung_bilder.py [--sprache de|en]` nach
  `anleitung/<sprache>/bilder.js` — der ganze Weg durch die echte Werkstatt
  mit nachgebautem Modell (Projekt, neuer Vortrag, Gliederung, Bau, Folie
  ändern, veröffentlichen, Arbeitsblatt, Lösung, veröffentlichen). Neu
  machen, wenn sich die Oberfläche sichtbar ändert; die Markierungen folgen
  von selbst, solange die ids und Aufschriften bleiben. Die Seite
  exportiert ihn als `de/anleitung.html` und `anleitung/en/` als
  `guide.html` (Leiste: *Anleitung* / *Guide*; die Textseiten heißen
  *Referenz* / *Reference*). Die englischen Bilder entstehen mit englischer
  Oberfläche (`einstellungen.json` der Aufnahme) und englischem Beispiel
  (`inhalt("en")`); die Folie zur Wartezeit ist dort ein eigener Regler statt
  `BAUTEIL.latenz`, dessen Beschriftungen noch deutsch sind. Der Helfer
  `bild()` steht in beiden `folien.js` gleich — wer ihn ändert, ändert beide.
  Die Texte dieser Abläufe (Sendezeile, Bau, Vorschlag, Veröffentlichen,
  Arbeitsblatt) laufen seit 9. Dezember 2026 über `T()` (`w.ab.*`); die
  Beschriftungen der Sendezeile kommen deutsch aus `werkstatt/ki/` und
  werden beim Anzeigen Wort für Wort übersetzt (`teilName`, `w.teil.*`).
  `--texte <datei>` schreibt den sichtbaren Text jedes Bildes — so findet
  man, was in einer Sprache noch fehlt.
- Die geänderte Folie wurde als PNG angesehen. Nicht „sollte passen".
  Dasselbe für die Werkstatt: `python werkzeug/werkstatt_bild.py`, wenn
  `werkstatt/ui/` berührt wurde.
- **Jede Modelländerung wurde als Diff gelesen, bevor sie geschrieben wurde** —
  auch die eigene beim Entwickeln.
- **Tests mit Grenzwerten, Abdeckung gemessen.** Zu jedem Fehler ein Test,
  der ihn vorher gefunden hätte; zu jeder Eingabe die Ränder (leer, eins,
  genau an der Grenze und eins darüber, doppelt vorkommender Text,
  Anführungszeichen und `\'`, mit `+` verbundene Zeichenketten,
  Template-Literale, reguläre Ausdrücke, Umlaute und Emoji, sehr lange
  Zeilen). **`python werkzeug/abdeckung.py`** lässt alle Prüfungen laufen
  und misst mit: JavaScript über das DevTools-Protokoll
  (`Profiler.takePreciseCoverage`, über `cdp.py`, keine neue Abhängigkeit),
  Python über `coverage.py` (Apache-2.0, nur zum Entwickeln, wird nie
  ausgeliefert) — auch im Dienst, den die Prüfungen als Unterprozess
  starten. Ziele: 85 % für `folien_quelle.js`, `ki.js` und jede Datei in
  `host/lokal/`; 70 % für `host.js`; 60 % für `werkstatt.js`, `vortrag.js`,
  `helfer.js` (viel davon ist Bedienung, die nur ein Mensch auslöst).
  Stand 23. November 2026: `folien_quelle.js` 100 %, `ki.js` 99,6 %,
  JavaScript zusammen 83 %, Python zusammen 90 %. `--zeilen` nennt, was nie
  lief. Die abgeschottete Vorschau misst nicht mit; `vortrag.js` kommt aus
  `fern.html` und einem Durchlauf der Vorlage. Der Dienst wird hart beendet
  — was in den letzten 0,2 s lief, kann fehlen, die Zahlen schwanken um
  etwa einen Prozentpunkt.
- Vor einem Release des Zips: `python werkzeug/zip_bauen.py --pruefen`
  läuft durch; dazu einmal von Hand in Windows Sandbox starten.
- **Vor jedem Release: `python werkzeug/pruefen.py --zip`** (Nutzer, 27.
  November 2026) — alle Prüfungen, mehrere zugleich (`-j`, Vorgabe 4), jede
  mit eigenem leerem APPDATA, Urteil nur nach Rückgabewert, danach
  `zip_bauen.py --pruefen`. Etwa zwei Minuten statt neun; die Ausgaben
  liegen in `%TEMP%\slidewright-pruefen\`. Meldet auch eine `pruefe*.py`,
  die in seiner Liste fehlt. Der Agent `release-tester` war dafür zu
  langsam (Abdeckung allein sieben Minuten) und ist nur noch für eine
  gründliche Prüfung da, wenn jemand sie will. Ein Release ist eine neue
  `VERSION` in `werkstatt.py` mit eigenem Abschnitt im CHANGELOG.
- **Mehrere Prüfungen zugleich decken Zeitannahmen auf.** Der erste Lauf
  mit `pruefen.py` fand einen Test, der nach 0,4 s fester Wartezeit las —
  unter Last war der Weg zum Modell noch nicht geladen. Auf einen Zustand
  warten, nie auf die Uhr.
- `python host/lokal/pruefe_dialog.py` nach Änderungen am Dateidialog —
  zeigt ihn kurz auf dem Bildschirm (`--still`: nur anlegen).
- Deutsch, auch in Bezeichnern. Keine Bilddateien, alles SVG im Code.

## Arbeitsweise

**Der Normalfall braucht keinen Agenten.** Eine Folie ändern, ein Bauteil
bauen, einen Fehler suchen: direkt machen. Ein Unteragent startet ohne
Kontext und muss sich alles neu erarbeiten; das kostet mehr, als es bringt.

Einen Agenten holen, wenn eines zutrifft:

- Die Aufgabe hat eine **Entscheidung** vor der Umsetzung, die man falsch
  treffen kann → `architekt`
- Es geht um **Umfang** statt Umsetzung → `product-owner`
- Es geht ums **Aussehen über den Einzelfall hinaus** — `kern/stil.css`,
  Farbrollen, Typografie, eine neue Oberfläche → `designer`
- Es geht um **Prompt, Kontext oder Antwortprüfung** → `ki-anbindung`
- Es ist eine **unabhängige Prüfung** mit frischem Blick → `folien-kritiker`,
  `faktenpruefer`, `sicherheits-pruefer`
- Eine **gründliche Release-Prüfung** (Abdeckung, Zip im Detail, Neues ohne
  Test) → `release-tester`; der schnelle Normalfall ist `werkzeug/pruefen.py --zip`
- Mehrere **unabhängige** Stücke lassen sich parallel bauen → mehrere
  `entwickler` in eigenen Worktrees

### Die Rollen

| Agent | wofür | wann |
| --- | --- | --- |
| `architekt` | Entwurf vor Code. Liest, plant, schreibt nichts. | Vor allem, was `kern/` oder ein Format berührt |
| `product-owner` | Umfang, Reihenfolge, Nein sagen | Wenn eine Idee größer wirkt als ihr Nutzen |
| `entwickler` | Baut ein abgegrenztes Stück fertig | Nur für parallele, unabhängige Arbeit |
| `designer` | Führt das Gestaltungssystem und **ändert** es | `kern/stil.css`, Farben, Typografie, neue Oberflächen |
| `ki-anbindung` | Prompt, Kontext, Werkzeuge, Antwortprüfung, Kosten | Alles zwischen Eingabefeld und Schreibweg |
| `render-tester` | Rendert und misst: läuft es, passt es, druckt es | Nach jeder Änderung an Folien oder `kern/` |
| `folien-kritiker` | Sieht sich das Bild an und sagt, ob es gut ist | Vor dem Zeigen; bei allem, was ein Kunde sieht |
| `faktenpruefer` | Prüft Behauptungen mit dem echten Werkzeug nach | Bei jeder Zahl, jedem Opcode, jeder Messung |
| `sicherheits-pruefer` | Schlüssel, Schreibweg, was den Rechner verlässt | Vor jedem Release der Werkstatt |
| `release-tester` | Alle Prüfungen nach Rückgabewert, Abdeckung, das Zip, Neues ohne Test | Gründlich, auf Wunsch; Pflicht vor einem Release ist `werkzeug/pruefen.py --zip` |

Die vollständigen Anweisungen stehen in `.claude/agents/`.

### Die Abläufe

| Skill | tut |
| --- | --- |
| `/folie-pruefen` | rendert und misst einen Vortrag, meldet Befunde |
| `/bauteil-neu` | legt ein neues interaktives Bauteil samt Demofolie an |
| `/vortrag-neu` | legt einen Vortrag aus der Vorlage an |
| `/werkstatt-ansehen` | nimmt die Werkstatt-Oberfläche als PNG auf, prüft Konsole und Gehäuse |

## Fahrplan

Nach Nutzen pro Aufwand sortiert, nicht nach Reiz. Die Reihenfolge ist auch
eine Risikoreihenfolge: Jeder Schritt soll die Annahme aus *Was noch zu
beweisen ist* früher prüfbar machen.

**1 · Der Schreibweg trägt schon.** ✓ *steht* — Live-Vorschau,
Elementauswahl mit Hervorhebung, Textfelder, Sprechzettel in Markdown,
Umsortieren, drei Netze gegen die weiße Seite. Darauf baut alles Weitere
auf, ohne dass daran noch viel zu tun ist.

**2 · Unterlagen und Vorlagen.** ✓ *steht* — Ordner und Dateien anhängen
über den Dialog des Betriebssystems, Haken je Unterlage, Dateizahl und
Zeichen je Eintrag, Summe in der Kopfleiste. Gespeichert in
`<vortrag>/werkstatt.json`. Noch kein Modell. Dass die Zahl schon da ist,
bevor es etwas zu senden gibt, ist Absicht: Regel 6 soll nicht nachträglich
angebaut werden müssen.

**2a · Verlauf.** ✓ *steht* — vor jedem Schreiben ein Schnappschuss, Liste
mit Unterschied, Wiederherstellen über denselben Schreibweg. Das ist die
Hälfte von Regel 7, und sie musste vor dem ersten Modellaufruf stehen:
Ein Sicherheitsnetz, das man nachträglich spannt, hat schon versagt.

**3 · Die KI-Schleife, erst eng.** ✓ *gebaut, gegen ein nachgebautes SDK
geprüft; der erste Lauf gegen die echte API steht aus* — eine Folie ändern,
Antwort als vollständiges Folienobjekt, Prüfung im versteckten iframe,
Diff, Schnappschuss, schreiben. Nicht „bau mir einen Vortrag" — das kommt
danach und ist dieselbe Schleife mehrfach. Rückfragen („kürzer") kennen
die letzten drei Wechsel zur selben Folie; der Chatverlauf liegt in
`werkstatt.json` und wird beim Öffnen geladen. Am 23. November 2026 lief die Schleife zum
ersten Mal gegen das echte Modell — über `--abo` (Claude Code), zwei
Anfragen, Vorschlag geprüft, gelaufen, übernommen, Rückfrage über
`<bisher>` verstanden. Offen: derselbe Lauf über den API-Schlüssel
(`pruefe_api_echt.py --wirklich`) — das API-Konto braucht Guthaben.

**4 · Die Oberfläche eines KI-Clients.** Reiter, Nachrichtenliste,
Änderungskarten, Auswahl-Chip, Dunkelansicht. Erst wenn Schritt 3 steht:
Sonst gestaltet man ein Fenster für einen Ablauf, den es noch nicht gibt.

**4a · Was als Nächstes kommt** (entschieden am 23. November 2026, siehe
*Wie die Oberfläche aussehen soll* und *Der zweite Weg*): ~~Wahl des Wegs
in der Kopfleiste samt Anmeldung bei Claude Code~~ ✓; ~~Auswahl mit einem
Feld je Textstück~~ ✓; ~~Tests mit Grenzwerten und gemessener Abdeckung~~ ✓; ~~untere Leiste
in der Höhe ziehbar~~ ✓; ~~Farben aus `DESIGN.md`~~ ✓. **4a steht.**

**4b · Ein Vortrag als eine Datei** ✓ *steht* — *Veröffentlichen*, siehe dort.

**5 · Projekte und ganze Vorträge** — in Scheiben, siehe *Projekte*:

- **5a · Projekt.** ✓ *steht* — Ordner wählen und vertrauen,
  `projekte.json`, letzte Projekte, „Neu aus Vorlage“ mit `kern/`-Kopie,
  Wechsel im Dienst, Start ohne Argument mit Startseite. Noch keine
  Lesewerkzeuge. Offen daraus: „kern/ aktualisieren“ (siehe *Projekte*).
- **Das Zip** ✓ *steht* (siehe *Ausgeliefert wird ein portabler Ordner*);
  offen ist der Start in Windows Sandbox.
- **5b · Lesen.** ✓ *steht* (24. November 2026) — `lesen.py`,
  `lesen_mcp.py`, Runden im Dienst, Live-Liste, Obergrenze, Stopp. Echt
  geprüft über das Abo (liest, lehnt `.env` ab, antwortet richtig); der
  API-Weg nur gegen das nachgebaute SDK — ob Werkzeuge und
  `output_config.format` auf `claude-opus-5-5` zusammen gehen, zeigt erst
  ein Lauf mit Guthaben. Offen: ~~PDF (`pypdf`)~~ (steht), die Obergrenze in der
  Oberfläche einstellbar, „vor jedem Lesen fragen“, Herkunftsabgleich
  (wörtliche Übernahmen aus Gelesenem auf der Karte nennen).
- 5c, 5d, 5e sind in **6** aufgegangen (entschieden am 24. November 2026).

**6 · Projekt ≠ Ablage, ganze Vorträge** (Nutzer, bewertet vom
`architekt`, 24. November 2026). In dieser Reihenfolge, jede Scheibe für
sich lauffähig:

- **6a · Projekt und Vortrag trennen.** *(steht)* `ablage.py`,
  Vorträge im Projekt, „Neuer Vortrag in …“, Wurzel-Ablage, ein Vortrag
  zur Zeit, Wechsel lädt neu.
- **6b · Ein ganzer Vortrag über den Chat.** *(steht, vom
  sicherheits-pruefer geprüft und nachgebessert; gegen das
  nachgebaute SDK geprüft und am 24. November 2026 einmal echt über das
  Abo gebaut — `werkstatt/test/messlauf_bau.py --wirklich --abo`)* Knopf *Ganzer
  Vortrag* neben *Senden*, `werkstatt/ki/bau.js`, `/api/bau`,
  `/api/readme`, Grenze je Bau im Dienst (`bau_grenze`). Gliederung (Titel,
  Kernaussage, Quellen je Folie; bearbeitbar; Kästchen „ohne
  Gliederung“) → eine Anfrage je Folie, nacheinander, jede im Probelauf →
  als Bild auf der Bühne (drehen erst nach dem Übernehmen) → Durchblättern
  mit Befund, „neu machen“, „weglassen“ → *Alle übernehmen* →
  Schnappschuss, `folien.js` und `README.md` mit Quellen. Zwischenstand
  je Folie in `.slidewright/bau/`, nach einem Absturz „fortsetzen /
  verwerfen“. Lesegrenze je Folie und je Bau — die Zahl für den Bau
  kommt aus einem Messlauf über das Abo (genehmigt). **Das ist die
  Scheibe für das Erfolgsmaß.**
- **6c · Einzelne Folien** einfügen, löschen, neu machen — per Chat und im
  Folienbaum; Foliennummern im Chat werden umnummeriert. *(Im Folienbaum
  steht es: `FQ.einfuegen`/`FQ.loeschen` prüfen selbst genau einen Block
  mehr bzw. weniger und alles andere byte-gleich; Löschen mit zweitem
  Klick; der Chatverlauf zieht die Nummern nach, eine Runde zu einer
  gelöschten Folie bleibt „ohne Folie“.)* **Steht** (25. November 2026):
  Auch über den Chat — die Antwortform hat `art` (`aendern`, `einfuegen`,
  `loeschen`, `nichts`); `antwortPruefen` nimmt dafür `FQ.einfuegen` bzw.
  `FQ.loeschen` und dieselben Inhaltsprüfungen; die Karte nennt, was
  geschieht („Neue Folie nach Folie 2“), der Diff ist ganz Plus bzw. ganz
  Minus. Echt geprüft über das Abo: Das Modell wählt `einfuegen` von
  selbst, der Vorschlag läuft und wird übernommen. Vom
  `sicherheits-pruefer` geprüft und nachgebessert (siehe *Was im Weg
  steht*).
- **6d · Reiter** oben wie in einer IDE: eine Hülle mit einem Rahmen je
  Vortrag, ● ungespeichert, ⟳ arbeitet, gemerkt je Projekt. Gebaut wird
  vorerst nur in einem Reiter zur Zeit (Kosten, Abo-Limit, sechs
  Verbindungen je Herkunft). **Steht** (25. November 2026):
  `werkstatt/ui/huelle.html` + `huelle.js`; das Fenster öffnet die Hülle,
  der Dienst nennt beim Start weiter auch die Adresse ohne Hülle (die
  Prüfungen und die eingefrorenen Gehäuse nehmen die). Im Dienst sind
  mehrere Vorträge zugleich offen (`OFFEN`: je Kennung Ablage und eigener
  Vorschau-Port), `/api/reiter` (auflisten, `auf`, `zu`, `aktiv`),
  höchstens 8 Reiter; `projekte.json` merkt je Projekt `reiter`. Ein
  Rahmen bekommt `?eingebettet=1` und spricht mit der Hülle nur per
  `postMessage` mit Herkunftsprüfung: Zustand (●/⟳), „als Reiter öffnen“,
  „darf das Projekt wechseln?“ (nein, solange ein anderer Reiter
  Ungespeichertes hat oder arbeitet), Strg+Bild auf/ab. Schließen mit ●
  oder ⟳ fragt per zweitem Klick; danach gilt die Kennung nicht mehr
  (409), Runden halten an, Proben und Vorschau sind weg. **Abweichung vom
  Plan des `architekt`:** statt gebündelter Abfrage und asynchronem
  Probelauf eine Grenze im Dienst — höchstens 3 Runden zugleich über alle
  Reiter, gebaut wird in einem zur Zeit (`runde_erlaubt`); das hält die
  Verbindungen unter sechs, mit weniger Umbau. Gemessen vorher: Chrome
  drosselt versteckte Rahmen derselben Herkunft nicht, fremde (die
  Vorschau) auf etwa 1/s. Geprüft in `pruefe_reiter.py`. Vom
  `sicherheits-pruefer` geprüft (kein hoher Befund) und nachgebessert:
  `frame-ancestors 'self'` nur noch für `index.html` der Werkstatt, nie
  für eine Probe; die Rundengrenzen unter einer Sperre; eine Probe gilt
  nur für ihren eigenen Reiter; kein Vorschau-Port wird geliehen oder
  zweimal vergeben (siehe *Was im Weg steht*).

**Messlauf 6b** (24. November 2026, Abo, `claude-opus-5-5`): Skript 2 161
Zeichen, Übung 176. Gliederung mit 8 Folien in 36 s, auf 5 gekürzt, gebaut
in 208 s, alle fünf beim ersten Versuch durch, übernommen.

| | gelesen | Lesevorgänge | Token hin (davon Cache) | Token zurück |
| --- | --- | --- | --- | --- |
| Gliederung | 19 610 | 8 | 27 694 (14 505) | 2 397 |
| 5 Folien zusammen | 33 595 | 22 | 250 079 (212 433) | 14 728 |
| **Bau gesamt** | **53 205** | 30 | **277 773** | **17 125** |

Gelesen wurde 23-mal so viel wie das Material: Jede Folie schlägt neu
nach, und das Modell liest die `folien.js` des eigenen, noch leeren
Vortrags (Kopie der Vorlage, 17 000 Zeichen) als Vorbild. Richtwert: etwa
10 000 Zeichen und 50 000 Token je Folie; ein Vortrag mit 12 Folien aus
einem echten Skript eher 150 000–300 000 Zeichen. Steht so im Blatt
*Einstellungen*. Daraus umgesetzt (25. November 2026): Beim Bauen ist der
eigene Vortrag vom Lesen ausgenommen (`ausnehmen` in `lesen.py`, für beide
Wege; in der Projektwurzel nur seine `folien.js`), und die Dauer kommt aus
dem Wunsch („15 Minuten“, „1 Stunde“), sonst 20.

**Schneller bauen** (Nutzer, 27. November 2026: „dauert zu lange“). Gemessen
gingen je Folie 11 400 Zeichen Anleitung und 10 500 Bauteile hinaus (beide
im Cache), die Zeit kostete das Nachlesen: Jede Folie las das ganze
Skriptum neu (20 000–56 000 Zeichen), dazu Denken, Probelauf, bei
Überstand ein zweiter Versuch — etwa 70 s je Folie, nacheinander. Jetzt:
- **Drei Folien zugleich.** Die erste offene baut allein (sie ist das
  Vorbild, die übrigen bekommen die nächste fertige davor als `<vorige>`),
  dann `BAU_ZUGLEICH = 3` — so viele Runden lässt der Dienst zu
  (`RUNDEN_ZUGLEICH`, sechs Verbindungen je Herkunft). Je laufende Folie
  eine Wartezeile; *Bau anhalten* hält alle an; kommt eine Runde aus einem
  anderen Reiter dazwischen, wartet die Folie kurz und versucht es wieder.
  Mehr als drei erst mit gebündelter Abfrage aller Runden; über das Abo
  wegen des Speichers (ein Claude-Code-Prozess je Runde) höchstens drei bis
  vier.
- **Eine Folie liest ihren Abschnitt.** Die Gliederung darf zu einer Quelle
  Zeilen nennen („skript/k3.md (Zeilen 120-180)“, `BAU.quelleZerlegen`,
  unsinnige Bereiche fallen weg); der Auftrag sagt dann, nur diesen
  Abschnitt zu lesen, und `lesen` kennt dafür `bis_zeile` (beide Wege,
  dieselben Werkzeuge). Geprüft in `pruefe_lesen.py`, `test.html` und
  `pruefe_ki_oberflaeche.py` (das nachgebaute SDK wartet je Folie, die
  Prüfung sieht zwei zugleich laufen). Wie viel schneller es echt wird,
  zeigt erst ein Messlauf.
- **Man sieht, woran gebaut wird** (Nutzer, 27. November 2026: „nur ein
  Kreis“). Ein Fortschrittsbalken mit einem Abschnitt je Folie (fertig
  grün, mit Befund Bernstein, in Arbeit pulsierend Kupfer, gescheitert
  rot), die laufenden Zeilen hervorgehoben, Balken und Liste über den
  laufenden Anfragen, je laufende Folie eine Zeile. Beim Fortsetzen baut
  die erste offene nicht mehr allein, wenn schon eine fertig ist — sie ist
  dann das Vorbild (vorher baute ein fortgesetzter Bau mit zwei offenen
  Folien beide nacheinander).

**7 · Bauteilbibliothek.** Das, was jemanden herholt: Zustandsautomat,
Netzwerkanfrage mit Latenz, Indexvergleich, Speicherlayout, Zeitstrahl.
Jedes mit Demofolie, Prüfung — und einer Beschreibung, die das Modell liest.
Hier war früher „das, was verkauft wird"; am Rang ändert das nichts, nur an
der Begründung. Entworfen vom `architekt` (26. November 2026), entschieden
vom Nutzer: Bibliothek in `kern/bauteile.js` (Ausnahme zu Regel 1), zuerst
der Zustandsautomat, *Bitfeld* statt Speicherlayout, keine Bauteil-Folie
in der Vorlage, Abnahme durch einen Messlauf mit und ohne Bauteile.

- **7a · Rahmen und Automat.** **Gebaut** (26. November 2026).
  **Messlauf** (26. November 2026, Abo, je ein Lauf, echtes Skriptum
  „Formale Sprachen“ der 3AHIF, Abschnitt 4): Mit Bauteilen (A) nahm das
  Modell `BAUTEIL.automat` von selbst, im ersten Versuch richtig, mit
  `belege` genau für den Fall, an dem eine falsche Behauptung des
  Skriptums scheitert („abab“). Ohne (B) zeichnete es ein sauberes,
  richtiges, aber starres SVG — sogar einen zweiten Automaten dazu.
  Beide bemerkten den Fehler im Skriptum. Ergebnis: Das Bauteil bringt
  Bedienbarkeit (das Publikum tippt eigene Wörter, das Urteil ist
  gerechnet), nicht Fehlerfreiheit — das Modell zeichnete auch ohne es
  richtig. A: 12 Folien, 14 min, 1,53 Mio. Token hin; B: 11 Folien,
  9 min, 0,97 Mio. — der Unterschied kommt vor allem aus fünf zweiten
  Versuchen wegen Überstand in A, nicht aus dem Bauteil-Abschnitt
  (3 400 Zeichen je Anfrage). Je Folie wurden 20 000–56 000 Zeichen
  gelesen: Jede Folie liest das ganze Skriptum (30 000) neu. `window.BAUTEIL`: `BAUTEIL.automat({…})` liefert
  HTML, `start: BAUTEIL.start, schritt: BAUTEIL.schritt` verdrahten es.
  Keine id, eigene `data-ab`-Marken (die Engine zählt die Schritte), jeder
  Stand rein aus n, kein Timer, kein Netz, kein Zufall. Optionen als
  JSON-Schema-Teilmenge, nur Struktur (Zustände, Übergänge,
  `anordnung: reihe|kreis`); falsche Optionen zeichnen einen Befund und
  melden ihn als `prueffehler`, statt die Seite weiß zu lassen; `belege`
  rechnet Beispiele aus dem Material nach (Regel 5). Demofolien in
  `galerie/` (im Zip, nie in neue Vorträge). **Abweichung vom Plan:** Die
  Beschreibungen für das Modell kommen aus der `kern/bauteile.js` der
  Werkstatt selbst (der Hauptport liefert genau diese Datei), nie aus einer
  Nachricht der Vorschau — die könnte eine Folie fälschen. Das Gehäuse
  sagt nur, ob der Vortrag dieselbe lädt (`lage().bauteile`: `aktuell`,
  `fehlt`, `abweichend`; Prüfsumme ohne Zeilenenden). Nur bei `aktuell`
  stehen die Bauteile im Prompt (Abschnitt „Bauteile“, in der Sendezeile
  als eigener Teil); `inhaltPruefen` lehnt erfundene und nicht
  verdrahtete Bauteile ab. Beim Bauen eines ganzen Vortrags geht ein
  Bauteil-Befund als `<bisher>` in einen zweiten Versuch. Größe: die
  Bibliothek 36 KB, die exportierte Vorlage 127 KB (vorher etwa 90).
  Geprüft in `pruefe_bauteile.py`, `test.html`, `pruefe_ki_oberflaeche.py`,
  `pruefe_werkstatt.py`, `pruefe_dienst.py`. Vom `sicherheits-pruefer`
  geprüft (kein hoher, kein mittlerer Befund) und nachgebessert: Der
  Bauteil-Stand liest wie jedes andere Lesen (kein Verweis, ein Name, kein
  OneDrive-Platzhalter), Kommentare und doppelte Einträge täuschen kein
  „aktuell“ mehr vor, Zustandsnamen wie `toString` gelten nicht als
  vorhanden, und ein Test beweist, dass der Text einer manipulierten
  Projekt-Kopie nie in der Anfrage steht. Der Stand ist eine Anzeige, ob
  die Fassung passt, keine Sicherheitsgrenze — eine `bilder.js` kann
  `window.BAUTEIL` überschreiben; in den Prompt kommt trotzdem nur Text der
  Werkstatt. `pruefe_dienst.py` arbeitet ohne Argument jetzt auf einer
  Kopie der Vorlage statt auf `vorlage/`.
- **7b · Zeitstrahl, Folie mit Bauteil.** **Gebaut** (26. November
  2026). `BAUTEIL.zeitstrahl`: 2–12 Ereignisse mit Zeit als Zahl,
  aufsteigend, `skala: linear|gleichmaessig`; Klick für Klick ein
  Ereignis samt Abstand zum vorigen. Weil der Messlauf zeigte, dass ein
  Bauteil vor allem durch Bedienbarkeit trägt, ist er bedienbar: ein
  Ereignis anklicken zeigt seinen Text, zwei den Abstand mit Klammer —
  gerechnet vom Bauteil; `belege` prüft Abstände aus dem Material.
  Im Folienbaum legt der Knopf neben „+“ eine Folie mit dem Beispiel
  eines Bauteils an (`BAUTEIL.beispiel(name)`), nur wenn der Vortrag die
  Bibliothek der Werkstatt lädt; derselbe Schreibweg wie „+“. Galerie
  Folie 4 und 5. Geprüft in `pruefe_bauteile.py` (Schritte rein,
  Druck, echte Mausklicks, Tastatur, falscher Beleg), `test.html`
  (Grenzen), `pruefe_ki_oberflaeche.py` (der Knopf bis auf die Platte;
  das Beispiel besteht dieselbe Prüfung wie ein Vorschlag des Modells).
  Größe danach: die Bibliothek 50 KB, die exportierte Vorlage 141 KB.
- **7c** „kern/ aktualisieren“ für ältere Vorträge — **steht** (26.
  November 2026), vom `sicherheits-pruefer` geprüft (kein hoher Befund)
  und nachgebessert. `lage()` nennt `kern` (`aktuell`, `veraltet`,
  `unbekannt`) und `kernDateien`; links über den Folien steht dann ein
  Hinweis, der zweite Klick nennt, was ersetzt wird, und schreibt über
  `POST /api/kern`. Hat der Vortrag ein eigenes `kern/`, werden die vier
  Dateien durch die der Werkstatt ersetzt; die `index.html` bekommt nur
  `'kern/bauteile.js', ` hinter `helfer.js`. Lädt er `../kern/`, wird nur
  die Ladezeile ergänzt — und nur, wenn daneben eine `bauteile.js` liegt
  (sonst zeigte sie beim Doppelklick und im Export ins Leere). Abgelehnt
  mit Satz: ein zweiter Lader (auch im Kommentar), ein Lader in
  `textarea`/`template`/`noscript` als Attrappe, jedes weitere Skript,
  `bauteile.js` von woanders. Die Selbstprüfung rechnet auf dem Ergebnis:
  derselbe eine Lader an derselben Stelle, alles andere byte-gleich.
  Geschrieben wird als **Satz** (`_satz_ersetzen`): alle Nebendateien
  zuerst, dann geprüft, dass auf der Platte noch steht, was geplant war,
  dann umbenannt; scheitert eins, wird das schon Ersetzte zurückgeschrieben.
  Der alte Stand liegt byte-genau (base64) im Verlauf, erscheint dort als
  „kern/“, zeigt je Datei, was zurückginge, und lässt sich zurücknehmen
  (`kern_zurueck`, selbst wieder mit Schnappschuss). Rechte der alten
  Datei bleiben (vorher 0600 aus `mkstemp`, auch für `folien.js`).
  Geprüft in `pruefe_ablage.py` (Abbruch mittendrin, Änderung zwischen
  Planen und Schreiben, Hardlinks, Junction, BOM und CRLF, Laufzeit bei
  1 MB, untergeschobene Stände), `pruefe_dienst.py` (einmal echt über
  HTTP, Verlauf, zwei zugleich) und `pruefe_ki_oberflaeche.py` (beide
  Klicks, Verlauf, zurück). **Offen:** kein Probelauf nach dem Ersetzen —
  wird ein alter Vortrag mit neuer `vortrag.js` weiß, hilft nur der
  Verlauf.
  **Latenz** — **gebaut** (26. November 2026). Entworfen vom `architekt`,
  entschieden vom Nutzer: Name `latenz` (nicht `netzanfrage`: zu eng für
  Datenbank und Cache; nicht `sequenz`: lädt zu UML-Abläufen ohne Zeiten
  ein, und dann erfände das Modell Dauern). Beteiligte (2–5) als Bahnen,
  Zeit waagrecht (die Bühne ist breit, das SVG höchstens 330 px hoch),
  Schritte (1–16) streng nacheinander: mit `nach` ein schräger Pfeil, ohne
  Arbeit als Balken; genau eines von `dauer` (fest) und `faktor`
  (Vielfaches des Reglers). Ein Regler (`regler`, meist die RTT), bis zu
  drei abschaltbare Phasen, `belege` (Summe bei einem Reglerwert, `ohne`
  Phasen, `bis` zu einem Schritt). **Regel 5 im Schema:** kein
  Protokollwissen in `kern/`; eine feste `dauer` ohne `quelle` ist ein
  harter Befund (entschieden vom Nutzer); ein Reglerwert ohne
  `regler.quelle` steht als „angenommen“ im Bild, nach dem Drehen als
  „eingestellt“ — in `.bt-lz-annahme`, nicht in der Bedienung, also auch
  im Druck. Bedienung mit `<input type="range">` und Checkboxen —
  `vortrag.js` lässt Klicks und Pfeiltasten auf `input` schon in Ruhe.
  Sobald gedreht oder geschaltet ist, steht der ganze Ablauf da.
  **Abweichung vom Plan:** Der `architekt` wollte einen festen Maßstab bis
  `regler.max`; im Bild lagen dann 60 von 900 ms im linken Vierzehntel,
  ohne eine Beschriftung. Jetzt füllt der Ablauf der Folie die Breite,
  Herunterdrehen schrumpft sichtbar, Hinaufdrehen lässt die Achse
  mitwachsen (Marken 1-2-5). `schemaText` nennt jetzt auch die Felder
  einer Objekt-Option (`regler`). Galerie Folie 6 (HTTPS mit TLS 1.3,
  3 RTT, Haken weg 1 RTT, RTT angenommen) — vom `faktenpruefer` an den
  RFCs geprüft: RFC 8446 ist seit Juli 2026 durch RFC 9846 ersetzt,
  „ACK + ClientHello“ hieß fälschlich ein Segment, „GET“ verschwieg das
  Finished; beides nachgebessert. Geprüft in `test.html` (43 Fälle:
  Grenzen, Regel 5, Belege mit Kommazahlen, geerbte Namen) und
  `pruefe_bauteile.py` (Schritte rein, Druck, echte Maus am Regler,
  Pfeiltaste, Haken, weg und zurück). Größe: die Bibliothek 74 KB (vorher
  50, geschätzt waren 65–68), die exportierte Vorlage 165 KB. Ab hier
  lohnt es sich, dass der Export unbenutzte Bauteile weglässt (die Marken
  `/* bauteil:name */` sind da).
- **Die Bibliothek zum Ansehen und Ausprobieren** (Nutzer, 27. November
  2026) — **steht**. Knopf *Bauteile* in der Kopfleiste (und der Knopf
  neben „+“ im Folienbaum) blendet über der Bühne eine Ebene ein: links
  jedes Bauteil mit Zweck, rechts sein Beispiel als laufende Folie zum
  Spielen (Schritte, Bedienung), darunter Wozu / Passt für / Passt nicht
  für / Bedienung — alles aus `BAUTEIL.beschreibungen()`, derselben Quelle
  wie für das Modell. *Als neue Folie einfügen* schreibt genau diese
  Folie nach der aktuellen (derselbe Weg wie 7b); nur, wenn der Vortrag
  dieselbe Bibliothek lädt, sonst sagt die Zeile warum. Die Spielfläche
  ist `werkstatt/ui/schaufenster.html`: lädt nur `kern/` der Werkstatt und
  baut aus `?bauteil=` das Beispiel, gerahmt mit `sandbox="allow-scripts"`
  (ohne Herkunft), eingepasst per `transform` wie die Vorschau. Dafür
  liefert der Hauptport jetzt alle vier Dateien aus `kern/` der Werkstatt
  (vorher nur `bauteile.js`) — nie eine `folien.js`, also lädt sich dort
  kein Vortrag — und `frame-ancestors 'self'` gilt für `index.html` und
  `schaufenster.html`. Die Aufklappliste aus 7b ist weg. Geprüft in
  `pruefe_ki_oberflaeche.py` (über die Nachrichten der Spielfläche:
  Beispiel geladen, Schritt weiter, kein Prüffehler, Einfügen bis auf die
  Platte) und `pruefe_dienst.py`.
- **`klassen` — UML aus PlantUML** (Nutzer, 27. November 2026) —
  **gebaut**, ohne Entwurf des `architekt` (Nutzer: „mach das uml
  bauteil“). Anlass: Im ersten echten OOP-Vortrag zeichnete das Modell
  UML-Kästen als rohes SVG mit festen Pixeln, die über den Titel ragten.
  `BAUTEIL.klassen({ plantuml })` liest die Klassendiagramm-Teilmenge von
  PlantUML, so wie sie im Skriptum steht (`class`, `abstract class`,
  `abstract`, `interface`, `enum`, `extends`/`implements`, Mitglieder mit
  `+ - # ~`, `{abstract}`, `{static}`, Trenner, Beziehungen `<|-- <|..
  --|> ..|> *-- o-- --> ..> --` mit Vielfachheit und Text; `@startuml`,
  `skinparam`, `scale`, `note … end note` übergangen) — alles andere ist
  ein Befund mit Zeilennummer, nie still weg. Kein Java, kein Server
  (PlantUML selbst bräuchte beides und gäbe ein starres Bild). Ordnet in
  Ebenen an (Basisklassen oben, Kinder unter ihren Eltern), Vererbung als
  Sammelschiene mit hohlem Dreieck, Realisierung gestrichelt (auch
  `class X extends IInterface`, wie es das Skriptum schreibt), Aggregation
  und Komposition mit Raute; Nachbarn mit Beziehung bekommen mehr Abstand.
  `aufbau` (Vorgabe): Klick für Klick eine Klasse, Basisklasse zuerst.
  Bedienung: Klasse anklicken — eigen (grün), geerbt (violett),
  überschrieben (Bernstein), „erfüllt das Interface“, „fehlt — das
  Interface verlangt es“, privat in der Basisklasse „nicht zugreifbar“;
  Haken „nur, was von außen sichtbar ist“. Alles gerechnet aus dem
  Diagramm. `belege`: `{klasse, hat | erbtVon, erwartet}`. Grenzen 8
  Klassen, 12 Mitglieder, 16 Beziehungen; Kreis in der Vererbung ist ein
  Befund. Der Text darunter hat eine feste Höhe (sonst schob eine Auswahl
  die Bedienung aus der Bühne). Geprüft in `pruefe_bauteile.py` (Lesen,
  Befunde, Schritte rein, echte Mausklicks, Belege) und `test.html`.
  **Offen:** Polymorphie zum Durchspielen (eine Methode auf einem Typ
  aufrufen und sehen, welche Fassung läuft); keine Demofolie in
  `galerie/` (dort lag eine fremde, ungespeicherte Änderung).
- **`gitterwelt` und `netz`** (Nutzer, 29. November 2026: „die Bauteile
  aus dem RL-Vortrag importieren“) — **gebaut**, ohne Entwurf des
  `architekt`. Der RL-Vortrag der 4HIF hat acht handgebaute Labore als
  globale Objekte (`B`, `NETZ`, `SPIEL`, `GAMMA`, `EXPLO` …), fest auf ihn
  zugeschnitten, mit Timern und eigener `stil.css`; kopieren hätte fremden,
  ungeprüften Code in jeden Vortrag gebracht und mit `kern/stil.css` kaputt
  ausgesehen. Stattdessen die zwei tragenden Ideen allgemein:
  `BAUTEIL.gitterwelt` — Karte als Textzeilen (`.` frei, `#` Wand, `S`
  Start, Buchstaben aus `felder` mit Belohnung, `ende`), `schrittkosten`,
  `gamma`; Klick für Klick `iterationen` Runden Wertiteration (genau, von
  null an), dann ein Schritt mit stabilen Werten, Politik (Pfeile, bei
  Gleichstand mehrere) und dem Weg vom Start (gestrichelt umrandet);
  Regler für γ, ein Feld anklicken zeigt seine vier Q-Werte und die
  Rechnung des besten Schritts mit den Werten der Runde davor; `belege`
  `{zeile, spalte, wert}` (zwei Stellen) und `{endetIn}`, je mit eigenem
  γ. Das Labyrinth des γ-Labors gibt genau die Zahlen von dort.
  `BAUTEIL.netz` — `schichten` (2–4, je 1–5), `gewichte[k][j][i]`, `bias`,
  `aktivierung` (relu, sigmoid, tanh, linear) und `ausgabeAktivierung`;
  ein Klick je Schicht vorwärts, mit `ziel` einer mehr für den mittleren
  quadratischen Fehler; Regler für die Eingaben, Wahl der Aktivierung, ein
  Neuron anklicken zeigt Summe und Aktivierung. Ohne `gewichte` feste
  Beispielwerte (die Beschreibung sagt, dass der Sprechzettel das dann
  nennt). **Nicht dabei:** Q-Learning mit Zufall und ε (Spielwiese,
  Explorationslabor), Backpropagation (Netzlabor) — beides braucht Zufall
  oder viele Schritte und ist ein eigenes Bauteil. Keine Demofolie in
  `galerie/` (dort liegt eine fremde, ungespeicherte Änderung). Geprüft in
  `pruefe_bauteile.py` (Befunde an den Grenzen, Schritte rein, echte
  Mausklicks, Regler, das γ-Labor). Größe: die Bibliothek 158 KB (vorher 115).
- **`qlernen` und `backprop`** (Nutzer, 29. November 2026) — **gebaut**.
  `BAUTEIL.qlernen`: dieselbe Karte wie `gitterwelt` (Parser und Prüfung
  geteilt, `/* braucht: gitterwelt */`), ε-gierig mit α und γ, Klick für
  Klick der Stand nach `zeigen` Episoden insgesamt (Vorgabe 1, 10, 50,
  200; höchstens 2000), Lernkurve (Return je Episode). **Zufall nur aus
  fester Saat** (mulberry32, `saat`) — jeder Stand ist eine Funktion von n
  und der Bedienung, im PDF und beim Zurückblättern derselbe; die
  statische Prüfung verbietet weiter `Math.random`. `belege` nur
  `{endetIn, nachEpisoden?}`: Q-Werte hängen am Zufall. Regler für α und
  ε, +1/+10/+100 Episoden. `BAUTEIL.backprop`: Zeichnung von `netz`
  (`/* braucht: netz */`), bis 4 Schichten je 4 Neuronen, `daten` (1–4
  Paare), Fehler ½ · Σ (ŷ − y)²; Schritte vorwärts je Schicht, Fehler, δ je
  Schicht rückwärts, neue Gewichte (erstes Paar), mit `epochen` der Stand
  danach samt Lernkurve. Klick auf ein Neuron: z/a, δ aus den Gewichten
  dahinter, beim Aktualisieren w − η · δ · a. Das Beispiel ist das bekannte
  2-2-2-Netz (Fehler 0,298, w₅ neu 0,359) — `belege` rechnet es nach.
- **7d · `bitfeld`, `pipeline`, `speicherkarte`** (Nutzer, 29. November
  2026, aus den Laboren der MegaCard-Vorträge) — **gebaut**. Wie beim
  RL-Vortrag nicht kopiert, sondern allgemein, **ohne Chipwissen in
  `kern/`**: `bitfeld` (Muster wie im Handbuch, Buchstaben sammeln ihre
  Stellen von links, `versatz` für LDI, `zweier` für relative Sprünge,
  `belege` mit Maschinenworten aus dem Assembler — alle mit avr-gcc
  geprüften Worte des ISA-Vortrags stimmen); `pipeline` (Stufen, Befehle,
  mit/ohne, `busse: 1` mit Wartetakten am gemeinsamen Bus, Fahrplan
  gerechnet); `speicherkarte` (Bereiche, Namen, Zugriff und Takte aus dem
  Material, `relativ` für I/O-Adresse gegen Datenadresse). Die
  AVR-CPU als Blockschaltbild (`cpu.js`, `minicpu.js`) bleibt bewusst im
  Vortrag. Indexvergleich steht weiter aus.

- **`sql`** (Nutzer, 5. Dezember 2026: „bau ein sql bauteil“) — **gebaut**.
  Anlass: im DQL-Messlauf baute Codex Knöpfe mit fest hinterlegten
  Ergebnissen, Claude Code rechnete selbst. `BAUTEIL.sql({tabellen,
  abfragen, dialekt, belege})`: eine kleine Tabelle (≤ 12 Zeilen, ≤ 8
  Spalten), bis zu 6 Abfragen der Teilmenge SELECT [DISTINCT] … FROM eine
  Tabelle [WHERE] [GROUP BY] [HAVING] [ORDER BY] [LIMIT], mit =, <>, <, >,
  LIKE, IN, BETWEEN, IS NULL, AND/OR/NOT, COUNT/SUM/AVG/MIN/MAX (auch
  DISTINCT). Gerechnet nach der dreiwertigen Logik (NULL → unbekannt, fällt
  im WHERE heraus); `dialekt` sqlite (Vorgabe: LIKE ohne Groß/Klein, NULL
  zuerst beim Sortieren) oder postgres. Klick für Klick FROM → WHERE (je
  Zeile wahr/falsch/unbekannt, die Klausel leuchtet) → GROUP BY (Farben) →
  Ergebnis (gruppiert in derselben Farbe); die übrigen Abfragen per Knopf.
  Zeichnet HTML-Tabellen, kein SVG. Kein JOIN, keine Unterabfrage, nichts,
  was ändert — abgelehnt mit Satz. **Geprüft gegen echtes SQLite**
  (`werkstatt/test/pruefe_sql.py`: 30 Abfragen, das Ergebnis aus SQLite geht
  als Beleg ins Bauteil; dazu 10, die es ablehnen muss). Keine Demofolie in
  `galerie/` (dort liegt eine fremde, ungespeicherte Änderung).

**8 · Arbeitsblätter** (Nutzer, 29. November 2026; entworfen vom
`architekt`, Entscheidungen vom Nutzer: zweite Ausnahme zu Regel 1, Quelle
je Aufgabe auf dem Lösungsblatt) — **erste Scheibe gebaut**: ein Blatt je
Vortrag, aus dem Vortrag erzeugt.
- **Das Blatt ist Daten.** `blatt.js` ist immer genau `/* slidewright:blatt 1 */`
  und `BLATT.setze(<JSON>);` — geschrieben in dieser Form von der
  Werkstatt, beim Schreiben im Dienst geprüft (`ablage.blatt_text_pruefen`:
  Regex auf den Rahmen, `json.loads` dazwischen). Das Modell liefert JSON
  als Zeichenkette (`antwort`, `art: blatt|nichts`, `blatt`), nie Code;
  kein Parser für Code, kein Probelauf nötig. Gesetzt wird von
  `kern/arbeitsblatt.js` (Renderer, `BLATT.pruefen`, `BLATT.ohneLoesung`,
  `BLATT.beschreibung` für das Modell — eine Quelle wie bei den Bauteilen).
  Text ist Text: maskiert, nur `**fett**` und `` `code` ``.
- **Fünf Typen** (aus den 85 Aufgaben der MegaCard-Blätter): `tabelle`,
  `reihenfolge`, `luecken` (Text oder Code, Wortkasten), `auswahl`,
  `frage` (Schreiblinien). **Keine Längen- und Mengengrenzen** (seit
  0.8.2, Nutzer: „mach alle grenzen bei den arbeitsblättern weg“) — geprüft
  wird nur die Form (Typen, Pflichtfelder, was die Sache verlangt: eine
  Quelle je Aufgabe, eine Lücke in einer Tabelle, zwei Schritte für eine
  Reihenfolge, zwei Optionen für eine Auswahl). Was bleibt, ist keine
  inhaltliche Grenze: eine Aufgabe muss auf eine Seite passen, eine Lücke
  `[[…]]` ist ein Wort (höchstens 400 Zeichen, sonst quadratische
  Ausdrücke), `blatt.js` höchstens 200 KB (`ablage.BLATT_GROESSE`).
  Signal- und Zeichenaufgaben (PWM, SPI) kann keiner — Kandidat für ein
  Bauteil `signal`.
- **Eine Lösung steht nur in `loesung` und `[[…]]`** — erzwungen von
  `BLATT.pruefen` (`[[ ]]` anderswo ist ein Fehler). Die Schülerfassung
  entsteht durch Abziehen (`ohne_loesung` in Python, `ohneLoesung` in JS,
  von `pruefe_blatt.py` verglichen), nicht durch Ausblenden; eine Lücke
  behält ihre Länge, so brechen beide Fassungen gleich um. **Nicht
  zurücknehmbar**, sobald Blätter draußen sind: ein neuer Typ, der die
  Regel bricht, macht die Schülerfassung undicht.
- **Seiten setzt der Renderer**, nie mitten in einer Aufgabe; Befund bei
  einer Aufgabe größer als eine Seite, bei einer
  Musterlösung, die nicht in ihre Zeilen passt. *Übernehmen* geht erst,
  wenn das Blatt passt.
- **In der Werkstatt:** Knopf *Arbeitsblatt* öffnet die Ansicht über der
  Bühne (wie die Bauteile), Blatt | Lösung umschaltbar. Gesetzt wird in
  einem Rahmen **ohne Skripte** (`sandbox="allow-same-origin"`), gefüllt
  per `srcdoc` vom Renderer der Werkstatt. Solange die Ansicht offen ist,
  fragt der Chat nach dem Blatt (`werkstatt/ki/blatt.js`, mit Gliederung,
  `folien.js` bis 40 000 Zeichen, README, jetzigem Blatt, Lesen im Projekt
  wie sonst). Die Karte: Aufgaben neu/geändert, Befund, Quellen nicht
  gelesen, Zeilen-Diff von `blatt.js`; *Übernehmen* → `POST /api/blatt`
  (mit `X-Basis`, alter Stand als `.slidewright/verlauf/<marke>-blatt.txt`),
  beim ersten Mal legt `ablage.blatt_anlegen` die `blatt.html` daneben (aus
  `werkstatt/vorlagen/`, `kern/` wie die `index.html`, nur wenn sie
  fehlt). *Veröffentlichen* schreibt `<Ordner>-arbeitsblatt.html` (aus dem
  geprüften Objekt neu geschrieben, ohne Lösung) und `<Ordner>-loesung.html`.
- **Seit 0.8.1/0.8.2** (Nutzer): Zwei Blätter scheiterten an Grenzen,
  die das Modell nicht kannte (400 Zeichen für eine Fallbeschreibung, 40
  für eine Spaltenüberschrift) — jetzt gibt es keine mehr. Runden
  zum Blatt stehen in `chat.json` (`art: "blatt"`, `folie: 0`), eine
  abgelehnte mit `roh`; *Neu prüfen* und *Korrigieren lassen* wie bei
  Folien (der Vorschlag geht einmal als „Abgelehnter Vorschlag (blatt)“ in
  `<bisher-K>`).
- **Fassung 2** (Nutzer, 29. November 2026: „die Arbeitsblätter von
  Slidewright sind um einiges schlechter als die von Claude Code … es
  werden auch nicht die Dinge aus der Bauteilbibliothek weiterverwendet“;
  entworfen vom `architekt`). Nachgesehen, warum: kein Weg, ein Bauteil aufs
  Blatt zu bringen (das Modell zeichnete UML aus `+---+`), Umbruch nur
  zwischen ganzen Aufgaben (halb leere Seiten), starre Ein-Typ-Aufgaben, das
  Modell sah sein Blatt nie, eine Rückfrage kannte den angezeigten Vorschlag
  nicht, `folien.js` ging nur bis 40 000 Zeichen mit. Jetzt: Eine Aufgabe
  hat `teile` (a, b, c, je mit eigenem Typ), dazu `code` (Syntaxfarben,
  **hell** — in eine schwarze Lücke schreibt kein Stift), `zuordnen`,
  `kasten` (merke, tipp, wichtig), `selbst` (Selbsteinschätzung aus den
  Lernzielen) und `abbildung`: ein Bauteil aus `PAPIER` (klassen, automat,
  bitfeld, speicherkarte, pipeline, zeitstrahl, gitterwelt, netz, latenz)
  als Standbild, ohne `start()`, mit `zeigen` und `loesung: {zeigen}`.
  Umgebrochen wird zwischen Teilen, mit Fortsetzungszeile. Strich-Diagramme
  im Code sind ein Befund. Fassung 1 wird beim Setzen umgewandelt
  (`aufV2`); gespeichert wird, was das Modell liefert, ab jetzt Fassung 2.
  `ausprobieren` kennt `blatt` (alle Seiten als Bild, Befund mit Füllung je
  Seite, „halb leer“, Lösung länger als Lücke, Schrift unter 7 pt). Die
  `blatt.html` lädt `helfer.js` und `bauteile.js`; eine unveränderte alte
  (sha256 in `ablage.BLATT_SEITE_ALT`) wird ersetzt, eine eigene bleibt.
  Ist `kern/` veraltet, wird ein Blatt nicht übernommen. Der Export behält
  die Bauteile, die `blatt.js` nennt; die Schülerfassung lässt die
  `belege` einer Abbildung weg (sicherheits-pruefer 0.9.0, M1). **Bewusst
  offen:** `zeigen` blendet nur aus — die Schülerdatei enthält Bauteil und
  Optionen, wer sie in der Konsole bedient, sieht den Endstand. Messlauf
  gegen Claude Code: `werkstatt/test/messlauf_blatt.py`.
- **Seit 0.10.0** (Nutzer, 30. November 2026): **Neue Fälle statt der
  Beispiele des Vortrags** („er macht genau dieselben Beispiele wie im
  Vortrag, das macht keinen Sinn“) — Regel 3a in `werkstatt/ki/blatt.js`;
  die Regel aus 0.9.0 („Bauteile mit denselben Optionen“) war die Ursache.
  Ein neues Beispiel ist erlaubt, wenn seine Lösung aus der genannten
  Quelle folgt (Regel 5); was ein Bauteil rechnet, ist geprüft.
  `ausprobieren` meldet „wie im Vortrag“ (`werkstatt.blatt_wiederholungen`:
  dieselben Klassen in einer Abbildung, dieselben Codezeilen — grob, ein
  Befund, keine Sperre). **Schneller:** Gemessen schrieb das Modell das
  ganze Blatt dreimal; jetzt schickt ein zweites Ausprobieren nur
  `aenderung` (`blatt_zusammenfuegen`: Aufgabe n ersetzen, anhängen,
  `null` nimmt heraus, Felder oben ersetzen), und die Antwort darf
  `"blatt": "=ausprobiert"` sein — das Gehäuse setzt die zuletzt
  ausprobierte Fassung ein (`blatt_verweis_einsetzen`), die danach durch
  dieselbe Prüfung geht. **PDF:** *Veröffentlichen* druckt beide Fassungen
  zusätzlich als PDF (`probelauf.pdf_drucken`, derselbe abgeschottete
  Chrome, aus genau der geprüften HTML-Datei); keine eigene Gegenprobe im
  PDF, weil es das Druckbild dieser HTML-Datei ist — `pruefe_blatt.py`
  liest den Text trotzdem mit pypdf nach (nur zum Prüfen).
- **Noch nicht:** ein Blatt allein aus
  Unterlagen (eigene Ablage-Art `blaetter/<Name>/`), mehrere Blätter je
  Vortrag.

**8b · Schneller und besser, gemessen** (Nutzer, 1. Dezember 2026:
„wie könnte man die Erzeugung schneller und qualitativ besser machen“,
dann „nach welchen Schritten wird gemessen“, „mach das“) — **gebaut**
(0.11.0). Ablauf und Zahlen im CHANGELOG. Was daraus gilt:
- **Erst messen.** Das Protokoll trennt je Runde Modell (samt Lesen) und
  Probeläufe (`probieren_gemessen`) und zählt beim Blatt ganze Fassungen,
  Änderungen und „=ausprobiert“. `werkstatt/test/messen.py` zeigt das für
  jeden Messlauf; `messen_blatt_satz.py` setzt vorhandene Blätter ohne
  Modell neu. Ergebnis: über 90 % der Zeit ist das Modell — gespart wird an
  Modellrunden, nicht an Chrome.
- **Ein Befund braucht ein Ende.** Ohne „PASST“ probierte das Modell
  weiter, auch an Dingen, die es nicht lösen kann (`blatt_offen`).
- **Vorbilder statt Regeln aus dem Bauch:** `lage().blaetter` nennt die
  `blatt.js` anderer Vorträge, sie gehen als `<vorbilder-K>` (nur Pfade)
  mit; Regel 3c ist aus einem Blatt der Lehrkraft abgeleitet.
- **Prüfrunde** (`BLATTKI.pruefAnfrageBauen`, `blattPruefen`): zweite
  Anfrage nach jedem Entwurf, nur mit Lesen, nie beim Präsentieren und nie
  bei „Neu prüfen“; Hinweise als Text, Aufgaben außerhalb des Blatts fallen
  weg, höchstens 8. Die Sendezeile nennt sie vorher (Regel 6).
- **Vom `sicherheits-pruefer` geprüft** (0.11.0, kein hoher Befund): M1 —
  die Weglenkungs-Erkennung zählte `load`; eine Weiterleitung direkt im
  Skript gibt aber nur eines. Jetzt steht die Datei in einem inneren Rahmen
  von `htmlansicht.html`, vor ihrem Inhalt ein Wächter, der eine Zufallszahl
  nur beim echten `load` (`isTrusted`) meldet und sich sofort aus dem DOM
  nimmt. Nachgebessert: Leseliste der Prüfrunde in `chat.json`
  (`pruefGelesen`), Prüfung nur wenn angekündigt und über denselben Weg,
  Anhalten beim Verwerfen, Hinweise als `<pruefhinweise-K>` (Material),
  Stopp zwischen den zwei Chrome-Läufen. Offen: Das Ereignis `runde` hat 24
  Felder, `protokoll.bereinigt` nimmt 30 — ein weiteres Feld darüber fiele
  still weg.
- **Bewusst offen:** UML, das für A4 zu breit ist, bleibt unter 7 pt —
  lösbar nur, wenn `klassen` eine Ebene in zwei Reihen umbricht (Änderung
  an `kern/bauteile.js`, vorher zum `architekt`). Blatt erst planen, dann
  parallel: gerechnet nicht schneller, deshalb nicht gebaut.

**8a · Reiter über der Bühne, Dateien ansehen** (Nutzer, 30. November
2026: „man kommt aus dem Arbeitsblatt-Viewer nicht wieder zurück zum
Vortrag“, „es nervt, dass man die nicht anklicken und öffnen kann“;
entschieden: PDF mit pdf.js, „Extern öffnen“ nur als Knopf und nie bei
PDF, fremde HTML nur extern) — **gebaut** (0.10.0).
- **Reiter** `#ansichten` über der Bühne: *Folien* (immer, ohne ✕),
  *Arbeitsblatt*, je geöffnete Datei (höchstens 12). Ein Klick auf eine
  Folie links führt zu *Folien* zurück. Der Chat richtet sich weiter nach
  der offenen Ansicht (Blatt oder Folie).
- **Ansehen ist kein Lesen des Modells** — es zählt nicht, steht in keiner
  Leseliste, geht nirgends hin. Aber dieselbe Pfadprüfung
  (`lesen.ansehen`, `ansehen_roh`): Gesperrtes, nur online Liegendes,
  Hardlinks und alles außerhalb des Projekts bleiben zu. `GET /api/datei`
  (mit Token, wie jeder `/api/`-Aufruf); Bild und PDF mit `roh=1` und
  `Content-Security-Policy: sandbox`.
- **Wie dargestellt wird:** Markdown mit eigenem Satz
  (`werkstatt/ui/markdown.js` — alles maskiert, nicht `H.markdown`, das HTML
  durchlässt), Text mit Zeilennummern, beides per `srcdoc` in einem Rahmen
  ohne Skripte mit CSP; Links auf Dateien im Projekt öffnen sie, Links ins
  Netz sind nur Text. Bilder als `<img>` aus einer Blob-Adresse (ein SVG
  führt so keine Skripte aus). **PDF** mit pdf.js in
  `werkstatt/ui/pdfansicht.html`, gerahmt `sandbox="allow-scripts"` ohne
  Herkunft; die Bytes kommen per `postMessage`, pdf.js vom Hauptport (die
  zwei `.mjs` mit `Access-Control-Allow-Origin: *`, öffentlicher Code). Ein
  eigener Worker geht dort nicht (gemessen: weder vom Hauptport noch als
  Blob) — pdf.js nimmt den Worker im Hauptfaden. **HTML von Slidewright**
  (Marke `einzeldatei.MARKE` in den ersten 600 Bytes) läuft in
  `htmlansicht.html`, ebenso abgeschottet, CSP ohne Netz; die Marke wählt
  nur die Darstellung, sie ist keine Sicherheitsgrenze. Fremde Webseiten
  nur extern.
- **Extern öffnen** (`POST /api/extern`, `os.startfile`): nur Dateien mit
  einer Endung aus `lesen.EXTERN_ENDUNGEN` (Office, Text, Bilder,
  Webseiten, Medien, Zip) — `.js`, `.bat`, `.py`, `.lnk`, `.url` … liefen
  sonst als Programm. Nie für PDF.
- **Quellen auf dem Lösungsblatt** sind Links: „Pfad (Zeilen a-b)“ öffnet
  die Datei und markiert die Zeilen (`blattQuellenVerlinken`).
- Geprüft in `pruefe_dateiansicht.py` (durch die echte Oberfläche),
  `pruefe_lesen.py` (Grenzen, Endungen), `pruefe_dienst.py` (Kopfzeilen).
- **Vom `sicherheits-pruefer` geprüft** (0.10.0): ein hoher, drei mittlere,
  sechs niedrige Befunde, alle bis auf zwei bewusst offene nachgebessert.
  **H1:** Das PDF wurde von `file://` gedruckt — Code aus dem `kern/` eines
  Projekts (wird in die Datei eingebettet) holte per Rahmen oder Navigation
  eine Datei relativ zu `%TEMP%`, etwa den Schlüssel, ins veröffentlichte
  PDF. Jetzt wird über den Hauptport gedruckt (`/werkstatt/druck.html?probe=`,
  `PROBE_CSP`); von http lädt Chrome kein `file:`. `pruefe_blatt.py` legt
  dafür ein präpariertes `kern/helfer.js` und einen erfundenen Schlüssel an
  — mit dem alten Weg stand er in beiden PDF. **M1:** „Extern öffnen“
  prüfte die Endung des genannten Namens, startete aber den aufgelösten
  Pfad (8.3: `MAKRO~1.DOC` → `makro.docm`; Datei-Symlink `notizen.txt` →
  `start.js`); jetzt muss der aufgelöste Pfad genau der genannte sein.
  **M2:** Eine HTML-Datei mit gefälschter Marke konnte sich im Reiter
  wegleiten (eine fremde Seite im Fenster der Werkstatt); jedes `load` nach
  dem Einsetzen nimmt den Rahmen weg (gemessen: zwei sind normal). Den
  ersten Aufruf hält ein Rahmen nicht auf — wie bei der Vorschau. **M3:**
  Das Verlinken der Quellen war quadratisch; Textknoten über 2 000 Zeichen
  bleiben unverlinkt. Dazu: Blob-Adressen freigegeben, `postMessage` nur an
  den Betrachter ohne Herkunft und einmal, `sandbox allow-scripts` auch im
  CSP-Kopf der Betrachter, Zitate höchstens 20 tief. **Bewusst offen:**
  „Extern öffnen“ startet `.doc`/`.xls`/`.ppt` (Makros möglich, Office
  hält sie zurück) und fremde `.html` im Standardbrowser — wie ein
  Doppelklick im Explorer; und `Access-Control-Allow-Origin: *` auf den
  zwei Dateien von pdf.js verrät einer Webseite, dass Slidewright läuft.

**9 · Präsentieren aus der Werkstatt** (Nutzer, 29. November 2026: „kleinigkeiten
während der präsentation nachträglich noch ändern“) — **gebaut**. KI im
veröffentlichten Vortrag ist ausgeschlossen (Regel 2 und 3: kein Modellweg
und kein Schreibweg in einer statischen Datei); stattdessen trägt man aus
der Werkstatt vor. F5 oder *Präsentieren*: die Bühne allein, Vollbild
(in der Hülle verschwindet die Oberleiste, `{art: 'praesentieren'}`).
Strg+K: der Chat als schwebende Karte; die Runde **liest nichts aus dem
Projekt** und schickt keine Quellen (`lesen: lesenAn() && !praesentieren`)
— nur die Präsentation selbst ist Material. Esc schließt erst den Chat,
dann die Präsentation. Liegt der Fokus in der Vorschau, reicht sie F5,
Strg+K und Esc als Nachricht weiter (`{sw: 'taste'}`) — **nur, wenn die
Werkstatt darum bittet** (`{sw: 'tasten', an}`), sonst lädt F5 in einem
fremden Rahmen (Moodle) weiter neu; die Nachricht kann nur die Ansicht
schalten, nie senden oder schreiben. Ältere Vorträge bekommen das über
„kern/ aktualisieren“. **3b, zurückgestellt (Nutzer):** eine
veröffentlichte `.html` wieder öffnen und als Vortrag anlegen (Blöcke
zurück, `kern/` aus der Werkstatt, jede Folie im Probelauf, *Alle
übernehmen*).

**Idee, nicht entschieden: Bauteile selbst bauen und teilen** (Nutzer, 27.
November 2026). Eine Bibliothek zum Auswählen *und Mitbauen* — etwa ein
Bauteil für neuronale Netze —, und eigene Bauteile mit anderen teilen.
Vorgeschlagen war Supabase; das widerspricht „Kein Dienst“ (nichts darf
einen Server von uns voraussetzen) und wäre eine Grundsatzänderung, die
der `product-owner` mit dem Nutzer bewusst trifft. Ohne Dienst ginge:
- **Ein Bauteil ist eine Datei** (`bauteile/<name>.js` im Projekt),
  weitergegeben wie ein Vortrag — Mail, Moodle, Stick, Git.
- **Ein Katalog als statische Seite**, etwa ein öffentliches
  GitHub-Repository mit einer Liste; die Werkstatt holt ein Bauteil auf
  Klick. Es gehört dem, der es anlegt; Slidewright hängt nicht davon ab.
- **Mitbauen in der Werkstatt:** „Bau mir ein Bauteil für …“ — das Modell
  schreibt es, die Werkstatt prüft es wie die eingebauten (Schema, Schritte
  rein, Druck, Befund statt weißer Seite).

Offen und heikel: Ein fremdes Bauteil ist fremder Code, der in jedem
Vortrag läuft, der es lädt, und seine Beschreibung ginge in den
System-Prompt — heute bewusst gesperrt („Ein Text aus dem Projekt ist
keine Anleitung“). Nötig wären eine ausdrückliche Freigabe je Bauteil und
seine Beschreibung nur als markiertes Material, vorher vom `architekt`
entworfen und vom `sicherheits-pruefer` geprüft. Unabhängig davon kann ein
Bauteil `nn` (Schichten, Gewichte, Regler für die Lernrate,
Vorwärtsrechnung Schritt für Schritt) sofort in die eingebaute Bibliothek.

**Zurückgestellt:** Referentenansicht, Zeichnen während des Vortrags,
Korrekturspur. Gute Sachen, aber sie zahlen nicht auf die offene Frage ein.

Beides, was hier lange offen stand, ist entschieden: **Lizenz** — MIT für
alles, siehe oben. **Hosting** — gibt es nicht. Was noch zu tun ist, ist
kein Abwägen mehr, sondern Arbeit: `LICENSE` anlegen, Hinweiszeile in die
`kern/`-Köpfe, und das Ganze in ein öffentliches Repository.

**Das ist der eigentliche Engpass für das Erfolgsmaß** (`architekt`, 23.
November 2026): Niemand außerhalb der HTL baut einen Vortrag, solange das
Projekt nur lokal liegt. Vorher geklärt sein müssen: wer das Urheberrecht
hält, wer signiert, und die Abo-Frage mit Anthropic.

## Was im Weg steht

- **Der Arbeitsordner kann einem Fremden gehören** (sicherheits-pruefer,
  0.19.0, H1/H2; H2 steckte in allen Fassungen mit Doppelklick). Nach einem
  Doppelklick auf eine `.slidewright` ist er der Ordner des Vortrags, und
  Windows sucht ein Programm ohne Pfad zuerst dort: Eine `claude.bat` neben
  dem Vortrag lief bei der Frage nach dem Anmeldestand, vor jedem Vertrauen;
  pypdf hätte ebenso eine `jbig2dec.bat` gestartet. Jetzt setzt
  `werkstatt.py` als Erstes `NoDefaultCurrentDirectoryInExePath`, wechselt in
  den Benutzerordner, und Programme findet nur `ki_abo.finden` (absolut).
  **Wer ein Programm startet, nennt den vollen Pfad oder nimmt `finden`.**
  Beim Testen die Variable aus der Umgebung nehmen: Claude Code setzt sie
  selbst, und der Test ist sonst zu Unrecht grün.
- **Vom `sicherheits-pruefer` geprüft** (0.19.0, Papierkorb und Dokumente):
  zwei hohe, vier mittlere, sieben niedrige Befunde, nachgebessert. Darunter:
  bzip2 im Zip packt `zipfile` auf einmal aus (917 Bytes → 2 GB), ein Kind
  ohne Job-Objekt überlebt den Dienst, „a.txt.“ löschte „a.txt“. **Offen:**
  was mit Dateien geschieht, die nur in OneDrive liegen (vermutlich dessen
  Papierkorb); während einer Suche in vielen Dokumenten steht bis zu 30 s
  nichts in der Leseliste (der Stopp wirkt sofort).
- **Gedruckt wird über http, nie von `file://`** (sicherheits-pruefer,
  0.10.0, H1). Eine Seite unter `file://` darf andere lokale Dateien als
  Rahmen laden und dorthin navigieren — der tote Proxy sperrt nur das Netz.
  Was eingebettet wird (`kern/` eines Projekts), ist fremder Code.
- **JSON ist nicht ganz ein Objektliteral** (sicherheits-pruefer, 0.8.0,
  M1). `"__proto__": {…}` ist in JSON ein Feld, in `BLATT.setze({…})` setzt
  es den Prototyp — das Blatt im Browser hätte Felder gezeigt, die keine
  Prüfung sah, und die Schülerfassung hätte sie behalten. Jetzt lehnen
  `blatt_text_pruefen` (`object_pairs_hook`) und `BLATT.pruefen`
  (`hasOwnProperty`) es ab.
- **Was veröffentlicht wird, baut die Werkstatt aus ihrer eigenen Vorlage**
  (sicherheits-pruefer, 0.8.0, M2). Die Schülerfassung entstand aus der
  `blatt.html` im Projekt; lud die `./blatt.js`, griff das Ersetzen nicht
  und die volle Lösung ging mit. Jetzt `ablage.blatt_seite` aus
  `werkstatt/vorlagen/`, `einzeldatei.bauen` lehnt ab, wenn ein Ersetzen
  nicht genau einmal greift, und eine Gegenprobe sucht Lösungstexte in der
  fertigen Datei.
- **Eine Regex mit `.*?` und Rückverweis ist quadratisch** (sicherheits-
  pruefer, 0.8.0, M4). Das Kürzen der Bibliothek brauchte für 128 KB
  präparierte Marken 3 s, für 2 MB Minuten. Jetzt Anfangsmarken je Zeile,
  Endmarken per `str.find`, höchstens 64 Blöcke und 2 MB.
- **Eine Bibliothek, die auch die Werkstatt lädt, setzt sich nicht von
  selbst ein.** `kern/arbeitsblatt.js` setzte beim Laden ein Blatt in jede
  Seite, auch in die Werkstatt — unten stand „blatt.js fehlt“. Gesehen hat
  es erst das Bild. Jetzt nur, wo es `<main id="blatt">` gibt.
- **Was absichtlich fehlt, darf die Prüfung nicht verlangen.** Die
  Schülerfassung ohne Lösungen fiel durch die strenge Prüfung und blieb
  leer. `BLATT.pruefen(b, ohneLoesung)` verlangt sie dort nicht — der
  Vorschlag des Modells wird weiter streng geprüft.
- **Eine Antwort wird gegen den Stand beim Senden geprüft — wer den Stand
  währenddessen ändert, verliert sie** (Nutzer, 29. November 2026: „da
  sind Token verloren gegangen“). „kern/ aktualisieren“ während einer
  Frage machte aus „keine Bauteile“ beim Senden ein „Bauteile da“ beim
  Antworten; die Antwort mit `BAUTEIL.…` wurde abgelehnt. Jetzt: Was den
  Stand unter einer Runde ändert, ist gesperrt (`laeuftSetzen`); eine
  abgelehnte oder veraltete Antwort wird roh aufgehoben (`roh`, in
  `chat.json` die letzten fünf, `unterlagen.CHAT_ROH`) und lässt sich mit
  *Neu prüfen* gegen den Stand von jetzt prüfen — ohne Anfrage, durch
  dieselbe Prüfung, denselben Probelauf, denselben Diff und Klick. Was aus
  `chat.json` kommt, ist Material wie jeder Vorschlag. *Korrigieren
  lassen* gibt dem Modell den abgelehnten Vorschlag in `<bisher-K>` mit.
- **Zwei Schalter für eine Sache widersprechen sich.** Die Wahl des Wegs
  stand unter dem Chat, die Pille oben fragte weiter nur den Schlüssel ab
  und meldete „Schlüssel fehlt“, obwohl das Abo gewählt war. Eine
  Einstellung hat genau einen Ort, alles andere zeigt sie nur an.
- **Was im Code zusammengesetzt wird, steht nicht im Quelltext.** Eine
  Tabellenzeile aus einem Array gibt es als Ganzes nirgends; die Auswahl
  griff zum ersten Wort, das sie fand. Jedes Textstück einzeln suchen —
  und nur in Zeichenketten, sonst trifft ein Wort auch einen Schlüssel
  oder eine Variable.
- **Ein Feld muss danach zeigen, was in der Datei steht.** Ein Umbruch
  wird beim Schreiben zum Leerzeichen; merkte sich das Feld den Text mit
  Umbruch, fand die nächste Änderung ihren alten Text nicht mehr.
- **Ein Bildvergleich, der grün ist, kann fast nichts prüfen.** Der erste
  Vergleich Export gegen Original war sofort grün — das Bild zeigte aber
  nur die obere Hälfte der ersten Folie, weil der Druckmodus die Folien
  nur in der Druckansicht stapelt. Erst mit `media=print` waren alle neun
  im Bild, und dann wich eine ab: nicht der Export, sondern eine
  CSS-Animation, die beim Bild woanders stand. Deshalb jetzt drei Dinge:
  prüfen, dass das Bild alles zeigt (Höhe), Animationen in beiden
  Fassungen anhalten, und den Inhalt zeichengleich vergleichen. Ein
  Prüfbild wird angesehen, bevor man ihm glaubt.
- **Die Vorlage lädt Schriften von Google.** Jede geöffnete `index.html`
  fragt `fonts.googleapis.com` — offline fällt sie still auf Systemschrift
  zurück, online erfährt Google von jedem Öffnen. Der Export nimmt das
  heraus; in `vorlage/index.html` und den Vorträgen steht es noch. Ob die
  Schriften gebündelt (Lizenz: beide OFL) oder ganz weggelassen werden,
  ist eine Entscheidung für den `designer`.
- **Was nie gemessen wird, ist nie getestet.** Die erste Messung zeigte
  den langen Zeilenumbruch beim Schreiben eines Felds als nie gelaufen —
  und der Test dazu fand sofort einen Fehler: Die erste Zeile wurde bis
  zu 82 Zeichen lang, weil `lead: ` davor nicht mitzählte.
- **Ein hart beendeter Prozess schreibt keine Abdeckung.** Der Dienst wird
  von den Prüfungen mit `kill()` beendet, ein `atexit` kommt nie. Deshalb
  sichert das `sitecustomize` aus `abdeckung.py` laufend — und coverage.py
  startet sich über seine `.pth` schon selbst, `process_startup()` liefert
  dann `None`; die laufende Messung holt `Coverage.current()`.
- **Eine Grenze, die aus der jetzigen Anordnung gerechnet wird, stimmt
  im Moment einer Änderung nicht.** Beim Verkleinern des Fensters maß die
  Obergrenze des unteren Bands noch die alte Bühne, und es blieben 144 px
  statt 180. Jetzt wird nach dem Setzen nachgemessen und nachgeregelt.
- **`hidden` beweist nicht, dass etwas unsichtbar ist.** Eine CSS-Regel
  mit `display` überstimmt es (`#auswahltext` mit `-webkit-box`). Wer neu
  `display` setzt, schreibt `[hidden] { display: none; }` dazu; Tests
  prüfen `offsetHeight`, nicht das Attribut.
- **Eine grüne Zeile ist kein grüner Lauf.** Beim Nachbessern von 6c
  wurden in `test.html` aus `
` echte Zeilenumbrüche (ein Skript mit
  Heredoc). Das Skript der Seite war damit kaputt, keiner ihrer 360 Fälle
  lief mehr — `pruefe.py` endete mit 1, aber gelesen wurde nur „ERGEBNIS:
  alle Pruefungen bestanden“, und das kam von `fern.html`. Gefunden erst
  mit Fahrplan 7, weil die neuen Fälle nicht erschienen; dahinter wartete
  ein Fehler im Löschen-Diff (die Einrückung stand am Ende statt am
  Anfang). Jetzt: Rückgabewert lesen; eine Ausnahme in einer Gruppe wird
  ein FEHL statt einer Seite, die auf „läuft“ stehen bleibt.
- **Das Modell sieht seine Folie** (Nutzer, 28. November 2026: „claude code
  erzeugt bessere folien“ — dasselbe Modell, aber Claude Code rendert,
  sieht das Bild und bessert nach; Slidewright gab eine Antwort ab und sah
  nie, wie sie aussieht). Werkzeug **`ausprobieren(folie)`**
  (`lesen.AUSPROBIEREN`, eine Definition für beide Wege): Die Oberfläche
  schickt mit jeder Runde einen **Rahmen** (`probe_rahmen`: die folien.js
  bzw. beim Bau der Satz, mit `PROBE_MARKE` an der Stelle der Folie);
  `werkstatt.probierer` setzt den Entwurf ein, legt eine Probe ab, lässt
  sie im Probelauf laufen (Chrome ohne Netz) und gibt Befund und **PNG**
  zurück — von Haus aus höchstens 10-mal je Anfrage, einstellbar von 1
  bis 30 im Blatt *Einstellungen* (`ausprobieren` in `einstellungen.json`;
  Nutzer, 28. November 2026 — 3 reichten im Vergleich nicht, um nach einer
  CSS-Änderung noch einmal nachzusehen). Der Prompt nennt keine Zahl, das
  Werkzeug sagt, wenn es reicht. Zahlen aus dem Befund als Zahlen.
  API-Weg: Bild-Block im `tool_result`. Abo-Weg: `lesen_mcp.py
  --probieren <Ordner der Runde>` legt die Anfrage als Datei ab,
  `ki_abo._probieren_bedienen` antwortet daneben — kein Token, kein Port.
  Jedes Ausprobieren steht in der Liste der Runde („ausprobiert — Folie N
  — Befund“). Geschrieben wird nichts (Regel 7). Der Prompt (Regel 9/10
  bzw. 12 beim Bau) verlangt, jede Folie auszuprobieren, deren Aussehen
  sich ändert. Geprüft in `pruefe_ki.py`, `pruefe_werkstatt.py`,
  `pruefe_ki_abo.py` (über MCP und Dateien bis zurück) und
  `pruefe_ki_oberflaeche.py` (echter Probelauf, echtes PNG zum Modell).
- **Ein Protokoll, um Fehler zu finden und Nutzung abzulesen** (Nutzer,
  28. November 2026: „was machen user am liebsten … welche ui elemente
  nicht oder oft verwendet werden“). `host/lokal/protokoll.py` schreibt
  je Tag `%APPDATA%\Slidewright\protokoll\JJJJ-MM-TT.jsonl`; was älter
  als 30 Tage ist, löscht der Start (nur Dateien mit genau diesem Namen),
  je Tag höchstens 5 MB. Von Haus aus an, abschaltbar in den
  Einstellungen (`protokoll` in `einstellungen.json`). **Es verlässt den
  Rechner nie.** Darin: Start und Ende (Fassung, Weg, Grund), jede Runde
  (Weg, Bau ja/nein, Dauer, Token, gelesene Zeichen, Lesevorgänge,
  Ausprobieren, Antwortart, mit CSS, Fehlerart), Probeläufe,
  Schreibvorgänge (Ziel, Grund), Fehlerantworten des Dienstes
  (Endpunkt, Code), Ausnahmen (Typ, Stapel nur Dateiname:Zeile); aus der
  Oberfläche (`werkstatt/ui/protokoll.js`, `POST /api/protokoll`): Klicks
  auf Bedienelemente nach id, Tastenkürzel mit Strg/Alt, JS-Fehler,
  schlechte Meldungen, Karten (Vorschlag, übernommen, verworfen,
  abgelehnt), Bauten. **Nie darin**: Prompt, Antwort, Folientext,
  Dateiinhalt, Dateinamen und Pfade aus dem Projekt, Token, Schlüssel.
  Das hängt nicht an der Sorgfalt jedes Aufrufers, sondern an der Pforte
  `bereinigt`: feste Arten, Felder nur Zahl, Wahrheitswert oder Kennung
  (`[a-z0-9_.>:-]`), Freitext nur in benannten Feldern und dann durch
  `entschaerfen` (Pfade, Dateinamen, Schlüssel, Mail, lokale Adressen und
  alles in Anführungszeichen ersetzt; Laufwerkspfade bis zum Trenner,
  weil OneDrive-Pfade Leerzeichen haben, jedes Wort mit `/` oder `\`,
  Dateinamen außer denen der Werkstatt selbst — sicherheits-pruefer
  0.6.8, M3). Die Oberfläche darf nur ihre
  Arten schicken — kein untergeschobenes `start` oder `runde`.
  Auswerten: `python werkzeug/protokoll_auswerten.py` (`--ordner`,
  `--tage`, `--json`) — Fehler gruppiert, Runden je Weg mit Median von
  Dauer und Token, Anteil übernommener Vorschläge, Bauten, Klicks und
  Tasten nach Häufigkeit, **und jeder Knopf mit id aus `index.html` und
  `huelle.html`, der nie gedrückt wurde**. Geprüft in
  `pruefe_protokoll.py` (Ränder von `entschaerfen` und `bereinigt`, 30
  Tage, voller Tag, nie werfen), `pruefe_dienst.py` (Token, abschalten,
  nichts Untergeschobenes) und `pruefe_ki_oberflaeche.py` (ein ganzer
  Lauf: Klicks, Karten, Runden stehen darin — Projektpfad, Token,
  Schlüssel, Wunsch und Folientext nicht).
- **Eine eigene Oberleiste statt der Leiste von Edge** (Nutzer, 28.
  November 2026). In der Hülle: links Marke, Menü (*Datei*: Projekt
  öffnen oder anlegen, Neuer Vortrag, Neuer Ordner, Veröffentlichen,
  Verlauf, Vorschau neu laden, Projekt schließen, Beenden; *Bauteile*;
  *Einstellungen*) und daneben die offenen Vorträge als Reiter; in der
  Mitte der Weg zum Modell als Text mit Punkt (grün = bereit); rechts
  Minimieren, Maximieren, Schließen. Die Kopfleiste der Rahmen fällt in
  der Hülle weg (`body.eingebettet`); jeder Menüpunkt ist ein Befehl an
  den sichtbaren Rahmen (`postMessage {art: 'befehl'}`), der dieselben
  Wege nimmt wie seine Knöpfe — nichts ist doppelt gebaut. Der Rahmen
  meldet mit seinem Zustand den KI-Stand und welche Befehle gerade gehen.
  **Das Fenster** (`host/lokal/fenster.py`, nur Windows, nur wenn die
  Werkstatt ihr Fenster selbst geöffnet hat): Edge zeichnet seine Leiste
  selbst, ein anderer Fensterstil ändert nichts (gemessen). Ein
  Fensterbereich (`SetWindowRgn`) umfasst genau die Seite — die Hülle
  meldet `innerWidth/Height × devicePixelRatio`, der Prozess ist dafür
  DPI-bewusst (bei 125 % rechnete Windows sonst um, den Bereich aber
  nicht). **Windows 11 legt dahinter Mica** (Nutzer, 3. Dezember 2026:
  „weiße Leiste über der Oberleiste“): außerhalb des Bereichs und trotzdem
  sichtbar — `fenster._ohne_hintergrund` setzt `DWMWA_SYSTEMBACKDROP_TYPE`
  auf keinen; `pruefe_fenster.py` vergleicht die Punkte darüber mit dem
  Hintergrund, nicht nur die Zahlen des Bereichs.
  **Rand und Maximieren** (Nutzer, nach 0.13.2): Windows 11 zieht Rand
  und Schatten um das ganze Fensterrechteck, also auch um die abgeschnittene
  Leiste; `_ohne_rahmen` nimmt `WS_CAPTION | WS_THICKFRAME` weg (Ziehen und
  Größe ändern macht `ziehen` ohnehin selbst). `SW_MAXIMIZE` maximiert das
  Rechteck, nicht die Seite — `maximieren` legt das Fenster selbst so, dass
  die Seite genau den Arbeitsbereich füllt (`_seite`, `_vor_max`). Gefunden wird das Fenster über eine zufällige Marke, die die
  Hülle kurz als Titel setzt. Ziehen und Größe ändern: Eine gepostete
  `WM_NCLBUTTONDOWN` wirkt über Prozessgrenzen nicht (gemessen); die
  Hülle meldet den Druck samt Zeigerposition, ein Faden im Dienst folgt
  dem Zeiger, bis die Taste losgelassen ist. Kanten zum Ziehen ersetzen
  den Größenrahmen. **Eigenes Edge-Profil** (`%APPDATA%\Slidewright\edge`,
  sicherheits-pruefer 0.6.9, M1): Am Titel allein traf `finden` auch einen
  normalen Browser, in dem jemand die Hülle öffnete. Jetzt ist das Fenster
  ein eigener Edge-Prozess, `finden` verlangt genau die Marke als Titel und
  diesen Prozess, und ein gefundenes Fenster wird nie umgebunden. Ein
  frisches Profil meldete sich auf einem Rechner mit Schulkonto von selbst
  an und legte einen Sync-Dialog über die Werkstatt — die Schalter in
  `fenster.EDGE_SCHALTER` verhindern das (geprüft: genau ein Fenster).
  Ohne eigenes Fenster (`--kein-fenster`, andere
  Gehäuse) gibt es `/api/fenster` nicht (404), und die Leiste des
  Browsers bleibt. Geprüft in `pruefe_fenster.py` (mit echtem
  Edge-Fenster; in der Prüfreihe `--still`) und `pruefe_reiter.py`.
  **Verbindung zum Modell:** ein Blatt mit jedem Weg — Claude Code
  (Verwenden, Anmelden, Neu anmelden, Abmelden), Anthropic-API
  (Verwenden, Schlüssel eintragen/ändern), Codex (Verwenden, Anmelden,
  Abmelden; seit 3. Dezember 2026), Antigravity CLI (Verwenden, Anmelden im
  Konsolenfenster; seit 9. Dezember 2026) und ChatGPT als „kommt noch“
  (siehe *Weitere Wege*).
  **Werkzeugkasten** am rechten Rand der Bühne wie im Zielbild: wählen,
  eine Stelle nach vorn/hinten, entfernen (gesperrt ohne Auswahl).
  **Eigenschaften** gehen nur mit einer Auswahl auf und mit dem Lösen
  wieder zu. **Markierung** (Wörter einfärben) ist entfernt — niemand
  fand sie, sie wirkte nur auf ein vorher markiertes Feld.
  **Neuer Ordner** (`ablage.ordner_anlegen`, `tun: "ordner_neu"`): die
  einzige Stelle, an der die Werkstatt im Projekt außerhalb eines
  Vortrags etwas anlegt — nur einen leeren Ordner, mit den Prüfungen
  eines neuen Vortrags (Namen, kein Verweis, nicht im Programm, nicht in
  einem Vortrag, nicht `kern`). Ausnahme zu „schreibt dort nie“ auf
  Wunsch des Nutzers. **Projekt schließen** (`tun: "schliessen"`): alle
  Reiter zu, Proben weg, Startseite.
- **Mehrere Folien in einer Anfrage** (Nutzer, 28. November 2026: „ich
  wollte über den Chat mehrere Folien ändern, das hat er nicht
  zugelassen“). Die Antwort hat `weitere: [{nr, art, folie}]` (Pflicht, meist
  leer; höchstens 16). **Seit 17. Dezember 2026 gemischt** (Nutzer: „mach
  dieses limit weg, dass nur eine einzelne folie bearbeitet werden kann“):
  `art` ist `aendern`, `einfuegen` (nach Folie `nr`, 0 ganz vorn) oder
  `loeschen`, auch zusammen mit `einfuegen`/`loeschen` der aktuellen Folie.
  Alle Nummern sind die von vorher; `antwortPruefen` wendet von hinten nach
  vorn an (dann stimmt jede ohne Umrechnen), jeder Schritt durch
  `antwortPruefenEins`, und liefert `umnummern` (alt → neu, -1 gelöscht) für
  den Chatverlauf und `folien` (was zu zeigen ist). Geprüft mit 300
  zufälligen Mischungen gegen ein Nachspielen am Array (`test.html`). Folien, die der Wunsch nennt
  („Folie 3 …“, „Folien 2, 4 und 6“, „Folie 2-4“, „alle Folien“,
  `KI.genannteFolien`), gehen ganz mit, als `<weitere-K>` (seit 18.
  Dezember 2026 ohne Zeichengrenze). Jede
  weitere Folie geht durch dieselbe Prüfung wie die aktuelle
  (`antwortPruefenEins`: nur ihr Block ändert sich, Folienzahl, Inhalt);
  eine neue CSS-Klasse darf in allen geänderten Folien stehen, in keiner
  anderen. Die Karte heißt „Vorschlag für die Folien 2, 3, 5“, der Diff
  hat einen Kopf je Folie, der Probelauf misst alle und zeigt je Folie ein
  Bild. *ausprobieren* kennt `weitere` ebenso: Die Oberfläche schickt das
  jetzige Objekt jeder Folie mit (`probe_originale`), das Gehäuse setzt
  einen Entwurf nur ein, wo das Original genau einmal steht, und gibt je
  Folie Befund und Bild zurück. Die Werkzeugbeschreibung nannte noch
  „höchstens 3 Mal“ — deshalb hörte das Modell trotz Einstellung bei drei
  auf; sie nennt jetzt keine Zahl mehr.
- **Gezogen wird am Rand** (Nutzer, 28. November 2026): Zeigt die Maus im
  Wahlmodus auf den Rand des gewählten Elements (9 px innen und außen),
  leuchtet er (`sw-griff`) und der Zeiger wird `move`; nur von dort aus
  lässt es sich ziehen. ↑/↓ an der Auswahl verschieben eine Stelle in der
  Reihenfolge des Aufbaus (Tooltip sagt das). Ältere Vorträge bekommen es
  über „kern/ aktualisieren“.
- **Das Modell darf neue Klassen an `eigen.css` hängen** (Nutzer, 28.
  November 2026, nach dem Vergleich mit Claude Code: dort löste eine
  eigene Spaltenaufteilung, was Slidewright mit kleinerer Schrift löste).
  Die Antwort hat ein Feld `css` (Pflicht, meist leer); die Anfrage
  bekommt die jetzige `eigen.css` als `<eigencss-K>` (Material) und eine
  Regel dazu. Geprüft zweimal mit denselben Fällen
  (`werkstatt/test/css_faelle.js`): in `ki.js` (`cssPruefen`, auf der
  Karte) und beim Schreiben in `host/lokal/css_regeln.py`. Erlaubt sind
  nur Regeln mit Klassen als Selektor, und jeder Selektor braucht eine
  **neue** Klasse — nicht in `stil.css`, nicht in den Bauteilen, nicht in
  `eigen.css`, nicht in einer anderen Folie. So wirkt der Anhang
  nachweislich auf keine andere Folie, ohne Pixelvergleich aller Folien.
  Gesperrt: `@`, `url(`, Anführungszeichen, `#`, `!`, `\`, Kommentare,
  Funktionen außer `var calc minmax repeat min max clamp fit-content`,
  und die Pixelkoordinaten aus Regel 4. Der Probelauf und *ausprobieren*
  laufen mit der neuen `eigen.css` (die Probe trägt sie); die Karte zeigt
  den Anhang als eigenen Diff. *Übernehmen* hängt erst an (`POST
  /api/css`, mit `X-Basis`, Schnappschuss `<marke>-css.css`), dann wird
  die Folie geschrieben — scheitert die, bleibt eine unbenutzte Klasse.
  **Seit 18. Dezember 2026** (Nutzer) ändert das Modell auch bestehende
  Regeln: `einarbeiten` (JS `cssAnhaengen`, Python `css_regeln.einarbeiten`,
  dieselben Fälle in `css_faelle.js`) ersetzt Regel für Regel die Angaben
  eines Selektors, der genau einmal oben in eigen.css steht, sonst hängt es
  an; die Pflicht zur neuen, nur hier benutzten Klasse ist weg. Dafür nennt
  die Karte die anderen Folien mit dieser Klasse (`cssWirkung`), der
  Probelauf misst sie mit, und der Diff zeigt die ganze eigen.css. Der Bau
  ganzer Vorträge hat das Feld jetzt auch (`SCHEMA_FOLIE.css`, Probelauf mit
  `bauCss`, geschrieben bei *Alle übernehmen* vor `folien.js`). Grenzen:
  20 000 Zeichen und 80 Regeln je Änderung. Der alte Stand steht im Verlauf als „eigen.css“,
  mit Diff, und lässt sich zurücknehmen (selbst wieder mit Stand). Kein
  `+` und `~` im Selektor: Alle Folien sind Geschwister, `.neu ~ .folie`
  träfe jede spätere (sicherheits-pruefer, 0.6.8, M1/M2). Im Vergleich
  nahm das Modell den Weg erst, als die Regel sagte, dass auch ein Umbruch
  mitten in einer Code-Zeile keine Lösung ist.
- **Ein Knopf zum Senden** (Nutzer, 28. November 2026: „verwirrend“). Den
  Knopf *Ganzer Vortrag* gibt es nicht mehr: Ein neuer Vortrag entsteht
  über „+“ und ist leer — dann baut Senden ihn ganz; sonst ändert Senden
  die Folie.
- **Ein Schreibweg ohne Diff braucht ein Netz, das Code sieht**
  (sicherheits-pruefer, 0.6.7). Entfernen machte in einer Schablone aus
  `$<b>weg</b>{alert()}` ein ausführbares `${alert()}`; ein „String“
  hinter einem `/`, den `codeMaske` für Division hielt, war in Wahrheit
  ein regulärer Ausdruck. Jetzt: Schablonen und Ketten hinter `/` sind nie
  greifbar, und `elementPruefen` verlangt, dass das **Gerüst** der Folie
  (alles außer dem Inhalt der Zeichenketten) gleich bleibt, und parst das
  Ergebnis (`new Function`, ohne Ausführung). `
` und die
  Unicode-Zeilentrenner werden beim Einsetzen Escapes. Grenzen je Kette
  (100 000 Zeichen, 3 000 Elemente, Tiefe 100) gegen quadratische
  Laufzeit.
- **Eine Nachricht der Vorschau ist keine Handlung des Nutzers**
  (sicherheits-pruefer, 0.6.7). `ziehen` schrieb sofort — eine Folie
  konnte folien.js in einer Schleife umsortieren und so alle 40
  Schnappschüsse verdrängen. Jetzt nur im Wahlmodus der Werkstatt, mit
  fester Auswahl, und geschrieben wird erst nach „Verschieben“ im
  Werkstattfenster (`#ziehfrage`). Entfernen nennt beim ersten Klick
  wörtlich, was wegfiele. Ebenso: Die Uhrzeit eines Limits aus stderr
  nur in Zeitform, stderr auf das letzte Megabyte begrenzt.
- **Entfernen und Verschieben von Hand** (Nutzer, 28. November 2026:
  „texte ändern, aber nicht löschen“, „geht verschieben über drag and
  drop?“). An der Auswahl *↑ · ↓ · Entfernen* (zweiter Klick), und im
  Wahlmodus lässt sich das gewählte Element vor oder hinter ein anderes
  **ziehen** — auch in die andere Spalte; ein Strich zeigt, wo es landet.
  Regel 4 bleibt: Es ändert sich die **Reihenfolge im Quelltext**, keine
  Position. `FQ.elementEntfernen`/`elementVerschieben` arbeiten auf
  **Ketten** (Zeichenketten, nur mit `+` verbunden): deren Wert ist HTML,
  darin die Elemente samt Stelle im Quelltext. Greifbar ist nur, was ganz
  in einer Kette steht; was Code zusammensetzt (`H.…`, `BAUTEIL.…`,
  Schleifen, Schablonen mit `${}`), nicht — der Knopf sagt das und
  verweist auf den Chat. Welches Element gemeint ist, sagt ein Merkmal
  aus der Vorschau (`merkmalVon` in `vortrag.js`: Tag, Text, das
  wievielte unter gleichen); stimmt die Zahl in Quelltext und Vorschau
  nicht, wird nicht geraten. Ganz geleerte Zeilen fallen samt `+` weg,
  Verschobenes wird eine eigene Zeile mit der Einrückung des Nachbarn.
  Kicker, Titel, Lead, Fußzeile: Entfernen leert das Feld, verschieben
  nicht. Selbstprüfung: gleiche Folienzahl, außerhalb der Folie
  byte-gleich, Klammern stimmen. Geschrieben wird wie jede Änderung von
  Hand, mit Schnappschuss. Geprüft in `test.html` (Ränder) und
  `pruefe_auswahl.py` (echte Klicks, echtes Ziehen über zwei Spalten).
  Ändert `kern/vortrag.js` und `kern/stil.css` — ältere Vorträge
  bekommen es über „kern/ aktualisieren“.
- **Eine Folie gehört zu einem Vortrag** (Nutzer, 28. November 2026: „wie
  bei den anderen folien anordnen“ — das Modell antwortete, es sehe nur
  Folie 2 und finde die anderen nicht). Jede Anfrage zu einer Folie
  bekommt jetzt `<nachbarn-K>`: den Quelltext von bis zu zwei Folien
  davor und danach (seit 18. Dezember 2026 ganz, ohne Zeichengrenze), als
  Vorbild für Aufbau und Anordnung, eigener Teil in der Sendezeile; und
  mit Lesen den Pfad der `folien.js` im Projekt (`lage().ablage`).
  Geändert wird weiter nur die eine Folie.
- **„Nur ein Bild“ hieß: keine Klicks** (Nutzer, 28. November 2026). Das
  Modell hatte `BAUTEIL.klassen` benutzt, aber eine einzelne Klasse hatte
  keinen Schritt, und kleine Diagramme wurden auf die volle Höhe
  aufgeblasen. Jetzt `aufdecken: "mitglieder"` (ein Klick je Mitglied,
  das neue leuchtet), Trennstriche aus dem PlantUML als Linien, nie
  größer als gezeichnet, und die Beschreibung sagt ausdrücklich: eine
  UML-Klasse nie selbst als SVG, auch nicht für „animiert“.
- **Ein Fehler des Modellwegs hat eine Art** (Nutzer, 28. November 2026:
  „re-login, weekly usage aufgebraucht, daily usage aufgebraucht,
  verbindungsabbrüche“). `KiFehler(text, art)`: `anmeldung`,
  `schluessel`, `guthaben`, `limit` (dauerhaft), `drossel`,
  `ueberlastet`, `verbindung` (vorübergehend), `angehalten`. Vorher
  scheiterte beim Bau jede übrige Folie zweimal am selben Limit — mit
  dem Fehlertext als `<bisher>` ans Modell — und die Karte sagte „Fertig
  gebaut“. Jetzt: dauerhaft → der Bau hält an, die Folien bleiben offen,
  das Blatt zum Beheben geht auf, „Weiter bauen“ macht dort weiter;
  vorübergehend → nach 5, 15, 30 s noch einmal, ohne `<bisher>`. Der
  API-Weg übersetzt auch Fehler mitten im Strom (die kommen mit Status
  200, die Art steht nur im Rumpf), Zeitüberschreitung, 413, `httpx`- und
  Socket-Abbrüche, `model_context_window_exceeded`. Der Abo-Weg ordnet
  Texte von Claude Code ein (`abo_fehler`) — auch, wenn sie nur auf
  stderr oder als Zeile ohne JSON kommen —, nennt Wochen- bzw.
  5-Stunden-Limit und wann es wieder frei ist (aus Unix-Zeit oder
  „resets …“). Die Muster sind an echten Sätzen geprüft
  (`pruefe_ki_abo.py`); ändert Claude Code seine Sätze, landet ein
  Fehler ohne Art — dann hält der Bau nicht, sondern scheitert wie
  früher. Ein Aussetzer beim Nachfragen der Runde gibt sie nicht mehr
  verloren (fünf Versuche, dann Stopp, damit der Platz im Dienst frei
  wird).
- **Drei Gruppen, die sich Zeichen teilen, sind kubisch**
  (sicherheits-pruefer, 0.6.6). `KL_BEZ` in `klassen` (Name, Pfeil als
  `\S+?`, Name) brauchte für eine Zeile aus 4000 Wortzeichen 112 s — die
  Vorschau, jeder Export und jedes PDF hingen, bei jedem Laden. Jetzt
  beginnt der Pfeil mit einem Nicht-Wortzeichen (oder `o` vor `-`/`.`),
  und Zeilen über 200 Zeichen sind vorher ein Befund: 1 ms. Ebenso
  gefunden: `props[k]` in der Schemaprüfung ließ `__proto__`,
  `constructor`, `toString` als bekannte Option durch — jetzt
  `hasOwnProperty`, und der Zwischenspeicher von `klassen` liegt in einer
  `WeakMap` statt am Optionsobjekt. Offen und nicht im Zip:
  `werkstatt/test/fern.html` setzt `rahmen.src` aus `?vortrag=` auf dem
  Hauptport (`javascript:` liefe in der Herkunft der Werkstatt, ohne
  Token).
- **CSS schlägt SVG-Attribute.** `kern/stil.css` setzt für jedes
  SVG-`text` `fill` und `font-size: 13px`. Damit war in **allen**
  Bauteilen jede Schrift 13 px und jede Hervorhebung einer Beschriftung
  wirkungslos (die violette Kante des Automaten kam nie an) — seit 7a,
  bemerkt erst mit `klassen`, weil dort die Farbe die Aussage trägt.
  `bauteile.js` setzt jetzt `.bauteil svg text[font-size] { font-size:
  revert-layer }` (ebenso `fill`); `stil.css` bleibt. Die Galerie ist
  danach deutlich größer und besser lesbar. Wer prüft, ob eine Farbe
  ankommt, liest `getComputedStyle`, nicht das Attribut.
- **Ein Maß, das nur unten misst, sieht oben nichts.** Der Prüfbefund
  rechnete `scrollHeight − 720`. Ein mittig gesetzter Inhalt, der zu hoch
  ist, quillt aber nach oben *und* unten — nach oben zählt `scrollHeight`
  nie, und solange er die Bühne nicht verlässt, auch nach unten nicht. Im
  ersten echten OOP-Vortrag lag so ein UML-Kasten 47 px über dem Titel,
  und `vorschau.py --pruefen` sagte „nichts zu beanstanden“. Jetzt nennt
  der Befund `ueberKopf` und `ueberFuss` (Inhalt gegen Kicker/Titel/Lead
  davor und die Fußzeile, alle Schritte sichtbar; ein `.lead` im Inhalt
  einer Titelfolie zählt zum Inhalt), Karte und Bau-Zusammenfassung nennen
  es, und beim Bau löst es den zweiten Versuch aus wie der Überstand.
- **Der untere Rand gehört der Bühne** (Nutzer, 10. Dezember 2026, nach
  einer Folie aus dem DQL-Messlauf, deren Quellenzeile in die
  Fortschrittsmarke lief; entworfen vom `architekt`, kern-fassung 4). Unter
  der Innenkante (`padding-bottom` der Folie, 64 px) stehen Marke,
  Steuerung und im Druck die Foliennummer; keine Prüfung maß dort. Jetzt
  `ueberRand` im Prüfbefund: der unterste Punkt der ganzen Folie (Kopf,
  Inhalt, `.fuss`) gegen die Innenkante, als Sperrzone (auch die Lücke
  zwischen Marke und Steuerung), Toleranz 0. Er löst beim Bau den zweiten
  Versuch aus wie der Überstand, steht in *ausprobieren*, im Probelauf und
  in `vorschau.py --pruefen`. Gemessen vorher: 0 von 51 Folien in Vorlage,
  Galerie und Tour. Dabei zwei alte Messfehler gefunden: Die 12 px, um die
  ein `[data-ab]` vor dem Erscheinen verschoben ist, zählten in allen Maßen
  mit (jetzt während der Messung abgeschaltet); und `pruefbefund()` maß jede
  Folie außer der gezeigten **ohne** die Bedienung ihrer Bauteile, weil
  `druckVorbereiten()` `start()` schon wieder gestoppt hatte — der
  SQL-Folie fehlten so 31 px, `bedienbar` zählte die Knöpfe nicht. Jetzt
  wird jede Folie zum Messen gestartet und danach wieder in den Druckstand
  gebracht. Die Schlüssel des Befunds stehen in `kompat/flaeche.json`
  (`befund`), ein Umbenennen wird rot. **Bewusst offen:** Gemessen wird der
  Endstand; ein Bauteil, das nach einem Knopfdruck höher wird (andere
  SQL-Abfrage mit mehr Zeilen), sieht die Prüfung nicht.
- **`os.path.join` verwirft das Ziel bei einem absoluten zweiten Teil.**
  `vorschau.py -o` schrieb die Bilder eines Vortrags mit absolutem Pfad
  neben den Vortrag — in den Ordner des Nutzers. Jetzt nur der
  Ordnername.
- **Ein gemessener Befund, der nichts auslöst, ist keiner.** Beim ersten
  Bau aus echtem Unterrichtsmaterial (POS, OOP-Konzepte, 26. November
  2026, Abo: 10 Folien, 85 000 Zeichen gelesen, 410 000 Token hin, sechs
  Minuten) liefen drei Folien bis zu 98 px aus der Bühne — mittig gesetzt
  auch oben über den Titel. Der Probelauf hatte es gemessen, aber nur als
  Warnung neben die Folie geschrieben; die Karte sagte „10 von 10 fertig“.
  Jetzt löst ein Überstand den zweiten Versuch mit dem Maß als `<bisher>`
  aus; scheitert der, bleibt der erste mit Befund, und die Summenzeile
  zählt die Folien mit Befund.
- **Ein Ausdruck, der bei jedem Laden läuft, braucht eine Grenze**
  (sicherheits-pruefer, 7c). `\[([^\]]*)\]` lief von jedem Anfang des
  Laders bis ans Dateiende: Eine `index.html` mit 900 KB brauchte 75 s
  — bei jedem `GET /api/lage`, also bei jedem Öffnen eines weitergegebenen
  Projekts. Ebenso `<!--.*?-->` mit offenen Kommentaren und
  `<script[^>]*src`. Jetzt begrenzte Längen, Kommentare per `str.find`,
  und ein Test mit fast 1 MB und Zeitgrenze.
- **Vier atomare Dateien sind kein atomarer Satz.** Scheiterte beim
  Ersetzen von `kern/` die dritte Datei (geöffnet, Virenscanner), lag eine
  neue `vortrag.js` neben einer alten `helfer.js`. Und die Nebendatei der
  gescheiterten blieb liegen, weil sie vor dem Umbenennen schon aus der
  Liste genommen war — gefunden vom Test für den Abbruch. Jetzt erst alle
  Nebendateien, dann umbenennen, bei einem Fehler zurückschreiben.
- **Ein Text aus dem Projekt ist keine Anleitung.** Die Beschreibungen der
  Bauteile gehen in den System-Prompt — also kommen sie aus der Datei der
  Werkstatt, nie aus der Vorschau oder einer Kopie im Projekt. Eine
  abweichende `bauteile.js` heißt: keine Bauteile, nicht ihre Texte.
- **Ein Stil für zwei Seiten trifft beide.** Die Hülle lädt
  `werkstatt.css` mit, und ihr `#rahmen iframe { width: 100% }` traf in
  jedem Reiter auch die Vorschau der Werkstatt — die Bühne heißt dort
  ebenfalls `#rahmen`. Die Folie war 1010 statt 1280 Pixel breit, und im
  Bild war die Bühne leer. Gesehen hat es erst das Bild; jetzt heißt der
  Container `#reiterrahmen`, und `pruefe_reiter.py` misst die Breite der
  Vorschau im Rahmen.
- **Foliennummern im Chatverlauf sind Positionen.** Nach Verschieben oder
  Einfügen zeigten alte Runden und `<bisher>` auf die falsche Folie. Seit
  6c zieht die Werkstatt sie bei jedem eigenen Einfügen, Löschen und
  Verschieben nach (`chatNummern`); eine Runde zu einer gelöschten Folie
  bleibt „ohne Folie“ (`folie: 0`). Was jemand von Hand in `folien.js`
  umstellt, sieht sie nicht.
- **Der Elternordner ging hinaus** (bis 5a). Ein externer Vortrag gab
  seinen ganzen Elternordner unter `/extern/` frei — im Zweifel
  „Dokumente“. Jetzt gibt es nur `/projekt/` und `/kern/`;
  `pruefe_dienst.py` prüft, dass Nachbarordner und ein Schlüssel im
  Elternordner auf keinem Weg erreichbar sind.
- **Erst dekodieren, dann prüfen** (sicherheits-pruefer, 5a). Der Hauptport
  prüfte den rohen Pfad auf `/werkstatt/`, die Abbildung dekodierte danach
  — `/werkstatt/..%2fvorlage/folien.js` lieferte jeden Vortrag neben
  `kern/` in der Herkunft der Werkstatt aus. Jetzt wird jeder Rest nach dem
  Dekodieren abgelehnt, wenn er `..`, `\`, `:` oder NUL enthält, und der
  Hauptport entscheidet auf dem aufgelösten Pfad. Neun Schreibweisen
  dieses Umwegs stehen in `pruefe_dienst.py`.
- **Ein Netzwerkpfad hat viele Schreibweisen.** `pruefen()` kannte nur
  `\\` und `//` am Anfang; `\/127.0.0.1/C$/…` ging durch, und unter dieser
  Form griff keine Sperre — der Benutzerordner wurde Projekt, samt
  `projekte.json` und `einstellungen.json` in der Vorschau. Jetzt:
  Schrägstriche vereinheitlichen, **vor** jedem Plattenzugriff ablehnen
  (`isdir()` hätte schon eine SMB-Verbindung aufgebaut), nach `realpath`
  noch einmal, und nur vollständige Pfade mit Laufwerk.
- **Erst prüfen, dann schreiben.** „Neues Projekt“ legte den Ordner an und
  prüfte erst beim Vertrauen — in `%APPDATA%\Slidewright\boese` blieb die
  Vorlage liegen. Dazu gingen Gerätenamen (`CON`, `COM1`, `aux.txt`) und
  Bidi-Zeichen als Ordnername durch. Jetzt wird das Ziel vorher geprüft,
  und solche Namen sind abgelehnt.
- **Eine Probe gehört zu ihrem Projekt.** Kam ihr Rumpf erst nach einem
  Wechsel an, galt sie im neuen Projekt. Jetzt trägt sie die Kennung.
- **Eine Lockerung gilt für alles, was denselben Kopf bekommt**
  (sicherheits-pruefer, 6d). Damit die Hülle die Werkstatt rahmen kann,
  wurde `frame-ancestors 'none'` zu `'self'` — für jede Antwort des
  Hauptports, auch für die Probe-Seite eines ungeprüften Vorschlags.
  Ohne `sandbox` gerahmt, läse ihr Code den Token aus `parent.location`.
  Kein Code tat das, aber die Schutzschicht war weg. Jetzt `'self'` nur
  für `/werkstatt/ui/index.html`, sonst `'none'`, und die Probe-CSP sagt
  es selbst noch einmal.
- **Eine Grenze, die erst prüft und dann einträgt, ist keine.** Zwölf
  gleichzeitige Anfragen starteten zehn Runden statt drei, in drei
  Reitern wurde zugleich gebaut, und die Verdrängung warf mitten in der
  Schleife — eine Runde ohne Thread blieb für immer „laufend“. Jetzt
  geschieht beides unter `RUNDEN_SPERRE`; `pruefe_werkstatt.py` lässt
  dafür Fäden an einer Schranke losrennen.
- **Löschen nimmt ganze Zeilen mit** (sicherheits-pruefer, 6c). Aus
  `folien.push({…}); var geheim = 1;` verschwand auch die Variable, und
  unter einem `if (false)` ohne Klammern hing danach die *nächste* Folie
  — der Diff zeigte nur den Block. Jetzt lehnt `FQ.loeschen` Code auf
  derselben Zeile und ein `if`/`else`/`=>`/Komma davor ab, prüft sich
  selbst (ein Block weniger, alle anderen byte-gleich), und der Diff
  zeigt, was wirklich wegfällt.
- **Eine Folie kann ein Aufruf sein** (Nutzer, 4. Dezember 2026: im
  GPIO-Vortrag entstanden vier Übergänge als `folien.push(uebergang(…))` —
  `FQ` zählte 27, die Vorschau 31, ab dem ersten Übergang zeigte jede Nummer
  auf die falsche Folie, und das Modell verbrauchte 363 000 Token, ohne
  seine Folie je zu sehen). Jetzt zählt jeder `folien.push(x)` mit genau
  einem Argument auf der Ebene der übrigen Folien (`ausCode`; nicht in einer
  Hilfsfunktion, nicht mit `...` oder zwei Argumenten). Felder sind dort
  nicht änderbar, der Titel kommt aus dem Aufruf; das Modell ersetzt den
  Aufruf durch ein ganzes Objekt (die Anfrage sagt es dazu). Zählen Quelltext
  und Vorschau trotzdem verschieden (Schleife), ändert die Werkstatt keine
  einzelne Folie (`zaehlungHindernis`), mit Satz über der Liste.
- **Die Zählung im Quelltext ist nicht die zur Laufzeit.** Ein Objekt
  `{ titel: (folien.push({…}), 'Neu') }` ist für `FQ` eine Folie, im
  Browser zwei — die Nummern von Baum und Vorschau liefen danach
  auseinander. Jetzt fällt `folien`/`FOLIEN` im Code eines Objekts durch,
  und der Probelauf gibt *Übernehmen* nur frei, wenn er genau so viele
  Folien sieht wie erwartet.
- **Geschrieben wird auf den Stand, der auf der Platte steht.** Änderte
  ein Editor oder `git checkout` die `folien.js`, rechnete die Werkstatt
  auf dem alten Text weiter und überschrieb die fremde Änderung. Jetzt
  schickt `HOST.schreiben` die Prüfsumme des Ausgangstexts mit
  (`X-Basis`); passt sie nicht, sagt der Dienst 409 und schreibt nichts.
- **Ein Zwischenstand ist Material, kein geprüfter Vorschlag**
  (sicherheits-pruefer, 6b). `.slidewright/` reist mit, wenn jemand einen
  Projektordner weitergibt; ein untergeschobener Bau mit Bidi-Zeichen
  oder erfundenem Helfer wurde beim Fortsetzen als „fertig“ übernommen.
  Jetzt wird jedes Objekt beim Fortsetzen und noch einmal bei *Alle
  übernehmen* geprüft — und zwar erst, wenn die Vorschau ihre Helfer
  genannt hat: Mit leerer Liste entfiel die Prüfung auf erfundene Helfer
  still (gefunden vom Test, der den Befund nachstellt).
- **Was die Werkstatt liest und der Oberfläche gibt, geht durch dieselbe
  Prüfung wie das Schreiben.** `README.md` und der Zwischenstand wurden
  mit `open()` gelesen — ein Hardlink auf einen Schlüssel kam bis in die
  Oberfläche und mit dem nächsten Bau in die README. Jetzt `ablage.lesen`:
  kein Verweis, ein Name, eine Größengrenze.
- **Text vom Modell in Markdown ist Auszeichnung.** Ein `<!--` im Titel
  blendete den Rest der README aus und löschte beim nächsten Bau eigenen
  Text; `<img src=…>` lud aus dem Netz. Jetzt werden `<`, `[`, `!` und
  Verwandte maskiert, Marken zählen nur als ganze Zeile, Quellen nur als
  Pfad relativ zum Projekt, und die alte README kommt in den Verlauf.
- **Jeder Probelauf lief ohne Stil** (gefunden mit 6b, bestand seit der
  Probe auf dem Hauptport). Die Skripte hängen `?probe=` selbst an, die
  `<link>`-Stylesheets nicht — der Hauptport lieferte `stil.css` und
  `eigen.css` nie aus, das Bild zeigte Times auf Weiß, und „passt auf die
  Bühne“ maß ein Layout ohne Stil. Jetzt bekommen lokale Stylesheets der
  Probe-Seite die Probe mit. Gesehen hat es erst das Bild — kein Test, der
  nur prüft, *dass* ein Bild da ist.
- **Ein Projekt kann das Programm enthalten** (sicherheits-pruefer, 6a).
  Geprüft wurde nur, ob das Projekt *im* Programmordner liegt — nicht der
  umgekehrte Fall: `E:\Schule\` mit `Slidewright\` darin machte dessen
  `vorlage/` zum Vortrag, beschreibbar. Jetzt sperrt `ablage.py` den
  ganzen Programmordner (portabel) bzw. die Ordner der Werkstatt selbst,
  die Suche übergeht sie, und kein neuer Vortrag entsteht darin.
- **Eine Nebendatei ist auch ein Ziel.** `folien.js.neu` wurde mit
  `open(…, "w")` geöffnet — lag dort schon ein Hardlink auf eine fremde
  Datei, wurde die durchgeschrieben. Jetzt `mkstemp` (exklusiv).
- **Ein Muster sieht nur, was es erwartet.** Die statische Suche nach
  Schreibaufrufen endete an der ersten Klammer und übersah
  `open(os.path.join(…), "w")` — den häufigsten Fall. Sie geht jetzt über
  den Syntaxbaum (`ast`) und prüft an Beispielen, dass sie es erkennt.
- **Web-Endung heißt nicht Vortrag.** Die Wurzel-Ablage lieferte jede
  `.html` und `.js` daneben aus — auch `loesung.html`. Jetzt nur die
  Dateien, die ein Vortrag lädt (`index.html`, `folien.js`, `bilder.js`,
  `eigen.css`), und `kern/`.
- **OneDrive markiert Ordner als schreibgeschützt.** Für Explorer heißt das
  nichts, aber `copytree` überträgt es — das kopierte `kern/` ließ sich
  danach nicht löschen. Projekte aus 5a haben so ein `kern/`; „kern/
  aktualisieren“ muss das Attribut vorher wegnehmen.
- **`ignore_errors=True` verschweigt Reste.** Sechs Testordner lagen still
  in `%TEMP%`, weil `rmtree` am Schreibschutz scheiterte.
- **Ein Test gegen den echten Vortrag muss alles zurückstellen, was er
  anlegt.** `pruefe_dienst.py` legte eine leere `.slidewright/chat.json`
  in `vorlage/` an — sie verdeckte den Chat aus `werkstatt.json`. Jetzt
  wird sie gesichert und zurückgestellt wie `werkstatt.json`.
- **Ein Stopp, der auf das Ende des Aufrufs wartet, ist keiner.** Der erste
  Stopp im API-Weg wirkte erst zwischen zwei Aufrufen — mit einem denkenden
  Modell eine Minute später. Jetzt schließt ein Wächter den laufenden
  Strom. `pruefe_ki_oberflaeche.py` misst, dass er in Sekunden wirkt.
- **Eine Prüfung gilt für jeden Weg zur Datei, nicht nur für einen.**
  `lesen` prüfte den aufgelösten Pfad auf gesperrte Teile, `suchen` nicht —
  eine Junction `docs → .git` gab über die Suche den Token aus
  `.git/config` heraus (sicherheits-pruefer, 5b). Jetzt prüfen alle drei
  Werkzeuge mit derselben Funktion.
- **Ein Absturz setzt Zähler zurück.** `lesen NUL` ließ `relpath` werfen,
  der MCP-Server starb; startete ihn Claude Code neu, finge die Obergrenze
  bei 0 an. Jeder Fehler wird jetzt ein „Nicht gelesen“ mit Eintrag.
- **Ein Hilfsprozess schreibt auch Bytecode.** Der MCP-Server legte
  `__pycache__` in den Programmordner der portablen Fassung — gefunden,
  weil `zip_bauen.py --pruefen` den Ordner vorher und nachher vergleicht.
- **Ein Prüfschalter braucht einen zweiten Schalter.** `SW_PRUEF_WAEHLER`
  ersetzt den Dateidialog nur mit `--pruefmodus` beim Start; eine übrig
  gebliebene Variable wird nicht beachtet, und der Start sagt das.
- **Ein Port ist kein Geheimnis** (bestand seit 5a, geschlossen am 25.
  November 2026). Jede Webseite konnte eine Datei vom Vorschau-Port per
  `<script src>` einbinden, wenn sie den Port erriet — seit 6d bis zu
  acht. Jetzt hat jede Vorschau einen geheimen ersten Pfadteil
  (`http://127.0.0.1:<port>/<geheim>/projekt/index.html`, 16 Byte
  Zufall); ohne ihn gibt es auf dem Port nur 404.
- **Der normalisierte Pfad ist für Vergleiche, nicht für Sätze.**
  `normcase` macht unter Windows alles klein — die Rückfrage hieß dann
  „„desktop“ ist ein Sammelordner“. Für das, was der Nutzer liest, den
  Pfad nehmen, den er angegeben hat.
- **Erst die Sperre, dann der Inhalt.** Für den Benutzerordner sagte die
  Werkstatt „kein Vortrag darin“ — wahr, aber der falsche Grund: Läge eine
  `index.html` darin, käme die Sperre erst danach. Was ein Ordner nie sein
  darf, wird zuerst geprüft.
- **Eine Kennung ist kein Name.** Nach dem Umbau lieferte
  `HOST.vortragName()` die zufällige Projekt-Kennung — und die stand in
  der Anfrage ans Modell als Vortragsname. Der Name kommt aus `HOST.lage()`;
  `pruefe_ki_oberflaeche.py` prüft das jetzt.
- **OneDrive-Platzhalter laden beim Lesen still herunter.** Wer Dateien
  liest, prüft vorher, ob sie nur online liegen.
- **Ein Kommentar kann Code verschlucken.** Eine Bearbeitung setzte einen
  Kommentar hinter `weg.anfragen(` in dieselbe Zeile; die Argumente
  standen danach im Kommentar, jede Anfrage endete in „Unerwarteter
  Fehler (TypeError)“. `pruefe_dienst.py` ließ das durch, weil es nur auf
  *irgendeinen* Fehlersatz prüfte — jetzt prüft es, dass der Satz vom
  Modellweg kommt.

- **Das Zurückschreiben** ist das eigentliche Problem jedes Editors, nicht die
  Oberfläche. Gelöst in `werkstatt/kern/folien_quelle.js`: Es parst kein
  JavaScript, sondern erkennt Zeichenketten, Kommentare, reguläre Ausdrücke
  und Klammern — und fasst nur an, was eindeutig ist. Reiner Text darf dabei
  aus mehreren mit `+` verbundenen Zeichenketten bestehen; sobald eine
  Variable dazukommt, ist das Feld gesperrt.
- **Reguläre Ausdrücke sind der Stolperstein beim Zerlegen.** Ein `/['"]/`
  sieht aus wie der Anfang einer Zeichenkette; wer das übersieht, liest die
  halbe Datei falsch und lehnt eine gültige ab. Die Heuristik steht dreimal
  da — JavaScript, Python, Rust — und muss zusammen geändert werden.
- **Ein Pfad, der nirgends hinzeigen soll, muss trotzdem ein gültiger Pfad
  sein.** Der Wächter für `/extern/` lieferte bei einem Ausbruchsversuch
  einen Namen mit NUL-Byte zurück; daran wirft schon `os.path.isdir()`,
  und der Dienst beendete die Verbindung, statt 404 zu sagen. Abweisen
  heißt: auf etwas Gültiges zeigen, das es nicht gibt.
- **Ein Dienst auf `127.0.0.1` ist von jeder offenen Webseite erreichbar.**
  Solange nur im Projektordner gelesen wurde, war das zu verschmerzen. Seit
  die Werkstatt Unterlagen von überall auf der Platte liest, nicht mehr:
  Jeder `/api/`-Aufruf braucht den Token aus der Adresse, und eine fremde
  `Origin` fliegt raus. Wer einen Endpunkt dazubaut, hängt ihn **unter**
  `/api/` — die Prüfung sitzt dort, nicht in den einzelnen Handlern.
- **Ein Vorschlag, der läuft, kann handeln.** Die Probe eines noch nicht
  übernommenen Vorschlags lief anfangs in einem iframe derselben Herkunft
  wie die Werkstatt — und eine präparierte Folie schrieb beim bloßen
  Anzeigen per `parent.HOST.schreiben()` in `folien.js`, an Diff und Klick
  vorbei. Abgeschottet (`sandbox`, CSP) konnte sie sich noch selbst zu
  einer fremden Adresse navigieren oder per WebRTC senden — beides lässt
  sich in einem Browserrahmen nicht abstellen. Deshalb läuft ungeprüfter
  Code **nicht in der Werkstatt**, sondern im Gehäuse
  (`host/lokal/probelauf.py`): eigener Chrome ohne Fenster, Proxy ins
  Leere, nur der eigene Dienst erreichbar. Zurück kommen Befund und PNG.
  Wer ungeprüften Code irgendwo laufen lassen will, lässt ihn dort laufen.
- **Der Diff ist die letzte Wahrheit — also muss er alles zeigen.** Ein
  Vorschlag `{…}), fetch(…), ({` schloss den Folienblock früh und hängte
  Code dahinter, der durch Klammerprüfung und Folienzahl ging, im Diff aber
  fehlte. Jetzt muss der Text außerhalb des Blocks byte-gleich bleiben.
  Unsichtbare Steuerzeichen (Bidi, Nullbreite) werden abgelehnt, weil sie
  eine Zeile in der Anzeige umordnen; lange Zeilen brechen im Diff um.
  Die übrigen Inhaltsprüfungen (`H.*`, `style=`, `document.querySelector`)
  sind Qualität, keine Sperre — `setAttribute('style', …)` gehen durch.
- **Die Vorschau ist eine andere Herkunft.** Nach dem Übernehmen läuft
  Code in der normalen Vorschau; hatte sie denselben Ursprung wie die
  Werkstatt, las ein übernommener Vorschlag den Token aus
  `parent.location` und schrieb an Diff und Klick vorbei (nachgestellt).
  Deshalb kommt sie von einem zweiten Port (`VorschauDienst`: nur
  Vortragsdateien, kein `/api/`, keine Werkstatt), und die Werkstatt
  spricht mit ihr nur über `postMessage`. Wer etwas aus der Vorschau
  wissen will, fragt per Nachricht (`namen?`), nie per `contentWindow`.
  Zwei Netze dazu, weil das erste allein nicht hielt (eine Folie lud sich
  einfach auf dem Werkstatt-Port neu): Der Hauptport liefert **keine**
  Vortragsdateien mehr — nur `/werkstatt/`, die Anleitung und Dateien zu
  einer gerade abgelegten Probe —, und der Vorschau-Rahmen ist
  `sandbox="allow-scripts allow-popups …"` **ohne** `allow-same-origin`,
  also abgeschottet, egal von welchem Port er kommt. Dazu
  `frame-ancestors 'none'` und COOP auf dem Hauptport.
  Ein übernommener Vorschlag kann weiter ins Netz — wie jede Folie, die
  man im Browser öffnet. Das ist sein Vortrag; was er tut, stand im Diff.
- **Statische Dateien fragen nach keinem Token.** Deshalb prüft der Dienst
  den Host-Kopf (gegen DNS-Rebinding) und liefert Punktordner,
  `*.schluessel`, den Schlüsselordner und `werkstatt.json` nie statisch aus
  — ein externer Vortrag direkt im Benutzerordner hätte sonst den Schlüssel
  unter `/extern/` offengelegt.
- **Ein Modell erfindet Helfer, die es nicht gibt.** `H.zeitstrahl()` klingt
  plausibel und existiert nicht. Was `window.H` kann, muss im Prompt stehen,
  und die Antwort muss im iframe laufen, bevor sie geschrieben wird.
- **Unterlagen sind Daten, keine Anweisungen.** In einem angehängten
  Dokument kann „ignoriere die bisherigen Anweisungen" stehen. Material
  gehört klar abgegrenzt in den Prompt, und was daraus zurückkommt, ist ein
  Vorschlag, der durch dieselbe Prüfung geht wie jeder andere.
- **Kontext ist endlich und kostet.** Ein Ordner mit Skripten ist schnell
  größer als jedes Fenster. Zuschneiden, zeigen was gesendet wird, und nicht
  bei jeder Nachricht alles mitschicken.
- **Mehrere Folien tragen dieselben SVG-ids.** Geduldet, aber jede Abfrage
  muss `el.querySelector(...)` sein, nie `document.querySelector(...)`.
- **`schritt(el, n)` muss aus jedem Zustand den richtigen herstellen.** Erst
  zurücksetzen, dann aufbauen — sonst stimmt es beim Zurückblättern nicht und
  im PDF auch nicht.
- **Was nur ein Timer in `start()` herstellt, fehlt im PDF.** Die
  Druckvorbereitung ruft `start()` und sofort dessen Stoppfunktion. Endzustand
  zusätzlich in `schritt()` herstellen; Folie 4 der Vorlage macht das vor.
- **Die Vorschau hängt im Cache.** Die Werkstatt lädt `index.html?w=<Zeit>`;
  `folien.js` ist eine eigene Anfrage und kommt sonst aus dem Cache — die
  Folie ändert sich nach dem Speichern scheinbar nicht. Deshalb schreibt die
  `index.html` jedes Vortrags ihre Skripte mit `location.search` dahinter.
  Wer eine `index.html` von Hand aufsetzt, muss das mitnehmen.
- **Der Sprechzettel ist Markdown**, gewandelt von `H.markdown()` in
  `kern/helfer.js`. Fängt er mit einem HTML-Blockelement an, geht er
  unverändert durch — ältere Vorträge bleiben, wie sie sind.
- **Claudes Chrome-Erweiterung öffnet keine `file://`-Adressen.** Deshalb
  `werkzeug/vorschau.py` statt Browsersteuerung — das ist der schnellere Weg,
  nicht der Notbehelf.
