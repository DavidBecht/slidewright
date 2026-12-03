/* Slidewright - die Bauteile.

   Jedes Bauteil aus kern/bauteile.js auf einer Folie, so, wie das Modell
   es benutzen soll. Diese Folien sind zugleich die Pruefung: Was hier
   steht, laeuft unter werkstatt/test/pruefe_bauteile.py vor und zurueck,
   im Druck und mit Klicks. Woher die Beispiele kommen, steht in README.md.

   Die Galerie wird nicht in neue Vortraege kopiert - die Vorlage bleibt
   ohne Bauteil-Folie. */

(function () {
  'use strict';

  var folien = [];

  window.VORTRAG_DAUER = 10;

  var AKT = 'Bauteile';

  /* ------------------------------------------------------------- Folie 1 */

  folien.push({
    akt: AKT,
    klasse: 'nacht mitte',
    kurz: 'Titel',
    kicker: 'Slidewright · Bauteile',
    inhalt: '<p class="riesig">Erklärstücke, die <span class="hervor">schon funktionieren</span>.</p>' +
      '<p class="lead" data-ab="1" style="margin-top:46px">Jedes Bauteil ist geprüft: vor und zurück, ' +
      'im Druck, mit Klicks. Das Modell setzt es ein, statt eine Zeichnung zu erfinden.</p>',
    notizen: 'Die Galerie zeigt jedes Bauteil aus `kern/bauteile.js` einmal. Sie ist zugleich ' +
      'die Prüfung der Bibliothek.',
    material: 'kern/bauteile.js'
  });

  /* ------------------------------------------------------------- Folie 2 */

  folien.push({
    akt: AKT,
    kicker: 'BAUTEIL.automat · Reihe',
    titel: 'Ein Automat, der durch 3 teilbare Binärzahlen erkennt',
    inhalt: function () {
      return '<div class="buehnenbild">' + BAUTEIL.automat({
        zustaende: [
          { id: 'R0', text: 'Rest 0', start: true, ende: true },
          { id: 'R1', text: 'Rest 1' },
          { id: 'R2', text: 'Rest 2' }
        ],
        uebergaenge: [
          { von: 'R0', zeichen: '0', nach: 'R0' }, { von: 'R0', zeichen: '1', nach: 'R1' },
          { von: 'R1', zeichen: '0', nach: 'R2' }, { von: 'R1', zeichen: '1', nach: 'R0' },
          { von: 'R2', zeichen: '0', nach: 'R1' }, { von: 'R2', zeichen: '1', nach: 'R2' }
        ],
        eingabe: '110',
        belege: [
          { eingabe: '110', erwartet: true },
          { eingabe: '111', erwartet: false },
          { eingabe: '1001', erwartet: true },
          { eingabe: '', erwartet: true }
        ]
      }) + '</div>';
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'Jeder Zustand ist der Rest der bisher gelesenen Zahl geteilt durch 3. Ein neues ' +
      'Bit verdoppelt die Zahl und addiert das Bit – also wird aus Rest r der Rest (2r + b) mod 3.\n\n' +
      '**110** ist 6: R0 → R1 → R0 → R0, angenommen. Mit den Knöpfen unten kann das Publikum ' +
      'eigene Zahlen eintippen. Die Belege rechnet das Bauteil beim Laden nach.',
    material: 'README.md: Teilbarkeit durch 3'
  });

  /* ------------------------------------------------------------- Folie 3 */

  folien.push({
    akt: AKT,
    kicker: 'BAUTEIL.automat · Kreis, Ereignisse',
    titel: 'Eine Verbindung als Automat',
    lead: 'Eingabe sind Ereignisse, keine Zeichen.',
    inhalt: function () {
      return '<div class="buehnenbild">' + BAUTEIL.automat({
        zustaende: [
          { id: 'zu', text: 'geschlossen', start: true, ende: true },
          { id: 'auf', text: 'baut auf' },
          { id: 'da', text: 'verbunden' },
          { id: 'ab', text: 'baut ab' }
        ],
        uebergaenge: [
          { von: 'zu', zeichen: 'öffnen', nach: 'auf' },
          { von: 'auf', zeichen: 'bestätigt', nach: 'da' },
          { von: 'auf', zeichen: 'Fehler', nach: 'zu' },
          { von: 'da', zeichen: 'senden', nach: 'da' },
          { von: 'da', zeichen: 'schließen', nach: 'ab' },
          { von: 'ab', zeichen: 'bestätigt', nach: 'zu' }
        ],
        anordnung: 'kreis',
        eingabe: ['öffnen', 'bestätigt', 'senden', 'schließen', 'bestätigt'],
        eingabeText: 'Ereignisse',
        angenommenText: 'sauber geschlossen',
        abgelehntText: 'noch offen',
        bedienung: false
      }) + '</div>';
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'Derselbe Baustein für einen Lebenszyklus: Zustände einer Verbindung, Ereignisse ' +
      'als Eingabe. „Angenommen“ heißt hier: am Ende wieder sauber geschlossen.\n\n' +
      'Ein Ereignis, für das es im aktuellen Zustand keinen Übergang gibt, hält den Automaten an.',
    material: 'Beispiel ohne Zahlen, frei gewählt'
  });

  /* ------------------------------------------------------------- Folie 4 */

  folien.push({
    akt: AKT,
    kicker: 'BAUTEIL.zeitstrahl · linear',
    titel: 'Wie Python erwachsen wurde',
    lead: 'Die Abstände auf der Achse sind die echten.',
    inhalt: function () {
      return '<div class="buehnenbild">' + BAUTEIL.zeitstrahl({
        ereignisse: [
          { zeit: 1994, titel: 'Python 1.0' },
          { zeit: 2000, titel: 'Python 2.0', text: 'List Comprehensions, Garbage Collector für Zyklen' },
          { zeit: 2008, titel: 'Python 3.0', text: 'bricht bewusst mit 2.x: print() als Funktion, Text als Unicode' },
          { zeit: 2020, titel: 'Ende von Python 2', text: 'keine Fehlerbehebungen mehr für 2.7' }
        ],
        einheit: 'Jahre',
        einheitEins: 'Jahr',
        belege: [
          { von: 'Python 3.0', bis: 'Ende von Python 2', abstand: 12 },
          { von: 'Python 1.0', bis: 'Python 2.0', abstand: 6 }
        ]
      }) + '</div>';
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'Klick für Klick ein Ereignis; das neue nennt den Abstand zum vorigen. Zwei ' +
      'Ereignisse anklicken zeigt den Abstand dazwischen - gerechnet vom Bauteil.\n\n' +
      'Zwölf Jahre liefen 2 und 3 nebeneinander.',
    material: 'Python-Versionen, siehe README.md'
  });

  /* ------------------------------------------------------------- Folie 5 */

  folien.push({
    akt: AKT,
    kicker: 'BAUTEIL.zeitstrahl · gleichmäßig',
    titel: 'Slidewright im November 2026',
    lead: 'Dicht gedrängte Ereignisse: gleichmäßig verteilt, die Tage stehen darunter.',
    inhalt: function () {
      return '<div class="buehnenbild">' + BAUTEIL.zeitstrahl({
        ereignisse: [
          { zeit: 5, titel: 'Alles frei', text: 'MIT für das ganze Projekt' },
          { zeit: 15, titel: 'Kupfer und Violett', text: 'Oberfläche orange, Folien bleiben violett' },
          { zeit: 23, titel: 'Erstes echtes Modell', text: 'die KI-Schleife über das Abo' },
          { zeit: 24, titel: 'Lesen im Projekt', text: 'Fahrplan 5b' },
          { zeit: 25, titel: 'Reiter', text: 'Fahrplan 6d' },
          { zeit: 26, titel: 'Bauteile', text: 'Fahrplan 7a' }
        ],
        einheit: 'Tage',
        einheitEins: 'Tag',
        skala: 'gleichmaessig',
        bedienung: false,
        belege: [{ von: 'Erstes echtes Modell', bis: 'Bauteile', abstand: 3 }]
      }) + '</div>';
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'Mit `skala: "gleichmaessig"` stehen die Ereignisse in gleichem Abstand, auch wenn ' +
      'die letzten vier an aufeinanderfolgenden Tagen liegen. Die Zeit ist hier der Tag im November.',
    material: 'CLAUDE.md (Fahrplan und Entscheidungen), siehe README.md'
  });

  /* ------------------------------------------------------------- Folie 6 */

  folien.push({
    akt: AKT,
    kicker: 'BAUTEIL.latenz · Regler und Phase',
    titel: 'Warum die erste Anfrage dreimal so lange dauert',
    lead: 'Die RTT ist angenommen – dreh daran. TCP und TLS laufen wie in den RFCs.',
    inhalt: function () {
      return '<div class="buehnenbild">' + BAUTEIL.latenz({
        beteiligte: [{ id: 'c', text: 'Browser' }, { id: 's', text: 'Server' }],
        regler: { name: 'RTT', wert: 20, min: 1, max: 300 },
        phasen: [{ id: 'aufbau', text: 'neue Verbindung (TCP + TLS 1.3)' }],
        schritte: [
          { von: 'c', nach: 's', text: 'SYN', faktor: 0.5, phase: 'aufbau' },
          { von: 's', nach: 'c', text: 'SYN-ACK', faktor: 0.5, phase: 'aufbau' },
          { von: 'c', nach: 's', text: 'ACK, dann ClientHello', faktor: 0.5, phase: 'aufbau' },
          { von: 's', nach: 'c', text: 'ServerHello … Finished', faktor: 0.5, phase: 'aufbau' },
          { von: 'c', nach: 's', text: 'Finished + GET', faktor: 0.5 },
          { von: 's', nach: 'c', text: 'Antwort', faktor: 0.5 }
        ],
        quelle: 'Ablauf: RFC 9293 §3.5, RFC 9846 §2 (TLS 1.3)',
        belege: [
          { summe: 60 },
          { ohne: ['aufbau'], summe: 20 },
          { bis: 'SYN-ACK', summe: 20 },
          { wert: 150, summe: 450 }
        ]
      }) + '</div>';
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'Klick für Klick eine Nachricht. Eine neue Verbindung braucht 1 RTT für TCP und ' +
      '1 RTT für den vollständigen TLS-1.3-Handshake, erst dann geht die Anfrage hinaus: 3 RTT bis ' +
      'zur Antwort – ohne DNS-Abfrage und ohne Rechenzeit am Server. Haken weg heißt Verbindung ' +
      'wiederverwenden – 1 RTT.\n\n' +
      'Die 20 ms sind angenommen, nicht gemessen. Den Regler hochdrehen: Bei 150 ms dauert der ' +
      'erste Aufruf fast eine halbe Sekunde – nur fürs Warten auf Pakete.\n\n' +
      'Ausnahmen, die die Zahl ändern: HelloRetryRequest (+1 RTT), TLS 1.2 (+1), TCP Fast Open (−1).',
    material: 'RFC 9293, RFC 9846 (ersetzt RFC 8446), siehe README.md'
  });

  /* ------------------------------------------------------------- Folie 7 */

  folien.push({
    akt: AKT,
    kicker: 'BAUTEIL.netz · vorwärts, Regler',
    titel: 'Ein Neuron rechnet, dann das nächste',
    inhalt: function () {
      return BAUTEIL.netz({
        schichten: [2, 3, 1],
        eingabe: [1, 0.5],
        gewichte: [
          [[0.8, -0.4], [-0.6, 0.4], [0.5, 0.5]],
          [[1.0, -0.7, 0.6]]
        ],
        bias: [[0, 0.1, -0.2], [0.05]],
        aktivierung: 'relu',
        ziel: [1.5],
        belege: [{ wert: 0.98 }]
      });
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'Klick für Klick eine Schicht. Das mittlere Neuron bleibt bei ReLU auf 0 - ' +
      'auf tanh umstellen und zusehen, wie es mitrechnet.',
    material: 'Gewichte frei gewählt; die Ausgabe 0,98 rechnet das Bauteil nach'
  });

  /* ------------------------------------------------------------- Folie 8 */

  folien.push({
    akt: AKT,
    kicker: 'BAUTEIL.backprop · rückwärts, Epochen',
    titel: 'Der Fehler läuft rückwärts',
    inhalt: function () {
      return BAUTEIL.backprop({
        schichten: [2, 2, 2],
        daten: [{ eingabe: [0.05, 0.1], ziel: [0.01, 0.99] }],
        gewichte: [
          [[0.15, 0.2], [0.25, 0.3]],
          [[0.4, 0.45], [0.5, 0.55]]
        ],
        bias: [[0.35, 0.35], [0.6, 0.6]],
        lernrate: 0.5,
        epochen: 1000,
        belege: [{ fehler: 0.298 }, { gewicht: [1, 0, 0], wert: 0.359 }]
      });
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'Erst vorwärts, dann der Fehler, dann rückwärts die δ - zuerst an der Ausgabe, dann eine ' +
      'Schicht davor. Danach die neuen Gewichte; am Ende 1000 Epochen. Lernrate hochziehen und vergleichen.',
    material: 'Das 2-2-2-Netz aus Matt Mazur, „A Step by Step Backpropagation Example“ (2015), siehe README.md'
  });

  /* ------------------------------------------------------------- Folie 9 */

  folien.push({
    akt: AKT,
    kicker: 'BAUTEIL.gitterwelt · Wertiteration, γ',
    titel: 'Wie weit schaut der Agent nach vorn?',
    inhalt: function () {
      return BAUTEIL.gitterwelt({
        karte: [
          'k...#',
          '.#.#.',
          'S#...',
          '.#.#.',
          '....G'
        ],
        felder: [
          { zeichen: 'k', belohnung: 0.4, name: 'klein' },
          { zeichen: 'G', belohnung: 1, name: 'groß' }
        ],
        gamma: 0.9,
        belege: [{ endetIn: 'G' }, { endetIn: 'k', gamma: 0.6 }]
      });
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'Klick für Klick breitet sich der Wert von den Belohnungen aus. Am Ende: mit γ = 0,9 ' +
      'lohnt sich der weite Weg zur großen Belohnung. Regler auf 0,6 ziehen - dann nimmt er die kleine.',
    material: 'Karte frei gewählt; die Wege rechnet das Bauteil nach'
  });

  /* ------------------------------------------------------------- Folie 10 */

  folien.push({
    akt: AKT,
    kicker: 'BAUTEIL.qlernen · Q-Learning, feste Saat',
    titel: 'Lernen durch Ausprobieren',
    inhalt: function () {
      return BAUTEIL.qlernen({
        karte: [
          'S...',
          '.#.F',
          '...G'
        ],
        felder: [
          { zeichen: 'G', belohnung: 1, name: 'Ziel' },
          { zeichen: 'F', belohnung: -1, name: 'Falle' }
        ],
        schrittkosten: -0.04,
        gamma: 0.9,
        alpha: 0.5,
        epsilon: 0.2,
        zeigen: [1, 10, 50, 200],
        belege: [{ endetIn: 'G' }]
      });
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'Klick für Klick mehr Episoden: Erst irrt der Agent, dann kennt er den Weg zum Ziel. ' +
      'ε auf 0 ziehen - dann erkundet er nicht mehr und bleibt beim ersten Weg, den er fand.',
    material: 'Karte frei gewählt; Zufall nur aus fester Saat'
  });

  window.FOLIEN = folien;
})();
