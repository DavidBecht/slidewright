/* Slidewright - Bauteile.
   MIT-Lizenz, (c) 2026 David Bechtold. Siehe LICENSE.

   Gepruefte Erklaerstuecke, an denen das Publikum drehen kann. Eine Folie
   setzt eines so ein (Fahrplan 7):

     folien.push({
       titel: '…',
       inhalt: function () { return BAUTEIL.automat({ … }); },
       start: BAUTEIL.start,
       schritt: BAUTEIL.schritt
     });

   Jedes Bauteil liefert HTML-Text, vergibt keine einzige id (mehrere auf
   einer Seite stoeren sich nicht), zaehlt seine Schritte selbst (eigene
   data-ab-Marken) und stellt jeden Schritt aus dem Nichts her - so stimmt
   auch das PDF. Kein Zufall, kein Netz.

   Falsche Optionen werfen nicht: Das Bauteil zeichnet an seiner Stelle
   einen Befund und meldet ihn (mit ?pruefen als prueffehler) - eine weisse
   Seite waere die schlechtere Antwort.

   Was ein Bauteil kann, steht in seiner Definition (beschreibung, optionen
   als JSON-Schema, beispiel). Daraus liest die Werkstatt, was sie dem
   Modell sagt - es gibt keine zweite Beschreibung, die veralten kann.

   Diese Datei wird nie je Vortrag angepasst. Neue Bauteile kommen dazu;
   veroeffentlichte Optionen werden nie umbenannt (ein Bruch ist ein neuer
   Name). helfer.js, vortrag.js und stil.css bleiben davon unberuehrt. */

