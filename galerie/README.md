# Galerie der Bauteile

Jedes Bauteil aus `kern/bauteile.js` auf einer Folie. Die Galerie ist
zugleich die Prüfung der Bibliothek (`werkstatt/test/pruefe_bauteile.py`)
und wird nicht in neue Vorträge kopiert.

## Woher die Beispiele kommen

| Folie | Inhalt | Quelle |
| --- | --- | --- |
| 2 | Teilbarkeit durch 3 als Automat | Rechnung: Ein Bit b hängt an die Zahl x an, also x' = 2x + b; der Rest mod 3 folgt daraus allein. Die Belege (110 = 6 ja, 111 = 7 nein, 1001 = 9 ja, leer = 0 ja) rechnet das Bauteil beim Laden selbst nach. |
| 3 | Lebenszyklus einer Verbindung | frei gewählt, ohne Zahlen; kein bestimmtes Protokoll |
| 4 | Python-Versionen | Python 1.0 Januar 1994, 2.0 Oktober 2000, 3.0 Dezember 2008 (python.org, „History of the software“ in der Dokumentation); Python 2 ohne Fehlerbehebungen seit 1. Januar 2020 (PEP 373, python.org/doc/sunset-python-2). Die Abstände (6 und 12 Jahre) rechnet das Bauteil aus den Jahren selbst nach. |
| 5 | Slidewright im November 2026 | `CLAUDE.md`: MIT am 5., Farben am 15., erste echte Modellschleife am 23., 5b am 24., 6d am 25., 7a am 26. November 2026. |
| 6 | Erste Anfrage über HTTPS | Ablauf: TCP-Dreiwege-Handshake (RFC 9293, §3.5, Figure 6) — nach dem SYN-ACK wartet der Client auf nichts mehr, das ClientHello folgt dem ACK sofort (üblich als eigenes Segment); TLS 1.3 vollständiger Handshake in 1 RTT (RFC 9846, §2, Figure 1 — RFC 9846 ersetzt seit Juli 2026 RFC 8446, der Ablauf ist gleich) — der Client sendet Finished und Anwendungsdaten im selben Flug. Grundfall: ohne DNS, ohne TCP Fast Open, ohne HelloRetryRequest (+1 RTT, RFC 9846 §2.1), kein 0-RTT (nur bei Wiederaufnahme, §2.3). Geprüft vom `faktenpruefer` am 26. November 2026 an den Texten auf rfc-editor.org. Daraus 3 RTT bis zur Antwort, 1 RTT bei wiederverwendeter Verbindung. **Die RTT von 20 ms ist angenommen**, keine Messung; die Folie sagt das selbst. Die Summen (60, 20, 450 ms) rechnet das Bauteil nach. |
| 7 | Ein kleines Netz vorwärts (2-3-1, ReLU) | Gewichte und Bias frei gewählt, keine Messung. Die Ausgabe 0,98 rechnet das Bauteil beim Laden selbst nach (0,8 · 1 − 0,4 · 0,5 = 0,6; das mittlere Neuron bleibt bei ReLU 0; 0,5 + 0,25 − 0,2 = 0,55; 0,6 + 0,6 · 0,55 + 0,05 = 0,98). |
| 8 | Backpropagation an einem 2-2-2-Netz | Das Zahlenbeispiel aus Matt Mazur, „A Step by Step Backpropagation Example“ (2015): Gesamtfehler 0,298 nach dem ersten Vorwärtsschritt, w₅ nach dem ersten Schritt 0,359 (Lernrate 0,5). Beides rechnet das Bauteil selbst nach. |
| 9 | Wertiteration in einer Gitterwelt | Karte frei gewählt. Dass mit γ = 0,9 der Weg zur großen Belohnung führt und mit γ = 0,6 zur kleinen, rechnet das Bauteil nach. |
| 10 | Q-Learning | Karte frei gewählt; der Zufall kommt aus einer festen Saat, jeder Stand ist wiederholbar. Belegt ist nur, dass der gelernte Weg im Ziel endet — Q-Werte hängen am Zufall. |
