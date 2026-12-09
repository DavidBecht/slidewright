/* Slidewright - Anleitung (englisch; Fassung von anleitung/de/folien.js - der Helfer ist derselbe).
   Die Bilder kommen aus bilder.js (werkzeug/anleitung_bilder.py, echte
   Werkstatt mit nachgebautem Modell); hier stehen nur die Folien und der
   Helfer bild(), der ein Bild mit nummerierten Markierungen zeichnet. */

(function () {
  'use strict';

  var folien = [];
  var A = window.ANLEITUNG || {};

  window.VORTRAG_DAUER = 10;

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  /* Ein Bildschirmfoto mit Markierungen.
     schritte: [{m: 'marke' oder 'anderesbild:marke' oder null, t: Titel, s: Satz}]
     Markierung n erscheint mit Schritt n; ein Klick auf sie oder ihre Zeile hebt beide hervor. */
  function bild(name, schritte, ganz) {
    var d = A[name];
    if (!d) return '<p class="anl-vorher">Picture "' + esc(name) + '" missing - run werkzeug/anleitung_bilder.py --sprache en.</p>';
    function rechteck(m) {
      if (!m) return null;
      if (Array.isArray(m)) {         // mehrere Elemente, eine Markierung
        var rs = m.map(rechteck).filter(Boolean);
        if (!rs.length) return null;
        var l = Math.min.apply(null, rs.map(function (q) { return q[0]; })),
          o = Math.min.apply(null, rs.map(function (q) { return q[1]; })),
          r = Math.max.apply(null, rs.map(function (q) { return q[0] + q[2]; })),
          u = Math.max.apply(null, rs.map(function (q) { return q[1] + q[3]; }));
        return [l, o, r - l, u - o];
      }
      var t = m.split(':');
      var q = t.length > 1 ? A[t[0]] : d;
      return q && q.p[t[t.length - 1]] || null;
    }
    // Ausschnitt: alle Markierungen samt Rand, im Seitenverhältnis 16:9
    var r = schritte.map(function (s) { return rechteck(s.m); }).filter(Boolean);
    var x0 = 0, y0 = 0, x1 = d.b, y1 = d.h;
    if (r.length && !ganz) {
      x0 = Math.min.apply(null, r.map(function (q) { return q[0]; })) - 70;
      y0 = Math.min.apply(null, r.map(function (q) { return q[1]; })) - 60;
      x1 = Math.max.apply(null, r.map(function (q) { return q[0] + q[2]; })) + 70;
      y1 = Math.max.apply(null, r.map(function (q) { return q[1] + q[3]; })) + 60;
      var w = Math.max(x1 - x0, 620), h = Math.max(y1 - y0, w * 0.52);
      w = Math.max(w, h / 0.52);
      var cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
      w = Math.min(w, d.b); h = Math.min(h, d.h);
      x0 = Math.max(0, Math.min(cx - w / 2, d.b - w));
      y0 = Math.max(0, Math.min(cy - h / 2, d.h - h));
      x1 = x0 + w; y1 = y0 + h;
    }
    var rad = Math.round((x1 - x0) / 45);
    var svg = '<svg class="anl-bild" viewBox="' + [x0, y0, x1 - x0, y1 - y0].map(Math.round).join(' ') +
      '" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Screenshot of the workshop">' +
      // Als Muster, nicht als <image>: so ist nur der Ausschnitt ein Element (die Pruefung
      // des Ueberstands misst jedes Element, auch was das SVG abschneidet)
      '<defs><pattern id="anl-' + name + '" patternUnits="userSpaceOnUse" x="0" y="0" width="' + d.b +
      '" height="' + d.h + '"><image href="' + d.src + '" x="0" y="0" width="' + d.b + '" height="' + d.h +
      '"/></pattern></defs>' +
      '<rect x="' + x0 + '" y="' + y0 + '" width="' + (x1 - x0) + '" height="' + (y1 - y0) + '" fill="url(#anl-' + name + ')"/>';
    var liste = '<ol class="anl-schritte">';
    var plaetze = [];
    schritte.forEach(function (s, i) {
      var nr = i + 1;
      var q = rechteck(s.m);
      if (q) {
        var px = q[0] - 6, py = q[1] - 6;
        // Die Nummer mittig über der Markierung, im Bild, und nie auf einer anderen
        var mx = Math.min(Math.max(px + (q[2] + 12) / 2, x0 + rad + 2), x1 - rad - 2);
        var my = Math.min(Math.max(py - rad - 3, y0 + rad + 2), y1 - rad - 2);
        while (plaetze.some(function (pl) { return Math.abs(pl[0] - mx) < rad * 2.3 && Math.abs(pl[1] - my) < rad * 2.3; })) {
          mx += rad * 2.4;
        }
        plaetze.push([mx, my]);
        svg += '<g class="marke ruhig" data-ab="' + nr + '" data-nr="' + nr + '" data-bedienbar>' +
          '<rect x="' + px + '" y="' + py + '" width="' + (q[2] + 12) + '" height="' + (q[3] + 12) + '" rx="8" ' +
          'vector-effect="non-scaling-stroke"/>' +
          '<circle cx="' + mx + '" cy="' + my + '" r="' + rad + '" vector-effect="non-scaling-stroke"/>' +
          '<text class="anl-nr" x="' + mx + '" y="' + (my + rad * 0.38) + '" text-anchor="middle" ' +
          'font-size="' + Math.round(rad * 1.1) + '">' + nr + '</text></g>';
      }
      liste += '<li data-ab="' + nr + '" data-nr="' + nr + '" data-bedienbar><span class="nr">' + nr + '</span>' +
        '<div><b>' + s.t + '</b><span class="text">' + s.s + '</span></div></li>';
    });
    svg += '</svg>';
    liste += '</ol>';
    return '<div class="anl"><div>' + liste + '</div>' +
      svg + '</div>';
  }

  function markieren(el, nr) {
    Array.prototype.forEach.call(el.querySelectorAll('[data-nr]'), function (e) {
      e.classList.toggle('an', String(nr) === e.getAttribute('data-nr'));
    });
  }

  // Für jede Bild-Folie dieselbe Bedienung
  function mitBild(f) {
    f.start = function (el) {
      function klick(e) {
        var z = e.target.closest && e.target.closest('[data-nr]');
        if (z && el.contains(z)) markieren(el, z.getAttribute('data-nr'));
      }
      el.addEventListener('click', klick);
      return function () { el.removeEventListener('click', klick); };
    };
    f.schritt = function (el, n) { markieren(el, n); };
    return f;
  }

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'Title',
    kicker: 'Slidewright · Guide',
    inhalt: '<p class="riesig">From your notes to a <span class="hervor">talk</span><br>– and a worksheet.</p>' +
      '<p class="aufgabe">Next with → or space · every number in a picture can be clicked</p>',
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'This guide is itself a Slidewright talk. Every picture comes from the real workshop.'
  });

  folien.push(mitBild({
    kicker: 'Step 1',
    titel: 'Open a project',
    inhalt: bild('projekt', [
      { m: null, t: 'Download and start', s: 'Download the zip from GitHub, unpack it, double-click <code>Slidewright.cmd</code>. No installation.' },
      { m: 'baum', t: 'Your material', s: '<i>File → Open project</i>: pick the folder with your notes and exercises. The model may read in it.' },
      { m: 'neu', t: 'New talk', s: 'A talk is a folder inside the project.' }
    ]),
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'A project is a folder you already have. Slidewright only writes into the talks inside it.'
  }));

  folien.push(mitBild({
    kicker: 'Step 2',
    titel: 'Give it a name',
    inhalt: bild('neuer-vortrag', [
      { m: 'name', t: 'Name', s: 'It becomes the folder and later the name of the published file.' },
      { m: 'anlegen', t: 'Create', s: 'The talk starts empty – a title slide, nothing else.' }
    ]),
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'The folder inside the project is suggested; you can change it.'
  }));

  folien.push(mitBild({
    kicker: 'Step 3',
    titel: 'Say what it should show',
    inhalt: bild('wunsch', [
      { m: 'eingabe', t: 'Your request', s: 'Topic, length, audience and where from – say “from notes/chapter-3.md, 15 minutes”.' },
      { m: 'bauen', t: 'Build talk', s: 'The model reads your material and proposes an outline.' }
    ]),
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'The line below the field says beforehand what goes out and what may be read.'
  }));

  folien.push(mitBild({
    kicker: 'Step 4',
    titel: 'Check the outline',
    inhalt: bild('gliederung', [
      { m: 'titel', t: 'One row per slide', s: 'Title, key point and source. Change, reorder or remove anything.' },
      { m: 'bauen', t: 'Build slides', s: 'Now the slides are built one by one – each is tried out right away.' }
    ]),
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'This is the cheapest moment to change something: before building.'
  }));

  folien.push(mitBild({
    kicker: 'Step 5',
    titel: 'Page through and apply',
    inhalt: bild('gebaut', [
      { m: 'liste', t: 'Every slide with a finding', s: 'Green means: runs and fits on the stage. Redo or drop single slides.' },
      { m: 'alle', t: 'Apply all', s: 'Only now is anything written – the old state stays in the history.' }
    ]),
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'Until this click, nothing is on disk.'
  }));

  folien.push(mitBild({
    kicker: 'The result',
    titel: 'A talk the audience can play with',
    inhalt: bild('vortrag', [
      { m: 'folien', t: 'The slides', s: 'One click opens a slide, ↑ ↓ move it, ✕ deletes it.' },
      { m: 'buehne', t: 'The stage', s: 'The slide really runs: here the audience drags the RTT, the times are computed.' }
    ]),
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'The numbers are computed on the slide, not made up by the model.'
  }));

  folien.push(mitBild({
    kicker: 'Change',
    titel: 'Change a slide',
    inhalt: bild('aendern', [
      { m: 'eingabe', t: 'A request for the slide', s: 'Say “the steps as cards”. Or pick an element on the stage and change it directly.' },
      { m: 'karte', t: 'The proposal', s: 'Tried out, with a picture and the difference line by line.' },
      { m: 'uebernehmen', t: 'Apply', s: 'Or discard. Every change can be undone in the history.' }
    ]),
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'There is one way to write: proposal, test run, difference, click.'
  }));

  folien.push(mitBild({
    kicker: 'Share',
    titel: 'Publish',
    inhalt: bild('veroeffentlichen', [
      { m: 'datei', t: 'File', s: 'The menu at the top left.' },
      { m: 'veroeffentlichen', t: 'Publish', s: 'Turns the talk into one single <code>.html</code> file.' }
    ]),
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'Present is in the same menu (F5).'
  }));

  folien.push(mitBild({
    kicker: 'Share',
    titel: 'One file that runs anywhere',
    inhalt: bild('veroeffentlicht', [
      { m: 'meldung', t: 'Done', s: 'The file sits next to the talk. Double-click, offline, without Slidewright.' },
      { m: null, t: 'Pass it on', s: 'By mail, on Moodle, on a USB stick or as a web page – it is yours.' }
    ]),
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'Nothing from the workshop goes with it: no chat, no paths, no material.'
  }));

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'Worksheet',
    inhalt: '<div class="zaesur"><p class="riesig">And now the <span class="hervor">worksheet</span>.</p>' +
      '<p class="aufgabe">from the same talk, with answers</p></div>',
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'One sheet per talk. It is made from the slides and your material.'
  });

  folien.push(mitBild({
    kicker: 'Worksheet · 1',
    titel: 'Open the sheet',
    inhalt: bild('blatt-leer', [
      { m: null, t: 'Worksheet', s: 'In the menu <i>File → Worksheet</i> or in the tab above the stage.' },
      { m: 'erzeugen', t: 'Create worksheet', s: 'Writes a request into the field below – you can still change it.' }
    ], true),
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'While the sheet is open, every request in the chat goes to the sheet, not to the slides.'
  }));

  folien.push(mitBild({
    kicker: 'Worksheet · 2',
    titel: 'Send the request',
    inhalt: bild('blatt-wunsch', [
      { m: 'eingabe', t: 'The request', s: 'How many tasks, how long, which kinds – change it freely.' },
      { m: 'senden', t: 'Send', s: 'The model lays out the sheet and looks at it before it answers.' }
    ]),
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'Nothing is sent by itself: the line below first shows what goes out.'
  }));

  folien.push(mitBild({
    kicker: 'Worksheet · 3',
    titel: 'Apply the proposal',
    inhalt: bild('blatt-karte', [
      { m: 'karte', t: 'The proposal', s: 'Which tasks, what is missing, whether it fits on the pages.' },
      { m: 'uebernehmen', t: 'Apply', s: 'As with slides – and undoable in the history.' }
    ]),
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'Every task names its source; it is printed small on the answer sheet.'
  }));

  folien.push(mitBild({
    kicker: 'Worksheet · 4',
    titel: 'Sheet and answers',
    inhalt: bild('loesung', [
      { m: ['blatt:umschalter', 'loesung'], t: 'Sheet or answers', s: 'Students get the sheet – without a single answer.' },
      { m: 'seite', t: 'The answers', s: 'The same sheet with the model answers in red, with the same line breaks.' },
      { m: 'veroeffentlichen', t: 'Publish', s: 'Writes both versions as HTML and PDF.' }
    ], true),
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'The student version is made by taking the answers out, not by hiding them.'
  }));

  folien.push(mitBild({
    kicker: 'Worksheet · 5',
    titel: 'Four files to print',
    inhalt: bild('blatt-veroeffentlicht', [
      { m: 'meldung', t: 'Done', s: 'Worksheet and answers, each as HTML and PDF, next to the talk.' },
      { m: null, t: 'Print or upload', s: 'The PDF for the copier, the HTML file for Moodle.' }
    ]),
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'When the talk changes, create the sheet again or adjust it in the chat.'
  }));

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'Go',
    inhalt: '<div class="zaesur"><p class="riesig">That is all.</p>' +
      '<p class="aufgabe">Download: <a class="anl-link" data-bedienbar href="https://github.com/DavidBecht/slidewright/releases/latest">' +
      'github.com/DavidBecht/slidewright/releases</a></p>' +
      '<p class="aufgabe">More detail: <a class="anl-link" data-bedienbar ' +
      'href="https://davidbecht.github.io/slidewright/docs.html">Reference</a></p></div>',
    material: 'Pictures: werkzeug/anleitung_bilder.py (the real workshop)',
    notizen: 'The reference describes the format of a talk, worksheets in detail and all changes.'
  });

  window.FOLIEN = folien;
})();
