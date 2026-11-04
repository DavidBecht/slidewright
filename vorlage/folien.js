/* Vorlage fuer einen Slidewright-Vortrag.

   Diese Datei laeuft - index.html im Browser oeffnen. Jede Folie zeigt ein
   Bauteil, und im Sprechzettel (Taste N) steht jeweils, wie es gebaut ist.
   Zum Anlegen eines echten Vortrags: den Ordner kopieren, hier alles
   ersetzen, die Beispiele als Nachschlagewerk behalten.

   Eine Folie ist ein Objekt:

     { akt, karte, kicker, titel, lead, inhalt, fuss,
       notizen, material, kurz, klasse, schritte, start(el), schritt(el, n) }

   Pflicht ist nichts davon. Elemente mit data-ab="n" erscheinen ab Klick n;
   die Zahl der Schritte zaehlt die Engine selbst. */

(function () {
  'use strict';

  var F = H.F;
  var folien = [];

  // Danach richtet sich die Uhr (Taste T)
  window.VORTRAG_DAUER = 20;

  // Beschriftung links unten, gruppiert zugleich die Uebersicht (Taste O)
  var AKT1 = 'Teil 1 · Die Bauteile';
  var AKT2 = 'Teil 2 · Zum Anfassen';
  var ENDE = 'Schluss';

  // Die Landkarte oben rechts. Kurze Woerter, sonst wird es eng.
  var TEILE = [
    { id: 'text', text: 'Text' },
    { id: 'bild', text: 'Bilder' },
    { id: 'daten', text: 'Daten' },
    { id: 'regler', text: 'Regler' }
  ];
  function karte(aktiv) {
    return function () { return H.landkarte(TEILE, aktiv); };
  }

  /* ------------------------------------------------------------- Folie 1 */

  folien.push({
    akt: AKT1,
    klasse: 'nacht mitte',
    kurz: 'Titel',
    kicker: 'Slidewright · Vorlage',
    inhalt: '<p class="riesig">Eine Präsentation,<br>' +
      'die eine <span class="hervor">Webseite</span> ist.</p>' +
      '<p class="lead" data-ab="1" style="margin-top:46px">Kein PowerPoint, kein Node, ' +
      'kein Build. Eine Datei pro Vortrag, der Rest ist geteilt.</p>',
    notizen: '<p><b>So ist diese Folie gebaut:</b> <code>klasse: "nacht mitte"</code> macht ' +
      'sie dunkel und zentriert. <code>&lt;p class="riesig"&gt;</code> ist die größte ' +
      'Schriftgröße, <code>.hervor</code> färbt ein Wort ein.</p>' +
      '<p>Der zweite Absatz trägt <code>data-ab="1"</code> und erscheint deshalb erst ' +
      'beim ersten Klick. Mehr muss man für eine Titelfolie nicht tun.</p>' +
      '<p>Das hier ist der Sprechzettel. Er wird nicht mitprojiziert — ' +
      '<kbd>N</kbd> blendet ihn ein und aus.</p>',
    material: 'Vorlage'
  });

  /* ------------------------------------------------------------- Folie 2 */

  folien.push({
    akt: AKT1, karte: karte('text'),
    kicker: 'Das Arbeitstier',
    titel: 'Karten, die nacheinander erscheinen',
    lead: 'Drei bis fünf Karten nebeneinander tragen die meisten Folien.',
    inhalt: function () {
      var k = [
        ['kicker, titel, lead', 'Der Kopf jeder Folie. Alle drei sind freiwillig.'],
        ['data-ab="n"', 'Dieses Element erscheint ab Klick n. Zählen muss man nicht.'],
        ['karte', 'Weißer Kasten mit Rand. <code>.betont</code> hebt einen hervor.']
      ];
      return '<div class="buehnenbild"><div class="spalten drei">' +
        k.map(function (s, i) {
          return '<div class="karte' + (i === 2 ? ' betont' : '') + '" data-ab="' + i + '">' +
            '<span class="nummer">Bauteil ' + (i + 1) + '</span>' +
            '<h3 class="fest" style="font-size:18px">' + s[0] + '</h3>' +
            '<p>' + s[1] + '</p></div>';
        }).join('') + '</div></div>' +
        '<p class="gross" data-ab="3" style="text-align:center">Und darunter ein Satz, ' +
        'der sagt, <span class="hervor">worauf es ankommt</span>.</p>';
    },
    schritte: 3,
    notizen: '<p><b>So ist diese Folie gebaut:</b> <code>inhalt</code> darf auch eine ' +
      'Funktion sein. Das lohnt sich, sobald sich etwas wiederholt — hier werden drei ' +
      'gleich gebaute Karten aus einer Liste erzeugt.</p>' +
      '<p>Oben rechts sitzt die <b>Landkarte</b>: <code>karte: karte("text")</code>. ' +
      'Sie zeigt, in welchem Teil wir gerade sind, und kommt aus ' +
      '<code>H.landkarte(TEILE, aktiv)</code>.</p>',
    material: 'Vorlage'
  });

  /* ------------------------------------------------------------- Folie 3 */

  folien.push({
    akt: AKT1, karte: karte('bild'),
    kicker: 'Zeichnen statt bebildern',
    titel: 'Keine einzige Bilddatei',
    lead: 'Alles ist SVG und wird im Code gebaut. Das bleibt am Beamer scharf, ' +
      'egal wie groß er ist — und lässt sich animieren.',
    inhalt: function () {
      return '<div class="buehnenbild">' + BILD.ablauf([
        { name: 'folien.js', unter: 'Text und Aufbau' },
        { name: 'bilder.js', unter: 'die Zeichnungen' },
        { name: 'Bühne', unter: '1280 × 720' }
      ]) + '</div>' +
      '<p class="gross" data-ab="3" style="text-align:center">Die Kästen tragen ihr ' +
      'eigenes <span class="fest">data-ab</span> — eine Zeichnung baut sich auf ' +
      'wie der Text.</p>';
    },
    schritte: 3,
    notizen: '<p><b>So ist diese Folie gebaut:</b> <code>BILD.ablauf(...)</code> steht in ' +
      '<code>bilder.js</code> und liefert SVG als Text zurück. Die Kästen kommen von ' +
      '<code>H.kasten()</code>, die Pfeile von <code>H.pfeil()</code>.</p>' +
      '<p>Jede Gruppe im SVG trägt <code>data-ab</code> und zusätzlich ' +
      '<code>class="ruhig"</code>. <b>ruhig</b> heißt: einblenden, aber nicht ' +
      'hereinwandern — eine Zeichnung soll nicht verrutschen.</p>' +
      '<p>Die Pfeilspitzen sind einmal in <code>index.html</code> definiert und heißen ' +
      '<code>spitze-p</code>, <code>-g</code>, <code>-s</code>, <code>-w</code>, ' +
      '<code>-r</code> für die fünf Farben.</p>',
    material: 'Vorlage'
  });

  /* ------------------------------------------------------------- Folie 4 */

  folien.push({
    akt: AKT1, karte: karte('daten'),
    kicker: 'Zahlen zeigen',
    titel: 'Eine Kurve, die sich selbst zeichnet',
    inhalt: function () {
      var werte = [];
      for (var i = 0; i <= 40; i++) werte.push(1 - Math.exp(-i / 9));
      return '<div class="buehnenbild" style="gap:50px">' +
        '<div><p class="diagrammtitel">Lernkurve</p>' +
        H.diagramm({
          breite: 560, hoehe: 320, xMax: 40, yMax: 1,
          yTicks: [0, 0.5, 1], xTicks: [0, 20, 40],
          xText: 'Durchläufe', yText: 'Erfolg',
          reihen: [{ werte: werte, farbe: F.primaer }]
        }) + '</div>' +
        '<div style="max-width:380px">' +
        '<div class="merkliste">' +
        '<div class="merkzeile" data-ab="1"><b>H</b><span style="font-size:16px">' +
        '<code>H.diagramm()</code> baut Achsen, Gitter und Pfade.</span></div>' +
        '<div class="merkzeile" data-ab="2"><b>CSS</b><span style="font-size:16px">' +
        'Die Pfade tragen <code>pathLength="1"</code> und sind erst unsichtbar.</span></div>' +
        '<div class="merkzeile" data-ab="3"><b>start</b><span style="font-size:16px">' +
        '<code>H.zeichne(el)</code> setzt die Klasse, die sie laufen lässt.</span></div>' +
        '</div></div></div>';
    },
    schritte: 3,
    start: function (el) {
      H.neu(el);
      H.loescheKurven(el);
      // Kurz warten, sonst ist der Startzustand noch nicht gesetzt und
      // der Uebergang faellt aus
      return H.folge([{ bei: 250, tu: function () { H.zeichne(el); } }]);
    },
    schritt: function (el, n) {
      // Beim Drucken wird start() aufgerufen und sofort wieder gestoppt -
      // der Timer oben kommt dann nie dran. schritt() laeuft dagegen einmal
      // mit dem letzten Schritt. Deshalb hier noch einmal, ohne Umweg.
      if (n >= 3) H.zeichne(el);
    },
    notizen: '<p><b>So ist diese Folie gebaut:</b> <code>start(el)</code> läuft, sobald die ' +
      'Folie aufgeht. Was es zurückgibt, wird beim Verlassen aufgerufen — so räumt man ' +
      'Timer und Intervalle wieder weg. <b>Das ist wichtig:</b> Ohne Stoppfunktion läuft ' +
      'eine Animation im Hintergrund weiter.</p>' +
      '<p><kbd>R</kbd> spielt die Folie noch einmal ab.</p>' +
      '<p>Die Werte sind hier ausgerechnet. Bei echten Messdaten gehören sie in eine ' +
      'eigene Datei — und in den Sprechzettel, woher sie kommen.</p>',
    material: 'Vorlage'
  });

  /* ------------------------------------------------------------- Folie 5 */

  folien.push({
    akt: AKT1, karte: karte('daten'),
    kicker: 'Schritt für Schritt umfärben',
    titel: 'schritt(el, n)',
    lead: 'Wenn sich bei jedem Klick etwas an derselben Zeichnung ändern soll, ' +
      'statt dass Neues erscheint.',
    inhalt: function () {
      return '<div class="buehnenbild mittig" style="gap:26px">' +
        H.bitreihe('10110010', { nummern: true, breite: 54 }) +
        '<p class="gross" style="text-align:center;font-size:22px" data-ab="1">' +
        'Dieselbe Reihe, drei Klicks — die Kästchen werden ' +
        '<span class="hervor">eingefärbt</span>, nicht ersetzt.</p></div>';
    },
    schritte: 3,
    schritt: function (el, n) {
      // Erst alles zurueck, dann faerben. Dann stimmt es auch rueckwaerts.
      el.querySelectorAll('.bitzelle').forEach(function (g) {
        g.querySelector('rect').setAttribute('stroke', F.leise);
        g.querySelector('rect').setAttribute('fill', F.karte);
        g.querySelector('text').setAttribute('fill', F.tinte);
      });
      var bereiche = [[0, 1, F.primaer], [2, 4, F.gut], [5, 7, F.warn]];
      bereiche.slice(0, n).forEach(function (b) {
        for (var i = b[0]; i <= b[1]; i++) {
          var g = el.querySelector('#zelle-' + i);
          if (!g) continue;
          g.querySelector('rect').setAttribute('stroke', b[2]);
          g.querySelector('rect').setAttribute('fill', H.weich(b[2]));
          g.querySelector('text').setAttribute('fill', b[2]);
        }
      });
    },
    notizen: '<p><b>So ist diese Folie gebaut:</b> <code>schritt(el, n)</code> läuft bei ' +
      'jedem Klick und bekommt die aktuelle Schrittzahl.</p>' +
      '<p><b>Die Regel dabei:</b> erst alles zurücksetzen, dann den Zustand für <i>n</i> ' +
      'herstellen. Dann stimmt es auch, wenn jemand zurückblättert — und beim Drucken, ' +
      'wo die Funktion einmal mit dem letzten Schritt aufgerufen wird.</p>' +
      '<p>Die Reihe kommt aus <code>H.bitreihe()</code>. Jedes Kästchen hat die id ' +
      '<code>zelle-0</code>, <code>zelle-1</code> … von links.</p>',
    material: 'Vorlage'
  });

  /* ------------------------------------------------------------- Folie 6 */

  folien.push({
    akt: AKT2, karte: karte('regler'),
    kicker: 'Zum Anfassen',
    titel: 'Eine Folie, an der man drehen kann',
    lead: 'Schieberegler, Knöpfe, ein kleines Programm — die Folien, an die man sich ' +
      'erinnert.',
    inhalt: '<div class="buehnenbild"><div class="werkbank">' +
      '<div class="regler kein-klick">' +
      '<label class="regel"><span class="regelkopf"><span>Bits</span><i id="anz-bits">8</i></span>' +
      '<input type="range" id="reg-bits" min="1" max="16" step="1" value="8">' +
      '<span class="regeltext">Wie viele Stellen hat die Zahl?</span></label>' +
      '</div>' +
      '<div class="ergebnis">' +
      '<div id="bitbild"></div>' +
      '<p class="ablesung" id="ablesung">—<small>verschiedene Werte</small></p>' +
      '</div></div></div>',
    start: function (el) {
      H.neu(el);
      var regler = el.querySelector('#reg-bits');
      var anzeige = el.querySelector('#anz-bits');
      var bild = el.querySelector('#bitbild');
      var ablesung = el.querySelector('#ablesung');

      function zeichnen() {
        var n = parseInt(regler.value, 10);
        anzeige.textContent = n;
        var muster = '';
        for (var i = 0; i < n; i++) muster += (i % 3 === 0 ? '1' : '0');
        bild.innerHTML = H.bitreihe(muster, { breite: Math.min(46, 640 / n) });
        ablesung.innerHTML = Math.pow(2, n).toLocaleString('de-AT') +
          '<small>verschiedene Werte bei ' + n + ' Bit</small>';
      }

      regler.addEventListener('input', zeichnen);
      zeichnen();
      return function () {};   // nichts laeuft weiter, aber die Form stimmt
    },
    notizen: '<p><b>So ist diese Folie gebaut:</b> Die Bedienelemente stehen im HTML, ' +
      '<code>start(el)</code> hängt die Ereignisse ein und zeichnet einmal.</p>' +
      '<p><b>Der Behälter braucht <code>class="kein-klick"</code>.</b> Sonst blättert ein ' +
      'Zug am Regler die Folie weiter — ein Klick irgendwo auf der Bühne geht nämlich ' +
      'vorwärts.</p>' +
      '<p>Beim Drucken wird <code>start()</code> für jede Folie einmal aufgerufen, damit ' +
      'auch solche Folien im PDF etwas zeigen statt leer zu bleiben.</p>',
    material: 'Vorlage'
  });

  /* ------------------------------------------------------------- Folie 7 */

  folien.push({
    akt: AKT2, karte: karte('regler'),
    kicker: 'Zwei Dinge gegenüberstellen',
    titel: 'Die Vergleichstabelle',
    inhalt: function () {
      var zeilen = [
        ['Wo es herkommt', 'PowerPoint-Datei', 'eine JavaScript-Datei'],
        ['Versionierbar', 'kaum', 'Zeile für Zeile', 1],
        ['Am Beamer', 'Pixelbilder', 'SVG, beliebig scharf', 1],
        ['Sprechzettel', 'eigene Ansicht', 'Taste N'],
        ['Als PDF', 'Export', 'Strg+P oder ein Skript']
      ];
      return '<div class="buehnenbild"><div class="vergleichstabelle">' +
        '<div class="vzeile vkopf"><span>Merkmal</span><span>klassisch</span>' +
        '<span>Slidewright</span></div>' +
        zeilen.map(function (z, i) {
          return '<div class="vzeile" data-ab="' + Math.floor(i / 2) + '"><b>' + z[0] + '</b>' +
            '<span' + (z[3] ? ' class="hebt"' : '') + '>' + z[1] + '</span>' +
            '<span' + (z[3] ? ' class="hebt"' : '') + '>' + z[2] + '</span></div>';
        }).join('') + '</div></div>' +
        '<p class="fuss" data-ab="3">Weitere fertige Muster: <span class="fest">.merkliste</span>, ' +
        '<span class="fest">.kette</span>, <span class="fest">.vokabelliste</span>, ' +
        '<span class="fest">.zahlkarte</span>, <span class="fest">.videokarte</span> — ' +
        'alle in kern/stil.css.</p>';
    },
    schritte: 3,
    notizen: '<p><b>So ist diese Folie gebaut:</b> <code>.vergleichstabelle</code> mit ' +
      '<code>.vzeile</code> je Zeile, drei Spalten. <code>.hebt</code> macht eine Zelle ' +
      'kräftiger — damit lenkt man den Blick auf die zwei, drei Zeilen, um die es ' +
      'wirklich geht.</p>' +
      '<p>Zwei Zeilen teilen sich einen Klick. Das hält die Zahl der Schritte klein; ' +
      'zehn Klicks für eine Tabelle langweilen.</p>',
    material: 'Vorlage'
  });

  /* ------------------------------------------------------------- Folie 8 */

  folien.push({
    akt: AKT2,
    klasse: 'nacht mitte',
    kurz: 'Jetzt ihr',
    inhalt: '<p class="riesig">Jetzt seid ihr dran.</p>' +
      '<div class="zaesur"><span class="aufgabe" data-ab="1">' +
      'Arbeitsblatt · Aufgabe 1</span></div>' +
      '<p class="lead" data-ab="2" style="margin-top:34px">Nach jedem Teil eine ' +
      'Arbeitsphase. Welche Aufgabe gemeint ist, steht im Sprechzettel.</p>',
    notizen: '<p><b>Die Zäsur-Folie.</b> Dunkel, zentriert, ein Satz. Auf der Folie selbst ' +
      'steht keine Aufgabennummer mehr als nötig — die Einzelheiten gehören hierher in ' +
      'den Sprechzettel, dann funktioniert der Vortrag auch ohne das Übungsmaterial.</p>' +
      '<p>So eine Folie alle 15 bis 20 Minuten: Das gliedert den Vortrag und macht aus ' +
      'einem Block ein Gerüst für mehrere Einheiten.</p>',
    material: 'Vorlage'
  });

  /* ------------------------------------------------------------- Folie 9 */

  folien.push({
    akt: ENDE,
    klasse: 'nacht mitte',
    kurz: 'Schluss',
    inhalt: '<p class="riesig">Eine Datei pro Vortrag.<br>' +
      '<span class="hervor">Der Rest ist geteilt.</span></p>' +
      '<div class="dreierliste" data-ab="1">' +
      '<span>folien.js</span><span>bilder.js</span><span>eigen.css</span></div>' +
      '<p class="lead" data-ab="2" style="margin-top:40px">Alles Weitere steht in ' +
      '<span class="fest">CLAUDE.md</span> eine Ebene höher.</p>',
    notizen: '<p>Schlussfolie: zurück zum Anfang, mit der Antwort.</p>' +
      '<p>Die drei Wörter unten sind <code>.dreierliste</code> — gut geeignet für das, ' +
      'was hängenbleiben soll.</p>',
    material: 'Vorlage'
  });

  window.FOLIEN = folien;
})();
