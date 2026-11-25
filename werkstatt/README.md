# Die Werkstatt

Der Editor: Live-Vorschau, Folienliste, Textfelder, Sprechzettel — neben dem
Code, nicht statt ihm.

```
werkstatt/
  kern/folien_quelle.js   liest und ändert folien.js
  ki/ki.js                baut die Anfrage ans Modell, prüft die Antwort
  ui/                     die Oberfläche, kennt ihr Gehäuse nicht
  test/                   Prüfstand: test.html für den Parser,
                          fern.html für die Fernsteuerung,
                          pruefe_ki_oberflaeche.py für die KI-Schleife
                          durch die echte Oberfläche (nachbau/ ist das
                          nachgebaute SDK dafür)
```

Die Oberfläche steht **einmal** in `ui/index.html`. Das VS-Code-Gehäuse
liest den Rumpf daraus und baut nur das Drumherum — CSP, Nonce, Adressen —
selbst. Es gibt keine zweite Fassung, die veralten könnte.

## Element wählen

*Element wählen* schaltet die Vorschau um: Zeigen umrandet, was ein Klick
treffen würde, Klicken hält es fest. Beides steht rechts oben unter
**Auswahl** — nicht als Einblendung, die wieder verschwindet. *Im Code*
schlägt die Folie im Editor auf.

Das Umranden ist keine Zierde: Welcher Kasten getroffen wird, sieht man
einer Folie nicht an. Karten liegen ineinander, SVG-Gruppen decken sich.

## Unterlagen und Vorlagen

Unter der Folienliste, nur im lokalen Gehäuse. **Unterlagen** sind das
Material, aus dem der Vortrag entsteht — ein Ordner oder eine einzelne
Datei, ausgewählt über den Dialog des Betriebssystems, weil der Browser
echte Pfade nicht erfahren darf. **Vorlagen** sind andere Vorträge, die als
Vorbild dienen.

Jede Zeile zeigt, wie viele Dateien und wie viele **Zeichen** dahinter
stehen; der Haken entscheidet, was mitgeschickt würde. Die Summe steht oben
in der Leiste.

**Das ist kein Schmuck, sondern harte Regel 6:** Vor dem Senden steht auf
dem Bildschirm, was gesendet wird. Die Zahl ist deshalb da, bevor es
überhaupt ein Modell gibt, das etwas senden könnte. Zwei Ordner sind schnell
70 000 Zeichen — das sieht man lieber vorher als auf der Abrechnung.

Gespeichert wird in `<vortrag>/werkstatt.json`: keine Geheimnisse, Pfade
unter der Wurzel werden relativ abgelegt, die Datei darf eingecheckt werden.
Was nicht mehr am angegebenen Ort liegt, wird rot angezeigt und nicht
stillschweigend übergangen.

## Verlauf — der Weg zurück

**Vor jedem Schreiben** legt das Gehäuse den alten Stand weg, in
`<vortrag>/.slidewright/verlauf/`. Der Knopf *Verlauf* zeigt die Liste, zu
jedem Eintrag den Unterschied zum Jetzt, und stellt ihn auf Knopfdruck
wieder her.

In VS Code besorgt das Strg+Z. Im eigenen Fenster gab es nichts dergleichen
— und harte Regel 7 verlangt, dass jede Modelländerung umkehrbar ist. Das
Netz gehört vor den ersten Modellaufruf, nicht danach.

Wiederhergestellt wird über **denselben** Schreibweg wie alles andere, mit
Klammerprüfung und Nebendatei. Ein Zurücknehmen ist damit selbst wieder
zurücknehmbar. Aufgehoben werden die letzten 40; ein Schreiben, das nichts
ändert, legt nichts weg.

Die Diff-Darstellung ist bewusst allgemein gehalten — dieselbe wird die
Änderungskarte des Chats benutzen.

## Der API-Schlüssel

Oben in der Leiste, eingetragen über ein Feld in der Oberfläche. Er gehört
dem Nutzer und bleibt auf dem Rechner:

```
Windows        %APPDATA%\Slidewright\anthropic.schluessel
Linux, macOS   ~/.config/slidewright/anthropic.schluessel
```

