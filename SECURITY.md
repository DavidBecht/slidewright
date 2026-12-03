# Sicherheit

Slidewright liest Unterlagen, die vertraulich sein können (Prüfungsangaben,
unveröffentlichte Messdaten), verwahrt einen API-Schlüssel und lässt Code
laufen, den ein Modell vorgeschlagen hat. Was das Projekt dabei verspricht,
steht in [CLAUDE.md](CLAUDE.md) unter *Die sieben harten Regeln*. Kurz:

- Der Schlüssel geht nur hinein — nie zurück in die Oberfläche, eine Datei
  im Projekt, ein Protokoll oder eine Fehlermeldung.
- Das Modell liest nur in Ordnern, denen du vertraust; jedes Lesen ist
  sofort zu sehen. Punktdateien, `*.pem`, `*.env`, `credentials*` … nie.
- Das Modell schreibt nie selbst: Vorschlag → Probelauf in einem
  abgeschotteten Chrome ohne Netz → Diff → Schnappschuss → dein Klick.
- Nichts verlässt den Rechner außer der Anfrage an den Modellweg, den du
  gewählt hast, und beim Start **einer** Anfrage an `api.github.com` nach
  einer neuen Fassung (abschaltbar in den Einstellungen; ohne Kennung).
  Kein Dienst von uns. GitHub selbst zählt, wie oft eine Release-Datei
  geladen wurde — das sieht der Projektverantwortliche, sonst wird nichts
  gezählt.

## Eine Lücke melden

Bitte **nicht** als öffentliches Issue. Stattdessen über
[*Report a vulnerability*](https://github.com/DavidBecht/slidewright/security/advisories/new)
(GitHub Private Vulnerability Reporting). Hilfreich: Fassung, Weg zum
Modell, Schritte zum Nachstellen, was erreichbar wird.

Es antwortet ein Mensch, meist innerhalb einer Woche. Slidewright ist ein
freies Projekt ohne bezahlte Betreuung; einen festen Zeitplan für Behebungen gibt es
nicht, aber Lücken gehen allem anderen vor.

## Unterstützte Fassungen

Nur die jeweils neueste. Eine neue Fassung ist ein neues Zip; die Werkstatt
bietet sie beim Start an.

## Releases prüfen

Jedes Release hat `SHA256SUMS.txt` und eine Signatur (Ed25519) zum Zip. Der
öffentliche Schlüssel steht in `host/lokal/update.py`; der private liegt
nur beim Projektverantwortlichen, mit Passphrase verschlüsselt — nie in
diesem Repository oder in CI. CI legt ein Release nur als Entwurf an;
signiert wird erst, wenn das Zip aus CI Byte für Byte dem lokal gebauten
gleicht.
