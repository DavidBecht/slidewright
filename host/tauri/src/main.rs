// Slidewright Werkstatt - Gehaeuse "tauri".
//
// Aufbau wie beim lokalen Gehaeuse: ein winziger HTTP-Dienst auf 127.0.0.1
// bedient die Oberflaeche, und nur dieser Dienst fasst die Platte an. Das
// Fenster ist eine WebView darauf.
//
// Warum nicht das Asset-Protokoll? Weil die Oberflaeche den Vortrag in einem
// iframe zeigt und der jede Menge eigener Dateien nachlaedt. Ueber HTTP
// loest sich das von selbst, und es bleibt genau ein Weg zur Platte, den man
// pruefen kann - derselbe wie in host/lokal/werkstatt.py.
//
// Ohne npm: tauri.conf.json setzt withGlobalTauri, die Oberflaeche braucht
// aber ohnehin nur fetch().

#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::fs;
use std::path::{Component, Path, PathBuf};
use std::thread;

/// Die Slidewright-Wurzel: der Ordner mit kern/ und werkstatt/.
/// Erst das Arbeitsverzeichnis, dann aufwaerts vom Programm aus.
fn wurzel_finden() -> Option<PathBuf> {
    let passt = |p: &Path| p.join("kern").is_dir() && p.join("werkstatt").is_dir();

    if let Ok(hier) = std::env::current_dir() {
        let mut p = hier.as_path();
        loop {
            if passt(p) {
                return Some(p.to_path_buf());
            }
            match p.parent() {
                Some(eltern) => p = eltern,
                None => break,
            }
        }
    }
    if let Ok(exe) = std::env::current_exe() {
        let mut p = exe.as_path();
        while let Some(eltern) = p.parent() {
            if passt(eltern) {
                return Some(eltern.to_path_buf());
            }
            p = eltern;
        }
    }
    None
}

/// Jeder Unterordner mit index.html ist ein Vortrag.
fn vortraege(wurzel: &Path) -> Vec<String> {
    let versteckt = ["kern", "werkstatt", "host", "werkzeug", "docs", ".git"];
    let mut aus: Vec<String> = Vec::new();
    if let Ok(eintraege) = fs::read_dir(wurzel) {
        for e in eintraege.flatten() {
            let name = e.file_name().to_string_lossy().to_string();
            if versteckt.contains(&name.as_str()) || name.starts_with('.') {
                continue;
            }
            if e.path().join("index.html").is_file() {
                aus.push(name);
            }
        }
    }
    aus.sort();
    aus
}

/// Wandelt einen Pfad aus der Adresse in einen Pfad unter der Wurzel - oder
/// in nichts. Kein .., keine absoluten Pfade, keine Laufwerksangaben.
fn sicherer_pfad(wurzel: &Path, roh: &str) -> Option<PathBuf> {
    let ohne_frage = roh.split('?').next().unwrap_or("");
    let entschluesselt = prozent_zurueck(ohne_frage);
    let mut ziel = wurzel.to_path_buf();
    for teil in Path::new(entschluesselt.trim_start_matches('/')).components() {
        match teil {
            Component::Normal(t) => ziel.push(t),
            _ => return None,
        }
    }
    if ziel.starts_with(wurzel) {
        Some(ziel)
    } else {
        None
    }
}

fn prozent_zurueck(s: &str) -> String {
    let bytes = s.as_bytes();
    let mut aus: Vec<u8> = Vec::with_capacity(bytes.len());
    let mut i = 0;
    while i < bytes.len() {
        if bytes[i] == b'%' && i + 2 < bytes.len() {
            let hex = std::str::from_utf8(&bytes[i + 1..i + 3]).unwrap_or("");
            if let Ok(b) = u8::from_str_radix(hex, 16) {
                aus.push(b);
                i += 3;
                continue;
            }
        }
        aus.push(bytes[i]);
        i += 1;
    }
    String::from_utf8_lossy(&aus).to_string()
}

fn frage_wert(url: &str, name: &str) -> Option<String> {
    let frage = url.split_once('?')?.1;
    for paar in frage.split('&') {
        if let Some((k, v)) = paar.split_once('=') {
            if k == name {
                return Some(prozent_zurueck(v));
            }
        }
    }
    None
}

fn typ_zu(pfad: &Path) -> &'static str {
    match pfad.extension().and_then(|e| e.to_str()).unwrap_or("") {
        "html" => "text/html; charset=utf-8",
        "js" => "application/javascript; charset=utf-8",
        "css" => "text/css; charset=utf-8",
        "json" => "application/json; charset=utf-8",
        "svg" => "image/svg+xml",
        "png" => "image/png",
        "woff2" => "font/woff2",
        _ => "application/octet-stream",
    }
}

fn kopf(name: &str, wert: &str) -> tiny_http::Header {
    tiny_http::Header::from_bytes(name.as_bytes(), wert.as_bytes()).unwrap()
}