Nie im Projekt, nie in einem Vortrag. Ist `ANTHROPIC_API_KEY` gesetzt,
gewinnt sie — und das Feld sagt es dazu, sonst trägt jemand einen Schlüssel
ein und wundert sich, warum ein anderer benutzt wird.

**Die Richtung ist das Entscheidende.** Eintragen heißt: einmal vom Browser
zum Gehäuse, über 127.0.0.1 und mit Token. Zurück kommt nie der Wert,
sondern nur, ob einer da ist, woher er kommt und seine letzten vier Zeichen
— genug, um zwei Schlüssel auseinanderzuhalten, zu wenig, um etwas damit
anzufangen. `pruefe_dienst.py` trägt dafür einen erfundenen Schlüssel ein
und sucht ihn danach in jeder Antwort.

Ohne Schlüssel läuft **alles außer dem Chat**.

## Der Chat — eine Folie ändern lassen

Fahrplan Schritt 3, eng gehalten: **genau die aktuelle Folie**, nicht der
ganze Vortrag. Der Weg einer Frage:

1. **Was hinausginge, steht unter der Eingabe**, bevor gesendet wird:
   Modell, Anleitung, Gliederung, Dateikopf, Folie, Auswahl, Wunsch — je
   mit Zeichen; zusammen ergeben sie genau die Nachricht. Beim Senden wird
   die Zeile aus genau der Anfrage gesetzt, die hinausgeht. Die Abschnitte
   tragen eine je Anfrage neu gewürfelte Kennung im Namen, damit ein
   Folientext keinen Abschnitt fälschen kann.
   Unterlagen gehen in diesem Schritt nicht mit, und das steht auch da.
   Gebaut wird die Anfrage in `ki/ki.js`; was dort entsteht, ist genau das,
   was die Zeile zählt.
2. **Das Gehäuse schickt** (`host/lokal/ki.py`, der einzige Netzaufruf):
   `claude-opus-5-5`, adaptives Denken, Antwort als JSON nach Schema
   `{antwort, folie}`. Ein erzwungener Werkzeugaufruf ginge auf diesem
   Modell nicht (400), das Schema ist der direkte Weg zu fester Form.
3. **Die Antwort wird geprüft**, bevor sie als Vorschlag erscheint:
   Klammern, Folienzahl, keine erfundenen Helfer (`H.*` und `BILD.*` gegen
   das, was die laufende Seite wirklich hat), keine neuen `style`-Attribute,
   kein `document.querySelector`. Neue Zahlen im Text sperren nicht, werden
   aber genannt (Regel 5).
4. **Der Probelauf**: Der Vorschlag läuft als ungeschriebene Fassung
   (`HOST.probe`) — **nicht in der Werkstatt**, sondern im Gehäuse, in
   einem eigenen Chrome ohne Fenster, dessen Proxy ins Leere zeigt
   (`host/lokal/probelauf.py`). Nur der eigene Dienst ist erreichbar; kein
   `fetch`, keine Navigation, kein WebRTC kommt hinaus. Zurück kommen der
   Befund der Engine (`?pruefen`) und ein PNG der Folie. Wirft der
   Vorschlag, bleibt *Übernehmen* gesperrt, und die Karte zeigt die
   Meldung mit Folie und Stelle. Der Befund ist eine Selbstauskunft der
   Folienseite und heißt deshalb *Probelauf*, nicht *geprüft*. Die letzte
   Wahrheit ist der Diff, und der muss alles zeigen: Ein Vorschlag, der
   außerhalb seines Folienblocks etwas ändert oder unsichtbare
   Steuerzeichen enthält, wird abgelehnt.
5. **Die Karte**: Satz des Modells, Befund, die Folie klein im Endzustand,
   der Diff — und *Übernehmen* / *Verwerfen*. Übernehmen geht durch
   denselben Schreibweg wie eine Änderung von Hand, mit Schnappschuss
   (Grund `ki`). Hat sich die Datei seit der Frage geändert, wird nicht
   geschrieben.

**Rückfragen**: Die letzten drei Wechsel zur selben Folie — Wunsch,
Antwort, ob übernommen oder verworfen — gehen als `<bisher>` mit und stehen
in der Sendezeile. So hat „kürzer" einen Bezug.

