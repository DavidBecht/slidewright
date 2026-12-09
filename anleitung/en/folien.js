/* Slidewright - die Tour (englisch; der Helfer ist derselbe wie in anleitung/de/folien.js - wer ihn aendert, aendert beide).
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

  var QUELLE = 'Pictures: werkzeug/anleitung_bilder.py (the real workshop, a mock model)';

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
    html += '</ol><p class="rg-tipp">Click the glowing spot in the picture.</p></div><div class="rg-schirm">';
    stufen.forEach(function (s, i) {
      var d = A[s.bild];
      if (!d) { html += '<p>Picture "' + esc(s.bild) + '" missing - run werkzeug/anleitung_bilder.py --sprache en.</p>'; return; }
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
        tipp.textContent = 'Almost - here, the yellow spot.';
        clearTimeout(uhr);
        uhr = setTimeout(function () {
          if (z) z.classList.remove('winken');
          tipp.classList.remove('winken');
          tipp.textContent = 'Click the glowing spot in the picture.';
        }, 1200);
      }
      el.addEventListener('click', klick);
      return function () { el.removeEventListener('click', klick); clearTimeout(uhr); };
    };
    f.schritt = function (el, n) { jetzt = n; stufeZeigen(el, n); };
    f.material = f.material || QUELLE;
    return f;
  }

  /* ================================================== Act 1: the hook */

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'Title',
    kicker: 'Slidewright',
    inhalt: '<p class="riesig">Explanations<br>you can <span class="hervor">turn</span>.</p>' +
      '<p class="aufgabe">Next with → or a click · later you click through the workshop yourself</p>',
    notizen: 'Slidewright turns your own material into talks that run. This tour is one of them.',
    material: QUELLE
  });

  folien.push({
    kicker: 'This is a slide',
    titel: 'Turn γ – the agent decides again',
    lead: 'Drag the slider below 0.75: the long way stops paying off. Computed, not animated.',
    inhalt: function () {
      return BAUTEIL.gitterwelt({
        karte: ['k...#', '.#.#.', 'S#...', '.#.#.', '....G'],
        felder: [{ zeichen: 'k', belohnung: 0.4, name: 'small' }, { zeichen: 'G', belohnung: 1, name: 'big' }],
        gamma: 0.9,
        belege: [{ endetIn: 'G' }, { endetIn: 'k', gamma: 0.6 }]
      });
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'Value iteration click by click, then drag the slider. Clicking a cell shows its computation.',
    material: 'galerie/folien.js (grid world); the component checks the paths'
  });

  /* ======================================================= Act 2: what it can do */

  folien.push({
    kicker: 'Numbers from the real protocol',
    titel: 'Why the first request takes three times as long',
    lead: 'Turn the RTT, switch off the new connection – the slide computes the times.',
    inhalt: function () {
      return '<div class="buehnenbild">' + BAUTEIL.latenz({
        beteiligte: [{ id: 'c', text: 'Browser' }, { id: 's', text: 'Server' }],
        regler: { name: 'RTT', wert: 20, min: 1, max: 300 },
        phasen: [{ id: 'aufbau', text: 'new connection (TCP + TLS 1.3)' }],
        schritte: [
          { von: 'c', nach: 's', text: 'SYN', faktor: 0.5, phase: 'aufbau' },
          { von: 's', nach: 'c', text: 'SYN-ACK', faktor: 0.5, phase: 'aufbau' },
          { von: 'c', nach: 's', text: 'ACK, then ClientHello', faktor: 0.5, phase: 'aufbau' },
          { von: 's', nach: 'c', text: 'ServerHello … Finished', faktor: 0.5, phase: 'aufbau' },
          { von: 'c', nach: 's', text: 'Finished + GET', faktor: 0.5 },
          { von: 's', nach: 'c', text: 'Response', faktor: 0.5 }
        ],
        quelle: 'Flow: RFC 9293 §3.5, RFC 9846 §2 (TLS 1.3)',
        belege: [{ summe: 60 }, { ohne: ['aufbau'], summe: 20 }]
      }) + '</div>';
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'From the gallery, checked against the RFCs. The 20 ms are assumed – the picture says so.',
    material: 'galerie/folien.js (latency); RFC 9293, RFC 9846'
  });

  folien.push({
    kicker: 'The audience types',
    titel: 'Is the binary number divisible by 3?',
    lead: 'Type your own number below – the automaton reads it bit by bit.',
    inhalt: function () {
      return '<div class="buehnenbild">' + BAUTEIL.automat({
        zustaende: [{ id: 'R0', text: 'rest 0', start: true, ende: true }, { id: 'R1', text: 'rest 1' },
          { id: 'R2', text: 'rest 2' }],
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
    notizen: '110 is 6: accepted. Let someone from the audience type a number.',
    material: 'galerie/folien.js (automaton)'
  });

  folien.push({
    kicker: 'Step by step, checked against SQLite',
    titel: 'Where is Kai?',
    inhalt: function () {
      return BAUTEIL.sql({
        tabellen: [{
          name: 'Staff',
          spalten: ['id', 'name', 'department', 'salary', 'city'],
          zeilen: [
            [1, 'Max Miller', 'Sales', 60000, 'Berlin'],
            [2, 'Anna Smith', 'IT', 75000, 'Munich'],
            [3, 'Peter Hill', 'Sales', 62000, 'Berlin'],
            [4, 'Lena Moss', 'IT', 78000, 'Hamburg'],
            [5, 'Kai Newman', 'Logistics', 52000, null]
          ]
        }],
        abfragen: [
          { titel: '<> Berlin', sql: "SELECT name, city FROM Staff WHERE city <> 'Berlin'",
            text: 'Kai is missing: city is NULL, so the comparison is unknown.' },
          { titel: 'IS NULL', sql: 'SELECT name FROM Staff WHERE city IS NULL' },
          { titel: 'GROUP BY', sql: 'SELECT department, COUNT(*) AS staff, AVG(salary) AS average ' +
            'FROM Staff GROUP BY department ORDER BY staff DESC' }
        ],
        belege: [{ abfrage: 1, zeilen: 2 }]
      });
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'FROM, WHERE (Kai is “unknown”), result. Then the other queries with the buttons.',
    material: 'Example from kern/bauteile.js (sql); werkstatt/test/pruefe_sql.py compares with SQLite'
  });

  folien.push({
    kicker: 'UML from your notes',
    titel: 'What can a motorbike do?',
    lead: 'Click a class: own, inherited, overridden – computed from the PlantUML.',
    inhalt: function () {
      return BAUTEIL.klassen({
        plantuml: [
          'abstract class Vehicle {', '  + Speed: int', '  + Drive(distance: double)',
          '  + Refuel(amount: double)', '}',
          'class Car extends Vehicle {', '  + Doors: int', '  + OpenDoor(door: int)', '}',
          'class Motorbike extends Vehicle {', '  - wheelieAllowed: bool', '  + Wheelie()', '}'
        ].join('\n'),
        belege: [{ klasse: 'Motorbike', hat: 'Refuel', erwartet: true }, { klasse: 'Motorbike', hat: 'OpenDoor', erwartet: false }]
      });
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'Click Motorbike: Refuel() is inherited, OpenDoor() it does not have.',
    material: 'Example from kern/bauteile.js (klassen)'
  });

  folien.push({
    kicker: 'The library',
    titel: 'Twelve components that already work',
    lead: 'The model reaches for them instead of inventing SVG every time – and their numbers are computed.',
    inhalt: '<div class="buehnenbild"><div class="bt-karten">' + [
      ['Automaton', 'states, type words'], ['Timeline', 'events and gaps'],
      ['Latency', 'protocols with a slider'], ['Classes', 'UML from PlantUML'],
      ['SQL', 'SELECT step by step'], ['Bit field', 'instructions bit by bit'],
      ['Pipeline', 'cycle by cycle, with hazards'], ['Memory map', 'addresses and regions'],
      ['Grid world', 'value iteration, γ'], ['Q-learning', 'learning by trying'],
      ['Network', 'one neuron after the other'], ['Backprop', 'the error runs backwards']
    ].map(function (b, i) {
      return '<div class="karte" data-ab="' + (Math.floor(i / 4) + 1) + '"><h3>' + b[0] + '</h3><p>' + b[1] + '</p></div>';
    }).join('') + '</div></div>',
    notizen: 'All twelve can be tried in the gallery on the website. In the workshop: menu Components.',
    material: 'kern/bauteile.js'
  });

  /* ================================================= Act 3: click through yourself */

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'Tour',
    inhalt: '<div class="zaesur"><p class="riesig">And this is how it is <span class="hervor">made</span>.</p>' +
      '<p class="aufgabe">From now on you click – on the glowing spot in the picture.</p></div>',
    notizen: 'The next slides are screenshots of the real workshop. Click the marked spot to go on.',
    material: QUELLE
  });

  folien.push(mitRundgang({
    kicker: 'Tour 1 · from folder to talk',
    titel: 'Your material in, a talk out',
    inhalt: rundgang('bau', [
      { bild: 'projekt', m: 'neu', t: 'New talk', s: 'The project is a folder with your notes and exercises.' },
      { bild: 'neuer-vortrag', m: 'anlegen', t: 'Create', s: 'Type a name – it becomes the folder.' },
      { bild: 'wunsch', m: 'bauen', t: 'Build talk', s: 'Say what it should show: topic, length, where from.' },
      { bild: 'gliederung', m: 'bauen', t: 'Build slides', s: 'Check the outline – every row can be changed.' },
      { bild: 'gebaut', m: 'alle', t: 'Apply all', s: 'Every slide was tried out. Only now is anything written.' },
      { bild: 'vortrag', m: 'buehne', t: 'Done', s: 'The talk runs – with a slider. Click the stage.', zoom: 1 }
    ]),
    notizen: 'The model reads the project, proposes an outline and builds slide by slide.'
  }));

  folien.push(mitRundgang({
    kicker: 'Tour 2 · point, don’t describe',
    titel: 'Point at the spot instead of describing it',
    inhalt: rundgang('aendern', [
      { bild: 'auswahl', m: 'ki', t: 'Adjust with AI', s: 'In select mode, click an element of the slide.' },
      { bild: 'chip', m: 'senden', t: 'Send', s: 'The selection goes with the request.', zoom: 1 },
      { bild: 'aendern', m: 'uebernehmen', t: 'Apply', s: 'A proposal with a test run and the difference line by line.' }
    ]),
    notizen: 'Or “Edit text”: then you change the text yourself – the same way to write.'
  }));

  folien.push(mitRundgang({
    kicker: 'Tour 3 · share',
    titel: 'One file that runs anywhere',
    inhalt: rundgang('teilen', [
      { bild: 'veroeffentlichen', m: 'veroeffentlichen', t: 'Publish', s: 'In the File menu.' },
      { bild: 'veroeffentlicht', m: 'meldung', t: 'Done', s: 'One .html file: double-click, offline, no Slidewright needed.' }
    ]),
    notizen: 'By mail, on Moodle, on a USB stick. Nothing from the workshop goes with it.'
  }));

  folien.push(mitRundgang({
    kicker: 'Tour 4 · the worksheet',
    titel: 'A worksheet from the same talk',
    inhalt: rundgang('blatt', [
      { bild: 'blatt-leer', m: 'erzeugen', t: 'Create worksheet', s: 'The tab above the stage.' },
      { bild: 'blatt-wunsch', m: 'senden', t: 'Send', s: 'The request is already there – change it freely.' },
      { bild: 'blatt-karte', m: 'uebernehmen', t: 'Apply', s: 'The model looked at its sheet before answering.' },
      { bild: 'blatt', m: 'loesung', t: 'Answers', s: 'The sheet for the class – without a single answer.' },
      { bild: 'loesung', m: 'veroeffentlichen', t: 'Publish', s: 'The model answers in red, with the same line breaks.' },
      { bild: 'blatt-veroeffentlicht', m: 'meldung', t: 'Done', s: 'Sheet and answers, each as HTML and PDF.' }
    ]),
    notizen: 'Every task names its source – printed small on the answer sheet.'
  }));

  /* ================================================= Act 4: why you can trust it */

  folien.push({
    kicker: 'Nothing happens behind your back',
    titel: 'One way, and you click',
    lead: 'The model never writes by itself. Every change takes the same way – your own too.',
    inhalt: '<div class="buehnenbild"><div class="kette">' +
      '<div class="station" data-ab="1"><b>1 · Read</b><h3>Only your project</h3><p>every file shows up at once</p></div>' +
      '<span class="kettenpfeil" data-ab="2">→</span>' +
      '<div class="station" data-ab="2"><b>2 · Test run</b><h3>Sealed off</h3><p>Chrome without network, with a picture</p></div>' +
      '<span class="kettenpfeil" data-ab="3">→</span>' +
      '<div class="station" data-ab="3"><b>3 · Difference</b><h3>Line by line</h3><p>you see what changes</p></div>' +
      '<span class="kettenpfeil" data-ab="4">→</span>' +
      '<div class="station" data-ab="4"><b>4 · Your click</b><h3>Undoable</h3><p>a snapshot first</p></div>' +
      '</div></div>',
    notizen: 'Numbers are checked, not invented: what a slide claims comes from your material or a component.',
    material: 'CLAUDE.md, rules 5 to 7'
  });

  folien.push({
    kicker: 'Your model, your way',
    titel: 'No service of ours in between',
    inhalt: '<div class="buehnenbild"><div class="breit"><div class="spalten drei">' +
      '<div class="karte" data-ab="1"><span class="nummer">recommended</span><h3>Anthropic API</h3><p>with your own key</p></div>' +
      '<div class="karte" data-ab="2"><span class="nummer">claude.ai plan</span><h3>Claude Code</h3><p>if it is installed</p></div>' +
      '<div class="karte" data-ab="3"><span class="nummer">ChatGPT plan</span><h3>Codex</h3><p>if it is installed</p></div>' +
      '</div><p class="aufgabe" data-ab="4">Whether the plan routes may be used this way is not yet settled with the providers.</p></div></div>',
    notizen: 'The key stays in your user folder; it only goes in, never back out.',
    material: 'README.md (caveat on the plans)'
  });

  folien.push({
    kicker: 'All free',
    titel: 'Take it and use it',
    inhalt: '<div class="buehnenbild"><div class="spalten vier breit">' +
      '<div class="karte zahlkarte" data-ab="1"><span class="zahlgross">0</span><p>accounts, counters, plans of ours</p></div>' +
      '<div class="karte zahlkarte" data-ab="2"><span class="zahlgross">1</span><p>file per talk, runs offline</p></div>' +
      '<div class="karte zahlkarte" data-ab="3"><span class="zahlgross">12</span><p>checked components</p></div>' +
      '<div class="karte zahlkarte" data-ab="4"><span class="zahlgross">MIT</span><p>for the whole project</p></div>' +
      '</div></div>',
    notizen: 'A zip for Windows: unpack, double-click Slidewright.cmd. No installation, no admin rights.',
    material: 'LICENSE, README.md'
  });

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'Go',
    inhalt: '<div class="zaesur"><p class="riesig">Your turn.</p>' +
      '<p class="aufgabe">Download: <a class="anl-link" data-bedienbar href="https://github.com/DavidBecht/slidewright/releases/latest">' +
      'github.com/DavidBecht/slidewright</a></p>' +
      '<p class="aufgabe">All components to try: <a class="anl-link" data-bedienbar ' +
      'href="https://davidbecht.github.io/slidewright/galerie.html">Gallery</a> · Details: <a class="anl-link" ' +
      'data-bedienbar href="https://davidbecht.github.io/slidewright/docs.html">Reference</a></p></div>',
    notizen: 'Unpack the zip, double-click Slidewright.cmd, open a folder with your material.',
    material: QUELLE
  });

  window.FOLIEN = folien;
})();