window.BAUTEIL = (function () {
  'use strict';

  var FASSUNG = 1;
  var DEF = {};          // Name -> Definition
  var INST = [];         // laufende Nummer - 1 -> {name, o, fehler, spiel, geschaltet, gestartet}
  var PRUEFEN = typeof location !== 'undefined' &&
    /(^|[?&])pruefen($|[=&])/.test(location.search || '');
  var meldungen = [];
  var stilDa = false;

  var api = {};

  /* ------------------------------------------------------------ Werkzeug */

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function farbe(rolle) {
    var F = (window.H && window.H.F) || {};
    return F[rolle] || F.primaer || '#4b3fd4';
  }

  var STIL = [
    '.bauteil { width: 100%; background: var(--karte); border: 1px solid var(--linie);',
    '  border-radius: 14px; padding: 14px 18px 12px; color: var(--tinte); box-sizing: border-box; }',
    '.bauteil svg { display: block; width: 100%; height: auto; max-height: 330px; }',
    '.bauteil svg text { font-family: var(--serifenlos); }',
    '.bt-marke { display: none; }',
    '.bt-unten { display: flex; align-items: center; justify-content: space-between; gap: 18px;',
    '  margin-top: 8px; min-height: 44px; }',
    '.bt-band { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; font-family: var(--fest); }',
    '.bt-bandtext { font-family: var(--fest); font-size: 14px; color: var(--leise); margin-right: 6px; }',
    '.bt-zeichen { min-width: 30px; padding: 3px 8px; border: 2px solid var(--linie);',
    '  border-radius: 8px; text-align: center; font-size: 19px; background: var(--karte); }',
    '.bt-zeichen.gelesen { color: var(--leise); background: var(--papier); }',
    '.bt-zeichen.jetzt { border-color: var(--primaer); color: var(--primaer); font-weight: 600; }',
    '.bt-urteil { font-family: var(--fest); font-size: 18px; font-weight: 600; }',
    '.bt-urteil.gut { color: var(--gut); } .bt-urteil.schlecht { color: var(--schlecht); }',
    '.bt-urteil.warn { color: var(--warn); }',
    '.bt-bedienung { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }',
    '.bt-bedienung button { font-family: var(--fest); font-size: 16px; min-width: 36px; padding: 4px 10px;',
    '  border: 1px solid var(--linie); border-radius: 8px; background: var(--papier); color: var(--tinte);',
    '  cursor: pointer; }',
    '.bt-bedienung button:hover { border-color: var(--primaer); color: var(--primaer); }',
    '.bt-befund { width: 100%; box-sizing: border-box; border: 2px dashed var(--schlecht);',
    '  border-radius: 14px; padding: 16px 20px; background: var(--schlecht-weich); color: var(--tinte);',
    '  font-family: var(--fest); font-size: 15px; text-align: left; }',
    '.bt-befund b { color: var(--schlecht); }',
    '@media print { .bt-bedienung { visibility: hidden; } }'
  ].join('\n');

  function stilEinsetzen() {
    if (stilDa || typeof document === 'undefined' || !document.head) return;
    stilDa = true;
    var s = document.createElement('style');
    s.setAttribute('data-bauteile', String(FASSUNG));
    s.textContent = STIL;
    document.head.appendChild(s);
  }

  /** Einen Befund melden: in der Konsole immer, mit ?pruefen als
      prueffehler. Erst, wenn die Seite steht - sonst hoert vortrag.js noch
      nicht zu (ein Bauteil kann schon beim Laden von folien.js entstehen). */
  function melden(text) {
    if (typeof console !== 'undefined' && console.warn) console.warn(text);
    if (!PRUEFEN) return;
    meldungen.push(text);
  }

  function meldungenAusgeben() {
    INST.forEach(function (inst, i) {
      if (inst.fehler) return;
      if (!inst.geschaltet || !inst.gestartet) {
        melden('Bauteil ' + inst.name + ' auf Folie ' + folieVon(i + 1) + ': nicht verdrahtet - ' +
               'die Folie braucht start: BAUTEIL.start und schritt: BAUTEIL.schritt.');
      }
    });
    var liste = meldungen;
    meldungen = [];
    liste.forEach(function (text) {
      try {
        window.dispatchEvent(new ErrorEvent('error', { message: text }));
      } catch (e) { /* sehr alter Browser: bleibt in der Konsole */ }
    });
  }

  function folieVon(nr) {
    if (typeof document === 'undefined') return '?';
    var w = document.querySelector('[data-bt="' + nr + '"]');
    var s = w && w.closest('.folie');
    return s ? s.getAttribute('data-nr') : '?';
  }

  if (PRUEFEN && typeof document !== 'undefined') {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', meldungenAusgeben);
    } else {
      setTimeout(meldungenAusgeben, 0);
    }
  }

  /* ------------------------------------------- Schema (JSON-Schema-Teil) */

  /* Genug JSON Schema, um Optionen zu pruefen und dem Modell zu nennen:
     type (auch als Liste), enum, minimum, maximum, minLength, maxLength,
     pattern, minItems, maxItems, items, properties, required,
     additionalProperties: false, default, description. */

  function typVon(w) {
    if (Array.isArray(w)) return 'array';
    if (w === null) return 'null';
    if (typeof w === 'number') return Number.isInteger(w) ? 'integer' : 'number';
    return typeof w;
  }

  function typPasst(w, typ) {
    var t = typVon(w);
    return t === typ || (typ === 'number' && t === 'integer');
  }

  function schemaPruefen(w, s, pfad, aus) {
    aus = aus || [];
    if (s.type) {
      var typen = Array.isArray(s.type) ? s.type : [s.type];
      if (!typen.some(function (t) { return typPasst(w, t); })) {
        aus.push(pfad + ': erwartet ' + typen.join(' oder ') + ', ist ' + typVon(w));
        return aus;
      }
    }
    if (s.enum && s.enum.indexOf(w) < 0) {
      aus.push(pfad + ': erlaubt sind nur ' + s.enum.map(function (e) { return JSON.stringify(e); }).join(', '));
    }
    if (typeof w === 'number') {
      if (s.minimum !== undefined && w < s.minimum) aus.push(pfad + ': mindestens ' + s.minimum);
      if (s.maximum !== undefined && w > s.maximum) aus.push(pfad + ': höchstens ' + s.maximum);
    }
    if (typeof w === 'string') {
      if (s.minLength !== undefined && w.length < s.minLength) {
        aus.push(pfad + ': mindestens ' + s.minLength + ' Zeichen');
      }
      if (s.maxLength !== undefined && w.length > s.maxLength) {
        aus.push(pfad + ': höchstens ' + s.maxLength + ' Zeichen');
      }
      if (s.pattern && !new RegExp(s.pattern).test(w)) aus.push(pfad + ': passt nicht zur Form ' + s.pattern);
    }
    if (Array.isArray(w)) {
      if (s.minItems !== undefined && w.length < s.minItems) aus.push(pfad + ': mindestens ' + s.minItems + ' Einträge');
      if (s.maxItems !== undefined && w.length > s.maxItems) aus.push(pfad + ': höchstens ' + s.maxItems + ' Einträge');
      if (s.items) w.forEach(function (x, i) { schemaPruefen(x, s.items, pfad + '[' + i + ']', aus); });
    }
    if (typVon(w) === 'object') {
      var props = s.properties || {};
      (s.required || []).forEach(function (k) {
        if (!(k in w)) aus.push(pfad + ': „' + k + '“ fehlt');
      });
      Object.keys(w).forEach(function (k) {
        if (props[k]) schemaPruefen(w[k], props[k], pfad + '.' + k, aus);
        else if (s.additionalProperties === false) aus.push(pfad + ': unbekannte Option „' + k + '“');
      });
    }
    return aus;
  }

  /** Eine Kopie mit Vorgaben - die Optionen der Folie bleiben unberuehrt. */
  function mitVorgaben(w, s) {
    if (typVon(w) === 'object' && s.properties) {
      var o = {};
      Object.keys(w).forEach(function (k) { o[k] = w[k]; });
      Object.keys(s.properties).forEach(function (k) {
        var p = s.properties[k];
        if (!(k in o) && p['default'] !== undefined) o[k] = JSON.parse(JSON.stringify(p['default']));
        if (k in o) o[k] = mitVorgaben(o[k], p);
      });
      return o;
    }
    if (Array.isArray(w) && s.items) return w.map(function (x) { return mitVorgaben(x, s.items); });
    return w;
  }

  /** Ein Schema als kurze Zeile fuer das Modell. */
  function schemaText(s) {
    var t = Array.isArray(s.type) ? s.type.join('|') : (s.type || '');
    if (s.enum) t = s.enum.map(function (e) { return JSON.stringify(e); }).join('|');
    var grenzen = [];
    if (s.minItems !== undefined || s.maxItems !== undefined) {
      grenzen.push((s.minItems || 0) + '–' + (s.maxItems !== undefined ? s.maxItems : '∞') + ' Einträge');
    }
    if (s.maxLength !== undefined) grenzen.push('höchstens ' + s.maxLength + ' Zeichen');
    if (s.minimum !== undefined || s.maximum !== undefined) {
      grenzen.push((s.minimum !== undefined ? s.minimum : '') + '–' + (s.maximum !== undefined ? s.maximum : ''));
    }
    if (s.items && s.items.properties) {
      t += ' von {' + Object.keys(s.items.properties).map(function (k) {
        var p = s.items.properties[k];
        var pflicht = (s.items.required || []).indexOf(k) >= 0;
        return k + (pflicht ? '' : '?') + ': ' + schemaText(p).split(' — ')[0];
      }).join(', ') + '}';
    } else if (s.items) {
      t += ' von ' + schemaText(s.items).split(' — ')[0];
    }
    return t + (grenzen.length ? ' (' + grenzen.join(', ') + ')' : '') +
      (s.description ? ' — ' + s.description : '');
  }

  /* ------------------------------------------------------------- Rahmen */

  function befund(name, fehler) {
    return '<div class="bt-befund" data-bauteil-fehler="' + esc(name) + '"><b>Bauteil ' + esc(name) +
      ': falsche Optionen</b><br>' + fehler.slice(0, 6).map(esc).join('<br>') +
      (fehler.length > 6 ? '<br>… und ' + (fehler.length - 6) + ' weitere' : '') + '</div>';
  }

  function aufruf(name, roh) {
    stilEinsetzen();
    var d = DEF[name];
    var nr = INST.length + 1;
    var schema = { type: 'object', properties: d.optionen.properties,
                   required: d.optionen.required, additionalProperties: false };
    var fehler = roh === undefined ? ['keine Optionen'] : schemaPruefen(roh, schema, name);
    var o = null;
    if (!fehler.length) {
      o = mitVorgaben(roh, schema);
      try {
        fehler = d.pruefe(o) || [];
      } catch (e) {
        fehler = ['Prüfung fehlgeschlagen: ' + (e && e.message || e)];
      }
    }
    if (fehler.length) {
      INST.push({ name: name, o: null, fehler: fehler });
      melden('Bauteil ' + name + ': ' + fehler.join('; '));
      return befund(name, fehler);
    }
    INST.push({ name: name, o: o, fehler: null, spiel: null, geschaltet: false, gestartet: false });
    var ab = o.ab || 1;
    var n = d.stufen(o);
    var marken = '';
    for (var k = 0; k < n; k++) {
      marken += '<span class="bt-marke ruhig" data-ab="' + (ab + k) + '" aria-hidden="true"></span>';
    }
    var html;
    try {
      html = d.zeichne(o, nr);
    } catch (e) {
      INST[nr - 1].fehler = ['Zeichnen fehlgeschlagen: ' + (e && e.message || e)];
      melden('Bauteil ' + name + ': ' + INST[nr - 1].fehler[0]);
      return befund(name, INST[nr - 1].fehler);
    }
    return '<div class="bauteil bauteil-' + name + '" data-bauteil="' + name + '" data-bt="' + nr + '">' +
      html + marken + '</div>';
  }

  function wurzeln(el) {
    if (!el || !el.querySelectorAll) return [];
    return Array.prototype.slice.call(el.querySelectorAll('[data-bauteil][data-bt]'));
  }

  function instanz(w) {
    var inst = INST[parseInt(w.getAttribute('data-bt'), 10) - 1];
    return inst && !inst.fehler && inst.name === w.getAttribute('data-bauteil') ? inst : null;
  }

  function lokal(inst, n) {
    var ab = inst.o.ab || 1;
    return Math.max(0, Math.min(DEF[inst.name].stufen(inst.o), n - ab + 1));
  }

  /** start(el): Bedienung anschliessen, Spielzustand von vorn. Liefert die
      Stoppfunktion. Laesst sich direkt als start der Folie setzen. */
  api.start = function (el) {
    var stopps = [];
    wurzeln(el).forEach(function (w) {
      var inst = instanz(w);
      if (!inst) return;
      var d = DEF[inst.name];
      inst.gestartet = true;
      inst.spiel = d.spielNeu ? d.spielNeu(inst.o) : {};
      inst.n = inst.n || 0;
      if (d.bedienen) {
        var neu = function () { d.stand(w, inst.o, lokal(inst, inst.n), inst.spiel); };
        var s = d.bedienen(w, inst.o, inst.spiel, neu);
        if (typeof s === 'function') stopps.push(s);
      }
      d.stand(w, inst.o, lokal(inst, inst.n), inst.spiel);
    });
    return function () { stopps.forEach(function (s) { s(); }); };
  };

  /** schritt(el, n): jeden Bauteil der Folie auf Schritt n stellen - aus
      jedem Zustand, ohne Timer. */
  api.schritt = function (el, n) {
    wurzeln(el).forEach(function (w) {
      var inst = instanz(w);
      if (!inst) return;
      inst.geschaltet = true;
      inst.n = n;
      if (!inst.spiel) inst.spiel = DEF[inst.name].spielNeu ? DEF[inst.name].spielNeu(inst.o) : {};
      DEF[inst.name].stand(w, inst.o, lokal(inst, n), inst.spiel);
    });
  };

  function definiere(name, d) {
    DEF[name] = d;
    api[name] = function (o) { return aufruf(name, o); };
  }

  /** Die Namen der Bauteile (ohne start und schritt). */
  api.namen = function () { return Object.keys(DEF).sort(); };

  api.fassung = FASSUNG;

  /** Was das Modell ueber jedes Bauteil wissen muss - aus der Definition. */
  api.beschreibungen = function () {
    return api.namen().map(function (name) {
      var d = DEF[name];
      var b = d.beschreibung;
      var props = d.optionen.properties;
      var zeilen = [
        '### BAUTEIL.' + name + '(optionen)',
        'Zweck: ' + b.zweck,
        'Passt für: ' + b.passt,
        'Passt nicht für: ' + b.passtNicht,
        'Optionen (Pflicht ohne ?):'
      ];
      Object.keys(props).forEach(function (k) {
        var pflicht = (d.optionen.required || []).indexOf(k) >= 0;
        zeilen.push('- ' + k + (pflicht ? '' : '?') + ': ' + schemaText(props[k]) +
          (props[k]['default'] !== undefined ? ' (Vorgabe ' + JSON.stringify(props[k]['default']) + ')' : ''));
      });
      zeilen.push('Schritte: ' + b.schritte);
      if (b.bedienung) zeilen.push('Bedienung: ' + b.bedienung);
      zeilen.push('Beispiel:', d.beispiel);
      return { name: name, text: zeilen.join('\n') };
    });
  };

  /** Nur fuer Pruefungen: Optionen pruefen, ohne zu zeichnen. */
  api.pruefen = function (name, o) {
    var d = DEF[name];
    if (!d) return ['Bauteil „' + name + '“ gibt es nicht'];
    var schema = { type: 'object', properties: d.optionen.properties,
                   required: d.optionen.required, additionalProperties: false };
    var f = schemaPruefen(o, schema, name);
    return f.length ? f : (d.pruefe(mitVorgaben(o, schema)) || []);
  };

  api._schema = schemaPruefen;   // fuer test.html

  /* ============================================================ automat */
  /* bauteil:automat */

  var AB_SCHEMA = { type: 'integer', minimum: 1, maximum: 30, 'default': 1,
    description: 'ab welchem Klick der erste Schritt kommt - nur nötig, wenn die Folie selbst ' +
                 'schon data-ab-Stufen hat' };

  /** Die Eingabe als Liste von Zeichen bzw. Ereignissen. */
  function symbole(e) {
    if (Array.isArray(e)) return e.slice();
    return Array.from(String(e || ''));
  }

  /** Den Automaten laufen lassen: {wege: [{von, nach, kante}], ende, haengt}. */
  function lauf(o, eingabe) {
    var start = o.zustaende.filter(function (z) { return z.start; })[0].id;
    var jetzt = start;
    var wege = [];
    for (var i = 0; i < eingabe.length; i++) {
      var k = -1;
      for (var j = 0; j < o.uebergaenge.length; j++) {
        var u = o.uebergaenge[j];
        if (u.von === jetzt && u.zeichen === eingabe[i]) { k = j; break; }
      }
      if (k < 0) return { start: start, wege: wege, ende: jetzt, haengt: { bei: i, zeichen: eingabe[i] } };
      wege.push({ von: jetzt, nach: o.uebergaenge[k].nach, kante: k });
      jetzt = o.uebergaenge[k].nach;
    }
    return { start: start, wege: wege, ende: jetzt, haengt: null };
  }

  function angenommen(o, r) {
    if (r.haengt) return false;
    return o.zustaende.some(function (z) { return z.id === r.ende && z.ende; });
  }

  // Masse der Zeichnung (viewBox), die Folie skaliert sie
  var AB = { breite: 1000, hoehe: 300, r: 36 };

  function lagen(o) {
    var n = o.zustaende.length;
    var pos = Object.create(null);
    if (o.anordnung === 'kreis' && n > 2) {
      // Eine flache Ellipse - die Buehne ist breit, nicht hoch. Bei gerader
      // Zahl um einen halben Platz gedreht, sonst saesse einer ganz unten
      // und seine Schleife liefe ins Band
      var cx = AB.breite / 2, cy = AB.hoehe / 2;
      var rx = Math.min(330, 150 + n * 26), ry = Math.min(130, 80 + n * 10);
      var versatz = n % 2 ? 0 : Math.PI / n;
      o.zustaende.forEach(function (z, i) {
        var w = -Math.PI / 2 + versatz + i * 2 * Math.PI / n;
        var x = cx + rx * Math.cos(w), y = cy + ry * Math.sin(w);
        // Nach aussen: die Schleife zur Seite, die Beschriftung nach oben
        // bzw. unten, der Startpfeil schraeg dazwischen - nichts kreuzt sich
        var sx = Math.cos(w) > 1e-9 ? 1 : (Math.cos(w) < -1e-9 ? -1 : 1);
        var sy = Math.sin(w) > 1e-9 ? 1 : -1;
        pos[z.id] = { x: x, y: y, w: sx > 0 ? 0 : Math.PI, i: i, sx: sx, sy: sy };
      });
    } else {
      var schritt = Math.min(210, (AB.breite - 200) / Math.max(1, n - 1));
      var links = AB.breite / 2 - schritt * (n - 1) / 2;
      o.zustaende.forEach(function (z, i) {
        pos[z.id] = { x: links + i * schritt, y: AB.hoehe / 2 + 4, w: null, i: i, sx: -1, sy: 1 };
      });
    }
    return pos;
  }

  function r1(x) { return Math.round(x * 10) / 10; }

  /** Kanten mit gleichem Paar (von, nach) werden eine Linie mit allen Zeichen. */
  function kantenGruppen(o) {
    var gruppen = [];
    var nach = Object.create(null);
    o.uebergaenge.forEach(function (u, i) {
      var k = u.von + '\u0000' + u.nach;
      if (!(k in nach)) { nach[k] = gruppen.length; gruppen.push({ von: u.von, nach: u.nach, kanten: [], zeichen: [] }); }
      gruppen[nach[k]].kanten.push(i);
      gruppen[nach[k]].zeichen.push(u.zeichen);
    });
    return gruppen;
  }

  /** Was gezeichnet ist, soll ganz zu sehen sein - der Rahmen der Zeichnung. */
  function kasten0() { return { x0: Infinity, y0: Infinity, x1: -Infinity, y1: -Infinity }; }
  function dazu(k, x, y, rx, ry) {
    rx = rx || 0; ry = ry === undefined ? rx : ry;
    k.x0 = Math.min(k.x0, x - rx); k.x1 = Math.max(k.x1, x + rx);
    k.y0 = Math.min(k.y0, y - ry); k.y1 = Math.max(k.y1, y + ry);
  }
  function textBreite(t, groesse) { return Array.from(String(t)).length * groesse * 0.56; }

  function kanteZeichnen(o, g, gi, pos, ids, k) {
    var a = pos[g.von], b = pos[g.nach], R = AB.r;
    var d, lx, ly;
    if (g.von === g.nach) {
      // Schleife: nach oben (Reihe) bzw. vom Mittelpunkt weg (Kreis)
      var w = a.w === null ? -Math.PI / 2 : a.w;
      var ux = Math.cos(w), uy = Math.sin(w);
      var px = -uy, py = ux;
      var s1x = a.x + R * (ux * 0.94 + px * 0.34), s1y = a.y + R * (uy * 0.94 + py * 0.34);
      var s2x = a.x + R * (ux * 0.94 - px * 0.34), s2y = a.y + R * (uy * 0.94 - py * 0.34);
      var hx = a.x + ux * R * 2.6, hy = a.y + uy * R * 2.6;
      d = 'M ' + r1(s1x) + ' ' + r1(s1y) + ' C ' + r1(s1x + ux * 70 + px * 34) + ' ' + r1(s1y + uy * 70 + py * 34) +
          ' ' + r1(s2x + ux * 70 - px * 34) + ' ' + r1(s2y + uy * 70 - py * 34) + ' ' + r1(s2x) + ' ' + r1(s2y);
      lx = hx; ly = hy + (uy < -0.5 ? -4 : uy > 0.5 ? 16 : 6);
      // Seitliche Schleife: die Beschriftung hinter die Spitze, nicht darauf
      if (Math.abs(ux) > 0.5) lx = hx + ux * (textBreite(g.zeichen.join(', '), 17) / 2 + 6);
      dazu(k, a.x + ux * R * 2.2, a.y + uy * R * 2.2, R * 0.6);
    } else {
      var dx = b.x - a.x, dy = b.y - a.y, len = Math.sqrt(dx * dx + dy * dy) || 1;
      var nx = dx / len, ny = dy / len;
      // Gibt es auch die Gegenrichtung, biegen sich beide auseinander
      var gegen = ids[g.nach + '\u0000' + g.von] !== undefined;
      var mx, my, hoch;
      if (a.w === null) {
        // Reihe: Nachbarn gerade, sonst ein Bogen - vorwaerts oben, rueckwaerts unten
        var weit = Math.abs(b.i - a.i) > 1;
        var h = weit ? Math.min(118, 26 + Math.abs(dx) * 0.16) : (gegen ? 30 : 0);
        hoch = dx > 0 ? -1 : 1;
        mx = (a.x + b.x) / 2;
        my = a.y + hoch * h * 2;
        if (!h) hoch = 0;
      } else {
        // Kreis: gerade, bei Gegenrichtung nach rechts der Richtung gebogen
        var h2 = gegen ? 36 : 0;
        mx = (a.x + b.x) / 2 - ny * h2 * 2;
        my = (a.y + b.y) / 2 + nx * h2 * 2;
        hoch = h2 ? (nx > 0 ? 1 : -1) : 0;
      }
      // Anfang und Ende am Kreisrand, zum Kontrollpunkt hin gedreht
      var a1x = mx - a.x, a1y = my - a.y, l1 = Math.sqrt(a1x * a1x + a1y * a1y) || 1;
      var b1x = mx - b.x, b1y = my - b.y, l2 = Math.sqrt(b1x * b1x + b1y * b1y) || 1;
      var sx = a.x + a1x / l1 * R, sy = a.y + a1y / l1 * R;
      var ex = b.x + b1x / l2 * (R + 3), ey = b.y + b1y / l2 * (R + 3);
      d = 'M ' + r1(sx) + ' ' + r1(sy) + ' Q ' + r1(mx) + ' ' + r1(my) + ' ' + r1(ex) + ' ' + r1(ey);
      lx = (sx + 2 * mx + ex) / 4;
      ly = (sy + 2 * my + ey) / 4 + (hoch > 0 ? 20 : -9);
      dazu(k, (sx + 2 * mx + ex) / 4, (sy + 2 * my + ey) / 4, 4);
    }
    var etikett = g.zeichen.join(', ');
    dazu(k, lx, ly - 6, textBreite(etikett, 17) / 2 + 4, 13);
    return '<g data-bt-teil="k' + gi + '">' +
      '<path d="' + d + '" fill="none" stroke="' + farbe('leise') + '" stroke-width="2" ' +
      'marker-end="url(#spitze-s)" data-bt-linie="1"/>' +
      '<text x="' + r1(lx) + '" y="' + r1(ly) + '" text-anchor="middle" font-size="17" ' +
      'font-family="var(--fest)" fill="' + farbe('tinte') + '">' + esc(g.zeichen.join(', ')) + '</text></g>';
  }

  function automatZeichnen(o) {
    var pos = lagen(o);
    var gruppen = kantenGruppen(o);
    var ids = Object.create(null);
    gruppen.forEach(function (g, i) { ids[g.von + '\u0000' + g.nach] = i; });
    var k = kasten0();
    var t = [];
    gruppen.forEach(function (g, i) { t.push(kanteZeichnen(o, g, i, pos, ids, k)); });
    o.zustaende.forEach(function (z, i) {
      var p = pos[z.id];
      var g = '<g data-bt-teil="z' + i + '">';
      if (z.start) {
        // Reihe: von links, ausser mittendrin (dort von links oben); Kreis:
        // von aussen, neben der Schleife
        var w = p.w === null ? (p.i === 0 ? Math.PI : -Math.PI * 0.75)
                             : Math.atan2(p.sy * 0.55, p.sx * 0.85);
        var ux = Math.cos(w), uy = Math.sin(w);
        dazu(k, p.x + ux * (AB.r + 46), p.y + uy * (AB.r + 46), 4);
        g += '<path d="M ' + r1(p.x + ux * (AB.r + 46)) + ' ' + r1(p.y + uy * (AB.r + 46)) + ' L ' +
             r1(p.x + ux * (AB.r + 4)) + ' ' + r1(p.y + uy * (AB.r + 4)) + '" stroke="' + farbe('tinte') +
             '" stroke-width="2" marker-end="url(#spitze-s)"/>';
      }
      g += '<circle cx="' + r1(p.x) + '" cy="' + r1(p.y) + '" r="' + AB.r + '" fill="' + farbe('karte') +
           '" stroke="' + farbe('leise') + '" stroke-width="2.4" data-bt-kreis="1"/>';
      if (z.ende) {
        g += '<circle cx="' + r1(p.x) + '" cy="' + r1(p.y) + '" r="' + (AB.r - 6) + '" fill="none" stroke="' +
             farbe('leise') + '" stroke-width="2" data-bt-ring="1"/>';
      }
      dazu(k, p.x, p.y, AB.r + 3);
      var ty = p.sy < 0 ? p.y - AB.r - 12 : p.y + AB.r + 22;
      if (z.text) dazu(k, p.x, ty - 5, textBreite(z.text, 14) / 2, 9);
      g += '<text x="' + r1(p.x) + '" y="' + r1(p.y + 6) + '" text-anchor="middle" font-size="19" ' +
           'font-weight="700" fill="' + farbe('tinte') + '">' + esc(z.id) + '</text>';
      if (z.text) {
        g += '<text x="' + r1(p.x) + '" y="' + r1(ty) + '" text-anchor="middle" font-size="14" ' +
             'fill="' + farbe('leise') + '">' + esc(z.text) + '</text>';
      }
      t.push(g + '</g>');
    });
    // Breit wie die Buehne (kleine Automaten werden nicht aufgeblasen), hoch
    // nur so viel, wie gezeichnet ist
    var rand = 10;
    var breite = Math.max(AB.breite, k.x1 - k.x0 + 2 * rand);
    var mitte = (k.x0 + k.x1) / 2;
    var vb = [r1(mitte - breite / 2), r1(k.y0 - rand), r1(breite), r1(k.y1 - k.y0 + 2 * rand)];
    t.unshift('<svg viewBox="' + vb.join(' ') + '" role="img" aria-label="' +
              esc('Zustandsautomat mit ' + o.zustaende.length + ' Zuständen') + '">');
    t.push('</svg>');
    t.push('<div class="bt-unten"><div class="bt-band" data-bt-teil="band"></div>' +
           '<div class="bt-urteil" data-bt-teil="urteil"></div></div>');
    if (o.bedienung) t.push('<div class="bt-bedienung kein-klick" data-bt-teil="bedienung"></div>');
    return t.join('');
  }

  function teil(w, name) { return w.querySelector('[data-bt-teil="' + name + '"]'); }

  function automatStand(w, o, n, spiel) {
    var eingabe = spiel.eingabe || symbole(o.eingabe);
    var k = spiel.geaendert ? eingabe.length : Math.min(n, eingabe.length);
    var r = lauf(o, eingabe.slice(0, k));
    var gruppen = kantenGruppen(o);
    var letzte = r.wege.length ? r.wege[r.wege.length - 1].kante : -1;
    var jetzt = r.ende;

    // Erst alles zuruecksetzen, dann den Stand aufbauen
    gruppen.forEach(function (g, gi) {
      var el = teil(w, 'k' + gi);
      if (!el) return;
      var heiss = g.kanten.indexOf(letzte) >= 0;
      var linie = el.querySelector('[data-bt-linie]');
      linie.setAttribute('stroke', heiss ? farbe('primaer') : farbe('leise'));
      linie.setAttribute('stroke-width', heiss ? '3.4' : '2');
      linie.setAttribute('marker-end', heiss ? 'url(#spitze-p)' : 'url(#spitze-s)');
      var tx = el.querySelector('text');
      tx.setAttribute('fill', heiss ? farbe('primaer') : farbe('tinte'));
      tx.setAttribute('font-weight', heiss ? '700' : '400');
    });
    var fertig = k >= eingabe.length || r.haengt;
    var ok = fertig && angenommen(o, r);
    o.zustaende.forEach(function (z, i) {
      var el = teil(w, 'z' + i);
      var hier = z.id === jetzt;
      var kreis = el.querySelector('[data-bt-kreis]');
      var ton = !hier ? 'leise' : (fertig ? (ok ? 'gut' : 'schlecht') : 'primaer');
      kreis.setAttribute('stroke', farbe(ton));
      kreis.setAttribute('stroke-width', hier ? '4' : '2.4');
      kreis.setAttribute('fill', hier ? (window.H && window.H.weich ? window.H.weich(farbe(ton)) : farbe('karte'))
                                      : farbe('karte'));
      var ring = el.querySelector('[data-bt-ring]');
      if (ring) ring.setAttribute('stroke', farbe(ton));
    });

    var band = teil(w, 'band');
    var h = '<span class="bt-bandtext">' + esc(o.eingabeText) + '</span>';
    if (!eingabe.length) h += '<span class="bt-zeichen gelesen">ε</span>';
    eingabe.forEach(function (s, i) {
      var art = i < r.wege.length ? ' gelesen' : (i === r.wege.length && !fertig ? ' jetzt' : '');
      if (r.haengt && i === r.haengt.bei) art = ' jetzt';
      h += '<span class="bt-zeichen' + art + '">' + esc(s) + '</span>';
    });
    band.innerHTML = h;

    var urteil = teil(w, 'urteil');
    if (!fertig) {
      urteil.className = 'bt-urteil';
      urteil.textContent = '';
    } else if (r.haengt) {
      urteil.className = 'bt-urteil warn';
      urteil.textContent = 'kein Übergang von ' + r.ende + ' mit „' + r.haengt.zeichen + '“ – abgelehnt';
    } else {
      urteil.className = 'bt-urteil ' + (ok ? 'gut' : 'schlecht');
      urteil.textContent = ok ? o.angenommenText : o.abgelehntText;
    }
  }

  function alphabet(o) {
    var a = [];
    o.uebergaenge.forEach(function (u) { if (a.indexOf(u.zeichen) < 0) a.push(u.zeichen); });
    return a;
  }

  function automatBedienen(w, o, spiel, neu) {
    var box = teil(w, 'bedienung');
    if (!box) return null;
    var knopf = function (text, titel, tu) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = text;
      b.title = titel;
      b.addEventListener('click', function (e) { e.stopPropagation(); tu(); neu(); });
      box.appendChild(b);
      return b;
    };
    box.innerHTML = '';
    var t = document.createElement('span');
    t.className = 'bt-bandtext';
    t.textContent = 'ausprobieren:';
    box.appendChild(t);
    alphabet(o).slice(0, 12).forEach(function (s) {
      knopf(s, '„' + s + '“ anhängen', function () {
        var e = spiel.geaendert ? spiel.eingabe : symbole(o.eingabe);
        if (e.length < 24) e = e.concat([s]);
        spiel.eingabe = e;
        spiel.geaendert = true;
      });
    });
    knopf('⌫', 'letztes Zeichen weg', function () {
      var e = spiel.geaendert ? spiel.eingabe : symbole(o.eingabe);
      spiel.eingabe = e.slice(0, -1);
      spiel.geaendert = true;
    });
    knopf('↺', 'zurück zur Eingabe der Folie', function () {
      spiel.eingabe = null;
      spiel.geaendert = false;
    });
    return function () { box.innerHTML = ''; };
  }

  var ZEICHEN = { type: 'string', minLength: 1, maxLength: 16 };
  var EINGABE = { type: ['string', 'array'], maxLength: 24, maxItems: 16, items: ZEICHEN,
    description: 'eine Zeichenkette (jedes Zeichen ein Schritt) oder eine Liste von Ereignissen' };

  definiere('automat', {
    fassung: 1,
    beschreibung: {
      zweck: 'Ein endlicher Zustandsautomat (deterministisch), der eine Eingabe Zeichen für ' +
        'Zeichen bzw. Ereignis für Ereignis abarbeitet: aktueller Zustand und genommener Übergang ' +
        'leuchten, am Ende steht „angenommen“ oder „abgelehnt“. Das Bauteil rechnet selbst - ' +
        'das Ergebnis kommt nie aus dem Modell.',
      passt: 'endliche Automaten in Theoretischer Informatik, reguläre Sprachen, Protokoll- und ' +
        'Lebenszyklen (Verbindung, Bestellung, Ampel) mit Ereignissen als Eingabe.',
      passtNicht: 'Kellerautomaten, Turingmaschinen, nichtdeterministische Automaten, mehr als ' +
        '8 Zustände, Diagramme ohne Eingabe (dafür eine Zeichnung).',
      schritte: 'ein Klick je Zeichen der Eingabe; die Engine zählt sie selbst - setze kein ' +
        '`schritte:`. Hat die Folie schon eigene data-ab-Stufen, verschiebt `ab` den ersten Schritt.',
      bedienung: 'mit `bedienung: true` (Vorgabe) kann das Publikum Zeichen anhängen, löschen ' +
        'und zurücksetzen; der Automat zeigt dann sofort den ganzen Lauf.'
    },
    optionen: {
      required: ['zustaende', 'uebergaenge', 'eingabe'],
      properties: {
        zustaende: { type: 'array', minItems: 1, maxItems: 8,
          description: 'genau einer mit start: true; ende: true für akzeptierende Zustände',
          items: { type: 'object', required: ['id'], additionalProperties: false, properties: {
            id: { type: 'string', minLength: 1, maxLength: 6, description: 'kurzer Name im Kreis, z. B. "q0"' },
            text: { type: 'string', maxLength: 28, description: 'Beschriftung unter dem Kreis' },
            start: { type: 'boolean' },
            ende: { type: 'boolean' }
          } } },
        uebergaenge: { type: 'array', minItems: 0, maxItems: 40,
          items: { type: 'object', required: ['von', 'zeichen', 'nach'], additionalProperties: false,
            properties: { von: { type: 'string', maxLength: 6 }, zeichen: ZEICHEN, nach: { type: 'string', maxLength: 6 } } } },
        eingabe: EINGABE,
        anordnung: { type: 'string', enum: ['reihe', 'kreis'], 'default': 'reihe' },
        eingabeText: { type: 'string', maxLength: 20, 'default': 'Eingabe' },
        angenommenText: { type: 'string', maxLength: 40, 'default': 'angenommen' },
        abgelehntText: { type: 'string', maxLength: 40, 'default': 'abgelehnt' },
        bedienung: { type: 'boolean', 'default': true },
        belege: { type: 'array', maxItems: 12,
          description: 'Beispiele aus dem Material: das Bauteil rechnet jedes nach und meldet, ' +
            'wenn das erwartete Ergebnis nicht stimmt',
          items: { type: 'object', required: ['eingabe', 'erwartet'], additionalProperties: false,
            properties: { eingabe: EINGABE, erwartet: { type: 'boolean' } } } },
        ab: AB_SCHEMA
      }
    },
    pruefe: function (o) {
      var f = [];
      var ids = Object.create(null);   // sonst gaebe es „toString“ schon (sicherheits-pruefer, 7a)
      o.zustaende.forEach(function (z) {
        if (ids[z.id]) f.push('Zustand „' + z.id + '“ steht doppelt');
        ids[z.id] = true;
      });
      var starts = o.zustaende.filter(function (z) { return z.start; }).length;
      if (starts !== 1) f.push('genau ein Zustand braucht start: true (sind ' + starts + ')');
      var gesehen = Object.create(null);
      o.uebergaenge.forEach(function (u, i) {
        if (!ids[u.von]) f.push('Übergang ' + (i + 1) + ': von „' + u.von + '“ – den Zustand gibt es nicht');
        if (!ids[u.nach]) f.push('Übergang ' + (i + 1) + ': nach „' + u.nach + '“ – den Zustand gibt es nicht');
        var k = u.von + '\u0000' + u.zeichen;
        if (gesehen[k]) f.push('von „' + u.von + '“ mit „' + u.zeichen + '“ gibt es zwei Übergänge – ' +
                               'der Automat muss deterministisch sein');
        gesehen[k] = true;
      });
      if (typeof o.eingabe === 'string' && Array.from(o.eingabe).length > 24) f.push('eingabe: höchstens 24 Zeichen');
      if (f.length) return f;
      (o.belege || []).forEach(function (b) {
        var ist = angenommen(o, lauf(o, symbole(b.eingabe)));
        if (ist !== b.erwartet) {
          f.push('Beleg „' + symbole(b.eingabe).join(Array.isArray(b.eingabe) ? ' ' : '') + '“: erwartet ' +
                 (b.erwartet ? 'angenommen' : 'abgelehnt') + ', der Automat ' + (ist ? 'nimmt an' : 'lehnt ab'));
        }
      });
      return f;
    },
    stufen: function (o) { return symbole(o.eingabe).length; },
    zeichne: automatZeichnen,
    spielNeu: function () { return { eingabe: null, geaendert: false }; },
    stand: automatStand,
    bedienen: automatBedienen,
    beispiel: [
      '{',
      '  titel: \'Ein Automat, der durch 3 teilbare Binärzahlen erkennt\',',
      '  inhalt: function () {',
      '    return BAUTEIL.automat({',
      '      zustaende: [',
      '        { id: \'R0\', text: \'Rest 0\', start: true, ende: true },',
      '        { id: \'R1\', text: \'Rest 1\' },',
      '        { id: \'R2\', text: \'Rest 2\' }',
      '      ],',
      '      uebergaenge: [',
      '        { von: \'R0\', zeichen: \'0\', nach: \'R0\' }, { von: \'R0\', zeichen: \'1\', nach: \'R1\' },',
      '        { von: \'R1\', zeichen: \'0\', nach: \'R2\' }, { von: \'R1\', zeichen: \'1\', nach: \'R0\' },',
      '        { von: \'R2\', zeichen: \'0\', nach: \'R1\' }, { von: \'R2\', zeichen: \'1\', nach: \'R2\' }',
      '      ],',
      '      eingabe: \'110\',',
      '      belege: [{ eingabe: \'110\', erwartet: true }, { eingabe: \'111\', erwartet: false }]',
      '    });',
      '  },',
      '  start: BAUTEIL.start,',
      '  schritt: BAUTEIL.schritt,',
      '  notizen: \'110 ist 6 – durch 3 teilbar, also landet der Automat in R0.\'',
      '}'
    ].join('\n')
  });

  /* /bauteil:automat */

  return api;
})();