**Der Chatverlauf** liegt in `<vortrag>/werkstatt.json` (`chat`: je Runde
Folie, Wunsch, Antwort, Ergebnis, Zeit; höchstens 200) und wird beim
Öffnen geladen — als Text, nicht als Karte: Ein Vorschlag von gestern
lässt sich nicht mehr übernehmen, er passt womöglich nicht mehr zur Datei.
Diffs und Folienquelltext stehen dort nicht. Speichert die Oberfläche die
Unterlagen, bleibt der Chat stehen (`HOST.chatLesen`, `HOST.chatSchreiben`).

**Die Vorschau hat eine andere Herkunft** als die Werkstatt: Sie kommt
vom zweiten Port des Dienstes, der nur Vortragsdateien ausliefert, und
ihr Rahmen ist abgeschottet (`sandbox` ohne `allow-same-origin`). Der
Hauptport liefert umgekehrt keine Vortragsdateien. So erreicht ein
übernommener Vorschlag weder Token noch Schreibweg. Die
Werkstatt spricht mit ihr nur über Nachrichten; was `H` und `BILD` können,
erfährt sie mit `{sw:'namen?'}`.

Ohne Paket `anthropic` oder ohne Schlüssel sagt die Sendezeile, was fehlt;
alles andere läuft weiter. `host/lokal/pruefe_ki.py` prüft `ki.py` gegen
ein nachgebautes SDK — ohne Netz, ohne Kosten.

## Sprechzettel

Unter der Folie, wie in PowerPoint, mit **N** oder dem Knopf umschaltbar.
Gesetzt wird er im Vortrag selbst (`H.markdown()`) und fertig an die
Werkstatt geschickt — die Oberfläche kennt keinen Markdown-Wandler.
Geändert wird er rechts im Feld *Sprechzettel*, als Markdown.

## Drei Gehäuse, eine Oberfläche

| Gehäuse | starten | Stand |
| --- | --- | --- |
| **VS Code** | `python host/vscode/bauen.py`, dann *Slidewright: Werkstatt öffnen* | läuft |
| **lokal** | `python host/lokal/werkstatt.py <vortrag>` | läuft |
| **Tauri** | `python host/tauri/bauen.py` | läuft; Installer fehlt noch |

Das lokale Gehäuse öffnet die Werkstatt in einer **Hülle mit Reitern**
(`ui/huelle.html`, Fahrplan 6d): ein Rahmen je offenem Vortrag, jeder die
ganze `index.html` mit `?eingebettet=1`. Die Hülle kennt nur die Reiter
(`/api/reiter`); mit den Rahmen spricht sie per `postMessage`, nur mit
derselben Herkunft. Ohne `eingebettet` läuft `index.html` wie immer —
so laden sie die eingefrorenen Gehäuse und die Prüfungen.

`ui/werkstatt.js` weiß nicht, wo es läuft. Alles Äußere geht durch
`window.HOST`:

