/* Slidewright - Helfer.
   MIT-Lizenz, (c) 2026 David Bechtold. Siehe LICENSE.

   Farben, Zeitsteuerung und die Zeichnungen, die in jedem Fach vorkommen.
   Alles liefert HTML-Text zurueck, der in eine Folie eingesetzt wird.

   Diese Datei wird nie je Vortrag angepasst. Was nur ein Vortrag braucht -
   eine Gitterwelt, eine Registerdatei, ein Zustandsdiagramm - gehoert in
   seine eigene bilder.js. */

window.H = (function () {
  'use strict';

  /* Dieselben Werte wie in stil.css. Sie stehen hier ein zweites Mal, weil
     Folien H.F als Hexwerte in ihre Zeichnungen schreiben. */
  var F = {
    primaer: '#4b3fd4',
    primaerWeich: '#ebe8fd',
    gut: '#11926b',
    gutWeich: '#e2f4ee',
    schlecht: '#d33b57',
    schlechtWeich: '#fce9ec',
    warn: '#c27608',
    warnWeich: '#fdf1dd',
    leise: '#6a6680',
    linie: '#ddd8f2',
    karte: '#ffffff',
    tinte: '#15131f',
    nachtAkzent: '#a99cff'
  };

  /* Mit einer Gestaltungsvorlage (thema.css, --thema: 1) kommen die Farben
     von dort - einmal beim Laden, weil Folien sie beim Laden einsetzen. Nur
     mit der Marke: linie weicht hier seit jeher von stil.css ab, und ein
     Vortrag, der :root in seiner eigen.css aendert, soll bleiben, wie er ist. */
  (function () {
    if (typeof document === 'undefined' || typeof getComputedStyle !== 'function') return;
    var s = getComputedStyle(document.documentElement);
    if (s.getPropertyValue('--thema').trim() !== '1') return;
    Object.keys(F).forEach(function (rolle) {
      var name = '--' + rolle.replace(/[A-Z]/g, function (z) { return '-' + z.toLowerCase(); });
      var wert = s.getPropertyValue(name).trim();
      if (/^#[0-9a-f]{6}$/i.test(wert)) F[rolle] = wert;
    });
  })();

  /** Der blasse Ton zu einer der Signalfarben. */
  function weich(farbe) {
    if (farbe === F.primaer) return F.primaerWeich;
    if (farbe === F.gut) return F.gutWeich;
    if (farbe === F.schlecht) return F.schlechtWeich;
    if (farbe === F.warn) return F.warnWeich;
    return F.karte;
  }

  /* --------------------------------------------------------- Zeitsteuerung */

  /** Fuehrt eine Liste von {bei, tu} aus und liefert eine Stoppfunktion. */
  function folge(schritte) {
    var ids = schritte.map(function (s) { return setTimeout(s.tu, s.bei); });
    return function () { ids.forEach(clearTimeout); };
  }

  /** setInterval mit Stoppfunktion. */
  function takt(ms, tu) {
    var id = setInterval(tu, ms);
    return function () { clearInterval(id); };
  }

  /** Mehrere Stoppfunktionen zu einer buendeln. */
  function stoppAlle(liste) {
    return function () {
      liste.forEach(function (s) { if (typeof s === 'function') s(); });
    };
  }

  /** Zahl von a nach b hochzaehlen, Dauer in ms. Liefert Stoppfunktion. */
  function zaehle(el, a, b, dauer, format) {
    var start = null;
    var id;
    format = format || function (x) { return Math.round(x).toLocaleString('de-AT'); };
    function tick(t) {
      if (start === null) start = t;
      var p = Math.min(1, (t - start) / dauer);
      el.textContent = format(a + (b - a) * (1 - Math.pow(1 - p, 3)));
      if (p < 1) id = requestAnimationFrame(tick);
    }
    id = requestAnimationFrame(tick);
    return function () { cancelAnimationFrame(id); };
  }

  function zufall(n) { return Math.floor(Math.random() * n); }

  /* ---------------------------------------------------- Einmal pro Aufbau */

  /** Alle einmal()-Marken einer Folie loeschen. Gehoert in jedes start(). */
  function neu(el) {
    Object.keys(el.dataset).forEach(function (k) {
      if (k.indexOf('einmal') === 0) delete el.dataset[k];
    });
  }

  /** tu() genau einmal je Folienaufbau ausfuehren, auch bei Klicks hin und her. */
  function einmal(el, name, tu) {
    var schluessel = 'einmal' + name;
    if (el.dataset[schluessel]) return;
    el.dataset[schluessel] = '1';
    tu();
  }

  /* ------------------------------------------------------- Bausteine: SVG */

  /** Rechteck mit Text, wie es in fast jeder Zeichnung vorkommt. */
  function kasten(o) {
    var rand = o.rand || F.primaer;
    var fuellung = o.fuellung || F.karte;
    var t = ['<rect x="' + o.x + '" y="' + o.y + '" width="' + o.b + '" height="' + o.h +
      '" rx="' + (o.rx === undefined ? 10 : o.rx) + '" fill="' + fuellung +
      '" stroke="' + rand + '" stroke-width="' + (o.strich || 2) + '"' +
      (o.id ? ' id="' + o.id + '"' : '') + '/>'];
    var mx = o.x + o.b / 2;
    if (o.text) {
      t.push('<text x="' + mx + '" y="' + (o.y + o.h / 2 + (o.unter ? -3 : 5)) +
        '" text-anchor="middle" font-size="' + (o.gross || 16) + '" font-weight="600" fill="' +
        (o.textfarbe || F.tinte) + '">' + o.text + '</text>');
    }
    if (o.unter) {
      t.push('<text x="' + mx + '" y="' + (o.y + o.h / 2 + 14) +
        '" text-anchor="middle" font-size="11" fill="' + F.leise + '">' + o.unter + '</text>');
    }
    return t.join('');
  }

  /** Die Pfeilspitzen aus der index.html heissen spitze-p, -g, -s, -w, -r. */
  function pfeil(x1, y1, x2, y2, farbe, spitze) {
    return '<path d="M ' + x1 + ' ' + y1 + ' L ' + x2 + ' ' + y2 + '" fill="none" stroke="' +
      (farbe || F.primaer) + '" stroke-width="2.2" marker-end="url(#spitze-' +
      (spitze || 'p') + ')"/>';
  }

  /* ------------------------------------------------------------ Diagramme */

  /**
   * Liniendiagramm. o:
   *   breite, hoehe, rand {oben, rechts, unten, links}
   *   xMax, yMax, yMin, yTicks, xTicks   (Tick: Zahl oder {wert, text})
   *   reihen: [{werte, xWerte, farbe, strich, id}]
   *   xText, yText, extra(X, Y)
   * Die Pfade tragen pathLength="1" und zeichnen sich selbst, sobald
   * zeichne() ihnen die Klasse "gezeichnet" gibt.
   */
  function diagramm(o) {
    var b = o.breite || 520;
    var h = o.hoehe || 300;
    var r = Object.assign({ oben: 18, rechts: 20, unten: 36, links: 52 }, o.rand || {});
    var iw = b - r.links - r.rechts;
    var ih = h - r.oben - r.unten;
    var xMax = o.xMax, yMax = o.yMax, yMin = o.yMin || 0;

    function X(x) { return r.links + (x / xMax) * iw; }
    function Y(y) { return r.oben + ih - ((y - yMin) / (yMax - yMin)) * ih; }

    var t = ['<svg viewBox="0 0 ' + b + ' ' + h + '" width="' + b + '" height="' + h + '">'];

    (o.yTicks || []).forEach(function (tick) {
      var wert = typeof tick === 'object' ? tick.wert : tick;
      var text = typeof tick === 'object' ? tick.text : String(tick).replace('.', ',');
      t.push('<line x1="' + X(0) + '" y1="' + Y(wert) + '" x2="' + X(xMax) + '" y2="' + Y(wert) +
        '" stroke="' + F.linie + '" stroke-width="1"/>');
      t.push('<text x="' + (X(0) - 10) + '" y="' + (Y(wert) + 4) +
        '" text-anchor="end" font-size="12" fill="' + F.leise + '">' + text + '</text>');
    });

    (o.xTicks || []).forEach(function (tick) {
      var wert = typeof tick === 'object' ? tick.wert : tick;
      var text = typeof tick === 'object' ? tick.text : String(tick);
      t.push('<text x="' + X(wert) + '" y="' + (Y(yMin) + 20) +
        '" text-anchor="middle" font-size="12" fill="' + F.leise + '">' + text + '</text>');
    });

    t.push('<line x1="' + X(0) + '" y1="' + Y(yMin) + '" x2="' + X(xMax) + '" y2="' + Y(yMin) +
      '" stroke="' + F.leise + '" stroke-width="1.5"/>');

    (o.reihen || []).forEach(function (reihe) {
      var d = reihe.werte.map(function (w, i) {
        var x = X(reihe.xWerte ? reihe.xWerte[i] : i * (xMax / (reihe.werte.length - 1)));
        return (i ? 'L' : 'M') + x.toFixed(1) + ' ' + Y(w).toFixed(1);
      }).join(' ');
      t.push('<path class="kurve" ' + (reihe.id ? 'data-kurve="' + reihe.id + '" ' : '') +
        'd="' + d + '" fill="none" stroke="' + reihe.farbe + '" stroke-width="' +
        (reihe.strich || 2.5) + '" stroke-linejoin="round" stroke-linecap="round" pathLength="1"/>');
    });

    if (o.xText) {
      t.push('<text x="' + X(xMax) + '" y="' + (Y(yMin) + 34) +
        '" text-anchor="end" font-size="12" fill="' + F.leise + '">' + o.xText + '</text>');
    }
    if (o.yText) {
      t.push('<text x="' + (X(0) - 10) + '" y="' + (r.oben - 6) +
        '" text-anchor="end" font-size="12" fill="' + F.leise + '">' + o.yText + '</text>');
    }
    if (o.extra) t.push(o.extra(X, Y));
    t.push('</svg>');
    return t.join('');
  }

  /** Kurven einer Folie zeichnen lassen. Ohne id alle. */
  function zeichne(wurzel, id) {
    var w = id ? wurzel.querySelectorAll('[data-kurve="' + id + '"]')
               : wurzel.querySelectorAll('.kurve');
    w.forEach(function (p) { p.classList.add('gezeichnet'); });
  }

  function loescheKurven(wurzel) {
    wurzel.querySelectorAll('.kurve').forEach(function (p) {
      p.classList.remove('gezeichnet');
    });
  }

  /* ---------------------------------------------------------- Punktraster */

  /** n Punkte als Raster - um zwei Zahlen sichtbar zu vergleichen.
      Jeder Punkt bekommt data-punkt="i". */
  function punktraster(n, spalten, farbe, groesse) {
    var d = groesse || 9, luft = d + 5;
    var zeilen = Math.ceil(n / spalten);
    var t = ['<svg viewBox="0 0 ' + (spalten * luft) + ' ' + (zeilen * luft) + '" width="' +
      (spalten * luft) + '" height="' + (zeilen * luft) + '">'];
    for (var i = 0; i < n; i++) {
      t.push('<circle data-punkt="' + i + '" cx="' + ((i % spalten) * luft + d / 2) +
        '" cy="' + (Math.floor(i / spalten) * luft + d / 2) + '" r="' + (d / 2) +
        '" fill="' + farbe + '"/>');
    }
    t.push('</svg>');
    return t.join('');
  }

  /** Reihe gleicher Plaetze - Speicher, Puffer, Versuchsreihe.
      Jeder Platz bekommt data-platz="i". */
  function plaetze(n, o) {
    o = o || {};
    var b = o.breite || 26, h = o.hoehe || 34, luft = o.luft || 4;
    var t = ['<svg viewBox="0 0 ' + (n * (b + luft)) + ' ' + h + '" width="' +
      (n * (b + luft)) + '" height="' + h + '">'];
    for (var i = 0; i < n; i++) {
      t.push('<rect data-platz="' + i + '" x="' + (i * (b + luft)) + '" y="0" width="' + b +
        '" height="' + h + '" rx="5" fill="' + (o.farbe || F.linie) + '" stroke="none"/>');
    }
    t.push('</svg>');
    return t.join('');
  }

  /** Ein Element einer Zeichnung einfaerben:
      H.faerbe(el, '[data-platz="3"]', H.F.gut) */
  function faerbe(wurzel, wahl, farbe) {
    var el = wurzel.querySelector(wahl);
    if (el) el.setAttribute('fill', farbe);
  }

  /* ------------------------------------------------------------- Bitreihe */

  /**
   * Eine Reihe beschrifteter Kaestchen - Bits, Flags, Zustaende, Zellen.
   *   werte    Zeichenkette oder Array, ein Eintrag je Kaestchen
   *   o.felder [{von, bis, name, farbe}] zeichnet Klammern darunter
   *   o.nummern  true nummeriert von links absteigend (15 ... 0)
   *   o.breite, o.hoehe
   * Jedes Kaestchen bekommt die id zelle-<n>, von links bei 0 beginnend.
   */
  function bitreihe(werte, o) {
    o = o || {};
    var liste = typeof werte === 'string' ? werte.split('') : werte;
    var zb = o.breite || 42, zh = o.hoehe || 46;
    var felder = o.felder || [];
    var n = liste.length;
    var breite = n * zb;
    var oben = o.nummern ? -22 : -6;
    var hoehe = zh + (felder.length ? 54 : 10);

    function feldVon(i) {
      for (var k = 0; k < felder.length; k++) {
        if (i >= felder[k].von && i <= felder[k].bis) return felder[k];
      }
      return null;
    }

    var t = ['<svg class="bitreihe" viewBox="-6 ' + oben + ' ' + (breite + 12) + ' ' +
      (hoehe - oben) + '" width="' + (breite + 12) + '" height="' + (hoehe - oben) + '">'];

    for (var i = 0; i < n; i++) {
      if (o.nummern) {
        t.push('<text x="' + (i * zb + zb / 2) + '" y="-8" text-anchor="middle" font-size="10" fill="' +
          F.leise + '">' + (n - 1 - i) + '</text>');
      }
      var f = feldVon(i);
      var farbe = f ? f.farbe : F.leise;
      t.push('<g id="zelle-' + i + '" class="bitzelle">' +
        '<rect x="' + (i * zb + 1.5) + '" y="0" width="' + (zb - 3) + '" height="' + zh +
        '" rx="6" fill="' + (f ? weich(farbe) : F.karte) + '" stroke="' + farbe +
        '" stroke-width="' + (f ? 2 : 1.3) + '"/>' +
        '<text x="' + (i * zb + zb / 2) + '" y="' + (zh / 2 + 7) +
        '" text-anchor="middle" font-size="20" font-weight="600" fill="' +
        (f ? farbe : F.tinte) + '">' + liste[i] + '</text></g>');
    }

    felder.forEach(function (fe) {
      var x1 = fe.von * zb + 2, x2 = (fe.bis + 1) * zb - 2, y = zh + 12;
      t.push('<g class="feldklammer">' +
        '<path d="M ' + x1 + ' ' + y + ' v 7 H ' + x2 + ' v -7" fill="none" stroke="' +
        fe.farbe + '" stroke-width="1.6"/>' +
        (fe.name ? '<text x="' + ((x1 + x2) / 2) + '" y="' + (y + 26) +
          '" text-anchor="middle" font-size="13" font-weight="600" fill="' + fe.farbe + '">' +
          fe.name + '</text>' : '') + '</g>');
    });

    t.push('</svg>');
    return t.join('');
  }

  /* ------------------------------------------------------------ Landkarte */

  /**
   * Die kleine Karte oben rechts: Wo im Vortrag sind wir gerade?
   * Eine Folie liefert sie als
   *     karte: function () { return H.landkarte(TEILE, 'avr'); }
   *   teile  [{id, text}] - kurze Woerter, zwei Spalten
   *   aktiv  id des laufenden Teils, wird rot
   */
  function landkarte(teile, aktiv) {
    var zb = 104, zh = 26, luft = 6;
    var zeilen = Math.ceil(teile.length / 2);
    var t = ['<svg viewBox="-2 -2 ' + (2 * zb + luft + 6) + ' ' + (zeilen * (zh + luft) + 6) +
      '" width="' + (2 * zb + luft + 6) + '" height="' + (zeilen * (zh + luft) + 6) +
      '" aria-hidden="true">'];
    teile.forEach(function (p, i) {
      var an = p.id === aktiv;
      var x = (i % 2) * (zb + luft);
      var y = Math.floor(i / 2) * (zh + luft);
      t.push('<rect x="' + x + '" y="' + y + '" width="' + zb + '" height="' + zh +
        '" rx="6" fill="' + (an ? F.schlechtWeich : F.karte) + '" stroke="' +
        (an ? F.schlecht : F.linie) + '" stroke-width="' + (an ? 1.8 : 1.2) + '"/>');
      t.push('<text x="' + (x + zb / 2) + '" y="' + (y + zh / 2 + 3.5) +
        '" text-anchor="middle" font-size="8.5" font-weight="' + (an ? '600' : '400') +
        '" fill="' + (an ? F.schlecht : F.leise) + '">' + p.text + '</text>');
    });
    t.push('</svg>');
    return t.join('');
  }

  /* ---------------------------------------------------------------- Video */

  /**
   * Videokarte. Der Klick oeffnet einen neuen Tab - eingebettet abspielen
   * scheitert von file:// aus regelmaessig mit "Fehler bei der Konfiguration
   * des Videoplayers".
   *     v = {id, titel, quelle, dauer}   id ist die YouTube-Kennung
   * Vor dem Vortrag einmal durchklicken: Videos verschwinden.
   */
  function videokarte(v, hinweis) {
    return '<div class="videoblock">' +
      '<a class="videokarte" href="https://www.youtube.com/watch?v=' + v.id +
      '" target="_blank" rel="noopener">' +
      '<span class="abspielen"></span>' +
      '<span class="videotitel">' + v.titel + '</span>' +
      '<span class="videoquelle">' + v.quelle + (v.dauer ? ' · ' + v.dauer : '') + '</span>' +
      '</a>' +
      '<p class="videofuss">Klick öffnet das Video in einem neuen Tab' +
      (hinweis ? ' · ' + hinweis : '') + '</p></div>';
  }

  /* ------------------------------------------------------------- Markdown */

  /**
   * Markdown zu HTML. Klein mit Absicht: genau das, was in einem
   * Sprechzettel vorkommt.
   *
   *   Absaetze durch Leerzeilen · # bis ### als Zwischenueberschrift
   *   - oder * fuer Listen · 1. fuer nummerierte · > fuer Zitate
   *   **fett** · *kursiv* · `code` · [Text](Adresse)
   *
   * Eingebettetes HTML bleibt stehen - <kbd>N</kbd> schreibt man weiter so.
   * Deshalb wird auch nichts maskiert: Der Text stammt von der vortragenden
   * Person, nicht aus dem Netz. Nur in `code` wird maskiert - damit man dort
   * endlich <p class="riesig"> schreiben kann statt &lt;p&gt;.
   *
   * Faengt der Text mit einem HTML-Blockelement an, geht er unveraendert
   * durch. Die Sprechzettel aelterer Vortraege sind in HTML geschrieben und
   * sollen bleiben, wie sie sind.
   */
  var HTML_BLOCK = /^\s*<(p|div|ul|ol|h[1-6]|table|blockquote|pre|figure|section)\b/i;

  function maskieren(s) {
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  function inline(s) {
    // `code` zuerst herausnehmen, sonst wirken die Regeln auch darin
    var code = [];
    s = s.replace(/`([^`]+)`/g, function (_, inhalt) {
      return '\u0000' + (code.push('<code>' + maskieren(inhalt) + '</code>') - 1) + '\u0000';
    });
    s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g,
      '<a href="$2" target="_blank" rel="noopener">$1</a>');
    s = s.replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
    s = s.replace(/(^|[^*\w])\*([^*\n]+)\*/g, '$1<em>$2</em>');
    s = s.replace(/(^|[^_\w])_([^_\n]+)_/g, '$1<em>$2</em>');
    return s.replace(/\u0000(\d+)\u0000/g, function (_, i) { return code[+i]; });
  }

  function markdown(text) {
    text = String(text === null || text === undefined ? '' : text);
    if (!text.trim()) return '';
    if (HTML_BLOCK.test(text)) return text;

    var aus = [];
    var zeilen = text.replace(/\r\n?/g, '\n').split('\n');
    var liste = null;            // 'ul' | 'ol' | null
    var absatz = [];

    function absatzSchliessen() {
      if (!absatz.length) return;
      aus.push('<p>' + inline(absatz.join(' ')) + '</p>');
      absatz = [];
    }
    function listeSchliessen() {
      if (liste) { aus.push('</' + liste + '>'); liste = null; }
    }
    function beidesSchliessen() { absatzSchliessen(); listeSchliessen(); }

    for (var i = 0; i < zeilen.length; i++) {
      var z = zeilen[i];
      if (!z.trim()) { beidesSchliessen(); continue; }

      var ueberschrift = z.match(/^(#{1,3})\s+(.*)$/);
      if (ueberschrift) {
        beidesSchliessen();
        var stufe = Math.min(6, ueberschrift[1].length + 3);
        aus.push('<h' + stufe + '>' + inline(ueberschrift[2]) + '</h' + stufe + '>');
        continue;
      }

      var zitat = z.match(/^\s*>\s?(.*)$/);
      if (zitat) {
        beidesSchliessen();
        aus.push('<blockquote>' + inline(zitat[1]) + '</blockquote>');
        continue;
      }

      var punkt = z.match(/^\s*[-*+]\s+(.*)$/);
      var nummer = z.match(/^\s*\d+[.)]\s+(.*)$/);
      if (punkt || nummer) {
        absatzSchliessen();
        var art = punkt ? 'ul' : 'ol';
        if (liste !== art) { listeSchliessen(); aus.push('<' + art + '>'); liste = art; }
        aus.push('<li>' + inline((punkt || nummer)[1]) + '</li>');
        continue;
      }

      listeSchliessen();
      absatz.push(z.trim());
    }
    beidesSchliessen();
    return aus.join('\n');
  }

  return {
    F: F,
    weich: weich,
    markdown: markdown,
    folge: folge,
    takt: takt,
    stoppAlle: stoppAlle,
    zaehle: zaehle,
    zufall: zufall,
    neu: neu,
    einmal: einmal,
    kasten: kasten,
    pfeil: pfeil,
    diagramm: diagramm,
    zeichne: zeichne,
    loescheKurven: loescheKurven,
    punktraster: punktraster,
    plaetze: plaetze,
    faerbe: faerbe,
    bitreihe: bitreihe,
    landkarte: landkarte,
    videokarte: videokarte
  };
})();
