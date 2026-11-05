# Slidewright Werkstatt als eigenständiges Programm

Dieselbe Oberfläche wie in VS Code, nur in einem eigenen Fenster — für alle,
die kein VS Code benutzen.

**Stand: gebaut und gelaufen.** Rust 1.99.1, GNU-Werkzeugkette, 4,4 MB.
Fenster steht, Dienst antwortet, DPI-bewusst. Ein **Installer** ist es noch
nicht — dafür fehlt die Tauri-CLI.

## Bauen

```bash
python host/tauri/bauen.py --pruefen   # nur übersetzen
python host/tauri/bauen.py --starten   # bauen und starten
python host/tauri/bauen.py             # Programm, mit Tauri-CLI auch Installer
```

Das Skript sucht sich die Werkzeugkette selbst und sagt sonst, was fehlt. Es
installiert **nichts** von selbst.

### Die zwei Wege zu einem Linker

Rust braucht unter Windows einen Linker. WebView2 ist auf Windows 10/11
ohnehin da.

| | Linker | Administrator | |
| --- | --- | --- | --- |
| **MSVC** | Visual Studio Build Tools, „Desktopentwicklung mit C++" | **ja** | der von Tauri empfohlene Weg |
| **GNU** | MinGW-w64 | nein | läuft, mit den zwei Fußnoten unten |

Ohne Administratorrechte:

```powershell
winget install Rustlang.Rustup
winget install BrechtSanders.WinLibs.POSIX.MSVCRT --scope user
rustup toolchain install stable-x86_64-pc-windows-gnu
```

Die **MSVCRT**-Variante von WinLibs, nicht UCRT: Rusts Ziel
`x86_64-pc-windows-gnu` bindet gegen `msvcrt.dll`. Rustup bringt zwar die
Importbibliotheken mit, aber weder `dlltool` noch `windres` — ohne MinGW
bricht der Bau nach Minuten ab.

Mit Administrator, für den MSVC-Weg:

```powershell
winget install Microsoft.VisualStudio.2022.BuildTools --override `
  "--quiet --wait --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
```

Ein installiertes Visual Studio allein genügt nicht — die C++-Arbeitslast
muss dabei sein. `bauen.py` fragt deshalb `vswhere` nach genau dem Baustein
`VC.Tools.x86.x64` und nicht danach, ob es den Ordner gibt.

### Zwei Fußnoten zum GNU-Weg

**Der Bauordner darf kein Leerzeichen enthalten.** `windres` reicht den Pfad
unzitiert an gcc weiter; aus `OneDrive - HTL-Rankweil` wird dort die
unbekannte Option `-\`, und `tauri-build` bricht ab. `bauen.py` erkennt das
und setzt `CARGO_TARGET_DIR` auf einen Ordner im Temp-Verzeichnis — es sagt
beim Bauen, wohin.

**Das Anwendungsmanifest von Tauri fällt weg.** Der Linker meldet `.rsrc
merge failure: multiple non-default manifests`, und das Standardmanifest von
MinGW gewinnt; nachgesehen mit `FindResource(RT_MANIFEST)` — in der fertigen
`.exe` steht nur noch die Common-Controls-Zeile. Damit wäre das Fenster
nicht DPI-bewusst und am HiDPI-Bildschirm unscharf, ausgerechnet bei einem
Werkzeug für Präsentationen. `main()` ruft deshalb selbst
`SetProcessDpiAwarenessContext(PER_MONITOR_V2)`, bevor das erste Fenster
entsteht. Nachgemessen am laufenden Prozess mit `GetProcessDpiAwareness`:
`PER_MONITOR_DPI_AWARE`. Beim MSVC-Weg schadet der Aufruf nichts — er
scheitert dann einfach, weil das Manifest es schon gesagt hat.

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

## Was beim ersten Bau geprüft wurde

Gebaut gegen Tauri 2.12.5, tao 0.37.2, webview2-com 0.39.1, tiny_http 0.12.
Die drei Stellen, auf die hier früher als wahrscheinliche Fehlerquellen
hingewiesen wurde — `WebviewWindowBuilder`/`WebviewUrl`, `tauri::Url`,
`tiny_http::Server::server_addr()` — haben unverändert übersetzt.

Nachgewiesen am laufenden Programm, nicht nur am Exitcode:

| | |
| --- | --- |
| Prozess lebt nach 6 s | Fenstertitel „Slidewright Werkstatt - vorlage" |
| Dienst antwortet | `GET /api/folien?vortrag=vorlage` → **200**, 15791 Zeichen |
| Oberfläche kommt | `GET /werkstatt/ui/index.html` → **200** |
| DPI | `GetProcessDpiAwareness` → `PER_MONITOR_DPI_AWARE` |

Was noch aussteht: der **Installer**. `cargo install tauri-cli --version ^2`,
dann `bauen.py` noch einmal — dann entstehen `.msi` und `.exe`-Setup. Und
der Bau gegen **MSVC** ist noch nie gelaufen; erst der zeigt, ob die beiden
Fußnoten oben wirklich nur den GNU-Weg betreffen.