```js
HOST.name           'vscode' | 'lokal' | 'tauri'
HOST.vortragName()  Anzeigename
HOST.vorschauUrl()  Adresse der index.html des Vortrags
HOST.lesen()        -> Promise<string>   Inhalt von folien.js
HOST.schreiben(t)   -> Promise<void>     folien.js schreiben
HOST.dunkel()       -> bool              dunkles Thema?        (freiwillig)
HOST.beiAenderung(f) f rufen, wenn die Datei von außen geändert wurde
HOST.imCodeOeffnen(stelle)  im Editor aufschlagen              (freiwillig)

HOST.unterlagenLesen()       -> Promise<Bestand>   (freiwillig; das lokale Gehaeuse hat es seit 6a nicht mehr:
                                                    Unterlagen sind das Projekt)
HOST.unterlagenSchreiben(d)  -> Promise<Bestand>               (freiwillig)
HOST.waehlen('ordner'|'datei') -> Promise<string|null>         (freiwillig)
HOST.schluesselStand()       -> Promise<Stand>                 (freiwillig)
HOST.schluesselSetzen(wert)  -> Promise<Stand>                 (freiwillig)
HOST.schluesselLoeschen()    -> Promise<Stand>                 (freiwillig)
HOST.lage()                  -> Promise<{vortrag,name,projekt,projektordner,ordner,vorschau}> (freiwillig)
                                name = Vortrag, projekt = Projekt, ordner = Ablage
HOST.projekte()              -> Promise<{offen:{name,ordner,vortrag,vortrag_name,vortraege},liste}> (freiwillig)
HOST.projektTun({tun,…})     -> Promise<{adresse}|{rueckfrage,pfad}|{fehler}|…> (freiwillig)
                                tun: oeffnen, neu (leerer Ordner), vergessen,
                                     vortrag_oeffnen {rel}, vortrag_neu {rel}
HOST.verlauf()               -> Promise<Eintraege>             (freiwillig)
HOST.verlaufUnterschied(m)   -> Promise<diff-Zeilen>           (freiwillig)
HOST.verlaufZurueck(m)       -> Promise<Eintraege>             (freiwillig)
HOST.kiStand()               -> Promise<{paket,schluessel,modell,ziel?,abo_hinweis?,weg?,wege?}> (freiwillig)
HOST.kiWeg('api'|'abo')      -> Promise<Stand>   Weg zum Modell umstellen (freiwillig)
HOST.bauLesen() / bauSichern(nr, stand|null)  Zwischenstand eines Baus (freiwillig, 6b)
HOST.readmeLesen() / readmeSchreiben(text)   README.md der Ablage (freiwillig, 6b)
HOST.einstellungen()         -> Promise<{lesen_anfrage,lesen_bau,min,max}>  Obergrenzen, null = keine (freiwillig)
HOST.einstellungenSetzen(d)  -> Promise<dasselbe>  nur genannte Felder (freiwillig)
HOST.kiRunde({system,nachricht,schema,lesen,obergrenze}) -> Promise<{runde}>  im Hintergrund (freiwillig)
HOST.kiRundeStand(runde, ab) -> Promise<{ereignisse,fertig,ergebnis?}>  wartet bis 8 s (freiwillig)
HOST.kiStopp(runde)          -> Promise<{ok}>   Runde anhalten (freiwillig)
HOST.exportieren()           -> Promise<{ok,name,html,bytes,eingebettet,entfernt}> Vortrag als eine Datei (freiwillig)
HOST.aboStand()              -> Promise<{angemeldet,art,ablauf,laeuft,lesbar}> Claude Code (freiwillig)
HOST.aboTun('anmelden'|'abmelden') -> Promise<Stand>  Anmeldung im Browser anstossen (freiwillig)
HOST.ki({system,nachricht,schema}) -> Promise<{ok, antwort|fehler}> (freiwillig)
HOST.probe(text, folie)      -> Promise<{befunde,fehler,bild}> Probelauf (freiwillig)
HOST.chatLesen()             -> Promise<Runden>                (freiwillig)
HOST.chatSchreiben(runden)   -> Promise<Runden>                (freiwillig)
```

**Freiwillig heißt: die Oberfläche fragt vorher.** Fehlt eine dieser
Funktionen, blendet sie den Bereich aus, statt zu scheitern — nur so dürfen
`vscode` und `tauri` eingefroren bleiben, ohne kaputtzugehen.

Jedes Gehäuse liefert sein eigenes `host.js` unter `/werkstatt/ui/host.js`
aus. Ein neues Gehäuse ist diese eine Datei plus das, was dahinter liegt.

## Was sie ändern darf

Felder, die im Quelltext **reiner Text** sind: `kicker`, `titel`, `lead`,
`fuss`, `notizen`, `material`, `kurz`, `klasse`, `akt`.

Reiner Text heißt: eine Zeichenkette — oder mehrere, nur mit `+` aneinander
gehängt. Ein langer Sprechzettel steht im Quelltext immer so da, und ihn
deswegen zu sperren wäre unsinnig; zusammengesetzt ist er nur wegen des
Zeilenumbruchs. Beim Zurückschreiben bricht die Werkstatt ihn wieder um,
damit die Datei lesbar bleibt.

