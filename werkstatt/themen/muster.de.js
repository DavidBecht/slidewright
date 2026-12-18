/* slidewright:muster 1 - Musterfolien: Aufbau und Klassen, der Text ist Platzhalter */
(function () {
  'use strict';
  var F = H.F;
  var folien = [];

  folien.push({
    klasse: 'nacht mitte titelfolie',
    kurz: 'Titel',
    inhalt: '<p class="riesig">Titel des Vortrags</p><p class="lead">Ein Satz, der sagt, worum es geht</p>',
    notizen: 'Platzhalter.',
    material: '–'
  });

  folien.push({
    kicker: 'Abschnitt',
    titel: 'Drei Gedanken nebeneinander',
    lead: 'Ein Satz, der die drei verbindet.',
    inhalt: '<div class="buehnenbild"><div class="spalten drei">' +
      '<div class="karte"><h3>Begriff A</h3><p>Eine Erklärung in ein, zwei Zeilen, nicht mehr.</p></div>' +
      '<div class="karte betont"><h3>Begriff B</h3><p>Die Karte, auf die es ankommt, ist <b class="hervor">betont</b>.</p></div>' +
      '<div class="karte"><h3>Begriff C</h3><p>Eine Erklärung in ein, zwei Zeilen, nicht mehr.</p></div>' +
      '</div></div>',
    fuss: 'Quelle: woher der Inhalt kommt',
    notizen: 'Platzhalter.',
    material: '–'
  });

  folien.push({
    kicker: 'Abschnitt',
    titel: 'Links der Code, rechts die Erklärung',
    inhalt: '<div class="buehnenbild"><div class="spalten zwei">' +
      '<pre class="code klein"><span class="kom">// ein kurzes Beispiel</span>\n' +
      '<span class="schl">if</span> (bedingung) {\n  ausgeben(<span class="txt">"…"</span>);\n}</pre>' +
      '<div class="merkliste">' +
      '<div class="merkzeile"><b>a</b><span>Was die erste Zeile bedeutet.</span></div>' +
      '<div class="merkzeile"><b>b</b><span>Was <b class="gut">gut</b> geht.</span></div>' +
      '<div class="merkzeile"><b>c</b><span>Was <b class="schlecht">schiefgeht</b> und <b class="warn">warum</b>.</span></div>' +
      '</div></div></div>',
    notizen: 'Platzhalter.',
    material: '–'
  });

  folien.push({
    kicker: 'Abschnitt',
    titel: 'Eine Größe zum Verstellen',
    inhalt: '<div class="buehnenbild"><div class="spalten zwei">' +
      '<div class="regler kein-klick"><label class="regel"><span class="regelkopf">Größe <i class="wert">5</i></span>' +
      '<input type="range" min="1" max="10" value="5" aria-label="Größe"></label>' +
      '<div><button aria-pressed="true">mit</button> <button aria-pressed="false">ohne</button></div></div>' +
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
    notizen: 'Platzhalter.',
    material: '–'
  });

  folien.push({
    kicker: 'Abschnitt',
    titel: 'Ein Bauteil über die ganze Breite',
    inhalt: function () {
      return BAUTEIL.automat({
        zustaende: [
          { id: 'A', text: 'Zustand A', start: true },
          { id: 'B', text: 'Zustand B' },
          { id: 'C', text: 'Ziel', ende: true }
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
    notizen: 'Platzhalter.',
    material: '–'
  });

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'Zäsur',
    inhalt: '<div class="zaesur"><p class="riesig">Jetzt seid ihr dran</p><p class="aufgabe">Zu zweit ausprobieren</p></div>',
    notizen: 'Platzhalter.',
    material: '–'
  });

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'Schluss',
    inhalt: '<p class="riesig">Was bleibt</p>' +
      '<div class="dreierliste"><span>Wort A</span><span>Wort B</span><span>Wort C</span></div>',
    notizen: 'Platzhalter.',
    material: '–'
  });

  window.FOLIEN = folien;
})();
