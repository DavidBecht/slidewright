/* Slidewright - die Tour (deutsch): was Slidewright kann und wie man es benutzt.
   Akt 1-2 zeigen echte Bauteile aus kern/bauteile.js - live, bedienbar,
   die Beispiele aus galerie/ (dort geprueft). Akt 3 sind Rundgaenge durch
   Bildschirmfotos der echten Werkstatt (bilder.js, von
   werkzeug/anleitung_bilder.py): weiter geht es nur mit einem Klick auf die
   leuchtende Stelle. */

(function () {
  'use strict';

  var folien = [];
  var A = window.ANLEITUNG || {};

  window.VORTRAG_DAUER = 12;

  var QUELLE = 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt, nachgebautes Modell)';

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  /* Ein Rundgang: stufen = [{bild, m (Marke im Bild), t (was tun), s (was dabei passiert)}].
     Stufe n ist Schritt n der Folie. Ein Klick auf die leuchtende Stelle geht
     weiter (auch auf die naechste Folie), ein Klick daneben zeigt, wo. */
  function rundgang(name, stufen) {
    var html = '<div class="rg" data-bedienbar><div><ol class="rg-liste">';
    stufen.forEach(function (s, i) {
      html += '<li data-stufe="' + i + '"><b>' + s.t + '</b><span>' + s.s + '</span></li>';
    });
    html += '</ol><p class="rg-tipp">Klick auf die leuchtende Stelle im Bild.</p></div><div class="rg-schirm">';
    stufen.forEach(function (s, i) {
      var d = A[s.bild];
      if (!d) { html += '<p>Bild „' + esc(s.bild) + '“ fehlt - werkzeug/anleitung_bilder.py ausführen.</p>'; return; }
      var q = d.p[s.m] || [0, 0, d.b, d.h];
      // Etwas naeher heran, die Stelle in der Mitte - im Bild bleiben
      var z = s.zoom || 1.25, w = d.b / z, h = d.h / z;
      var x0 = Math.max(0, Math.min(q[0] + q[2] / 2 - w / 2, d.b - w));
      var y0 = Math.max(0, Math.min(q[1] + q[3] / 2 - h / 2, d.h - h));
      var id = 'rg-' + name + '-' + i;
      html += '<svg class="rg-bild" data-stufe="' + i + '" viewBox="' + [x0, y0, w, h].map(Math.round).join(' ') +
        '" preserveAspectRatio="xMidYMid meet" role="img" aria-label="' + esc(s.t) + '">' +
        // Als Muster, nicht als <image>: nur der Ausschnitt ist ein Element (der Ueberstand misst jedes)
        '<defs><pattern id="' + id + '" patternUnits="userSpaceOnUse" x="0" y="0" width="' + d.b + '" height="' + d.h +
        '"><image href="' + d.src + '" width="' + d.b + '" height="' + d.h + '"/></pattern></defs>' +
        '<rect x="' + x0 + '" y="' + y0 + '" width="' + w + '" height="' + h + '" fill="url(#' + id + ')"/>' +
        '<g class="rg-ziel" data-stufe="' + i + '">' +
        ['rg-puls', 'rg-rand', 'rg-flaeche'].map(function (k) {
          return '<rect class="' + k + '" x="' + (q[0] - 6) + '" y="' + (q[1] - 6) + '" width="' + (q[2] + 12) +
            '" height="' + (q[3] + 12) + '" rx="8" vector-effect="non-scaling-stroke"/>';
        }).join('') + '</g></svg>';
      if (i) html += '<span class="rg-schritt" data-ab="' + i + '"></span>';
    });
    return html + '</div></div>';
  }

  function stufeZeigen(el, n) {
    Array.prototype.forEach.call(el.querySelectorAll('.rg-bild'), function (s) {
      s.classList.toggle('jetzt', +s.getAttribute('data-stufe') === n);
    });
    Array.prototype.forEach.call(el.querySelectorAll('.rg-liste li'), function (li) {
      var i = +li.getAttribute('data-stufe');
      li.classList.toggle('jetzt', i === n);
      li.classList.toggle('fertig', i < n);
    });
  }

  function mitRundgang(f) {
    var jetzt = 0;
    f.start = function (el, api) {
      var tipp = el.querySelector('.rg-tipp');
      var uhr = null;
      function klick(e) {
        if (!e.target.closest || !e.target.closest('.rg')) return;
        var ziel = e.target.closest('.rg-ziel');
        if (ziel && +ziel.getAttribute('data-stufe') === jetzt) { api.weiter(); return; }
        if (!e.target.closest('.rg-schirm')) return;
        // Daneben: zeigen, wo
        var z = el.querySelector('.rg-bild.jetzt .rg-ziel');
        if (z) z.classList.add('winken');
        tipp.classList.add('winken');
        tipp.textContent = 'Fast - hier, die gelbe Stelle.';
        clearTimeout(uhr);
        uhr = setTimeout(function () {
          if (z) z.classList.remove('winken');
          tipp.classList.remove('winken');
          tipp.textContent = 'Klick auf die leuchtende Stelle im Bild.';
        }, 1200);
      }
      el.addEventListener('click', klick);
      return function () { el.removeEventListener('click', klick); clearTimeout(uhr); };
    };
    f.schritt = function (el, n) { jetzt = n; stufeZeigen(el, n); };
    f.material = f.material || QUELLE;
    return f;
  }

  /* ================================================== Akt 1: der Aufhaenger */

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'Titel',
    kicker: 'Slidewright',
    inhalt: '<p class="riesig">Erklärungen,<br>an denen man <span class="hervor">drehen</span> kann.</p>' +
      '<p class="aufgabe">Weiter mit → oder einem Klick · später klickst du dich selbst durch die Werkstatt</p>',
    notizen: 'Slidewright macht aus deinen Unterlagen Vorträge, die laufen. Diese Tour ist selbst einer.',
    material: QUELLE
  });

  folien.push({
    kicker: 'Das hier ist eine Folie',
    titel: 'Dreh an γ – der Agent entscheidet neu',
    lead: 'Zieh den Regler unter 0,75: Dann lohnt sich der weite Weg nicht mehr. Gerechnet, nicht animiert.',
    inhalt: function () {
      return BAUTEIL.gitterwelt({
        karte: ['k...#', '.#.#.', 'S#...', '.#.#.', '....G'],
        felder: [{ zeichen: 'k', belohnung: 0.4, name: 'klein' }, { zeichen: 'G', belohnung: 1, name: 'groß' }],
        gamma: 0.9,
        belege: [{ endetIn: 'G' }, { endetIn: 'k', gamma: 0.6 }]
      });
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'Wertiteration Klick für Klick, dann den Regler ziehen. Ein Feld anklicken zeigt seine Rechnung.',
    material: 'galerie/folien.js (Gitterwelt); die Wege rechnet das Bauteil nach'
  });

  /* ======================================================= Akt 2: was es kann */

  folien.push({
    kicker: 'Zahlen aus dem echten Ablauf',
    titel: 'Warum die erste Anfrage dreimal so lange dauert',
    lead: 'Dreh an der RTT, schalte die neue Verbindung ab – die Zeiten rechnet die Folie.',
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
        belege: [{ summe: 60 }, { ohne: ['aufbau'], summe: 20 }]
      }) + '</div>';
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'Aus der Galerie, vom faktenpruefer an den RFCs geprüft. Die 20 ms sind angenommen - das steht im Bild.',
    material: 'galerie/folien.js (Latenz); RFC 9293, RFC 9846'
  });

  folien.push({
    kicker: 'Das Publikum tippt',
    titel: 'Ist die Binärzahl durch 3 teilbar?',
    lead: 'Unten eine eigene Zahl eintippen – der Automat liest sie Bit für Bit.',
    inhalt: function () {
      return '<div class="buehnenbild">' + BAUTEIL.automat({
        zustaende: [{ id: 'R0', text: 'Rest 0', start: true, ende: true }, { id: 'R1', text: 'Rest 1' },
          { id: 'R2', text: 'Rest 2' }],
        uebergaenge: [
          { von: 'R0', zeichen: '0', nach: 'R0' }, { von: 'R0', zeichen: '1', nach: 'R1' },
          { von: 'R1', zeichen: '0', nach: 'R2' }, { von: 'R1', zeichen: '1', nach: 'R0' },
          { von: 'R2', zeichen: '0', nach: 'R1' }, { von: 'R2', zeichen: '1', nach: 'R2' }
        ],
        eingabe: '110',
        belege: [{ eingabe: '110', erwartet: true }, { eingabe: '111', erwartet: false }, { eingabe: '1001', erwartet: true }]
      }) + '</div>';
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: '110 ist 6: angenommen. Eine Zahl aus dem Publikum eintippen lassen.',
    material: 'galerie/folien.js (Automat)'
  });

  folien.push({
    kicker: 'Schritt für Schritt, gegen SQLite geprüft',
    titel: 'Warum fehlt Kai?',
    inhalt: function () {
      return BAUTEIL.sql({
        tabellen: [{
          name: 'Mitarbeiter',
          spalten: ['id', 'name', 'abteilung', 'gehalt', 'stadt'],
          zeilen: [
            [1, 'Max Mustermann', 'Vertrieb', 60000, 'Berlin'],
            [2, 'Anna Schmidt', 'IT', 75000, 'München'],
            [3, 'Peter Huber', 'Vertrieb', 62000, 'Berlin'],
            [4, 'Lena Müller', 'IT', 78000, 'Hamburg'],
            [5, 'Kai Neumann', 'Logistik', 52000, null]
          ]
        }],
        abfragen: [
          { titel: '<> Berlin', sql: "SELECT name, stadt FROM Mitarbeiter WHERE stadt <> 'Berlin'",
            text: 'Kai fehlt: stadt ist NULL, der Vergleich ist unbekannt.' },
          { titel: 'IS NULL', sql: 'SELECT name FROM Mitarbeiter WHERE stadt IS NULL' },
          { titel: 'GROUP BY', sql: 'SELECT abteilung, COUNT(*) AS anzahl, AVG(gehalt) AS schnitt ' +
            'FROM Mitarbeiter GROUP BY abteilung ORDER BY anzahl DESC' }
        ],
        belege: [{ abfrage: 1, zeilen: 2 }]
      });
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'FROM, WHERE (Kai ist „unbekannt“), Ergebnis. Dann die anderen Abfragen per Knopf.',
    material: 'Beispiel aus kern/bauteile.js (sql); werkstatt/test/pruefe_sql.py vergleicht mit SQLite'
  });

  folien.push({
    kicker: 'UML aus deinem Skript',
    titel: 'Was kann ein Motorrad?',
    lead: 'Klick auf eine Klasse: eigen, geerbt, überschrieben – gerechnet aus dem PlantUML.',
    inhalt: function () {
      return BAUTEIL.klassen({
        plantuml: [
          'abstract class Fahrzeug {', '  + Geschwindigkeit: int', '  + Fahren(distanz: double)',
          '  + Tanken(menge: double)', '}',
          'class Auto extends Fahrzeug {', '  + AnzahlTueren: int', '  + TuerOeffnen(tuer: int)', '}',
          'class Motorrad extends Fahrzeug {', '  - wheelieMoeglich: bool', '  + Wheelie()', '}'
        ].join('\n'),
        belege: [{ klasse: 'Motorrad', hat: 'Tanken', erwartet: true }, { klasse: 'Motorrad', hat: 'TuerOeffnen', erwartet: false }]
      });
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'Motorrad anklicken: Tanken() ist geerbt, TuerOeffnen() hat es nicht.',
    material: 'Beispiel aus kern/bauteile.js (klassen)'
  });

  folien.push({
    kicker: 'Die Bibliothek',
    titel: 'Zwölf Bauteile, die schon funktionieren',
    lead: 'Das Modell greift zu ihnen, statt jedes Mal SVG zu erfinden – und ihre Zahlen sind gerechnet.',
    inhalt: '<div class="buehnenbild"><div class="bt-karten">' + [
      ['Automat', 'Zustände, Wörter eintippen'], ['Zeitstrahl', 'Ereignisse und Abstände'],
      ['Latenz', 'Abläufe mit Regler'], ['Klassen', 'UML aus PlantUML'],
      ['SQL', 'SELECT Schritt für Schritt'], ['Bitfeld', 'Befehle Bit für Bit'],
      ['Pipeline', 'Takt für Takt, mit Konflikten'], ['Speicherkarte', 'Adressen und Bereiche'],
      ['Gitterwelt', 'Wertiteration, γ'], ['Q-Lernen', 'Lernen durch Ausprobieren'],
      ['Netz', 'ein Neuron nach dem anderen'], ['Backprop', 'der Fehler läuft rückwärts']
    ].map(function (b, i) {
      return '<div class="karte" data-ab="' + (Math.floor(i / 4) + 1) + '"><h3>' + b[0] + '</h3><p>' + b[1] + '</p></div>';
    }).join('') + '</div></div>',
    notizen: 'Alle zwölf gibt es zum Ausprobieren in der Galerie auf der Webseite. In der Werkstatt: Menü Bauteile.',
    material: 'kern/bauteile.js'
  });

  /* ================================================= Akt 3: selbst durchklicken */

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'Rundgang',
    inhalt: '<div class="zaesur"><p class="riesig">Und so <span class="hervor">entsteht</span> das.</p>' +
      '<p class="aufgabe">Ab jetzt klickst du – auf die leuchtende Stelle im Bild.</p></div>',
    notizen: 'Die nächsten Folien sind Bildschirmfotos der echten Werkstatt. Weiter geht es mit einem Klick auf die markierte Stelle.',
    material: QUELLE
  });

  folien.push(mitRundgang({
    kicker: 'Rundgang 1 · vom Ordner zum Vortrag',
    titel: 'Deine Unterlagen rein, ein Vortrag raus',
    inhalt: rundgang('bau', [
      { bild: 'projekt', m: 'neu', t: 'Neuer Vortrag', s: 'Das Projekt ist ein Ordner mit deinen Skripten und Übungen.' },
      { bild: 'neuer-vortrag', m: 'anlegen', t: 'Anlegen', s: 'Name eingeben – daraus wird der Ordner.' },
      { bild: 'wunsch', m: 'bauen', t: 'Vortrag bauen', s: 'Sag, was er zeigen soll: Thema, Dauer, woraus.' },
      { bild: 'gliederung', m: 'bauen', t: 'Folien bauen', s: 'Die Gliederung prüfen – jede Zeile lässt sich ändern.' },
      { bild: 'gebaut', m: 'alle', t: 'Alle übernehmen', s: 'Jede Folie wurde ausprobiert. Erst jetzt wird geschrieben.' },
      { bild: 'vortrag', m: 'buehne', t: 'Fertig', s: 'Der Vortrag läuft – mit Regler. Klick auf die Bühne.', zoom: 1 }
    ]),
    notizen: 'Das Modell liest im Projekt, schlägt eine Gliederung vor und baut Folie für Folie.'
  }));

  folien.push(mitRundgang({
    kicker: 'Rundgang 2 · zeigen statt beschreiben',
    titel: 'Auf die Stelle zeigen, nicht sie beschreiben',
    inhalt: rundgang('aendern', [
      { bild: 'auswahl', m: 'ki', t: 'Mit KI anpassen', s: 'Im Wahlmodus ein Element der Folie anklicken.' },
      { bild: 'chip', m: 'senden', t: 'Senden', s: 'Die Auswahl hängt am Wunsch.', zoom: 1 },
      { bild: 'aendern', m: 'uebernehmen', t: 'Übernehmen', s: 'Ein Vorschlag mit Probelauf und Unterschied Zeile für Zeile.' }
    ]),
    notizen: 'Oder „Text bearbeiten“: dann ändert man den Text selbst – derselbe Schreibweg.'
  }));

  folien.push(mitRundgang({
    kicker: 'Rundgang 3 · weitergeben',
    titel: 'Eine Datei, die überall läuft',
    inhalt: rundgang('teilen', [
      { bild: 'veroeffentlichen', m: 'veroeffentlichen', t: 'Veröffentlichen', s: 'Im Menü Datei.' },
      { bild: 'veroeffentlicht', m: 'meldung', t: 'Fertig', s: 'Eine .html-Datei: Doppelklick, offline, ohne Slidewright.' }
    ]),
    notizen: 'Per Mail, Moodle, USB-Stick. Nichts aus der Werkstatt geht mit.'
  }));

  folien.push(mitRundgang({
    kicker: 'Rundgang 4 · das Arbeitsblatt',
    titel: 'Aus demselben Vortrag ein Arbeitsblatt',
    inhalt: rundgang('blatt', [
      { bild: 'blatt-leer', m: 'erzeugen', t: 'Arbeitsblatt erzeugen', s: 'Der Reiter über der Bühne.' },
      { bild: 'blatt-wunsch', m: 'senden', t: 'Senden', s: 'Der Wunsch steht schon da – frei änderbar.' },
      { bild: 'blatt-karte', m: 'uebernehmen', t: 'Übernehmen', s: 'Das Modell hat sein Blatt vorher selbst angesehen.' },
      { bild: 'blatt', m: 'loesung', t: 'Lösung', s: 'Das Blatt für die Klasse – ohne eine einzige Lösung.' },
      { bild: 'loesung', m: 'veroeffentlichen', t: 'Veröffentlichen', s: 'Die Musterlösung in Rot, gleich umgebrochen.' },
      { bild: 'blatt-veroeffentlicht', m: 'meldung', t: 'Fertig', s: 'Blatt und Lösung, je als HTML und PDF.' }
    ]),
    notizen: 'Jede Aufgabe nennt ihre Quelle – klein auf dem Lösungsblatt.'
  }));

  /* ================================================= Akt 4: warum man ihm traut */

  folien.push({
    kicker: 'Nichts passiert hinter deinem Rücken',
    titel: 'Ein Weg, und du klickst',
    lead: 'Das Modell schreibt nie selbst. Jede Änderung geht denselben Weg – auch deine eigene.',
    inhalt: '<div class="buehnenbild"><div class="kette">' +
      '<div class="station" data-ab="1"><b>1 · Lesen</b><h3>Nur dein Projekt</h3><p>jede Datei sofort in der Liste</p></div>' +
      '<span class="kettenpfeil" data-ab="2">→</span>' +
      '<div class="station" data-ab="2"><b>2 · Probelauf</b><h3>Abgeschottet</h3><p>Chrome ohne Netz, mit Bild</p></div>' +
      '<span class="kettenpfeil" data-ab="3">→</span>' +
      '<div class="station" data-ab="3"><b>3 · Unterschied</b><h3>Zeile für Zeile</h3><p>du siehst, was sich ändert</p></div>' +
      '<span class="kettenpfeil" data-ab="4">→</span>' +
      '<div class="station" data-ab="4"><b>4 · Dein Klick</b><h3>Umkehrbar</h3><p>vorher ein Schnappschuss</p></div>' +
      '</div></div>',
    notizen: 'Zahlen werden geprüft, nicht erfunden: Was eine Folie behauptet, kommt aus deinem Material oder einem Bauteil.',
    material: 'CLAUDE.md, Regeln 5 bis 7'
  });

  folien.push({
    kicker: 'Dein Modell, dein Weg',
    titel: 'Kein Dienst von uns dazwischen',
    inhalt: '<div class="buehnenbild"><div class="breit"><div class="spalten drei">' +
      '<div class="karte" data-ab="1"><span class="nummer">empfohlen</span><h3>Anthropic-API</h3><p>mit deinem eigenen Schlüssel</p></div>' +
      '<div class="karte" data-ab="2"><span class="nummer">claude.ai-Abo</span><h3>Claude Code</h3><p>wenn es installiert ist</p></div>' +
      '<div class="karte" data-ab="3"><span class="nummer">ChatGPT-Abo</span><h3>Codex</h3><p>wenn es installiert ist</p></div>' +
      '</div><p class="aufgabe" data-ab="4">Ob die Abo-Wege so genutzt werden dürfen, ist mit den Anbietern noch nicht geklärt.</p></div></div>',
    notizen: 'Der Schlüssel bleibt im Benutzerordner, geht nur hinein, nie zurück.',
    material: 'README.md (Vorbehalt zu den Abos)'
  });

  folien.push({
    kicker: 'Alles frei',
    titel: 'Nimm es und benutz es',
    inhalt: '<div class="buehnenbild"><div class="spalten vier breit">' +
      '<div class="karte zahlkarte" data-ab="1"><span class="zahlgross">0</span><p>Konten, Zähler, Abos von uns</p></div>' +
      '<div class="karte zahlkarte" data-ab="2"><span class="zahlgross">1</span><p>Datei je Vortrag, läuft offline</p></div>' +
      '<div class="karte zahlkarte" data-ab="3"><span class="zahlgross">12</span><p>geprüfte Bauteile</p></div>' +
      '<div class="karte zahlkarte" data-ab="4"><span class="zahlgross">MIT</span><p>für das ganze Projekt</p></div>' +
      '</div></div>',
    notizen: 'Ein Zip für Windows: auspacken, Slidewright.cmd doppelklicken. Keine Installation, keine Adminrechte.',
    material: 'LICENSE, README.md'
  });

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'Los',
    inhalt: '<div class="zaesur"><p class="riesig">Jetzt du.</p>' +
      '<p class="aufgabe">Laden: <a class="anl-link" data-bedienbar href="https://github.com/DavidBecht/slidewright/releases/latest">' +
      'github.com/DavidBecht/slidewright</a></p>' +
      '<p class="aufgabe">Alle Bauteile zum Ausprobieren: <a class="anl-link" data-bedienbar ' +
      'href="https://davidbecht.github.io/slidewright/galerie.html">Galerie</a> · Einzelheiten: <a class="anl-link" ' +
      'data-bedienbar href="https://davidbecht.github.io/slidewright/de/doku.html">Referenz</a></p></div>',
    notizen: 'Zip auspacken, Slidewright.cmd doppelklicken, Ordner mit Unterlagen öffnen.',
    material: QUELLE
  });

  window.FOLIEN = folien;
})();
