/* slidewright:muster 1 - sample slides: structure and classes, the text is a placeholder */
(function () {
  'use strict';
  var F = H.F;
  var folien = [];

  folien.push({
    klasse: 'nacht mitte titelfolie',
    kurz: 'Title',
    inhalt: '<p class="riesig">Title of the talk</p><p class="lead">One sentence that says what it is about</p>',
    notizen: 'Placeholder.',
    material: '–'
  });

  folien.push({
    kicker: 'Section',
    titel: 'Three ideas side by side',
    lead: 'One sentence that connects them.',
    inhalt: '<div class="buehnenbild"><div class="spalten drei">' +
      '<div class="karte"><h3>Term A</h3><p>An explanation in one or two lines, no more.</p></div>' +
      '<div class="karte betont"><h3>Term B</h3><p>The card that matters most is <b class="hervor">emphasised</b>.</p></div>' +
      '<div class="karte"><h3>Term C</h3><p>An explanation in one or two lines, no more.</p></div>' +
      '</div></div>',
    fuss: 'Source: where the content comes from',
    notizen: 'Placeholder.',
    material: '–'
  });

  folien.push({
    kicker: 'Section',
    titel: 'Code on the left, explanation on the right',
    inhalt: '<div class="buehnenbild"><div class="spalten zwei">' +
      '<pre class="code klein"><span class="kom">// a short example</span>\n' +
      '<span class="schl">if</span> (condition) {\n  print(<span class="txt">"…"</span>);\n}</pre>' +
      '<div class="merkliste">' +
      '<div class="merkzeile"><b>a</b><span>What the first line means.</span></div>' +
      '<div class="merkzeile"><b>b</b><span>What <b class="gut">works</b>.</span></div>' +
      '<div class="merkzeile"><b>c</b><span>What <b class="schlecht">fails</b> and <b class="warn">why</b>.</span></div>' +
      '</div></div></div>',
    notizen: 'Placeholder.',
    material: '–'
  });

  folien.push({
    kicker: 'Section',
    titel: 'A value you can change',
    inhalt: '<div class="buehnenbild"><div class="spalten zwei">' +
      '<div class="regler kein-klick"><label class="regel"><span class="regelkopf">Value <i class="wert">5</i></span>' +
      '<input type="range" min="1" max="10" value="5" aria-label="Value"></label>' +
      '<div><button aria-pressed="true">with</button> <button aria-pressed="false">without</button></div></div>' +
      '<svg viewBox="0 0 500 220"><path d="M 20 190 H 480" stroke="' + F.linie + '" stroke-width="2"/>' +
      '<rect class="saeule" x="60" y="90" width="380" height="100" fill="' + F.primaerWeich + '" stroke="' +
      F.primaer + '" stroke-width="2"/></svg></div></div>',
    start: function (el) {
      var r = el.querySelector('input'), s = el.querySelector('.saeule'), k = el.querySelectorAll('button');
      function zeichne() {
        el.querySelector('.wert').textContent = r.value;
        s.setAttribute('width', 38 * r.value);
        s.setAttribute('opacity', k[0].getAttribute('aria-pressed') === 'true' ? 1 : 0.25);
      }
      function schalte(e) {
        k.forEach(function (x) { x.setAttribute('aria-pressed', String(x === e.target)); });
        zeichne();
      }
      r.addEventListener('input', zeichne);
      k.forEach(function (x) { x.addEventListener('click', schalte); });
      zeichne();
    },
    notizen: 'Placeholder.',
    material: '–'
  });

  folien.push({
    kicker: 'Section',
    titel: 'A component across the full width',
    inhalt: function () {
      return BAUTEIL.automat({
        zustaende: [
          { id: 'A', text: 'State A', start: true },
          { id: 'B', text: 'State B' },
          { id: 'C', text: 'Goal', ende: true }
        ],
        uebergaenge: [
          { von: 'A', zeichen: 'x', nach: 'B' }, { von: 'A', zeichen: 'y', nach: 'A' },
          { von: 'B', zeichen: 'x', nach: 'B' }, { von: 'B', zeichen: 'y', nach: 'C' },
          { von: 'C', zeichen: 'x', nach: 'B' }, { von: 'C', zeichen: 'y', nach: 'A' }
        ],
        eingabe: 'xxy',
        belege: [{ eingabe: 'xxy', erwartet: true }]
      });
    },
    start: BAUTEIL.start,
    schritt: BAUTEIL.schritt,
    notizen: 'Placeholder.',
    material: '–'
  });

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'Break',
    inhalt: '<div class="zaesur"><p class="riesig">Your turn</p><p class="aufgabe">Try it in pairs</p></div>',
    notizen: 'Placeholder.',
    material: '–'
  });

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'End',
    inhalt: '<p class="riesig">What stays</p>' +
      '<div class="dreierliste"><span>Word A</span><span>Word B</span><span>Word C</span></div>',
    notizen: 'Placeholder.',
    material: '–'
  });

  window.FOLIEN = folien;
})();
