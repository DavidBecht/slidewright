# Slidewright Werkstatt als eigenständiges Programm

Dieselbe Oberfläche wie in VS Code, nur in einem eigenen Fenster — für alle,
die kein VS Code benutzen.

> **Stand: übersetzt noch nicht geprüft.** Auf dem Entwicklungsrechner ist
> kein Rust installiert, und einen Compiler-Toolchain nachts unbeaufsichtigt
> nachzuinstallieren war nicht angebracht. Der Quelltext ist vollständig und
> so geschrieben, dass `python host/tauri/bauen.py` ihn baut, sobald die
> Werkzeuge da sind — aber niemand hat den Compiler bisher darüber laufen
> lassen. Mit den ersten Fehlermeldungen ist zu rechnen.
>
> **Wer heute ein Fenster will, nimmt `host/lokal/werkstatt.py`.** Dieselbe
> Oberfläche, dieselben Funktionen, ohne Adresszeile — nur eben in einem
> Edge-Fenster statt in einem eigenen Programm, und ohne Installer.

## Bauen

Gebraucht wird:

| | |
| --- | --- |
| Rust | <https://rustup.rs> — `rustup-init.exe` |
| Build Tools | „Desktopentwicklung mit C++" aus den Visual Studio Build Tools; Rust braucht unter Windows einen Linker |
| WebView2 | auf Windows 10/11 bereits vorhanden |

Dann:

```bash
python host/tauri/bauen.py --pruefen   # nur übersetzen
python host/tauri/bauen.py --starten   # bauen und starten
python host/tauri/bauen.py             # Installer (msi und nsis)
```

Das Skript prüft vorher, ob Compiler und Linker da sind, und sagt sonst, was
fehlt. Es installiert **nichts** von selbst.

## Wie es aufgebaut ist

Der Rust-Teil ist absichtlich klein: ein winziger HTTP-Dienst auf
`127.0.0.1` und ein Fenster darauf. Mehr nicht.

Der Dienst macht genau das, was `host/lokal/werkstatt.py` macht — dieselben
Adressen, dieselben Schutzmaßnahmen:

- geschrieben wird ausschließlich die `folien.js` eines echten Vortrags
- vorher prüft `bilanz_stimmt()` die Klammern, sonst **400**
- geschrieben wird erst daneben, dann umbenannt: Ein Abbruch darf keine
  halbe Datei hinterlassen
- `..` und absolute Pfade in der Adresse führen ins Leere

Damit gibt es genau einen Weg zur Platte, und er sieht in allen drei
Gehäusen gleich aus.

**Kein npm, kein Bündler.** Die Oberfläche kommt aus `werkstatt/ui/` und
benutzt nur `fetch`. `withGlobalTauri` ist gesetzt, falls später doch
`window.__TAURI__` gebraucht wird.

`leer/` ist ein Platzhalter: Tauri verlangt beim Bauen einen Ordner mit einer
Oberfläche, obwohl das Fenster seine Seite vom eigenen Dienst lädt.

Die Symbole in `icons/` erzeugt `symbole_erzeugen.py` — ein gerundetes
Quadrat im Hausviolett, direkt aus Python geschrieben, damit auch dafür kein
Node nötig ist.

## Wenn es nicht übersetzt

Die wahrscheinlichsten Stellen, weil sie niemand gegen einen echten Compiler
gehalten hat:

1. **`tauri::WebviewWindowBuilder` / `tauri::WebviewUrl`** in `src/main.rs` —
   die Namen haben sich zwischen Tauri 1 und 2 verschoben.
2. **`tauri::Url`** — je nach Version heißt es `tauri::Url` oder es muss
   `url::Url` als eigene Abhängigkeit dazu.
3. **`tiny_http::Server::server_addr()`** — der Rückgabetyp hat sich in
   0.12 geändert; notfalls `.to_ip().unwrap().port()`.

Alles drei sind Einzeiler. Die Logik darunter — Pfadprüfung, Klammerbilanz,
Schreiben über eine Nebendatei — ist dieselbe wie in der Python-Fassung, und
die ist geprüft.
