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
    // stil.css setzt fuer jedes SVG-text fill und font-size (13 px) - CSS
    // schlaegt Attribute, also kam keine Groesse und keine Hervorhebung der
    // Bauteile je an (gefunden mit BAUTEIL.klassen, 27. November 2026).
    // revert-layer laesst die Attribute wieder gelten, stil.css bleibt.
    '.bauteil svg text[font-size] { font-size: revert-layer; }',
    '.bauteil svg text[fill] { fill: revert-layer; }',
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
    '.bauteil svg [role="button"] { cursor: pointer; outline: none; }',
    '.bauteil svg [role="button"]:focus-visible [data-bt-punkt] { stroke-width: 4; }',
    '.bt-zs-text { font-size: 17px; line-height: 1.4; color: var(--tinte); max-width: 70%; }',
    '.bt-lz-annahme { font-family: var(--fest); font-size: 13px; color: var(--leise); margin-top: 2px; }',
    '.bt-bedienung label { display: inline-flex; align-items: center; gap: 8px; font-size: 15px;',
    '  margin-right: 14px; cursor: pointer; }',
    '.bt-bedienung input { accent-color: var(--primaer); cursor: pointer; }',
    '.bt-bedienung input[type="range"] { width: 260px; }',
    '.bt-lz-wert { font-family: var(--fest); font-size: 15px; min-width: 72px; }',
    '.bt-befund { width: 100%; box-sizing: border-box; border: 2px dashed var(--schlecht);',
    '  border-radius: 14px; padding: 16px 20px; background: var(--schlecht-weich); color: var(--tinte);',
    '  font-family: var(--fest); font-size: 15px; text-align: left; }',
    '.bt-befund b { color: var(--schlecht); }',
    '.bauteil-klassen svg { max-height: 330px; }',
    '.bauteil-klassen svg text.bt-kl-fest { font-family: var(--fest); }',
    '.bauteil svg [role="button"]:focus-visible [data-bt-kasten] { stroke-width: 4; }',
    '.bt-kl-text { font-size: 15px; line-height: 1.4; color: var(--tinte); height: 4.2em; overflow-y: auto; flex: 1; }',
    '.bt-kl-gut { color: var(--gut); font-weight: 600; } .bt-kl-geerbt { color: var(--primaer); font-weight: 600; }',
    '.bt-kl-warn { color: var(--warn); font-weight: 600; } .bt-kl-leise { color: var(--leise); }',
    '.bt-kl-schlecht { color: var(--schlecht); font-weight: 600; }',
    '.bt-kl-fest-text { font-family: var(--fest); }',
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
        // Nur eigene Eintraege: sonst galt „__proto__“, „constructor“ oder
        // „toString“ als bekannte Option (sicherheits-pruefer, 0.6.6)
        if (Object.prototype.hasOwnProperty.call(props, k)) schemaPruefen(w[k], props[k], pfad + '.' + k, aus);
        else if (s.additionalProperties === false) aus.push(pfad + ': unbekannte Option „' + k + '“');
      });
    }
    return aus;
  }

  /** Eine Kopie mit Vorgaben - die Optionen der Folie bleiben unberuehrt. */
  function mitVorgaben(w, s) {
    if (typVon(w) === 'object' && s.properties) {
      // Ein eigener Schluessel „__proto__“ setzt hier keinen Prototyp
      var o = {};
      Object.keys(w).forEach(function (k) {
        if (k !== '__proto__') o[k] = w[k];
      });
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
    } else if (s.properties) {
      // Ein Objekt als Option (latenz.regler): seine Felder gehoeren in die Zeile
      t += ' {' + Object.keys(s.properties).map(function (k) {
        var pflicht = (s.required || []).indexOf(k) >= 0;
        return k + (pflicht ? '' : '?') + ': ' + schemaText(s.properties[k]).split(' — ')[0];
      }).join(', ') + '}';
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

  /** Das Beispiel eines Bauteils - ein ganzes Folienobjekt als Text, fuer
      „Neue Folie mit Bauteil“ im Folienbaum (7b). */
  api.beispiel = function (name) {
    return Object.prototype.hasOwnProperty.call(DEF, name) ? DEF[name].beispiel : null;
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

  /* ========================================================== zeitstrahl */
  /* bauteil:zeitstrahl */

  /** Eine Zahl, wie sie auf der Folie steht: Komma, echtes Minus, keine
      Tausenderpunkte (1969 ist ein Jahr, nicht „1.969“). */
  function zahlText(x) {
    var r = Math.round(x * 1e6) / 1e6;
    return String(r).replace('.', ',').replace('-', '−');
  }

  function abstandWert(a, b) { return Math.round(Math.abs(b - a) * 1e6) / 1e6; }

  function abstandText(o, d) {
    var e = d === 1 && o.einheitEins ? o.einheitEins : o.einheit;
    return zahlText(d) + (e ? ' ' + e : '');
  }

  // Masse der Zeichnung (viewBox)
  var ZS = { breite: 1000, links: 70, rechts: 930, bahn: 30, bahnUnten: 20, r: 8 };

  /** Wo jedes Ereignis liegt und in welcher Bahn seine Beschriftungen stehen. */
  function zsLagen(o) {
    var e = o.ereignisse, n = e.length;
    var min = e[0].zeit, max = e[n - 1].zeit;
    var xs = e.map(function (z, i) {
      if (o.skala === 'gleichmaessig') {
        return n === 1 ? ZS.breite / 2 : ZS.links + i * (ZS.rechts - ZS.links) / (n - 1);
      }
      return max === min ? ZS.breite / 2 : ZS.links + (z.zeit - min) / (max - min) * (ZS.rechts - ZS.links);
    });
    // Beschriftungen in Bahnen, damit nichts uebereinander steht: jede in
    // die erste Bahn, in der links von ihr Platz ist
    function bahnen(breiten, hoechstens) {
      var rechts = [];
      return breiten.map(function (b, i) {
        var lx = Math.max(b / 2, Math.min(ZS.breite - b / 2, xs[i]));
        var l = 0;
        while (l < rechts.length && rechts[l] > lx - b / 2 - 10) l++;
        if (l >= hoechstens) {
          l = 0;
          for (var k = 1; k < rechts.length; k++) if (rechts[k] < rechts[l]) l = k;
        }
        rechts[l] = lx + b / 2;
        return { x: lx, bahn: l };
      });
    }
    var oben = bahnen(e.map(function (z) { return textBreite(z.titel, 16) + 8; }), 4);
    var unten = bahnen(e.map(function (z) { return textBreite(zahlText(z.zeit), 14) + 6; }), 2);
    var nOben = 1 + Math.max.apply(null, oben.map(function (b) { return b.bahn; }));
    var nUnten = 1 + Math.max.apply(null, unten.map(function (b) { return b.bahn; }));
    var achse = 14 + nOben * ZS.bahn + 14;
    return { xs: xs, oben: oben, unten: unten, achse: achse,
             spanne: achse + 26 + nUnten * ZS.bahnUnten + 6 };
  }

  function zeitstrahlZeichnen(o) {
    var L = zsLagen(o);
    var y = L.achse;
    var hoehe = L.spanne + 34;
    var t = ['<svg viewBox="0 0 ' + ZS.breite + ' ' + hoehe + '" role="img" aria-label="' +
             esc('Zeitstrahl mit ' + o.ereignisse.length + ' Ereignissen') + '"' +
             (o.bedienung ? ' class="kein-klick"' : '') + '>'];
    t.push('<line x1="30" y1="' + y + '" x2="968" y2="' + y + '" stroke="' + farbe('leise') +
           '" stroke-width="2" marker-end="url(#spitze-s)"/>');
    o.ereignisse.forEach(function (z, i) {
      var x = r1(L.xs[i]);
      var ty = y - 22 - L.oben[i].bahn * ZS.bahn;
      var zy = y + 26 + L.unten[i].bahn * ZS.bahnUnten;
      t.push('<g data-bt-teil="e' + i + '"' + (o.bedienung ? ' tabindex="0" role="button" ' +
             'aria-label="' + esc(z.titel + ', ' + zahlText(z.zeit)) + '"' : '') + '>' +
        '<line x1="' + x + '" y1="' + (y - ZS.r) + '" x2="' + x + '" y2="' + (ty + 6) + '" stroke="' +
        farbe('linie') + '" stroke-width="1.5" data-bt-stiel="1"/>' +
        '<circle cx="' + x + '" cy="' + y + '" r="20" fill="transparent"/>' +
        '<circle cx="' + x + '" cy="' + y + '" r="' + ZS.r + '" stroke-width="2.4" data-bt-punkt="1"/>' +
        '<text x="' + r1(L.oben[i].x) + '" y="' + ty + '" text-anchor="middle" font-size="16" ' +
        'font-weight="600" data-bt-titel="1">' + esc(z.titel) + '</text>' +
        '<text x="' + r1(L.unten[i].x) + '" y="' + zy + '" text-anchor="middle" font-size="14" ' +
        'font-family="var(--fest)" fill="' + farbe('leise') + '">' + esc(zahlText(z.zeit)) + '</text></g>');
    });
    t.push('<g data-bt-teil="spanne"></g></svg>');
    t.push('<div class="bt-unten"><div class="bt-zs-text" data-bt-teil="text"></div>' +
           '<div class="bt-urteil" data-bt-teil="abstand"></div></div>');
    if (o.bedienung) t.push('<div class="bt-bedienung kein-klick" data-bt-teil="bedienung"></div>');
    return t.join('');
  }

  function zeitstrahlStand(w, o, n, spiel) {
    var e = o.ereignisse;
    var wahl = (spiel.wahl || []).filter(function (i) { return i >= 0 && i < e.length; });
    var frei = wahl.length > 0;
    var hervor = frei ? wahl : (n > 0 ? [n - 1] : []);
    var L = zsLagen(o);

    // Erst alles zuruecksetzen, dann den Stand aufbauen
    e.forEach(function (z, i) {
      var g = teil(w, 'e' + i);
      if (!g) return;
      var da = frei || i < n;
      var heiss = hervor.indexOf(i) >= 0;
      g.setAttribute('opacity', da ? '1' : '0');
      var p = g.querySelector('[data-bt-punkt]');
      p.setAttribute('fill', heiss ? farbe('primaer') : farbe('karte'));
      p.setAttribute('stroke', heiss ? farbe('primaer') : farbe('tinte'));
      p.setAttribute('r', heiss ? String(ZS.r + 2) : String(ZS.r));
      var tt = g.querySelector('[data-bt-titel]');
      tt.setAttribute('fill', heiss ? farbe('primaer') : farbe('tinte'));
    });

    var text = teil(w, 'text');
    var zeige = hervor.length ? hervor[hervor.length - 1] : -1;
    text.innerHTML = zeige < 0 ? '' :
      '<b>' + esc(e[zeige].titel) + '</b> · ' + esc(zahlText(e[zeige].zeit)) +
      (e[zeige].text ? '<br>' + esc(e[zeige].text) : '');

    var abstand = teil(w, 'abstand');
    var spanne = teil(w, 'spanne');
    abstand.className = 'bt-urteil';
    abstand.textContent = '';
    spanne.innerHTML = '';
    var a = -1, b = -1;
    if (frei && wahl.length === 2) { a = Math.min(wahl[0], wahl[1]); b = Math.max(wahl[0], wahl[1]); }
    else if (!frei && n >= 2) { a = n - 2; b = n - 1; }
    if (a >= 0) {
      var d = abstandWert(e[a].zeit, e[b].zeit);
      abstand.textContent = (frei ? 'Abstand: ' : 'seit „' + e[a].titel + '“: ') + abstandText(o, d);
      if (frei) {
        // Eine Klammer unter den beiden - gerechnet vom Bauteil, nie vom Modell
        var y = L.spanne, x1 = r1(L.xs[a]), x2 = r1(L.xs[b]);
        spanne.innerHTML = '<path d="M ' + x1 + ' ' + (y - 8) + ' L ' + x1 + ' ' + y + ' L ' + x2 + ' ' + y +
          ' L ' + x2 + ' ' + (y - 8) + '" fill="none" stroke="' + farbe('primaer') + '" stroke-width="2"/>' +
          '<text x="' + r1((L.xs[a] + L.xs[b]) / 2) + '" y="' + (y + 22) + '" text-anchor="middle" ' +
          'font-size="16" font-weight="700" fill="' + farbe('primaer') + '">' + esc(abstandText(o, d)) + '</text>';
      }
    }
  }

  function zeitstrahlBedienen(w, o, spiel, neu) {
    var box = teil(w, 'bedienung');
    if (!box) return null;
    var weg = [];
    o.ereignisse.forEach(function (z, i) {
      var g = teil(w, 'e' + i);
      if (!g) return;
      var waehlen = function (ev) {
        if (ev.type === 'keydown' && ev.key !== 'Enter' && ev.key !== ' ') return;
        ev.stopPropagation();
        ev.preventDefault();
        var wahl = (spiel.wahl || []).slice();
        var k = wahl.indexOf(i);
        if (k >= 0) wahl.splice(k, 1);
        else { wahl.push(i); if (wahl.length > 2) wahl.shift(); }
        spiel.wahl = wahl;
        neu();
      };
      g.addEventListener('click', waehlen);
      g.addEventListener('keydown', waehlen);
      weg.push(function () { g.removeEventListener('click', waehlen); g.removeEventListener('keydown', waehlen); });
    });
    box.innerHTML = '';
    var t = document.createElement('span');
    t.className = 'bt-bandtext';
    t.textContent = 'Ereignis anklicken: Einzelheiten · zwei anklicken: Abstand';
    box.appendChild(t);
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = '↺';
    b.title = 'zurück zum Schritt der Folie';
    b.addEventListener('click', function (ev) { ev.stopPropagation(); spiel.wahl = []; neu(); });
    box.appendChild(b);
    return function () { weg.forEach(function (f) { f(); }); box.innerHTML = ''; };
  }

  var ZEIT = { type: 'number', description: 'Zeitpunkt als Zahl: Jahr, Sekunde, Takt - aus dem Material' };

  definiere('zeitstrahl', {
    fassung: 1,
    beschreibung: {
      zweck: 'Ereignisse auf einer Zeitachse, Klick für Klick aufgedeckt; das jeweils neue ' +
        'leuchtet und nennt den Abstand zum vorigen. Lage und Abstände rechnet das Bauteil aus ' +
        'den Zeitpunkten - eine Zahl steht nur einmal da, nie vom Modell ausgerechnet.',
      passt: 'Geschichte eines Fachs (Sprachversionen, Standards), Abläufe mit Zeitmarken ' +
        '(Takte, Messpunkte), Projektphasen.',
      passtNicht: 'Wartezeiten aus Nachrichten zwischen Beteiligten (Anfrage, Handshake, ' +
        'Datenbankaufruf - dafür BAUTEIL.latenz), mehr als 12 Ereignisse, Zeiträume mit Dauer ' +
        '(Balken/Gantt), Abläufe ohne ' +
        'Zeitwerte (dafür Karten), Daten mit Tag und Monat (dafür die Zeit als Zahl umrechnen ' +
        'oder Karten).',
      schritte: 'ein Klick je Ereignis; die Engine zählt sie selbst - setze kein `schritte:`. ' +
        'Hat die Folie schon eigene data-ab-Stufen, verschiebt `ab` den ersten Schritt.',
      bedienung: 'mit `bedienung: true` (Vorgabe) klickt das Publikum ein Ereignis an und sieht ' +
        'seinen Text, bei zwei den Abstand dazwischen.'
    },
    optionen: {
      required: ['ereignisse'],
      properties: {
        ereignisse: { type: 'array', minItems: 2, maxItems: 12,
          description: 'zeitlich aufsteigend; jeder titel nur einmal',
          items: { type: 'object', required: ['zeit', 'titel'], additionalProperties: false, properties: {
            zeit: ZEIT,
            titel: { type: 'string', minLength: 1, maxLength: 28, description: 'kurz, über der Achse' },
            text: { type: 'string', maxLength: 140, description: 'erscheint, wenn das Ereignis dran ist' }
          } } },
        einheit: { type: 'string', maxLength: 12, 'default': '',
          description: 'für Abstände, z. B. "Jahre", "ms", "Takte"' },
        einheitEins: { type: 'string', maxLength: 12, description: 'für einen Abstand von genau 1, z. B. "Jahr"' },
        skala: { type: 'string', enum: ['linear', 'gleichmaessig'], 'default': 'linear',
          description: 'linear zeigt die echten Abstände; gleichmaessig, wenn Ereignisse dicht gedrängt liegen' },
        bedienung: { type: 'boolean', 'default': true },
        belege: { type: 'array', maxItems: 12,
          description: 'Abstände aus dem Material: das Bauteil rechnet jeden nach und meldet, wenn er nicht stimmt',
          items: { type: 'object', required: ['von', 'bis', 'abstand'], additionalProperties: false,
            properties: { von: { type: 'string', maxLength: 28, description: 'titel eines Ereignisses' },
                          bis: { type: 'string', maxLength: 28, description: 'titel eines Ereignisses' },
                          abstand: { type: 'number' } } } },
        ab: AB_SCHEMA
      }
    },
    pruefe: function (o) {
      var f = [];
      var titel = Object.create(null);
      o.ereignisse.forEach(function (z, i) {
        if (!isFinite(z.zeit)) f.push('Ereignis ' + (i + 1) + ': zeit ist keine endliche Zahl');
        if (titel[z.titel] !== undefined) f.push('Ereignis „' + z.titel + '“ steht doppelt');
        titel[z.titel] = i;
        if (i > 0 && z.zeit < o.ereignisse[i - 1].zeit) {
          f.push('Ereignis ' + (i + 1) + ' („' + z.titel + '“) liegt vor dem davor - zeitlich aufsteigend ordnen');
        }
      });
      if (f.length) return f;
      (o.belege || []).forEach(function (b) {
        var a = titel[b.von], z = titel[b.bis];
        if (a === undefined) { f.push('Beleg: von „' + b.von + '“ – das Ereignis gibt es nicht'); return; }
        if (z === undefined) { f.push('Beleg: bis „' + b.bis + '“ – das Ereignis gibt es nicht'); return; }
        var ist = abstandWert(o.ereignisse[a].zeit, o.ereignisse[z].zeit);
        if (Math.abs(ist - b.abstand) > 1e-9 * Math.max(1, Math.abs(ist))) {
          f.push('Beleg „' + b.von + '“ bis „' + b.bis + '“: erwartet ' + zahlText(b.abstand) +
                 ', aus den Zeitpunkten sind es ' + zahlText(ist));
        }
      });
      return f;
    },
    stufen: function (o) { return o.ereignisse.length; },
    zeichne: zeitstrahlZeichnen,
    spielNeu: function () { return { wahl: [] }; },
    stand: zeitstrahlStand,
    bedienen: zeitstrahlBedienen,
    beispiel: [
      '{',
      '  titel: \'Wie Python erwachsen wurde\',',
      '  inhalt: function () {',
      '    return BAUTEIL.zeitstrahl({',
      '      ereignisse: [',
      '        { zeit: 1994, titel: \'Python 1.0\' },',
      '        { zeit: 2000, titel: \'Python 2.0\', text: \'List Comprehensions, Garbage Collector für Zyklen\' },',
      '        { zeit: 2008, titel: \'Python 3.0\', text: \'bricht bewusst mit 2.x: print() als Funktion, Text als Unicode\' },',
      '        { zeit: 2020, titel: \'Ende von Python 2\', text: \'keine Fehlerbehebungen mehr für 2.7\' }',
      '      ],',
      '      einheit: \'Jahre\',',
      '      einheitEins: \'Jahr\',',
      '      belege: [{ von: \'Python 3.0\', bis: \'Ende von Python 2\', abstand: 12 }]',
      '    });',
      '  },',
      '  start: BAUTEIL.start,',
      '  schritt: BAUTEIL.schritt,',
      '  notizen: \'Zwölf Jahre liefen 2 und 3 nebeneinander - so lange dauert ein Bruch.\'',
      '}'
    ].join('\n')
  });

  /* /bauteil:zeitstrahl */

  /* ============================================================== latenz */
  /* bauteil:latenz */

  /* Wofuer eine Wartezeit draufgeht: Beteiligte als Bahnen, die Zeit
     waagrecht, jede Nachricht ein schraeger Pfeil (die Schraege ist ihre
     Dauer), Arbeit ein Balken auf einer Bahn. Ein Regler (meist die RTT)
     macht die absolute Latenz zum Parameter - die Folie behauptet Struktur,
     keinen Messwert. Feste Dauern nur mit quelle (Regel 5). Kein
     Protokollwissen: was ein Handshake ist, steht auf der Folie. */

  var LZ = { breite: 1000, links: 130, rechts: 960, oben: 34 };

  function lzDauer(s, wert) { return s.faktor !== undefined ? s.faktor * wert : s.dauer; }

  function lzRund(x) { return Math.round(x * 1e6) / 1e6; }

  function lzAnVorgabe(o) {
    var an = Object.create(null);
    o.phasen.forEach(function (p) { an[p.id] = p.an; });
    return an;
  }

  function lzAlleAn(o) {
    var an = Object.create(null);
    o.phasen.forEach(function (p) { an[p.id] = true; });
    return an;
  }

  /** Die Schritte, die bei diesen Phasen laufen, mit Anfang und Ende -
      streng nacheinander, jeder beginnt, wenn der vorige endet. */
  function lzAblauf(o, wert, an) {
    var t = 0, aus = [];
    o.schritte.forEach(function (s, i) {
      if (s.phase !== undefined && !an[s.phase]) return;
      var dauer = lzDauer(s, wert);
      aus.push({ i: i, s: s, von: t, bis: t + dauer, dauer: dauer });
      t += dauer;
    });
    return { schritte: aus, summe: lzRund(t) };
  }

  /** Die Summe beim groessten Reglerwert, alle Phasen an. */
  function lzMax(o) { return lzAblauf(o, o.regler ? o.regler.max : 0, lzAlleAn(o)).summe; }

  /** Der Massstab: der Ablauf, wie die Folie ihn zeigt (Reglerwert der
      Folie, alle Phasen an), fuellt die Breite. Herunterdrehen schrumpft
      sichtbar; was darueber hinausgeht, laesst die Achse mitwachsen - die
      Marken sagen dann, wie gross. (Ein fester Massstab bis regler.max
      drueckte 20 von 300 ms ins linke Vierzehntel, ohne Beschriftung.) */
  function lzMassstab(o, summe) {
    return Math.max(lzAblauf(o, o.regler ? o.regler.wert : 0, lzAlleAn(o)).summe, summe);
  }

  /** Runde Abstaende fuer die Marken der Achse: 1, 2 oder 5 mal 10^k. */
  function lzMarken(massstab) {
    if (!(massstab > 0)) return [];
    var roh = massstab / 5, mag = Math.pow(10, Math.floor(Math.log(roh) / Math.LN10));
    var q = roh / mag, schritt = mag * (q <= 1 ? 1 : q <= 2 ? 2 : q <= 5 ? 5 : 10);
    var aus = [];
    for (var k = 1; k * schritt <= massstab * (1 + 1e-9) && k < 12; k++) aus.push(lzRund(k * schritt));
    return aus;
  }

  function lzMasse(o) {
    var abstand = o.beteiligte.length <= 3 ? 74 : 56;
    var y = Object.create(null);     // eine id „__proto__“ darf nichts verbiegen
    o.beteiligte.forEach(function (b, k) { y[b.id] = LZ.oben + k * abstand; });
    var achse = LZ.oben + (o.beteiligte.length - 1) * abstand + 40;
    return { y: y, achse: achse, hoehe: achse + 30 };
  }

  function lzZeit(o, x) { return zahlText(lzRund(x)) + (o.einheit ? ' ' + o.einheit : ''); }

  function lzName(o, id) {
    for (var k = 0; k < o.beteiligte.length; k++) if (o.beteiligte[k].id === id) return o.beteiligte[k].text;
    return id;
  }

  function latenzZeichnen(o) {
    var M = lzMasse(o);
    var t = ['<svg viewBox="0 0 ' + LZ.breite + ' ' + M.hoehe + '" role="img" aria-label="' +
             esc('Ablauf mit ' + o.schritte.length + ' Schritten zwischen ' +
                 o.beteiligte.map(function (b) { return b.text; }).join(', ')) + '"' +
             (o.bedienung ? ' class="kein-klick"' : '') + '>'];
    o.beteiligte.forEach(function (b) {
      var y = M.y[b.id];
      t.push('<text x="' + (LZ.links - 16) + '" y="' + (y + 5) + '" text-anchor="end" font-size="16" ' +
             'font-weight="600" fill="' + farbe('tinte') + '">' + esc(b.text) + '</text>' +
             '<line x1="' + LZ.links + '" y1="' + y + '" x2="' + LZ.rechts + '" y2="' + y + '" stroke="' +
             farbe('linie') + '" stroke-width="1.5" stroke-dasharray="4 5"/>');
    });
    t.push('<line x1="' + LZ.links + '" y1="' + M.achse + '" x2="' + (LZ.rechts + 12) + '" y2="' + M.achse +
           '" stroke="' + farbe('leise') + '" stroke-width="2" marker-end="url(#spitze-s)"/>' +
           '<text x="' + LZ.links + '" y="' + (M.achse + 22) + '" text-anchor="middle" font-size="14" ' +
           'font-family="var(--fest)" fill="' + farbe('leise') + '">0</text>');
    t.push('<g data-bt-teil="pfeile"></g><g data-bt-teil="jetzt"></g></svg>');
    t.push('<div class="bt-unten"><div class="bt-zs-text" data-bt-teil="text"></div>' +
           '<div class="bt-urteil" data-bt-teil="summe"></div></div>' +
           '<div class="bt-lz-annahme" data-bt-teil="annahme"></div>');
    if (o.bedienung) t.push('<div class="bt-bedienung kein-klick" data-bt-teil="bedienung"></div>');
    return t.join('');
  }

  function latenzStand(w, o, n, spiel) {
    var M = lzMasse(o);
    var A = lzAblauf(o, spiel.wert, spiel.an);
    var alle = !!spiel.geaendert;
    var k = alle ? A.schritte.length : Math.min(n, A.schritte.length);
    var maxS = lzMassstab(o, A.summe);
    var X = function (z) { return LZ.links + (maxS > 0 ? Math.min(1, z / maxS) : 0) * (LZ.rechts - LZ.links); };

    // Jedes Mal neu gebaut: die Lage aendert sich mit dem Regler
    var h = [];
    A.schritte.slice(0, k).forEach(function (a, j) {
      var heiss = !alle && j === k - 1;
      var ton = heiss ? farbe('primaer') : farbe('tinte');
      var x0 = r1(X(a.von)), x1 = r1(X(a.bis)), y0 = M.y[a.s.von];
      var platz = x1 - x0;
      var passt = platz > textBreite(a.s.text, 13) + 8;
      if (a.s.nach === undefined) {
        h.push('<rect x="' + x0 + '" y="' + (y0 - 8) + '" width="' + Math.max(2, platz) + '" height="16" rx="3" ' +
               'fill="' + (heiss ? farbe('primaer') : farbe('leise')) + '"/>');
        if (passt) {
          h.push('<text x="' + r1((x0 + x1) / 2) + '" y="' + (y0 - 14) + '" text-anchor="middle" font-size="13" ' +
                 'fill="' + ton + '">' + esc(a.s.text) + '</text>');
        }
      } else {
        var y1 = M.y[a.s.nach];
        var ende = y1 > y0 ? y1 - 4 : y1 + 4;
        h.push('<line x1="' + x0 + '" y1="' + y0 + '" x2="' + x1 + '" y2="' + ende + '" stroke="' + ton +
               '" stroke-width="' + (heiss ? '3' : '2') + '" marker-end="url(#' + (heiss ? 'spitze-p' : 'spitze-s') + ')"/>');
        if (passt) {
          h.push('<text x="' + r1((x0 + x1) / 2) + '" y="' + r1((y0 + y1) / 2 - 7) + '" text-anchor="middle" ' +
                 'font-size="13" fill="' + ton + '" stroke="' + farbe('karte') + '" stroke-width="4" ' +
                 'paint-order="stroke">' + esc(a.s.text) + '</text>');
        }
      }
    });
    teil(w, 'pfeile').innerHTML = h.join('');

    var bis = k ? A.schritte[k - 1].bis : 0;
    var marken = lzMarken(maxS).map(function (z) {
      return '<line x1="' + r1(X(z)) + '" y1="' + (M.achse - 4) + '" x2="' + r1(X(z)) + '" y2="' + (M.achse + 4) +
        '" stroke="' + farbe('leise') + '" stroke-width="1.5"/><text x="' + r1(X(z)) + '" y="' + (M.achse + 22) +
        '" text-anchor="middle" font-size="13" font-family="var(--fest)" fill="' + farbe('leise') + '">' +
        esc(lzZeit(o, z)) + '</text>';
    }).join('');
    var lx = Math.min(LZ.rechts - 30, Math.max(LZ.links + 40, X(bis)));
    teil(w, 'jetzt').innerHTML = marken + (!k ? '' :
      '<line x1="' + r1(X(bis)) + '" y1="' + (LZ.oben - 12) + '" x2="' + r1(X(bis)) + '" y2="' + (M.achse + 4) +
      '" stroke="' + farbe('primaer') + '" stroke-width="1.5" stroke-dasharray="3 4" opacity="0.7"/>' +
      '<text x="' + r1(lx) + '" y="' + (LZ.oben - 18) + '" text-anchor="middle" ' +
      'font-size="14" font-weight="700" font-family="var(--fest)" fill="' + farbe('primaer') + '">' +
      esc(lzZeit(o, bis)) + '</text>');

    // Unten: der aktuelle Schritt bzw. der ganze Ablauf, die Summe - gerechnet
    var text = teil(w, 'text');
    if (!k) {
      text.innerHTML = '';
    } else if (alle) {
      var aus = o.phasen.filter(function (p) { return !spiel.an[p.id]; }).map(function (p) { return p.text; });
      text.innerHTML = '<b>ganzer Ablauf</b>' + (aus.length ? ' · ohne ' + esc(aus.join(', ')) : '');
    } else {
      var a = A.schritte[k - 1];
      text.innerHTML = '<b>' + esc(a.s.text) + '</b> · ' +
        esc(a.s.nach === undefined ? lzName(o, a.s.von) : lzName(o, a.s.von) + ' → ' + lzName(o, a.s.nach)) +
        ' · ' + esc(lzZeit(o, a.dauer)) +
        (a.s.faktor !== undefined ? ' (' + esc(zahlText(a.s.faktor) + ' × ' + o.regler.name) + ')' : '');
    }
    var summe = teil(w, 'summe');
    summe.className = 'bt-urteil';
    if (!k) {
      summe.textContent = '';
    } else {
      var f = 0, d = 0;
      A.schritte.slice(0, k).forEach(function (x) {
        if (x.s.faktor !== undefined) f += x.s.faktor; else d += x.s.dauer;
      });
      var teile = [];
      if (f > 0) teile.push(zahlText(lzRund(f)) + ' × ' + o.regler.name);
      if (d > 0) teile.push(lzZeit(o, d));
      summe.textContent = (k === A.schritte.length ? 'gesamt ' : 'bis hier ') + lzZeit(o, bis) +
        (f > 0 ? ' = ' + teile.join(' + ') : '');
    }

    // Was angenommen ist, steht im Bild - auch im Druck
    var annahme = [];
    if (o.regler) {
      var eingestellt = spiel.wert !== o.regler.wert;
      annahme.push(o.regler.name + ' ' + lzZeit(o, spiel.wert) + ' · ' +
                   (eingestellt ? 'eingestellt' : (o.regler.quelle || 'angenommen')));
    }
    if (o.quelle) annahme.push('Quelle: ' + o.quelle);
    teil(w, 'annahme').textContent = annahme.join(' — ');

    // Die Bedienelemente zeigen denselben Stand (nach ↺, nach Weg und zurueck)
    var regler = teil(w, 'regler');
    if (regler && Number(regler.value) !== spiel.wert) regler.value = String(spiel.wert);
    var wert = teil(w, 'reglerwert');
    if (wert) wert.textContent = lzZeit(o, spiel.wert);
    Array.prototype.forEach.call(w.querySelectorAll('[data-bt-phase]'), function (c) {
      c.checked = !!spiel.an[c.getAttribute('data-bt-phase')];
    });
  }

  function latenzBedienen(w, o, spiel, neu) {
    var box = teil(w, 'bedienung');
    if (!box) return null;
    var weg = [];
    var hoeren = function (el, art, f) {
      el.addEventListener(art, f);
      weg.push(function () { el.removeEventListener(art, f); });
    };
    box.innerHTML = '';
    if (o.regler) {
      var l = document.createElement('label');
      var n = document.createElement('span');
      n.className = 'bt-bandtext';
      n.textContent = o.regler.name;
      var r = document.createElement('input');
      r.type = 'range';
      r.min = String(o.regler.min);
      r.max = String(o.regler.max);
      r.step = String(o.regler.schritt);
      r.value = String(spiel.wert);
      r.setAttribute('data-bt-teil', 'regler');
      var z = document.createElement('span');
      z.className = 'bt-lz-wert';
      z.setAttribute('data-bt-teil', 'reglerwert');
      l.appendChild(n);
      l.appendChild(r);
      l.appendChild(z);
      box.appendChild(l);
      hoeren(r, 'input', function () {
        spiel.wert = Number(r.value);
        spiel.geaendert = true;
        neu();
      });
    }
    o.phasen.forEach(function (p) {
      var l = document.createElement('label');
      var c = document.createElement('input');
      c.type = 'checkbox';
      c.setAttribute('data-bt-phase', p.id);
      l.appendChild(c);
      l.appendChild(document.createTextNode(p.text));
      box.appendChild(l);
      hoeren(c, 'change', function () {
        spiel.an[p.id] = c.checked;
        spiel.geaendert = true;
        neu();
      });
    });
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = '↺';
    b.title = 'zurück zum Stand der Folie';
    hoeren(b, 'click', function (ev) {
      ev.stopPropagation();
      var frisch = latenzSpielNeu(o);
      spiel.wert = frisch.wert;
      spiel.an = frisch.an;
      spiel.geaendert = false;
      neu();
    });
    box.appendChild(b);
    return function () { weg.forEach(function (f) { f(); }); box.innerHTML = ''; };
  }

  function latenzSpielNeu(o) {
    return { wert: o.regler ? o.regler.wert : 0, an: lzAnVorgabe(o), geaendert: false };
  }

  var LZ_ID = { type: 'string', minLength: 1, maxLength: 8 };

  definiere('latenz', {
    fassung: 1,
    beschreibung: {
      zweck: 'Wofür eine Wartezeit draufgeht: Beteiligte als Bahnen, die Zeit waagrecht, jede ' +
        'Nachricht ein schräger Pfeil (die Schräge ist ihre Dauer), Arbeit ein Balken. Klick für ' +
        'Klick kommt ein Schritt dazu, die Summe rechnet das Bauteil. Ein Regler (meist die RTT) ' +
        'macht die Latenz zum Parameter - das Publikum dreht und sieht, was dominiert.',
      passt: 'Netzwerkanfragen und Handshakes (TCP, TLS, HTTP), Datenbankaufrufe und N+1, ' +
        'Cache-Treffer gegen Fehlgriff, Ketten von Diensten - immer, wenn Warten das Thema ist.',
      passtNicht: 'Abläufe ohne Dauern (UML-Sequenzen - dafür eine Zeichnung oder Karten), ' +
        'Zeitpunkte von Ereignissen (dafür BAUTEIL.zeitstrahl), Paketverlust, Jitter, Bandbreite, ' +
        'parallele Schritte.',
      schritte: 'ein Klick je Schritt, der von Haus aus läuft; die Engine zählt sie selbst - ' +
        'setze kein `schritte:`. Hat die Folie schon eigene data-ab-Stufen, verschiebt `ab` den ' +
        'ersten Schritt. ZAHLEN: das Bauteil kennt kein Protokoll - Struktur und Dauern stehen auf ' +
        'der Folie. Eine Dauer, die von der RTT abhängt, ist `faktor` (Vielfaches des Reglers, ' +
        'z. B. 0.5 für eine Strecke). `dauer` in ms nur mit einem Wert aus dem Material, und dann ' +
        'ist `quelle` Pflicht. Ein Reglerwert ohne `regler.quelle` wird als „angenommen“ ' +
        'beschriftet. Nie eine Messung erfinden.',
      bedienung: 'mit `bedienung: true` (Vorgabe) dreht das Publikum am Regler und schaltet ' +
        'Phasen ab (etwa „neue Verbindung“); dann steht der ganze Ablauf mit Summe da.'
    },
    optionen: {
      required: ['beteiligte', 'schritte'],
      properties: {
        beteiligte: { type: 'array', minItems: 2, maxItems: 5,
          description: 'von oben nach unten, z. B. Browser, Server, Datenbank',
          items: { type: 'object', required: ['id', 'text'], additionalProperties: false, properties: {
            id: LZ_ID,
            text: { type: 'string', minLength: 1, maxLength: 16 }
          } } },
        schritte: { type: 'array', minItems: 1, maxItems: 16,
          description: 'streng nacheinander; mit nach eine Nachricht, ohne nach Arbeit auf der Bahn von ' +
            '`von`; genau eines von dauer oder faktor',
          items: { type: 'object', required: ['von', 'text'], additionalProperties: false, properties: {
            von: LZ_ID,
            nach: LZ_ID,
            text: { type: 'string', minLength: 1, maxLength: 28 },
            dauer: { type: 'number', minimum: 0, maximum: 1e6, description: 'fest, in einheit - nur aus dem Material' },
            faktor: { type: 'number', minimum: 0, maximum: 10, description: 'Vielfaches des Reglers' },
            phase: { type: 'string', maxLength: 12, description: 'id einer Phase, die sich abschalten lässt' }
          } } },
        regler: { type: 'object', required: ['wert', 'min', 'max'], additionalProperties: false,
          description: 'Pflicht, sobald ein Schritt faktor hat',
          properties: {
            name: { type: 'string', minLength: 1, maxLength: 12, 'default': 'RTT' },
            wert: { type: 'number', minimum: 0, maximum: 1e6 },
            min: { type: 'number', minimum: 0, maximum: 1e6 },
            max: { type: 'number', minimum: 0, maximum: 1e6 },
            schritt: { type: 'number', minimum: 0, maximum: 1e6, 'default': 1 },
            quelle: { type: 'string', maxLength: 80, description: 'woher wert stammt; fehlt sie: „angenommen“' }
          } },
        einheit: { type: 'string', maxLength: 8, 'default': 'ms' },
        phasen: { type: 'array', maxItems: 3, 'default': [],
          description: 'Abschnitte, die das Publikum abschalten kann',
          items: { type: 'object', required: ['id', 'text'], additionalProperties: false, properties: {
            id: { type: 'string', minLength: 1, maxLength: 12 },
            text: { type: 'string', minLength: 1, maxLength: 32 },
            an: { type: 'boolean', 'default': true }
          } } },
        quelle: { type: 'string', maxLength: 80,
          description: 'woher Ablauf und feste Dauern stammen; Pflicht, sobald ein Schritt dauer hat' },
        bedienung: { type: 'boolean', 'default': true },
        belege: { type: 'array', maxItems: 8,
          description: 'Summen aus dem Material: das Bauteil rechnet jede nach. wert: Reglerwert ' +
            '(Vorgabe regler.wert); ohne: Phasen, die dabei aus sind (alle anderen an); bis: text eines ' +
            'Schritts - Summe bis einschliesslich dorthin',
          items: { type: 'object', required: ['summe'], additionalProperties: false, properties: {
            wert: { type: 'number', minimum: 0, maximum: 1e6 },
            ohne: { type: 'array', maxItems: 3, items: { type: 'string', maxLength: 12 } },
            bis: { type: 'string', maxLength: 28 },
            summe: { type: 'number' }
          } } },
        ab: AB_SCHEMA
      }
    },
    pruefe: function (o) {
      var f = [];
      var ids = Object.create(null);
      o.beteiligte.forEach(function (b) {
        if (ids[b.id]) f.push('Beteiligter „' + b.id + '“ steht doppelt');
        ids[b.id] = true;
      });
      var ph = Object.create(null);
      o.phasen.forEach(function (p) {
        if (ph[p.id]) f.push('Phase „' + p.id + '“ steht doppelt');
        ph[p.id] = true;
      });
      var mitDauer = false, mitFaktor = false;
      o.schritte.forEach(function (s, i) {
        var wo = 'Schritt ' + (i + 1) + ' („' + s.text + '“)';
        if (!ids[s.von]) f.push(wo + ': von „' + s.von + '“ – den Beteiligten gibt es nicht');
        if (s.nach !== undefined) {
          if (!ids[s.nach]) f.push(wo + ': nach „' + s.nach + '“ – den Beteiligten gibt es nicht');
          else if (s.nach === s.von) f.push(wo + ': von und nach sind derselbe – Arbeit ohne nach angeben');
        }
        var hatD = s.dauer !== undefined, hatF = s.faktor !== undefined;
        if (hatD === hatF) {
          f.push(wo + ': genau eines von dauer (fest, aus dem Material) oder faktor (Vielfaches des Reglers)');
        }
        if (hatD) mitDauer = true;
        if (hatF) mitFaktor = true;
        if (s.phase !== undefined && !ph[s.phase]) f.push(wo + ': Phase „' + s.phase + '“ gibt es nicht');
      });
      if (mitFaktor && !o.regler) f.push('faktor braucht einen regler, z. B. { name: "RTT", wert: 20, min: 1, max: 300 }');
      if (mitDauer && !o.quelle) {
        f.push('eine feste dauer braucht quelle (Messung, Datenblatt, Skriptum) – sonst faktor mit regler');
      }
      if (o.regler) {
        var r = o.regler;
        if (!(r.min < r.max)) f.push('regler: min muss kleiner als max sein');
        else if (r.wert < r.min || r.wert > r.max) f.push('regler: wert liegt nicht zwischen min und max');
        if (!(r.schritt > 0)) f.push('regler: schritt muss größer als 0 sein');
      }
      if (f.length) return f;
      if (!lzAblauf(o, 0, lzAnVorgabe(o)).schritte.length) {
        f.push('von Haus aus läuft kein Schritt – mindestens eine Phase mit an: true');
      }
      if (!(lzMax(o) > 0)) f.push('der ganze Ablauf dauert 0 – es gibt nichts zu zeigen');
      if (f.length) return f;
      (o.belege || []).forEach(function (b) {
        var wert = b.wert !== undefined ? b.wert : (o.regler ? o.regler.wert : 0);
        var an = lzAlleAn(o);
        var fehlt = (b.ohne || []).filter(function (id) { return !ph[id]; });
        if (fehlt.length) { f.push('Beleg: ohne „' + fehlt[0] + '“ – die Phase gibt es nicht'); return; }
        (b.ohne || []).forEach(function (id) { an[id] = false; });
        var A = lzAblauf(o, wert, an);
        var ist = A.summe;
        if (b.bis !== undefined) {
          var treffer = o.schritte.filter(function (s) { return s.text === b.bis; });
          if (treffer.length !== 1) {
            f.push('Beleg: bis „' + b.bis + '“ – ' + (treffer.length ? 'den Text haben mehrere Schritte' :
                   'den Schritt gibt es nicht'));
            return;
          }
          var a = A.schritte.filter(function (x) { return x.s === treffer[0]; })[0];
          if (!a) { f.push('Beleg: bis „' + b.bis + '“ – der Schritt ist bei diesen Phasen aus'); return; }
          ist = lzRund(a.bis);
        }
        if (Math.abs(ist - b.summe) > 1e-9 * Math.max(1, Math.abs(ist))) {
          f.push('Beleg' + (o.regler ? ' bei ' + o.regler.name + ' ' + lzZeit(o, wert) : '') +
                 ((b.ohne || []).length ? ' ohne ' + b.ohne.join(', ') : '') +
                 (b.bis !== undefined ? ' bis „' + b.bis + '“' : '') + ': erwartet ' + lzZeit(o, b.summe) +
                 ', gerechnet sind es ' + lzZeit(o, ist));
        }
      });
      return f;
    },
    stufen: function (o) { return lzAblauf(o, 0, lzAnVorgabe(o)).schritte.length; },
    zeichne: latenzZeichnen,
    spielNeu: latenzSpielNeu,
    stand: latenzStand,
    bedienen: latenzBedienen,
    beispiel: [
      '{',
      '  titel: \'Warum die erste Anfrage dreimal so lange dauert\',',
      '  inhalt: function () {',
      '    return BAUTEIL.latenz({',
      '      beteiligte: [{ id: \'c\', text: \'Browser\' }, { id: \'s\', text: \'Server\' }],',
      '      regler: { name: \'RTT\', wert: 20, min: 1, max: 300 },',
      '      phasen: [{ id: \'aufbau\', text: \'neue Verbindung (TCP + TLS 1.3)\' }],',
      '      schritte: [',
      '        { von: \'c\', nach: \'s\', text: \'SYN\', faktor: 0.5, phase: \'aufbau\' },',
      '        { von: \'s\', nach: \'c\', text: \'SYN-ACK\', faktor: 0.5, phase: \'aufbau\' },',
      '        { von: \'c\', nach: \'s\', text: \'ACK, dann ClientHello\', faktor: 0.5, phase: \'aufbau\' },',
      '        { von: \'s\', nach: \'c\', text: \'ServerHello … Finished\', faktor: 0.5, phase: \'aufbau\' },',
      '        { von: \'c\', nach: \'s\', text: \'Finished + GET\', faktor: 0.5 },',
      '        { von: \'s\', nach: \'c\', text: \'Antwort\', faktor: 0.5 }',
      '      ],',
      '      quelle: \'Ablauf: RFC 9293 §3.5, RFC 9846 §2 (TLS 1.3)\',',
      '      belege: [{ summe: 60 }, { ohne: [\'aufbau\'], summe: 20 }]',
      '    });',
      '  },',
      '  start: BAUTEIL.start,',
      '  schritt: BAUTEIL.schritt,',
      '  notizen: \'Neue Verbindung: TCP 1 RTT, TLS 1.3 1 RTT, erst dann die Anfrage – 3 RTT. \' +',
      '    \'Haken weg heißt Verbindung wiederverwenden: 1 RTT. Dreht man die RTT hoch, wächst alles mit.\'',
      '}'
    ].join('\n')
  });

  /* /bauteil:latenz */

  /* ============================================================= klassen */
  /* bauteil:klassen */

  /* Ein UML-Klassendiagramm aus PlantUML-Text - in der Schreibweise, in
     der die Diagramme im Material meist schon stehen. Das Modell kopiert
     den Text, statt Kaesten zu zeichnen; das Bauteil ordnet an
     (Basisklassen oben), baut Klick fuer Klick auf und rechnet selbst, was
     eine Klasse erbt, selbst hat, ueberschreibt und nach aussen zeigt.
     Kein Java, kein Server: nur die Teilmenge fuer Klassendiagramme. Was
     es nicht kennt, ist ein Befund mit Zeilennummer, nie still weg. */

  var KL = { lueckeX: 40, lueckeY: 84, zeile: 25, name: 21, glied: 17, kopf: 44, stereo: 17 };
  var KL_NAME = '[A-Za-z_\u00c0-\u024f][\\w\u00c0-\u024f]*';
  var KL_KOPF = new RegExp('^(abstract\\s+class|abstract|class|interface|enum)\\s+(' + KL_NAME + ')' +
    '(\\s*<[^<>{}]{1,30}>)?(?:\\s+<<[^<>]{1,30}>>)?' +
    '(?:\\s+extends\\s+(' + KL_NAME + '(?:\\s*,\\s*' + KL_NAME + ')*))?' +
    '(?:\\s+implements\\s+(' + KL_NAME + '(?:\\s*,\\s*' + KL_NAME + ')*))?\\s*(\\{\\s*\\}?)?\\s*$');
  var KL_BEZ = new RegExp('^(' + KL_NAME + ')\\s*(?:"([^"]{0,12})"\\s*)?((?:o(?=[-.])|[^\\w\\s"])\\S{0,24}?)\\s*(?:"([^"]{0,12})"\\s*)?' +
    '(' + KL_NAME + ')\\s*(?::\\s*(.{0,40}))?$');
  // Laenger als jede vernuenftige Zeile: vor allen Ausdruecken ablehnen.
  // KL_BEZ brauchte fuer 4000 Wortzeichen ohne Treffer 112 s (sicherheits-
  // pruefer, 0.6.6) - die Vorschau hing, bei jedem Laden.
  var KL_ZEILE_MAX = 200;
  var KL_PFEIL = /^(<\||<|\*|o)?(-+|\.+)(?:(?:up|down|left|right|u|d|l|r)(-+|\.+))?(\|>|>|\*|o)?$/;
  var KL_UEBERGEHEN = /^(@startuml|@enduml|skinparam\b|scale\b|hide\b|show\b|title\b|left to right direction|top to bottom direction|set\b|header\b|footer\b|caption\b|!)/i;

  function klListe(t) { return t ? t.split(',').map(function (s) { return s.trim(); }).filter(Boolean) : []; }

  /** Ein Mitglied: Sichtbarkeit, {abstract}/{static}, Name, Methode oder Feld. */
  function klGlied(roh) {
    var t = roh.trim(), sicht = '', abstrakt = false, statisch = false, m, weiter = true;
    while (weiter) {
      weiter = false;
      if ((m = /^\{(abstract|static|classifier)\}\s*/i.exec(t))) {
        if (/abstract/i.test(m[1])) abstrakt = true; else statisch = true;
        t = t.slice(m[0].length); weiter = true;
      } else if (!sicht && /^[+\-#~]/.test(t)) {
        sicht = t.charAt(0); t = t.slice(1).trim(); weiter = true;
      }
    }
    var methode = t.indexOf('(') > 0;
    var name = (methode ? t.slice(0, t.indexOf('(')) : t.split(/[<:\s\[]/)[0]).trim();
    name = name.split(/\s+/).pop();
    return { text: (sicht ? sicht + ' ' : '') + t, name: name, methode: methode, sicht: sicht,
             abstrakt: abstrakt, statisch: statisch };
  }

  /** PlantUML lesen: {klassen, bez, fehler}. Fehler mit Zeilennummer. */
  function klLesen(text) {
    var zeilen = String(text).replace(/\r/g, '').split('\n');
    var klassen = [], bez = [], fehler = [], nach = Object.create(null);
    var offen = null, block = null;
    function klasse(name, art, zeile) {
      if (nach[name] !== undefined) { fehler.push('Zeile ' + zeile + ': Klasse „' + name + '“ steht doppelt'); return null; }
      nach[name] = klassen.length;
      var k = { name: name, anzeige: name, art: art, glieder: [], folge: [], zeile: zeile };
      klassen.push(k);
      return k;
    }
    zeilen.forEach(function (roh, i) {
      var z = roh.trim(), nr = i + 1, m;
      if (fehler.length > 8) return;
      if (block) { if (block.test(z)) block = null; return; }
      if (!z || z.charAt(0) === '\'') return;
      if (z.length > KL_ZEILE_MAX) { fehler.push('Zeile ' + nr + ': länger als ' + KL_ZEILE_MAX + ' Zeichen'); return; }
      if (offen) {
        if (z === '}') { offen = null; return; }
        // Ein Trenner (--, .., ==, __) beginnt ein neues Abteil - so steht im
        // Skriptum z. B. der Konstruktor zwischen Feldern und Methoden
        if (/^(-{2,}|\.{2,}|={2,}|_{2,})/.test(z)) { offen.folge.push(null); return; }
        if (z.length > 70) { fehler.push('Zeile ' + nr + ': Mitglied länger als 70 Zeichen'); return; }
        if (offen.glieder.length >= 12) { fehler.push('Zeile ' + nr + ': höchstens 12 Mitglieder je Klasse'); return; }
        offen.folge.push(offen.glieder.length);
        offen.glieder.push(klGlied(z));
        return;
      }
      if (KL_UEBERGEHEN.test(z)) {
        if (/^skinparam\b.*\{\s*$/i.test(z)) block = /^\}$/;
        return;
      }
      if (/^note\b/i.test(z)) { if (z.indexOf(':') < 0) block = /^end\s*note$/i; return; }
      if (/^legend\b/i.test(z)) { block = /^end\s*legend$/i; return; }
      if ((m = KL_KOPF.exec(z))) {
        var art = /^interface/.test(m[1]) ? 'interface' : /^enum/.test(m[1]) ? 'enum' :
                  /^abstract/.test(m[1]) ? 'abstrakt' : 'klasse';
        var k = klasse(m[2], art, nr);
        if (!k) return;
        if (m[3]) k.anzeige = m[2] + m[3].trim();
        klListe(m[4]).forEach(function (e) { bez.push({ art: 'erbt', kind: m[2], eltern: e, zeile: nr }); });
        klListe(m[5]).forEach(function (e) { bez.push({ art: 'implementiert', kind: m[2], eltern: e, zeile: nr }); });
        if (m[6] && m[6].indexOf('}') < 0) offen = k;
        return;
      }
      if ((m = KL_BEZ.exec(z)) && /[-.]/.test(m[3])) {
        var p = KL_PFEIL.exec(m[3]);
        if (!p) { fehler.push('Zeile ' + nr + ': Pfeil „' + m[3] + '“ kenne ich nicht'); return; }
        var links = p[1] || '', rechts = p[4] || '';
        var strich = (p[2] + (p[3] || '')).indexOf('.') >= 0;
        if (links === '<|' || rechts === '|>') {
          bez.push({ art: strich ? 'implementiert' : 'erbt', kind: links === '<|' ? m[5] : m[1],
                     eltern: links === '<|' ? m[1] : m[5], zeile: nr });
          return;
        }
        var ganzes = links === '*' || links === 'o' ? 'a' : (rechts === '*' || rechts === 'o' ? 'b' : null);
        var art2 = links === '*' || rechts === '*' ? 'komposition' : links === 'o' || rechts === 'o' ? 'aggregation' :
                   strich ? 'abhaengigkeit' : 'assoziation';
        bez.push({ art: art2, a: m[1], b: m[5], ganzes: ganzes,
                   pfeil: links === '<' ? 'a' : rechts === '>' ? 'b' : null,
                   strich: strich, ma: m[2] || '', mb: m[4] || '', text: (m[6] || '').trim(), zeile: nr });
        return;
      }
      fehler.push('Zeile ' + nr + ': „' + (z.length > 40 ? z.slice(0, 38) + ' …' : z) + '“ wird nicht unterstützt');
    });
    if (offen && !fehler.length) fehler.push('Klasse „' + offen.name + '“: die schließende } fehlt');
    return { klassen: klassen, bez: bez, fehler: fehler, nach: nach };
  }

  // Zwischenspeicher je Optionsobjekt - nicht am Objekt selbst: Ein
  // geerbtes __kl haette sonst ungepruefte Klassen untergeschoben
  // (sicherheits-pruefer, 0.6.6)
  var KL_MODELL = typeof WeakMap === 'function' ? new WeakMap() : null;
  var KL_LAGEN = typeof WeakMap === 'function' ? new WeakMap() : null;

  function klModell(o) {
    var m = KL_MODELL && KL_MODELL.get(o);
    if (!m) {
      m = klLesen(o.plantuml);
      if (KL_MODELL) KL_MODELL.set(o, m);
    }
    return m;
  }

  /** Die direkten Eltern je Klasse (erbt und implementiert), als Indizes. */
  function klEltern(M) {
    var e = M.klassen.map(function () { return []; });
    M.bez.forEach(function (b) {
      if (b.art !== 'erbt' && b.art !== 'implementiert') return;
      var k = M.nach[b.kind], p = M.nach[b.eltern];
      if (k !== undefined && p !== undefined && e[k].indexOf(p) < 0) e[k].push(p);
    });
    return e;
  }

  /** Was eine Klasse hat: eigen, geerbt (aus Klassen), verlangt (aus Interfaces). */
  function klInfo(M, i) {
    var eltern = klEltern(M);
    var vorfahren = [], schnitt = [], gesehen = Object.create(null);
    (function hoch(k) {
      eltern[k].forEach(function (p) {
        if (gesehen[p]) return;
        gesehen[p] = true;
        if (M.klassen[p].art === 'interface') schnitt.push(p); else vorfahren.push(p);
        hoch(p);
      });
    })(i);
    var eigen = M.klassen[i].glieder;
    var eigeneNamen = Object.create(null);
    eigen.forEach(function (g) { eigeneNamen[g.name + (g.methode ? '()' : '')] = true; });
    var geerbt = [], privat = [], ueberschreibt = [], verlangt = [];
    vorfahren.forEach(function (p) {
      M.klassen[p].glieder.forEach(function (g) {
        var schluessel = g.name + (g.methode ? '()' : '');
        if (eigeneNamen[schluessel]) {
          if (g.methode) ueberschreibt.push({ glied: g, von: M.klassen[p].name });
        } else if (g.sicht === '-') privat.push({ glied: g, von: M.klassen[p].name });
        else geerbt.push({ glied: g, von: M.klassen[p].name });
      });
    });
    schnitt.forEach(function (p) {
      M.klassen[p].glieder.forEach(function (g) { verlangt.push({ glied: g, von: M.klassen[p].name }); });
    });
    return { vorfahren: vorfahren, schnitt: schnitt, eigen: eigen, geerbt: geerbt, privat: privat,
             ueberschreibt: ueberschreibt, verlangt: verlangt };
  }

  /** Die Abteile einer Klasse unter dem Namen: Listen von Mitglieds-
      Indizes. Mit Trennern im Text genau so, sonst Felder | Methoden.
      Leere Abteile durch doppelte Trenner fallen weg. */
  function klAbteile(c) {
    if (c.folge.indexOf(null) >= 0) {
      var ab = [[]];
      c.folge.forEach(function (x) {
        if (x === null) { if (ab[ab.length - 1].length) ab.push([]); } else ab[ab.length - 1].push(x);
      });
      if (!ab[ab.length - 1].length && ab.length > 1) ab.pop();
      return ab;
    }
    var felder = [], methoden = [];
    c.glieder.forEach(function (g, i) { (g.methode ? methoden : felder).push(i); });
    return [felder, methoden];
  }

  /** Die Mitglieder in der Reihenfolge, in der sie im Kasten stehen. */
  function klReihe(c) {
    return [].concat.apply([], klAbteile(c));
  }

  function klBreite(t, groesse, fest) { return Array.from(String(t)).length * groesse * (fest ? 0.6 : 0.58); }

  /** Lage jeder Klasse: Ebenen von oben (Basisklassen) nach unten. */
  function klLagen(o) {
    var gemerkt = KL_LAGEN && KL_LAGEN.get(o);
    if (gemerkt) return gemerkt;
    var M = klModell(o), eltern = klEltern(M), n = M.klassen.length;
    var ebene = [];
    function tiefe(k, weg) {
      if (ebene[k] !== undefined) return ebene[k];
      if (weg[k]) return 0;                    // Kreis - meldet pruefe()
      weg[k] = true;
      var t = 0;
      eltern[k].forEach(function (p) { t = Math.max(t, tiefe(p, weg) + 1); });
      weg[k] = false;
      ebene[k] = t;
      return t;
    }
    for (var k = 0; k < n; k++) tiefe(k, {});
    var masse = M.klassen.map(function (c) {
      var b = Math.max(150, klBreite(c.anzeige, KL.name) + 32,
        Math.max.apply(null, [0].concat(c.glieder.map(function (g) { return klBreite(g.text, KL.glied, true); }))) + 30);
      var stereo = c.art !== 'klasse' ? KL.stereo : 0;
      var h = KL.kopf + stereo + klAbteile(c).reduce(function (s2, a) {
        return s2 + (a.length ? a.length * KL.zeile + 10 : 12);
      }, 0);
      return { b: Math.round(b), h: h, stereo: stereo };
    });
    var ebenen = [];
    for (k = 0; k < n; k++) (ebenen[ebene[k]] = ebenen[ebene[k]] || []).push(k);
    var pos = [], y = 0, reihenfolge = [];
    ebenen.forEach(function (liste, e) {
      if (!liste) return;
      if (e > 0) {
        // Unter die Eltern: nach deren mittlerer Lage sortieren
        var mitte = function (k2) {
          var ps = eltern[k2];
          if (!ps.length) return Infinity;
          return ps.reduce(function (s, p) { return s + pos[p].x + pos[p].b / 2; }, 0) / ps.length;
        };
        liste = liste.slice().sort(function (a, b2) { return mitte(a) - mitte(b2) || a - b2; });
      }
      // Verbindet eine Beziehung (nicht Vererbung) zwei Nachbarn, braucht die
      // Linie Platz fuer Raute, Text und Vielfachheiten
      var luecke = function (a, b2) {
        return M.bez.some(function (b) {
          return b.a !== undefined && ((M.nach[b.a] === a && M.nach[b.b] === b2) || (M.nach[b.a] === b2 && M.nach[b.b] === a));
        }) ? Math.max(KL.lueckeX, 150) : KL.lueckeX;
      };
      var gesamt = liste.reduce(function (s, k2, j) { return s + masse[k2].b + (j ? luecke(liste[j - 1], k2) : 0); }, 0);
      var x = -gesamt / 2, hoch = 0;
      liste.forEach(function (k2, j) {
        if (j) x += luecke(liste[j - 1], k2) - KL.lueckeX;
        pos[k2] = { x: x, y: y, b: masse[k2].b, h: masse[k2].h, stereo: masse[k2].stereo, ebene: e };
        x += masse[k2].b + KL.lueckeX;
        hoch = Math.max(hoch, masse[k2].h);
        reihenfolge.push(k2);
      });
      liste.forEach(function (k2) { pos[k2].ebeneUnten = y + hoch; });
      y += hoch + KL.lueckeY;
    });
    var L = { pos: pos, reihenfolge: reihenfolge, eltern: eltern };
    if (KL_LAGEN) KL_LAGEN.set(o, L);
    return L;
  }

  /** Wo die Linie vom Mittelpunkt eines Kastens in Richtung (dx, dy) seinen Rand trifft. */
  function klRand(p, dx, dy) {
    var cx = p.x + p.b / 2, cy = p.y + p.h / 2;
    var t = Math.min(dx ? (p.b / 2) / Math.abs(dx) : Infinity, dy ? (p.h / 2) / Math.abs(dy) : Infinity);
    return { x: cx + dx * t, y: cy + dy * t };
  }

  function klassenZeichnen(o) {
    var M = klModell(o), L = klLagen(o);
    var k = kasten0();
    var t = [];
    // Erst die Linien, dann die Kaesten darueber
    M.bez.forEach(function (b, bi) {
      var g = '<g data-bt-teil="r' + bi + '">';
      if (b.art === 'erbt' || b.art === 'implementiert') {
        var ki = M.nach[b.kind], pi = M.nach[b.eltern];
        var c = L.pos[ki], p = L.pos[pi];
        var anzahl = L.eltern[ki].length, nr = L.eltern[ki].indexOf(pi);
        var cx = c.x + c.b / 2 + (nr - (anzahl - 1) / 2) * 22;
        var px = p.x + p.b / 2, pu = p.y + p.h;
        var rang = L.reihenfolge.indexOf(pi) % 3;
        var my = (p.ebeneUnten + c.y) / 2 + (rang - 1) * 10;
        // Eine Klasse, die ein Interface "erweitert" (so schreibt es manches
        // Skriptum mit extends), realisiert es - gestrichelt wie implements
        var realisiert = b.art === 'implementiert' ||
          (M.klassen[pi].art === 'interface' && M.klassen[ki].art !== 'interface');
        var strich = realisiert ? ' stroke-dasharray="7 5"' : '';
        g += '<path d="M ' + r1(cx) + ' ' + c.y + ' V ' + r1(my) + ' H ' + r1(px) + ' V ' + (pu + 16) +
             '" fill="none" stroke="' + farbe('tinte') + '" stroke-width="1.8"' + strich + ' data-bt-linie="1"/>' +
             '<path d="M ' + r1(px) + ' ' + pu + ' L ' + r1(px - 10) + ' ' + (pu + 16) + ' L ' + r1(px + 10) + ' ' +
             (pu + 16) + ' Z" fill="' + farbe('karte') + '" stroke="' + farbe('tinte') + '" stroke-width="1.8" ' +
             'data-bt-spitze="1"/>';
      } else {
        var A = L.pos[M.nach[b.a]], B = L.pos[M.nach[b.b]];
        var dx = (B.x + B.b / 2) - (A.x + A.b / 2), dy = (B.y + B.h / 2) - (A.y + A.h / 2);
        var len = Math.sqrt(dx * dx + dy * dy) || 1, ux = dx / len, uy = dy / len, nx = -uy, ny = ux;
        var s = klRand(A, ux, uy), e = klRand(B, -ux, -uy);
        g += '<path d="M ' + r1(s.x) + ' ' + r1(s.y) + ' L ' + r1(e.x) + ' ' + r1(e.y) + '" fill="none" stroke="' +
             farbe('tinte') + '" stroke-width="1.8"' + (b.strich ? ' stroke-dasharray="7 5"' : '') + ' data-bt-linie="1"/>';
        var ende = function (P, vx, vy) { return { P: P, vx: vx, vy: vy }; };
        var ea = ende(s, ux, uy), eb = ende(e, -ux, -uy);
        if (b.ganzes) {
          var E = b.ganzes === 'a' ? ea : eb;
          var qx = -E.vy, qy = E.vx;
          g += '<path d="M ' + r1(E.P.x) + ' ' + r1(E.P.y) + ' L ' + r1(E.P.x + E.vx * 12 + qx * 7) + ' ' +
               r1(E.P.y + E.vy * 12 + qy * 7) + ' L ' + r1(E.P.x + E.vx * 24) + ' ' + r1(E.P.y + E.vy * 24) + ' L ' +
               r1(E.P.x + E.vx * 12 - qx * 7) + ' ' + r1(E.P.y + E.vy * 12 - qy * 7) + ' Z" fill="' +
               (b.art === 'komposition' ? farbe('tinte') : farbe('karte')) + '" stroke="' + farbe('tinte') +
               '" stroke-width="1.6" data-bt-spitze="1"/>';
        }
        if (b.pfeil) {
          var F = b.pfeil === 'a' ? ea : eb;
          var fx = -F.vy, fy = F.vx;
          g += '<path d="M ' + r1(F.P.x + F.vx * 14 + fx * 7) + ' ' + r1(F.P.y + F.vy * 14 + fy * 7) + ' L ' +
               r1(F.P.x) + ' ' + r1(F.P.y) + ' L ' + r1(F.P.x + F.vx * 14 - fx * 7) + ' ' +
               r1(F.P.y + F.vy * 14 - fy * 7) + '" fill="none" stroke="' + farbe('tinte') + '" stroke-width="1.8"/>';
        }
        // Die Vielfachheiten unter (bzw. neben) die Linie, der Text darueber -
        // sonst lagen „1“ und „owns“ aufeinander
        var sx2 = ny >= 0 ? 1 : -1;
        [[b.ma, ea], [b.mb, eb]].forEach(function (v) {
          if (!v[0]) return;
          var X = v[1].P.x + v[1].vx * 34 + nx * 16 * sx2, Y = v[1].P.y + v[1].vy * 34 + ny * 16 * sx2 + 5;
          dazu(k, X, Y, klBreite(v[0], 14, true) / 2, 10);
          g += '<text x="' + r1(X) + '" y="' + r1(Y) + '" text-anchor="middle" font-size="14" ' +
               'class="bt-kl-fest" fill="' + farbe('leise') + '">' + esc(v[0]) + '</text>';
        });
        if (b.text) {
          var mx = (s.x + e.x) / 2 - nx * 14 * sx2, my2 = (s.y + e.y) / 2 - ny * 14 * sx2 + 5;
          dazu(k, mx, my2, klBreite(b.text, 15) / 2, 10);
          g += '<text x="' + r1(mx) + '" y="' + r1(my2) + '" text-anchor="middle" font-size="15" fill="' +
               farbe('tinte') + '">' + esc(b.text) + '</text>';
        }
      }
      t.push(g + '</g>');
    });
    M.klassen.forEach(function (c, i) {
      var p = L.pos[i];
      dazu(k, p.x + p.b / 2, p.y + p.h / 2, p.b / 2 + 4, p.h / 2 + 4);
      var g = '<g data-bt-teil="c' + i + '"' + (o.bedienung ? ' tabindex="0" role="button" aria-label="' +
              esc('Klasse ' + c.name + ' – auswählen') + '"' : '') + '>' +
        '<rect x="' + r1(p.x) + '" y="' + p.y + '" width="' + p.b + '" height="' + p.h + '" rx="8" ' +
        'fill="' + farbe('karte') + '" stroke="' + farbe('tinte') + '" stroke-width="1.6" data-bt-kasten="1"/>';
      var y = p.y + 29;
      if (p.stereo) {
        g += '<text x="' + r1(p.x + p.b / 2) + '" y="' + (p.y + 20) + '" text-anchor="middle" font-size="14" ' +
             'fill="' + farbe('leise') + '">«' + esc(c.art === 'abstrakt' ? 'abstract' : c.art) + '»</text>';
        y += p.stereo;
      }
      g += '<text x="' + r1(p.x + p.b / 2) + '" y="' + y + '" text-anchor="middle" font-size="' + KL.name + '" ' +
           'font-weight="700"' + (c.art === 'abstrakt' ? ' font-style="italic"' : '') + ' fill="' + farbe('tinte') +
           '" data-bt-klassenname="1">' + esc(c.anzeige) + '</text>';
      var oben = p.y + KL.kopf + p.stereo;
      g += '<line x1="' + r1(p.x) + '" y1="' + oben + '" x2="' + r1(p.x + p.b) + '" y2="' + oben + '" stroke="' +
           farbe('linie') + '" stroke-width="1.4"/>';
      var zy;
      var glied = function (gi) {
        var x = c.glieder[gi];
        var s = '<text x="' + r1(p.x + 14) + '" y="' + zy + '" font-size="' + KL.glied + '" class="bt-kl-fest" ' +
          'fill="' + farbe('tinte') + '" data-bt-glied="' + gi + '"' + (x.abstrakt ? ' font-style="italic"' : '') +
          (x.statisch ? ' text-decoration="underline"' : '') + '>' + esc(x.text) + '</text>';
        zy += KL.zeile;
        return s;
      };
      var unten = oben;
      klAbteile(c).forEach(function (a, ai) {
        if (ai) {
          g += '<line x1="' + r1(p.x) + '" y1="' + unten + '" x2="' + r1(p.x + p.b) + '" y2="' + unten +
               '" stroke="' + farbe('linie') + '" stroke-width="1.4"/>';
        }
        zy = unten + 23;
        a.forEach(function (gi) { g += glied(gi); });
        unten += a.length ? a.length * KL.zeile + 10 : 12;
      });
      t.push(g + '</g>');
    });
    var rand = 14;
    var vb = [r1(k.x0 - rand), r1(k.y0 - rand), r1(k.x1 - k.x0 + 2 * rand), r1(k.y1 - k.y0 + 2 * rand)];
    // Nie groesser als gezeichnet (eine Einheit ~ ein Pixel der Buehne): Eine
    // einzelne Klasse wurde sonst auf die ganze Hoehe aufgeblasen und drueckte
    // die Folie in Lead und Fusszeile
    t.unshift('<svg viewBox="' + vb.join(' ') + '" style="max-width:' + Math.round(k.x1 - k.x0 + 2 * rand) +
              'px;margin:0 auto" role="img" aria-label="' +
              esc('Klassendiagramm mit ' + M.klassen.length + ' Klassen') + '"' +
              (o.bedienung ? ' class="kein-klick"' : '') + '>');
    t.push('</svg>');
    t.push('<div class="bt-unten"><div class="bt-kl-text" data-bt-teil="text"></div></div>');
    if (o.bedienung) t.push('<div class="bt-bedienung kein-klick" data-bt-teil="bedienung"></div>');
    return t.join('');
  }

  function klNamen(liste) {
    return liste.map(function (x) { return esc(x.glied ? x.glied.name + (x.glied.methode ? '()' : '') : x); }).join(', ');
  }

  function klassenStand(w, o, n, spiel) {
    var M = klModell(o), L = klLagen(o), anzahl = M.klassen.length;
    var wahl = typeof spiel.wahl === 'number' && spiel.wahl >= 0 && spiel.wahl < anzahl ? spiel.wahl : null;
    var alles = wahl !== null || !o.aufbau;
    var da = Object.create(null);
    var zeig = Object.create(null);           // je Klasse: so viele Mitglieder sichtbar
    var neu = null, neuGlied = null;          // was zuletzt dazukam - es leuchtet
    if (alles || o.aufdecken !== 'mitglieder') {
      var zahl = alles ? anzahl : Math.min(anzahl, n + 1);
      L.reihenfolge.slice(0, zahl).forEach(function (i) { da[i] = true; zeig[i] = Infinity; });
      if (!alles && n > 0) neu = L.reihenfolge[zahl - 1];
    } else {
      // Mitglied fuer Mitglied: die erste Klasse steht leer da, jede weitere
      // kostet einen Klick fuer ihren Kasten, dann einen je Mitglied
      var rest = n;
      L.reihenfolge.forEach(function (i, j) {
        if (rest < 0) return;
        if (j > 0) {
          if (rest === 0) { rest = -1; return; }
          rest--;
          neu = i; neuGlied = null;
        }
        da[i] = true;
        var reihe = klReihe(M.klassen[i]);
        var m = Math.min(rest, reihe.length);
        zeig[i] = m;
        rest -= m;
        if (m > 0) { neu = i; neuGlied = reihe[m - 1]; }
        if (m < reihe.length) rest = -1;
      });
      if (n === 0) neu = null;
    }
    var info = wahl !== null ? klInfo(M, wahl) : null;
    var verwandt = Object.create(null);
    if (info) {
      verwandt[wahl] = 'selbst';
      info.vorfahren.forEach(function (p) { verwandt[p] = 'vorfahr'; });
      info.schnitt.forEach(function (p) { verwandt[p] = 'schnitt'; });
    }
    var ueber = Object.create(null);
    if (info) info.ueberschreibt.forEach(function (u) { ueber[u.glied.name] = true; });

    // Erst alles zuruecksetzen, dann den Stand aufbauen
    M.klassen.forEach(function (c, i) {
      var g = teil(w, 'c' + i);
      if (!g) return;
      var rolle = verwandt[i];
      g.setAttribute('opacity', !da[i] ? '0' : (info && !rolle ? '0.3' : '1'));
      var r = g.querySelector('[data-bt-kasten]');
      var heiss = rolle === 'selbst' || (i === neu && neuGlied === null);
      r.setAttribute('stroke', heiss || rolle ? farbe('primaer') : farbe('tinte'));
      r.setAttribute('stroke-width', heiss ? '3.4' : rolle ? '2.4' : '1.6');
      r.setAttribute('fill', rolle === 'selbst' && window.H && window.H.weich ? window.H.weich(farbe('primaer'))
                                                                             : farbe('karte'));
      var reihe = klReihe(c);
      Array.prototype.forEach.call(g.querySelectorAll('[data-bt-glied]'), function (t) {
        var gi = parseInt(t.getAttribute('data-bt-glied'), 10);
        var x = c.glieder[gi];
        var sichtbar = reihe.indexOf(gi) < (zeig[i] === undefined ? 0 : zeig[i]);
        var ton = 'tinte';
        if (rolle === 'selbst') ton = x.methode && ueber[x.name] ? 'warn' : 'gut';
        else if (rolle === 'vorfahr') ton = x.sicht === '-' ? 'leise' : 'primaer';
        else if (rolle === 'schnitt') ton = 'primaer';
        if (i === neu && gi === neuGlied) ton = 'primaer';
        t.setAttribute('fill', farbe(ton));
        t.setAttribute('font-weight', i === neu && gi === neuGlied ? '700' : '400');
        t.setAttribute('opacity', !sichtbar ? '0' : spiel.aussen && x.sicht && x.sicht !== '+' ? '0.18' : '1');
      });
    });
    M.bez.forEach(function (b, bi) {
      var g = teil(w, 'r' + bi);
      if (!g) return;
      var ia = M.nach[b.kind !== undefined ? b.kind : b.a], ib = M.nach[b.eltern !== undefined ? b.eltern : b.b];
      var sicht = da[ia] && da[ib];
      var heiss = info && (b.art === 'erbt' || b.art === 'implementiert') && verwandt[ia] && verwandt[ib];
      g.setAttribute('opacity', !sicht ? '0' : (info && !heiss ? '0.3' : '1'));
      Array.prototype.forEach.call(g.querySelectorAll('[data-bt-linie], [data-bt-spitze]'), function (l) {
        l.setAttribute('stroke', heiss ? farbe('primaer') : farbe('tinte'));
        l.setAttribute('stroke-width', heiss ? '2.8' : '1.8');
      });
    });

    var text = teil(w, 'text');
    var h = '';
    if (info) {
      var c = M.klassen[wahl];
      var nur = function (liste) {
        return spiel.aussen ? liste.filter(function (x) { return (x.glied || x).sicht === '+' || !(x.glied || x).sicht; })
                            : liste;
      };
      var direkt = L.eltern[wahl].map(function (p) { return M.klassen[p]; });
      var erbt = direkt.filter(function (p) { return p.art !== 'interface'; }).map(function (p) { return p.name; });
      var impl = direkt.filter(function (p) { return p.art === 'interface'; }).map(function (p) { return p.name; });
      h += '<b>' + esc(c.anzeige) + '</b>' + (erbt.length ? ' erbt von ' + esc(erbt.join(', ')) : '') +
           (impl.length ? (erbt.length ? ',' : '') + ' implementiert ' + esc(impl.join(', ')) : '') +
           (spiel.aussen ? ' · <i>von außen gesehen</i>' : '');
      // Was ein Interface verlangt: erfuellt die Klasse es selbst, ueber eine
      // Basisklasse - oder fehlt es (bei einer konkreten Klasse ein Fehler)
      var hatSchon = Object.create(null);
      c.glieder.concat(info.geerbt.map(function (x) { return x.glied; })).forEach(function (x) {
        if (x.methode) hatSchon[x.name] = true;
      });
      var erfuellt = info.verlangt.filter(function (v) {
        return c.glieder.some(function (x) { return x.methode && x.name === v.glied.name; });
      });
      var fehlt = info.verlangt.filter(function (v) { return v.glied.methode && !hatSchon[v.glied.name]; });
      var erfuelltName = Object.create(null);
      erfuellt.forEach(function (v) { erfuelltName[v.glied.name] = true; });
      var eigen = nur(c.glieder.filter(function (x) { return !(x.methode && (ueber[x.name] || erfuelltName[x.name])); }));
      if (eigen.length) h += '<br><span class="bt-kl-gut">eigen:</span> ' + klNamen(eigen.map(function (x) { return { glied: x }; }));
      var geerbt = nur(info.geerbt);
      if (geerbt.length) h += '<br><span class="bt-kl-geerbt">geerbt:</span> ' + klNamen(geerbt);
      if (info.ueberschreibt.length) {
        h += '<br><span class="bt-kl-warn">überschreibt:</span> ' + info.ueberschreibt.map(function (u) {
          return esc(u.glied.name) + '() aus ' + esc(u.von);
        }).join(', ');
      }
      if (erfuellt.length) {
        h += '<br><span class="bt-kl-gut">erfüllt das Interface:</span> ' + erfuellt.map(function (v) {
          return esc(v.glied.name) + '() aus ' + esc(v.von);
        }).join(', ');
      }
      if (fehlt.length && c.art === 'klasse') {
        h += '<br><span class="bt-kl-schlecht">fehlt - das Interface verlangt es:</span> ' + fehlt.map(function (v) {
          return esc(v.glied.name) + '() aus ' + esc(v.von);
        }).join(', ');
      }
      if (info.privat.length && !spiel.aussen) {
        h += '<br><span class="bt-kl-leise">privat in der Basisklasse, hier nicht zugreifbar:</span> ' + klNamen(info.privat);
      }
      if (spiel.aussen) {
        var versteckt = c.glieder.filter(function (x) { return x.sicht && x.sicht !== '+'; });
        if (versteckt.length) {
          h += '<br><span class="bt-kl-leise">von außen nicht sichtbar:</span> ' +
               klNamen(versteckt.map(function (x) { return { glied: x }; }));
        }
      }
    } else if (neu !== null && neuGlied !== null) {
      h = '<b>' + esc(M.klassen[neu].anzeige) + '</b> · <span class="bt-kl-fest-text">' +
          esc(M.klassen[neu].glieder[neuGlied].text) + '</span>';
    } else if (neu !== null) {
      var nc = M.klassen[neu];
      var eltern = L.eltern[neu].map(function (p) { return M.klassen[p]; });
      var e1 = eltern.filter(function (p) { return p.art !== 'interface'; }).map(function (p) { return p.name; });
      var i1 = eltern.filter(function (p) { return p.art === 'interface'; }).map(function (p) { return p.name; });
      h = '<b>' + esc(nc.anzeige) + '</b>' + (nc.art !== 'klasse' ? ' «' + (nc.art === 'abstrakt' ? 'abstract' : nc.art) + '»' : '') +
          (e1.length ? ' erbt von ' + esc(e1.join(', ')) : '') +
          (i1.length ? (e1.length ? ',' : '') + ' implementiert ' + esc(i1.join(', ')) : '');
    }
    text.innerHTML = h;
  }

  function klassenBedienen(w, o, spiel, neu) {
    var box = teil(w, 'bedienung');
    if (!box) return null;
    var weg = [];
    var hoeren = function (el, art, f) { el.addEventListener(art, f); weg.push(function () { el.removeEventListener(art, f); }); };
    klModell(o).klassen.forEach(function (c, i) {
      var g = teil(w, 'c' + i);
      if (!g) return;
      var waehlen = function (ev) {
        if (ev.type === 'keydown' && ev.key !== 'Enter' && ev.key !== ' ') return;
        ev.stopPropagation();
        ev.preventDefault();
        spiel.wahl = spiel.wahl === i ? null : i;
        neu();
      };
      hoeren(g, 'click', waehlen);
      hoeren(g, 'keydown', waehlen);
    });
    box.innerHTML = '';
    var t = document.createElement('span');
    t.className = 'bt-bandtext';
    t.textContent = 'Klasse anklicken: was sie erbt und selbst kann';
    box.appendChild(t);
    var l = document.createElement('label');
    var c = document.createElement('input');
    c.type = 'checkbox';
    c.setAttribute('data-bt-aussen', '1');
    l.appendChild(c);
    l.appendChild(document.createTextNode('nur, was von außen sichtbar ist (+)'));
    box.appendChild(l);
    hoeren(c, 'change', function () { spiel.aussen = c.checked; neu(); });
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = '↺';
    b.title = 'zurück zum Stand der Folie';
    hoeren(b, 'click', function (ev) {
      ev.stopPropagation();
      spiel.wahl = null;
      spiel.aussen = false;
      c.checked = false;
      neu();
    });
    box.appendChild(b);
    return function () { weg.forEach(function (f) { f(); }); box.innerHTML = ''; };
  }

  definiere('klassen', {
    fassung: 1,
    beschreibung: {
      zweck: 'Ein UML-Klassendiagramm aus PlantUML-Text: Basisklassen oben, Unterklassen darunter, ' +
        'Klick für Klick eine Klasse dazu. Das Publikum klickt eine Klasse an und sieht, was sie ' +
        'selbst hat (grün), was sie erbt (violett), was sie überschreibt (Bernstein) und was ein ' +
        'Interface verlangt; ein Haken zeigt nur, was von außen sichtbar ist. Das rechnet das ' +
        'Bauteil aus dem Diagramm - nie das Modell. Steht das Diagramm im Material als PlantUML, ' +
        'übernimm es WÖRTLICH. Zeichne eine UML-Klasse NIE selbst als SVG oder als Text-Kasten - ' +
        'auch nicht, wenn der Wunsch „animiert“ oder „zum Durchklicken“ sagt: dafür gibt es ' +
        '`aufdecken: "mitglieder"`. Trennstriche (--) aus dem PlantUML erscheinen als Linie.',
      passt: 'Vererbung, abstrakte Klassen, Interfaces, Kapselung (+ - #), Überschreiben, ' +
        'Komposition und Aggregation in OOP; Klassendiagramme aus dem Skriptum.',
      passtNicht: 'Sequenz-, Aktivitäts-, Zustands- und Use-Case-Diagramme, Pakete, mehr als 8 ' +
        'Klassen oder 12 Mitglieder je Klasse (dann auf mehrere Folien aufteilen), Objektdiagramme.',
      schritte: 'mit `aufbau: true` (Vorgabe) ein Klick je weiterer Klasse, Basisklassen zuerst; mit ' +
        '`aufdecken: "mitglieder"` ein Klick je Mitglied - nimm das für eine einzelne Klasse, die ' +
        'Zeile für Zeile erklärt wird (sonst hat sie keinen einzigen Klick); die ' +
        'Engine zählt sie selbst - setze kein `schritte:`. Hat die Folie schon eigene data-ab-Stufen, ' +
        'verschiebt `ab` den ersten Schritt.',
      bedienung: 'mit `bedienung: true` (Vorgabe) wählt das Publikum eine Klasse an (eigen, geerbt, ' +
        'überschrieben, privat) und schaltet „nur, was von außen sichtbar ist“.'
    },
    optionen: {
      required: ['plantuml'],
      properties: {
        plantuml: { type: 'string', minLength: 7, maxLength: 4000,
          description: 'das Klassendiagramm in PlantUML, wörtlich aus dem Material. Verstanden: class, ' +
            'abstract class, interface, enum, extends/implements, Mitglieder mit + - # ~, {abstract}, ' +
            '{static}, Trenner --, Beziehungen <|-- <|.. --|> ..|> *-- o-- --> ..> -- mit "1" "0..*" ' +
            'und ": Text"; @startuml, skinparam, scale, note werden übergangen. Alles andere ist ein Befund' },
        aufbau: { type: 'boolean', 'default': true, description: 'Klick für Klick aufbauen (false: alles sofort)' },
        aufdecken: { type: 'string', enum: ['klassen', 'mitglieder'], 'default': 'klassen',
          description: 'klassen: ein Klick je Klasse; mitglieder: ein Klick je Mitglied, Zeile für Zeile - ' +
            'auch bei einer einzigen Klasse, zum Durchgehen und Erklären' },
        bedienung: { type: 'boolean', 'default': true },
        belege: { type: 'array', maxItems: 12,
          description: 'Aussagen aus dem Material: das Bauteil rechnet jede nach und meldet, wenn sie nicht ' +
            'stimmt. hat = die Klasse kann das Mitglied benutzen (eigen, geerbt und nicht privat, oder vom ' +
            'Interface); erbtVon = direkt oder über Zwischenstufen',
          items: { type: 'object', required: ['klasse', 'erwartet'], additionalProperties: false,
            properties: { klasse: { type: 'string', maxLength: 40 },
                          hat: { type: 'string', maxLength: 40, description: 'Name eines Mitglieds, z. B. "Tanken"' },
                          erbtVon: { type: 'string', maxLength: 40 },
                          erwartet: { type: 'boolean' } } } },
        ab: AB_SCHEMA
      }
    },
    pruefe: function (o) {
      var M = klModell(o);
      var f = M.fehler.slice();
      if (f.length) return f;
      if (!M.klassen.length) return ['keine einzige Klasse gefunden'];
      if (M.klassen.length > 8) return ['höchstens 8 Klassen (sind ' + M.klassen.length + ') - auf zwei Folien aufteilen'];
      if (M.bez.length > 16) f.push('höchstens 16 Beziehungen (sind ' + M.bez.length + ')');
      M.bez.forEach(function (b) {
        [b.kind, b.eltern, b.a, b.b].forEach(function (nm) {
          if (nm !== undefined && M.nach[nm] === undefined) {
            f.push('Zeile ' + b.zeile + ': Klasse „' + nm + '“ ist nirgends als class/interface angelegt');
          }
        });
        if (b.kind !== undefined && b.kind === b.eltern) f.push('Zeile ' + b.zeile + ': „' + b.kind + '“ erbt von sich selbst');
      });
      if (f.length) return f;
      var eltern = klEltern(M);
      var zustand = [];
      var kreis = null;
      (function () {
        function besuch(k, weg) {
          if (zustand[k] === 2 || kreis) return;
          if (zustand[k] === 1) { kreis = weg.concat([M.klassen[k].name]); return; }
          zustand[k] = 1;
          eltern[k].forEach(function (p) { besuch(p, weg.concat([M.klassen[k].name])); });
          zustand[k] = 2;
        }
        for (var k = 0; k < M.klassen.length; k++) besuch(k, []);
      })();
      if (kreis) return ['Vererbung im Kreis: ' + kreis.join(' → ')];
      (o.belege || []).forEach(function (b) {
        var i = M.nach[b.klasse];
        if (i === undefined) { f.push('Beleg: Klasse „' + b.klasse + '“ gibt es nicht'); return; }
        if ((b.hat === undefined) === (b.erbtVon === undefined)) {
          f.push('Beleg zu „' + b.klasse + '“: genau eines von hat und erbtVon'); return;
        }
        var info = klInfo(M, i), ist;
        if (b.hat !== undefined) {
          var gesucht = b.hat.replace(/\(\s*\)$/, '');
          ist = M.klassen[i].glieder.concat(info.geerbt.map(function (x) { return x.glied; }),
            info.ueberschreibt.map(function (x) { return x.glied; }),
            info.verlangt.map(function (x) { return x.glied; })).some(function (g) { return g.name === gesucht; });
          if (ist !== b.erwartet) {
            f.push('Beleg „' + b.klasse + ' hat ' + b.hat + '“: erwartet ' + (b.erwartet ? 'ja' : 'nein') +
                   ', laut Diagramm ' + (ist ? 'ja' : 'nein'));
          }
        } else {
          var p = M.nach[b.erbtVon];
          if (p === undefined) { f.push('Beleg: Klasse „' + b.erbtVon + '“ gibt es nicht'); return; }
          ist = info.vorfahren.indexOf(p) >= 0 || info.schnitt.indexOf(p) >= 0;
          if (ist !== b.erwartet) {
            f.push('Beleg „' + b.klasse + ' erbt von ' + b.erbtVon + '“: erwartet ' + (b.erwartet ? 'ja' : 'nein') +
                   ', laut Diagramm ' + (ist ? 'ja' : 'nein'));
          }
        }
      });
      return f;
    },
    stufen: function (o) {
      if (!o.aufbau) return 0;
      var M = klModell(o);
      if (o.aufdecken !== 'mitglieder') return Math.max(0, M.klassen.length - 1);
      return M.klassen.reduce(function (s2, c) { return s2 + c.glieder.length; }, 0) + M.klassen.length - 1;
    },
    zeichne: klassenZeichnen,
    spielNeu: function () { return { wahl: null, aussen: false }; },
    stand: klassenStand,
    bedienen: klassenBedienen,
    beispiel: [
      '{',
      '  titel: \'Was kann ein Motorrad?\',',
      '  inhalt: function () {',
      '    return BAUTEIL.klassen({',
      '      plantuml: [',
      '        \'abstract class Fahrzeug {\',',
      '        \'  + Geschwindigkeit<+get;-set>: int\',',
      '        \'  + Tank<+get;-set>: double\',',
      '        \'  + Fahren(distanz: double)\',',
      '        \'  + Tanken(menge: double)\',',
      '        \'}\',',
      '        \'class Auto extends Fahrzeug {\',',
      '        \'  + AnzahlTueren: int\',',
      '        \'  + TuerOeffnen(tuer: int)\',',
      '        \'}\',',
      '        \'class Motorrad extends Fahrzeug {\',',
      '        \'  - wheelieMoeglich: bool\',',
      '        \'  + Wheelie()\',',
      '        \'}\'',
      '      ].join(\'\\n\'),',
      '      belege: [',
      '        { klasse: \'Motorrad\', hat: \'Tanken\', erwartet: true },',
      '        { klasse: \'Motorrad\', hat: \'TuerOeffnen\', erwartet: false }',
      '      ]',
      '    });',
      '  },',
      '  start: BAUTEIL.start,',
      '  schritt: BAUTEIL.schritt,',
      '  notizen: \'Motorrad anklicken: Tanken() kommt von Fahrzeug, TuerOeffnen() hat es nicht - \' +',
      '    \'das steht bei Auto. Mit dem Haken verschwindet wheelieMoeglich: privat.\'',
      '}'
    ].join('\n')
  });

  /* /bauteil:klassen */

  return api;
})();
