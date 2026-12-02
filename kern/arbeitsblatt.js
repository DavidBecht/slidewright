/* Slidewright - Arbeitsblaetter.
   MIT-Lizenz, (c) 2026 David Bechtold. Siehe LICENSE.

   Ein Arbeitsblatt zu einem Vortrag (Nutzer, 29. November 2026), entworfen
   vom architekt: Das Blatt ist Daten, kein Code. blatt.js im Vortragsordner
   ist immer genau (die 1 ist die Form der Datei, nicht des Schemas)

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

  var FASSUNG = 1;          // Fassung 1 (pruefenV1); gesetzt wird Fassung 2
  var TYPEN = ['tabelle', 'reihenfolge', 'luecken', 'auswahl', 'frage'];
  var SOZIAL = { einzel: 'Einzelarbeit', partner: 'Partnerarbeit', gruppe: 'Gruppenarbeit' };

  var api = {};
  // Die Felder von blatt.js (Fassung 2) - veroeffentlicht, nie umbenennen
  var BLATT_FELDER = ['fassung', 'kopf', 'lernziele', 'kaesten', 'aufgaben', 'mitnehmen', 'selbst'];
  var KOPF_FELDER = ['kicker', 'titel', 'untertitel'];
  var KASTEN_FELDER = ['art', 'titel', 'text'];
  var AUFGABE_FELDER = ['titel', 'sozialform', 'minuten', 'anleitung', 'quellen', 'neueSeite', 'teile'];
  var TEIL_FELDER = { tabelle: ['kopf', 'zeilen'], reihenfolge: ['schritte', 'loesung'], luecken: ['text', 'woerter'],
    auswahl: ['mehrere', 'optionen'], frage: ['text', 'zeilen', 'loesung'], code: ['sprache', 'text', 'woerter'],
    zuordnen: ['links', 'rechts', 'loesung'], kasten: ['art', 'titel', 'text'],
    abbildung: ['bauteil', 'optionen', 'zeigen', 'unter', 'loesung'] };
  var daten = null;
  var loesungZeigen = false;

  /* ------------------------------------------------------------ Werkzeug */

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  // Keine Laengen- und Mengengrenzen (Nutzer, 29. November 2026: „mach alle
  // grenzen bei den arbeitsblaettern weg“) - es zaehlt, ob eine Aufgabe auf
  // eine Seite passt (Befund beim Setzen). Geprueft wird nur noch die Form.
  function istText(x) { return typeof x === 'string'; }
  function liste(x, min) { return Array.isArray(x) && x.length >= (min || 0); }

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
  function pruefenV1(b, ohneLoesung) {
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
    if (!k || typeof k !== 'object' || !istText(k.titel) || !k.titel.trim()) f.push('kopf.titel fehlt');
    else {
      Object.keys(k).forEach(function (x) { if (['kicker', 'titel', 'untertitel'].indexOf(x) < 0) f.push('kopf: unbekanntes Feld „' + x + '“'); });
      if (k.kicker !== undefined && !istText(k.kicker)) f.push('kopf.kicker ist Text');
      if (k.untertitel !== undefined && !istText(k.untertitel)) f.push('kopf.untertitel ist Text');
      ['kicker', 'titel', 'untertitel'].forEach(function (x) { ohneLuecke(k[x], 'kopf.' + x); });
    }
    if (!liste(b.lernziele) || !b.lernziele.every(function (z) { return istText(z) && z.trim(); })) {
      f.push('lernziele: eine Liste von Sätzen');
    } else b.lernziele.forEach(function (z, i) { ohneLuecke(z, 'lernziele[' + i + ']'); });
    if (b.wichtig !== undefined && !istText(b.wichtig)) f.push('wichtig ist Text');
    ohneLuecke(b.wichtig, 'wichtig');
    if (b.mitnehmen !== undefined && (!liste(b.mitnehmen) || !b.mitnehmen.every(function (z) { return istText(z); }))) {
      f.push('mitnehmen: eine Liste von Sätzen');
    } else (b.mitnehmen || []).forEach(function (z, i) { ohneLuecke(z, 'mitnehmen[' + i + ']'); });
    if (!liste(b.aufgaben, 1)) {
      f.push('aufgaben: mindestens eine');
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
      if (!istText(a.titel) || !a.titel.trim()) f.push(wo + ': titel fehlt');
      ohneLuecke(a.titel, wo + '.titel');
      if (!Object.prototype.hasOwnProperty.call(SOZIAL, a.sozialform)) f.push(wo + ': sozialform muss einzel, partner oder gruppe sein');
      if (!zahl(a.minuten) || a.minuten < 1) f.push(wo + ': minuten ist eine ganze Zahl über 0');
      if (a.anleitung !== undefined && typeof a.anleitung !== 'string') f.push(wo + ': anleitung ist Text');
      ohneLuecke(a.anleitung, wo + '.anleitung');
      if (!liste(a.quellen, 1) || !a.quellen.every(function (q) { return istText(q) && q.trim(); })) {
        f.push(wo + ': quellen - mindestens eine, woher die Lösung kommt (Regel 5)');
      } else a.quellen.forEach(function (q, j) { ohneLuecke(q, wo + '.quellen[' + j + ']'); });
      if (a.neueSeite !== undefined && typeof a.neueSeite !== 'boolean') f.push(wo + ': neueSeite ist true oder false');

      if (a.typ === 'tabelle') {
        if (!liste(a.kopf, 1) || !a.kopf.every(function (x) { return istText(x); })) { f.push(wo + ': kopf - mindestens eine Spalte'); return; }
        a.kopf.forEach(function (x, j) { ohneLuecke(x, wo + '.kopf[' + j + ']'); });
        if (!liste(a.zeilen, 1)) { f.push(wo + ': zeilen - mindestens eine'); return; }
        var lk = 0;
        a.zeilen.forEach(function (z, r) {
          if (!Array.isArray(z) || z.length !== a.kopf.length) { f.push(wo + ': Zeile ' + (r + 1) + ' braucht ' + a.kopf.length + ' Zellen'); return; }
          z.forEach(function (c, s) {
            if (!istText(c)) f.push(wo + ': Zeile ' + (r + 1) + ', Spalte ' + (s + 1) + ' ist kein Text');
            else {
              if (offen(c)) f.push(wo + ': Zeile ' + (r + 1) + ', Spalte ' + (s + 1) + ' - [[ ohne ]]');
              lk += luecken(c);
            }
          });
        });
        if (!lk) f.push(wo + ': die Tabelle hat keine Lücke [[…]] zum Ausfüllen');
      } else if (a.typ === 'reihenfolge') {
        if (!liste(a.schritte, 2) || !a.schritte.every(function (x) { return istText(x) && x.trim(); })) {
          f.push(wo + ': schritte - mindestens zwei'); return;
        }
        a.schritte.forEach(function (x, j) { ohneLuecke(x, wo + '.schritte[' + j + ']'); });
        var n = a.schritte.length, l = a.loesung;
        if (ohneLoesung && l === undefined) return;
        var perm = Array.isArray(l) && l.length === n && l.every(zahl) &&
          l.slice().sort(function (x, y) { return x - y; }).every(function (x, j) { return x === j + 1; });
        if (!perm) f.push(wo + ': loesung - je Schritt seine richtige Nummer, jede von 1 bis ' + n + ' genau einmal');
        else if (l.every(function (x, j) { return x === j + 1; })) f.push(wo + ': die Schritte stehen schon in der richtigen Reihenfolge');
      } else if (a.typ === 'luecken') {
        if (a.als !== 'text' && a.als !== 'code') f.push(wo + ': als ist text oder code');
        if (!istText(a.text)) { f.push(wo + ': text fehlt'); return; }
        if (luecken(a.text) < 1) f.push(wo + ': der Text braucht mindestens eine Lücke [[…]]');
        if (offen(a.text)) f.push(wo + ': [[ ohne ]]');
        if (!ohneLoesung && /\[\[_*\]\]/.test(a.text)) f.push(wo + ': eine Lücke ohne Lösung');
        if (a.woerter !== undefined && (!liste(a.woerter) || !a.woerter.every(function (x) { return istText(x); }))) {
          f.push(wo + ': woerter ist eine Liste von Wörtern');
        }
        (a.woerter || []).forEach(function (x, j) { ohneLuecke(x, wo + '.woerter[' + j + ']'); });
      } else if (a.typ === 'auswahl') {
        if (typeof a.mehrere !== 'boolean') f.push(wo + ': mehrere ist true oder false');
        if (!liste(a.optionen, 2)) { f.push(wo + ': optionen - mindestens zwei'); return; }
        var richtig = 0;
        a.optionen.forEach(function (o, j) {
          if (ohneLoesung && o && istText(o.text) && Object.keys(o).length === 1) return;
          if (!o || !istText(o.text) || typeof o.loesung !== 'boolean' || Object.keys(o).length !== 2) {
            f.push(wo + ': Option ' + (j + 1) + ' braucht genau text und loesung (true/false)');
          } else {
            ohneLuecke(o.text, wo + '.optionen[' + j + ']');
            if (o.loesung) richtig++;
          }
        });
        if (!richtig && !ohneLoesung) f.push(wo + ': keine Option ist richtig');
        if (a.mehrere === false && richtig > 1) f.push(wo + ': mehrere ist false, aber ' + richtig + ' Optionen sind richtig');
      } else if (a.typ === 'frage') {
        if (!liste(a.teile, 1)) { f.push(wo + ': teile - mindestens einer'); return; }
        a.teile.forEach(function (t, j) {
          var w2 = wo + ', Teil ' + String.fromCharCode(97 + j);
          if (!t || typeof t.text !== 'string') { f.push(w2 + ': text fehlt'); return; }
          Object.keys(t).forEach(function (x) { if (['text', 'zeilen', 'loesung'].indexOf(x) < 0) f.push(w2 + ': unbekanntes Feld „' + x + '“'); });
          if (offen(t.text)) f.push(w2 + ': [[ ohne ]]');
          if (!zahl(t.zeilen) || t.zeilen < 0) f.push(w2 + ': zeilen ist eine ganze Zahl ab 0');
          if (ohneLoesung && t.loesung === undefined) { /* abgezogen */ }
          else if (!istText(t.loesung)) f.push(w2 + ': loesung ist Text');
          else ohneLuecke(t.loesung, w2 + '.loesung');
          if (t.zeilen === 0 && !luecken(t.text)) f.push(w2 + ': ohne Zeilen braucht der Text eine Lücke [[…]]');
        });
      }
    });
    return f;
  }

  /* --------------------------------------------------------- Fassung 2 */

  /* Fassung 2 (Nutzer, 29. November 2026: „die Arbeitsblaetter von
     Slidewright sind um einiges schlechter als die von Claude Code“;
     entworfen vom architekt): Eine Aufgabe hat Teile a), b), c) - jeder
     mit eigenem Typ -, dazu Code mit Syntaxfarben, Zuordnen, Kaesten,
     Abbildungen aus der Bauteilbibliothek und eine Selbsteinschaetzung.
     Umgebrochen wird zwischen Teilen. Die Regel bleibt: Eine Loesung steht
     nur unter einem Schluessel „loesung“ (jetzt auch Zahl, Liste, Objekt)
     oder zwischen [[ ]]. Fassung 1 wird beim Setzen umgewandelt (aufV2). */

  var TEILE = ['tabelle', 'reihenfolge', 'luecken', 'auswahl', 'frage', 'code', 'zuordnen', 'kasten', 'abbildung'];
  var NUMMERIERT = { tabelle: 1, reihenfolge: 1, luecken: 1, auswahl: 1, frage: 1, code: 1, zuordnen: 1 };
  var KASTEN = { merke: 'Merke', tipp: 'Tipp', wichtig: 'Das Wichtigste' };
  var SPRACHEN = ['c', 'cs', 'java', 'python', 'js', 'text'];
  // Bauteile, die auf Papier taugen (architekt): ein Standbild, lesbar bei
  // A4-Breite. backprop und qlernen leben vom Ablauf, nicht vom Bild.
  var PAPIER = ['klassen', 'automat', 'bitfeld', 'speicherkarte', 'pipeline', 'zeitstrahl', 'gitterwelt', 'netz', 'latenz'];

  /** Ein Blatt der Fassung 1 als Fassung 2 - gesetzt wird nur Fassung 2. */
  api.aufV2 = function (b) {
    if (!b || typeof b !== 'object' || b.fassung !== 1) return b;
    var mit = function (ziel, quelle, k) { if (Object.prototype.hasOwnProperty.call(quelle, k)) ziel[k] = quelle[k]; return ziel; };
    var neu = { fassung: 2, kopf: b.kopf, lernziele: b.lernziele };
    if (b.wichtig) neu.kaesten = [{ art: 'wichtig', text: b.wichtig }];
    if (b.mitnehmen) neu.mitnehmen = b.mitnehmen;
    neu.aufgaben = (b.aufgaben || []).map(function (a) {
      var x = { titel: a.titel, sozialform: a.sozialform, minuten: a.minuten, quellen: a.quellen };
      ['anleitung', 'neueSeite'].forEach(function (k) { mit(x, a, k); });
      var t;
      if (a.typ === 'tabelle') t = [{ typ: 'tabelle', kopf: a.kopf, zeilen: a.zeilen }];
      else if (a.typ === 'reihenfolge') t = [mit({ typ: 'reihenfolge', schritte: a.schritte }, a, 'loesung')];
      else if (a.typ === 'luecken') {
        t = [mit(a.als === 'code' ? { typ: 'code', sprache: 'text', text: a.text } : { typ: 'luecken', text: a.text }, a, 'woerter')];
      } else if (a.typ === 'auswahl') t = [{ typ: 'auswahl', mehrere: a.mehrere, optionen: a.optionen }];
      else if (a.typ === 'frage') {
        t = (a.teile || []).map(function (p) { return mit({ typ: 'frage', text: p.text, zeilen: p.zeilen }, p, 'loesung'); });
      } else t = [];
      x.teile = t;
      return x;
    });
    return neu;
  };

  /** Steht da eine Zeichnung aus Strichen? (+--, |…|, /_\) - dafuer gibt es Abbildungen. */
  function asciiZeichnung(t) {
    if (typeof t !== 'string') return false;
    if (t.indexOf('/_\\') >= 0) return true;
    var n = 0;
    t.split('\n').forEach(function (z) { if (/^\s*[+|][-=+|.\s\w:<>«»(),]*[+|]\s*$/.test(z) && /[-=]{3,}|\|.*\|/.test(z)) n++; });
    return n >= 3;
  }

  function pruefenV2(b, ohneLoesung) {
    var f = [];
    var eigen = function (o, k) { return Object.prototype.hasOwnProperty.call(o, k); };
    var luecken = function (t) { return (String(t).match(/\[\[[^\]\n]{0,400}\]\]/g) || []).length; };
    var offen = function (t) {
      var ohne = String(t).replace(/\[\[[^\]\n]{0,400}\]\]/g, '');
      return ohne.indexOf('[[') >= 0 || ohne.indexOf(']]') >= 0;
    };
    var ohneLuecke = function (t, wo) {
      if (typeof t === 'string' && (t.indexOf('[[') >= 0 || t.indexOf(']]') >= 0)) {
        f.push(wo + ': [[ ]] gibt es nur in Tabellenzellen, Lückentexten, Code und Fragen');
      }
    };
    // Jeder Text in einem Wert (fuer optionen einer Abbildung)
    var alleTexte = function (x, wo) {
      if (typeof x === 'string') ohneLuecke(x, wo);
      else if (Array.isArray(x)) x.forEach(function (y, i) { alleTexte(y, wo + '[' + i + ']'); });
      else if (x && typeof x === 'object') Object.keys(x).forEach(function (k) { alleTexte(x[k], wo + '.' + k); });
    };
    var nurFelder = function (o, felder, wo) {
      Object.keys(o).forEach(function (k) { if (felder.indexOf(k) < 0) f.push(wo + ': unbekanntes Feld „' + k + '“'); });
    };
    nurFelder(b, BLATT_FELDER, 'Blatt');
    var k = b.kopf;
    if (!k || typeof k !== 'object' || Array.isArray(k) || !istText(k.titel) || !k.titel.trim()) f.push('kopf.titel fehlt');
    else {
      nurFelder(k, KOPF_FELDER, 'kopf');
      ['kicker', 'titel', 'untertitel'].forEach(function (x) {
        if (k[x] !== undefined && !istText(k[x])) f.push('kopf.' + x + ' ist Text');
        ohneLuecke(k[x], 'kopf.' + x);
      });
    }
    if (!liste(b.lernziele) || !b.lernziele.every(function (z) { return istText(z) && z.trim(); })) f.push('lernziele: eine Liste von Sätzen');
    else b.lernziele.forEach(function (z, i) { ohneLuecke(z, 'lernziele[' + i + ']'); });
    if (b.mitnehmen !== undefined && (!liste(b.mitnehmen) || !b.mitnehmen.every(istText))) f.push('mitnehmen: eine Liste von Sätzen');
    else (b.mitnehmen || []).forEach(function (z, i) { ohneLuecke(z, 'mitnehmen[' + i + ']'); });
    if (b.selbst !== undefined && typeof b.selbst !== 'boolean') f.push('selbst ist true oder false');
    var kasten = function (x, wo) {
      if (!x || typeof x !== 'object' || Array.isArray(x)) { f.push(wo + ': kein Objekt'); return; }
      if (!eigen(KASTEN, x.art)) f.push(wo + ': art ist merke, tipp oder wichtig');
      if (!istText(x.text) || !x.text.trim()) f.push(wo + ': text fehlt');
      if (x.titel !== undefined && !istText(x.titel)) f.push(wo + ': titel ist Text');
      ohneLuecke(x.text, wo + '.text');
      ohneLuecke(x.titel, wo + '.titel');
    };
    if (b.kaesten !== undefined) {
      if (!liste(b.kaesten)) f.push('kaesten: eine Liste');
      else b.kaesten.forEach(function (x, i) { kasten(x, 'kaesten[' + i + ']'); if (x) nurFelder(x, KASTEN_FELDER, 'kaesten[' + i + ']'); });
    }
    if (!liste(b.aufgaben, 1)) { f.push('aufgaben: mindestens eine'); return f; }
    b.aufgaben.forEach(function (a, i) {
      var wo = 'Aufgabe ' + (i + 1);
      if (!a || typeof a !== 'object' || Array.isArray(a)) { f.push(wo + ': kein Objekt'); return; }
      nurFelder(a, AUFGABE_FELDER, wo);
      if (!istText(a.titel) || !a.titel.trim()) f.push(wo + ': titel fehlt');
      ohneLuecke(a.titel, wo + '.titel');
      if (!Object.prototype.hasOwnProperty.call(SOZIAL, a.sozialform)) f.push(wo + ': sozialform muss einzel, partner oder gruppe sein');
      if (!zahl(a.minuten) || a.minuten < 1) f.push(wo + ': minuten ist eine ganze Zahl über 0');
      if (a.anleitung !== undefined && !istText(a.anleitung)) f.push(wo + ': anleitung ist Text');
      ohneLuecke(a.anleitung, wo + '.anleitung');
      if (!liste(a.quellen, 1) || !a.quellen.every(function (q) { return istText(q) && q.trim(); })) {
        f.push(wo + ': quellen - mindestens eine, woher die Lösung kommt (Regel 5)');
      } else a.quellen.forEach(function (q, j) { ohneLuecke(q, wo + '.quellen[' + j + ']'); });
      if (a.neueSeite !== undefined && typeof a.neueSeite !== 'boolean') f.push(wo + ': neueSeite ist true oder false');
      if (!liste(a.teile, 1)) { f.push(wo + ': teile - mindestens einer'); return; }
      a.teile.forEach(function (t, j) {
        var w = wo + ', Teil ' + (j + 1);
        if (!t || typeof t !== 'object' || Array.isArray(t)) { f.push(w + ': kein Objekt'); return; }
        if (TEILE.indexOf(t.typ) < 0) { f.push(w + ': typ muss einer von ' + TEILE.join(', ') + ' sein'); return; }
        var felder = TEIL_FELDER[t.typ];
        nurFelder(t, ['typ'].concat(felder), w);
        var woerter = function () {
          if (t.woerter !== undefined && (!liste(t.woerter) || !t.woerter.every(istText))) f.push(w + ': woerter ist eine Liste von Wörtern');
          (t.woerter || []).forEach(function (x, m) { ohneLuecke(x, w + '.woerter[' + m + ']'); });
        };
        if (t.typ === 'tabelle') {
          if (!liste(t.kopf, 1) || !t.kopf.every(istText)) { f.push(w + ': kopf - mindestens eine Spalte'); return; }
          t.kopf.forEach(function (x, m) { ohneLuecke(x, w + '.kopf[' + m + ']'); });
          if (!liste(t.zeilen, 1)) { f.push(w + ': zeilen - mindestens eine'); return; }
          var lk = 0;
          t.zeilen.forEach(function (z, r) {
            if (!Array.isArray(z) || z.length !== t.kopf.length) { f.push(w + ': Zeile ' + (r + 1) + ' braucht ' + t.kopf.length + ' Zellen'); return; }
            z.forEach(function (c, s) {
              if (!istText(c)) f.push(w + ': Zeile ' + (r + 1) + ', Spalte ' + (s + 1) + ' ist kein Text');
              else { if (offen(c)) f.push(w + ': Zeile ' + (r + 1) + ', Spalte ' + (s + 1) + ' - [[ ohne ]]'); lk += luecken(c); }
            });
          });
          if (!lk) f.push(w + ': die Tabelle hat keine Lücke [[…]] zum Ausfüllen');
        } else if (t.typ === 'reihenfolge') {
          if (!liste(t.schritte, 2) || !t.schritte.every(function (x) { return istText(x) && x.trim(); })) { f.push(w + ': schritte - mindestens zwei'); return; }
          t.schritte.forEach(function (x, m) { ohneLuecke(x, w + '.schritte[' + m + ']'); });
          var n = t.schritte.length, l = t.loesung;
          if (ohneLoesung && l === undefined) return;
          var perm = Array.isArray(l) && l.length === n && l.every(zahl) &&
            l.slice().sort(function (x, y) { return x - y; }).every(function (x, m) { return x === m + 1; });
          if (!perm) f.push(w + ': loesung - je Schritt seine richtige Nummer, jede von 1 bis ' + n + ' genau einmal');
          else if (l.every(function (x, m) { return x === m + 1; })) f.push(w + ': die Schritte stehen schon in der richtigen Reihenfolge');
        } else if (t.typ === 'luecken' || t.typ === 'code') {
          if (t.typ === 'code' && SPRACHEN.indexOf(t.sprache) < 0) f.push(w + ': sprache ist eine von ' + SPRACHEN.join(', '));
          if (!istText(t.text)) { f.push(w + ': text fehlt'); return; }
          if (t.typ === 'luecken' && luecken(t.text) < 1) f.push(w + ': der Text braucht mindestens eine Lücke [[…]]');
          if (offen(t.text)) f.push(w + ': [[ ohne ]]');
          if (!ohneLoesung && /\[\[_*\]\]/.test(t.text)) f.push(w + ': eine Lücke ohne Lösung');
          if (asciiZeichnung(t.text)) f.push(w + ': eine Zeichnung aus Strichen - nimm eine abbildung (klassen, automat …) statt ASCII');
          woerter();
        } else if (t.typ === 'auswahl') {
          if (typeof t.mehrere !== 'boolean') f.push(w + ': mehrere ist true oder false');
          if (!liste(t.optionen, 2)) { f.push(w + ': optionen - mindestens zwei'); return; }
          var richtig = 0;
          t.optionen.forEach(function (o, m) {
            if (ohneLoesung && o && istText(o.text) && Object.keys(o).length === 1) return;
            if (!o || !istText(o.text) || typeof o.loesung !== 'boolean' || Object.keys(o).length !== 2) {
              f.push(w + ': Option ' + (m + 1) + ' braucht genau text und loesung (true/false)');
            } else { ohneLuecke(o.text, w + '.optionen[' + m + ']'); if (o.loesung) richtig++; }
          });
          if (!richtig && !ohneLoesung) f.push(w + ': keine Option ist richtig');
          if (t.mehrere === false && richtig > 1) f.push(w + ': mehrere ist false, aber ' + richtig + ' Optionen sind richtig');
        } else if (t.typ === 'frage') {
          if (!istText(t.text)) { f.push(w + ': text fehlt'); return; }
          if (offen(t.text)) f.push(w + ': [[ ohne ]]');
          if (!zahl(t.zeilen) || t.zeilen < 0) f.push(w + ': zeilen ist eine ganze Zahl ab 0');
          if (ohneLoesung && t.loesung === undefined) { /* abgezogen */ }
          else if (!istText(t.loesung)) f.push(w + ': loesung ist Text');
          else ohneLuecke(t.loesung, w + '.loesung');
          if (t.zeilen === 0 && !luecken(t.text)) f.push(w + ': ohne Zeilen braucht der Text eine Lücke [[…]]');
        } else if (t.typ === 'zuordnen') {
          if (!liste(t.links, 2) || !t.links.every(istText)) { f.push(w + ': links - mindestens zwei'); return; }
          if (!liste(t.rechts, 2) || !t.rechts.every(istText)) { f.push(w + ': rechts - mindestens zwei'); return; }
          t.links.concat(t.rechts).forEach(function (x, m) { ohneLuecke(x, w + '.links/rechts[' + m + ']'); });
          if (ohneLoesung && t.loesung === undefined) return;
          if (!Array.isArray(t.loesung) || t.loesung.length !== t.links.length ||
              !t.loesung.every(function (x) { return zahl(x) && x >= 0 && x < t.rechts.length; })) {
            f.push(w + ': loesung - je Eintrag links die Stelle (ab 0) des passenden Eintrags rechts');
          }
        } else if (t.typ === 'kasten') {
          kasten(t, w);
        } else if (t.typ === 'abbildung') {
          if (PAPIER.indexOf(t.bauteil) < 0) { f.push(w + ': bauteil ist eines von ' + PAPIER.join(', ')); return; }
          if (!t.optionen || typeof t.optionen !== 'object' || Array.isArray(t.optionen)) { f.push(w + ': optionen fehlen'); return; }
          alleTexte(t.optionen, w + '.optionen');
          var zeigenOk = function (z) { return z === undefined || z === 'ende' || (zahl(z) && z >= 0); };
          if (!zeigenOk(t.zeigen)) f.push(w + ': zeigen ist eine ganze Zahl ab 0 oder "ende"');
          if (t.loesung !== undefined) {
            if (!t.loesung || typeof t.loesung !== 'object' || Object.keys(t.loesung).join() !== 'zeigen' || !zeigenOk(t.loesung.zeigen)) {
              f.push(w + ': loesung einer Abbildung ist nur { "zeigen": … }');
            }
          }
          if (t.unter !== undefined && !istText(t.unter)) f.push(w + ': unter ist Text');
          ohneLuecke(t.unter, w + '.unter');
          var B = typeof window !== 'undefined' ? window.BAUTEIL : null;
          if (!B || typeof B[t.bauteil] !== 'function') f.push(w + ': die Bauteilbibliothek fehlt (kern/bauteile.js)');
          else (B.pruefen(t.bauteil, t.optionen) || []).forEach(function (x) { f.push(w + ', ' + t.bauteil + ': ' + x); });
        }
      });
    });
    return f;
  }

  api.pruefen = function (b, ohneLoesung) {
    if (b && typeof b === 'object' && !Array.isArray(b) && b.fassung === 2) return pruefenV2(b, ohneLoesung);
    return pruefenV1(b, ohneLoesung);
  };

  /** Die Schuelerfassung: jede Loesung weg, nicht nur unsichtbar. */
  api.ohneLoesung = function (b) {
    var weg = function (x) {
      if (Array.isArray(x)) return x.map(weg);
      if (x && typeof x === 'object') {
        var o = {};
        Object.keys(x).forEach(function (k) { if (k !== 'loesung') o[k] = weg(x[k]); });
        // Die Belege eines Bauteils nennen das Ergebnis (ein Maschinenwort, ein
        // Urteil) - gezeichnet werden sie nicht, aber sie stuenden im Quelltext
        if (x.typ === 'abbildung' && o.optionen && typeof o.optionen === 'object' && !Array.isArray(o.optionen)) {
          var oo = {};
          Object.keys(o.optionen).forEach(function (k) { if (k !== 'belege') oo[k] = o.optionen[k]; });
          o.optionen = oo;
        }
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

  /* Syntaxfarben ohne Bibliothek: Kommentare, Zeichenketten, Zahlen,
     Schluesselwoerter je Sprache; eine Luecke [[…]] ist ein Ganzes. Hell auf
     Papier - in eine schwarze Luecke schreibt kein Stift. */
  var WOERTER = {
    c: 'auto break case char const continue default do double else enum extern float for goto if inline int long ' +
       'register return short signed sizeof static struct switch typedef union unsigned void volatile while uint8_t ' +
       'uint16_t uint32_t int8_t int16_t int32_t bool true false NULL',
    cs: 'abstract as base bool break byte case catch char class const continue decimal default delegate do double ' +
        'else enum event explicit false finally float for foreach get if implicit in int interface internal is lock ' +
        'long namespace new null object operator out override params private protected public readonly ref return ' +
        'sealed set short static string struct switch this throw true try typeof uint ulong using var virtual void ' +
        'while record init',
    java: 'abstract boolean break byte case catch char class continue default do double else enum extends final ' +
          'finally float for if implements import instanceof int interface long new null package private protected ' +
          'public return short static super switch this throw throws true false try void while var String',
    python: 'and as assert break class continue def del elif else except False finally for from global if import ' +
            'in is lambda None nonlocal not or pass raise return True try while with yield self print len range',
    js: 'break case catch class const continue default delete do else export extends false finally for function if ' +
        'import in instanceof let new null return super switch this throw true try typeof undefined var void while ' +
        'yield async await',
    text: ''
  };

  function codeHtml(text, sprache, loesung) {
    var wort = Object.create(null);
    (WOERTER[sprache] || '').split(' ').forEach(function (w) { if (w) wort[w] = 1; });
    var kommentar = sprache === 'python' ? '#[^\\n]{0,2000}' : sprache === 'text' ? '(?!)' : '\\/\\/[^\\n]{0,2000}|\\/\\*[\\s\\S]{0,800}?\\*\\/';
    var re = new RegExp('(\\[\\[[^\\]\\n]{0,400}\\]\\])|(' + kommentar + ')|' +
      (sprache === 'text' ? '((?!))' : '("(?:[^"\\\\\\n]|\\\\.){0,2000}"|\'(?:[^\'\\\\\\n]|\\\\.){0,2000}\')') +
      '|(\\b\\d+(?:\\.\\d+)?[a-zA-Z]{0,3}\\b|\\b0x[0-9a-fA-F]+\\b)|(#\\s*\\w+|[A-Za-z_]\\w*)', 'g');
    var aus = [], pos = 0, m;
    while ((m = re.exec(text))) {
      if (m.index > pos) aus.push(esc(text.slice(pos, m.index)));
      if (m[1]) aus.push(mitLuecken(m[1], loesung));
      else if (m[2]) aus.push('<span class="bl-k-kommentar">' + mitLuecken(m[2], loesung) + '</span>');
      else if (m[3]) aus.push('<span class="bl-k-kette">' + mitLuecken(m[3], loesung) + '</span>');
      else if (m[4]) aus.push(sprache === 'text' ? esc(m[4]) : '<span class="bl-k-zahl">' + esc(m[4]) + '</span>');
      else if (m[5]) {
        var w = m[5];
        aus.push(wort[w] || (sprache === 'c' && /^#/.test(w)) ? '<span class="bl-k-wort">' + esc(w) + '</span>' : esc(w));
      }
      pos = re.lastIndex;
      if (m[0] === '') re.lastIndex++;
    }
    aus.push(esc(text.slice(pos)));
    return aus.join('');
  }

  var BUCHSTABEN = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';

  /** Ein Teil als HTML. Eine Abbildung setzt rendern selbst (sie braucht das Dokument). */
  function teilHtml(t, loesung, nummer) {
    var kopf = nummer ? '<span class="bl-teilnr">' + nummer + ')</span>' : '';
    var h = [];
    if (t.typ === 'tabelle') {
      h.push('<table class="bl-tabelle"><thead><tr>' + t.kopf.map(function (k) { return '<th>' + auszeichnen(k) + '</th>'; }).join('') +
             '</tr></thead><tbody>' + t.zeilen.map(function (z) {
               return '<tr>' + z.map(function (c) { return '<td>' + mitLuecken(c, loesung) + '</td>'; }).join('') + '</tr>';
             }).join('') + '</tbody></table>');
    } else if (t.typ === 'reihenfolge') {
      h.push('<table class="bl-tabelle bl-reihe"><thead><tr><th>Nr.</th><th>Schritt</th></tr></thead><tbody>' +
             t.schritte.map(function (s, i) {
               return '<tr><td class="bl-kaestchen">' + (loesung && t.loesung ? '<span class="bl-sol">' + esc(t.loesung[i]) + '</span>' : '') +
                 '</td><td>' + auszeichnen(s) + '</td></tr>';
             }).join('') + '</tbody></table>');
    } else if (t.typ === 'luecken' || t.typ === 'code') {
      if (t.woerter && t.woerter.length) {
        h.push('<div class="bl-woerter">' + t.woerter.map(function (w) { return '<span>' + auszeichnen(w) + '</span>'; }).join('') + '</div>');
      }
      h.push(t.typ === 'code'
        ? '<pre class="bl-code">' + codeHtml(t.text, t.sprache, loesung) + '</pre>'
        : '<p class="bl-lueckentext">' + mitLuecken(t.text, loesung).replace(/\n/g, '<br>') + '</p>');
    } else if (t.typ === 'auswahl') {
      h.push('<p class="bl-hinweis">' + (t.mehrere ? 'Mehrere Antworten können richtig sein.' : 'Genau eine Antwort ist richtig.') + '</p>' +
             '<ul class="bl-optionen">' + t.optionen.map(function (o) {
               var an = loesung && o.loesung;
               return '<li><span class="bl-box' + (an ? ' bl-an' : '') + '">' + (an ? '✕' : '') + '</span>' + auszeichnen(o.text) + '</li>';
             }).join('') + '</ul>');
    } else if (t.typ === 'frage') {
      h.push('<p>' + mitLuecken(t.text, loesung) + '</p>' +
             (t.zeilen ? '<div class="bl-zeilen" style="--z:' + t.zeilen + '">' +
               (loesung && typeof t.loesung === 'string' ? '<div class="bl-sol bl-schrift">' + esc(t.loesung) + '</div>' : '') + '</div>' : ''));
    } else if (t.typ === 'zuordnen') {
      h.push('<div class="bl-zuordnen"><ol class="bl-links">' + t.links.map(function (x, i) {
        var l = loesung && Array.isArray(t.loesung) ? BUCHSTABEN.charAt(t.loesung[i]) : '';
        return '<li><span class="bl-box bl-feld">' + (l ? '<span class="bl-sol">' + l + '</span>' : '') + '</span>' + auszeichnen(x) + '</li>';
      }).join('') + '</ol><ul class="bl-rechts">' + t.rechts.map(function (x, i) {
        return '<li><b>' + BUCHSTABEN.charAt(i) + '</b> ' + auszeichnen(x) + '</li>';
      }).join('') + '</ul></div>');
    } else if (t.typ === 'kasten') {
      return '<div class="bl-kasten bl-' + t.art + '"><span class="bl-etikett">' + esc(t.titel || KASTEN[t.art]) + '</span>' +
        auszeichnen(t.text) + '</div>';
    }
    return '<div class="bl-teil bl-t-' + t.typ + '">' + (kopf ? '<div class="bl-teilkopf">' + kopf + '</div>' : '') +
      '<div class="bl-teilrumpf">' + h.join('') + '</div></div>';
  }

  /* Ein Bauteil auf Papier: das HTML des Bauteils, dann ein Stand - nie
     start(), also keine Bedienung, keine Listener. Der Stil des Bauteils
     liegt in seinem eigenen Dokument; ist die Wurzel in einem anderen (der
     Rahmen der Werkstatt), kommt er dorthin mit. */
  function abbildungSetzen(huelle, t, loesung) {
    var B = window.BAUTEIL;
    var doc = huelle.ownerDocument;
    var rumpf = doc.createElement('div');
    rumpf.className = 'bl-abbildung';
    huelle.appendChild(rumpf);
    rumpf.innerHTML = B[t.bauteil](t.optionen);
    if (doc !== document && !doc.querySelector('style[data-bauteile]')) {
      var s = document.querySelector('style[data-bauteile]');
      if (s) {
        var k = doc.createElement('style');
        k.setAttribute('data-bauteile', s.getAttribute('data-bauteile'));
        k.textContent = s.textContent;
        (doc.head || doc.documentElement).appendChild(k);
      }
    }
    var z = loesung && t.loesung && t.loesung.zeigen !== undefined ? t.loesung.zeigen : t.zeigen;
    B.schritt(rumpf, z === undefined || z === 'ende' ? 9999 : z);
    if (t.unter) {
      var u = doc.createElement('p');
      u.className = 'bl-bildunter';
      u.innerHTML = auszeichnen(t.unter);
      huelle.appendChild(u);
    }
  }

  /** Die Bloecke der Fassung 2, in Reihenfolge. Ein Block je Teil; der
      Aufgabenkopf klebt am ersten Teil, die Quelle am letzten. */
  function bloeckeV2(b, loesung) {
    var k = b.kopf || {};
    var aus = [];
    aus.push({ html: '<header class="bl-kopf"><div class="bl-titel">' +
      (k.kicker ? '<div class="bl-kicker">' + esc(k.kicker) + '</div>' : '') + '<h1>' + esc(k.titel) + '</h1>' +
      (k.untertitel ? '<div class="bl-unter">' + esc(k.untertitel) + '</div>' : '') + '</div>' +
      '<div class="bl-name"><div>Name <span></span></div><div>Klasse <span></span></div><div>Datum <span></span></div></div></header>' });
    if ((b.lernziele || []).length) {
      aus.push({ html: '<div class="bl-ziele">' + b.lernziele.map(function (z, i) {
        return '<div class="bl-ziel"><span class="bl-zielnr">' + (i + 1) + '</span><span>' + auszeichnen(z) + '</span></div>';
      }).join('') + '</div>' });
    }
    (b.kaesten || []).forEach(function (x) { aus.push({ html: teilHtml({ typ: 'kasten', art: x.art, titel: x.titel, text: x.text }, loesung) }); });
    b.aufgaben.forEach(function (a, i) {
      var nr = i + 1;
      var zaehl = a.teile.filter(function (t) { return NUMMERIERT[t.typ]; }).length > 1;
      var buchstabe = 0;
      a.teile.forEach(function (t, j) {
        var nummer = zaehl && NUMMERIERT[t.typ] ? 'abcdefghijklmnopqrstuvwxyz'.charAt(buchstabe++) : '';
        var vorn = j === 0 ? '<div class="bl-aufgabe-kopf"><span class="bl-nr">' + nr + '</span><h2>' + auszeichnen(a.titel) + '</h2>' +
          meta(a) + '</div>' + (a.anleitung ? '<p class="bl-anleitung">' + auszeichnen(a.anleitung).replace(/\n/g, '<br>') + '</p>' : '') : '';
        var hinten = j === a.teile.length - 1 ? quellenZeile(a) : '';
        aus.push({ aufgabe: nr, teil: j + 1, erster: j === 0, neueSeite: j === 0 && !!a.neueSeite, titel: a.titel,
                   vorn: vorn, hinten: hinten, t: t,
                   html: t.typ === 'abbildung' ? null : teilHtml(t, loesung, nummer) });
      });
    });
    if (b.mitnehmen && b.mitnehmen.length) {
      aus.push({ html: '<div class="bl-mitnehmen"><span class="bl-etikett">Zum Mitnehmen</span><ul>' +
        b.mitnehmen.map(function (z) { return '<li>' + auszeichnen(z) + '</li>'; }).join('') + '</ul></div>' });
    }
    if (b.selbst && (b.lernziele || []).length) {
      aus.push({ html: '<div class="bl-selbst"><span class="bl-etikett">Wie sicher fühlst du dich?</span><table>' +
        '<thead><tr><th></th><th>sicher</th><th>teils</th><th>noch nicht</th></tr></thead><tbody>' +
        b.lernziele.map(function (z) {
          return '<tr><td>' + auszeichnen(z) + '</td><td><span class="bl-kreis"></span></td><td><span class="bl-kreis"></span></td>' +
            '<td><span class="bl-kreis"></span></td></tr>';
        }).join('') + '</tbody></table></div>' });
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
      arbeitsblatt.css). Fassung 1 wird erst umgewandelt. Liefert den Befund:
      {seiten, frei[], fuellung[], ueberlauf[], zuViel[], lueckeZuKurz[],
       schriftKlein[], bauteile[], fehler[]}. */
  api.rendern = function (wurzel, roh, opt) {
    opt = opt || {};
    var doc = wurzel.ownerDocument;
    var loesung = !!opt.loesung;
    wurzel.innerHTML = '';
    wurzel.classList.toggle('bl-loesungsfassung', loesung);
    var befund = { seiten: 0, frei: [], fuellung: [], ueberlauf: [], zuViel: [], lueckeZuKurz: [], schriftKlein: [],
                   bauteile: [], fehler: api.pruefen(roh, !loesung) };
    if (befund.fehler.length) {
      wurzel.innerHTML = '<div class="bl-befund"><b>Arbeitsblatt: so lässt es sich nicht setzen</b><br>' +
        befund.fehler.slice(0, 8).map(esc).join('<br>') + '</div>';
      return befund;
    }
    var b = api.aufV2(roh);
    var seite = seiteNeu(doc, wurzel, b, loesung);
    var inhalt = seite.querySelector('.bl-inhalt');
    var leer = true;
    var zuGross = function () { return inhalt.scrollHeight > inhalt.clientHeight + 1; };
    bloeckeV2(b, loesung).forEach(function (bl) {
      if (bl.neueSeite && !leer) {
        seite = seiteNeu(doc, wurzel, b, loesung);
        inhalt = seite.querySelector('.bl-inhalt');
        leer = true;
      }
      var huelle = doc.createElement('div');
      huelle.className = 'bl-block' + (bl.aufgabe ? ' bl-aufgabe' : '');
      if (bl.aufgabe) { huelle.setAttribute('data-nr', bl.aufgabe); huelle.setAttribute('data-teil', bl.teil); }
      inhalt.appendChild(huelle);
      if (bl.aufgabe) {
        huelle.innerHTML = bl.vorn;
        if (bl.html !== null) huelle.insertAdjacentHTML('beforeend', bl.html);
        else abbildungSetzen(huelle, bl.t, loesung);
        if (bl.hinten) huelle.insertAdjacentHTML('beforeend', bl.hinten);
      } else {
        huelle.innerHTML = bl.html;
      }
      if (zuGross() && !leer) {
        // Passt nicht mehr: auf eine neue Seite - zwischen Teilen, nie mitten in einem
        inhalt.removeChild(huelle);
        seite = seiteNeu(doc, wurzel, b, loesung);
        inhalt = seite.querySelector('.bl-inhalt');
        if (bl.aufgabe && !bl.erster) {
          huelle.insertAdjacentHTML('afterbegin', '<div class="bl-fortsetzung">Aufgabe ' + bl.aufgabe + ' · ' +
            auszeichnen(bl.titel) + ' · Fortsetzung</div>');
        }
        inhalt.appendChild(huelle);
      }
      if (zuGross() && bl.aufgabe) befund.ueberlauf.push(bl.aufgabe);
      leer = false;
    });
    var seiten = wurzel.querySelectorAll('.bl-seite');
    befund.seiten = seiten.length;
    // Wie voll jede Seite ist (Prozent) - halb leere Seiten waren der
    // sichtbarste Unterschied zu Claude Code
    Array.prototype.forEach.call(seiten, function (s, i) {
      s.querySelector('.bl-seitenzahl').textContent = 'Seite ' + (i + 1) + ' / ' + seiten.length;
      var inh = s.querySelector('.bl-inhalt'), letzter = inh.lastElementChild;
      var belegt = letzter ? letzter.offsetTop - inh.offsetTop + letzter.offsetHeight : 0;
      var frei = inh.clientHeight ? Math.max(0, Math.round(100 * (inh.clientHeight - belegt) / inh.clientHeight)) : 0;
      befund.frei.push(frei);
      befund.fuellung.push(100 - frei);
    });
    var nrVon = function (el) { var a = el.closest('.bl-aufgabe'); return a ? Number(a.getAttribute('data-nr')) : 0; };
    var dazu = function (liste, x) { if (liste.indexOf(x) < 0) liste.push(x); };
    if (loesung) {
      // Eine Loesung, die nicht in ihre Zeilen oder ihre Luecke passt
      Array.prototype.forEach.call(wurzel.querySelectorAll('.bl-zeilen'), function (z) {
        var sol = z.querySelector('.bl-sol');
        if (sol && sol.scrollHeight > z.clientHeight + 2) dazu(befund.zuViel, nrVon(z));
      });
      Array.prototype.forEach.call(wurzel.querySelectorAll('.bl-luecke'), function (l) {
        var sol = l.querySelector('.bl-sol');
        if (sol && sol.scrollWidth > l.clientWidth + 2) dazu(befund.lueckeZuKurz, nrVon(l));
      });
    }
    // Bauteile: Befund des Bauteils, und Schrift, die auf Papier zu klein wird (unter 7 pt)
    Array.prototype.forEach.call(wurzel.querySelectorAll('.bl-abbildung'), function (a) {
      var nr = nrVon(a);
      var fehl = a.querySelector('[data-bauteil-fehler]');
      if (fehl) befund.bauteile.push('Aufgabe ' + nr + ': ' + fehl.textContent.slice(0, 200));
      var klein = Infinity;
      Array.prototype.forEach.call(a.querySelectorAll('svg text'), function (t) {
        var r = t.getBoundingClientRect();
        if (r.height > 0 && (t.textContent || '').trim()) klein = Math.min(klein, r.height);
      });
      // Hoehe des Textkastens etwa 1,25 x Schriftgroesse; px -> pt: x 0,75
      if (klein < Infinity && klein / 1.25 * 0.75 < 7) dazu(befund.schriftKlein, nr);
    });
    if (befund.bauteile.length) befund.fehler = befund.fehler.concat(befund.bauteile);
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

  api.fassung = 2;
  /** Die oeffentliche Flaeche von blatt.js - fuer pruefe_kern_kompat.py. */
  api.flaeche = function () {
    return { blatt: BLATT_FELDER.slice(), kopf: KOPF_FELDER.slice(), kasten: KASTEN_FELDER.slice(),
             aufgabe: AUFGABE_FELDER.slice(), teile: JSON.parse(JSON.stringify(TEIL_FELDER)),
             typen: TEILE.slice(), papier: PAPIER.slice() };
  };
  api.typen = TEILE.slice();
  api.papier = PAPIER.slice();

  /** Was das Modell ueber das Format wissen muss - aus dieser Datei, und fuer
      die Abbildungen aus der Bauteilbibliothek selbst (eine Quelle, wie bei
      den Folien), gefiltert auf die Bauteile, die auf Papier taugen. */
  api.beschreibung = function () {
    var t = [
      'Ein Arbeitsblatt ist ein JSON-Objekt (immer "fassung": 2):',
      '{ "fassung": 2, "kopf": { "kicker"?, "titel", "untertitel"? }, "lernziele": [Sätze, „Ich …“],',
      '  "kaesten"?: [{ "art": "wichtig"|"merke"|"tipp", "titel"?, "text" }]   (oben, vor den Aufgaben),',
      '  "aufgaben": [Aufgaben], "mitnehmen"?: [Sätze], "selbst"?: true   (Selbsteinschätzung aus den Lernzielen) }',
      'Aufgabe: { "titel", "sozialform": "einzel"|"partner"|"gruppe", "minuten": ganze Zahl, "anleitung"? (auch',
      '  eine längere Fallbeschreibung), "quellen": [mindestens eine Herkunft: "Folie 3" oder "skript/k3.md',
      '  (Zeilen 10-40)"], "neueSeite"?: true, "teile": [Teile] }',
      'Teile einer Aufgabe stehen untereinander; zwei oder mehr nummerierte Teile heißen a), b), c) - fasse',
      'Zusammengehöriges so in EINE Aufgabe, statt viele kleine Aufgaben zu machen. Jeder Teil hat "typ":',
      '- "tabelle": "kopf": [Spalten], "zeilen": [[Zellen]]; auszufüllen ist, was als Lücke [[Lösung]] in einer Zelle steht.',
      '- "reihenfolge": "schritte": [gemischt], "loesung": [je Schritt seine richtige Nummer 1..n].',
      '- "luecken": "text" mit Lücken [[Lösung]] (\\n für Zeilen), "woerter"?: [Wortkasten].',
      '- "code": "sprache": "c"|"cs"|"java"|"python"|"js"|"text", "text" (sauber eingerückt, \\n für Zeilen) mit',
      '  Lücken [[Lösung]] oder ohne (zum Lesen), "woerter"?. Wird mit Syntaxfarben gesetzt.',
      '- "auswahl": "mehrere": true|false, "optionen": [{ "text", "loesung": true|false }].',
      '- "frage": "text" (darf eine Lücke enthalten), "zeilen": Schreiblinien (0: die Antwort ist eine Lücke im',
      '  Text), "loesung": Musterantwort, die in die Zeilen passt (etwa 70 Zeichen je Zeile).',
      '- "zuordnen": "links": [Begriffe], "rechts": [Erklärungen, darf Ablenker haben], "loesung": [je Eintrag',
      '  links die Stelle (ab 0) seines Partners rechts]. Rechts steht mit A, B, C …',
      '- "kasten": "art": "merke"|"tipp"|"wichtig", "titel"?, "text" - keine Lösung darin.',
      '- "abbildung": "bauteil" (eines der Bauteile unten), "optionen" (wie im Bauteil), "zeigen"?: Schritt',
      '  (Zahl ab 0) oder "ende" (Vorgabe, alles), "unter"?: Bildunterschrift, "loesung"?: { "zeigen": … }.',
      '  Fragt die Aufgabe nach dem, was das Bild am Ende zeigt (ein Urteil, ein Ergebnis), dann "zeigen": 0',
      '  (oder ein Schritt davor) und "loesung": { "zeigen": "ende" } - die Lösungsfassung zeigt dann alles.',
      '',
      'Regeln für gute Blätter:',
      '- NIE ein Diagramm aus Strichen (+---+, |…|, /_\\) - das wird abgelehnt. Ein UML-Klassendiagramm ist',
      '  immer eine "abbildung" mit "bauteil": "klassen" (PlantUML), ein Zustandsautomat "automat", Bits',
      '  "bitfeld", ein Adressraum "speicherkarte", ein Ablauf in Stufen "pipeline", Ereignisse "zeitstrahl".',
      '  Gibt es kein passendes Bauteil, dann eine Tabelle oder Worte.',
      '- Kompakt: eine A4-Seite fasst etwa 250 mm Inhalt; eine Schreib- oder Tabellenzeile etwa 8 mm, eine',
      '  Abbildung 60–90 mm. Für 45 Minuten meist 2–3 Seiten, keine halb leeren. Das Blatt bricht zwischen',
      '  Teilen um, nie mitten in einem.',
      '- Lücken [[…]] sind ein Wort oder eine kurze Wendung; die Lösung muss in die Linie passen.',
      '- Belege in den Bauteilen setzen, wenn das Material ein Beispiel hergibt - das Bauteil rechnet nach.',
      'Die Lösung steht NUR unter "loesung" und zwischen [[ ]] - die Schülerfassung entsteht, indem beides',
      'abgezogen wird; [[ ]] anderswo ist ein Fehler. Text ohne HTML; nur **fett** und `code`.'
    ];
    var B = typeof window !== 'undefined' ? window.BAUTEIL : null;
    if (B && typeof B.beschreibungen === 'function') {
      t.push('', '## Bauteile für "abbildung" (auf Papier: ohne Bedienung, der Stand aus "zeigen")');
      B.beschreibungen().forEach(function (x) {
        if (PAPIER.indexOf(x.name) < 0) return;
        // Bedienung gibt es auf Papier nicht, das Beispiel ist eine Folie - beides weg
        var zeilen = x.text.split('\n');
        var ende = zeilen.indexOf('Beispiel:');
        if (ende >= 0) zeilen = zeilen.slice(0, ende);
        t.push(zeilen.filter(function (z) { return !/^Bedienung:/.test(z); }).join('\n')
          .replace('### BAUTEIL.' + x.name + '(optionen)', '### bauteil "' + x.name + '"'));
      });
    }
    return t.join('\n');
  };

  return api;
})();
