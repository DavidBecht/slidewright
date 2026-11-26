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