/// Dieselbe Pruefung wie in der Oberflaeche und im Python-Gehaeuse:
/// Zeichenketten, Kommentare und regulaere Ausdruecke raus, dann Klammern
/// zaehlen. Ein fehlendes } macht die Folienseite weiss, ohne Meldung.
fn bilanz_stimmt(text: &str) -> bool {
    const VOR_REGEX: &str = "(,=:[!&|?{};+-*%<>~^";
    let z: Vec<char> = text.chars().collect();
    let mut code: Vec<char> = Vec::new();
    let mut i = 0usize;

    let regex_hier = |code: &Vec<char>| -> bool {
        let mut j = code.len();
        while j > 0 && code[j - 1].is_whitespace() {
            j -= 1;
        }
        if j == 0 {
            return true;
        }
        let c = code[j - 1];
        if VOR_REGEX.contains(c) {
            return true;
        }
        if c.is_alphanumeric() || c == '_' || c == '$' {
            let von = j.saturating_sub(12);
            let wort: String = code[von..j].iter().collect();
            for s in [
                "return", "typeof", "instanceof", "in", "of", "case", "do", "else", "void",
                "delete", "new",
            ] {
                if wort.ends_with(s) {
                    return true;
                }
            }
        }
        false
    };

    while i < z.len() {
        let c = z[i];
        let c2 = if i + 1 < z.len() { z[i + 1] } else { '\0' };
        if c == '/' && c2 == '/' {
            while i < z.len() && z[i] != '\n' {
                i += 1;
            }
        } else if c == '/' && c2 == '*' {
            i += 2;
            while i + 1 < z.len() && !(z[i] == '*' && z[i + 1] == '/') {
                i += 1;
            }
            i += 2;
        } else if c == '/' && regex_hier(&code) {
            i += 1;
            let mut klasse = false;
            while i < z.len() {
                match z[i] {
                    '\\' => i += 1,
                    '[' => klasse = true,
                    ']' => klasse = false,
                    '/' if !klasse => {
                        i += 1;
                        break;
                    }
                    '\n' => break,
                    _ => {}
                }
                i += 1;
            }
            while i < z.len() && "gimsuy".contains(z[i]) {
                i += 1;
            }
        } else if c == '"' || c == '\'' || c == '`' {
            i += 1;
            while i < z.len() && z[i] != c {
                i += if z[i] == '\\' { 2 } else { 1 };
            }
            i += 1;
        } else {
            code.push(c);
            i += 1;
        }
    }

    let mut stapel: Vec<char> = Vec::new();
    for c in code {
        match c {
            '(' | '{' | '[' => stapel.push(c),
            ')' => {
                if stapel.pop() != Some('(') {
                    return false;
                }
            }
            '}' => {
                if stapel.pop() != Some('{') {
                    return false;
                }
            }
            ']' => {
                if stapel.pop() != Some('[') {
                    return false;
                }
            }
            _ => {}
        }
    }
    stapel.is_empty()
}

/// Nur die folien.js eines echten Vortrags, nie etwas anderes.
fn folien_pfad(wurzel: &Path, vortrag: &str) -> Option<PathBuf> {
    if !vortraege(wurzel).iter().any(|v| v == vortrag) {
        return None;
    }
    Some(wurzel.join(vortrag).join("folien.js"))
}

