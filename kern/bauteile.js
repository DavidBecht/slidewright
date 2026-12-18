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
   auch das PDF. Kein Netz, kein Zufall - ausser aus einer festen Saat
   (qlernen): derselbe Stand auf jedem Rechner, auch im PDF.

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
    '  border-radius: var(--radius, 14px); padding: 14px 18px 12px; color: var(--tinte); box-sizing: border-box; }',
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
    '  border: 1px solid var(--knopf-rand, var(--linie)); border-radius: var(--knopf-radius, 8px);',
    '  background: var(--knopf-grund, var(--papier)); color: var(--knopf-tinte, var(--tinte));',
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
    '.bauteil svg.bt-kurve { width: 260px; height: 72px; flex: none; }',
    '.bt-sql-code { font-family: var(--fest); font-size: 17px; background: var(--nacht); color: var(--nacht-tinte);',
    '  border-radius: 10px; padding: 8px 14px; margin-bottom: 10px; line-height: 1.45; white-space: pre-wrap; }',
    '.bt-sql-titel { display: inline-block; font-size: 13px; color: var(--nacht-leise); margin-right: 10px; }',
    '.bt-sql-hier { background: var(--nacht-akzent); color: var(--nacht); border-radius: 4px; padding: 0 3px; }',
    '.bt-sql-flaeche { display: flex; gap: 14px; align-items: flex-start; }',
    '.bt-sql-seite { flex: 1 1 0; min-width: 0; overflow: hidden; }',
    '.bt-sql-pfeil { align-self: center; font-size: 26px; color: var(--leise); }',
    '.bt-sql-kopf { font-family: var(--fest); font-size: 13px; color: var(--leise); margin-bottom: 4px; }',
    '.bt-sql-tabelle { border-collapse: collapse; font-family: var(--fest); font-size: 14px; width: 100%; }',
    '.bt-sql-tabelle th { text-align: left; font-weight: 600; border-bottom: 2px solid var(--linie); padding: 2px 8px; }',
    '.bt-sql-tabelle td { padding: 2px 8px; border-bottom: 1px solid var(--linie); white-space: nowrap; }',
    '.bt-sql-tabelle tr.bt-sql-raus td { color: var(--leise); opacity: .55; }',
    '.bt-sql-tabelle tr.bt-sql-drin td { background: var(--gut-weich); }',
    '.bt-sql-tabelle tr.bt-sql-g0 td { background: var(--primaer-weich); }',
    '.bt-sql-tabelle tr.bt-sql-g1 td { background: var(--gut-weich); }',
    '.bt-sql-tabelle tr.bt-sql-g2 td { background: var(--warn-weich); }',
    '.bt-sql-tabelle tr.bt-sql-g3 td { background: var(--schlecht-weich); }',
    '.bt-sql-ergebnis tr:not([class]) td { background: var(--gut-weich); }',
    '.bt-sql-wo { font-size: 13px; } .bt-sql-ja { color: var(--gut); } .bt-sql-nein { color: var(--leise); }',
    '.bt-sql-unb { color: var(--warn); font-weight: 600; }',
    '.bt-sql-null { color: var(--leise); font-style: italic; }',
    '.bt-sql-leer { font-size: 15px; color: var(--leise); padding: 18px 8px; border: 1px dashed var(--linie); border-radius: 8px; }',
    '.bt-sql-wahl button[aria-pressed="true"] { border-color: var(--primaer); color: var(--primaer); font-weight: 600; }',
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

  /** Die oeffentliche Flaeche: je Bauteil die Namen seiner Optionen, Felder
      einer Objekt-Option als „option.feld“. Fuer pruefe_kern_kompat.py - was
      hier steht, faellt nie weg (Vortraege ohne eigenes kern/, 2.12.2026). */
  api.flaeche = function () {
    var aus = {};
    api.namen().forEach(function (name) {
      var props = DEF[name].optionen.properties || {};
      var liste = [];
      Object.keys(props).forEach(function (k) {
        liste.push(k);
        var p = props[k] || {};
        var innen = p.properties || (p.items && p.items.properties);
        if (innen) Object.keys(innen).forEach(function (f) { liste.push(k + '.' + f); });
      });
      aus[name] = liste.sort();
    });
    return aus;
  };

  /* ========================================================= gemeinsam */

  /* Was mehrere Bauteile brauchen, steht hier und nicht in einem Bauteil-
     block: Der Export laesst unbenutzte Bloecke weg (einzeldatei.py), und
     ein Block darf dann nur auf diesen Abschnitt und auf die Bloecke
     zaehlen, die er mit „braucht:“ nennt. */

  var AB_SCHEMA = { type: 'integer', minimum: 1, maximum: 30, 'default': 1,
    description: 'ab welchem Klick der erste Schritt kommt - nur nötig, wenn die Folie selbst ' +
                 'schon data-ab-Stufen hat' };

  function r1(x) { return Math.round(x * 10) / 10; }

  /** Was gezeichnet ist, soll ganz zu sehen sein - der Rahmen der Zeichnung. */
  function kasten0() { return { x0: Infinity, y0: Infinity, x1: -Infinity, y1: -Infinity }; }

  function dazu(k, x, y, rx, ry) {
    rx = rx || 0; ry = ry === undefined ? rx : ry;
    k.x0 = Math.min(k.x0, x - rx); k.x1 = Math.max(k.x1, x + rx);
    k.y0 = Math.min(k.y0, y - ry); k.y1 = Math.max(k.y1, y + ry);
  }

  function textBreite(t, groesse) { return Array.from(String(t)).length * groesse * 0.56; }

  function teil(w, name) { return w.querySelector('[data-bt-teil="' + name + '"]'); }

  function zahlText(x) {
    var r = Math.round(x * 1e6) / 1e6;
    return String(r).replace('.', ',').replace('-', '−');
  }

  /** Zwei Stellen, Komma, echtes Minus - wie die Zahl auf der Folie steht. */
  function gwZahl(x) {
    var s = (Math.round(x * 100) / 100).toFixed(2);
    if (s === '-0.00') s = '0.00';
    return s.replace('.', ',').replace('-', '−');
  }

  /** Eine kleine Kurve: Werte je Episode, bei vielen gemittelt. */
  function kurvePunkte(werte, x0, y0, b, h) {
    if (!werte.length) return { punkte: '', min: 0, max: 0 };
    var stuecke = Math.min(werte.length, 120), mittel = [];
    for (var k = 0; k < stuecke; k++) {
      var von = Math.floor(k * werte.length / stuecke), bis = Math.floor((k + 1) * werte.length / stuecke);
      var s = 0;
      for (var i = von; i < bis; i++) s += werte[i];
      mittel.push(s / Math.max(1, bis - von));
    }
    var min = Math.min.apply(null, mittel), max = Math.max.apply(null, mittel);
    var spanne = max - min || 1;
    var punkte = mittel.map(function (v, k) {
      var x = x0 + (mittel.length === 1 ? b : k * b / (mittel.length - 1));
      return r1(x) + ',' + r1(y0 + h - (v - min) / spanne * h);
    }).join(' ');
    return { punkte: punkte, min: min, max: max };
  }

  function weichVon(rolle) {
    var F = (window.H && window.H.F) || {};
    return F[rolle + 'Weich'] || F.primaerWeich || '#ebe8fd';
  }

  /* ============================================================ automat */
  /* bauteil:automat */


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

  /* ========================================================== gitterwelt */
  /* bauteil:gitterwelt */

  /* Ein Gitter mit Waenden und belohnten Feldern - die Umgebung des
     Reinforcement Learning (Nutzer, 29. November 2026, aus den Laboren des
     RL-Vortrags der 4HIF). Die Werte rechnet das Bauteil: Wertiteration,
     genau, ohne Zufall. Gezeigt wird Runde fuer Runde, wie sich der Wert
     vom Ziel aus ausbreitet, am Ende die Politik und der Weg vom Start. */

  var GW_DR = [-1, 1, 0, 0], GW_DC = [0, 0, -1, 1];
  var GW_PFEIL = ['↑', '↓', '←', '→'];
  var GW_MAX_RUNDEN = 1000;


  var GW_MODELL = typeof WeakMap === 'function' ? new WeakMap() : null;

  function gwModell(o) {
    var m = GW_MODELL && GW_MODELL.get(o);
    if (m) return m;
    var R = o.karte.length, C = o.karte[0].length;
    var feld = Object.create(null);
    o.felder.forEach(function (f) { feld[f.zeichen] = f; });
    var z = [], start = null;
    for (var r = 0; r < R; r++) {
      z.push([]);
      for (var c = 0; c < C; c++) {
        var ch = o.karte[r].charAt(c);
        if (ch === '#') z[r].push({ art: 'wand' });
        else if (ch === 'S') { z[r].push({ art: 'start' }); start = [r, c]; }
        else if (ch === '.') z[r].push({ art: 'frei' });
        else z[r].push({ art: 'sonder', f: feld[ch], zeichen: ch });
      }
    }
    m = { R: R, C: C, z: z, start: start, stabil: Object.create(null) };
    if (GW_MODELL) GW_MODELL.set(o, m);
    return m;
  }

  /** Ein Schritt: in eine Wand oder ueber den Rand heisst stehen bleiben. */
  function gwSchritt(M, o, r, c, a) {
    var nr = r + GW_DR[a], nc = c + GW_DC[a];
    if (nr < 0 || nr >= M.R || nc < 0 || nc >= M.C || M.z[nr][nc].art === 'wand') { nr = r; nc = c; }
    var ziel = M.z[nr][nc];
    var lohn = o.schrittkosten, ende = false;
    if (ziel.art === 'sonder') { lohn += ziel.f.belohnung; ende = ziel.f.ende !== false; }
    return { r: nr, c: nc, lohn: lohn, ende: ende };
  }

  /** Von hier aus wird gehandelt: keine Wand, kein Feld, das die Episode beendet. */
  function gwAktiv(M, r, c) {
    var f = M.z[r][c];
    return f.art !== 'wand' && !(f.art === 'sonder' && f.f.ende !== false);
  }

  function gwQ(M, o, V, r, c, a, gamma) {
    var s = gwSchritt(M, o, r, c, a);
    return s.lohn + (s.ende ? 0 : gamma * V[s.r][s.c]);
  }

  function gwNull(M) {
    var V = [];
    for (var r = 0; r < M.R; r++) { V.push([]); for (var c = 0; c < M.C; c++) V[r].push(0); }
    return V;
  }

  /** Eine Runde Wertiteration: V'(s) = max_a [ r + γ · V(s') ]. */
  function gwRunde(M, o, V, gamma) {
    var neu = gwNull(M);
    for (var r = 0; r < M.R; r++) {
      for (var c = 0; c < M.C; c++) {
        if (!gwAktiv(M, r, c)) continue;
        var best = -Infinity;
        for (var a = 0; a < 4; a++) best = Math.max(best, gwQ(M, o, V, r, c, a, gamma));
        neu[r][c] = best;
      }
    }
    return neu;
  }

  /** V nach k Runden, von null an. */
  function gwFolge(M, o, gamma, k) {
    var V = gwNull(M);
    for (var i = 0; i < k; i++) V = gwRunde(M, o, V, gamma);
    return V;
  }

  /** Die Werte, bei denen sich nichts mehr aendert, und nach wie vielen
      Runden sich keine angezeigte Zahl (zwei Stellen) mehr bewegt. */
  function gwStabil(M, o, gamma) {
    var schluessel = String(gamma);
    if (M.stabil[schluessel]) return M.stabil[schluessel];
    var folge = [gwNull(M)], V = folge[0], konvergiert = false;
    for (var i = 0; i < GW_MAX_RUNDEN; i++) {
      var neu = gwRunde(M, o, V, gamma);
      var d = 0;
      for (var r = 0; r < M.R; r++) for (var c = 0; c < M.C; c++) d = Math.max(d, Math.abs(neu[r][c] - V[r][c]));
      V = neu;
      folge.push(V);
      if (d < 1e-9) { konvergiert = true; break; }
    }
    var runden = folge.length - 1;
    for (var k = 0; k < folge.length; k++) {
      var gleich = true;
      for (var rr = 0; rr < M.R && gleich; rr++) {
        for (var cc = 0; cc < M.C; cc++) {
          if (gwZahl(folge[k][rr][cc]) !== gwZahl(V[rr][cc])) { gleich = false; break; }
        }
      }
      if (gleich) { runden = k; break; }
    }
    // Nicht stabil (γ = 1 mit Belohnung ohne Ende, oder sehr langsam): das
    // wird gesagt, statt eine Rundenzahl zu behaupten (sicherheits-pruefer, 0.7.0, N2)
    var aus = { V: V, runden: konvergiert ? runden : null };
    M.stabil[schluessel] = aus;
    return aus;
  }

  /** Die besten Schritte eines Felds (bei Gleichstand mehrere). */
  function gwBeste(M, o, V, r, c, gamma) {
    var q = [0, 1, 2, 3].map(function (a) { return gwQ(M, o, V, r, c, a, gamma); });
    var max = Math.max.apply(null, q);
    return q.map(function (x, a) { return Math.abs(x - max) <= 1e-9 * Math.max(1, Math.abs(max)) ? a : -1; })
      .filter(function (a) { return a >= 0; });
  }

  /** Vom Start aus immer den (ersten) besten Schritt: wohin fuehrt das? */
  function gwWeg(M, o, V, gamma) {
    if (!M.start) return { felder: [], ende: null };
    var r = M.start[0], c = M.start[1];
    var felder = [[r, c]], gesehen = Object.create(null);
    gesehen[r + ',' + c] = true;
    for (var i = 0; i < M.R * M.C; i++) {
      var a = gwBeste(M, o, V, r, c, gamma)[0];
      var s = gwSchritt(M, o, r, c, a);
      felder.push([s.r, s.c]);
      if (s.ende) return { felder: felder, ende: M.z[s.r][s.c] };
      if (gesehen[s.r + ',' + s.c]) return { felder: felder, ende: null, kreis: true };
      gesehen[s.r + ',' + s.c] = true;
      r = s.r; c = s.c;
    }
    return { felder: felder, ende: null, kreis: true };
  }

  function gwFeldName(f) { return f.name || f.zeichen; }

  function gwMasse(M) {
    var z = Math.floor(Math.min(84, 300 / M.R, 760 / M.C));
    var b = z * M.C, h = z * M.R;
    return { z: z, x0: Math.round((1000 - b) / 2), y0: 4, hoehe: h + 8 };
  }

  /** Karte und Felder einer Gitterwelt (auch fuer qlernen). */
  function gwKartePruefen(o) {
    var f = [];
    var C = o.karte[0].length;
    var starts = 0, benutzt = Object.create(null), def = Object.create(null);
    o.felder.forEach(function (x) {
      if (def[x.zeichen]) f.push('Feld „' + x.zeichen + '“ steht doppelt in felder');
      def[x.zeichen] = true;
      if (!isFinite(x.belohnung)) f.push('Feld „' + x.zeichen + '“: belohnung ist keine endliche Zahl');
    });
    o.karte.forEach(function (zeile, r) {
      if (zeile.length !== C) f.push('Zeile ' + (r + 1) + ' hat ' + zeile.length + ' Zeichen, Zeile 1 hat ' + C);
      Array.from(zeile).forEach(function (ch) {
        if (ch === 'S') starts++;
        else if (ch !== '.' && ch !== '#') {
          benutzt[ch] = true;
          if (!def[ch]) f.push('„' + ch + '“ steht in der Karte, aber nicht in felder');
        }
      });
    });
    if (starts !== 1) f.push('die Karte braucht genau ein S (Start), hat ' + starts);
    Object.keys(def).forEach(function (ch) {
      if (!benutzt[ch]) f.push('Feld „' + ch + '“ kommt in der Karte nicht vor');
    });
    if (!isFinite(o.schrittkosten) || !isFinite(o.gamma)) f.push('schrittkosten und gamma müssen endliche Zahlen sein');
    return f;
  }

  function gitterweltZeichnen(o) {
    var M = gwModell(o), m = gwMasse(M), z = m.z;
    var t = ['<svg viewBox="0 0 1000 ' + m.hoehe + '" role="img" aria-label="' +
             esc('Gitterwelt mit ' + M.R + ' mal ' + M.C + ' Feldern') + '"' +
             (o.bedienung ? ' class="kein-klick"' : '') + '>'];
    for (var r = 0; r < M.R; r++) {
      for (var c = 0; c < M.C; c++) {
        var f = M.z[r][c], x = m.x0 + c * z, y = m.y0 + r * z;
        var klickbar = o.bedienung && f.art !== 'wand';
        t.push('<g data-bt-teil="f' + r + '_' + c + '"' + (klickbar ? ' tabindex="0" role="button" aria-label="' +
               esc('Zeile ' + (r + 1) + ', Spalte ' + (c + 1) + (f.art === 'sonder' ? ', ' + gwFeldName(f.f) : '')) + '"' : '') + '>');
        t.push('<rect x="' + (x + 1) + '" y="' + (y + 1) + '" width="' + (z - 2) + '" height="' + (z - 2) +
               '" rx="6" stroke-width="1.5" data-bt-kasten="1"/>');
        if (f.art === 'sonder') {
          t.push('<text x="' + (x + z / 2) + '" y="' + (y + z * 0.42) + '" text-anchor="middle" font-size="' +
                 Math.round(z * 0.2) + '" font-weight="700" fill="' + farbe(f.f.belohnung >= 0 ? 'gut' : 'schlecht') + '">' +
                 esc(gwFeldName(f.f)) + '</text>' +
                 '<text x="' + (x + z / 2) + '" y="' + (y + z * 0.72) + '" text-anchor="middle" font-size="' +
                 Math.round(z * 0.2) + '" font-family="var(--fest)" fill="' + farbe(f.f.belohnung >= 0 ? 'gut' : 'schlecht') + '">' +
                 (f.f.belohnung > 0 ? '+' : '') + esc(zahlText(f.f.belohnung)) + '</text>');
        }
        if (f.art === 'start') {
          t.push('<text x="' + (x + 5) + '" y="' + (y + Math.max(13, Math.round(z * 0.22))) + '" font-size="' + Math.max(11, Math.round(z * 0.16)) +
                 '" font-weight="700" fill="' + farbe('primaer') + '">Start</text>');
        }
        if (gwAktiv(M, r, c)) {
          t.push('<text x="' + (x + z / 2) + '" y="' + (y + z * (f.art === 'sonder' ? 0.92 : 0.6)) + '" text-anchor="middle" ' +
                 'font-size="' + Math.round(z * (f.art === 'sonder' ? 0.16 : 0.24)) + '" font-family="var(--fest)" ' +
                 'data-bt-wert="1"></text>' +
                 '<text x="' + (x + z - 5) + '" y="' + (y + Math.round(z * 0.24)) + '" text-anchor="end" font-size="' +
                 Math.round(z * 0.22) + '" font-weight="700" fill="' + farbe('primaer') + '" data-bt-pfeil="1"></text>');
        }
        t.push('</g>');
      }
    }
    t.push('</svg>');
    t.push('<div class="bt-unten"><div class="bt-zs-text" data-bt-teil="text"></div>' +
           '<div class="bt-urteil" data-bt-teil="gamma"></div></div>');
    if (o.bedienung) t.push('<div class="bt-bedienung kein-klick" data-bt-teil="bedienung"></div>');
    return t.join('');
  }

  function gitterweltStand(w, o, n, spiel) {
    var M = gwModell(o), m = gwMasse(M), z = m.z;
    var gamma = spiel.geaendert ? spiel.gamma : o.gamma;
    var stabil = gwStabil(M, o, gamma);
    // Was gezeigt wird: nichts (n = 0), Runde k, oder das Ergebnis mit Politik
    var V = null, vorher = null, politik = false, runde = 0;
    if (spiel.geaendert || o.aufbau === 'ergebnis' && n > 0 || n > o.iterationen) {
      V = stabil.V; vorher = stabil.V; politik = true;
    } else if (n > 0) {
      runde = n;
      vorher = gwFolge(M, o, gamma, n - 1);
      V = gwRunde(M, o, vorher, gamma);
    }
    var gross = 0;
    if (V) for (var r0 = 0; r0 < M.R; r0++) for (var c0 = 0; c0 < M.C; c0++) gross = Math.max(gross, Math.abs(V[r0][c0]));
    var wahl = spiel.wahl && spiel.wahl[0] < M.R && spiel.wahl[1] < M.C ? spiel.wahl : null;
    // Der Weg vom Start, wenn die Politik steht: gestrichelt umrandete
    // Felder - eine Linie durch die Mitte laege ueber den Zahlen
    var weg = politik ? gwWeg(M, o, stabil.V, gamma) : null;
    var aufWeg = Object.create(null);
    if (weg) weg.felder.forEach(function (p) { aufWeg[p[0] + '_' + p[1]] = true; });

    for (var r = 0; r < M.R; r++) {
      for (var c = 0; c < M.C; c++) {
        var g = teil(w, 'f' + r + '_' + c);
        if (!g) continue;
        var f = M.z[r][c];
        var k = g.querySelector('[data-bt-kasten]');
        var gewaehlt = wahl && wahl[0] === r && wahl[1] === c;
        var fuell = farbe('karte'), deck = '1';
        if (f.art === 'wand') fuell = farbe('tinte');
        else if (f.art === 'sonder') fuell = farbe(f.f.belohnung >= 0 ? 'gutWeich' : 'schlechtWeich');
        else if (V && gross > 0 && V[r][c] !== 0) {
          fuell = farbe(V[r][c] > 0 ? 'primaer' : 'schlecht');
          deck = String(Math.round((0.08 + 0.42 * Math.abs(V[r][c]) / gross) * 100) / 100);
        }
        k.setAttribute('fill', fuell);
        k.setAttribute('fill-opacity', f.art === 'wand' ? '0.85' : deck);
        var amWeg = aufWeg[r + '_' + c] && !gewaehlt;
        k.setAttribute('stroke', gewaehlt || amWeg ? farbe('primaer') : farbe('linie'));
        k.setAttribute('stroke-width', gewaehlt ? '4' : amWeg ? '2.5' : '1.5');
        if (amWeg) k.setAttribute('stroke-dasharray', '6 4'); else k.removeAttribute('stroke-dasharray');
        var wt = g.querySelector('[data-bt-wert]');
        if (wt) {
          wt.textContent = V ? gwZahl(V[r][c]) : '';
          wt.setAttribute('fill', farbe('tinte'));
        }
        var pf = g.querySelector('[data-bt-pfeil]');
        if (pf) {
          pf.textContent = politik && V ? gwBeste(M, o, V, r, c, gamma).map(function (a) { return GW_PFEIL[a]; }).join('') : '';
        }
      }
    }

    teil(w, 'gamma').textContent = 'γ = ' + gwZahl(gamma);
    var text = teil(w, 'text');
    if (wahl && M.z[wahl[0]][wahl[1]] && gwAktiv(M, wahl[0], wahl[1])) {
      var basis = vorher || gwNull(M);
      var q = [0, 1, 2, 3].map(function (a) { return gwQ(M, o, basis, wahl[0], wahl[1], a, gamma); });
      var beste = gwBeste(M, o, basis, wahl[0], wahl[1], gamma)[0];
      var s = gwSchritt(M, o, wahl[0], wahl[1], beste);
      text.innerHTML = '<b>Zeile ' + (wahl[0] + 1) + ', Spalte ' + (wahl[1] + 1) + '</b> · ' +
        q.map(function (x, a) { return GW_PFEIL[a] + ' ' + gwZahl(x); }).join(' · ') + '<br>bester Schritt ' +
        GW_PFEIL[beste] + ': ' + gwZahl(s.lohn) + (s.ende ? ' (Episode zu Ende)' :
          ' + ' + gwZahl(gamma) + ' · ' + gwZahl(basis[s.r][s.c])) + ' = <b>' + gwZahl(q[beste]) + '</b>';
    } else if (wahl) {
      var sf = M.z[wahl[0]][wahl[1]];
      text.innerHTML = sf.art === 'sonder' ? '<b>' + esc(gwFeldName(sf.f)) + '</b>: wer hineingeht, bekommt ' +
        esc(zahlText(sf.f.belohnung)) + ' - und die Episode ist zu Ende.' : '';
    } else if (politik) {
      var wohin = weg && weg.ende ? '„' + esc(gwFeldName(weg.ende.f)) + '“ in ' + (weg.felder.length - 1) + ' Schritten' :
        weg && weg.kreis ? 'nirgends hin - der Weg läuft im Kreis' : '';
      text.innerHTML = (stabil.runden === null ? 'Nach ' + GW_MAX_RUNDEN + ' Runden noch nicht stabil - die Werte wachsen ' +
        'weiter (γ = 1 und eine Belohnung ohne Ende?).' : 'Stabil nach ' + stabil.runden + ' Runden.') +
        ' Die Pfeile sind die Politik: in jedem Feld der beste ' +
        'Schritt; gestrichelt der Weg vom Start.' +
        (wohin ? '<br>Vom Start aus: ' + wohin + '.' : '');
    } else if (V) {
      text.innerHTML = 'Runde ' + runde + ': Jedes Feld nimmt den besten Schritt - Belohnung + γ · Wert dahinter, ' +
        'mit den Werten der Runde davor.';
    } else {
      text.innerHTML = 'Alle Werte stehen auf 0. Jede Runde trägt die Belohnung ein Feld weiter.';
    }
  }

  function gitterweltBedienen(w, o, spiel, neu) {
    var box = teil(w, 'bedienung');
    if (!box) return null;
    var M = gwModell(o);
    var weg = [];
    var hoeren = function (el, art, f) {
      el.addEventListener(art, f);
      weg.push(function () { el.removeEventListener(art, f); });
    };
    for (var r = 0; r < M.R; r++) {
      for (var c = 0; c < M.C; c++) {
        (function (r, c) {
          var g = teil(w, 'f' + r + '_' + c);
          if (!g || M.z[r][c].art === 'wand') return;
          var waehlen = function (ev) {
            if (ev.type === 'keydown' && ev.key !== 'Enter' && ev.key !== ' ') return;
            ev.stopPropagation();
            ev.preventDefault();
            spiel.wahl = spiel.wahl && spiel.wahl[0] === r && spiel.wahl[1] === c ? null : [r, c];
            neu();
          };
          hoeren(g, 'click', waehlen);
          hoeren(g, 'keydown', waehlen);
        })(r, c);
      }
    }
    box.innerHTML = '';
    if (o.regler) {
      var l = document.createElement('label');
      var n = document.createElement('span');
      n.className = 'bt-bandtext';
      n.textContent = 'γ';
      var rg = document.createElement('input');
      rg.type = 'range';
      rg.min = '0';
      rg.max = '1';
      rg.step = '0.01';
      rg.value = String(spiel.gamma);
      rg.setAttribute('data-bt-teil', 'regler');
      rg.setAttribute('aria-label', 'Diskontfaktor γ');
      l.appendChild(n);
      l.appendChild(rg);
      box.appendChild(l);
      hoeren(rg, 'input', function () {
        spiel.gamma = Number(rg.value);
        spiel.geaendert = true;
        neu();
      });
    }
    var t = document.createElement('span');
    t.className = 'bt-bandtext';
    t.textContent = 'Feld anklicken: seine vier Schritte';
    box.appendChild(t);
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = '↺';
    b.title = 'zurück zum Stand der Folie';
    hoeren(b, 'click', function (ev) {
      ev.stopPropagation();
      spiel.gamma = o.gamma;
      spiel.geaendert = false;
      spiel.wahl = null;
      var rr = teil(w, 'regler');
      if (rr) rr.value = String(o.gamma);
      neu();
    });
    box.appendChild(b);
    return function () { weg.forEach(function (f) { f(); }); box.innerHTML = ''; };
  }

  definiere('gitterwelt', {
    fassung: 1,
    beschreibung: {
      zweck: 'Ein Gitter mit Wänden und belohnten Feldern - die Umgebung des Reinforcement Learning. ' +
        'Das Bauteil rechnet die Werte selbst (Wertiteration, genau, ohne Zufall) und zeigt Runde für ' +
        'Runde, wie sich der Wert vom Ziel aus ausbreitet; am Ende die Politik (Pfeile) und den Weg vom Start.',
      passt: 'Markov-Entscheidungsprozess, Bellman-Gleichung, Wertiteration, Diskontfaktor γ ' +
        '(kleine nahe gegen große ferne Belohnung), Politik, Q-Werte eines Felds, Schrittkosten.',
      passtNicht: 'Q-Learning mit Zufall und Exploration (ε) - das Bauteil rechnet exakt, nicht durch ' +
        'Ausprobieren; Umgebungen mit Zufall im Übergang; Gitter größer als 8 × 10; Graphen ohne Gitter ' +
        '(dafür BAUTEIL.automat).',
      schritte: 'n Runden Wertiteration (`iterationen`, Vorgabe 6), dann ein Schritt mit dem Ergebnis: ' +
        'stabile Werte, Politik, Weg vom Start. Mit `aufbau: "ergebnis"` nur dieser eine Schritt. Die ' +
        'Engine zählt sie selbst - setze kein `schritte:`.',
      bedienung: 'mit `bedienung: true` (Vorgabe) klickt das Publikum ein Feld an und sieht seine vier ' +
        'Q-Werte und die Rechnung des besten Schritts; der Regler (`regler`, Vorgabe an) ändert γ, dann ' +
        'stehen sofort die stabilen Werte und die Politik für dieses γ da.'
    },
    optionen: {
      required: ['karte', 'felder'],
      properties: {
        karte: { type: 'array', minItems: 1, maxItems: 8,
          description: 'eine Zeichenkette je Zeile, alle gleich lang: . frei, # Wand, S Start (genau einmal), ' +
            'jeder andere Buchstabe ein Feld aus „felder“',
          items: { type: 'string', minLength: 2, maxLength: 10, pattern: '^[.#A-Za-z]+$' } },
        felder: { type: 'array', minItems: 1, maxItems: 6,
          items: { type: 'object', required: ['zeichen', 'belohnung'], additionalProperties: false, properties: {
            zeichen: { type: 'string', pattern: '^[A-RT-Za-z]$', description: 'ein Buchstabe außer S, wie in der Karte' },
            belohnung: { type: 'number', minimum: -100, maximum: 100, description: 'beim Betreten' },
            ende: { type: 'boolean', 'default': true, description: 'die Episode endet beim Betreten' },
            name: { type: 'string', maxLength: 12, description: 'steht im Feld, z. B. "Ziel"' }
          } } },
        schrittkosten: { type: 'number', minimum: -10, maximum: 10, 'default': 0,
          description: 'Belohnung für jeden Schritt, z. B. -0.04' },
        gamma: { type: 'number', minimum: 0, maximum: 1, 'default': 0.9, description: 'Diskontfaktor' },
        aufbau: { type: 'string', enum: ['wertiteration', 'ergebnis'], 'default': 'wertiteration' },
        iterationen: { type: 'integer', minimum: 1, maximum: 30, 'default': 6,
          description: 'so viele Runden Wertiteration, je eine pro Klick' },
        regler: { type: 'boolean', 'default': true, description: 'Regler für γ' },
        bedienung: { type: 'boolean', 'default': true },
        belege: { type: 'array', maxItems: 12,
          description: 'Zahlen aus dem Material: {zeile, spalte, wert} ist der stabile Wert eines Felds (auf ' +
            'zwei Stellen), {endetIn: "G"} sagt, in welchem Feld der Weg vom Start endet; gamma optional',
          items: { type: 'object', additionalProperties: false, properties: {
            zeile: { type: 'integer', minimum: 1, maximum: 8 },
            spalte: { type: 'integer', minimum: 1, maximum: 10 },
            wert: { type: 'number' },
            endetIn: { type: 'string', pattern: '^[A-RT-Za-z]$' },
            gamma: { type: 'number', minimum: 0, maximum: 1 }
          } } },
        ab: AB_SCHEMA
      }
    },
    pruefe: function (o) {
      var f = gwKartePruefen(o);
      if (f.length) return f;
      var M = gwModell(o);
      (o.belege || []).forEach(function (b, i) {
        var g = b.gamma !== undefined ? b.gamma : o.gamma;
        var st = gwStabil(M, o, g), V = st.V;
        var wo = 'Beleg ' + (i + 1);
        if (st.runden === null) {
          f.push(wo + ': bei γ = ' + gwZahl(g) + ' werden die Werte nicht stabil - nichts nachzurechnen');
          return;
        }
        if (b.endetIn !== undefined) {
          var w = gwWeg(M, o, V, g);
          var ist = w.ende ? w.ende.zeichen : null;
          if (ist !== b.endetIn) {
            f.push(wo + ': erwartet endet der Weg vom Start in „' + b.endetIn + '“, gerechnet ' +
                   (ist ? 'in „' + ist + '“' : 'nirgends (er läuft im Kreis)') + ' (γ = ' + gwZahl(g) + ')');
          }
          return;
        }
        if (b.zeile === undefined || b.spalte === undefined || b.wert === undefined) {
          f.push(wo + ': braucht zeile, spalte und wert - oder endetIn');
          return;
        }
        if (b.zeile > M.R || b.spalte > M.C) { f.push(wo + ': das Feld gibt es nicht'); return; }
        if (!gwAktiv(M, b.zeile - 1, b.spalte - 1)) {
          f.push(wo + ': Zeile ' + b.zeile + ', Spalte ' + b.spalte + ' ist eine Wand oder ein Endfeld - es hat keinen Wert');
          return;
        }
        var v = V[b.zeile - 1][b.spalte - 1];
        if (Math.abs(v - b.wert) > 0.005 + 1e-9) {
          f.push(wo + ': Zeile ' + b.zeile + ', Spalte ' + b.spalte + ' - erwartet ' + gwZahl(b.wert) +
                 ', gerechnet ' + gwZahl(v) + ' (γ = ' + gwZahl(g) + ')');
        }
      });
      return f;
    },
    stufen: function (o) { return o.aufbau === 'ergebnis' ? 1 : o.iterationen + 1; },
    zeichne: gitterweltZeichnen,
    spielNeu: function (o) { return { wahl: null, gamma: o.gamma, geaendert: false }; },
    stand: gitterweltStand,
    bedienen: gitterweltBedienen,
    beispiel: [
      '{',
      '  titel: \'Wie weit schaut der Agent nach vorn?\',',
      '  inhalt: function () {',
      '    return BAUTEIL.gitterwelt({',
      '      karte: [',
      '        \'k...#\',',
      '        \'.#.#.\',',
      '        \'S#...\',',
      '        \'.#.#.\',',
      '        \'....G\'',
      '      ],',
      '      felder: [',
      '        { zeichen: \'k\', belohnung: 0.4, name: \'klein\' },',
      '        { zeichen: \'G\', belohnung: 1, name: \'groß\' }',
      '      ],',
      '      gamma: 0.9,',
      '      belege: [{ endetIn: \'G\' }, { endetIn: \'k\', gamma: 0.6 }]',
      '    });',
      '  },',
      '  start: BAUTEIL.start,',
      '  schritt: BAUTEIL.schritt,',
      '  notizen: \'Klick für Klick breitet sich der Wert von den Belohnungen aus. Am Ende: mit γ = 0,9 \' +',
      '    \'lohnt sich der weite Weg zur großen Belohnung. Regler auf 0,6 ziehen - dann nimmt er die kleine.\'',
      '}'
    ].join('\n')
  });

  /* /bauteil:gitterwelt */

  /* ================================================================ netz */
  /* bauteil:netz */

  /* Ein kleines neuronales Netz, Schicht fuer Schicht vorwaerts gerechnet
     (Nutzer, 29. November 2026, aus dem Netzlabor des RL-Vortrags). Jede
     Zahl rechnet das Bauteil aus Eingaben, Gewichten und Bias - das Modell
     nennt nur die Zahlen aus dem Material. */

  var NZ_AKT = {
    relu: { name: 'ReLU', f: function (z) { return z > 0 ? z : 0; } },
    sigmoid: { name: 'Sigmoid', f: function (z) { return 1 / (1 + Math.exp(-z)); } },
    tanh: { name: 'tanh', f: function (z) { return Math.tanh(z); } },
    linear: { name: 'linear', f: function (z) { return z; } }
  };
  var NZ_AKT_NAMEN = ['relu', 'sigmoid', 'tanh', 'linear'];
  var NZ_TIEF = '₀₁₂₃₄₅₆₇₈₉';

  function nzTief(k) { return String(k).split('').map(function (d) { return NZ_TIEF.charAt(+d); }).join(''); }

  function nzZahl(x) { return gwZahl(x); }

  /** Ein Fehler unter 0,01 stuende sonst als 0,00 da - zwei gueltige Ziffern. */
  function nzFehlerText(x) {
    if (x === 0 || Math.abs(x) >= 0.01) return gwZahl(x);
    return x.toPrecision(2).replace('.', ',');
  }

  /** Die Gewichte, ergaenzt um feste Beispielwerte, wo keine angegeben sind. */
  function nzGewichte(o) {
    return o.schichten.slice(1).map(function (n, l) {
      var m = o.schichten[l];
      var lage = [];
      for (var j = 0; j < n; j++) {
        var zeile = [];
        for (var i = 0; i < m; i++) {
          zeile.push(o.gewichte ? o.gewichte[l][j][i] : ((i * 7 + j * 3 + l * 5) % 9 - 4) / 4);
        }
        lage.push(zeile);
      }
      return lage;
    });
  }

  function nzBias(o, l, j) { return o.bias ? o.bias[l][j] : 0; }

  /** Vorwaerts: a[0] ist die Eingabe, a[l] die Ausgabe der Schicht l. */
  function nzRechnen(o, eingabe, akt) {
    var W = nzGewichte(o), L = o.schichten.length;
    var a = [eingabe.slice()], z = [null];
    for (var l = 0; l < L - 1; l++) {
      var f = NZ_AKT[l === L - 2 ? o.ausgabeAktivierung : akt].f;
      var zl = [], al = [];
      for (var j = 0; j < o.schichten[l + 1]; j++) {
        var s = nzBias(o, l, j);
        for (var i = 0; i < o.schichten[l]; i++) s += W[l][j][i] * a[l][i];
        zl.push(s);
        al.push(f(s));
      }
      z.push(zl);
      a.push(al);
    }
    return { a: a, z: z, W: W };
  }

  function nzFehler(o, aus) {
    if (!o.ziel) return null;
    var s = 0;
    aus.forEach(function (y, k) { s += (y - o.ziel[k]) * (y - o.ziel[k]); });
    return s / aus.length;
  }

  function nzName(o, l, j) {
    var L = o.schichten.length;
    if (l === 0) return (o.eingabeNamen && o.eingabeNamen[j]) || 'x' + nzTief(j + 1);
    if (l === L - 1) {
      return (o.ausgabeNamen && o.ausgabeNamen[j]) || (o.schichten[l] === 1 ? 'ŷ' : 'ŷ' + nzTief(j + 1));
    }
    return 'h' + nzTief(l) + (o.schichten[l] > 1 ? ',' + nzTief(j + 1) : '');
  }

  function nzLagen(o) {
    var L = o.schichten.length;
    var xs = o.schichten.map(function (n, l) { return 170 + l * (660 / (L - 1)); });
    var ys = o.schichten.map(function (n) {
      var abstand = n > 1 ? Math.min(72, 236 / (n - 1)) : 0;
      var aus = [];
      for (var j = 0; j < n; j++) aus.push(140 + (j - (n - 1) / 2) * abstand);
      return aus;
    });
    return { xs: xs, ys: ys };
  }

  function netzZeichnen(o) {
    var P = nzLagen(o), L = o.schichten.length;
    var W = nzGewichte(o);
    var gross = 0;
    W.forEach(function (lage) { lage.forEach(function (z) { z.forEach(function (x) { gross = Math.max(gross, Math.abs(x)); }); }); });
    var t = ['<svg viewBox="0 0 1000 300" role="img" aria-label="' +
             esc('Neuronales Netz ' + o.schichten.join('-')) + '"' + (o.bedienung ? ' class="kein-klick"' : '') + '>'];
    for (var l = 0; l < L - 1; l++) {
      for (var j = 0; j < o.schichten[l + 1]; j++) {
        for (var i = 0; i < o.schichten[l]; i++) {
          var w = W[l][j][i];
          t.push('<line x1="' + r1(P.xs[l]) + '" y1="' + r1(P.ys[l][i]) + '" x2="' + r1(P.xs[l + 1]) + '" y2="' +
                 r1(P.ys[l + 1][j]) + '" stroke="' + farbe(w >= 0 ? 'gut' : 'schlecht') + '" stroke-width="' +
                 r1(1 + 4 * (gross ? Math.abs(w) / gross : 0)) + '" data-bt-kante="' + l + '_' + j + '_' + i + '"/>');
        }
      }
    }
    for (var k = 0; k < L; k++) {
      for (var n = 0; n < o.schichten[k]; n++) {
        var x = r1(P.xs[k]), y = r1(P.ys[k][n]);
        t.push('<g data-bt-teil="n' + k + '_' + n + '"' + (o.bedienung ? ' tabindex="0" role="button" aria-label="' +
               esc(nzName(o, k, n)) + '"' : '') + '>' +
          '<circle cx="' + x + '" cy="' + y + '" r="25" stroke-width="2.4" data-bt-punkt="1"/>' +
          '<text x="' + x + '" y="' + (y + 6) + '" text-anchor="middle" font-size="16" font-family="var(--fest)" ' +
          'data-bt-wert="1"></text>');
        if (k === 0) {
          t.push('<text x="' + (x - 36) + '" y="' + (y + 6) + '" text-anchor="end" font-size="17" font-weight="600" fill="' +
                 farbe('tinte') + '">' + esc(nzName(o, k, n)) + '</text>');
        } else if (k === L - 1) {
          t.push('<text x="' + (x + 36) + '" y="' + (y + 6) + '" font-size="17" font-weight="600" fill="' +
                 farbe('tinte') + '">' + esc(nzName(o, k, n)) + '</text>');
        }
        t.push('</g>');
      }
      if (k > 0) {
        t.push('<text x="' + r1(P.xs[k]) + '" y="292" text-anchor="middle" font-size="14" font-family="var(--fest)" ' +
               'fill="' + farbe('leise') + '" data-bt-teil="akt' + k + '"></text>');
      }
    }
    t.push('</svg>');
    t.push('<div class="bt-unten"><div class="bt-zs-text" data-bt-teil="text"></div>' +
           '<div class="bt-urteil" data-bt-teil="ausgabe"></div></div>');
    if (o.bedienung) t.push('<div class="bt-bedienung kein-klick" data-bt-teil="bedienung"></div>');
    return t.join('');
  }

  function netzStand(w, o, n, spiel) {
    var L = o.schichten.length;
    var eingabe = spiel.geaendert ? spiel.eingabe : o.eingabe;
    var akt = spiel.geaendert ? spiel.akt : o.aktivierung;
    var R = nzRechnen(o, eingabe, akt);
    // Bis zu welcher Schicht gerechnet ist; mit ziel ein Schritt mehr fuer den Fehler
    var fertig = spiel.geaendert ? L - 1 : Math.min(n, L - 1);
    var fehlerDa = !!o.ziel && (spiel.geaendert || n > L - 1);
    var wahl = spiel.wahl;

    for (var l = 0; l < L - 1; l++) {
      for (var j = 0; j < o.schichten[l + 1]; j++) {
        for (var i = 0; i < o.schichten[l]; i++) {
          var kante = w.querySelector('[data-bt-kante="' + l + '_' + j + '_' + i + '"]');
          if (!kante) continue;
          var zuWahl = wahl && wahl[0] === l + 1 && wahl[1] === j;
          var jetzt = !spiel.geaendert && n === l + 1;
          kante.setAttribute('stroke-opacity', zuWahl || jetzt ? '0.95' : l + 1 <= fertig ? '0.45' : '0.18');
        }
      }
    }
    for (var k = 0; k < L; k++) {
      for (var m = 0; m < o.schichten[k]; m++) {
        var g = teil(w, 'n' + k + '_' + m);
        if (!g) continue;
        var da = k <= fertig;
        var gewaehlt = wahl && wahl[0] === k && wahl[1] === m;
        var p = g.querySelector('[data-bt-punkt]');
        p.setAttribute('fill', da && k > 0 && !spiel.geaendert && k === n ? farbe('primaerWeich') : farbe('karte'));
        p.setAttribute('stroke', gewaehlt ? farbe('primaer') : da ? farbe('tinte') : farbe('linie'));
        p.setAttribute('stroke-width', gewaehlt ? '4' : '2.4');
        var wt = g.querySelector('[data-bt-wert]');
        wt.textContent = da ? nzZahl(R.a[k][m]) : '';
        wt.setAttribute('fill', farbe('tinte'));
      }
      var an = teil(w, 'akt' + k);
      if (an) an.textContent = NZ_AKT[k === L - 1 ? o.ausgabeAktivierung : akt].name;
    }

    var aus = R.a[L - 1];
    var fehler = nzFehler(o, aus);
    teil(w, 'ausgabe').textContent = fertig === L - 1
      ? aus.map(function (y, q) { return nzName(o, L - 1, q) + ' = ' + nzZahl(y); }).join(' · ') +
        (fehlerDa ? '  ·  Fehler ' + nzFehlerText(fehler) : '')
      : '';

    var text = teil(w, 'text');
    if (wahl && wahl[0] <= fertig) {
      var wl = wahl[0], wj = wahl[1];
      if (wl === 0) {
        text.innerHTML = '<b>' + esc(nzName(o, 0, wj)) + '</b> = ' + nzZahl(eingabe[wj]) + ' - eine Eingabe, hier wird nichts gerechnet.';
      } else {
        var summe = R.W[wl - 1][wj].map(function (gw, i) {
          return nzZahl(gw) + ' · ' + nzZahl(R.a[wl - 1][i]);
        }).join(' + ');
        var b = nzBias(o, wl - 1, wj);
        var fn = NZ_AKT[wl === L - 1 ? o.ausgabeAktivierung : akt].name;
        text.innerHTML = '<b>' + esc(nzName(o, wl, wj)) + '</b>: z = ' + summe + (b ? ' + ' + nzZahl(b) : '') +
          ' = ' + nzZahl(R.z[wl][wj]) + '<br>' + esc(fn) + '(' + nzZahl(R.z[wl][wj]) + ') = <b>' + nzZahl(R.a[wl][wj]) + '</b>';
      }
    } else if (wahl) {
      text.innerHTML = 'Diese Schicht ist noch nicht gerechnet.';
    } else if (fehlerDa) {
      text.innerHTML = 'Fehler (mittleres Quadrat): ' + aus.map(function (y, q) {
        return '(' + nzZahl(y) + ' − ' + nzZahl(o.ziel[q]) + ')²';
      }).join(' + ') + (aus.length > 1 ? ', geteilt durch ' + aus.length : '') + ' = <b>' + nzFehlerText(fehler) + '</b>';
    } else if (spiel.geaendert) {
      text.innerHTML = 'Neu gerechnet, ganz durch. Ein Neuron anklicken: seine Rechnung.';
    } else if (n === 0) {
      text.innerHTML = 'Eingaben: ' + eingabe.map(function (x, i) { return esc(nzName(o, 0, i)) + ' = ' + nzZahl(x); }).join(', ') +
        '. Grün: positives Gewicht, rot: negatives, dicker heißt größer.';
    } else {
      text.innerHTML = (n === L - 1 ? 'Ausgabe' : 'Schicht ' + n) + ': jedes Neuron rechnet z = Σ Gewicht · Eingang + Bias, dann ' +
        esc(NZ_AKT[n === L - 1 ? o.ausgabeAktivierung : akt].name) + '.';
    }
  }

  function netzBedienen(w, o, spiel, neu) {
    var box = teil(w, 'bedienung');
    if (!box) return null;
    var weg = [];
    var hoeren = function (el, art, f) {
      el.addEventListener(art, f);
      weg.push(function () { el.removeEventListener(art, f); });
    };
    o.schichten.forEach(function (n, k) {
      for (var m = 0; m < n; m++) {
        (function (k, m) {
          var g = teil(w, 'n' + k + '_' + m);
          if (!g) return;
          var waehlen = function (ev) {
            if (ev.type === 'keydown' && ev.key !== 'Enter' && ev.key !== ' ') return;
            ev.stopPropagation();
            ev.preventDefault();
            spiel.wahl = spiel.wahl && spiel.wahl[0] === k && spiel.wahl[1] === m ? null : [k, m];
            neu();
          };
          hoeren(g, 'click', waehlen);
          hoeren(g, 'keydown', waehlen);
        })(k, m);
      }
    });
    box.innerHTML = '';
    if (o.regler) {
      o.eingabe.forEach(function (x, i) {
        var l = document.createElement('label');
        var nm = document.createElement('span');
        nm.className = 'bt-bandtext';
        nm.textContent = nzName(o, 0, i);
        var r = document.createElement('input');
        r.type = 'range';
        r.min = String(o.bereich[0]);
        r.max = String(o.bereich[1]);
        r.step = String(Math.max(0.01, Math.round((o.bereich[1] - o.bereich[0]) / 40 * 100) / 100));
        r.value = String(spiel.eingabe[i]);
        r.style.width = '140px';
        r.setAttribute('data-bt-teil', 'eingabe' + i);
        l.appendChild(nm);
        l.appendChild(r);
        box.appendChild(l);
        hoeren(r, 'input', function () {
          spiel.eingabe[i] = Number(r.value);
          spiel.geaendert = true;
          neu();
        });
      });
      if (o.schichten.length > 2) {
        var s = document.createElement('select');
        s.setAttribute('data-bt-teil', 'aktivierung');
        s.setAttribute('aria-label', 'Aktivierung der verdeckten Schichten');
        NZ_AKT_NAMEN.forEach(function (a) {
          var opt = document.createElement('option');
          opt.value = a;
          opt.textContent = NZ_AKT[a].name;
          if (a === spiel.akt) opt.selected = true;
          s.appendChild(opt);
        });
        box.appendChild(s);
        hoeren(s, 'change', function () {
          spiel.akt = s.value;
          spiel.geaendert = true;
          neu();
        });
      }
    }
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = '↺';
    b.title = 'zurück zum Stand der Folie';
    hoeren(b, 'click', function (ev) {
      ev.stopPropagation();
      spiel.eingabe = o.eingabe.slice();
      spiel.akt = o.aktivierung;
      spiel.geaendert = false;
      spiel.wahl = null;
      o.eingabe.forEach(function (x, i) { var r = teil(w, 'eingabe' + i); if (r) r.value = String(x); });
      var s = teil(w, 'aktivierung');
      if (s) s.value = o.aktivierung;
      neu();
    });
    box.appendChild(b);
    return function () { weg.forEach(function (f) { f(); }); box.innerHTML = ''; };
  }

  var NZ_ZAHL = { type: 'number', minimum: -100, maximum: 100 };
  var NZ_NAME = { type: 'string', minLength: 1, maxLength: 8 };

  definiere('netz', {
    fassung: 1,
    beschreibung: {
      zweck: 'Ein kleines neuronales Netz (bis 4 Schichten, je bis 5 Neuronen), Schicht für Schicht ' +
        'vorwärts gerechnet. Jede Zahl rechnet das Bauteil aus Eingaben, Gewichten und Bias; ein Klick auf ' +
        'ein Neuron zeigt seine Rechnung (Summe, Aktivierung).',
      passt: 'Neuron, Gewichte und Bias, Vorwärtsrechnung, Aktivierungsfunktionen (ReLU, Sigmoid, tanh) im ' +
        'Vergleich, mittlerer quadratischer Fehler gegen ein Ziel.',
      passtNicht: 'Training über viele Schritte, Backpropagation, große Netze (mehr als 5 Neuronen je ' +
        'Schicht), Faltungsnetze - und Gewichte, die im Material nicht stehen: ohne `gewichte` nimmt das ' +
        'Bauteil feste Beispielwerte, das sagt dann der Sprechzettel.',
      schritte: 'ein Klick je Schicht (vorwärts), mit `ziel` ein weiterer für den Fehler. Die Engine zählt ' +
        'sie selbst - setze kein `schritte:`.',
      bedienung: 'mit `bedienung: true` (Vorgabe) klickt das Publikum ein Neuron an und sieht seine Rechnung; ' +
        'mit `regler` (Vorgabe an) verstellt es die Eingaben und die Aktivierung, dann steht sofort die ganze ' +
        'Rechnung da.'
    },
    optionen: {
      required: ['schichten', 'eingabe'],
      properties: {
        schichten: { type: 'array', minItems: 2, maxItems: 4, items: { type: 'integer', minimum: 1, maximum: 5 },
          description: 'Neuronen je Schicht, von der Eingabe bis zur Ausgabe, z. B. [2, 3, 1]' },
        eingabe: { type: 'array', minItems: 1, maxItems: 5, items: NZ_ZAHL,
          description: 'je Eingabeneuron eine Zahl' },
        gewichte: { type: 'array', maxItems: 3,
          description: 'gewichte[k][j][i]: von Neuron i der Schicht k zu Neuron j der Schicht k+1',
          items: { type: 'array', maxItems: 5, items: { type: 'array', maxItems: 5, items: NZ_ZAHL } } },
        bias: { type: 'array', maxItems: 3, description: 'bias[k][j]: für Neuron j der Schicht k+1 (Vorgabe 0)',
          items: { type: 'array', maxItems: 5, items: NZ_ZAHL } },
        aktivierung: { type: 'string', enum: NZ_AKT_NAMEN, 'default': 'relu', description: 'der verdeckten Schichten' },
        ausgabeAktivierung: { type: 'string', enum: NZ_AKT_NAMEN, 'default': 'linear' },
        eingabeNamen: { type: 'array', maxItems: 5, items: NZ_NAME },
        ausgabeNamen: { type: 'array', maxItems: 5, items: NZ_NAME },
        ziel: { type: 'array', minItems: 1, maxItems: 5, items: NZ_ZAHL,
          description: 'erwartete Ausgabe; dann zeigt ein letzter Schritt den mittleren quadratischen Fehler' },
        bereich: { type: 'array', minItems: 2, maxItems: 2, items: NZ_ZAHL, 'default': [-2, 2],
          description: '[min, max] der Regler für die Eingaben' },
        regler: { type: 'boolean', 'default': true },
        bedienung: { type: 'boolean', 'default': true },
        belege: { type: 'array', maxItems: 5,
          description: 'Ausgaben aus dem Material (auf zwei Stellen): das Bauteil rechnet nach',
          items: { type: 'object', required: ['wert'], additionalProperties: false, properties: {
            ausgabe: { type: 'integer', minimum: 1, maximum: 5, description: 'welches Ausgabeneuron (Vorgabe 1)' },
            wert: { type: 'number' }
          } } },
        ab: AB_SCHEMA
      }
    },
    pruefe: function (o) {
      var f = [], S = o.schichten, L = S.length;
      if (o.eingabe.length !== S[0]) f.push('eingabe hat ' + o.eingabe.length + ' Zahlen, die erste Schicht ' + S[0] + ' Neuronen');
      if (o.gewichte) {
        if (o.gewichte.length !== L - 1) f.push('gewichte braucht ' + (L - 1) + ' Lagen (eine je Übergang), hat ' + o.gewichte.length);
        else {
          o.gewichte.forEach(function (lage, k) {
            if (lage.length !== S[k + 1]) f.push('gewichte[' + k + '] braucht ' + S[k + 1] + ' Zeilen (Neuronen der Schicht ' + (k + 2) + ')');
            else {
              lage.forEach(function (z, j) {
                if (z.length !== S[k]) f.push('gewichte[' + k + '][' + j + '] braucht ' + S[k] + ' Zahlen (Neuronen der Schicht ' + (k + 1) + ')');
              });
            }
          });
        }
      }
      if (o.bias) {
        if (o.bias.length !== L - 1) f.push('bias braucht ' + (L - 1) + ' Lagen, hat ' + o.bias.length);
        else {
          o.bias.forEach(function (b, k) {
            if (b.length !== S[k + 1]) f.push('bias[' + k + '] braucht ' + S[k + 1] + ' Zahlen');
          });
        }
      }
      if (o.eingabeNamen && o.eingabeNamen.length !== S[0]) f.push('eingabeNamen braucht ' + S[0] + ' Namen');
      if (o.ausgabeNamen && o.ausgabeNamen.length !== S[L - 1]) f.push('ausgabeNamen braucht ' + S[L - 1] + ' Namen');
      if (o.ziel && o.ziel.length !== S[L - 1]) f.push('ziel braucht ' + S[L - 1] + ' Zahlen (eine je Ausgabe)');
      if (!(o.bereich[0] < o.bereich[1])) f.push('bereich: das erste muss kleiner sein als das zweite');
      if (f.length) return f;
      var R = nzRechnen(o, o.eingabe, o.aktivierung);
      var aus = R.a[L - 1];
      if (aus.some(function (y) { return !isFinite(y); })) return ['die Ausgabe ist keine endliche Zahl'];
      (o.belege || []).forEach(function (b, i) {
        var k = (b.ausgabe || 1) - 1;
        if (k >= aus.length) { f.push('Beleg ' + (i + 1) + ': Ausgabe ' + (k + 1) + ' gibt es nicht'); return; }
        if (Math.abs(aus[k] - b.wert) > 0.005 + 1e-9) {
          f.push('Beleg ' + (i + 1) + ': ' + nzName(o, L - 1, k) + ' - erwartet ' + nzZahl(b.wert) +
                 ', gerechnet ' + nzZahl(aus[k]));
        }
      });
      return f;
    },
    stufen: function (o) { return o.schichten.length - 1 + (o.ziel ? 1 : 0); },
    zeichne: netzZeichnen,
    spielNeu: function (o) { return { wahl: null, eingabe: o.eingabe.slice(), akt: o.aktivierung, geaendert: false }; },
    stand: netzStand,
    bedienen: netzBedienen,
    beispiel: [
      '{',
      '  titel: \'Ein Neuron rechnet, dann das nächste\',',
      '  inhalt: function () {',
      '    return BAUTEIL.netz({',
      '      schichten: [2, 3, 1],',
      '      eingabe: [1, 0.5],',
      '      gewichte: [',
      '        [[0.8, -0.4], [-0.6, 0.4], [0.5, 0.5]],',
      '        [[1.0, -0.7, 0.6]]',
      '      ],',
      '      bias: [[0, 0.1, -0.2], [0.05]],',
      '      aktivierung: \'relu\',',
      '      ziel: [1.5],',
      '      belege: [{ wert: 0.98 }]',
      '    });',
      '  },',
      '  start: BAUTEIL.start,',
      '  schritt: BAUTEIL.schritt,',
      '  notizen: \'Klick für Klick eine Schicht. Das mittlere Neuron bleibt bei ReLU auf 0 - \' +',
      '    \'auf tanh umstellen und zusehen, wie es mitrechnet.\'',
      '}'
    ].join('\n')
  });

  /* /bauteil:netz */

  /* ============================================================= qlernen */
  /* bauteil:qlernen */
  /* braucht: gitterwelt */

  /* Q-Learning in derselben Gitterwelt (Nutzer, 29. November 2026, aus der
     Spielwiese und dem Explorationslabor des RL-Vortrags). Der Agent kennt
     die Karte nicht, er probiert: ε-gierig, mit Lernrate α. Der Zufall kommt
     aus einem Generator mit fester Saat - jeder Stand ist eine Funktion von
     n und der Bedienung, gedruckt und beim Zurueckblaettern derselbe. */

  /** mulberry32: klein, schnell, auf jedem Browser gleich. */
  function qlZufall(saat) {
    var a = saat >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  var QL_CACHE = typeof WeakMap === 'function' ? new WeakMap() : null;
  var QL_EPISODEN_MAX = 2000;

  /** Q nach e Episoden, von null an: Q[r][c][a], besuche[r][c],
      verlauf (je Episode Return, Schritte, Endfeld) und der Weg der letzten. */
  function qlTraining(o, alpha, eps, e) {
    var schluessel = alpha + '|' + eps + '|' + e;
    var ablage = QL_CACHE && QL_CACHE.get(o);
    if (!ablage || Object.keys(ablage).length > 300) {
      ablage = Object.create(null);
      if (QL_CACHE) QL_CACHE.set(o, ablage);
    }
    if (ablage[schluessel]) return ablage[schluessel];
    var M = gwModell(o);
    var zufall = qlZufall(o.saat);
    var Q = [], besuche = [];
    for (var r = 0; r < M.R; r++) {
      Q.push([]);
      besuche.push([]);
      for (var c = 0; c < M.C; c++) { Q[r].push([0, 0, 0, 0]); besuche[r].push(0); }
    }
    var verlauf = [], letzte = [];
    for (var ep = 0; ep < e; ep++) {
      var pr = M.start[0], pc = M.start[1], lohn = 0, schritte = 0, ziel = null;
      var weg = [[pr, pc]];
      besuche[pr][pc]++;
      while (schritte < o.maxSchritte) {
        var q = Q[pr][pc], a;
        if (zufall() < eps) {
          a = Math.floor(zufall() * 4);
        } else {
          var max = Math.max(q[0], q[1], q[2], q[3]), beste = [];
          for (var x = 0; x < 4; x++) if (q[x] === max) beste.push(x);
          a = beste[Math.floor(zufall() * beste.length)];
        }
        var s = gwSchritt(M, o, pr, pc, a);
        var dahinter = s.ende ? 0 : Math.max.apply(null, Q[s.r][s.c]);
        q[a] += alpha * (s.lohn + o.gamma * dahinter - q[a]);
        lohn += s.lohn;
        schritte++;
        pr = s.r;
        pc = s.c;
        besuche[pr][pc]++;
        if (ep === e - 1) weg.push([pr, pc]);
        if (s.ende) { ziel = M.z[pr][pc].zeichen; break; }
      }
      verlauf.push({ lohn: lohn, schritte: schritte, ziel: ziel });
      if (ep === e - 1) letzte = weg;
    }
    var aus = { Q: Q, besuche: besuche, verlauf: verlauf, letzte: letzte };
    ablage[schluessel] = aus;
    return aus;
  }

  /** Die gierigen Schritte eines Felds - leer, solange alle vier gleich sind. */
  function qlBeste(q) {
    var max = Math.max(q[0], q[1], q[2], q[3]);
    if (q[0] === q[1] && q[1] === q[2] && q[2] === q[3]) return [];
    var aus = [];
    for (var a = 0; a < 4; a++) if (Math.abs(q[a] - max) <= 1e-9 * Math.max(1, Math.abs(max))) aus.push(a);
    return aus;
  }

  /** Was der Agent jetzt taete: vom Start immer der erste beste Schritt. */
  function qlWeg(M, o, Q) {
    var r = M.start[0], c = M.start[1];
    var felder = [[r, c]], gesehen = Object.create(null);
    gesehen[r + ',' + c] = true;
    for (var i = 0; i < M.R * M.C; i++) {
      var b = qlBeste(Q[r][c]);
      if (!b.length) return { felder: felder, ende: null, offen: true };
      var s = gwSchritt(M, o, r, c, b[0]);
      felder.push([s.r, s.c]);
      if (s.ende) return { felder: felder, ende: M.z[s.r][s.c] };
      if (gesehen[s.r + ',' + s.c]) return { felder: felder, ende: null, kreis: true };
      gesehen[s.r + ',' + s.c] = true;
      r = s.r;
      c = s.c;
    }
    return { felder: felder, ende: null, kreis: true };
  }

  function qlMasse(M) {
    var z = Math.floor(Math.min(80, 290 / M.R, 600 / M.C));
    var b = z * M.C, h = z * M.R;
    return { z: z, x0: Math.max(0, Math.round((620 - b) / 2)), y0: 4, hoehe: Math.max(h + 8, 200) };
  }


  function qlernenZeichnen(o) {
    var M = gwModell(o), m = qlMasse(M), z = m.z;
    var t = ['<svg viewBox="0 0 1000 ' + m.hoehe + '" role="img" aria-label="' +
             esc('Q-Learning in einer Gitterwelt mit ' + M.R + ' mal ' + M.C + ' Feldern') + '"' +
             (o.bedienung ? ' class="kein-klick"' : '') + '>'];
    for (var r = 0; r < M.R; r++) {
      for (var c = 0; c < M.C; c++) {
        var f = M.z[r][c], x = m.x0 + c * z, y = m.y0 + r * z;
        var klickbar = o.bedienung && f.art !== 'wand';
        t.push('<g data-bt-teil="f' + r + '_' + c + '"' + (klickbar ? ' tabindex="0" role="button" aria-label="' +
               esc('Zeile ' + (r + 1) + ', Spalte ' + (c + 1) + (f.art === 'sonder' ? ', ' + gwFeldName(f.f) : '')) + '"' : '') + '>');
        t.push('<rect x="' + (x + 1) + '" y="' + (y + 1) + '" width="' + (z - 2) + '" height="' + (z - 2) +
               '" rx="6" stroke-width="1.5" data-bt-kasten="1"/>');
        if (f.art === 'sonder') {
          t.push('<text x="' + (x + z / 2) + '" y="' + (y + z * 0.45) + '" text-anchor="middle" font-size="' +
                 Math.round(z * 0.2) + '" font-weight="700" fill="' + farbe(f.f.belohnung >= 0 ? 'gut' : 'schlecht') + '">' +
                 esc(gwFeldName(f.f)) + '</text>' +
                 '<text x="' + (x + z / 2) + '" y="' + (y + z * 0.75) + '" text-anchor="middle" font-size="' +
                 Math.round(z * 0.2) + '" font-family="var(--fest)" fill="' + farbe(f.f.belohnung >= 0 ? 'gut' : 'schlecht') + '">' +
                 (f.f.belohnung > 0 ? '+' : '') + esc(zahlText(f.f.belohnung)) + '</text>');
        }
        if (f.art === 'start') {
          t.push('<text x="' + (x + 5) + '" y="' + (y + Math.max(13, Math.round(z * 0.22))) + '" font-size="' +
                 Math.max(11, Math.round(z * 0.16)) + '" font-weight="700" fill="' + farbe('primaer') + '">Start</text>');
        }
        if (gwAktiv(M, r, c)) {
          t.push('<text x="' + (x + z / 2) + '" y="' + (y + z * 0.62) + '" text-anchor="middle" font-size="' +
                 Math.round(z * 0.22) + '" font-family="var(--fest)" data-bt-wert="1"></text>' +
                 '<text x="' + (x + z - 5) + '" y="' + (y + Math.round(z * 0.24)) + '" text-anchor="end" font-size="' +
                 Math.round(z * 0.22) + '" font-weight="700" fill="' + farbe('primaer') + '" data-bt-pfeil="1"></text>');
        }
        t.push('</g>');
      }
    }
    // Rechts die Lernkurve: Return je Episode
    var kh = m.hoehe - 70;
    t.push('<text x="660" y="22" font-size="15" font-weight="600" fill="' + farbe('tinte') + '">Return je Episode</text>' +
           '<line x1="660" y1="34" x2="660" y2="' + (34 + kh) + '" stroke="' + farbe('linie') + '" stroke-width="1.5"/>' +
           '<line x1="660" y1="' + (34 + kh) + '" x2="990" y2="' + (34 + kh) + '" stroke="' + farbe('linie') + '" stroke-width="1.5"/>' +
           '<polyline fill="none" stroke="' + farbe('primaer') + '" stroke-width="2.5" data-bt-teil="kurve" points=""/>' +
           '<text x="656" y="42" text-anchor="end" font-size="12" font-family="var(--fest)" fill="' + farbe('leise') +
           '" data-bt-teil="kmax"></text>' +
           '<text x="656" y="' + (34 + kh) + '" text-anchor="end" font-size="12" font-family="var(--fest)" fill="' +
           farbe('leise') + '" data-bt-teil="kmin"></text>' +
           '<text x="990" y="' + (54 + kh) + '" text-anchor="end" font-size="13" font-family="var(--fest)" fill="' +
           farbe('leise') + '" data-bt-teil="kepisoden"></text>');
    t.push('</svg>');
    t.push('<div class="bt-unten"><div class="bt-zs-text" data-bt-teil="text"></div>' +
           '<div class="bt-urteil" data-bt-teil="werte"></div></div>');
    if (o.bedienung) t.push('<div class="bt-bedienung kein-klick" data-bt-teil="bedienung"></div>');
    return t.join('');
  }

  function qlEpisoden(o, n, spiel) {
    return Math.min(QL_EPISODEN_MAX, (n > 0 ? o.zeigen[Math.min(n, o.zeigen.length) - 1] : 0) + spiel.plus);
  }

  function qlernenStand(w, o, n, spiel) {
    var M = gwModell(o), m = qlMasse(M);
    var e = qlEpisoden(o, n, spiel);
    var T = qlTraining(o, spiel.alpha, spiel.eps, e);
    var gross = 0;
    for (var r0 = 0; r0 < M.R; r0++) {
      for (var c0 = 0; c0 < M.C; c0++) gross = Math.max(gross, Math.abs(Math.max.apply(null, T.Q[r0][c0])));
    }
    var weg = e > 0 ? qlWeg(M, o, T.Q) : null;
    var aufWeg = Object.create(null);
    if (weg) weg.felder.forEach(function (p) { aufWeg[p[0] + '_' + p[1]] = true; });
    var wahl = spiel.wahl && spiel.wahl[0] < M.R && spiel.wahl[1] < M.C ? spiel.wahl : null;

    for (var r = 0; r < M.R; r++) {
      for (var c = 0; c < M.C; c++) {
        var g = teil(w, 'f' + r + '_' + c);
        if (!g) continue;
        var f = M.z[r][c], q = T.Q[r][c];
        var bekannt = T.besuche[r][c] > 0 && gwAktiv(M, r, c);
        var v = Math.max.apply(null, q);
        var k = g.querySelector('[data-bt-kasten]');
        var gewaehlt = wahl && wahl[0] === r && wahl[1] === c;
        var fuell = farbe('karte'), deck = '1';
        if (f.art === 'wand') fuell = farbe('tinte');
        else if (f.art === 'sonder') fuell = farbe(f.f.belohnung >= 0 ? 'gutWeich' : 'schlechtWeich');
        else if (bekannt && gross > 0 && v !== 0) {
          fuell = farbe(v > 0 ? 'primaer' : 'schlecht');
          deck = String(Math.round((0.08 + 0.42 * Math.abs(v) / gross) * 100) / 100);
        }
        k.setAttribute('fill', fuell);
        k.setAttribute('fill-opacity', f.art === 'wand' ? '0.85' : deck);
        var amWeg = aufWeg[r + '_' + c] && !gewaehlt;
        k.setAttribute('stroke', gewaehlt || amWeg ? farbe('primaer') : farbe('linie'));
        k.setAttribute('stroke-width', gewaehlt ? '4' : amWeg ? '2.5' : '1.5');
        if (amWeg) k.setAttribute('stroke-dasharray', '6 4'); else k.removeAttribute('stroke-dasharray');
        var wt = g.querySelector('[data-bt-wert]');
        if (wt) {
          wt.textContent = bekannt ? gwZahl(v) : '';
          wt.setAttribute('fill', farbe('tinte'));
        }
        var pf = g.querySelector('[data-bt-pfeil]');
        if (pf) pf.textContent = bekannt ? qlBeste(q).map(function (a) { return GW_PFEIL[a]; }).join('') : '';
      }
    }

    var kh = m.hoehe - 70;
    var K = kurvePunkte(T.verlauf.map(function (x) { return x.lohn; }), 666, 40, 320, kh - 12);
    teil(w, 'kurve').setAttribute('points', K.punkte);
    teil(w, 'kmax').textContent = e ? gwZahl(K.max) : '';
    teil(w, 'kmin').textContent = e ? gwZahl(K.min) : '';
    teil(w, 'kepisoden').textContent = e ? e + (e === 1 ? ' Episode' : ' Episoden') : '';
    teil(w, 'werte').textContent = 'α = ' + gwZahl(spiel.alpha) + ' · ε = ' + gwZahl(spiel.eps) + ' · γ = ' + gwZahl(o.gamma);

    var text = teil(w, 'text');
    if (wahl && gwAktiv(M, wahl[0], wahl[1])) {
      var qw = T.Q[wahl[0]][wahl[1]];
      text.innerHTML = '<b>Zeile ' + (wahl[0] + 1) + ', Spalte ' + (wahl[1] + 1) + '</b> · ' +
        qw.map(function (x, a) { return GW_PFEIL[a] + ' ' + gwZahl(x); }).join(' · ') + ' · ' +
        T.besuche[wahl[0]][wahl[1]] + '-mal besucht<br>Jeder Besuch: Q ← Q + α · (Belohnung + γ · max Q dahinter − Q)';
    } else if (wahl) {
      var sf = M.z[wahl[0]][wahl[1]];
      text.innerHTML = sf.art === 'sonder' ? '<b>' + esc(gwFeldName(sf.f)) + '</b>: ' + esc(zahlText(sf.f.belohnung)) +
        (sf.f.ende !== false ? ', die Episode endet hier.' : '.') + ' ' + T.besuche[wahl[0]][wahl[1]] + '-mal erreicht.' : '';
    } else if (!e) {
      text.innerHTML = 'Der Agent kennt die Welt nicht: alle Q-Werte 0. Er probiert - mit ε = ' + gwZahl(spiel.eps) +
        ' wählt er so oft zufällig, sonst den besten bekannten Schritt.';
    } else {
      var l = T.verlauf[T.verlauf.length - 1];
      var wohin = weg && weg.ende ? 'zu „' + esc(gwFeldName(weg.ende.f)) + '“ in ' + (weg.felder.length - 1) + ' Schritten' :
        weg && weg.kreis ? 'im Kreis - noch nicht gelernt' : 'noch nirgends hin - dort ist alles 0';
      text.innerHTML = 'Nach ' + e + (e === 1 ? ' Episode' : ' Episoden') + '. Die letzte: ' + l.schritte + ' Schritte, Return ' +
        gwZahl(l.lohn) + (l.ziel ? '' : ' (abgebrochen nach ' + o.maxSchritte + ')') + '.<br>Gierig vom Start: ' + wohin + '.';
    }
  }

  function qlernenBedienen(w, o, spiel, neu) {
    var box = teil(w, 'bedienung');
    if (!box) return null;
    var M = gwModell(o);
    var weg = [];
    var hoeren = function (el, art, f) {
      el.addEventListener(art, f);
      weg.push(function () { el.removeEventListener(art, f); });
    };
    for (var r = 0; r < M.R; r++) {
      for (var c = 0; c < M.C; c++) {
        (function (r, c) {
          var g = teil(w, 'f' + r + '_' + c);
          if (!g || M.z[r][c].art === 'wand') return;
          var waehlen = function (ev) {
            if (ev.type === 'keydown' && ev.key !== 'Enter' && ev.key !== ' ') return;
            ev.stopPropagation();
            ev.preventDefault();
            spiel.wahl = spiel.wahl && spiel.wahl[0] === r && spiel.wahl[1] === c ? null : [r, c];
            neu();
          };
          hoeren(g, 'click', waehlen);
          hoeren(g, 'keydown', waehlen);
        })(r, c);
      }
    }
    box.innerHTML = '';
    if (o.regler) {
      [['alpha', 'α', 'Lernrate α'], ['eps', 'ε', 'Erkundung ε']].forEach(function (d) {
        var l = document.createElement('label');
        var nm = document.createElement('span');
        nm.className = 'bt-bandtext';
        nm.textContent = d[1];
        var rg = document.createElement('input');
        rg.type = 'range';
        rg.min = '0';
        rg.max = '1';
        rg.step = '0.05';
        rg.value = String(spiel[d[0]]);
        rg.style.width = '150px';
        rg.setAttribute('data-bt-teil', 'regler-' + d[0]);
        rg.setAttribute('aria-label', d[2]);
        l.appendChild(nm);
        l.appendChild(rg);
        box.appendChild(l);
        hoeren(rg, 'input', function () {
          spiel[d[0]] = Number(rg.value);
          neu();
        });
      });
    }
    [1, 10, 100].forEach(function (k) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = '+' + k;
      b.title = k === 1 ? 'eine Episode mehr' : k + ' Episoden mehr';
      b.setAttribute('data-bt-teil', 'plus' + k);
      hoeren(b, 'click', function (ev) {
        ev.stopPropagation();
        spiel.plus = Math.min(QL_EPISODEN_MAX, spiel.plus + k);
        neu();
      });
      box.appendChild(b);
    });
    var z = document.createElement('button');
    z.type = 'button';
    z.textContent = '↺';
    z.title = 'zurück zum Stand der Folie';
    hoeren(z, 'click', function (ev) {
      ev.stopPropagation();
      spiel.alpha = o.alpha;
      spiel.eps = o.epsilon;
      spiel.plus = 0;
      spiel.wahl = null;
      var ra = teil(w, 'regler-alpha'), re = teil(w, 'regler-eps');
      if (ra) ra.value = String(o.alpha);
      if (re) re.value = String(o.epsilon);
      neu();
    });
    box.appendChild(z);
    return function () { weg.forEach(function (f) { f(); }); box.innerHTML = ''; };
  }

  definiere('qlernen', {
    fassung: 1,
    beschreibung: {
      zweck: 'Q-Learning in einer Gitterwelt: Der Agent kennt die Karte nicht und lernt durch Ausprobieren - ' +
        'ε-gierig, mit Lernrate α und Diskontfaktor γ. Gezeigt werden je Feld der beste Q-Wert und die gierigen ' +
        'Schritte, der Weg, den der Agent jetzt nähme, und rechts die Lernkurve (Return je Episode). Der Zufall ' +
        'kommt aus einer festen Saat: Jeder Stand ist auf jedem Rechner und im PDF derselbe.',
      passt: 'Q-Learning, Exploration gegen Exploitation (ε), Lernrate, Episoden, Lernkurve, Unterschied zur ' +
        'Wertiteration (dafür daneben BAUTEIL.gitterwelt mit derselben Karte).',
      passtNicht: 'exakte Werte und die Bellman-Gleichung Schritt für Schritt (dafür BAUTEIL.gitterwelt); ' +
        'Q-Werte als Zahl aus dem Material belegen - sie hängen am Zufall, belegen lässt sich nur, wohin der ' +
        'gierige Weg führt; tiefe Netze (DQN); Gitter größer als 8 × 10.',
      schritte: 'ein Klick je Eintrag in `zeigen` (Vorgabe [1, 10, 50, 200]): der Stand nach so vielen Episoden ' +
        'insgesamt. Die Engine zählt sie selbst - setze kein `schritte:`.',
      bedienung: 'mit `bedienung: true` (Vorgabe) klickt das Publikum ein Feld an und sieht seine vier Q-Werte und ' +
        'wie oft es besucht wurde; Knöpfe +1, +10, +100 Episoden; mit `regler` (Vorgabe an) Regler für α und ε - ' +
        'dann wird mit denselben Episoden neu gelernt.'
    },
    optionen: {
      required: ['karte', 'felder'],
      properties: {
        karte: DEF.gitterwelt.optionen.properties.karte,
        felder: DEF.gitterwelt.optionen.properties.felder,
        schrittkosten: DEF.gitterwelt.optionen.properties.schrittkosten,
        gamma: DEF.gitterwelt.optionen.properties.gamma,
        alpha: { type: 'number', minimum: 0, maximum: 1, 'default': 0.5, description: 'Lernrate' },
        epsilon: { type: 'number', minimum: 0, maximum: 1, 'default': 0.2,
          description: 'so oft wählt der Agent zufällig statt gierig' },
        zeigen: { type: 'array', minItems: 1, maxItems: 8, 'default': [1, 10, 50, 200],
          items: { type: 'integer', minimum: 1, maximum: QL_EPISODEN_MAX },
          description: 'Episoden insgesamt nach jedem Klick, aufsteigend' },
        saat: { type: 'integer', minimum: 1, maximum: 999999999, 'default': 1,
          description: 'Saat des Zufalls - eine andere Zahl ist ein anderer Lauf' },
        maxSchritte: { type: 'integer', minimum: 5, maximum: 500, 'default': 100,
          description: 'eine Episode bricht nach so vielen Schritten ab' },
        regler: { type: 'boolean', 'default': true, description: 'Regler für α und ε' },
        bedienung: { type: 'boolean', 'default': true },
        belege: { type: 'array', maxItems: 6,
          description: '{endetIn: "G", nachEpisoden?: 200}: der gierige Weg vom Start endet nach so vielen ' +
            'Episoden (Vorgabe: der letzte Eintrag von zeigen) in diesem Feld',
          items: { type: 'object', required: ['endetIn'], additionalProperties: false, properties: {
            endetIn: { type: 'string', pattern: '^[A-RT-Za-z]$' },
            nachEpisoden: { type: 'integer', minimum: 1, maximum: QL_EPISODEN_MAX }
          } } },
        ab: AB_SCHEMA
      }
    },
    pruefe: function (o) {
      var f = gwKartePruefen(o);
      for (var i = 1; i < o.zeigen.length; i++) {
        if (o.zeigen[i] <= o.zeigen[i - 1]) { f.push('zeigen muss aufsteigen: ' + o.zeigen.join(', ')); break; }
      }
      if (!isFinite(o.alpha) || !isFinite(o.epsilon)) f.push('alpha und epsilon müssen endliche Zahlen sein');
      if (f.length) return f;
      var M = gwModell(o);
      (o.belege || []).forEach(function (b, k) {
        var e = b.nachEpisoden || o.zeigen[o.zeigen.length - 1];
        var w = qlWeg(M, o, qlTraining(o, o.alpha, o.epsilon, e).Q);
        var ist = w.ende ? w.ende.zeichen : null;
        if (ist !== b.endetIn) {
          f.push('Beleg ' + (k + 1) + ': erwartet endet der gierige Weg nach ' + e + (e === 1 ? ' Episode' : ' Episoden') + ' in „' + b.endetIn +
                 '“, gelernt ' + (ist ? 'in „' + ist + '“' : w.kreis ? 'nirgends (er läuft im Kreis)' : 'nirgends (noch alles 0)') +
                 ' (Saat ' + o.saat + ')');
        }
      });
      return f;
    },
    stufen: function (o) { return o.zeigen.length; },
    zeichne: qlernenZeichnen,
    spielNeu: function (o) { return { wahl: null, alpha: o.alpha, eps: o.epsilon, plus: 0 }; },
    stand: qlernenStand,
    bedienen: qlernenBedienen,
    beispiel: [
      '{',
      '  titel: \'Lernen durch Ausprobieren\',',
      '  inhalt: function () {',
      '    return BAUTEIL.qlernen({',
      '      karte: [',
      '        \'S...\',',
      '        \'.#.F\',',
      '        \'...G\'',
      '      ],',
      '      felder: [',
      '        { zeichen: \'G\', belohnung: 1, name: \'Ziel\' },',
      '        { zeichen: \'F\', belohnung: -1, name: \'Falle\' }',
      '      ],',
      '      schrittkosten: -0.04,',
      '      gamma: 0.9,',
      '      alpha: 0.5,',
      '      epsilon: 0.2,',
      '      zeigen: [1, 10, 50, 200],',
      '      belege: [{ endetIn: \'G\' }]',
      '    });',
      '  },',
      '  start: BAUTEIL.start,',
      '  schritt: BAUTEIL.schritt,',
      '  notizen: \'Klick für Klick mehr Episoden: Erst irrt der Agent, dann kennt er den Weg zum Ziel. \' +',
      '    \'ε auf 0 ziehen - dann erkundet er nicht mehr und bleibt beim ersten Weg, den er fand.\'',
      '}'
    ].join('\n')
  });

  /* /bauteil:qlernen */

  /* ============================================================ backprop */
  /* bauteil:backprop */
  /* braucht: netz */

  /* Backpropagation an einem kleinen Netz (Nutzer, 29. November 2026, aus
     dem Netzlabor des RL-Vortrags): vorwaerts, Fehler, die δ Schicht fuer
     Schicht rueckwaerts, die neuen Gewichte - und auf Wunsch viele Epochen
     mit Lernkurve. Kein Zufall: Startgewichte kommen aus den Optionen oder
     sind fest. Fehler ist ½ · Σ (ŷ − y)², gemittelt ueber die Daten. */

  var BP_ABL = {
    relu: function (z) { return z > 0 ? 1 : 0; },
    sigmoid: function (z, a) { return a * (1 - a); },
    tanh: function (z, a) { return 1 - a * a; },
    linear: function () { return 1; }
  };
  var BP_EPOCHEN_MAX = 2000;

  function bpZahl(x) {
    var s = (Math.round(x * 1000) / 1000).toFixed(3);
    if (s === '-0.000') s = '0.000';
    return s.replace('.', ',').replace('-', '−');
  }

  function bpFehlerText(x) {
    if (x === 0 || Math.abs(x) >= 0.001) return bpZahl(x);
    return x.toPrecision(2).replace('.', ',');
  }

  function bpAkt(o, l) { return l === o.schichten.length - 2 ? o.ausgabeAktivierung : o.aktivierung; }

  function bpAnfang(o) {
    var W = nzGewichte(o);
    var B = o.schichten.slice(1).map(function (n, l) {
      var aus = [];
      for (var j = 0; j < n; j++) aus.push(nzBias(o, l, j));
      return aus;
    });
    return { W: W, B: B };
  }

  /** Vorwaerts mit gegebenen Gewichten: a[l], z[l] je Schicht. */
  function bpVor(o, P, x) {
    var L = o.schichten.length, a = [x.slice()], z = [null];
    for (var l = 0; l < L - 1; l++) {
      var f = NZ_AKT[bpAkt(o, l)].f, zl = [], al = [];
      for (var j = 0; j < o.schichten[l + 1]; j++) {
        var s = P.B[l][j];
        for (var i = 0; i < o.schichten[l]; i++) s += P.W[l][j][i] * a[l][i];
        zl.push(s);
        al.push(f(s));
      }
      z.push(zl);
      a.push(al);
    }
    return { a: a, z: z };
  }

  function bpFehler(aus, y) {
    var s = 0;
    aus.forEach(function (v, k) { s += (v - y[k]) * (v - y[k]); });
    return s / 2;
  }

  /** Die δ jeder Schicht (Index wie a), von der Ausgabe rueckwaerts. */
  function bpRueck(o, P, R, y) {
    var L = o.schichten.length, d = [];
    for (var l = L - 1; l >= 1; l--) {
      var abl = BP_ABL[bpAkt(o, l - 1)], dl = [];
      for (var j = 0; j < o.schichten[l]; j++) {
        var g;
        if (l === L - 1) g = R.a[l][j] - y[j];
        else {
          g = 0;
          for (var k = 0; k < o.schichten[l + 1]; k++) g += P.W[l][k][j] * d[l + 1][k];
        }
        dl.push(g * abl(R.z[l][j], R.a[l][j]));
      }
      d[l] = dl;
    }
    return d;
  }

  /** Ein Schritt des Gradientenabstiegs auf einem Paar - neue Gewichte, die alten bleiben. */
  function bpSchritt(o, P, x, y, eta) {
    var R = bpVor(o, P, x), d = bpRueck(o, P, R, y);
    var W = P.W.map(function (lage, l) {
      return lage.map(function (zeile, j) {
        return zeile.map(function (w, i) { return w - eta * d[l + 1][j] * R.a[l][i]; });
      });
    });
    var B = P.B.map(function (b, l) { return b.map(function (v, j) { return v - eta * d[l + 1][j]; }); });
    return { W: W, B: B, R: R, d: d };
  }

  function bpMittel(o, P) {
    var s = 0;
    o.daten.forEach(function (p) { s += bpFehler(bpVor(o, P, p.eingabe).a[o.schichten.length - 1], p.ziel); });
    return s / o.daten.length;
  }

  var BP_CACHE = typeof WeakMap === 'function' ? new WeakMap() : null;

  /** e Epochen, je Epoche jedes Paar einmal der Reihe nach: Gewichte und
      der Fehler vor der ersten und nach jeder Epoche. */
  function bpTraining(o, eta, e) {
    var schluessel = eta + '|' + e;
    var ablage = BP_CACHE && BP_CACHE.get(o);
    if (!ablage || Object.keys(ablage).length > 300) {
      ablage = Object.create(null);
      if (BP_CACHE) BP_CACHE.set(o, ablage);
    }
    if (ablage[schluessel]) return ablage[schluessel];
    var P = bpAnfang(o), verlauf = [bpMittel(o, P)];
    for (var ep = 0; ep < e; ep++) {
      o.daten.forEach(function (p) { P = bpSchritt(o, P, p.eingabe, p.ziel, eta); });
      verlauf.push(bpMittel(o, P));
    }
    var aus = { P: { W: P.W, B: P.B }, verlauf: verlauf };
    ablage[schluessel] = aus;
    return aus;
  }

  function backpropZeichnen(o) {
    var P = nzLagen(o), L = o.schichten.length;
    var t = ['<svg viewBox="0 0 1000 320" role="img" aria-label="' +
             esc('Backpropagation an einem Netz ' + o.schichten.join('-')) + '"' + (o.bedienung ? ' class="kein-klick"' : '') + '>'];
    for (var l = 0; l < L - 1; l++) {
      for (var j = 0; j < o.schichten[l + 1]; j++) {
        for (var i = 0; i < o.schichten[l]; i++) {
          t.push('<line x1="' + r1(P.xs[l]) + '" y1="' + r1(P.ys[l][i]) + '" x2="' + r1(P.xs[l + 1]) + '" y2="' +
                 r1(P.ys[l + 1][j]) + '" data-bt-kante="' + l + '_' + j + '_' + i + '"/>');
        }
      }
    }
    for (var k = 0; k < L; k++) {
      for (var n = 0; n < o.schichten[k]; n++) {
        var x = r1(P.xs[k]), y = r1(P.ys[k][n]);
        t.push('<g data-bt-teil="n' + k + '_' + n + '"' + (o.bedienung ? ' tabindex="0" role="button" aria-label="' +
               esc(nzName(o, k, n)) + '"' : '') + '>' +
          '<circle cx="' + x + '" cy="' + y + '" r="25" stroke-width="2.4" data-bt-punkt="1"/>' +
          '<text x="' + x + '" y="' + (y + 5) + '" text-anchor="middle" font-size="14" font-family="var(--fest)" ' +
          'data-bt-wert="1"></text>' +
          '<text x="' + x + '" y="' + (y + 43) + '" text-anchor="middle" font-size="13" font-family="var(--fest)" ' +
          'fill="' + farbe('warn') + '" data-bt-delta="1"></text>');
        if (k === 0) {
          t.push('<text x="' + (x - 36) + '" y="' + (y + 6) + '" text-anchor="end" font-size="17" font-weight="600" fill="' +
                 farbe('tinte') + '">' + esc(nzName(o, k, n)) + '</text>');
        } else if (k === L - 1) {
          t.push('<text x="' + (x + 36) + '" y="' + (y + 6) + '" font-size="17" font-weight="600" fill="' +
                 farbe('tinte') + '">' + esc(nzName(o, k, n)) + '</text>' +
                 '<text x="' + (x + 36) + '" y="' + (y + 26) + '" font-size="13" font-family="var(--fest)" fill="' +
                 farbe('leise') + '">Ziel ' + esc(bpZahl(o.daten[0].ziel[n])) + '</text>');
        }
        t.push('</g>');
      }
      if (k > 0) {
        t.push('<text x="' + r1(P.xs[k]) + '" y="314" text-anchor="middle" font-size="14" font-family="var(--fest)" ' +
               'fill="' + farbe('leise') + '">' + esc(NZ_AKT[bpAkt(o, k - 1)].name) + '</text>');
      }
    }
    t.push('</svg>');
    t.push('<div class="bt-unten"><div class="bt-zs-text" data-bt-teil="text"></div>' +
           '<svg class="bt-kurve" viewBox="0 0 260 72" aria-hidden="true" data-bt-teil="kurvenbild">' +
           '<line x1="4" y1="64" x2="256" y2="64" stroke="' + farbe('linie') + '" stroke-width="1.5"/>' +
           '<polyline fill="none" stroke="' + farbe('primaer') + '" stroke-width="2.5" data-bt-teil="kurve" points=""/></svg>' +
           '<div class="bt-urteil" data-bt-teil="ausgabe"></div></div>');
    if (o.bedienung) t.push('<div class="bt-bedienung kein-klick" data-bt-teil="bedienung"></div>');
    return t.join('');
  }

  function backpropStand(w, o, n, spiel) {
    var L = o.schichten.length, paar = o.daten[0];
    var anfang = bpAnfang(o);
    var lernen = spiel.plus > 0 || n > 2 * L;
    var epochen = lernen ? Math.min(BP_EPOCHEN_MAX, (n > 2 * L ? o.epochen : 0) + spiel.plus) : 0;
    var T = lernen ? bpTraining(o, spiel.eta, epochen) : null;
    var P = lernen ? T.P : anfang;
    var R = bpVor(o, P, paar.eingabe);
    var fertig = lernen ? L - 1 : Math.min(n, L - 1);
    var fehlerDa = lernen || n >= L;
    var deltaAb = lernen ? L : n > L ? 2 * L - n : L;       // δ bekannt fuer Schichten >= deltaAb
    var neuDa = !lernen && n >= 2 * L;
    var d = bpRueck(o, P, R, paar.ziel);
    var S = neuDa ? bpSchritt(o, P, paar.eingabe, paar.ziel, spiel.eta) : null;
    var zeigeW = S ? S.W : P.W;
    var gross = 0;
    zeigeW.forEach(function (lage) { lage.forEach(function (z) { z.forEach(function (x) { gross = Math.max(gross, Math.abs(x)); }); }); });
    var wahl = spiel.wahl;

    for (var l = 0; l < L - 1; l++) {
      for (var j = 0; j < o.schichten[l + 1]; j++) {
        for (var i = 0; i < o.schichten[l]; i++) {
          var kante = w.querySelector('[data-bt-kante="' + l + '_' + j + '_' + i + '"]');
          if (!kante) continue;
          var gw = zeigeW[l][j][i];
          var zuWahl = wahl && wahl[0] === l + 1 && wahl[1] === j;
          var jetzt = !lernen && (n === l + 1 && n < L || n > L && n < 2 * L && l === deltaAb || neuDa);
          kante.setAttribute('stroke', farbe(gw >= 0 ? 'gut' : 'schlecht'));
          kante.setAttribute('stroke-width', String(r1(1 + 4 * (gross ? Math.abs(gw) / gross : 0))));
          kante.setAttribute('stroke-opacity', zuWahl || jetzt ? '0.95' : l + 1 <= fertig ? '0.45' : '0.18');
        }
      }
    }
    for (var k = 0; k < L; k++) {
      for (var m = 0; m < o.schichten[k]; m++) {
        var g = teil(w, 'n' + k + '_' + m);
        if (!g) continue;
        var da = k <= fertig;
        var gewaehlt = wahl && wahl[0] === k && wahl[1] === m;
        var p = g.querySelector('[data-bt-punkt]');
        var rueckJetzt = !lernen && n > L && n < 2 * L && k === deltaAb;
        p.setAttribute('fill', !lernen && k > 0 && (k === n || rueckJetzt) ? farbe('primaerWeich') : farbe('karte'));
        p.setAttribute('stroke', gewaehlt ? farbe('primaer') : da ? farbe('tinte') : farbe('linie'));
        p.setAttribute('stroke-width', gewaehlt ? '4' : '2.4');
        var wt = g.querySelector('[data-bt-wert]');
        wt.textContent = da ? bpZahl(R.a[k][m]) : '';
        wt.setAttribute('fill', farbe('tinte'));
        var dt = g.querySelector('[data-bt-delta]');
        dt.textContent = k > 0 && k >= deltaAb && !lernen ? 'δ ' + bpZahl(d[k][m]) : '';
      }
    }

    var fehler = bpFehler(R.a[L - 1], paar.ziel);
    var bild = teil(w, 'kurvenbild');
    if (lernen) {
      var K = kurvePunkte(T.verlauf, 6, 6, 248, 54);
      teil(w, 'kurve').setAttribute('points', K.punkte);
      bild.style.display = '';
    } else {
      teil(w, 'kurve').setAttribute('points', '');
      bild.style.display = 'none';
    }
    teil(w, 'ausgabe').textContent = lernen ? 'Fehler ' + bpFehlerText(T.verlauf[epochen]) :
      fehlerDa ? 'Fehler ' + bpFehlerText(fehler) : '';

    var text = teil(w, 'text');
    var eta = bpZahl(spiel.eta).replace(/0+$/, '').replace(/,$/, '');
    if (wahl && wahl[0] > 0 && wahl[0] <= fertig) {
      var wl = wahl[0], wj = wahl[1], fn = NZ_AKT[bpAkt(o, wl - 1)].name;
      var name = '<b>' + esc(nzName(o, wl, wj)) + '</b>';
      if (neuDa) {
        text.innerHTML = name + ': neue Gewichte w ← w − η · δ · a<br>' + P.W[wl - 1][wj].map(function (alt, i) {
          return bpZahl(alt) + ' − ' + eta + ' · ' + bpZahl(d[wl][wj]) + ' · ' + bpZahl(R.a[wl - 1][i]) + ' = <b>' +
            bpZahl(S.W[wl - 1][wj][i]) + '</b>';
        }).join('; ');
      } else if (wl >= deltaAb && !lernen) {
        var abl = BP_ABL[bpAkt(o, wl - 1)](R.z[wl][wj], R.a[wl][wj]);
        var formel, zahlen;
        if (wl === L - 1) {
          formel = '(ŷ − y)';
          zahlen = '(' + bpZahl(R.a[wl][wj]) + ' − ' + bpZahl(paar.ziel[wj]) + ')';
        } else {
          var teile = [];
          for (var q = 0; q < o.schichten[wl + 1]; q++) teile.push(bpZahl(P.W[wl][q][wj]) + ' · ' + bpZahl(d[wl + 1][q]));
          formel = '(Σ w · δ dahinter)';
          zahlen = '(' + teile.join(' + ') + ')';
        }
        text.innerHTML = name + ': δ = ' + formel + ' · ' + esc(fn) + '′(z)<br>= ' + zahlen + ' · ' + bpZahl(abl) +
          ' = <b>' + bpZahl(d[wl][wj]) + '</b>';
      } else {
        var summe = P.W[wl - 1][wj].map(function (x, i) { return bpZahl(x) + ' · ' + bpZahl(R.a[wl - 1][i]); }).join(' + ');
        text.innerHTML = name + ': z = ' + summe + ' + ' + bpZahl(P.B[wl - 1][wj]) + ' = ' + bpZahl(R.z[wl][wj]) +
          '<br>' + esc(fn) + '(' + bpZahl(R.z[wl][wj]) + ') = <b>' + bpZahl(R.a[wl][wj]) + '</b>';
      }
    } else if (wahl && wahl[0] === 0) {
      text.innerHTML = '<b>' + esc(nzName(o, 0, wahl[1])) + '</b> = ' + bpZahl(paar.eingabe[wahl[1]]) + ' - eine Eingabe.';
    } else if (lernen) {
      text.innerHTML = 'Nach ' + epochen + (epochen === 1 ? ' Epoche' : ' Epochen') + ' (η = ' + eta + ', ' +
        o.daten.length + (o.daten.length === 1 ? ' Paar' : ' Paare') + ' je Epoche): Fehler ' +
        bpFehlerText(T.verlauf[0]) + ' → <b>' + bpFehlerText(T.verlauf[epochen]) + '</b>.';
    } else if (neuDa) {
      var nachher = bpFehler(bpVor(o, S, paar.eingabe).a[L - 1], paar.ziel);
      text.innerHTML = 'Jedes Gewicht: w ← w − η · δ · a (η = ' + eta + '). Mit den neuen Gewichten: Fehler ' +
        bpFehlerText(fehler) + ' → <b>' + bpFehlerText(nachher) + '</b>. Ein Neuron anklicken: seine neuen Gewichte.';
    } else if (n > L) {
      text.innerHTML = deltaAb === L - 1
        ? 'Rückwärts, Ausgabe: δ = (ŷ − y) · f′(z) - wie stark der Fehler an diesem Neuron hängt.'
        : 'Rückwärts, Schicht ' + deltaAb + ': δ = f′(z) · Σ Gewicht · δ der Schicht dahinter.';
    } else if (n === L) {
      text.innerHTML = 'Fehler: ½ · ' + R.a[L - 1].map(function (v, q) {
        return '(' + bpZahl(v) + ' − ' + bpZahl(paar.ziel[q]) + ')²';
      }).join(' + ') + ' = <b>' + bpFehlerText(fehler) + '</b>';
    } else if (n === 0) {
      text.innerHTML = 'Eingaben ' + paar.eingabe.map(function (x, i) { return esc(nzName(o, 0, i)) + ' = ' + bpZahl(x); }).join(', ') +
        ', Ziel ' + paar.ziel.map(bpZahl).join(', ') + '. Erst vorwärts, dann der Fehler rückwärts.';
    } else {
      text.innerHTML = (n === L - 1 ? 'Ausgabe' : 'Schicht ' + n) + ' vorwärts: z = Σ Gewicht · Eingang + Bias, dann ' +
        esc(NZ_AKT[bpAkt(o, n - 1)].name) + '.';
    }
  }

  function backpropBedienen(w, o, spiel, neu) {
    var box = teil(w, 'bedienung');
    if (!box) return null;
    var weg = [];
    var hoeren = function (el, art, f) {
      el.addEventListener(art, f);
      weg.push(function () { el.removeEventListener(art, f); });
    };
    o.schichten.forEach(function (n, k) {
      for (var m = 0; m < n; m++) {
        (function (k, m) {
          var g = teil(w, 'n' + k + '_' + m);
          if (!g) return;
          var waehlen = function (ev) {
            if (ev.type === 'keydown' && ev.key !== 'Enter' && ev.key !== ' ') return;
            ev.stopPropagation();
            ev.preventDefault();
            spiel.wahl = spiel.wahl && spiel.wahl[0] === k && spiel.wahl[1] === m ? null : [k, m];
            neu();
          };
          hoeren(g, 'click', waehlen);
          hoeren(g, 'keydown', waehlen);
        })(k, m);
      }
    });
    box.innerHTML = '';
    if (o.regler) {
      var l = document.createElement('label');
      var nm = document.createElement('span');
      nm.className = 'bt-bandtext';
      nm.textContent = 'η';
      var rg = document.createElement('input');
      rg.type = 'range';
      rg.min = '0.05';
      rg.max = '2';
      rg.step = '0.05';
      rg.value = String(spiel.eta);
      rg.style.width = '170px';
      rg.setAttribute('data-bt-teil', 'regler');
      rg.setAttribute('aria-label', 'Lernrate η');
      l.appendChild(nm);
      l.appendChild(rg);
      box.appendChild(l);
      hoeren(rg, 'input', function () {
        spiel.eta = Number(rg.value);
        neu();
      });
    }
    [1, 10, 100].forEach(function (k) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = '+' + k;
      b.title = k === 1 ? 'eine Epoche lernen' : k + ' Epochen lernen';
      b.setAttribute('data-bt-teil', 'plus' + k);
      hoeren(b, 'click', function (ev) {
        ev.stopPropagation();
        spiel.plus = Math.min(BP_EPOCHEN_MAX, spiel.plus + k);
        neu();
      });
      box.appendChild(b);
    });
    var z = document.createElement('button');
    z.type = 'button';
    z.textContent = '↺';
    z.title = 'zurück zum Stand der Folie';
    hoeren(z, 'click', function (ev) {
      ev.stopPropagation();
      spiel.eta = o.lernrate;
      spiel.plus = 0;
      spiel.wahl = null;
      var rr = teil(w, 'regler');
      if (rr) rr.value = String(o.lernrate);
      neu();
    });
    box.appendChild(z);
    return function () { weg.forEach(function (f) { f(); }); box.innerHTML = ''; };
  }

  var BP_ZAHL = { type: 'number', minimum: -100, maximum: 100 };

  definiere('backprop', {
    fassung: 1,
    beschreibung: {
      zweck: 'Backpropagation an einem kleinen Netz (bis 4 Schichten, je bis 4 Neuronen): erst vorwärts, dann der ' +
        'Fehler, dann die δ Schicht für Schicht rückwärts, dann die neuen Gewichte - jede Zahl rechnet das Bauteil. ' +
        'Auf Wunsch danach viele Epochen mit Lernkurve. Fehler ist ½ · Σ (ŷ − y)², über die Paare gemittelt.',
      passt: 'Kettenregel im Netz, δ-Regel, Gradientenabstieg, Lernrate (zu groß, zu klein), Epochen, Lernkurve, ' +
        'Sigmoid gegen ReLU beim Lernen, ein Trainingsschritt zum Nachrechnen.',
      passtNicht: 'nur die Vorwärtsrechnung (dafür BAUTEIL.netz); große Netze, Faltungsnetze, Optimierer wie Adam, ' +
        'Mini-Batches mit Zufall; Gewichte, die im Material nicht stehen - ohne `gewichte` nimmt das Bauteil ' +
        'feste Beispielwerte, das sagt dann der Sprechzettel.',
      schritte: 'für das erste Paar aus `daten`: ein Klick je Schicht vorwärts, einer für den Fehler, einer je ' +
        'Schicht rückwärts (δ), einer für die neuen Gewichte; mit `epochen` ein letzter Schritt mit dem Stand nach ' +
        'so vielen Epochen. Die Engine zählt sie selbst - setze kein `schritte:`.',
      bedienung: 'mit `bedienung: true` (Vorgabe) klickt das Publikum ein Neuron an und sieht seine Rechnung - ' +
        'vorwärts z und a, rückwärts δ, beim Aktualisieren die neuen Gewichte; Knöpfe +1, +10, +100 Epochen mit ' +
        'Lernkurve; mit `regler` (Vorgabe an) ein Regler für die Lernrate η.'
    },
    optionen: {
      required: ['schichten', 'daten'],
      properties: {
        schichten: { type: 'array', minItems: 2, maxItems: 4, items: { type: 'integer', minimum: 1, maximum: 4 },
          description: 'Neuronen je Schicht, von der Eingabe bis zur Ausgabe, z. B. [2, 2, 1]' },
        daten: { type: 'array', minItems: 1, maxItems: 4,
          description: 'Trainingspaare; durchgerechnet wird das erste, gelernt mit allen der Reihe nach',
          items: { type: 'object', required: ['eingabe', 'ziel'], additionalProperties: false, properties: {
            eingabe: { type: 'array', minItems: 1, maxItems: 4, items: BP_ZAHL },
            ziel: { type: 'array', minItems: 1, maxItems: 4, items: BP_ZAHL }
          } } },
        gewichte: { type: 'array', maxItems: 3,
          description: 'Startgewichte gewichte[k][j][i]: von Neuron i der Schicht k zu Neuron j der Schicht k+1',
          items: { type: 'array', maxItems: 4, items: { type: 'array', maxItems: 4, items: BP_ZAHL } } },
        bias: { type: 'array', maxItems: 3, description: 'bias[k][j]: für Neuron j der Schicht k+1 (Vorgabe 0)',
          items: { type: 'array', maxItems: 4, items: BP_ZAHL } },
        aktivierung: { type: 'string', enum: NZ_AKT_NAMEN, 'default': 'sigmoid', description: 'der verdeckten Schichten' },
        ausgabeAktivierung: { type: 'string', enum: NZ_AKT_NAMEN, 'default': 'sigmoid' },
        lernrate: { type: 'number', minimum: 0.001, maximum: 10, 'default': 0.5, description: 'η' },
        epochen: { type: 'integer', minimum: 0, maximum: BP_EPOCHEN_MAX, 'default': 0,
          description: 'größer 0: ein letzter Schritt zeigt den Stand nach so vielen Epochen' },
        eingabeNamen: { type: 'array', maxItems: 4, items: NZ_NAME },
        ausgabeNamen: { type: 'array', maxItems: 4, items: NZ_NAME },
        regler: { type: 'boolean', 'default': true },
        bedienung: { type: 'boolean', 'default': true },
        belege: { type: 'array', maxItems: 6,
          description: 'Zahlen aus dem Material, auf drei Stellen: {fehler, epoche?} der mittlere Fehler nach so ' +
            'vielen Epochen (Vorgabe 0: vor dem Lernen); {gewicht: [k, j, i], wert} ein Gewicht nach dem ersten ' +
            'Schritt (erstes Paar, Indizes wie in gewichte)',
          items: { type: 'object', additionalProperties: false, properties: {
            fehler: { type: 'number' },
            epoche: { type: 'integer', minimum: 0, maximum: BP_EPOCHEN_MAX },
            gewicht: { type: 'array', minItems: 3, maxItems: 3, items: { type: 'integer', minimum: 0, maximum: 3 } },
            wert: { type: 'number' }
          } } },
        ab: AB_SCHEMA
      }
    },
    pruefe: function (o) {
      var f = [], S = o.schichten, L = S.length;
      o.daten.forEach(function (p, k) {
        if (p.eingabe.length !== S[0]) f.push('daten[' + k + '].eingabe hat ' + p.eingabe.length + ' Zahlen, die erste Schicht ' + S[0] + ' Neuronen');
        if (p.ziel.length !== S[L - 1]) f.push('daten[' + k + '].ziel hat ' + p.ziel.length + ' Zahlen, die Ausgabe ' + S[L - 1] + ' Neuronen');
      });
      // Dieselben Formprüfungen wie netz
      var wie = DEF.netz.pruefe({ schichten: S, eingabe: o.daten[0].eingabe.concat([0, 0, 0, 0]).slice(0, S[0]),
        gewichte: o.gewichte, bias: o.bias, aktivierung: o.aktivierung, ausgabeAktivierung: o.ausgabeAktivierung,
        eingabeNamen: o.eingabeNamen, ausgabeNamen: o.ausgabeNamen, bereich: [-1, 1] });
      wie.forEach(function (x) { if (x.indexOf('eingabe hat') !== 0) f.push(x); });
      if (f.length) return f;
      var anfang = bpTraining(o, o.lernrate, 0).verlauf[0];
      if (!isFinite(anfang)) return ['der Fehler ist keine endliche Zahl'];
      (o.belege || []).forEach(function (b, i) {
        var wo = 'Beleg ' + (i + 1);
        if (b.fehler !== undefined) {
          var e = b.epoche || 0;
          var ist = bpTraining(o, o.lernrate, e).verlauf[e];
          if (Math.abs(ist - b.fehler) > 0.0005 + 1e-9) {
            f.push(wo + ': Fehler nach ' + e + ' Epochen - erwartet ' + bpZahl(b.fehler) + ', gerechnet ' + bpFehlerText(ist));
          }
          return;
        }
        if (!b.gewicht || b.wert === undefined) { f.push(wo + ': braucht fehler - oder gewicht und wert'); return; }
        var k = b.gewicht[0], j = b.gewicht[1], q = b.gewicht[2];
        if (k > L - 2 || j >= S[k + 1] || q >= S[k]) { f.push(wo + ': das Gewicht [' + b.gewicht.join(', ') + '] gibt es nicht'); return; }
        var neu = bpSchritt(o, bpAnfang(o), o.daten[0].eingabe, o.daten[0].ziel, o.lernrate).W[k][j][q];
        if (Math.abs(neu - b.wert) > 0.0005 + 1e-9) {
          f.push(wo + ': Gewicht [' + b.gewicht.join(', ') + '] nach dem ersten Schritt - erwartet ' + bpZahl(b.wert) +
                 ', gerechnet ' + bpZahl(neu));
        }
      });
      return f;
    },
    stufen: function (o) { return 2 * o.schichten.length + (o.epochen > 0 ? 1 : 0); },
    zeichne: backpropZeichnen,
    spielNeu: function (o) { return { wahl: null, eta: o.lernrate, plus: 0 }; },
    stand: backpropStand,
    bedienen: backpropBedienen,
    beispiel: [
      '{',
      '  titel: \'Der Fehler läuft rückwärts\',',
      '  inhalt: function () {',
      '    return BAUTEIL.backprop({',
      '      schichten: [2, 2, 2],',
      '      daten: [{ eingabe: [0.05, 0.1], ziel: [0.01, 0.99] }],',
      '      gewichte: [',
      '        [[0.15, 0.2], [0.25, 0.3]],',
      '        [[0.4, 0.45], [0.5, 0.55]]',
      '      ],',
      '      bias: [[0.35, 0.35], [0.6, 0.6]],',
      '      lernrate: 0.5,',
      '      epochen: 1000,',
      '      belege: [{ fehler: 0.298 }, { gewicht: [1, 0, 0], wert: 0.359 }]',
      '    });',
      '  },',
      '  start: BAUTEIL.start,',
      '  schritt: BAUTEIL.schritt,',
      '  notizen: \'Erst vorwärts, dann der Fehler, dann rückwärts die δ - zuerst an der Ausgabe, dann eine \' +',
      '    \'Schicht davor. Danach die neuen Gewichte; am Ende 1000 Epochen. Lernrate hochziehen und vergleichen.\'',
      '}'
    ].join('\n')
  });

  /* /bauteil:backprop */

  /* ============================================================= bitfeld */
  /* bauteil:bitfeld */

  /* Ein Befehlswort oder Register als Bitfeld (Fahrplan 7d; Nutzer,
     29. November 2026, aus dem Befehls-Baukasten des ISA-Vortrags). Das
     Muster steht so im Handbuch: 0 und 1 fest, Buchstaben fuer Felder. Jeder
     Buchstabe sammelt seine Stellen von links nach rechts, die erste ist das
     hoechstwertige Bit - diese eine Regel reicht fuer alle Befehle. Kein
     Befehlssatz in kern/: Muster und Felder kommen aus dem Material, und
     belege rechnet Maschinenworte aus dem Assembler nach (Regel 5). */

  var BF_FARBEN = ['primaer', 'gut', 'warn', 'schlecht', 'leise', 'primaer'];

  function bfBits(o) { return o.muster.replace(/ /g, '').split(''); }

  function bfStellen(o) {
    var st = Object.create(null);
    bfBits(o).forEach(function (c, i) {
      if (c === '0' || c === '1') return;
      (st[c] = st[c] || []).push(i);
    });
    return st;
  }

  function bfFeld(o, c) {
    for (var i = 0; i < o.felder.length; i++) if (o.felder[i].zeichen === c) return o.felder[i];
    return null;
  }

  function bfBereich(f, n) {
    var v = f.versatz || 0;
    if (f.zweier) return [-Math.pow(2, n - 1) + v, Math.pow(2, n - 1) - 1 + v];
    return [v, Math.pow(2, n) - 1 + v];
  }

  function bfGrenzen(o, f) {
    var n = bfStellen(o)[f.zeichen].length, b = bfBereich(f, n);
    return [f.von !== undefined ? f.von : b[0], f.bis !== undefined ? f.bis : b[1]];
  }

  /** Das Wort als Liste aus '0'/'1' zu den Werten (je Buchstabe). */
  function bfKodiere(o, werte) {
    var bits = bfBits(o), st = bfStellen(o);
    Object.keys(st).forEach(function (c) {
      var liste = st[c], n = liste.length, f = bfFeld(o, c);
      var roh = (werte[c] - (f.versatz || 0));
      var w = n >= 32 ? roh >>> 0 : ((roh % Math.pow(2, n)) + Math.pow(2, n)) % Math.pow(2, n);
      liste.forEach(function (i, k) { bits[i] = Math.floor(w / Math.pow(2, n - 1 - k)) % 2 ? '1' : '0'; });
    });
    return bits;
  }

  function bfHex(bits) {
    var t = '';
    var b = bits.slice();
    while (b.length % 4) b.unshift('0');
    for (var i = 0; i < b.length; i += 4) t += parseInt(b.slice(i, i + 4).join(''), 2).toString(16).toUpperCase();
    return t;
  }

  function bfGruppen(bits) {
    var t = [];
    for (var i = 0; i < bits.length; i++) {
      if (i && (bits.length - i) % 4 === 0) t.push(' ');
      t.push(bits[i]);
    }
    return t.join('');
  }

  function bfWertText(f, w) {
    return f.hex ? '0x' + (w < 0 ? '−' + (-w).toString(16).toUpperCase() : w.toString(16).toUpperCase()) : zahlText(w);
  }

  function bfAsm(o, werte) {
    if (!o.asm) return '';
    return o.asm.replace(/\{([A-Za-z])(:hex)?\}/g, function (m, c, h) {
      if (!(c in werte)) return m;
      var w = werte[c];
      if (h) { var s = Math.abs(w).toString(16).toUpperCase(); return (w < 0 ? '−' : '') + '0x' + (s.length < 2 ? '0' + s : s); }
      return String(w);
    });
  }

  function bfMasse(o) {
    var N = bfBits(o).length;
    var z = Math.min(56, Math.floor(920 / N));
    return { N: N, z: z, x0: Math.round((1000 - z * N) / 2) };
  }

  function bitfeldZeichnen(o) {
    var m = bfMasse(o), bits = bfBits(o), st = bfStellen(o);
    var t = ['<svg viewBox="0 0 1000 200" role="img" aria-label="' + esc('Bitfeld ' + (o.befehl || o.muster)) + '"' +
             (o.bedienung ? ' class="kein-klick"' : '') + '>'];
    if (o.befehl) {
      t.push('<text x="500" y="22" text-anchor="middle" font-size="20" font-weight="700" font-family="var(--fest)" fill="' +
             farbe('tinte') + '">' + esc(o.befehl) + '</text>');
    }
    for (var i = 0; i < m.N; i++) {
      var x = m.x0 + i * m.z;
      t.push('<text x="' + (x + m.z / 2) + '" y="48" text-anchor="middle" font-size="12" font-family="var(--fest)" fill="' +
             farbe('leise') + '">' + (m.N - 1 - i) + '</text>');
      t.push('<g data-bt-teil="b' + i + '"' + (o.bedienung && bits[i] !== '0' && bits[i] !== '1' ? ' tabindex="0" role="button" aria-label="' +
             esc('Bit ' + (m.N - 1 - i)) + '"' : '') + '><rect x="' + (x + 1) + '" y="56" width="' + (m.z - 2) +
             '" height="50" rx="5" stroke-width="1.5" data-bt-kasten="1"/>' +
             '<text x="' + (x + m.z / 2) + '" y="89" text-anchor="middle" font-size="' + Math.min(22, Math.round(m.z * 0.6)) +
             '" font-family="var(--fest)" data-bt-wert="1"></text></g>');
      if (i && (m.N - i) % 4 === 0) {
        t.push('<line x1="' + x + '" y1="52" x2="' + x + '" y2="110" stroke="' + farbe('leise') + '" stroke-width="1.5" stroke-dasharray="3 3"/>');
      }
    }
    // Klammern unter den Feldern, je zusammenhaengendem Stueck
    o.felder.forEach(function (f, k) {
      var liste = st[f.zeichen] || [];
      var stuecke = [], an = null;
      liste.forEach(function (p) {
        if (an && p === an[1] + 1) an[1] = p; else { an = [p, p]; stuecke.push(an); }
      });
      stuecke.forEach(function (s, si) {
        var x1 = m.x0 + s[0] * m.z + 4, x2 = m.x0 + (s[1] + 1) * m.z - 4;
        t.push('<g data-bt-teil="klammer' + k + '_' + si + '"><path d="M ' + x1 + ' 116 V 124 H ' + x2 + ' V 116" fill="none" stroke="' +
               farbe(BF_FARBEN[k]) + '" stroke-width="2"/>' +
               '<text x="' + ((x1 + x2) / 2) + '" y="142" text-anchor="middle" font-size="15" font-weight="700" fill="' +
               farbe(BF_FARBEN[k]) + '">' + esc(f.name) + '</text></g>');
      });
    });
    t.push('<text x="500" y="182" text-anchor="middle" font-size="18" font-family="var(--fest)" fill="' + farbe('tinte') +
           '" data-bt-teil="wort"></text>');
    t.push('</svg>');
    t.push('<div class="bt-unten"><div class="bt-zs-text" data-bt-teil="text"></div>' +
           '<div class="bt-urteil" data-bt-teil="asm"></div></div>');
    if (o.bedienung) t.push('<div class="bt-bedienung kein-klick" data-bt-teil="bedienung"></div>');
    return t.join('');
  }

  function bfWerte(o, spiel) {
    var w = {};
    o.felder.forEach(function (f) { w[f.zeichen] = spiel.geaendert ? spiel.werte[f.zeichen] : f.wert; });
    return w;
  }

  function bitfeldStand(w, o, n, spiel) {
    var bits = bfBits(o), werte = bfWerte(o, spiel), wort = bfKodiere(o, werte);
    var alle = spiel.geaendert || o.aufbau === 'ganz' && n > 0 || n > o.felder.length;
    var offen = Object.create(null);
    o.felder.forEach(function (f, k) { if (alle || k < n) offen[f.zeichen] = k; });
    var wahl = spiel.wahl;
    for (var i = 0; i < bits.length; i++) {
      var g = teil(w, 'b' + i);
      var c = bits[i], fest = c === '0' || c === '1';
      var k = fest ? -1 : o.felder.indexOf(bfFeld(o, c));
      var rect = g.querySelector('[data-bt-kasten]'), tx = g.querySelector('[data-bt-wert]');
      var sichtbar = fest || c in offen;
      var markiert = wahl !== null && !fest && bits[wahl] === c;
      rect.setAttribute('fill', fest ? farbe('karte') : sichtbar ? weichVon(BF_FARBEN[k]) : farbe('karte'));
      rect.setAttribute('stroke', markiert ? farbe('tinte') : fest ? farbe('linie') : farbe(BF_FARBEN[k]));
      rect.setAttribute('stroke-width', markiert ? '3.5' : '1.5');
      tx.textContent = sichtbar ? wort[i] : c;
      tx.setAttribute('fill', fest ? farbe('leise') : sichtbar ? farbe('tinte') : farbe(BF_FARBEN[k]));
    }
    var fertig = alle;
    teil(w, 'wort').textContent = fertig ? '0x' + bfHex(wort) + '   ·   ' + bfGruppen(wort) : '';
    teil(w, 'asm').textContent = fertig ? bfAsm(o, werte) : '';
    var text = teil(w, 'text');
    var zeigeFeld = function (f) {
      var liste = bfStellen(o)[f.zeichen];
      var roh = liste.map(function (p) { return wort[p]; }).join('');
      return '<b>' + esc(f.name) + '</b> = ' + esc(bfWertText(f, werte[f.zeichen])) +
        (f.versatz ? ' (im Befehl steht ' + esc(zahlText(werte[f.zeichen] - f.versatz)) + ')' : '') +
        ' → ' + liste.length + ' Bit: ' + roh + (f.text ? '<br>' + esc(f.text) : '');
    };
    if (wahl !== null && !(bits[wahl] === '0' || bits[wahl] === '1')) {
      text.innerHTML = 'Bit ' + (bits.length - 1 - wahl) + ' gehört zu ' + zeigeFeld(bfFeld(o, bits[wahl]));
    } else if (fertig) {
      text.innerHTML = 'Das ganze Wort: ' + bits.length + ' Bit, 0x' + bfHex(wort) + '. ' +
        o.felder.map(function (f) { return esc(f.name) + ' = ' + esc(bfWertText(f, werte[f.zeichen])); }).join(', ') + '.';
    } else if (n > 0) {
      text.innerHTML = zeigeFeld(o.felder[n - 1]);
    } else {
      var fest = bits.filter(function (c) { return c === '0' || c === '1'; }).length;
      text.innerHTML = fest + ' Bit stehen fest - sie sagen, welcher Befehl es ist. In den ' + (bits.length - fest) +
        ' übrigen stecken die Operanden.';
    }
  }


  function bitfeldBedienen(w, o, spiel, neu) {
    var box = teil(w, 'bedienung');
    if (!box) return null;
    var weg = [];
    var hoeren = function (el, art, f) {
      el.addEventListener(art, f);
      weg.push(function () { el.removeEventListener(art, f); });
    };
    bfBits(o).forEach(function (c, i) {
      if (c === '0' || c === '1') return;
      var g = teil(w, 'b' + i);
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
    if (o.regler) {
      o.felder.forEach(function (f) {
        var gr = bfGrenzen(o, f);
        var l = document.createElement('label');
        var nm = document.createElement('span');
        nm.className = 'bt-bandtext';
        nm.textContent = f.name;
        var rg = document.createElement('input');
        rg.type = 'range';
        rg.min = String(gr[0]);
        rg.max = String(gr[1]);
        rg.step = '1';
        rg.value = String(spiel.werte[f.zeichen]);
        rg.style.width = o.felder.length > 2 ? '120px' : '200px';
        rg.setAttribute('data-bt-teil', 'regler-' + f.zeichen);
        rg.setAttribute('aria-label', f.name);
        l.appendChild(nm);
        l.appendChild(rg);
        box.appendChild(l);
        hoeren(rg, 'input', function () {
          spiel.werte[f.zeichen] = Number(rg.value);
          spiel.geaendert = true;
          neu();
        });
      });
    }
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = '↺';
    b.title = 'zurück zum Stand der Folie';
    hoeren(b, 'click', function (ev) {
      ev.stopPropagation();
      o.felder.forEach(function (f) {
        spiel.werte[f.zeichen] = f.wert;
        var r = teil(w, 'regler-' + f.zeichen);
        if (r) r.value = String(f.wert);
      });
      spiel.geaendert = false;
      spiel.wahl = null;
      neu();
    });
    box.appendChild(b);
    return function () { weg.forEach(function (f) { f(); }); box.innerHTML = ''; };
  }

  definiere('bitfeld', {
    fassung: 1,
    beschreibung: {
      zweck: 'Ein Befehlswort oder Register als Reihe von Bits: feste Bits (0/1) und Felder (Buchstaben im Muster, ' +
        'so wie im Handbuch: „0000 11rd dddd rrrr“). Klick für Klick füllen sich die Felder mit den Bits ihrer ' +
        'Werte, am Ende steht das ganze Wort als Hex und Binär. Das Bauteil kodiert selbst; belege prüft ' +
        'Maschinenworte aus dem Assembler oder Datenblatt nach.',
      passt: 'Befehlskodierung (Opcode, Operanden, Register, Konstante), Felder eines Steuerregisters, ' +
        'Zweierkomplement eines Sprungs, warum ein Befehl nur R16-R31 kann (versatz), Hex und Binär.',
      passtNicht: 'Muster und Werte, die nicht im Material stehen - erfinde keine Kodierung, nimm sie aus dem ' +
        'Handbuch und belege das Wort; Wörter über 32 Bit; Rechnen mit Registerinhalten (das ist kein Bitfeld).',
      schritte: 'n Felder, je ein Klick in der Reihenfolge von `felder`, dann ein Klick für das ganze Wort ' +
        '(`aufbau: "ganz"`: nur dieser eine). Die Engine zählt sie selbst - setze kein `schritte:`.',
      bedienung: 'mit `bedienung: true` (Vorgabe) klickt das Publikum ein Bit an und sieht, zu welchem Feld es ' +
        'gehört; mit `regler` (Vorgabe an) je Feld ein Regler - die Bits ändern sich sofort.'
    },
    optionen: {
      required: ['muster', 'felder'],
      properties: {
        muster: { type: 'string', minLength: 4, maxLength: 40, pattern: '^[01A-Za-z ]+$',
          description: '0 und 1 fest, je Feld ein Buchstabe, Leerzeichen nur zum Lesen - wie im Handbuch, höchstwertiges Bit links' },
        felder: { type: 'array', minItems: 1, maxItems: 6,
          items: { type: 'object', required: ['zeichen', 'name', 'wert'], additionalProperties: false, properties: {
            zeichen: { type: 'string', pattern: '^[A-Za-z]$', description: 'der Buchstabe im Muster' },
            name: { type: 'string', minLength: 1, maxLength: 12, description: 'z. B. "Rd" oder "K"' },
            text: { type: 'string', maxLength: 90, description: 'was das Feld bedeutet' },
            wert: { type: 'integer', description: 'der Wert auf der Folie' },
            versatz: { type: 'integer', minimum: -1000, maximum: 1000, 'default': 0,
              description: 'im Muster steht wert − versatz (LDI: Rd − 16)' },
            zweier: { type: 'boolean', 'default': false, description: 'Zweierkomplement (relative Sprünge)' },
            hex: { type: 'boolean', 'default': false, description: 'Wert hexadezimal zeigen' },
            von: { type: 'integer', description: 'kleinster Wert des Reglers (Vorgabe: was die Bits fassen)' },
            bis: { type: 'integer', description: 'größter Wert des Reglers' }
          } } },
        befehl: { type: 'string', maxLength: 40, description: 'Überschrift, z. B. "ADD Rd, Rr"' },
        asm: { type: 'string', maxLength: 48,
          description: 'die Zeile mit eingesetzten Werten: {d} dezimal, {K:hex} hexadezimal, z. B. "ADD R{d}, R{r}"' },
        aufbau: { type: 'string', enum: ['felder', 'ganz'], 'default': 'felder' },
        regler: { type: 'boolean', 'default': true },
        bedienung: { type: 'boolean', 'default': true },
        belege: { type: 'array', maxItems: 8,
          description: 'Maschinenworte aus dem Material: {werte: {d: 17, r: 18}, hex: "0F12"} - fehlende Felder nehmen wert',
          items: { type: 'object', required: ['hex'], additionalProperties: false, properties: {
            werte: { type: 'object' },
            hex: { type: 'string', pattern: '^(0x)?[0-9A-Fa-f]{1,8}$' }
          } } },
        ab: AB_SCHEMA
      }
    },
    pruefe: function (o) {
      var f = [], bits = bfBits(o), st = bfStellen(o);
      if (bits.length < 4 || bits.length > 32) f.push('das Muster hat ' + bits.length + ' Bits, erlaubt sind 4 bis 32');
      var def = Object.create(null);
      o.felder.forEach(function (x) {
        if (x.zeichen === '0' || x.zeichen === '1') return;
        if (def[x.zeichen]) f.push('Feld „' + x.zeichen + '“ steht doppelt in felder');
        def[x.zeichen] = true;
        if (!st[x.zeichen]) f.push('Feld „' + x.zeichen + '“ kommt im Muster nicht vor');
      });
      Object.keys(st).forEach(function (c) { if (!def[c]) f.push('„' + c + '“ steht im Muster, aber nicht in felder'); });
      if (f.length) return f;
      o.felder.forEach(function (x) {
        var n = st[x.zeichen].length, b = bfBereich(x, n), g = bfGrenzen(o, x);
        if (x.wert < b[0] || x.wert > b[1]) {
          f.push(x.name + ' = ' + x.wert + ' passt nicht in ' + n + ' Bit' + (x.versatz ? ' (mit versatz ' + x.versatz + ')' : '') +
                 ': erlaubt ' + b[0] + ' bis ' + b[1]);
        }
        else if (g[0] < b[0] || g[1] > b[1] || g[0] > g[1]) f.push(x.name + ': von/bis liegen außerhalb von ' + b[0] + ' bis ' + b[1]);
        else if (x.wert < g[0] || x.wert > g[1]) f.push(x.name + ': wert liegt außerhalb von von/bis');
      });
      if (f.length) return f;
      (o.belege || []).forEach(function (b, i) {
        var werte = {};
        o.felder.forEach(function (x) { werte[x.zeichen] = x.wert; });
        var fremd = Object.keys(b.werte || {}).filter(function (c) { return !def[c]; });
        if (fremd.length) { f.push('Beleg ' + (i + 1) + ': kein Feld „' + fremd[0] + '“'); return; }
        Object.keys(b.werte || {}).forEach(function (c) { werte[c] = b.werte[c]; });
        var schlecht = o.felder.filter(function (x) {
          var r = bfBereich(x, st[x.zeichen].length);
          return typeof werte[x.zeichen] !== 'number' || werte[x.zeichen] % 1 || werte[x.zeichen] < r[0] || werte[x.zeichen] > r[1];
        });
        if (schlecht.length) { f.push('Beleg ' + (i + 1) + ': ' + schlecht[0].name + ' passt nicht in sein Feld'); return; }
        var ist = bfHex(bfKodiere(o, werte));
        var soll = b.hex.replace(/^0x/, '').toUpperCase();
        if (parseInt(ist, 16) !== parseInt(soll, 16)) {
          f.push('Beleg ' + (i + 1) + ': erwartet 0x' + soll + ', kodiert 0x' + ist +
                 (o.asm ? ' (' + bfAsm(o, werte) + ')' : ''));
        }
      });
      return f;
    },
    stufen: function (o) { return o.aufbau === 'ganz' ? 1 : o.felder.length + 1; },
    zeichne: bitfeldZeichnen,
    spielNeu: function (o) {
      var werte = {};
      o.felder.forEach(function (f) { werte[f.zeichen] = f.wert; });
      return { wahl: null, werte: werte, geaendert: false };
    },
    stand: bitfeldStand,
    bedienen: bitfeldBedienen,
    beispiel: [
      '{',
      '  titel: \'Wie ADD in 16 Bit passt\',',
      '  inhalt: function () {',
      '    return BAUTEIL.bitfeld({',
      '      befehl: \'ADD Rd, Rr\',',
      '      muster: \'0000 11rd dddd rrrr\',',
      '      felder: [',
      '        { zeichen: \'d\', name: \'Rd\', wert: 17, text: \'Ziel und erster Summand\' },',
      '        { zeichen: \'r\', name: \'Rr\', wert: 18, text: \'zweiter Summand\' }',
      '      ],',
      '      asm: \'ADD R{d}, R{r}\',',
      '      belege: [{ hex: \'0F12\' }]',
      '    });',
      '  },',
      '  start: BAUTEIL.start,',
      '  schritt: BAUTEIL.schritt,',
      '  notizen: \'Sechs Bit sagen „ADD“, die übrigen zehn sind zwei Registernummern zu je fünf Bit. \' +',
      '    \'Rr ist zerrissen: sein höchstes Bit steht vorn. Den Regler für Rd ziehen.\'',
      '}'
    ].join('\n')
  });

  /* /bauteil:bitfeld */

  /* ============================================================ pipeline */
  /* bauteil:pipeline */

  /* Befehle in Stufen, Takt fuer Takt (Nutzer, 29. November 2026, aus den
     Pipelines des CPU-Vortrags). Mit und ohne Pipeline, und wahlweise ein
     gemeinsamer Bus fuer Befehle und Daten (Von Neumann): dann wartet das
     Holen, solange ein aelterer Befehl auf den Speicher zugreift. Der
     Fahrplan wird gerechnet, nicht gezeichnet. */

  var PL_FARBEN = ['primaer', 'gut', 'warn', 'schlecht', 'leise', 'primaer'];
  var PL_MAX_TAKTE = 60;

  function plBefehle(o, anzahl) {
    if (Array.isArray(o.befehle)) return o.befehle;
    var aus = [];
    for (var i = 0; i < anzahl; i++) aus.push({ name: 'Befehl ' + (i + 1) });
    return aus;
  }

  /** Fahrplan: zeit[i][s] = Takt (ab 0) von Befehl i in Stufe s; dazu, wo gewartet wurde. */
  function plFahrplan(o, befehle, mit, einBus) {
    var k = o.stufen.length, zeit = [], warten = [], belegt = Object.create(null);
    var busStufe = function (b, s) {
      return o.stufen[s].bus || (b.speicher && o.stufen[s].daten);
    };
    for (var i = 0; i < befehle.length; i++) {
      zeit.push([]);
      warten.push(0);
      for (var s = 0; s < k; s++) {
        var t;
        if (!mit) t = i === 0 && s === 0 ? 0 : s === 0 ? zeit[i - 1][k - 1] + 1 : zeit[i][s - 1] + 1;
        else {
          t = s === 0 ? (i === 0 ? 0 : zeit[i - 1][0] + 1) : zeit[i][s - 1] + 1;
          if (i > 0) t = Math.max(t, zeit[i - 1][s] + 1);
        }
        if (einBus && busStufe(befehle[i], s)) {
          while (belegt[t]) { t++; warten[i]++; }
          belegt[t] = true;
        }
        zeit[i].push(t);
      }
    }
    var takte = 0;
    zeit.forEach(function (z) { takte = Math.max(takte, z[k - 1] + 1); });
    return { zeit: zeit, warten: warten, takte: takte };
  }

  function plSpiel(o, spiel) {
    var anzahl = spiel.anzahl;
    var befehle = plBefehle(o, anzahl);
    var einBus = o.busse === 1 && !spiel.zweiBusse;
    return { befehle: befehle, mit: spiel.mit, einBus: einBus, F: plFahrplan(o, befehle, spiel.mit, einBus) };
  }

  function plMasse(o, zeilen, takte) {
    var zh = Math.min(30, Math.floor(250 / (zeilen + 1)));
    var links = 150, b = Math.min(44, Math.floor((990 - links) / Math.max(1, takte)));
    return { zh: zh, links: links, b: b, oben: 30, hoehe: 30 + zh * (zeilen + 1) + 10 };
  }

  function pipelineZeichnen(o) {
    var n = Array.isArray(o.befehle) ? o.befehle.length : 10;
    var m = plMasse(o, n, PL_MAX_TAKTE);
    var t = ['<svg viewBox="0 0 1000 ' + Math.max(m.hoehe, 120) + '" role="img" aria-label="' +
             esc('Pipeline mit ' + o.stufen.length + ' Stufen') + '"' + (o.bedienung ? ' class="kein-klick"' : '') + '>' +
             '<g data-bt-teil="gitter"></g></svg>'];
    t.push('<div class="bt-unten"><div class="bt-zs-text" data-bt-teil="text"></div>' +
           '<div class="bt-urteil" data-bt-teil="takte"></div></div>');
    if (o.bedienung) t.push('<div class="bt-bedienung kein-klick" data-bt-teil="bedienung"></div>');
    return t.join('');
  }

  function pipelineStand(w, o, n, spiel) {
    var S = plSpiel(o, spiel), F = S.F, k = o.stufen.length;
    var bis = spiel.geaendert || o.aufbau === 'ganz' && n > 0 ? F.takte : o.aufbau === 'ganz' ? 0 : n;
    var m = plMasse(o, S.befehle.length, F.takte);
    var svg = w.querySelector('svg');
    svg.setAttribute('viewBox', '0 0 1000 ' + Math.max(m.hoehe, 120));
    var t = [];
    for (var c = 0; c < F.takte; c++) {
      t.push('<text x="' + (m.links + c * m.b + m.b / 2) + '" y="' + (m.oben - 8) + '" text-anchor="middle" font-size="12" ' +
             'font-family="var(--fest)" fill="' + farbe(c < bis ? 'tinte' : 'linie') + '">' + (c + 1) + '</text>');
    }
    S.befehle.forEach(function (b, i) {
      var y = m.oben + i * m.zh;
      t.push('<text x="' + (m.links - 10) + '" y="' + (y + m.zh * 0.68) + '" text-anchor="end" font-size="' +
             Math.min(15, m.zh - 6) + '" font-family="var(--fest)" fill="' + farbe('tinte') + '">' + esc(b.name) + '</text>');
      for (var s = 0; s < k; s++) {
        var c2 = F.zeit[i][s];
        if (c2 >= bis) continue;
        var x = m.links + c2 * m.b;
        var bus = S.einBus && (o.stufen[s].bus || b.speicher && o.stufen[s].daten);
        t.push('<rect x="' + (x + 1) + '" y="' + (y + 2) + '" width="' + (m.b - 2) + '" height="' + (m.zh - 4) +
               '" rx="4" fill="' + weichVon(PL_FARBEN[s]) + '" stroke="' + farbe(PL_FARBEN[s]) + '" stroke-width="' +
               (bus ? 2.5 : 1.2) + '"/>' +
               '<text x="' + (x + m.b / 2) + '" y="' + (y + m.zh * 0.68) + '" text-anchor="middle" font-size="' +
               Math.min(15, m.zh - 8, m.b - 10) + '" font-weight="700" fill="' + farbe(PL_FARBEN[s]) + '">' +
               esc(o.stufen[s].kurz) + '</text>');
      }
      // Wartetakte: zwischen den Stufen leer, gestrichelt
      for (var s2 = 1; s2 < k; s2++) {
        for (var c3 = F.zeit[i][s2 - 1] + 1; c3 < F.zeit[i][s2] && c3 < bis; c3++) {
          t.push('<rect x="' + (m.links + c3 * m.b + 3) + '" y="' + (y + 4) + '" width="' + (m.b - 6) + '" height="' + (m.zh - 8) +
                 '" rx="3" fill="none" stroke="' + farbe('leise') + '" stroke-dasharray="3 3"/>');
        }
      }
      var c0 = i > 0 ? (S.mit ? F.zeit[i - 1][0] + 1 : F.zeit[i - 1][k - 1] + 1) : 0;
      for (var c4 = c0; c4 < F.zeit[i][0] && c4 < bis; c4++) {
        t.push('<rect x="' + (m.links + c4 * m.b + 3) + '" y="' + (y + 4) + '" width="' + (m.b - 6) + '" height="' + (m.zh - 8) +
               '" rx="3" fill="none" stroke="' + farbe('schlecht') + '" stroke-dasharray="3 3"/>');
      }
    });
    if (bis > 0 && bis <= F.takte) {
      var xl = m.links + Math.min(bis, F.takte) * m.b;
      t.push('<line x1="' + xl + '" y1="' + (m.oben - 4) + '" x2="' + xl + '" y2="' + (m.oben + S.befehle.length * m.zh) +
             '" stroke="' + farbe('primaer') + '" stroke-width="2"/>');
    }
    teil(w, 'gitter').innerHTML = t.join('');
    var nb = S.befehle.length, fertig = bis >= F.takte;
    var warten = F.warten.reduce(function (a, b) { return a + b; }, 0);
    teil(w, 'takte').textContent = fertig ? F.takte + ' Takte' : bis > 0 ? 'Takt ' + bis : '';
    var text = teil(w, 'text');
    if (!fertig) {
      text.innerHTML = bis === 0 ? nb + ' Befehle, ' + k + ' Stufen: ' + o.stufen.map(function (s) {
        return '<b>' + esc(s.kurz) + '</b> ' + esc(s.name || '');
      }).join(' · ') + '.' : (S.mit ? 'Mit Pipeline: in jedem Takt arbeitet jede Stufe an einem anderen Befehl.' :
        'Ohne Pipeline: ein Befehl nach dem anderen, alle anderen Stufen warten.');
      return;
    }
    var ohne = plFahrplan(o, S.befehle, false, false).takte;
    var ideal = k + nb - 1;
    text.innerHTML = S.mit
      ? 'Mit Pipeline: k + n − 1 = ' + k + ' + ' + nb + ' − 1 = ' + ideal + ' Takte' +
        (warten ? ', dazu <b>' + warten + ' Takt' + (warten > 1 ? 'e' : '') + ' Warten</b> am gemeinsamen Bus (rot gestrichelt)' : '') +
        '. Ohne: n · k = ' + ohne + '.'
      : 'Ohne Pipeline: n · k = ' + nb + ' · ' + k + ' = ' + ohne + ' Takte. Mit Pipeline wären es ' + ideal +
        (o.busse === 1 && !spiel.zweiBusse ? ' (ohne Buskonflikt)' : '') + '.';
  }

  function pipelineBedienen(w, o, spiel, neu) {
    var box = teil(w, 'bedienung');
    if (!box) return null;
    var weg = [];
    var hoeren = function (el, art, f) {
      el.addEventListener(art, f);
      weg.push(function () { el.removeEventListener(art, f); });
    };
    box.innerHTML = '';
    var knopf = function (text, teilname, tun) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = text;
      b.setAttribute('data-bt-teil', teilname);
      hoeren(b, 'click', function (ev) { ev.stopPropagation(); tun(b); neu(); });
      box.appendChild(b);
      return b;
    };
    knopf(spiel.mit ? 'ohne Pipeline' : 'mit Pipeline', 'modus', function (b) {
      spiel.mit = !spiel.mit;
      spiel.geaendert = true;
      b.textContent = spiel.mit ? 'ohne Pipeline' : 'mit Pipeline';
    });
    if (o.busse === 1) {
      knopf('zwei Busse', 'busse', function (b) {
        spiel.zweiBusse = !spiel.zweiBusse;
        spiel.geaendert = true;
        b.textContent = spiel.zweiBusse ? 'ein Bus' : 'zwei Busse';
      });
    }
    if (!Array.isArray(o.befehle) && o.regler) {
      var l = document.createElement('label');
      var nm = document.createElement('span');
      nm.className = 'bt-bandtext';
      nm.textContent = 'n';
      var rg = document.createElement('input');
      rg.type = 'range';
      rg.min = '1';
      rg.max = '10';
      rg.step = '1';
      rg.value = String(spiel.anzahl);
      rg.style.width = '160px';
      rg.setAttribute('data-bt-teil', 'regler');
      rg.setAttribute('aria-label', 'Zahl der Befehle');
      l.appendChild(nm);
      l.appendChild(rg);
      box.insertBefore(l, box.firstChild);
      hoeren(rg, 'input', function () {
        spiel.anzahl = Number(rg.value);
        spiel.geaendert = true;
        neu();
      });
    }
    knopf('↺', 'zurueck', function () {
      spiel.mit = o.pipeline;
      spiel.zweiBusse = false;
      spiel.anzahl = Array.isArray(o.befehle) ? o.befehle.length : o.befehle;
      spiel.geaendert = false;
      var m = teil(w, 'modus'), b = teil(w, 'busse'), r = teil(w, 'regler');
      if (m) m.textContent = o.pipeline ? 'ohne Pipeline' : 'mit Pipeline';
      if (b) b.textContent = 'zwei Busse';
      if (r) r.value = String(spiel.anzahl);
    });
    return function () { weg.forEach(function (f) { f(); }); box.innerHTML = ''; };
  }

  var PL_STUFEN = [{ kurz: 'F', name: 'Fetch', bus: true }, { kurz: 'D', name: 'Decode' },
    { kurz: 'E', name: 'Execute' }, { kurz: 'M', name: 'Memory', daten: true }, { kurz: 'W', name: 'Write back' }];

  definiere('pipeline', {
    fassung: 1,
    beschreibung: {
      zweck: 'Befehle laufen durch Stufen, Takt für Takt, als Gitter: mit Pipeline überlappen sie, ohne läuft einer ' +
        'nach dem anderen. Wahlweise teilen sich Befehle und Daten einen Bus (Von Neumann) - dann wartet das ' +
        'Holen, solange ein älterer Befehl auf den Speicher zugreift. Das Bauteil rechnet den Fahrplan und die ' +
        'Taktzahl (k + n − 1 gegen n · k) selbst.',
      passt: 'Pipelining, Durchsatz gegen Latenz, k + n − 1, struktureller Konflikt am gemeinsamen Bus, Von Neumann ' +
        'gegen Harvard, Fetch/Execute der AVR-Pipeline (zwei Stufen).',
      passtNicht: 'Datenabhängigkeiten mit Forwarding, Sprungvorhersage, Caches, superskalare Prozessoren; Takte ' +
        'einzelner Befehle aus dem Datenblatt (jede Stufe dauert hier einen Takt).',
      schritte: 'ein Klick je Takt (`aufbau: "takte"`, Vorgabe), mit `aufbau: "ganz"` ein Klick für den ganzen ' +
        'Fahrplan. Die Engine zählt sie selbst - setze kein `schritte:`.',
      bedienung: 'mit `bedienung: true` (Vorgabe) schaltet das Publikum zwischen mit und ohne Pipeline, bei ' +
        '`busse: 1` zwischen einem und zwei Bussen, und zieht bei `befehle` als Zahl die Zahl der Befehle.'
    },
    optionen: {
      required: [],
      properties: {
        stufen: { type: 'array', minItems: 1, maxItems: 6, 'default': PL_STUFEN,
          description: 'die Stufen in Reihenfolge; bus: holt den Befehl über den Bus, daten: hier greift ein Befehl mit speicher auf die Daten zu',
          items: { type: 'object', required: ['kurz'], additionalProperties: false, properties: {
            kurz: { type: 'string', minLength: 1, maxLength: 3 },
            name: { type: 'string', maxLength: 16 },
            bus: { type: 'boolean' },
            daten: { type: 'boolean' }
          } } },
        befehle: { type: ['integer', 'array'], minimum: 1, maximum: 10, minItems: 1, maxItems: 10, 'default': 5,
          description: 'Zahl der Befehle, oder je Befehl {name, speicher?} - speicher: greift in der daten-Stufe auf den Speicher zu',
          items: { type: 'object', required: ['name'], additionalProperties: false, properties: {
            name: { type: 'string', minLength: 1, maxLength: 16 },
            speicher: { type: 'boolean' }
          } } },
        pipeline: { type: 'boolean', 'default': true, description: 'false: ohne Pipeline' },
        busse: { type: 'integer', minimum: 1, maximum: 2, 'default': 2,
          description: '1: Befehle und Daten über einen Bus (Von Neumann), 2: getrennt (Harvard)' },
        aufbau: { type: 'string', enum: ['takte', 'ganz'], 'default': 'takte' },
        regler: { type: 'boolean', 'default': true },
        bedienung: { type: 'boolean', 'default': true },
        belege: { type: 'array', maxItems: 4,
          description: 'Taktzahlen aus dem Material: {takte, pipeline?, busse?} - das Bauteil rechnet nach',
          items: { type: 'object', required: ['takte'], additionalProperties: false, properties: {
            takte: { type: 'integer', minimum: 1 },
            pipeline: { type: 'boolean' },
            busse: { type: 'integer', minimum: 1, maximum: 2 }
          } } },
        ab: AB_SCHEMA
      }
    },
    pruefe: function (o) {
      var f = [];
      var namen = Object.create(null);
      o.stufen.forEach(function (s) {
        if (namen[s.kurz]) f.push('Stufe „' + s.kurz + '“ steht doppelt');
        namen[s.kurz] = true;
      });
      if (Array.isArray(o.befehle) && o.befehle.some(function (b) { return b.speicher; }) &&
          !o.stufen.some(function (s) { return s.daten; })) {
        f.push('ein Befehl hat speicher, aber keine Stufe hat daten');
      }
      if (f.length) return f;
      var befehle = plBefehle(o, Array.isArray(o.befehle) ? 0 : o.befehle);
      var T = plFahrplan(o, befehle, o.pipeline, o.busse === 1).takte;
      var langsam = plFahrplan(o, befehle, false, false).takte;
      if (Math.max(T, langsam) > PL_MAX_TAKTE) f.push('zu viele Takte (' + Math.max(T, langsam) + '), höchstens ' + PL_MAX_TAKTE);
      (o.belege || []).forEach(function (b, i) {
        var mit = b.pipeline !== undefined ? b.pipeline : o.pipeline;
        var ein = (b.busse !== undefined ? b.busse : o.busse) === 1;
        var ist = plFahrplan(o, befehle, mit, ein).takte;
        if (ist !== b.takte) {
          f.push('Beleg ' + (i + 1) + ': erwartet ' + b.takte + ' Takte (' + (mit ? 'mit' : 'ohne') + ' Pipeline' +
                 (ein ? ', ein Bus' : '') + '), gerechnet ' + ist);
        }
      });
      return f;
    },
    stufen: function (o) {
      if (o.aufbau === 'ganz') return 1;
      var befehle = plBefehle(o, Array.isArray(o.befehle) ? 0 : o.befehle);
      return Math.min(PL_MAX_TAKTE, plFahrplan(o, befehle, o.pipeline, o.busse === 1).takte);
    },
    zeichne: pipelineZeichnen,
    spielNeu: function (o) {
      return { mit: o.pipeline, zweiBusse: false, anzahl: Array.isArray(o.befehle) ? o.befehle.length : o.befehle, geaendert: false };
    },
    stand: pipelineStand,
    bedienen: pipelineBedienen,
    beispiel: [
      '{',
      '  titel: \'Fünf Befehle, fünf Stufen\',',
      '  inhalt: function () {',
      '    return BAUTEIL.pipeline({',
      '      befehle: 5,',
      '      belege: [{ takte: 9 }, { takte: 25, pipeline: false }]',
      '    });',
      '  },',
      '  start: BAUTEIL.start,',
      '  schritt: BAUTEIL.schritt,',
      '  notizen: \'Takt für Takt: Ab Takt 5 arbeiten alle fünf Stufen zugleich. Neun Takte statt 25. \' +',
      '    \'Mit dem Knopf auf ohne Pipeline schalten, mit dem Regler mehr Befehle nehmen.\'',
      '}'
    ].join('\n')
  });

  /* /bauteil:pipeline */

  /* ======================================================== speicherkarte */
  /* bauteil:speicherkarte */

  /* Ein Adressraum als Band: Bereiche nebeneinander, eine Adresse zum
     Ziehen - in welchem Bereich liegt sie, wie heisst sie, wie kommt man
     hin, wie viele Takte (Nutzer, 29. November 2026, aus der Spielwiese des
     Speicher-Vortrags). Bereiche, Namen und Takte kommen aus dem Material. */

  function skHex(o, a) {
    var s = Math.max(0, a).toString(16).toUpperCase();
    while (s.length < o.stellen) s = '0' + s;
    return '0x' + s;
  }

  function skBereich(o, a) {
    for (var i = 0; i < o.bereiche.length; i++) if (a >= o.bereiche[i].von && a <= o.bereiche[i].bis) return i;
    return -1;
  }

  function skName(o, a) {
    var n = (o.namen || []).filter(function (x) { return x.adresse === a; })[0];
    return n ? n.name : null;
  }

  /** Lage der Bereiche auf dem Band: gleich breit oder nach Groesse (mindestens 70 px). */
  function skLagen(o) {
    var links = 30, rechts = 970, B = o.bereiche.length, breite = rechts - links;
    var gewichte = o.bereiche.map(function (b) { return o.skala === 'linear' ? b.bis - b.von + 1 : 1; });
    var summe = gewichte.reduce(function (a, b) { return a + b; }, 0);
    var min = Math.min(70, breite / B);
    var roh = gewichte.map(function (g) { return g / summe * breite; });
    var klein = roh.filter(function (x) { return x < min; }).length;
    var rest = breite - klein * min, gross = roh.filter(function (x) { return x >= min; }).reduce(function (a, b) { return a + b; }, 0);
    var x = links;
    return roh.map(function (r) {
      var b = r < min ? min : r / gross * rest;
      var l = { x: x, b: b };
      x += b;
      return l;
    });
  }

  function skX(o, L, a) {
    var i = skBereich(o, a);
    if (i < 0) {
      // Zwischen zwei Bereichen: an die Kante des naechsten
      for (var k = 0; k < o.bereiche.length; k++) if (a < o.bereiche[k].von) return L[k].x;
      return L[L.length - 1].x + L[L.length - 1].b;
    }
    var b = o.bereiche[i], anteil = (a - b.von + 0.5) / (b.bis - b.von + 1);
    return L[i].x + anteil * L[i].b;
  }

  function speicherkarteZeichnen(o) {
    var L = skLagen(o);
    var t = ['<svg viewBox="0 0 1000 190" role="img" aria-label="' + esc('Adressraum mit ' + o.bereiche.length + ' Bereichen') + '"' +
             (o.bedienung ? ' class="kein-klick"' : '') + '>'];
    o.bereiche.forEach(function (b, i) {
      var l = L[i];
      t.push('<g data-bt-teil="bereich' + i + '"' + (o.bedienung ? ' tabindex="0" role="button" aria-label="' + esc(b.name) + '"' : '') + '>' +
             '<rect x="' + r1(l.x + 1) + '" y="60" width="' + r1(l.b - 2) + '" height="64" rx="6" stroke-width="1.8" data-bt-kasten="1"/>' +
             '<text x="' + r1(l.x + l.b / 2) + '" y="98" text-anchor="middle" font-size="' + (l.b < 110 ? 13 : 16) +
             '" font-weight="700" data-bt-name="1">' + esc(b.name) + '</text>' +
             '<text x="' + r1(l.x + 4) + '" y="142" font-size="12" font-family="var(--fest)" fill="' + farbe('leise') +
             '" data-bt-von="1">' + esc(skHex(o, b.von)) + '</text>' +
             (i === o.bereiche.length - 1 || o.bereiche[i + 1].von !== b.bis + 1
               ? '<text x="' + r1(l.x + l.b - 4) + '" y="160" text-anchor="end" font-size="12" font-family="var(--fest)" fill="' +
                 farbe('leise') + '" data-bt-von="1">' + esc(skHex(o, b.bis)) + '</text>' : '') +
             '</g>');
    });
    t.push('<g data-bt-teil="marke"><path d="M 0 52 l -9 -14 h 18 z" fill="' + farbe('primaer') + '"/>' +
           '<line x1="0" y1="50" x2="0" y2="60" stroke="' + farbe('primaer') + '" stroke-width="2.5"/>' +
           '<text x="0" y="30" text-anchor="middle" font-size="17" font-weight="700" font-family="var(--fest)" fill="' +
           farbe('primaer') + '" data-bt-teil="adresse"></text></g>');
    t.push('</svg>');
    t.push('<div class="bt-unten"><div class="bt-zs-text" data-bt-teil="text"></div>' +
           '<div class="bt-urteil" data-bt-teil="takte"></div></div>');
    if (o.bedienung) t.push('<div class="bt-bedienung kein-klick" data-bt-teil="bedienung"></div>');
    return t.join('');
  }

  function speicherkarteStand(w, o, n, spiel) {
    var L = skLagen(o), B = o.bereiche.length;
    var alle = spiel.geaendert || o.aufbau === 'ganz' && n > 0 || n > B;
    var sicht = alle ? B : o.aufbau === 'ganz' ? 0 : n;
    var markeDa = alle;
    var a = spiel.adresse, bi = skBereich(o, a);
    o.bereiche.forEach(function (b, i) {
      var g = teil(w, 'bereich' + i);
      var da = i < sicht, hier = markeDa && i === bi;
      var k = g.querySelector('[data-bt-kasten]');
      k.setAttribute('fill', hier ? farbe('primaerWeich') : da ? farbe('karte') : farbe('karte'));
      k.setAttribute('stroke', hier ? farbe('primaer') : da ? farbe('tinte') : farbe('linie'));
      k.setAttribute('stroke-width', hier ? '3' : '1.8');
      k.setAttribute('stroke-dasharray', da ? '' : '5 4');
      g.querySelector('[data-bt-name]').setAttribute('fill', da ? farbe('tinte') : 'transparent');
      Array.prototype.forEach.call(g.querySelectorAll('[data-bt-von]'), function (x) {
        x.setAttribute('fill', da ? farbe('leise') : 'transparent');
      });
      if (!da) k.setAttribute('fill-opacity', '0.5'); else k.removeAttribute('fill-opacity');
    });
    var marke = teil(w, 'marke');
    marke.setAttribute('transform', 'translate(' + r1(skX(o, L, a)) + ',0)');
    marke.style.display = markeDa ? '' : 'none';
    var x = skX(o, L, a);
    var at = teil(w, 'adresse');
    at.textContent = skHex(o, a);
    at.setAttribute('text-anchor', x < 80 ? 'start' : x > 920 ? 'end' : 'middle');
    var text = teil(w, 'text'), takte = teil(w, 'takte');
    if (!markeDa) {
      takte.textContent = '';
      var b0 = sicht > 0 ? o.bereiche[sicht - 1] : null;
      text.innerHTML = b0 ? '<b>' + esc(b0.name) + '</b>: ' + esc(skHex(o, b0.von)) + ' bis ' + esc(skHex(o, b0.bis)) + ', ' +
        zahlText(b0.bis - b0.von + 1) + ' Adressen' + (b0.text ? '. ' + esc(b0.text) : '') :
        'Ein Adressraum: jede Adresse ist genau eine Stelle. Klick für Klick die Bereiche.';
      return;
    }
    if (bi < 0) {
      takte.textContent = '';
      text.innerHTML = '<b>' + esc(skHex(o, a)) + '</b> liegt in keinem Bereich.';
      return;
    }
    var b = o.bereiche[bi], name = skName(o, a);
    takte.textContent = b.takte || '';
    text.innerHTML = '<b>' + esc(skHex(o, a)) + '</b> · ' + esc(b.name) +
      (b.relativ ? ' · ' + esc(b.relativ) + ' ' + esc(skHex({ stellen: 2 }, a - b.von)) : '') +
      (name ? ' · <b>' + esc(name) + '</b>' : '') +
      (b.zugriff ? '<br>Zugriff: ' + esc(b.zugriff) : '') + (b.text && !b.zugriff ? '<br>' + esc(b.text) : '');
  }

  function speicherkarteBedienen(w, o, spiel, neu) {
    var box = teil(w, 'bedienung');
    if (!box) return null;
    var weg = [];
    var hoeren = function (el, art, f) {
      el.addEventListener(art, f);
      weg.push(function () { el.removeEventListener(art, f); });
    };
    var min = o.bereiche[0].von, max = o.bereiche[o.bereiche.length - 1].bis;
    var rg = document.createElement('input');
    var setzen = function (a) {
      spiel.adresse = Math.max(min, Math.min(max, a));
      spiel.geaendert = true;
      rg.value = String(spiel.adresse);
      neu();
    };
    o.bereiche.forEach(function (b, i) {
      var g = teil(w, 'bereich' + i);
      var waehlen = function (ev) {
        if (ev.type === 'keydown' && ev.key !== 'Enter' && ev.key !== ' ') return;
        ev.stopPropagation();
        ev.preventDefault();
        setzen(b.von);
      };
      hoeren(g, 'click', waehlen);
      hoeren(g, 'keydown', waehlen);
    });
    box.innerHTML = '';
    if (o.regler) {
      var l = document.createElement('label');
      var nm = document.createElement('span');
      nm.className = 'bt-bandtext';
      nm.textContent = 'Adresse';
      rg.type = 'range';
      rg.min = String(min);
      rg.max = String(max);
      rg.step = '1';
      rg.value = String(spiel.adresse);
      rg.style.width = '320px';
      rg.setAttribute('data-bt-teil', 'regler');
      rg.setAttribute('aria-label', 'Adresse');
      l.appendChild(nm);
      l.appendChild(rg);
      box.appendChild(l);
      hoeren(rg, 'input', function () { setzen(Number(rg.value)); });
    }
    [['−1', -1], ['+1', 1]].forEach(function (d) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = d[0];
      b.setAttribute('data-bt-teil', d[1] < 0 ? 'minus' : 'plus');
      hoeren(b, 'click', function (ev) { ev.stopPropagation(); setzen(spiel.adresse + d[1]); });
      box.appendChild(b);
    });
    var z = document.createElement('button');
    z.type = 'button';
    z.textContent = '↺';
    z.title = 'zurück zum Stand der Folie';
    hoeren(z, 'click', function (ev) {
      ev.stopPropagation();
      spiel.adresse = o.adresse !== undefined ? o.adresse : o.bereiche[0].von;
      spiel.geaendert = false;
      rg.value = String(spiel.adresse);
      neu();
    });
    box.appendChild(z);
    return function () { weg.forEach(function (f) { f(); }); box.innerHTML = ''; };
  }

  definiere('speicherkarte', {
    fassung: 1,
    beschreibung: {
      zweck: 'Ein Adressraum als Band: Bereiche nebeneinander (Register, I/O, SRAM, Flash …), Klick für Klick ' +
        'einer, am Ende eine Adresse als Marke. Das Publikum zieht die Adresse und sieht, in welchem Bereich sie ' +
        'liegt, wie sie heißt, wie man hinkommt und wie viele Takte das kostet. Bereiche, Namen und Takte kommen ' +
        'aus dem Material - das Bauteil kennt keinen Chip.',
      passt: 'Speicherlandkarte eines Mikrocontrollers, Memory-mapped I/O, Registerdatei als Speicher, ' +
        'I/O-Adresse gegen Datenadresse (relativ), Adressbereiche eines Prozesses (Text, Daten, Heap, Stack).',
      passtNicht: 'Inhalte von Speicherzellen und Zeiger, die sich ändern; Caches; Seitentabellen; Bereiche und ' +
        'Registernamen, die nicht im Material stehen.',
      schritte: 'ein Klick je Bereich, dann einer für die Marke an `adresse` (`aufbau: "ganz"`: nur dieser eine). ' +
        'Die Engine zählt sie selbst - setze kein `schritte:`.',
      bedienung: 'mit `bedienung: true` (Vorgabe) klickt das Publikum einen Bereich an (die Marke springt an seinen ' +
        'Anfang), zieht die Adresse mit dem Regler (`regler`, Vorgabe an) oder geht mit −1/+1 eine Adresse weiter.'
    },
    optionen: {
      required: ['bereiche'],
      properties: {
        bereiche: { type: 'array', minItems: 1, maxItems: 8,
          description: 'aufsteigend, ohne Überlappung',
          items: { type: 'object', required: ['von', 'bis', 'name'], additionalProperties: false, properties: {
            von: { type: 'integer', minimum: 0 },
            bis: { type: 'integer', minimum: 0 },
            name: { type: 'string', minLength: 1, maxLength: 20 },
            text: { type: 'string', maxLength: 120, description: 'was hier liegt' },
            zugriff: { type: 'string', maxLength: 120, description: 'mit welchen Befehlen man hinkommt' },
            takte: { type: 'string', maxLength: 30, description: 'z. B. "1 Takt" - aus dem Datenblatt' },
            relativ: { type: 'string', maxLength: 20,
              description: 'Name der Adresse ab dem Anfang des Bereichs, z. B. "I/O-Adresse"' }
          } } },
        namen: { type: 'array', maxItems: 128, description: 'Namen einzelner Adressen, z. B. {adresse: 56, name: "PORTB"}',
          items: { type: 'object', required: ['adresse', 'name'], additionalProperties: false, properties: {
            adresse: { type: 'integer', minimum: 0 },
            name: { type: 'string', minLength: 1, maxLength: 16 }
          } } },
        adresse: { type: 'integer', minimum: 0, description: 'wo die Marke steht (Vorgabe: Anfang des ersten Bereichs)' },
        stellen: { type: 'integer', minimum: 1, maximum: 8, 'default': 4, description: 'Hex-Stellen' },
        skala: { type: 'string', enum: ['gleich', 'linear'], 'default': 'gleich',
          description: 'gleich: jeder Bereich gleich breit; linear: nach Größe (kleine mindestens lesbar)' },
        aufbau: { type: 'string', enum: ['bereiche', 'ganz'], 'default': 'bereiche' },
        regler: { type: 'boolean', 'default': true },
        bedienung: { type: 'boolean', 'default': true },
        belege: { type: 'array', maxItems: 8,
          description: 'aus dem Material: {adresse, bereich?, name?} - liegt die Adresse in diesem Bereich, heißt sie so?',
          items: { type: 'object', required: ['adresse'], additionalProperties: false, properties: {
            adresse: { type: 'integer', minimum: 0 },
            bereich: { type: 'string', maxLength: 20 },
            name: { type: 'string', maxLength: 16 }
          } } },
        ab: AB_SCHEMA
      }
    },
    pruefe: function (o) {
      var f = [];
      o.bereiche.forEach(function (b, i) {
        if (b.bis < b.von) f.push('Bereich „' + b.name + '“: bis ist kleiner als von');
        if (i > 0 && b.von <= o.bereiche[i - 1].bis) f.push('Bereich „' + b.name + '“ überlappt den davor oder steht nicht aufsteigend');
      });
      var max = o.bereiche[o.bereiche.length - 1].bis;
      if (max >= Math.pow(16, o.stellen)) f.push('die Adressen brauchen mehr als ' + o.stellen + ' Hex-Stellen');
      if (o.adresse !== undefined && skBereich(o, o.adresse) < 0) f.push('adresse ' + o.adresse + ' liegt in keinem Bereich');
      var gesehen = Object.create(null);
      (o.namen || []).forEach(function (x) {
        if (gesehen[x.adresse]) f.push('Adresse ' + x.adresse + ' hat zwei Namen');
        gesehen[x.adresse] = true;
        if (skBereich(o, x.adresse) < 0) f.push('„' + x.name + '“ (' + x.adresse + ') liegt in keinem Bereich');
      });
      if (f.length) return f;
      (o.belege || []).forEach(function (b, i) {
        var wo = 'Beleg ' + (i + 1) + ' (' + skHex(o, b.adresse) + ')';
        var bi = skBereich(o, b.adresse);
        if (b.bereich === undefined && b.name === undefined) { f.push(wo + ': braucht bereich oder name'); return; }
        if (b.bereich !== undefined && (bi < 0 || o.bereiche[bi].name !== b.bereich)) {
          f.push(wo + ': erwartet im Bereich „' + b.bereich + '“, liegt ' + (bi < 0 ? 'in keinem' : 'in „' + o.bereiche[bi].name + '“'));
        }
        if (b.name !== undefined && skName(o, b.adresse) !== b.name) {
          f.push(wo + ': erwartet „' + b.name + '“, in namen steht ' + (skName(o, b.adresse) ? '„' + skName(o, b.adresse) + '“' : 'nichts'));
        }
      });
      return f;
    },
    stufen: function (o) { return o.aufbau === 'ganz' ? 1 : o.bereiche.length + 1; },
    zeichne: speicherkarteZeichnen,
    spielNeu: function (o) { return { adresse: o.adresse !== undefined ? o.adresse : o.bereiche[0].von, geaendert: false }; },
    stand: speicherkarteStand,
    bedienen: speicherkarteBedienen,
    beispiel: [
      '{',
      '  titel: \'Ein Adressraum, drei Welten\',',
      '  inhalt: function () {',
      '    return BAUTEIL.speicherkarte({',
      '      bereiche: [',
      '        { von: 0, bis: 31, name: \'Register\', zugriff: \'im Befehl selbst: ADD, MOV, LDI\', takte: \'1 Takt\' },',
      '        { von: 32, bis: 95, name: \'I/O-Register\', relativ: \'I/O-Adresse\',',
      '          zugriff: \'IN/OUT mit der I/O-Adresse, oder LDS/STS\', takte: \'1 Takt (IN/OUT)\' },',
      '        { von: 96, bis: 1119, name: \'SRAM\', zugriff: \'LDS/STS, LD/ST über X, Y, Z\', takte: \'2 Takte\' }',
      '      ],',
      '      namen: [{ adresse: 54, name: \'PINB\' }, { adresse: 56, name: \'PORTB\' }, { adresse: 95, name: \'SREG\' }],',
      '      adresse: 56,',
      '      belege: [{ adresse: 56, bereich: \'I/O-Register\', name: \'PORTB\' }]',
      '    });',
      '  },',
      '  start: BAUTEIL.start,',
      '  schritt: BAUTEIL.schritt,',
      '  notizen: \'Register, I/O und SRAM des ATmega16 in einem Raum (Datenblatt, Memory Map). Die Marke steht auf\' +',
      '    \'PORTB: Datenadresse 0x0038, I/O-Adresse 0x18 - derselbe Ort, zwei Namen. Adresse ziehen.\'',
      '}'
    ].join('\n')
  });

  /* /bauteil:speicherkarte */

  /* bauteil:sql */

  /* Eine SELECT-Abfrage auf kleinen Tabellen, Klausel fuer Klausel
     gerechnet (Nutzer, 5. Dezember 2026: „bau ein sql bauteil“ - im
     DQL-Messlauf baute Codex Knoepfe mit fest hinterlegten Ergebnissen,
     Claude Code rechnete selbst). Das Ergebnis kommt immer aus der Tabelle,
     nie vom Modell; NULL nach der dreiwertigen Logik von SQL. Nur SELECT
     auf einer Tabelle - kein JOIN, keine Unterabfrage, nichts, was aendert. */

  var SQL_WORT = ['SELECT', 'DISTINCT', 'FROM', 'WHERE', 'GROUP', 'BY', 'HAVING', 'ORDER', 'ASC', 'DESC',
                  'LIMIT', 'AND', 'OR', 'NOT', 'LIKE', 'IN', 'BETWEEN', 'IS', 'NULL', 'AS', 'JOIN',
                  'COUNT', 'SUM', 'AVG', 'MIN', 'MAX'];
  var SQL_AGG = ['COUNT', 'SUM', 'AVG', 'MIN', 'MAX'];

  function sqlFehler(text) { var e = new Error(text); e.sql = true; return e; }

  function sqlZerlegen(text) {
    var t = [], i = 0, s = String(text);
    if (s.length > 600) throw sqlFehler('die Abfrage ist länger als 600 Zeichen');
    while (i < s.length) {
      var c = s[i];
      if (/\s/.test(c)) { i++; continue; }
      if (c === '-' && s[i + 1] === '-') throw sqlFehler('Kommentare (--) gehen nicht');
      if (c === "'") {
        var j = i + 1, w = '';
        while (j < s.length) {
          if (s[j] === "'" && s[j + 1] === "'") { w += "'"; j += 2; continue; }
          if (s[j] === "'") break;
          w += s[j]; j++;
        }
        if (j >= s.length) throw sqlFehler('eine Zeichenkette ist nicht geschlossen');
        t.push({ art: 'text', w: w }); i = j + 1; continue;
      }
      var m = /^\d+(\.\d+)?/.exec(s.slice(i, i + 40));
      if (m) { t.push({ art: 'zahl', w: parseFloat(m[0]) }); i += m[0].length; continue; }
      m = /^[A-Za-z_À-ɏ][A-Za-z0-9_À-ɏ]*/.exec(s.slice(i, i + 80));
      if (m) {
        var gross = m[0].toUpperCase();
        t.push(SQL_WORT.indexOf(gross) >= 0 ? { art: 'wort', w: gross } : { art: 'name', w: m[0] });
        i += m[0].length; continue;
      }
      if (c === '"') {
        var k = s.indexOf('"', i + 1);
        if (k < 0) throw sqlFehler('ein Name in "…" ist nicht geschlossen');
        t.push({ art: 'name', w: s.slice(i + 1, k) }); i = k + 1; continue;
      }
      m = /^(<=|>=|<>|!=|=|<|>|\(|\)|,|\*|;|-)/.exec(s.slice(i, i + 2));
      if (m) { t.push({ art: 'zeichen', w: m[0] }); i += m[0].length; continue; }
      throw sqlFehler('unbekanntes Zeichen „' + c + '“');
    }
    return t;
  }

  /** Die Teilmenge: SELECT [DISTINCT] … FROM t [WHERE] [GROUP BY] [HAVING]
      [ORDER BY] [LIMIT]. Liefert einen Baum oder wirft mit einem Satz. */
  function sqlLesen(text) {
    var t = sqlZerlegen(text), p = 0, tiefe = 0;
    function sieh(w) { return t[p] && (t[p].art === 'wort' || t[p].art === 'zeichen') && t[p].w === w; }
    function nimm(w) { if (sieh(w)) { p++; return true; } return false; }
    function muss(w, was) {
      if (!nimm(w)) throw sqlFehler('erwartet ' + (was || w) + (t[p] ? ' vor „' + t[p].w + '“' : ' am Ende'));
    }
    function name() {
      if (!t[p] || t[p].art !== 'name') throw sqlFehler('erwartet einen Namen' + (t[p] ? ' statt „' + t[p].w + '“' : ''));
      return t[p++].w;
    }
    function wert() {
      var x = t[p];
      if (!x) throw sqlFehler('die Abfrage endet zu früh');
      if (x.art === 'zahl' || x.art === 'text') { p++; return { art: 'wert', w: x.w }; }
      if (x.art === 'zeichen' && x.w === '-' && t[p + 1] && t[p + 1].art === 'zahl') { p += 2; return { art: 'wert', w: -t[p - 1].w }; }
      if (sieh('NULL')) { p++; return { art: 'wert', w: null }; }
      if (x.art === 'wort' && SQL_AGG.indexOf(x.w) >= 0) {
        p++; muss('(');
        var a = { art: 'agg', f: x.w, spalte: null, distinct: false };
        if (nimm('*')) { if (x.w !== 'COUNT') throw sqlFehler(x.w + '(*) gibt es nicht - nur COUNT(*)'); }
        else { a.distinct = nimm('DISTINCT'); a.spalte = name(); }
        muss(')');
        return a;
      }
      if (x.art === 'name') { p++; return { art: 'spalte', name: x.w }; }
      throw sqlFehler('unerwartet: „' + x.w + '“');
    }
    function praedikat() {
      if (nimm('(')) {
        if (++tiefe > 20) throw sqlFehler('zu tief geklammert');
        var e = oder(); muss(')'); tiefe--; return e;
      }
      var l = wert();
      var nicht = false;
      if (nimm('IS')) { var n = nimm('NOT'); muss('NULL'); return { art: 'istnull', w: l, nicht: n }; }
      if (nimm('NOT')) nicht = true;
      if (nimm('LIKE')) {
        var m = wert();
        if (m.art !== 'wert' || typeof m.w !== 'string') throw sqlFehler('nach LIKE steht ein Muster in \'…\'');
        return { art: 'like', w: l, muster: m.w, nicht: nicht };
      }
      if (nimm('IN')) {
        muss('(');
        var liste = [wert()];
        while (nimm(',')) liste.push(wert());
        muss(')');
        liste.forEach(function (x) { if (x.art !== 'wert') throw sqlFehler('in IN (…) stehen nur Werte'); });
        return { art: 'in', w: l, liste: liste.map(function (x) { return x.w; }), nicht: nicht };
      }
      if (nimm('BETWEEN')) {
        var a = wert(); muss('AND', 'AND in BETWEEN'); var b = wert();
        return { art: 'zwischen', w: l, a: a, b: b, nicht: nicht };
      }
      if (nicht) throw sqlFehler('nach NOT erwartet LIKE, IN oder BETWEEN');
      var op = t[p] && t[p].art === 'zeichen' && ['=', '<>', '!=', '<', '<=', '>', '>='].indexOf(t[p].w) >= 0 ? t[p++].w : null;
      if (!op) throw sqlFehler('erwartet einen Vergleich (=, <>, <, >, LIKE, IN, BETWEEN, IS NULL)' + (t[p] ? ' vor „' + t[p].w + '“' : ''));
      return { art: 'vergleich', op: op === '!=' ? '<>' : op, l: l, r: wert() };
    }
    function nicht() {
      if (!nimm('NOT')) return praedikat();
      if (++tiefe > 20) throw sqlFehler('zu viele NOT');
      var e = { art: 'nicht', e: nicht() };
      tiefe--;
      return e;
    }
    function und() { var e = nicht(); while (nimm('AND')) e = { art: 'und', l: e, r: nicht() }; return e; }
    function oder() { var e = und(); while (nimm('OR')) e = { art: 'oder', l: e, r: und() }; return e; }

    var q = { distinct: false, auswahl: [], tabelle: null, wo: null, gruppe: [], haben: null, ordnung: [], grenze: null };
    muss('SELECT');
    q.distinct = nimm('DISTINCT');
    do {
      if (nimm('*')) { q.auswahl.push({ stern: true }); continue; }
      var a0 = p, w = wert();
      var titel = t.slice(a0, p).map(function (x) {
        return x.art === 'text' ? "'" + x.w + "'" : String(x.w);
      }).join('');
      var alias = null;
      if (nimm('AS')) alias = name();
      else if (t[p] && t[p].art === 'name') alias = name();
      q.auswahl.push({ w: w, titel: alias || titel });
    } while (nimm(','));
    muss('FROM');
    q.tabelle = name();
    if (sieh('JOIN') || sieh(',')) throw sqlFehler('nur eine Tabelle - kein JOIN');
    if (nimm('WHERE')) q.wo = oder();
    if (nimm('GROUP')) { muss('BY', 'BY nach GROUP'); do { q.gruppe.push(name()); } while (nimm(',')); }
    if (nimm('HAVING')) { if (!q.gruppe.length) throw sqlFehler('HAVING nur mit GROUP BY'); q.haben = oder(); }
    if (nimm('ORDER')) {
      muss('BY', 'BY nach ORDER');
      do {
        var o = wert();
        var ab = false;
        if (nimm('DESC')) ab = true; else nimm('ASC');
        q.ordnung.push({ w: o, ab: ab });
      } while (nimm(','));
    }
    if (nimm('LIMIT')) {
      if (!t[p] || t[p].art !== 'zahl' || t[p].w % 1) throw sqlFehler('nach LIMIT eine ganze Zahl');
      q.grenze = t[p++].w;
    }
    nimm(';');
    if (p < t.length) {
      throw sqlFehler('das kann das Bauteil nicht: „' + t[p].w + '“ (nur SELECT … FROM … WHERE … GROUP BY … ' +
                      'HAVING … ORDER BY … LIMIT)');
    }
    return q;
  }

  function sqlIstZahl(v) { return typeof v === 'number' && isFinite(v); }

  function sqlVergleich(a, b) {
    if (sqlIstZahl(a) && sqlIstZahl(b)) return a < b ? -1 : a > b ? 1 : 0;
    a = String(a); b = String(b);
    return a < b ? -1 : a > b ? 1 : 0;
  }

  function sqlNicht(x) { return x === null ? null : !x; }
  function sqlUnd(a, b) { return a === false || b === false ? false : (a === null || b === null ? null : true); }
  function sqlOder(a, b) { return a === true || b === true ? true : (a === null || b === null ? null : false); }

  /** Die Spalte einer Tabelle zu einem Namen - Gross/Klein egal. */
  function sqlSpalte(tab, name) {
    var n = String(name).toLowerCase();
    for (var i = 0; i < tab.spalten.length; i++) if (tab.spalten[i].toLowerCase() === n) return i;
    return -1;
  }

  function sqlAggregat(a, tab, zeilen) {
    var i = a.spalte === null ? -1 : sqlSpalte(tab, a.spalte);
    if (a.spalte !== null && i < 0) throw sqlFehler('Spalte „' + a.spalte + '“ gibt es nicht');
    if (a.f === 'COUNT' && a.spalte === null) return zeilen.length;
    var w = zeilen.map(function (z) { return z[i]; }).filter(function (v) { return v !== null; });
    if (a.distinct) {
      var gesehen = {};
      w = w.filter(function (v) { var k = typeof v + ':' + v; if (gesehen[k]) return false; gesehen[k] = true; return true; });
    }
    if (a.f === 'COUNT') return w.length;
    if (!w.length) return null;
    if (a.f === 'MIN' || a.f === 'MAX') {
      return w.reduce(function (m, v) { var c = sqlVergleich(v, m); return (a.f === 'MIN' ? c < 0 : c > 0) ? v : m; });
    }
    var zahlen = w.map(function (v) { return typeof v === 'number' ? v : parseFloat(v); }).filter(isFinite);
    var s = zahlen.reduce(function (x, y) { return x + y; }, 0);
    if (!zahlen.length) return null;
    return a.f === 'SUM' ? s : s / zahlen.length;
  }

  /** Ein Ausdruck fuer eine Zeile (oder eine Gruppe: gruppe gesetzt). */
  function sqlWert(x, tab, zeile, gruppe) {
    if (x.art === 'wert') return x.w;
    if (x.art === 'agg') {
      if (!gruppe) throw sqlFehler(x.f + '(…) geht nicht in WHERE - dafür HAVING');
      return sqlAggregat(x, tab, gruppe);
    }
    var i = sqlSpalte(tab, x.name);
    if (i < 0) throw sqlFehler('Spalte „' + x.name + '“ gibt es nicht in ' + tab.name);
    return zeile[i];
  }

  function sqlLikeRegex(muster, grossKlein) {
    var r = '^' + muster.split('').map(function (c) {
      return c === '%' ? '[\\s\\S]*' : c === '_' ? '[\\s\\S]' : c.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    }).join('') + '$';
    return new RegExp(r, grossKlein ? '' : 'i');
  }

  /** Wahr, falsch oder null (unbekannt) - die dreiwertige Logik von SQL. */
  function sqlBedingung(e, tab, zeile, gruppe, dialekt) {
    var W = function (x) { return sqlWert(x, tab, zeile, gruppe); };
    var B = function (x) { return sqlBedingung(x, tab, zeile, gruppe, dialekt); };
    var r;
    switch (e.art) {
      case 'und': return sqlUnd(B(e.l), B(e.r));
      case 'oder': return sqlOder(B(e.l), B(e.r));
      case 'nicht': return sqlNicht(B(e.e));
      case 'istnull': r = W(e.w) === null; return e.nicht ? !r : r;
      case 'vergleich':
        var a = W(e.l), b = W(e.r);
        if (a === null || b === null) return null;
        var c = sqlVergleich(a, b);
        return { '=': c === 0, '<>': c !== 0, '<': c < 0, '<=': c <= 0, '>': c > 0, '>=': c >= 0 }[e.op];
      case 'like':
        var v = W(e.w);
        if (v === null) return null;
        r = sqlLikeRegex(e.muster, dialekt === 'postgres').test(String(v));
        return e.nicht ? !r : r;
      case 'in':
        var x = W(e.w);
        if (x === null) return null;
        r = e.liste.some(function (y) { return y !== null && sqlVergleich(x, y) === 0; }) ? true
          : (e.liste.indexOf(null) >= 0 ? null : false);
        return e.nicht ? sqlNicht(r) : r;
      case 'zwischen':
        var u = W(e.w), lo = W(e.a), hi = W(e.b);
        r = sqlUnd(u === null || lo === null ? null : sqlVergleich(u, lo) >= 0,
                   u === null || hi === null ? null : sqlVergleich(u, hi) <= 0);
        return e.nicht ? sqlNicht(r) : r;
    }
    throw sqlFehler('unbekannte Bedingung');
  }

  /** Die ganze Abfrage, Phase fuer Phase: wo[i] je Zeile (true/false/null),
      gruppen (Zeilennummern je Gruppe), ergebnis {spalten, zeilen}. */
  function sqlRechnen(o, text) {
    var q = sqlLesen(text);
    var tab = null;
    o.tabellen.forEach(function (t) { if (t.name.toLowerCase() === q.tabelle.toLowerCase()) tab = t; });
    if (!tab) throw sqlFehler('Tabelle „' + q.tabelle + '“ gibt es nicht');
    var alle = tab.zeilen;
    var wo = alle.map(function (z) { return q.wo ? sqlBedingung(q.wo, tab, z, null, o.dialekt) : true; });
    var behalten = [];
    wo.forEach(function (w, i) { if (w === true) behalten.push(i); });
    var mitAgg = q.auswahl.some(function (s) { return s.w && s.w.art === 'agg'; }) ||
      q.ordnung.some(function (s) { return s.w.art === 'agg'; });
    var gruppen = null;
    if (q.gruppe.length || mitAgg) {
      var idx = q.gruppe.map(function (g) {
        var i = sqlSpalte(tab, g);
        if (i < 0) throw sqlFehler('GROUP BY: Spalte „' + g + '“ gibt es nicht');
        return i;
      });
      var schl = {};
      gruppen = [];
      behalten.forEach(function (zi) {
        var k = JSON.stringify(idx.map(function (i) { return alle[zi][i]; }));
        if (!Object.prototype.hasOwnProperty.call(schl, k)) { schl[k] = gruppen.length; gruppen.push([]); }
        gruppen[schl[k]].push(zi);
      });
      if (!q.gruppe.length && !gruppen.length) gruppen.push([]);    // COUNT(*) ohne Zeilen ist 0
      q.auswahl.forEach(function (s) {
        if (s.stern) throw sqlFehler('* zusammen mit GROUP BY oder einer Aggregatfunktion geht nicht');
        if (s.w.art === 'spalte' && idx.indexOf(sqlSpalte(tab, s.w.name)) < 0) {
          throw sqlFehler('„' + s.w.name + '“ steht weder in GROUP BY noch in einer Aggregatfunktion');
        }
      });
    }
    var leer = tab.spalten.map(function () { return null; });
    var einheiten = gruppen ? gruppen.map(function (g) {
      return { zeile: g.length ? alle[g[0]] : leer, gruppe: g.map(function (i) { return alle[i]; }), quelle: g };
    }) : behalten.map(function (i) { return { zeile: alle[i], gruppe: null, quelle: [i] }; });
    if (q.haben) {
      einheiten = einheiten.filter(function (e) { return sqlBedingung(q.haben, tab, e.zeile, e.gruppe, o.dialekt) === true; });
    }
    var spalten = [];
    q.auswahl.forEach(function (s) {
      if (s.stern) tab.spalten.forEach(function (n) { spalten.push(n); });
      else spalten.push(s.titel);
    });
    var zeilen = einheiten.map(function (e, i) {
      var z = [];
      q.auswahl.forEach(function (s) {
        if (s.stern) e.zeile.forEach(function (v) { z.push(v); });
        else z.push(sqlWert(s.w, tab, e.zeile, e.gruppe));
      });
      return { werte: z, e: e, i: i };
    });
    if (q.ordnung.length) {
      var nullUnten = o.dialekt === 'postgres';
      var schluessel = q.ordnung.map(function (s) {
        // Eine Zahl oder ein Alias meint eine Spalte des Ergebnisses
        if (s.w.art === 'wert' && typeof s.w.w === 'number') {
          if (s.w.w < 1 || s.w.w > spalten.length || s.w.w % 1) throw sqlFehler('ORDER BY ' + s.w.w + ': so eine Spalte hat das Ergebnis nicht');
          return { nr: s.w.w - 1, ab: s.ab };
        }
        if (s.w.art === 'spalte') {
          var a = -1;
          spalten.forEach(function (n, i) { if (a < 0 && n.toLowerCase() === s.w.name.toLowerCase()) a = i; });
          if (a >= 0) return { nr: a, ab: s.ab };
        }
        return { w: s.w, ab: s.ab };
      });
      zeilen.sort(function (x, y) {
        for (var k = 0; k < schluessel.length; k++) {
          var s = schluessel[k];
          var a = s.nr !== undefined ? x.werte[s.nr] : sqlWert(s.w, tab, x.e.zeile, x.e.gruppe);
          var b = s.nr !== undefined ? y.werte[s.nr] : sqlWert(s.w, tab, y.e.zeile, y.e.gruppe);
          if (a === null && b === null) continue;
          // SQLite: NULL zuerst bei aufsteigend; PostgreSQL: zuletzt
          if (a === null || b === null) return ((a === null) === nullUnten ? 1 : -1) * (s.ab ? -1 : 1);
          var c = sqlVergleich(a, b);
          if (c) return s.ab ? -c : c;
        }
        return x.i - y.i;
      });
    }
    var werte = zeilen.map(function (z) { return z.werte; });
    var quellen = zeilen.map(function (z) { return z.e.quelle; });
    if (q.distinct) {
      var gesehen = {};
      var w2 = [], q2 = [];
      werte.forEach(function (z, i) {
        var k = JSON.stringify(z);
        if (Object.prototype.hasOwnProperty.call(gesehen, k)) { q2[gesehen[k]] = q2[gesehen[k]].concat(quellen[i]); return; }
        gesehen[k] = w2.length; w2.push(z); q2.push(quellen[i]);
      });
      werte = w2; quellen = q2;
    }
    if (q.grenze !== null) { werte = werte.slice(0, q.grenze); quellen = quellen.slice(0, q.grenze); }
    var imErgebnis = {};
    quellen.forEach(function (qs) { qs.forEach(function (i) { imErgebnis[i] = true; }); });
    return { q: q, tab: tab, wo: wo, gruppen: q.gruppe.length ? gruppen : null, spalten: spalten,
             zeilen: werte, quellen: quellen, imErgebnis: imErgebnis };
  }

  /** Die Phasen einer Abfrage - so viele Schritte zeigt sie. */
  function sqlPhasen(q) {
    var p = [];
    if (q.wo) p.push('wo');
    if (q.gruppe.length) p.push('gruppe');
    p.push('ergebnis');
    return p;
  }

  function sqlZelle(v) {
    if (v === null) return '<i class="bt-sql-null">NULL</i>';
    if (typeof v === 'number' && v % 1) return esc(String(Math.round(v * 100) / 100));
    return esc(String(v));
  }

  function sqlCode(text, phase) {
    // Die Klausel der Phase leuchtet; der Text bleibt, wie er im Material steht
    var marke = { wo: /\bWHERE\b[\s\S]*?(?=\bGROUP\b|\bHAVING\b|\bORDER\b|\bLIMIT\b|;|$)/i,
                  gruppe: /\bGROUP\s+BY\b[\s\S]*?(?=\bHAVING\b|\bORDER\b|\bLIMIT\b|;|$)/i }[phase];
    var s = String(text).trim();
    if (!marke) return esc(s);
    var m = marke.exec(s);
    if (!m) return esc(s);
    return esc(s.slice(0, m.index)) + '<mark class="bt-sql-hier">' + esc(m[0]) + '</mark>' +
      esc(s.slice(m.index + m[0].length));
  }

  function sqlZeichnen(o) {
    var t = ['<div class="bt-sql-code" data-bt-teil="code"></div>',
             '<div class="bt-sql-flaeche">',
             '<div class="bt-sql-seite"><div class="bt-sql-kopf" data-bt-teil="quellkopf"></div>',
             '<div data-bt-teil="quelle"></div></div>',
             '<div class="bt-sql-pfeil" aria-hidden="true">→</div>',
             '<div class="bt-sql-seite"><div class="bt-sql-kopf" data-bt-teil="ergebniskopf"></div>',
             '<div data-bt-teil="ergebnis"></div></div>',
             '</div>',
             '<div class="bt-unten"><div class="bt-zs-text" data-bt-teil="text"></div>',
             '<div class="bt-urteil" data-bt-teil="zahl"></div></div>'];
    if (o.bedienung && o.abfragen.length > 1) {
      t.push('<div class="bt-bedienung bt-sql-wahl kein-klick" data-bt-teil="bedienung"></div>');
    }
    return t.join('');
  }

  function sqlStand(w, o, n, spiel) {
    var frei = spiel.wahl !== undefined && spiel.wahl !== null;
    var ai = frei ? spiel.wahl : 0;
    var a = o.abfragen[ai];
    var r = sqlRechnen(o, a.sql);
    var phasen = sqlPhasen(r.q);
    // Ohne Wahl zeigt Schritt n die ersten n Phasen; gewaehlt: alles
    var k = frei ? phasen.length : Math.min(n, phasen.length);
    var jetzt = k ? phasen[k - 1] : 'von';
    var zeigeWo = phasen.indexOf('wo') >= 0 && phasen.indexOf('wo') < k;
    var zeigeGruppe = phasen.indexOf('gruppe') >= 0 && phasen.indexOf('gruppe') < k;
    var fertig = k === phasen.length;
    teil(w, 'code').innerHTML = (a.titel ? '<span class="bt-sql-titel">' + esc(a.titel) + '</span>' : '') +
      '<code>' + sqlCode(a.sql, jetzt) + '</code>';

    // Die Quelltabelle - je Zeile, was WHERE sagt, und die Gruppe
    var gruppeVon = {};
    if (zeigeGruppe && r.gruppen) r.gruppen.forEach(function (g, gi) { g.forEach(function (zi) { gruppeVon[zi] = gi; }); });
    var tab = r.tab;
    var h = ['<table class="bt-sql-tabelle"><thead><tr>'];
    tab.spalten.forEach(function (s) { h.push('<th>' + esc(s) + '</th>'); });
    if (zeigeWo) h.push('<th class="bt-sql-wo">WHERE</th>');
    h.push('</tr></thead><tbody>');
    tab.zeilen.forEach(function (z, i) {
      var cls = [];
      if (zeigeWo && r.wo[i] !== true) cls.push('bt-sql-raus');
      if (gruppeVon[i] !== undefined) cls.push('bt-sql-g' + (gruppeVon[i] % 4));
      else if (fertig && r.imErgebnis[i]) cls.push('bt-sql-drin');
      h.push('<tr' + (cls.length ? ' class="' + cls.join(' ') + '"' : '') + '>');
      z.forEach(function (v) { h.push('<td>' + sqlZelle(v) + '</td>'); });
      if (zeigeWo) {
        h.push('<td class="bt-sql-wo">' + (r.wo[i] === true ? '<b class="bt-sql-ja">wahr</b>'
          : r.wo[i] === false ? '<span class="bt-sql-nein">falsch</span>' : '<span class="bt-sql-unb">unbekannt</span>') + '</td>');
      }
      h.push('</tr>');
    });
    h.push('</tbody></table>');
    teil(w, 'quelle').innerHTML = h.join('');
    teil(w, 'quellkopf').textContent = tab.name + ' · ' + tab.zeilen.length + (tab.zeilen.length === 1 ? ' Zeile' : ' Zeilen');

    // Das Ergebnis - erst, wenn die letzte Phase dran ist
    var e = teil(w, 'ergebnis');
    var ek = teil(w, 'ergebniskopf');
    if (!fertig) {
      e.innerHTML = '<div class="bt-sql-leer">' + (jetzt === 'von' ? 'FROM ' + esc(tab.name) + ': alle Zeilen'
        : jetzt === 'wo' ? 'WHERE behält nur, was wahr ist' : 'GROUP BY fasst gleiche Werte zusammen') + '</div>';
      ek.textContent = 'Ergebnis';
    } else {
      var g = ['<table class="bt-sql-tabelle bt-sql-ergebnis"><thead><tr>'];
      r.spalten.forEach(function (s) { g.push('<th>' + esc(s) + '</th>'); });
      g.push('</tr></thead><tbody>');
      r.zeilen.forEach(function (z, zi) {
        // Gruppiert: die Ergebniszeile in der Farbe ihrer Gruppe - so sieht man, woher sie kommt
        var gi = r.gruppen && r.quellen[zi].length ? gruppeVon[r.quellen[zi][0]] : undefined;
        g.push(gi !== undefined ? '<tr class="bt-sql-g' + (gi % 4) + '">' : '<tr>');
        z.forEach(function (v) { g.push('<td>' + sqlZelle(v) + '</td>'); });
        g.push('</tr>');
      });
      if (!r.zeilen.length) g.push('<tr><td colspan="' + r.spalten.length + '" class="bt-sql-null">keine Zeile</td></tr>');
      g.push('</tbody></table>');
      e.innerHTML = g.join('');
      ek.textContent = 'Ergebnis · ' + r.zeilen.length + (r.zeilen.length === 1 ? ' Zeile' : ' Zeilen');
    }
    var unb = r.wo.filter(function (x) { return x === null; }).length;
    teil(w, 'text').innerHTML = !k ? 'FROM ' + esc(tab.name) + ' - die Abfrage beginnt mit allen Zeilen.'
      : jetzt === 'wo' ? 'WHERE prüft jede Zeile einzeln. Nur „wahr“ kommt weiter' +
        (unb ? ' - „unbekannt“ (ein Vergleich mit NULL) fällt heraus wie „falsch“.' : '.')
      : jetzt === 'gruppe' ? 'GROUP BY: gleiche Farbe, gleiche Gruppe - je Gruppe eine Ergebniszeile.'
      : (a.text ? esc(a.text) : '');
    var zahl = teil(w, 'zahl');
    zahl.className = 'bt-urteil';
    var nachWo = r.wo.filter(function (x) { return x === true; }).length;
    zahl.textContent = !fertig ? '' : r.gruppen
      ? nachWo + (nachWo === 1 ? ' Zeile → ' : ' Zeilen → ') + r.gruppen.length + (r.gruppen.length === 1 ? ' Gruppe' : ' Gruppen') +
        (r.zeilen.length !== r.gruppen.length ? ' → ' + r.zeilen.length + ' im Ergebnis' : '')
      : r.zeilen.length + ' von ' + tab.zeilen.length + ' Zeilen';
    var box = teil(w, 'bedienung');
    if (box) Array.prototype.forEach.call(box.querySelectorAll('button[data-bt-abfrage]'), function (b) {
      b.setAttribute('aria-pressed', String(frei && +b.getAttribute('data-bt-abfrage') === ai));
    });
  }

  function sqlBedienen(w, o, spiel, neu) {
    var box = teil(w, 'bedienung');
    if (!box) return null;
    box.innerHTML = '';
    var t = document.createElement('span');
    t.className = 'bt-bandtext';
    t.textContent = 'Abfrage:';
    box.appendChild(t);
    o.abfragen.forEach(function (a, i) {
      var b = document.createElement('button');
      b.type = 'button';
      b.setAttribute('data-bt-abfrage', String(i));
      b.textContent = a.titel || ('#' + (i + 1));
      b.title = a.sql;
      b.addEventListener('click', function (ev) { ev.stopPropagation(); spiel.wahl = i; neu(); });
      box.appendChild(b);
    });
    var z = document.createElement('button');
    z.type = 'button';
    z.textContent = '↺';
    z.title = 'zurück zum Schritt der Folie';
    z.addEventListener('click', function (ev) { ev.stopPropagation(); spiel.wahl = null; neu(); });
    box.appendChild(z);
    return function () { box.innerHTML = ''; };
  }

  var SQL_WERT = { type: ['string', 'number', 'null'], description: 'Text, Zahl oder null für NULL' };

  definiere('sql', {
    fassung: 1,
    beschreibung: {
      zweck: 'Eine oder mehrere SELECT-Abfragen auf einer kleinen Tabelle, gerechnet vom Bauteil: ' +
        'Klick für Klick FROM (alle Zeilen), WHERE (je Zeile wahr/falsch/unbekannt, was herausfällt, ' +
        'wird grau), GROUP BY (Gruppen in Farben), dann das Ergebnis mit „n von m Zeilen“. NULL nach ' +
        'der dreiwertigen Logik von SQL. Das Ergebnis steht nie im Folientext - es kommt aus der Tabelle. ' +
        'Die Tabelle braucht auch Zeilen, die herausfallen (bei NULL: Zeilen mit und ohne NULL) - ' +
        'nur die Trefferzeilen zu nehmen, zeigt „1 von 1“ und erklärt nichts.',
      passt: 'SELECT, WHERE mit =, <>, <, >, LIKE, IN, BETWEEN, IS NULL, AND/OR/NOT, Aggregatfunktionen ' +
        '(COUNT, SUM, AVG, MIN, MAX), GROUP BY, HAVING, ORDER BY, LIMIT, DISTINCT - DQL im Unterricht, ' +
        'Fallen mit NULL, der Unterschied WHERE/HAVING.',
      passtNicht: 'JOIN und mehrere Tabellen in einer Abfrage, Unterabfragen, INSERT/UPDATE/DELETE, ' +
        'Rechnungen im SELECT (a + b), Tabellen über 12 Zeilen oder 8 Spalten - dann einen Ausschnitt ' +
        'aus dem Material nehmen und es sagen.',
      schritte: 'ein Klick je Klausel der ersten Abfrage (WHERE, GROUP BY, dann das Ergebnis); ' +
        'die Engine zählt sie selbst - setze kein `schritte:`.',
      bedienung: 'mit mehreren `abfragen` wählt das Publikum eine per Knopf und sieht sofort, welche ' +
        'Zeilen bleiben und was herauskommt - ideal für „was ändert sich, wenn …“: dieselbe Tabelle, ' +
        'Bedingungen nebeneinander (= NULL gegen IS NULL, AND gegen OR, WHERE gegen HAVING).'
    },
    optionen: {
      required: ['tabellen', 'abfragen'],
      properties: {
        tabellen: { type: 'array', minItems: 1, maxItems: 3,
          description: 'aus dem Material; Werte so, wie sie in der Datenbank stehen',
          items: { type: 'object', required: ['name', 'spalten', 'zeilen'], additionalProperties: false, properties: {
            name: { type: 'string', minLength: 1, maxLength: 30 },
            spalten: { type: 'array', minItems: 1, maxItems: 8, items: { type: 'string', minLength: 1, maxLength: 24 } },
            zeilen: { type: 'array', minItems: 0, maxItems: 12, items: { type: 'array', maxItems: 8, items: SQL_WERT } }
          } } },
        abfragen: { type: 'array', minItems: 1, maxItems: 6,
          description: 'die erste zeigt die Folie Klick für Klick; die übrigen wählt das Publikum',
          items: { type: 'object', required: ['sql'], additionalProperties: false, properties: {
            sql: { type: 'string', minLength: 8, maxLength: 600 },
            titel: { type: 'string', maxLength: 24, description: 'kurz, auf dem Knopf - etwa "= NULL" oder "IS NULL"' },
            text: { type: 'string', maxLength: 160, description: 'ein Satz unter dem Ergebnis' }
          } } },
        dialekt: { type: 'string', enum: ['sqlite', 'postgres'], 'default': 'sqlite',
          description: 'sqlite: LIKE ohne Groß/Klein, NULL zuerst beim Sortieren; postgres: LIKE mit Groß/Klein, NULL zuletzt' },
        bedienung: { type: 'boolean', 'default': true },
        belege: { type: 'array', maxItems: 6,
          description: 'Ergebnisse aus dem Material: das Bauteil rechnet nach und meldet, wenn eines nicht stimmt',
          items: { type: 'object', required: ['abfrage'], additionalProperties: false, properties: {
            abfrage: { type: 'integer', minimum: 1, maximum: 6, description: 'Nummer in abfragen, ab 1' },
            zeilen: { type: 'integer', minimum: 0, maximum: 12, description: 'so viele Zeilen hat das Ergebnis' },
            ergebnis: { type: 'array', maxItems: 12, description: 'das ganze Ergebnis, Zeile für Zeile',
              items: { type: 'array', maxItems: 8, items: SQL_WERT } }
          } } },
        ab: AB_SCHEMA
      }
    },
    pruefe: function (o) {
      var f = [];
      var namen = Object.create(null);
      o.tabellen.forEach(function (t) {
        if (namen[t.name.toLowerCase()]) f.push('Tabelle „' + t.name + '“ steht doppelt');
        namen[t.name.toLowerCase()] = true;
        var sp = Object.create(null);
        t.spalten.forEach(function (s) {
          if (!/^[A-Za-z_À-ɏ][A-Za-z0-9_À-ɏ]*$/.test(s)) {
            f.push('Tabelle „' + t.name + '“: Spalte „' + s + '“ - nur Buchstaben, Ziffern, _');
          }
          if (sp[s.toLowerCase()]) f.push('Tabelle „' + t.name + '“: Spalte „' + s + '“ steht doppelt');
          sp[s.toLowerCase()] = true;
        });
        t.zeilen.forEach(function (z, zi) {
          if (z.length !== t.spalten.length) {
            f.push('Tabelle „' + t.name + '“, Zeile ' + (zi + 1) + ': ' + z.length + ' Werte für ' +
                   t.spalten.length + ' Spalten');
          }
          z.forEach(function (v) {
            if (typeof v === 'number' && !isFinite(v)) f.push('Tabelle „' + t.name + '“, Zeile ' + (zi + 1) + ': keine endliche Zahl');
            if (typeof v === 'string' && v.length > 40) f.push('Tabelle „' + t.name + '“, Zeile ' + (zi + 1) + ': ein Wert ist länger als 40 Zeichen');
          });
        });
      });
      if (f.length) return f;
      var ergebnisse = o.abfragen.map(function (a, i) {
        try { return sqlRechnen(o, a.sql); }
        catch (e) { f.push('Abfrage ' + (i + 1) + ': ' + (e.sql ? e.message : 'nicht gerechnet (' + e.message + ')')); return null; }
      });
      (o.belege || []).forEach(function (b) {
        if (b.abfrage > o.abfragen.length) { f.push('Beleg: Abfrage ' + b.abfrage + ' gibt es nicht'); return; }
        var r = ergebnisse[b.abfrage - 1];
        if (!r) return;
        if (b.zeilen !== undefined && b.zeilen !== r.zeilen.length) {
          f.push('Beleg Abfrage ' + b.abfrage + ': erwartet ' + b.zeilen + ' Zeilen, gerechnet sind es ' + r.zeilen.length);
        }
        if (b.ergebnis) {
          var gleich = b.ergebnis.length === r.zeilen.length && b.ergebnis.every(function (z, i) {
            return z.length === r.zeilen[i].length && z.every(function (v, j) {
              var x = r.zeilen[i][j];
              if (v === null || x === null) return v === x;
              if (typeof v === 'number' && typeof x === 'number') return Math.abs(v - x) <= 0.005 * Math.max(1, Math.abs(x));
              return String(v) === String(x);
            });
          });
          if (!gleich) {
            f.push('Beleg Abfrage ' + b.abfrage + ': das Ergebnis im Material weicht ab - gerechnet: ' +
                   JSON.stringify(r.zeilen).slice(0, 160));
          }
        }
      });
      return f;
    },
    stufen: function (o) { return sqlPhasen(sqlLesen(o.abfragen[0].sql)).length; },
    zeichne: sqlZeichnen,
    spielNeu: function () { return { wahl: null }; },
    stand: sqlStand,
    bedienen: sqlBedienen,
    beispiel: [
      '{',
      '  titel: \'WHERE und NULL\',',
      '  inhalt: function () {',
      '    return BAUTEIL.sql({',
      '      tabellen: [{',
      '        name: \'Mitarbeiter\',',
      '        spalten: [\'id\', \'name\', \'abteilung\', \'gehalt\', \'stadt\'],',
      '        zeilen: [',
      '          [1, \'Max Mustermann\', \'Vertrieb\', 60000, \'Berlin\'],',
      '          [2, \'Anna Schmidt\', \'IT\', 75000, \'München\'],',
      '          [3, \'Peter Huber\', \'Vertrieb\', 62000, \'Berlin\'],',
      '          [4, \'Lena Müller\', \'IT\', 78000, \'Hamburg\'],',
      '          [5, \'Kai Neumann\', \'Logistik\', 52000, null]',
      '        ]',
      '      }],',
      '      abfragen: [',
      '        { titel: \'<> Berlin\', sql: "SELECT name, stadt FROM Mitarbeiter WHERE stadt <> \'Berlin\'",',
      '          text: \'Kai fehlt: stadt ist NULL, der Vergleich ist unbekannt.\' },',
      '        { titel: \'IS NULL\', sql: \'SELECT name FROM Mitarbeiter WHERE stadt IS NULL\' },',
      '        { titel: \'GROUP BY\', sql: \'SELECT abteilung, COUNT(*) AS anzahl, AVG(gehalt) AS schnitt \' +',
      '          \'FROM Mitarbeiter GROUP BY abteilung ORDER BY anzahl DESC\' }',
      '      ],',
      '      belege: [{ abfrage: 1, zeilen: 2 }]',
      '    });',
      '  },',
      '  start: BAUTEIL.start,',
      '  schritt: BAUTEIL.schritt,',
      '  notizen: \'Erst Klick für Klick: FROM, WHERE (Kai ist „unbekannt“), Ergebnis 2 von 5. Dann IS NULL \' +',
      '    \'zeigen: genau Kai. Zum Schluss GROUP BY: drei Gruppen, je eine Zeile.\'',
      '}'
    ].join('\n')
  });

  /* /bauteil:sql */


  return api;
})();
