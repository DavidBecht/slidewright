/* Slidewright - Arbeitsblaetter.
   MIT-Lizenz, (c) 2026 David Bechtold. Siehe LICENSE.

   Ein Arbeitsblatt zu einem Vortrag (Nutzer, 29. November 2026), entworfen
   vom architekt: Das Blatt ist Daten, kein Code. blatt.js im Vortragsordner
   ist immer genau

     /* slidewright:blatt 1 *\/
     BLATT.setze({ … JSON … });

   - die Werkstatt schreibt es so und prueft beim Schreiben, dass dazwischen
   nur JSON steht. Gesetzt wird hier: A4-Seiten, fuenf Aufgabentypen, der
   Seitenumbruch (nie mitten in einer Aufgabe), und aus einer Quelle zwei
   Fassungen - das Blatt und die Loesung.

   Eine Loesung steht nur in Feldern namens „loesung“ und zwischen [[ und ]].
   Sonst nirgends - so laesst sie sich fuer die Schuelerfassung maschinell
   abziehen (ohneLoesung), statt nur ausgeblendet zu werden. Eine Luecke
   behaelt ihre Laenge ([[Takt]] wird [[____]]): Beide Fassungen brechen
   gleich um.

   Kein Netz, kein Zufall, keine Zeitsteuerung. Text ist Text: Der Renderer
   maskiert alles und kennt nur **fett** und `code`. Diese Datei wird nie je
   Vortrag angepasst; veroeffentlichte Felder werden nie umbenannt. */