fn dienst_starten(wurzel: PathBuf) -> std::io::Result<u16> {
    let server = tiny_http::Server::http("127.0.0.1:0")
        .map_err(|e| std::io::Error::new(std::io::ErrorKind::Other, e.to_string()))?;
    let port = server.server_addr().to_ip().map(|a| a.port()).unwrap_or(0);

    thread::spawn(move || {
        for mut anfrage in server.incoming_requests() {
            let url = anfrage.url().to_string();
            let pfad = url.split('?').next().unwrap_or("").to_string();
            let methode = anfrage.method().as_str().to_string();

            // Das Gehaeuse liefert sein eigenes host.js an die Oberflaeche
            if pfad == "/werkstatt/ui/host.js" {
                let eigen = wurzel.join("host").join("tauri").join("host.js");
                let daten = fs::read(&eigen).unwrap_or_default();
                let _ = anfrage.respond(
                    tiny_http::Response::from_data(daten)
                        .with_header(kopf("Content-Type", typ_zu(&eigen)))
                        .with_header(kopf("Cache-Control", "no-store")),
                );
                continue;
            }

            if pfad == "/api/folien" {
                let vortrag = frage_wert(&url, "vortrag").unwrap_or_default();
                let ziel = folien_pfad(&wurzel, &vortrag);

                if methode == "GET" {
                    let antwort = match ziel.and_then(|p| fs::read(p).ok()) {
                        Some(d) => tiny_http::Response::from_data(d)
                            .with_header(kopf("Content-Type", "text/plain; charset=utf-8"))
                            .with_header(kopf("Cache-Control", "no-store")),
                        None => tiny_http::Response::from_string("Unbekannter Vortrag.")
                            .with_status_code(400),
                    };
                    let _ = anfrage.respond(antwort);
                    continue;
                }

                if methode == "POST" {
                    let mut text = String::new();
                    let _ = anfrage.as_reader().read_to_string(&mut text);
                    let antwort = match ziel {
                        None => tiny_http::Response::from_string("Unbekannter Vortrag.")
                            .with_status_code(400),
                        Some(_) if text.trim().is_empty() => {
                            tiny_http::Response::from_string("Leerer Inhalt.").with_status_code(400)
                        }
                        Some(_) if !bilanz_stimmt(&text) => tiny_http::Response::from_string(
                            "Klammerbilanz stimmt nicht - nicht geschrieben.",
                        )
                        .with_status_code(400),
                        Some(p) => {
                            // Erst daneben schreiben, dann umbenennen: ein
                            // Abbruch darf keine halbe folien.js hinterlassen.
                            let vorlaeufig = p.with_extension("js.neu");
                            match fs::write(&vorlaeufig, text.as_bytes())
                                .and_then(|_| fs::rename(&vorlaeufig, &p))
                            {
                                Ok(_) => tiny_http::Response::from_string("").with_status_code(204),
                                Err(e) => tiny_http::Response::from_string(e.to_string())
                                    .with_status_code(400),
                            }
                        }
                    };
                    let _ = anfrage.respond(antwort);
                    continue;
                }
            }

            // Alles andere: Datei unter der Wurzel ausliefern
            let antwort = match sicherer_pfad(&wurzel, &url) {
                Some(p) if p.is_file() => match fs::read(&p) {
                    Ok(d) => tiny_http::Response::from_data(d)
                        .with_header(kopf("Content-Type", typ_zu(&p)))
                        .with_header(kopf("Cache-Control", "no-store")),
                    Err(e) => tiny_http::Response::from_string(e.to_string()).with_status_code(500),
                },
                _ => tiny_http::Response::from_string("Nicht gefunden.").with_status_code(404),
            };
            let _ = anfrage.respond(antwort);
        }
    });

    Ok(port)
}

/// Sagt Windows, dass wir mit der Bildschirmaufloesung selbst zurechtkommen.
///
/// Ohne das skaliert Windows das Fenster als Bitmap hoch, und die Werkstatt
/// ist am HiDPI-Bildschirm unscharf - ausgerechnet bei einem Werkzeug fuer
/// Praesentationen.
///
/// Eigentlich steht das in Tauris Anwendungsmanifest. Beim Bau mit MinGW
/// gewinnt aber dessen Standardmanifest ("multiple non-default manifests"
/// meldet der Linker), und Tauris Fassung faellt weg. Hier ausdruecklich
/// gesetzt, gilt es bei beiden Werkzeugketten. Steht es schon im Manifest,
/// scheitert der zweite Aufruf einfach - das ist in Ordnung.
#[cfg(windows)]
fn dpi_bewusstsein() {
    // DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2
    const PER_MONITOR_V2: isize = -4;
    #[link(name = "user32")]
    extern "system" {
        fn SetProcessDpiAwarenessContext(kontext: isize) -> i32;
    }
    unsafe {
        SetProcessDpiAwarenessContext(PER_MONITOR_V2);
    }
}

#[cfg(not(windows))]
fn dpi_bewusstsein() {}

fn main() {
    // Muss vor dem ersten Fenster kommen, sonst wirkt es nicht mehr
    dpi_bewusstsein();

    let wurzel = match wurzel_finden() {
        Some(w) => w,
        None => {
            eprintln!(
                "Slidewright nicht gefunden. Das Programm aus dem Ordner starten,\n\
                 in dem kern/ und werkstatt/ liegen."
            );
            std::process::exit(1);
        }
    };

    let liste = vortraege(&wurzel);
    if liste.is_empty() {
        eprintln!("Kein Vortrag gefunden (kein Ordner mit index.html).");
        std::process::exit(1);
    }

    // Erster Vortrag oder der auf der Befehlszeile
    let gewuenscht = std::env::args().nth(1);
    let vortrag = match gewuenscht {
        Some(v) if liste.contains(&v) => v,
        Some(v) => {
            eprintln!("Unbekannt: {v}\nVorhanden: {}", liste.join(", "));
            std::process::exit(1);
        }
        None => liste[0].clone(),
    };

    let port = match dienst_starten(wurzel.clone()) {
        Ok(p) => p,
        Err(e) => {
            eprintln!("Dienst liess sich nicht starten: {e}");
            std::process::exit(1);
        }
    };

    let adresse = format!(
        "http://127.0.0.1:{port}/werkstatt/ui/index.html?vortrag={vortrag}"
    );

    tauri::Builder::default()
        .setup(move |app| {
            let url = tauri::Url::parse(&adresse)?;
            tauri::WebviewWindowBuilder::new(app, "werkstatt", tauri::WebviewUrl::External(url))
                .title(format!("Slidewright Werkstatt - {vortrag}"))
                .inner_size(1500.0, 950.0)
                .min_inner_size(1000.0, 680.0)
                .build()?;
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("Die Werkstatt liess sich nicht starten.");
}