Sobald etwas anderes als Text dabei ist — `'Seite ' + n`, eine Schablone,
ein Funktionsaufruf — wird der Wert angezeigt und als *nur im Code änderbar*
gekennzeichnet. Geraten wird nicht: lieber eine Funktion weniger als eine
zerstörte Datei.

Dazu: Folien umsortieren. Kommentarköpfe zwischen den Folien bleiben dabei
stehen; ob ein Kommentar zur Folie darunter gehört oder einen Abschnitt
überschreibt, lässt sich nicht entscheiden.

Alles andere — Inhalt, Zeichnungen, Animationen, Schritte — gehört in
`folien.js`. Das ist Absicht und steht als harte Regel 4 in `CLAUDE.md`:
**Der Editor bearbeitet Struktur, keine Pixel.**

## Drei Netze gegen die weiße Seite

Ein fehlendes `}` macht die Folienseite weiß, **ohne** Meldung in der
Konsole. Deshalb wird dieselbe Prüfung dreimal gemacht, in drei Sprachen:

1. `FQ.pruefen()` in der Oberfläche, vor dem Absenden
2. `bilanz_stimmt()` im Gehäuse, vor dem Schreiben (Python und Rust)
3. geschrieben wird erst eine Nebendatei, dann umbenannt

Dazu kommt in VS Code: Geschrieben wird über `WorkspaceEdit`, also greift
**Strg+Z** und die Änderung erscheint im git-Vergleich wie jede andere.

## Prüfen

```bash
python host/lokal/pruefe_verlauf.py                   # Verlauf, reines Python
python werkstatt/test/pruefe.py                       # Vorlage
python werkstatt/test/pruefe.py ../pfad/zu/folien.js  # und weitere
python host/lokal/pruefe_unterlagen.py                # Unterlagen, reines Python
python host/lokal/pruefe_dienst.py                    # der laufende Dienst
python werkstatt/test/pruefe_gehaeuse.py              # ein armes Gehäuse
python werkstatt/test/pruefe_reiter.py                # mehrere Vorträge als Reiter
```

**202 Prüfungen** insgesamt.

- **`pruefe_unterlagen.py`** — Einstellungen lesen und schreiben, Pfade
  kürzen und auffüllen, Textdateien finden, Zeichen zählen, Deckel bei zu
  großen und zu vielen Dateien. Reines Python, läuft in einem
  Wegwerfordner.
- **`pruefe_dienst.py`** — startet den Dienst und spricht über HTTP mit
  ihm: Token, fremde Herkunft, Unterlagen, Schreibweg. Stellt `folien.js`
  und `werkstatt.json` hinterher byte-genau wieder her, auch wenn ein Test
  unterwegs scheitert.
- **`pruefe_gehaeuse.py`** — baut ein Gehäuse mit dem Pflichtteil der
  Schnittstelle und *ohne* alles Freiwillige, und sieht nach, ob die
  Oberfläche trotzdem durchläuft. Das ist die Prüfung, die `vscode` und
  `tauri` am Leben hält, solange sie eingefroren sind.

Dazu 84 Prüfungen im Browser, in zwei Durchgängen:

- **`test.html`** — Blockgrenzen, Felder lesen und setzen, mehrzeilige
  Sprechzettel hin und zurück, Umsortieren, zusammengesetzte Werte,
  Maskierungen, Klammern und `push`-Aufrufe in Zeichenketten und
  Kommentaren, reguläre Ausdrücke, kaputte Eingaben, `H.markdown()`.
- **`fern.html`** — das Nachrichtenprotokoll von `kern/vortrag.js`: Die
  Vorlage läuft in einem iframe, der Prüflauf bewegt einen echten
  Mauszeiger darin und sieht nach, ob Umranden, Auswählen und das
  Aufräumen danach stimmen.

Beides läuft im headless Chrome, weil es auf diesem Rechner kein Node gibt —
das Ergebnis landet im DOM und wird per `--dump-dom` zurückgelesen.

Syntax aller `.js`-Dateien:

```bash
python werkzeug/js_pruefen.py
```

Das benutzt das Node, das in VS Code steckt (`ELECTRON_RUN_AS_NODE=1`) —
genauer als Klammern zählen und ohne Installation.
