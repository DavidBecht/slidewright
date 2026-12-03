# Mitmachen

Schön, dass du da bist. Slidewright ist frei (MIT), ohne Beitragsvereinbarung —
ein Patch braucht keinen Papierkram.

## Bevor du anfängst

- **[CLAUDE.md](CLAUDE.md)** ist die Produktsicht: wofür es da ist, die
  sieben harten Regeln, der Fahrplan. Wer etwas baut, liest sie zuerst — vor
  allem die Regeln zu Schreibweg, Lesen und `kern/`.
- Für eine größere Änderung lieber erst ein Issue: Passt sie zu den Regeln?
  „Frei positionierbare Kästen“ etwa passen bewusst nicht (Regel 4).
- Eine Sicherheitslücke bitte nach [SECURITY.md](SECURITY.md) melden, nicht
  als Issue.

## Entwickeln

```
git clone https://github.com/DavidBecht/slidewright
cd slidewright
python -m pip install anthropic pypdf
python host/lokal/werkstatt.py vorlage
```

Windows mit Edge oder Chrome. Kein Node, kein npm, kein Build — eine
Änderung in `werkstatt/ui/` ist nach dem Neuladen da.

## Prüfen

```
python werkzeug/pruefen.py          alle Prüfungen, mehrere zugleich, etwa 3 min
python werkzeug/js_pruefen.py       Syntax aller .js (ein fehlendes } macht die Seite weiß)
python werkzeug/vorschau.py vorlage --pruefen
```

Ob eine Prüfung bestanden hat, sagt ihr **Rückgabewert**, nicht eine grüne
Zeile. Zu jedem behobenen Fehler gehört ein Test, der ihn vorher gefunden
hätte. Wer die Oberfläche ändert, sieht sie sich als Bild an
(`werkzeug/werkstatt_bild.py`).

## Konventionen

- **Deutsch**, auch in Bezeichnern und Commit-Nachrichten.
- **`kern/`** landet in jedem veröffentlichten Vortrag und muss
  rückwärtskompatibel bleiben: nichts wegnehmen oder umbenennen.
  `werkstatt/test/pruefe_kern_kompat.py` passt darauf auf.
- **Abhängigkeiten nur freizügig** (MIT, BSD, Apache-2.0, PSF). Eine
  GPL-Bibliothek kommt nicht hinein.
- Keine Bilddateien in Folien — alles SVG im Code.

## Verhaltenskodex

Siehe [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