window.BLATT = (function () {
  'use strict';

  var FASSUNG = 1;
  var TYPEN = ['tabelle', 'reihenfolge', 'luecken', 'auswahl', 'frage'];
  var SOZIAL = { einzel: 'Einzelarbeit', partner: 'Partnerarbeit', gruppe: 'Gruppenarbeit' };
  var GRENZE_JSON = 30000;
  var SEITEN_MAX = 4;

  var api = {};
  var daten = null;
  var loesungZeigen = false;

  /* ------------------------------------------------------------ Werkzeug */

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function istText(x, max) { return typeof x === 'string' && x.length <= max; }

  /** **fett** und `code`, sonst nichts - nach dem Maskieren. */
  function auszeichnen(t) {
    return esc(t).replace(/`([^`\n]{1,200})`/g, '<code>$1</code>')
      .replace(/\*\*([^*\n]{1,200})\*\*/g, '<b>$1</b>');
  }

  /** Ein Text mit Luecken: [[Loesung]] wird eine Linie fester Breite. */
  function mitLuecken(t, loesung) {
    var teile = String(t).split(/(\[\[[^\]\n]{0,400}\]\])/);
    return teile.map(function (s) {
      var m = /^\[\[([^\]\n]{0,400})\]\]$/.exec(s);
      if (!m) return auszeichnen(s);
      var inhalt = m[1];
      var leer = /^_*$/.test(inhalt);
      var laenge = Math.max(4, Array.from(inhalt).length);
      return '<span class="bl-luecke" style="--l:' + laenge + '">' +
        (loesung && !leer ? '<span class="bl-sol">' + esc(inhalt) + '</span>' : '&#8203;') + '</span>';
    }).join('');
  }

  function zahl(x) { return typeof x === 'number' && isFinite(x) && Math.floor(x) === x; }

  /* ------------------------------------------------------------- Pruefen */

  /** Was an einem Blatt nicht stimmt - leer heisst: es laesst sich setzen.
      ohneLoesung: die Schuelerfassung (ohneLoesung) - dann fehlen die
      Loesungen mit Absicht und werden nicht verlangt. */
  api.pruefen = function (b, ohneLoesung) {
    var f = [];
    var luecken = function (t) { return (String(t).match(/\[\[[^\]\n]{0,400}\]\]/g) || []).length; };
    var offen = function (t) {
      var ohne = String(t).replace(/\[\[[^\]\n]{0,400}\]\]/g, '');
      return ohne.indexOf('[[') >= 0 || ohne.indexOf(']]') >= 0;
    };
    // Eine Loesung nur in loesung und [[ ]] - in jedem anderen Text sind [[ ]] verboten
    var ohneLuecke = function (t, wo) {
      if (typeof t === 'string' && (t.indexOf('[[') >= 0 || t.indexOf(']]') >= 0)) {
        f.push(wo + ': [[ ]] gibt es nur in Tabellenzellen, Lückentexten und Fragen');
      }
    };
    if (!b || typeof b !== 'object' || Array.isArray(b)) return ['das Blatt ist kein Objekt'];
    var bekannt = { fassung: 1, kopf: 1, lernziele: 1, wichtig: 1, aufgaben: 1, mitnehmen: 1 };
    // Nur eigene Eintraege: sonst galten __proto__, constructor, toString als
    // bekannt - und __proto__ setzt beim Laden von blatt.js als Objektliteral
    // den Prototyp, das Blatt saehe anders aus als geprueft (sicherheits-pruefer 0.8.0, M1)
    var eigen = function (o, k) { return Object.prototype.hasOwnProperty.call(o, k); };
    Object.keys(b).forEach(function (k) { if (!eigen(bekannt, k)) f.push('unbekanntes Feld „' + k + '“'); });
    if (b.fassung !== FASSUNG) f.push('fassung muss ' + FASSUNG + ' sein');
    var k = b.kopf;
    if (!k || typeof k !== 'object' || !istText(k.titel, 60) || !k.titel.trim()) f.push('kopf.titel fehlt (höchstens 60 Zeichen)');
    else {
      Object.keys(k).forEach(function (x) { if (['kicker', 'titel', 'untertitel'].indexOf(x) < 0) f.push('kopf: unbekanntes Feld „' + x + '“'); });
      if (k.kicker !== undefined && !istText(k.kicker, 60)) f.push('kopf.kicker: höchstens 60 Zeichen');
      if (k.untertitel !== undefined && !istText(k.untertitel, 120)) f.push('kopf.untertitel: höchstens 120 Zeichen');
      ['kicker', 'titel', 'untertitel'].forEach(function (x) { ohneLuecke(k[x], 'kopf.' + x); });
    }
    if (!Array.isArray(b.lernziele) || b.lernziele.length < 1 || b.lernziele.length > 3 ||
        !b.lernziele.every(function (z) { return istText(z, 90) && z.trim(); })) {
      f.push('lernziele: 1 bis 3 Sätze, je höchstens 90 Zeichen');
    } else b.lernziele.forEach(function (z, i) { ohneLuecke(z, 'lernziele[' + i + ']'); });
    if (b.wichtig !== undefined && !istText(b.wichtig, 500)) f.push('wichtig: höchstens 500 Zeichen');
    ohneLuecke(b.wichtig, 'wichtig');
    if (b.mitnehmen !== undefined && (!Array.isArray(b.mitnehmen) || b.mitnehmen.length > 4 ||
        !b.mitnehmen.every(function (z) { return istText(z, 160); }))) {
      f.push('mitnehmen: höchstens 4 Sätze, je höchstens 160 Zeichen');
    } else (b.mitnehmen || []).forEach(function (z, i) { ohneLuecke(z, 'mitnehmen[' + i + ']'); });
    if (!Array.isArray(b.aufgaben) || b.aufgaben.length < 1 || b.aufgaben.length > 8) {
      f.push('aufgaben: 1 bis 8');
      return f;
    }
    b.aufgaben.forEach(function (a, i) {
      var wo = 'Aufgabe ' + (i + 1);
      if (!a || typeof a !== 'object' || Array.isArray(a)) { f.push(wo + ': kein Objekt'); return; }
      if (TYPEN.indexOf(a.typ) < 0) { f.push(wo + ': typ muss einer von ' + TYPEN.join(', ') + ' sein'); return; }
      var felder = { typ: 1, titel: 1, sozialform: 1, minuten: 1, anleitung: 1, quellen: 1, neueSeite: 1 };
      ({ tabelle: ['kopf', 'zeilen'], reihenfolge: ['schritte', 'loesung'], luecken: ['als', 'text', 'woerter'],
         auswahl: ['mehrere', 'optionen'], frage: ['teile'] })[a.typ].forEach(function (x) { felder[x] = 1; });
      Object.keys(a).forEach(function (x) { if (!eigen(felder, x)) f.push(wo + ': unbekanntes Feld „' + x + '“'); });
      if (!istText(a.titel, 60) || !a.titel.trim()) f.push(wo + ': titel fehlt (höchstens 60 Zeichen)');
      ohneLuecke(a.titel, wo + '.titel');
      if (!SOZIAL[a.sozialform]) f.push(wo + ': sozialform muss einzel, partner oder gruppe sein');
      if (!zahl(a.minuten) || a.minuten < 1 || a.minuten > 45) f.push(wo + ': minuten 1 bis 45');
      // Ohne eigene Grenze (Nutzer, 29. November 2026: eine Fallbeschreibung zum
      // Klassenableiten passt nicht in 400 Zeichen) - es zaehlen das ganze Blatt
      // (GRENZE_JSON) und ob die Aufgabe auf eine Seite passt (Befund)
      if (a.anleitung !== undefined && typeof a.anleitung !== 'string') f.push(wo + ': anleitung ist Text');
      ohneLuecke(a.anleitung, wo + '.anleitung');
      if (!Array.isArray(a.quellen) || a.quellen.length < 1 || a.quellen.length > 4 ||
          !a.quellen.every(function (q) { return istText(q, 120) && q.trim(); })) {
        f.push(wo + ': quellen - 1 bis 4, woher die Lösung kommt (Regel 5)');
      } else a.quellen.forEach(function (q, j) { ohneLuecke(q, wo + '.quellen[' + j + ']'); });
      if (a.neueSeite !== undefined && typeof a.neueSeite !== 'boolean') f.push(wo + ': neueSeite ist true oder false');

      if (a.typ === 'tabelle') {
        if (!Array.isArray(a.kopf) || a.kopf.length < 1 || a.kopf.length > 5 ||
            !a.kopf.every(function (x) { return istText(x, 40); })) { f.push(wo + ': kopf - 1 bis 5 Spalten, je höchstens 40 Zeichen'); return; }
        a.kopf.forEach(function (x, j) { ohneLuecke(x, wo + '.kopf[' + j + ']'); });
        if (!Array.isArray(a.zeilen) || a.zeilen.length < 1 || a.zeilen.length > 12) { f.push(wo + ': zeilen - 1 bis 12'); return; }
        var lk = 0;
        a.zeilen.forEach(function (z, r) {
          if (!Array.isArray(z) || z.length !== a.kopf.length) { f.push(wo + ': Zeile ' + (r + 1) + ' braucht ' + a.kopf.length + ' Zellen'); return; }
          z.forEach(function (c, s) {
            if (!istText(c, 200)) f.push(wo + ': Zeile ' + (r + 1) + ', Spalte ' + (s + 1) + ' - Text, höchstens 200 Zeichen');
            else {
              if (offen(c)) f.push(wo + ': Zeile ' + (r + 1) + ', Spalte ' + (s + 1) + ' - [[ ohne ]]');
              lk += luecken(c);
            }
          });
        });
        if (!lk) f.push(wo + ': die Tabelle hat keine Lücke [[…]] zum Ausfüllen');
      } else if (a.typ === 'reihenfolge') {
        if (!Array.isArray(a.schritte) || a.schritte.length < 3 || a.schritte.length > 8 ||
            !a.schritte.every(function (x) { return istText(x, 160) && x.trim(); })) { f.push(wo + ': schritte - 3 bis 8, je höchstens 160 Zeichen'); return; }
        a.schritte.forEach(function (x, j) { ohneLuecke(x, wo + '.schritte[' + j + ']'); });
        var n = a.schritte.length, l = a.loesung;
        if (ohneLoesung && l === undefined) return;
        var perm = Array.isArray(l) && l.length === n && l.every(zahl) &&
          l.slice().sort(function (x, y) { return x - y; }).every(function (x, j) { return x === j + 1; });
        if (!perm) f.push(wo + ': loesung - je Schritt seine richtige Nummer, jede von 1 bis ' + n + ' genau einmal');
        else if (l.every(function (x, j) { return x === j + 1; })) f.push(wo + ': die Schritte stehen schon in der richtigen Reihenfolge');
      } else if (a.typ === 'luecken') {
        if (a.als !== 'text' && a.als !== 'code') f.push(wo + ': als ist text oder code');
        if (!istText(a.text, 2000)) { f.push(wo + ': text - höchstens 2000 Zeichen'); return; }
        var zl = luecken(a.text);
        if (zl < 1 || zl > 12) f.push(wo + ': 1 bis 12 Lücken [[…]], hat ' + zl);
        if (offen(a.text)) f.push(wo + ': [[ ohne ]]');
        if (!ohneLoesung && /\[\[_*\]\]/.test(a.text)) f.push(wo + ': eine Lücke ohne Lösung');
        if (a.woerter !== undefined && (!Array.isArray(a.woerter) || a.woerter.length > 16 ||
            !a.woerter.every(function (x) { return istText(x, 40); }))) f.push(wo + ': woerter - höchstens 16, je höchstens 40 Zeichen');
        (a.woerter || []).forEach(function (x, j) { ohneLuecke(x, wo + '.woerter[' + j + ']'); });
      } else if (a.typ === 'auswahl') {
        if (typeof a.mehrere !== 'boolean') f.push(wo + ': mehrere ist true oder false');
        if (!Array.isArray(a.optionen) || a.optionen.length < 2 || a.optionen.length > 6) { f.push(wo + ': optionen - 2 bis 6'); return; }
        var richtig = 0;
        a.optionen.forEach(function (o, j) {
          if (ohneLoesung && o && istText(o.text, 200) && Object.keys(o).length === 1) return;
          if (!o || !istText(o.text, 200) || typeof o.loesung !== 'boolean' || Object.keys(o).length !== 2) {
            f.push(wo + ': Option ' + (j + 1) + ' braucht genau text und loesung (true/false)');
          } else {
            ohneLuecke(o.text, wo + '.optionen[' + j + ']');
            if (o.loesung) richtig++;
          }
        });
        if (!richtig && !ohneLoesung) f.push(wo + ': keine Option ist richtig');
        if (a.mehrere === false && richtig > 1) f.push(wo + ': mehrere ist false, aber ' + richtig + ' Optionen sind richtig');
      } else if (a.typ === 'frage') {
        if (!Array.isArray(a.teile) || a.teile.length < 1 || a.teile.length > 4) { f.push(wo + ': teile - 1 bis 4'); return; }
        a.teile.forEach(function (t, j) {
          var w2 = wo + ', Teil ' + String.fromCharCode(97 + j);
          if (!t || typeof t.text !== 'string') { f.push(w2 + ': text fehlt'); return; }
          Object.keys(t).forEach(function (x) { if (['text', 'zeilen', 'loesung'].indexOf(x) < 0) f.push(w2 + ': unbekanntes Feld „' + x + '“'); });
          if (offen(t.text)) f.push(w2 + ': [[ ohne ]]');
          if (!zahl(t.zeilen) || t.zeilen < 0 || t.zeilen > 8) f.push(w2 + ': zeilen 0 bis 8');
          if (ohneLoesung && t.loesung === undefined) { /* abgezogen */ }
          else if (!istText(t.loesung, 600)) f.push(w2 + ': loesung - Text, höchstens 600 Zeichen');
          else ohneLuecke(t.loesung, w2 + '.loesung');
          if (t.zeilen === 0 && !luecken(t.text)) f.push(w2 + ': ohne Zeilen braucht der Text eine Lücke [[…]]');
        });
      }
    });
    try {
      if (JSON.stringify(b).length > GRENZE_JSON) f.push('das Blatt ist größer als ' + GRENZE_JSON + ' Zeichen');
    } catch (e) { f.push('das Blatt lässt sich nicht als JSON schreiben'); }
    return f;
  };

  /** Die Schuelerfassung: jede Loesung weg, nicht nur unsichtbar. */
  api.ohneLoesung = function (b) {
    var weg = function (x) {
      if (Array.isArray(x)) return x.map(weg);
      if (x && typeof x === 'object') {
        var o = {};
        Object.keys(x).forEach(function (k) { if (k !== 'loesung') o[k] = weg(x[k]); });
        return o;
      }
      if (typeof x === 'string') {
        return x.replace(/\[\[([^\]\n]{0,400})\]\]/g, function (m, inhalt) {
          return '[[' + new Array(Math.max(4, Array.from(inhalt).length) + 1).join('_') + ']]';
        });
      }
      return x;
    };
    return weg(b);
  };

  /* -------------------------------------------------------------- Setzen */

  function meta(a) {
    return '<div class="bl-meta"><span class="bl-pille">' + esc(SOZIAL[a.sozialform] || '') + '</span>' +
      '<span class="bl-pille">⏱ ' + esc(a.minuten) + ' min</span></div>';
  }

  function quellenZeile(a) {
    return '<div class="bl-quelle">Quelle: ' + (a.quellen || []).map(esc).join(' · ') + '</div>';
  }

  function aufgabeHtml(a, nr, loesung) {
    var t = ['<section class="bl-aufgabe bl-' + a.typ + '" data-nr="' + nr + '">',
      '<div class="bl-aufgabe-kopf"><span class="bl-nr">' + nr + '</span><h2>' + auszeichnen(a.titel) + '</h2>' + meta(a) + '</div>'];
    if (a.anleitung) t.push('<p class="bl-anleitung">' + auszeichnen(a.anleitung) + '</p>');
    if (a.typ === 'tabelle') {
      t.push('<table class="bl-tabelle"><thead><tr>' + a.kopf.map(function (k) { return '<th>' + auszeichnen(k) + '</th>'; }).join('') +
             '</tr></thead><tbody>' + a.zeilen.map(function (z) {
               return '<tr>' + z.map(function (c) { return '<td>' + mitLuecken(c, loesung) + '</td>'; }).join('') + '</tr>';
             }).join('') + '</tbody></table>');
    } else if (a.typ === 'reihenfolge') {
      t.push('<table class="bl-tabelle bl-reihe"><thead><tr><th>Nr.</th><th>Schritt</th></tr></thead><tbody>' +
             a.schritte.map(function (s, i) {
               return '<tr><td class="bl-kaestchen">' + (loesung && a.loesung ? '<span class="bl-sol">' + esc(a.loesung[i]) + '</span>' : '') +
                 '</td><td>' + auszeichnen(s) + '</td></tr>';
             }).join('') + '</tbody></table>');
    } else if (a.typ === 'luecken') {
      if (a.woerter && a.woerter.length) {
        t.push('<div class="bl-woerter">' + a.woerter.map(function (w) { return '<span>' + auszeichnen(w) + '</span>'; }).join('') + '</div>');
      }
      t.push(a.als === 'code'
        ? '<pre class="bl-code">' + mitLuecken(a.text, loesung) + '</pre>'
        : '<p class="bl-lueckentext">' + mitLuecken(a.text, loesung).replace(/\n/g, '<br>') + '</p>');
    } else if (a.typ === 'auswahl') {
      t.push('<p class="bl-hinweis">' + (a.mehrere ? 'Mehrere Antworten können richtig sein.' : 'Genau eine Antwort ist richtig.') + '</p>' +
             '<ul class="bl-optionen">' + a.optionen.map(function (o) {
               var an = loesung && o.loesung;
               return '<li><span class="bl-box' + (an ? ' bl-an' : '') + '">' + (an ? '✕' : '') + '</span>' + auszeichnen(o.text) + '</li>';
             }).join('') + '</ul>');
    } else if (a.typ === 'frage') {
      t.push('<ol class="bl-teile" type="a">' + a.teile.map(function (p) {
        return '<li><p>' + mitLuecken(p.text, loesung) + '</p>' +
          (p.zeilen ? '<div class="bl-zeilen" style="--z:' + p.zeilen + '">' +
            (loesung && typeof p.loesung === 'string' ? '<div class="bl-sol bl-schrift">' + esc(p.loesung) + '</div>' : '') + '</div>'
            : '') +
          '</li>';
      }).join('') + '</ol>');
    }
    t.push(quellenZeile(a));
    t.push('</section>');
    return t.join('');
  }

  /** Die Bloecke in Reihenfolge, als HTML-Text: Kopf, Ziele, Wichtiges, Aufgaben, Mitnehmen. */
  function bloecke(b, loesung) {
    var k = b.kopf || {};
    var aus = [];
    aus.push({ html: '<header class="bl-kopf"><div class="bl-titel">' +
      (k.kicker ? '<div class="bl-kicker">' + esc(k.kicker) + '</div>' : '') + '<h1>' + esc(k.titel) + '</h1>' +
      (k.untertitel ? '<div class="bl-unter">' + esc(k.untertitel) + '</div>' : '') + '</div>' +
      '<div class="bl-name"><div>Name <span></span></div><div>Klasse <span></span></div><div>Datum <span></span></div></div></header>' });
    aus.push({ html: '<div class="bl-ziele">' + (b.lernziele || []).map(function (z, i) {
      return '<div class="bl-ziel"><span class="bl-zielnr">' + (i + 1) + '</span><span>' + auszeichnen(z) + '</span></div>';
    }).join('') + '</div>' });
    if (b.wichtig) aus.push({ html: '<div class="bl-wichtig"><span class="bl-etikett">Das Wichtigste</span>' + auszeichnen(b.wichtig) + '</div>' });
    (b.aufgaben || []).forEach(function (a, i) { aus.push({ html: aufgabeHtml(a, i + 1, loesung), aufgabe: i + 1, neueSeite: !!a.neueSeite }); });
    if (b.mitnehmen && b.mitnehmen.length) {
      aus.push({ html: '<div class="bl-mitnehmen"><span class="bl-etikett">Zum Mitnehmen</span><ul>' +
        b.mitnehmen.map(function (z) { return '<li>' + auszeichnen(z) + '</li>'; }).join('') + '</ul></div>' });
    }
    return aus;
  }

  function seiteNeu(doc, wurzel, b, loesung) {
    var s = doc.createElement('section');
    s.className = 'bl-seite';
    s.innerHTML = (loesung ? '<div class="bl-stempel">Lösung</div>' : '') + '<div class="bl-inhalt"></div>' +
      '<footer class="bl-fuss"><span>' + esc((b.kopf && b.kopf.titel) || '') + '</span><span class="bl-seitenzahl"></span></footer>';
    wurzel.appendChild(s);
    return s;
  }

  /** Setzt ein Blatt in wurzel (ein Element in einem Dokument mit
      arbeitsblatt.css). Liefert den Befund: {seiten, ueberlauf: [Aufgabe],
      zuViel: [Aufgabe, Teil], fehler: [...]}. */
  api.rendern = function (wurzel, b, opt) {
    opt = opt || {};
    var doc = wurzel.ownerDocument;
    var loesung = !!opt.loesung;
    wurzel.innerHTML = '';
    wurzel.classList.toggle('bl-loesungsfassung', loesung);
    var befund = { seiten: 0, ueberlauf: [], zuViel: [], fehler: api.pruefen(b, !loesung) };
    if (befund.fehler.length) {
      wurzel.innerHTML = '<div class="bl-befund"><b>Arbeitsblatt: so lässt es sich nicht setzen</b><br>' +
        befund.fehler.slice(0, 8).map(esc).join('<br>') + '</div>';
      return befund;
    }
    var seite = seiteNeu(doc, wurzel, b, loesung);
    var inhalt = seite.querySelector('.bl-inhalt');
    var leer = true;
    bloecke(b, loesung).forEach(function (bl) {
      if (bl.neueSeite && !leer) {
        seite = seiteNeu(doc, wurzel, b, loesung);
        inhalt = seite.querySelector('.bl-inhalt');
        leer = true;
      }
      var huelle = doc.createElement('div');
      huelle.className = 'bl-block';
      huelle.innerHTML = bl.html;
      inhalt.appendChild(huelle);
      if (inhalt.scrollHeight > inhalt.clientHeight + 1 && !leer) {
        // Passt nicht mehr: auf eine neue Seite - nie mitten in einer Aufgabe
        inhalt.removeChild(huelle);
        seite = seiteNeu(doc, wurzel, b, loesung);
        inhalt = seite.querySelector('.bl-inhalt');
        inhalt.appendChild(huelle);
      }
      if (inhalt.scrollHeight > inhalt.clientHeight + 1 && bl.aufgabe) befund.ueberlauf.push(bl.aufgabe);
      leer = false;
    });
    var seiten = wurzel.querySelectorAll('.bl-seite');
    befund.seiten = seiten.length;
    Array.prototype.forEach.call(seiten, function (s, i) {
      s.querySelector('.bl-seitenzahl').textContent = 'Seite ' + (i + 1) + ' / ' + seiten.length;
    });
    if (seiten.length > SEITEN_MAX) befund.fehler.push('mehr als ' + SEITEN_MAX + ' Seiten (' + seiten.length + ')');
    // Eine Loesung, die nicht in ihre Zeilen passt
    if (loesung) {
      Array.prototype.forEach.call(wurzel.querySelectorAll('.bl-zeilen'), function (z) {
        var sol = z.querySelector('.bl-sol');
        if (sol && sol.scrollHeight > z.clientHeight + 2) {
          var auf = z.closest('.bl-aufgabe');
          befund.zuViel.push(auf ? Number(auf.getAttribute('data-nr')) : 0);
        }
      });
    }
    return befund;
  };

  /* --------------------------------------------------------------- Seite */

  /** Aus blatt.js: die Daten merken, gesetzt wird, wenn die Seite steht. */
  api.setze = function (b) { daten = b; };

  /** Nur in einer veroeffentlichten Loesung: die Seite zeigt sie gleich. */
  api.loesungZeigen = function () { loesungZeigen = true; };

  function seiteSetzen() {
    if (typeof document === 'undefined' || !document.body) return;
    var q = (location.search || '') + (location.hash || '');
    var loesung = loesungZeigen || /(^|[?&#])loesung($|[=&])/.test(q.replace('#', '&'));
    // Nur auf einer Blatt-Seite (blatt.html hat <main id="blatt">) - die
    // Werkstatt laedt diese Datei auch, setzt aber selbst
    var wurzel = document.getElementById('blatt');
    if (!wurzel) return;
    document.body.classList.toggle('bl-loesung', loesung);
    if (!daten) {
      wurzel.innerHTML = '<div class="bl-befund"><b>Arbeitsblatt</b><br>blatt.js fehlt oder ruft BLATT.setze nicht auf.</div>';
      return;
    }
    var befund = api.rendern(wurzel, daten, { loesung: loesung });
    if (daten.kopf && daten.kopf.titel) document.title = daten.kopf.titel + (loesung ? ' – Lösung' : '');
    var alt = document.getElementById('pruefbefund');
    if (alt) alt.parentNode.removeChild(alt);
    if (/(^|[?&])pruefen($|[=&])/.test(location.search || '')) {
      var p = document.createElement('script');
      p.type = 'application/json';
      p.id = 'pruefbefund';
      p.textContent = JSON.stringify(befund);
      document.body.appendChild(p);
    }
  }

  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', seiteSetzen);
    else setTimeout(seiteSetzen, 0);
    // #loesung an die Adresse haengen laedt nicht neu - dann neu setzen
    if (typeof window !== 'undefined') window.addEventListener('hashchange', seiteSetzen);
  }

  /* ------------------------------------------------- fuer die Werkstatt */

  api.fassung = FASSUNG;
  api.typen = TYPEN.slice();

  /** Was das Modell ueber das Format wissen muss - aus dieser Datei, wie bei den Bauteilen. */
  api.beschreibung = function () {
    return [
      'Ein Arbeitsblatt ist ein JSON-Objekt:',
      '{ "fassung": 1, "kopf": { "kicker"?, "titel" (≤60), "untertitel"? (≤120) },',
      '  "lernziele": [1-3 Sätze, je ≤90, „Ich …“], "wichtig"?: Merksatz-Kasten (≤500),',
      '  "aufgaben": [1-8 Aufgaben], "mitnehmen"?: [≤4 Sätze] }',
      'Jede Aufgabe: { "typ", "titel" (≤60), "sozialform": "einzel"|"partner"|"gruppe", "minuten": 1-45,',
      '  "anleitung"? (auch eine längere Fallbeschreibung), "quellen": [1-4 Herkunft der Lösung: "Folie 3" oder "skript/k3.md (Zeilen 10-40)"],',
      '  "neueSeite"?: true } und je nach typ:',
      '- "tabelle": "kopf": [1-5 Spaltennamen], "zeilen": [1-12 Zeilen, je eine Zelle pro Spalte]; was',
      '  auszufüllen ist, steht als Lücke [[Lösung]] in der Zelle (mindestens eine).',
      '- "reihenfolge": "schritte": [3-8, so gemischt, wie sie auf dem Blatt stehen], "loesung": [je Schritt',
      '  seine richtige Nummer 1..n, nicht schon sortiert].',
      '- "luecken": "als": "text"|"code", "text" mit 1-12 Lücken [[Lösung]] (\\n für Zeilen), "woerter"?: [Wortkasten].',
      '- "auswahl": "mehrere": true|false, "optionen": [2-6 { "text", "loesung": true|false }].',
      '- "frage": "teile": [1-4 { "text", "zeilen": 0-8 Schreiblinien, "loesung": Musterantwort, die in die Zeilen passt }].',
      'Grenzen: Titel ≤60 Zeichen, Tabellenzelle ≤200, Schritt ≤160, Option ≤200, Musterlösung ≤600. Der Text',
      'einer Frage und die Anleitung haben keine eigene Grenze (etwa eine Fallbeschreibung, aus der Klassen',
      'abzuleiten sind) - aber eine Aufgabe muss auf eine Seite passen, das ganze Blatt höchstens ' + GRENZE_JSON + ' Zeichen.',
      'Die Lösung steht NUR in Feldern "loesung" und zwischen [[ ]] - die Schülerfassung entsteht, indem beides',
      'abgezogen wird; [[ ]] anderswo ist ein Fehler. Text ohne HTML; nur **fett** und `code`.',
      'Die Seiten (A4) setzt das Blatt selbst, nie mitten in einer Aufgabe; höchstens ' + SEITEN_MAX + ' Seiten.'
    ].join('\n');
  };

  return api;
})();
