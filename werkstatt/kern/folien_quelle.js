/* Slidewright Werkstatt - folien.js lesen und aendern.
 *
 * Das Herzstueck des Editors: Es findet jeden folien.push({...})-Block im
 * Quelltext, liest seine Felder und schreibt sie zurueck, ohne den Rest der
 * Datei anzufassen.
 *
 * Grundsatz: Wir parsen kein JavaScript. Wir suchen Klammern und
 * Zeichenketten, und wir fassen nur an, was wir eindeutig erkennen. Alles
 * andere melden wir als "nur im Code bearbeitbar" und lassen die Finger
 * davon. Lieber eine Funktion weniger als eine zerstoerte Datei.
 *
 * Laeuft im Browser (window.FQ) und in Node (module.exports).
 */

(function (global) {
  'use strict';

  /* ------------------------------------------------------------- Abtasten */

  /* Steht nach einem dieser Zeichen ein /, dann beginnt dort ein regulaerer
     Ausdruck und keine Division. Die uebliche Heuristik; sie deckt alles ab,
     was in einer folien.js vorkommt. */
  var VOR_REGEX = '(,=:[!&|?{};+-*%<>~^';
  var VOR_REGEX_WORT = /(^|[^A-Za-z0-9_$])(return|typeof|instanceof|in|of|case|do|else|void|delete|new)$/;

  /**
   * Geht den Quelltext Zeichen fuer Zeichen durch und meldet fuer jede
   * Stelle, ob sie Code ist oder in einer Zeichenkette, einem Kommentar oder
   * einem regulaeren Ausdruck steckt. Liefert ein Array gleicher Laenge:
   * true = echter Code.
   *
   * Regulaere Ausdruecke muessen mit: Ein /['"]/ im Quelltext wuerde sonst
   * als Anfang einer Zeichenkette gelesen, und ab da waere die ganze Datei
   * falsch zerlegt - mit dem Ergebnis, dass pruefen() eine gueltige Datei
   * ablehnt.
   */
  function codeMaske(text) {
    var maske = new Array(text.length);
    var i = 0;
    var n = text.length;
    while (i < n) {
      var c = text[i];
      var c2 = text[i + 1];

      if (c === '/' && c2 !== '/' && c2 !== '*' && regexHier(text, maske, i)) {
        maske[i] = false;
        i++;
        var klasse = false;
        while (i < n) {
          if (text[i] === '\\') { maske[i] = false; i++; maske[i] = false; i++; continue; }
          if (text[i] === '[') klasse = true;
          else if (text[i] === ']') klasse = false;
          else if (text[i] === '/' && !klasse) { maske[i] = false; i++; break; }
          else if (text[i] === '\n') break;        // unbeendet - lieber abbrechen
          maske[i] = false;
          i++;
        }
        while (i < n && /[gimsuy]/.test(text[i])) { maske[i] = false; i++; }
        continue;
      }

      if (c === '/' && c2 === '/') {
        while (i < n && text[i] !== '\n') { maske[i] = false; i++; }
        continue;
      }
      if (c === '/' && c2 === '*') {
        maske[i] = maske[i + 1] = false;
        i += 2;
        while (i < n && !(text[i] === '*' && text[i + 1] === '/')) { maske[i] = false; i++; }
        if (i < n) { maske[i] = maske[i + 1] = false; i += 2; }
        continue;
      }
      if (c === '"' || c === "'" || c === '`') {
        var q = c;
        maske[i] = false;
        i++;
        while (i < n && text[i] !== q) {
          if (text[i] === '\\') { maske[i] = false; i++; }
          if (i < n) { maske[i] = false; i++; }
        }
        if (i < n) { maske[i] = false; i++; }
        continue;
      }
      maske[i] = true;
      i++;
    }
    return maske;
  }

  /** Beginnt an Position i ein regulaerer Ausdruck - oder ist es Division? */
  function regexHier(text, maske, i) {
    var j = i - 1;
    while (j >= 0 && /\s/.test(text[j])) j--;
    if (j < 0) return true;                       // ganz am Anfang
    if (maske[j] === false) return false;         // hinter Text oder Kommentar
    var c = text[j];
    if (VOR_REGEX.indexOf(c) >= 0) return true;
    if (/[A-Za-z0-9_$]/.test(c)) {
      return VOR_REGEX_WORT.test(text.slice(Math.max(0, j - 12), j + 1));
    }
    return false;
  }

  /**
   * Sucht ab der oeffnenden Klammer an Position auf die zugehoerige
   * schliessende. Nur Klammern zaehlen, die im Code stehen.
   * Liefert die Position der schliessenden Klammer oder -1.
   */
  function klammerEnde(text, maske, auf, zuZeichen) {
    var offen = text[auf];
    var tiefe = 0;
    for (var i = auf; i < text.length; i++) {
      if (!maske[i]) continue;
      if (text[i] === offen) tiefe++;
      else if (text[i] === zuZeichen) {
        tiefe--;
        if (tiefe === 0) return i;
      }
    }
    return -1;
  }

  /* --------------------------------------------------------- Bloecke finden */

  var PUSH = 'folien.push(';

  /**
   * Alle folien.push(...) der Datei, in Reihenfolge.
   * Je Block: {nr, start, ende, objStart, objEnde, ausCode}
   *   start..ende   schliesst "folien.push(" bis ");" ein
   *   objStart..objEnde  nur das Argument dazwischen - meist { ... }
   *   ausCode       das Argument ist kein Objekt, sondern Code
   *                 (uebergang(…), eine Variable): die Folie entsteht erst
   *                 beim Laufen. Felder sind dann nicht lesbar.
   * Alle Angaben sind Zeichenpositionen, ende und objEnde einschliesslich.
   *
   * Seit 4. Dezember 2026 zaehlt auch folien.push(aufruf(…)) (Nutzer: im
   * GPIO-Vortrag entstanden vier Uebergaenge so - der Quelltext hatte 27
   * Folien, die Vorschau 31, und ab dem ersten Uebergang zeigte jede Nummer
   * auf die falsche Folie). Ein solcher Aufruf zaehlt nur auf der Ebene der
   * uebrigen Folien - ein folien.push(o) in einer Hilfsfunktion ist keine
   * Folie - und nur mit genau einem Argument ohne `...`. Was sich so nicht
   * zaehlen laesst (Schleifen), faellt beim Abgleich mit der Vorschau auf.
   */
  function bloecke(text) {
    var maske = codeMaske(text);
    var kandidaten = [];
    var tiefe = 0, bis = 0;                  // Tiefe der { an Stelle bis
    var von = 0;
    while (true) {
      var p = text.indexOf(PUSH, von);
      if (p < 0) break;
      von = p + PUSH.length;
      if (!maske[p]) continue;                 // steht in einer Zeichenkette
      for (; bis < p; bis++) {
        if (!maske[bis]) continue;
        if (text[bis] === '{') tiefe++;
        else if (text[bis] === '}') tiefe--;
      }

      var klammerZu = klammerEnde(text, maske, p + PUSH.length - 1, ')');
      if (klammerZu < 0) continue;

      // Erstes Zeichen des Arguments
      var a = -1;
      for (var i = p + PUSH.length; i < klammerZu; i++) {
        if (!maske[i] || /\s/.test(text[i])) continue;
        a = i; break;
      }
      if (a < 0) continue;                     // folien.push()
      var objStart = a, objEnde, ausCode = text[a] !== '{';
      if (!ausCode) {
        objEnde = klammerEnde(text, maske, a, '}');
        if (objEnde < 0) continue;
        // { … } muss das ganze Argument sein - sonst ist es Code
        for (var r = objEnde + 1; r < klammerZu; r++) {
          if (maske[r] && !/\s/.test(text[r])) { ausCode = true; break; }
        }
      }
      if (ausCode) {
        objEnde = klammerZu - 1;
        while (objEnde > a && (!maske[objEnde] ? false : /\s/.test(text[objEnde]))) objEnde--;
        if (text.substr(a, 3) === '...') continue;
        // meinefolien.push(x) ist nicht unser Array (bei { … } bleibt es, wie es war)
        if (p > 0 && /[A-Za-z0-9_$]/.test(text[p - 1])) continue;
        // Genau ein Argument: kein Komma auf oberster Ebene
        var t = 0, komma = false;
        for (var k = a; k <= objEnde; k++) {
          if (!maske[k]) continue;
          var c = text[k];
          if (c === '(' || c === '[' || c === '{') t++;
          else if (c === ')' || c === ']' || c === '}') t--;
          else if (c === ',' && t === 0) { komma = true; break; }
        }
        if (komma) continue;
      }

      // Semikolon mitnehmen, damit Verschieben sauber bleibt
      var ende = klammerZu;
      if (text[ende + 1] === ';') ende++;

      kandidaten.push({ start: p, ende: ende, objStart: objStart, objEnde: objEnde,
                        ausCode: ausCode, tiefe: tiefe });
      von = ende;
    }
    // Ein Aufruf zaehlt nur auf der Ebene der Objekt-Folien (oder, gibt es
    // keine, auf der flachsten)
    var ebene = Infinity;
    kandidaten.forEach(function (x) { if (!x.ausCode) ebene = Math.min(ebene, x.tiefe); });
    if (ebene === Infinity) kandidaten.forEach(function (x) { ebene = Math.min(ebene, x.tiefe); });
    var liste = [];
    kandidaten.forEach(function (x) {
      if (x.ausCode && x.tiefe !== ebene) return;
      var blk = { nr: liste.length, start: x.start, ende: x.ende, objStart: x.objStart, objEnde: x.objEnde };
      if (x.ausCode) blk.ausCode = true;
      liste.push(blk);
    });
    return liste;
  }

  /* ---------------------------------------------------------- Felder lesen */

  /* Was die Werkstatt anfassen darf. Alles andere ist Code. */
  var TEXTFELDER = ['kicker', 'titel', 'lead', 'fuss', 'notizen', 'material', 'kurz', 'klasse', 'akt'];

  /**
   * Sucht ein Feld auf der obersten Ebene des Objekts.
   * Liefert {name, schluesselStart, wertStart, wertEnde} oder null.
   * wertEnde ist ausschliesslich.
   */
  function feldStelle(text, maske, objStart, objEnde, name) {
    var tiefe = 0;
    for (var i = objStart; i <= objEnde; i++) {
      if (!maske[i]) continue;
      var c = text[i];
      if (c === '{' || c === '[' || c === '(') { tiefe++; continue; }
      if (c === '}' || c === ']' || c === ')') { tiefe--; continue; }
      if (tiefe !== 1) continue;               // nur die oberste Ebene

      // Passt hier der Name, gefolgt von einem Doppelpunkt?
      if (text.substr(i, name.length) !== name) continue;
      var vor = text[i - 1];
      if (/[A-Za-z0-9_$]/.test(vor)) continue;
      var j = i + name.length;
      while (j <= objEnde && /\s/.test(text[j])) j++;
      if (text[j] !== ':') continue;
      j++;
      while (j <= objEnde && /\s/.test(text[j])) j++;

      // Wert bis zum Komma auf derselben Ebene oder bis zum Objektende
      var t = 0;
      var k = j;
      for (; k <= objEnde; k++) {
        if (!maske[k]) continue;
        var d = text[k];
        if (d === '{' || d === '[' || d === '(') t++;
        else if (d === '}' || d === ']' || d === ')') { if (t === 0) break; t--; }
        else if (d === ',' && t === 0) break;
      }
      var ende = k;
      while (ende > j && /\s/.test(text[ende - 1])) ende--;
      return { name: name, schluesselStart: i, wertStart: j, wertEnde: ende };
    }
    return null;
  }

  /* Eine Zeichenkette, wie sie im Quelltext steht - ohne Zeilenumbruch
     darin, denn den gibt es in JavaScript nur in Schablonen. */
  var EIN_TEIL = /^(?:'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*")/;

  /**
   * Zerlegt 'eins ' + 'zwei' in seine Teile - oder liefert null.
   *
   * Nur Text, Leerraum und + sind erlaubt. Ein laengerer Sprechzettel steht
   * im Quelltext immer so da, und ihn deswegen fuer "nur im Code aenderbar"
   * zu erklaeren, waere unsinnig: Zusammengesetzt ist er nur fuer den
   * Zeilenumbruch, nicht dem Sinn nach.
   *
   * Alles mit einer Variablen darin - 'Seite ' + n - faellt durch, und das
   * soll es auch. Wir raten nicht, was daraus wird.
   */
  function zeichenkettenTeile(roh) {
    var rest = roh.trim();
    if (!rest) return null;
    var teile = [];
    while (true) {
      var m = EIN_TEIL.exec(rest);
      if (!m) return null;
      teile.push(m[0]);
      rest = rest.slice(m[0].length).replace(/^\s+/, '');
      if (!rest.length) return teile;
      if (rest[0] !== '+') return null;
      rest = rest.slice(1).replace(/^\s+/, '');
      if (!rest.length) return null;                 // endet mit einem +
    }
  }

  /** Der Text eines Wertes, oder null, wenn es keiner ist. */
  function textWert(roh) {
    var teile = zeichenkettenTeile(roh);
    if (!teile) return null;
    return teile.map(entkleiden).join('');
  }

  function entkleiden(roh) {
    var inner = roh.trim().slice(1, -1);
    // In einem Durchgang: \\n ist ein Backslash und ein n, kein Umbruch
    return inner.replace(/\\(.)/g, function (_, c) {
      return c === 'n' ? '\n' : c === 't' ? '\t' : c === 'r' ? '\r' : c;
    });
  }

  /**
   * Text zu Quelltext. Mit Einzug wird lang gewordener Text auf mehrere
   * Zeilen verteilt - eine folien.js soll man danach noch lesen koennen,
   * und eine 600 Zeichen lange Zeile kann das niemand.
   *
   * `spalte` ist, wo der Wert in seiner ersten Zeile anfaengt - davor
   * steht noch `lead: `, und das zaehlt zur Zeilenbreite mit.
   */
  function ankleiden(wert, einzug, spalte) {
    var roh = String(wert)
      .replace(/\\/g, '\\\\')
      .replace(/'/g, "\\'")
      .replace(/\r/g, '\\r')
      .replace(/\t/g, '\\t')
      .replace(/\n/g, '\\n');
    var platz = 78 - (einzug ? einzug.length : 0) - 4;
    var platzErste = spalte === undefined ? platz : 78 - spalte - 4;
    if (einzug === undefined || roh.length <= platzErste) return "'" + roh + "'";

    var zeilen = [];
    var laufend = '';
    // Nach einem Absatz darf umgebrochen werden, sonst an Leerzeichen
    var absaetze = roh.split('\\n\\n');
    absaetze.forEach(function (stueck, si) {
      stueck.split(' ').forEach(function (w) {
        var hier = zeilen.length ? platz : platzErste;
        if (laufend && laufend.length + 1 + w.length > hier) {
          zeilen.push(laufend + ' ');
          laufend = w;
        } else {
          laufend = laufend ? laufend + ' ' + w : w;
        }
      });
      if (si < absaetze.length - 1) {
        zeilen.push(laufend + '\\n\\n');
        laufend = '';
      }
    });
    if (laufend) zeilen.push(laufend);

    return zeilen.map(function (z) { return "'" + z + "'"; })
                 .join(' +\n' + einzug);
  }

  /** Der Einzug der Zeile, in der eine Stelle liegt, plus zwei Schritte. */
  function fortsetzungsEinzug(text, stelle) {
    var anfang = text.lastIndexOf('\n', stelle) + 1;
    return text.slice(anfang, stelle).match(/^\s*/)[0] + '  ';
  }

  /* ------------------------------------------------------------- Oeffentlich */

  /**
   * Liest die Datei und liefert je Folie, was die Werkstatt anzeigen kann.
   * [{nr, start, ende, quelltext, felder: {name: {wert, aenderbar}}}]
   */
  function lesen(text) {
    var maske = codeMaske(text);
    return bloecke(text).map(function (b) {
      var felder = {};
      if (!b.ausCode) TEXTFELDER.forEach(function (name) {
        var st = feldStelle(text, maske, b.objStart, b.objEnde, name);
        if (!st) return;
        var roh = text.slice(st.wertStart, st.wertEnde);
        var wert = textWert(roh);
        felder[name] = {
          wert: wert === null ? roh : wert,
          aenderbar: wert !== null
        };
      });
      if (b.ausCode) {
        // Nur zum Anzeigen (Folienliste, Gliederung): ein Titel aus dem
        // Aufruf - aus einem Objekt darin (ueberleitung({titel: …})) oder
        // die erste Zeichenkette (uebergang(T1, k, 1, 'Prinzip', …)).
        // Nie aenderbar: was die Funktion daraus macht, steht woanders.
        var t = codeTitel(text, maske, b);
        if (t) felder.titel = { wert: t, aenderbar: false };
      }
      return {
        nr: b.nr,
        start: b.start,
        ende: b.ende,
        quelltext: text.slice(b.start, b.ende + 1),
        felder: felder,
        ausCode: !!b.ausCode
      };
    });
  }

  function codeTitel(text, maske, b) {
    for (var i = b.objStart; i <= b.objEnde; i++) {
      if (!maske[i] || text[i] !== '{') continue;
      var zu = klammerEnde(text, maske, i, '}');
      if (zu < 0 || zu > b.objEnde) break;
      var namen = ['titel', 'kurz', 'kicker'];
      for (var n = 0; n < namen.length; n++) {
        var st = feldStelle(text, maske, i, zu, namen[n]);
        var w = st && textWert(text.slice(st.wertStart, st.wertEnde));
        if (w) return w;
      }
      break;
    }
    var lits = literaleIn(text, b.objStart, b.objEnde);
    for (var k = 0; k < lits.length; k++) {
      if (lits[k].schablone) continue;
      var wert = textWert(text.slice(lits[k].s, lits[k].e + 1));
      if (wert && wert.trim()) return wert;
    }
    return null;
  }

  /**
   * Setzt ein Textfeld einer Folie. Liefert den neuen Quelltext.
   * Wirft, wenn das Feld nicht aenderbar ist - der Aufrufer muss vorher
   * in lesen() nachsehen.
   */
  function feldSetzen(text, folieNr, name, neuerWert) {
    var maske = codeMaske(text);
    var liste = bloecke(text);
    var b = liste[folieNr];
    if (!b) throw new Error('Folie ' + (folieNr + 1) + ' gibt es nicht.');
    if (b.ausCode) {
      throw new Error('Folie ' + (folieNr + 1) + ' entsteht im Code (' +
        text.slice(b.objStart, Math.min(b.objEnde + 1, b.objStart + 40)) + ') - ändern über den Chat.');
    }

    var st = feldStelle(text, maske, b.objStart, b.objEnde, name);
    if (st) {
      var roh = text.slice(st.wertStart, st.wertEnde);
      if (textWert(roh) === null) {
        throw new Error('Das Feld ' + name + ' der Folie ' + (folieNr + 1) +
          ' ist kein einfacher Text. Es muss im Code geaendert werden.');
      }
      return text.slice(0, st.wertStart) +
             ankleiden(neuerWert, fortsetzungsEinzug(text, st.schluesselStart),
                       st.wertStart - (text.lastIndexOf('\n', st.wertStart - 1) + 1)) +
             text.slice(st.wertEnde);
    }

    // Feld fehlt: hinter der oeffnenden Klammer einfuegen, Einrueckung raten
    var einzug = fortsetzungsEinzug(text, b.start);
    var einfuegung = '\n' + einzug + name + ': ' +
                     ankleiden(neuerWert, einzug + '  ', einzug.length + name.length + 2) + ',';
    return text.slice(0, b.objStart + 1) + einfuegung + text.slice(b.objStart + 1);
  }

  /* ------------------------------------------------- Text mitten im Code */

  /**
   * Welche Stellen im Text Inhalt einer Zeichenkette sind, und in welcher:
   * liste[i] ist das Anfuehrungszeichen (', " oder `), wenn Position i
   * zwischen den Anfuehrungszeichen einer Zeichenkette steht, sonst
   * undefined. Die Anfuehrungszeichen selbst gehoeren nicht dazu, `${…}` in
   * einer Schablone auch nicht - das ist Code.
   *
   * Baut auf codeMaske() auf: Eine Zeichenkette beginnt an einem
   * Anfuehrungszeichen, das nicht Code ist, direkt hinter Code. Was in
   * Kommentaren und regulaeren Ausdruecken steht, faellt so heraus.
   */
  function zeichenketten(text) {
    var maske = codeMaske(text);
    var liste = new Array(text.length);
    var n = text.length;
    for (var i = 0; i < n; i++) {
      var c = text[i];
      if ((c !== "'" && c !== '"' && c !== '`') || maske[i] !== false) continue;
      if (i > 0 && maske[i - 1] === false) continue;     // in Kommentar, Regex, Text
      var j = i + 1;
      var tiefe = 0;                                     // in ${ … } einer Schablone
      while (j < n) {
        var d = text[j];
        if (tiefe === 0 && d === c) break;
        if (d === '\\' && tiefe === 0) { liste[j] = c; liste[j + 1] = c; j += 2; continue; }
        if (c === '`' && tiefe === 0 && d === '$' && text[j + 1] === '{') { tiefe = 1; j += 2; continue; }
        if (tiefe > 0) {
          if (d === '{') tiefe++;
          else if (d === '}') tiefe--;
          j++;
          continue;
        }
        liste[j] = c;
        j++;
      }
      i = j;
    }
    return liste;
  }

  /** Wie ein Text in einer Zeichenkette mit diesem Anfuehrungszeichen steht. */
  function maskieren(s, q) {
    s = s.replace(/\\/g, '\\\\');
    if (q === '`') return s.replace(/`/g, '\\`').replace(/\$\{/g, '\\${');
    return s.split(q).join('\\' + q);
  }

  /** Wie der Browser HTML-Zeichen zeigt und wie sie im Quelltext stehen. */
  function alsEntitaeten(s) {
    return s.replace(/&/g, '&amp;').replace(/ /g, '&nbsp;')
            .replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  /**
   * Sucht einen Textschnipsel in der Folie - nur in Zeichenketten, nie im
   * Code, und nur, wenn er **genau einmal** darin steht.
   *
   * Damit wird aenderbar, was nicht in einem Feld steht: der Satz in einem
   * `inhalt`, die Beschriftung einer Karte, die Zelle einer Tabelle, deren
   * Zeilen aus einem Array entstehen. Wer auf der Folie etwas anklickt,
   * will es aendern koennen und nicht erfahren, in welcher Zeile es steht.
   *
   * Nur in Zeichenketten: Ein angeklicktes "lead" darf nie den Schluessel
   * `lead:` treffen, ein "x" nie eine Variable. Und eine Fundstelle darf
   * nicht ueber das Ende einer Zeichenkette hinausreichen - `'Hal' + 'lo'`
   * ist zusammengesetzt, nicht aenderbar.
   *
   * Gesucht wird in jeder Schreibweise, in der der Text im Quelltext stehen
   * kann: roh, mit maskierten Anfuehrungszeichen passend zur Zeichenkette
   * ('Hans\' Hut'), und mit HTML-Entitaeten (&amp;, &nbsp;).
   *
   * Liefert {stelle: {start, ende, form, quote, entitaeten}} oder
   * {grund: 'kurz' | 'fehlt' | 'mehrfach', anzahl}. Die Positionen gelten
   * fuer den ganzen Text, nicht fuer den Block.
   */
  function textSuchen(text, folieNr, suchtext) {
    var b = bloecke(text)[folieNr];
    if (!b || typeof suchtext !== 'string') return { grund: 'fehlt', anzahl: 0 };
    if (suchtext.trim().length < 2) return { grund: 'kurz', anzahl: 0 };
    var zk = zeichenketten(text);
    var funde = {};                                     // start -> stelle
    var anzahl = 0;
    [false, true].forEach(function (ent) {
      var grund = ent ? alsEntitaeten(suchtext) : suchtext;
      if (ent && grund === suchtext) return;
      ["'", '"', '`'].forEach(function (q) {
        var form = maskieren(grund, q);
        var von = b.start;
        while (true) {
          var p = text.indexOf(form, von);
          if (p < 0 || p + form.length > b.ende + 1) break;
          von = p + 1;
          var ok = true;
          for (var k = p; k < p + form.length; k++) {
            if (zk[k] !== q) { ok = false; break; }
          }
          if (!ok || funde[p]) continue;
          funde[p] = { start: p, ende: p + form.length, form: form, quote: q, entitaeten: ent };
          anzahl++;
        }
      });
    });
    if (anzahl === 1) {
      for (var s in funde) return { stelle: funde[s] };
    }
    return { grund: anzahl ? 'mehrfach' : 'fehlt', anzahl: anzahl };
  }

  /** Wie textSuchen(), aber nur die Stelle oder null. */
  function textFinden(text, folieNr, suchtext) {
    return textSuchen(text, folieNr, suchtext).stelle || null;
  }

  /**
   * Ersetzt einen eindeutigen Textschnipsel. Wirft, wenn er nicht
   * eindeutig ist - der Aufrufer muss vorher textSuchen() fragen.
   *
   * Der neue Text wird so eingesetzt, wie er in genau dieser Zeichenkette
   * stehen muss: Anfuehrungszeichen und Backslash maskiert, in einer
   * Schablone auch ` und ${. Sonst zerlegt ein Anfuehrungszeichen im neuen
   * Text die Datei. Stand der alte Text mit Entitaeten da, bekommt ein
   * nacktes & im neuen auch eines; spitze Klammern bleiben, wie sie sind -
   * die Markierung (<span class="gut">) geht denselben Weg.
   */
  function textErsetzen(text, folieNr, alt, neu) {
    var stelle = textFinden(text, folieNr, alt);
    if (!stelle) {
      throw new Error('Dieser Text kommt nicht genau einmal in einer Zeichenkette der Folie vor.');
    }
    // Zeilenumbrueche wuerden die Zeichenkette sprengen
    var ersatz = String(neu).replace(/\r?\n/g, ' ');
    if (stelle.entitaeten) {
      ersatz = ersatz.replace(/&(?![A-Za-z]+;|#[0-9]+;|#x[0-9A-Fa-f]+;)/g, '&amp;')
                     .replace(/ /g, '&nbsp;');
    }
    ersatz = maskieren(ersatz, stelle.quote);
    return text.slice(0, stelle.start) + ersatz + text.slice(stelle.ende);
  }

  /**
   * Der Bereich, den ein Block im Text einnimmt: von Zeilenanfang bis
   * Zeilenende, samt der Leerzeilen danach.
   *
   * Die Leerzeilen gehoeren dazu, sonst bleibt beim Verschieben der Abstand
   * an der alten Stelle liegen und zwei Folien kleben an der neuen
   * aneinander. Mit ihnen ist Verschieben umkehrbar.
   */
  function blockBereich(text, b) {
    var start = text.lastIndexOf('\n', b.start) + 1;
    var ende = text.indexOf('\n', b.ende);
    ende = ende < 0 ? text.length : ende + 1;
    while (ende < text.length) {
      var umbruch = text.indexOf('\n', ende);
      var zeile = text.slice(ende, umbruch < 0 ? text.length : umbruch + 1);
      if (zeile === '' || !/^\s*$/.test(zeile)) break;
      ende = umbruch < 0 ? text.length : umbruch + 1;
    }
    return { start: start, ende: ende };
  }

  /**
   * Verschiebt eine Folie an eine andere Stelle. Liefert den neuen Quelltext.
   *
   * Kommentare zwischen den Folien bleiben, wo sie sind. Das ist Absicht:
   * Ob ein Kommentar zur Folie darunter gehoert oder einen Abschnitt
   * ueberschreibt ("Akt 2 - Das System"), laesst sich nur raten, und Raten
   * zerstoert Dateien. Wer seine Folien mit Kommentarkoepfen gliedert, zieht
   * sie nach dem Umsortieren von Hand nach - die Werkstatt sagt es dazu.
   */
  function verschieben(text, von, nach) {
    var liste = bloecke(text);
    if (!liste[von] || nach < 0 || nach >= liste.length) {
      throw new Error('Ungueltige Position.');
    }
    if (von === nach) return text;

    var bereich = blockBereich(text, liste[von]);
    var stueck = text.slice(bereich.start, bereich.ende);
    var ohne = text.slice(0, bereich.start) + text.slice(bereich.ende);

    // Position im verkuerzten Text neu bestimmen
    var neue = bloecke(ohne);
    var ziel;
    if (nach >= neue.length) {
      ziel = blockBereich(ohne, neue[neue.length - 1]).ende;
    } else {
      ziel = blockBereich(ohne, neue[nach]).start;
    }
    return ohne.slice(0, ziel) + stueck + ohne.slice(ziel);
  }

  /**
   * Fuegt eine neue Folie ein - nach Folie `nach` (nullbasiert; -1: vor die
   * erste). objekt ist der Text von { bis }. Liefert den neuen Quelltext.
   *
   * Prueft selbst, was es verspricht: genau ein Block mehr, an dieser
   * Stelle genau dieses Objekt, und ausserhalb des Eingefuegten jedes Byte
   * wie vorher. Ein Objekt, das sich selbst schliesst und Code dahinter
   * anhaengt ("{ }); fetch(…); folien.push({"), faellt damit durch.
   */
  function einfuegen(text, nach, objekt) {
    var liste = bloecke(text);
    if (!liste.length) throw new Error('Ohne eine Folie fehlt der Ort zum Einfuegen.');
    if (typeof objekt !== 'string' || objekt[0] !== '{' || objekt[objekt.length - 1] !== '}') {
      throw new Error('Eine Folie ist ein Objekt von { bis }.');
    }
    if (nach < -1 || nach >= liste.length) throw new Error('Ungueltige Position.');
    var bezug = liste[Math.max(nach, 0)];
    var zeilenAnfang = text.lastIndexOf('\n', bezug.start) + 1;
    var einzug = text.slice(zeilenAnfang, bezug.start);
    if (!/^[ \t]*$/.test(einzug)) einzug = '  ';
    var block = einzug + PUSH + objekt + ');\n';
    var pos, neu, stueck;
    if (nach < 0) {
      pos = blockBereich(text, liste[0]).start;
      stueck = block + '\n';
    } else {
      var zeilenEnde = text.indexOf('\n', liste[nach].ende);
      pos = zeilenEnde < 0 ? text.length : zeilenEnde + 1;
      stueck = (zeilenEnde < 0 ? '\n' : '') + '\n' + block;
    }
    neu = text.slice(0, pos) + stueck + text.slice(pos);
    var danach = bloecke(neu);
    var nr = nach + 1;
    // Was schuetzt: ein Block mehr, an seiner Stelle genau dieses Objekt,
    // und jeder alte Block byte-gleich an seiner (um eins versetzten) Stelle
    if (danach.length !== liste.length + 1 ||
        neu.slice(danach[nr].objStart, danach[nr].objEnde + 1) !== objekt ||
        !gleicheBloecke(text, liste, neu, danach, nr)) {
      throw new Error('Die neue Folie reicht ueber ihr Objekt hinaus.');
    }
    return neu;
  }

  /** Stehen die alten Bloecke unveraendert im neuen Text - bis auf den
      an Stelle `luecke` (eingefuegt) bzw. ohne ihn (geloescht)? */
  function gleicheBloecke(alt, altListe, neu, neuListe, luecke) {
    var mehr = neuListe.length - altListe.length;       // +1 eingefuegt, -1 geloescht
    for (var i = 0; i < altListe.length; i++) {
      if (mehr < 0 && i === luecke) continue;
      var j = i < luecke ? i : i + mehr;
      if (!neuListe[j] || alt.slice(altListe[i].start, altListe[i].ende + 1) !==
          neu.slice(neuListe[j].start, neuListe[j].ende + 1)) return false;
    }
    return true;
  }

  /**
   * Loescht eine Folie samt der Leerzeilen danach. Kommentare davor bleiben
   * stehen - aus demselben Grund wie beim Verschieben. Die letzte Folie
   * bleibt: Ein Vortrag ohne Folie hat keinen Ort mehr zum Einfuegen.
   */
  function loeschen(text, nr) {
    var liste = bloecke(text);
    var b = liste[nr];
    if (!b) throw new Error('Ungueltige Position.');
    if (liste.length === 1) throw new Error('Die letzte Folie bleibt.');
    var bereich = blockBereich(text, b);
    // Geloescht wird ganze Zeilen - also nur, wenn auf ihnen nichts steht
    // als dieser Block: kein Code davor oder dahinter, der mitginge
    // (sicherheits-pruefer, 6c), und kein if/else/=>/Komma davor, an dem
    // danach die naechste Folie haengen wuerde
    var zeileEnde = text.indexOf('\n', b.ende);
    var rest = text.slice(b.ende + 1, zeileEnde < 0 ? text.length : zeileEnde);
    if (!/^[ \t]*$/.test(text.slice(bereich.start, b.start)) || !/^\s*(\/\/.*)?$/.test(rest)) {
      throw new Error('Diese Folie teilt sich ihre Zeile mit anderem Code - nur im Quelltext löschbar.');
    }
    var maske = codeMaske(text);
    for (var i = bereich.start - 1; i >= 0; i--) {
      if (!maske[i] || /\s/.test(text[i])) continue;
      if (';{}'.indexOf(text[i]) < 0) {
        throw new Error('Vor dieser Folie steht Code, der zu ihr gehört - nur im Quelltext löschbar.');
      }
      break;
    }
    var neu = text.slice(0, bereich.start) + text.slice(bereich.ende);
    var danach = bloecke(neu);
    if (danach.length !== liste.length - 1 || !gleicheBloecke(text, liste, neu, danach, nr)) {
      throw new Error('Nach dem Löschen stimmen die übrigen Folien nicht mehr.');
    }
    return neu;
  }

  /**
   * Grobe Pruefung vor dem Schreiben: Geht die Klammerbilanz auf und ist die
   * Zahl der Folien unveraendert? Ein fehlendes } macht die Seite weiss,
   * ohne dass etwas in der Konsole steht - das faengt diese Pruefung ab.
   */
  function pruefen(text, erwarteteFolien) {
    var maske = codeMaske(text);
    var zaehler = { '(': 0, '{': 0, '[': 0 };
    var paare = { ')': '(', '}': '{', ']': '[' };
    for (var i = 0; i < text.length; i++) {
      if (!maske[i]) continue;
      var c = text[i];
      if (c in zaehler) zaehler[c]++;
      else if (c in paare) zaehler[paare[c]]--;
      if (zaehler['('] < 0 || zaehler['{'] < 0 || zaehler['['] < 0) {
        return { gut: false, grund: 'Eine Klammer schliesst zu frueh (Position ' + i + ').' };
      }
    }
    for (var k in zaehler) {
      if (zaehler[k] !== 0) {
        return { gut: false, grund: 'Klammerbilanz stimmt nicht: ' + k + ' ist ' + zaehler[k] + '.' };
      }
    }
    var anzahl = bloecke(text).length;
    if (erwarteteFolien !== undefined && anzahl !== erwarteteFolien) {
      return { gut: false, grund: 'Es waeren auf einmal ' + anzahl + ' Folien statt ' + erwarteteFolien + '.' };
    }
    return { gut: true, folien: anzahl };
  }

  /* ======================================================== Elemente ===

     Ein Element einer Folie entfernen oder verschieben (Nutzer, 28.
     November 2026: „man kann texte aendern aber nicht loeschen“, „geht
     verschieben ueber drag and drop?“). Struktur, keine Pixel (Regel 4):
     Verschieben aendert die Reihenfolge im Quelltext.

     Gearbeitet wird auf **Ketten**: Zeichenketten der Folie, die nur mit
     `+` verbunden sind. Ihr Wert ist HTML; darin werden die Elemente samt
     ihrer Stelle im Quelltext erkannt. Ein Element ist nur dann greifbar,
     wenn es ganz in einer Kette steht - was Code zusammensetzt (H.…,
     BAUTEIL.…, Schleifen), bleibt unberuehrt; dafuer gibt es den Chat.

     Welches Element gemeint ist, sagt ein Merkmal aus der Vorschau:
     {tag, text, index, anzahl} - Tag und Text, und unter den gleichen das
     wievielte. Gezaehlt wird in Quelltext und Vorschau; stimmt die Zahl
     nicht ueberein (eines entsteht im Code), wird nicht geraten. */

  var LEER_TAGS = /^(area|base|br|col|embed|hr|img|input|link|meta|source|track|wbr)$/;

  /** Die Zeichenketten zwischen von und bis: [{s (oeffnendes Zeichen),
      e (schliessendes), q, schablone (mit ${)}]. Wie zeichenketten(). */
  function literaleIn(text, von, bis) {
    var maske = codeMaske(text);
    var aus = [];
    for (var i = von; i <= bis; i++) {
      var c = text[i];
      // Wie zeichenketten(): Das oeffnende Zeichen gehoert schon zur
      // Zeichenkette (maske false), das davor ist Code
      if ((c !== "'" && c !== '"' && c !== '`') || maske[i] !== false) continue;
      if (i > 0 && maske[i - 1] === false) continue;
      var j = i + 1, tiefe = 0, schablone = false;
      while (j < text.length) {
        var d = text[j];
        if (tiefe === 0 && d === c) break;
        if (d === '\\' && tiefe === 0) { j += 2; continue; }
        if (c === '`' && tiefe === 0 && d === '$' && text[j + 1] === '{') { tiefe = 1; schablone = true; j += 2; continue; }
        if (tiefe > 0) { if (d === '{') tiefe++; else if (d === '}') tiefe--; }
        j++;
      }
      if (j > bis) break;
      aus.push({ s: i, e: j, q: c, schablone: schablone });
      i = j;
    }
    return aus;
  }

  /** Den Wert einer Zeichenkette lesen, mit der Stelle jedes Zeichens im
      Quelltext: [{z, rs, re}]. null bei einer Form, die wir nicht kennen. */
  function literalLesen(text, lit) {
    var aus = [];
    var i = lit.s + 1;
    while (i < lit.e) {
      var c = text[i];
      if (c !== '\\') { aus.push({ z: c, rs: i, re: i + 1 }); i++; continue; }
      var d = text[i + 1];
      var einfach = { n: '\n', t: '\t', r: '\r', b: '\b', f: '\f', v: '\v', '0': '\0' };
      if (Object.prototype.hasOwnProperty.call(einfach, d) && !(d === '0' && /[0-9]/.test(text[i + 2] || ''))) {
        aus.push({ z: einfach[d], rs: i, re: i + 2 }); i += 2; continue;
      }
      var m;
      if (d === 'x' && (m = /^[0-9a-fA-F]{2}/.exec(text.slice(i + 2, i + 4)))) {
        aus.push({ z: String.fromCharCode(parseInt(m[0], 16)), rs: i, re: i + 4 }); i += 4; continue;
      }
      if (d === 'u' && (m = /^[0-9a-fA-F]{4}/.exec(text.slice(i + 2, i + 6)))) {
        aus.push({ z: String.fromCharCode(parseInt(m[0], 16)), rs: i, re: i + 6 }); i += 6; continue;
      }
      if (d === '\n' || d === 'u' || d === 'x' || /[1-9]/.test(d)) return null;   // selten, lieber nicht
      aus.push({ z: d, rs: i, re: i + 2 }); i += 2;                               // \' \" \\ \` …
    }
    return aus;
  }

  /** Die Ketten einer Folie: [{lits, html, karte}], karte[k] = {lit, rs, re}. */
  // Grenzen gegen quadratische Laufzeit (sicherheits-pruefer, 0.6.7): eine
  // praeparierte folien.js mit 20 000 verschachtelten Tags legte jede Auswahl
  // fuer Sekunden lahm. Was darueber liegt, ist nicht greifbar.
  var KETTE_MAX = 100000;       // Zeichen HTML je Kette
  var ELEMENTE_MAX = 3000;      // Elemente je Kette
  var TIEFE_MAX = 100;          // Verschachtelung

  function ketten(text, b) {
    var lits = literaleIn(text, b.start, b.ende);
    var aus = [];
    var jetzt = null;
    lits.forEach(function (lit) {
      // Nie eine Schablone (`…`): Entfernen konnte aus „$<b>x</b>{…}“ ein
      // ausfuehrbares ${…} machen (sicherheits-pruefer, 0.6.7, M1)
      var zeichen = lit.q === '`' ? null : literalLesen(text, lit);
      var verbunden = jetzt && /^\s*\+\s*$/.test(text.slice(jetzt.lits[jetzt.lits.length - 1].e + 1, lit.s));
      if (!zeichen) { jetzt = null; return; }
      if (!verbunden) {
        // Steht vor der Kette ein „/“, kann codeMaske einen regulaeren
        // Ausdruck fuer eine Division gehalten haben - dann waere die
        // „Zeichenkette“ in Wahrheit Teil davon (M1, Weg B). Nicht greifbar.
        var vor = text.slice(Math.max(b.start, lit.s - 200), lit.s).replace(/\s+$/, '');
        if (vor.slice(-1) === '/') { jetzt = null; return; }
        jetzt = { lits: [], html: '', karte: [] };
        aus.push(jetzt);
      }
      var nr = jetzt.lits.length;
      jetzt.lits.push(lit);
      zeichen.forEach(function (z) {
        jetzt.html += z.z;
        jetzt.karte.push({ lit: nr, rs: z.rs, re: z.re });
      });
    });
    return aus.filter(function (k) { return k.html.length <= KETTE_MAX; });
  }

  function entitaetenLesen(s) {
    return s.replace(/&(#x[0-9a-fA-F]+|#[0-9]+|amp|lt|gt|quot|apos|nbsp|shy);/g, function (_, e) {
      if (e[0] === '#') {
        var n = e[1] === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
        try { return String.fromCodePoint(n); } catch (x) { return ''; }
      }
      return { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', shy: '­' }[e];
    });
  }

  /** Wie textContent, zum Vergleichen: Tags weg, Entitaeten gelesen,
      Leerraum zu einem Leerzeichen. */
  function normText(s) {
    return String(s).replace(/\s+/g, ' ').trim();
  }

  /** Die Elemente im HTML einer Kette: [{tag, start, ende, text}] - nur
      solche, die in der Kette auch enden (ende > start). */
  function elementeIn(html) {
    var aus = [];
    var stapel = [];
    var i = 0, n = html.length;
    while (i < n) {
      var p = html.indexOf('<', i);
      if (p < 0) break;
      if (html.startsWith('<!--', p)) {
        var k = html.indexOf('-->', p + 4);
        i = k < 0 ? n : k + 3;
        continue;
      }
      var m = /^<(\/?)([A-Za-z][A-Za-z0-9-]*)/.exec(html.slice(p, p + 40));
      if (!m) { i = p + 1; continue; }
      // Ende des Tags, Anfuehrungszeichen in Attributen beachten
      var j = p + m[0].length, q = null;
      while (j < n) {
        var c = html[j];
        if (q) { if (c === q) q = null; }
        else if (c === '"' || c === "'") q = c;
        else if (c === '>') break;
        j++;
      }
      if (j >= n) break;                                    // Tag laeuft in Code hinein
      var tag = m[2].toLowerCase();
      if (m[1]) {
        for (var s = stapel.length - 1; s >= 0; s--) {
          if (stapel[s].tag === tag) {
            stapel[s].ende = j + 1;
            stapel[s].innenEnde = p;
            aus.push(stapel[s]);
            stapel.length = s;
            break;
          }
        }
      } else if (LEER_TAGS.test(tag) || html[j - 1] === '/') {
        aus.push({ tag: tag, start: p, ende: j + 1, innenStart: j + 1, innenEnde: j + 1 });
      } else {
        if (stapel.length >= TIEFE_MAX) return [];
        stapel.push({ tag: tag, start: p, innenStart: j + 1 });
      }
      if (aus.length + stapel.length > ELEMENTE_MAX) return [];
      i = j + 1;
    }
    aus.sort(function (a, b) { return a.start - b.start; });
    return aus;
  }

  /** Der Text eines Elements - erst, wenn er gebraucht wird (nur fuer
      Elemente mit dem gesuchten Tag). */
  function elementText(html, e) {
    if (e.text === undefined) {
      e.text = normText(entitaetenLesen(html.slice(e.innenStart, e.innenEnde).replace(/<[^>]*>/g, '')));
    }
    return e.text;
  }

  /** Das Element zum Merkmal: {kette, element} oder {grund}. */
  function elementSuchen(text, folieNr, merkmal) {
    var b = bloecke(text)[folieNr];
    if (!b || !merkmal || typeof merkmal.tag !== 'string') return { grund: 'fehlt' };
    var tag = merkmal.tag.toLowerCase();
    var soll = normText(merkmal.text || '');
    var funde = [];
    ketten(text, b).forEach(function (k) {
      elementeIn(k.html).forEach(function (e) {
        if (e.tag === tag && elementText(k.html, e) === soll) funde.push({ kette: k, element: e });
      });
    });
    if (!funde.length) return { grund: 'code' };
    var anzahl = merkmal.anzahl | 0, index = merkmal.index | 0;
    if (funde.length === anzahl && index >= 0 && index < anzahl) return funde[index];
    return { grund: 'mehrfach', anzahl: funde.length };
  }

  var ELEMENT_GRUND = {
    fehlt: 'Dieses Element gibt es in der Folie nicht.',
    code: 'Dieses Element entsteht im Code (etwa ein Bauteil oder ein Helfer) - entfernen oder verschieben geht über den Chat.',
    mehrfach: 'Dieses Element steht mehrfach gleich da oder entsteht teils im Code - welches gemeint ist, lässt sich nicht sicher sagen. Über den Chat geht es.'
  };

  /** Von wo bis wo im Quelltext ein Stueck [a, b) des HTML einer Kette
      steht - je Zeichenkette ein Bereich, ganz geleerte Zeichenketten
      samt ihrem `+` (die einzige bleibt als ''). */
  function bereicheFuer(text, k, a, b) {
    var je = {};
    for (var p = a; p < b; p++) {
      var z = k.karte[p];
      var x = je[z.lit] || (je[z.lit] = { von: z.rs, bis: z.re });
      x.von = Math.min(x.von, z.rs);
      x.bis = Math.max(x.bis, z.re);
    }
    var voll = k.lits.map(function (lit, i) {
      var x = je[i];
      return !!x && x.von === lit.s + 1 && x.bis === lit.e;
    });
    if (voll.every(function (v) { return v; })) {
      return [{ von: k.lits[0].s, bis: k.lits[k.lits.length - 1].e + 1, neu: k.lits[0].q + k.lits[0].q }];
    }
    var aus = [];
    k.lits.forEach(function (lit, i) {
      var x = je[i];
      if (!x) return;
      if (!voll[i]) { aus.push({ von: x.von, bis: x.bis, neu: '' }); return; }
      // Ganz leer: die Zeichenkette und ein `+` weg - das folgende, beim
      // letzten das davor. Stand sie allein auf ihrer Zeile, die ganze Zeile.
      if (i < k.lits.length - 1) {
        var zeile = zeileVon(text, lit);
        if (zeile) aus.push(zeile);
        else aus.push({ von: lit.s, bis: k.lits[i + 1].s, neu: '' });
      } else aus.push({ von: k.lits[i - 1].e + 1, bis: lit.e + 1, neu: '' });
    });
    return aus;
  }

  /** Was eine Zeichenkette sprengt, als Escape: \n, \r und die beiden
      Unicode-Zeilentrenner (sicherheits-pruefer, 0.6.7, N1). */
  function zeilenfest(s) {
    return s.replace(/\n/g, '\\n').replace(/\r/g, '\\r')
            // Die Unicode-Zeilentrenner ohne Escape in diesem Quelltext - ein
            // Werkzeug wandelt solche Escapes leicht in echte Zeichen um
            .replace(new RegExp(String.fromCharCode(0x2028), 'g'), '\\u2028')
            .replace(new RegExp(String.fromCharCode(0x2029), 'g'), '\\u2029');
  }

  /** Steht eine Zeichenkette allein auf ihrer Zeile ('…' +), der Bereich
      der ganzen Zeile samt Umbruch - sonst null. */
  function zeileVon(text, lit) {
    var anfang = text.lastIndexOf('\n', lit.s - 1) + 1;
    if (!/^[ \t]*$/.test(text.slice(anfang, lit.s))) return null;
    var m = /^[ \t]*\+[ \t]*\r?\n/.exec(text.slice(lit.e + 1, lit.e + 40));
    return m ? { von: anfang, bis: lit.e + 1 + m[0].length, neu: '' } : null;
  }

  /** Die Einrueckung der Zeile, in der eine Zeichenkette beginnt. */
  function einzugVon(text, lit) {
    var anfang = text.lastIndexOf('\n', lit.s - 1) + 1;
    var vor = text.slice(anfang, lit.s);
    return /^[ \t]*$/.test(vor) ? vor : null;
  }

  /** Aenderungen anwenden: von hinten nach vorn, Ueberlappungen vereint. */
  function anwendenAuf(text, aenderungen) {
    var liste = aenderungen.slice().sort(function (x, y) { return x.von - y.von || x.bis - y.bis; });
    var vereint = [];
    liste.forEach(function (x) {
      var l = vereint[vereint.length - 1];
      if (l && x.von < l.bis && x.bis > l.von && !l.neu && !x.neu) {
        l.bis = Math.max(l.bis, x.bis);
      } else vereint.push({ von: x.von, bis: x.bis, neu: x.neu });
    });
    for (var i = vereint.length - 1; i >= 0; i--) {
      var x = vereint[i];
      text = text.slice(0, x.von) + x.neu + text.slice(x.bis);
    }
    return text;
  }

  /** Die Selbstpruefung: dieselbe Zahl Folien, ausserhalb der Folie alles
      byte-gleich, die Klammern stimmen. */
  /** Der Code einer Folie ohne den Inhalt ihrer Zeichenketten: Jede Kette
      (Zeichenketten mit +) wird zu einem Zeichen, Schablonen bleiben ganz
      stehen, Leerraum zaehlt nicht. Entfernen und Verschieben duerfen nur
      Zeichenketten aendern - dieses Geruest muss gleich bleiben. */
  function geruest(text, b) {
    var lits = literaleIn(text, b.start, b.ende);
    var teile = [], pos = b.start;
    lits.forEach(function (lit) {
      teile.push(text.slice(pos, lit.s));
      teile.push(lit.q === '`' ? text.slice(lit.s, lit.e + 1) : '\u0001');
      pos = lit.e + 1;
    });
    teile.push(text.slice(pos, b.ende + 1));
    return teile.join('').replace(/\u0001(\s*\+\s*\u0001)+/g, '\u0001').replace(/\s+/g, '');
  }

  function elementPruefen(alt, neu, folieNr) {
    var ba = bloecke(alt), bn = bloecke(neu);
    if (ba.length !== bn.length) throw new Error('Danach stimmte die Zahl der Folien nicht - nichts geändert.');
    var a = ba[folieNr], n = bn[folieNr];
    if (alt.slice(0, a.start) !== neu.slice(0, n.start) || alt.slice(a.ende) !== neu.slice(n.ende)) {
      throw new Error('Die Änderung reichte über die Folie hinaus - nichts geändert.');
    }
    var p = pruefen(neu, ba.length);
    if (!p.gut) throw new Error('Danach stimmte der Quelltext nicht (' + p.grund + ') - nichts geändert.');
    // Zweites Netz (sicherheits-pruefer, 0.6.7, M1): Es gibt keinen Diff -
    // also darf sich ausserhalb der Zeichenketten nichts aendern
    if (geruest(alt, a) !== geruest(neu, n)) {
      throw new Error('Danach hätte sich Code der Folie geändert, nicht nur Text - nichts geändert.');
    }
    // Und die Datei muss sich lesen lassen (ein Wagenruecklauf in einer
    // Zeichenkette machte die Seite weiss, N1). Geparst, nicht ausgefuehrt.
    try { new Function(neu); }
    catch (e) { throw new Error('Danach wäre der Quelltext ungültig (' + (e && e.message || e) + ') - nichts geändert.'); }
  }

  /** Ob ein Element greifbar ist: null oder ein Satz, warum nicht. */
  function elementGrund(text, folieNr, merkmal) {
    var f = elementSuchen(text, folieNr, merkmal);
    return f.element ? null : ELEMENT_GRUND[f.grund] || ELEMENT_GRUND.fehlt;
  }

  /** Ein Element entfernen. Wirft mit Satz, wenn es nicht eindeutig geht. */
  function elementEntfernen(text, folieNr, merkmal) {
    var f = elementSuchen(text, folieNr, merkmal);
    if (!f.element) throw new Error(ELEMENT_GRUND[f.grund] || ELEMENT_GRUND.fehlt);
    var neu = anwendenAuf(text, bereicheFuer(text, f.kette, f.element.start, f.element.ende));
    elementPruefen(text, neu, folieNr);
    return neu;
  }

  /**
   * Ein Element vor oder hinter ein anderes setzen (wo: 'davor' | 'danach').
   * Beide muessen greifbar sein; das Ziel darf nicht im Element liegen.
   */
  function elementVerschieben(text, folieNr, merkmal, ziel, wo) {
    var f = elementSuchen(text, folieNr, merkmal);
    if (!f.element) throw new Error(ELEMENT_GRUND[f.grund] || ELEMENT_GRUND.fehlt);
    var z = elementSuchen(text, folieNr, ziel);
    if (!z.element) throw new Error('Das Ziel: ' + (ELEMENT_GRUND[z.grund] || ELEMENT_GRUND.fehlt));
    // Dieselbe Kette? Jede Suche baut ihre Ketten neu - also an ihrer Stelle
    // im Quelltext erkennen, nicht am Objekt
    var gleich = z.kette.lits[0].s === f.kette.lits[0].s;
    if (gleich && z.element.start >= f.element.start && z.element.ende <= f.element.ende) {
      throw new Error('Ein Element lässt sich nicht in sich selbst verschieben.');
    }
    var stueck = f.kette.html.slice(f.element.start, f.element.ende);
    var p = wo === 'davor' ? z.element.start : z.element.ende;
    var k = z.kette, stelle, q, einfuegen = null;
    if (p < k.html.length) { stelle = k.karte[p].rs; q = k.lits[k.karte[p].lit].q; }
    else { stelle = k.lits[k.lits.length - 1].e; q = k.lits[k.lits.length - 1].q; }
    // Liegt die Stelle an der Grenze einer Zeichenkette, die allein auf
    // ihrer Zeile steht: das Element als eigene Zeile mit der Einrueckung
    // des Nachbarn - statt angeklebt an ihn
    var vorLit = p < k.html.length ? k.lits[k.karte[p].lit] : null;
    var nachLit = p > 0 ? k.lits[k.karte[p - 1].lit] : null;
    var eigen = function (lit) { return lit.q + zeilenfest(maskieren(stueck, lit.q)) + lit.q; };
    var zeilenAnfang = function (lit) { return text.lastIndexOf('\n', lit.s - 1) + 1; };
    // An der Grenze zweier Zeichenketten passen beide - „danach“ richtet sich
    // nach dem Ziel davor, „davor“ nach dem Ziel danach
    var amAnfang = vorLit && k.karte[p].rs === vorLit.s + 1 && einzugVon(text, vorLit) !== null && vorLit.q !== '`';
    var amEnde = nachLit && k.karte[p - 1].re === nachLit.e && einzugVon(text, nachLit) !== null && nachLit.q !== '`';
    if (amAnfang && (wo === 'davor' || !amEnde)) {
      einfuegen = { von: zeilenAnfang(vorLit), bis: zeilenAnfang(vorLit),
                    neu: einzugVon(text, vorLit) + eigen(vorLit) + ' +\n' };
    } else if (amEnde) {
      var ni = k.lits.indexOf(nachLit);
      if (ni < k.lits.length - 1 && einzugVon(text, k.lits[ni + 1]) !== null) {
        einfuegen = { von: zeilenAnfang(k.lits[ni + 1]), bis: zeilenAnfang(k.lits[ni + 1]),
                      neu: einzugVon(text, nachLit) + eigen(nachLit) + ' +\n' };
      } else if (ni === k.lits.length - 1) {
        einfuegen = { von: nachLit.e + 1, bis: nachLit.e + 1, neu: ' +\n' + einzugVon(text, nachLit) + eigen(nachLit) };
      }
    }
    if (einfuegen) stelle = einfuegen.von;
    if (gleich && p > f.element.start && p < f.element.ende) {
      throw new Error('Ein Element lässt sich nicht in sich selbst verschieben.');
    }
    var aenderungen = bereicheFuer(text, f.kette, f.element.start, f.element.ende);
    // Die Einfuegestelle darf nicht in einem Bereich liegen, der wegfaellt
    aenderungen.forEach(function (x) {
      if (stelle > x.von && stelle < x.bis) throw new Error('Diese Stelle lässt sich nicht sicher treffen - über den Chat geht es.');
    });
    aenderungen.push(einfuegen || { von: stelle, bis: stelle, neu: zeilenfest(maskieren(stueck, q)) });
    var neu = anwendenAuf(text, aenderungen);
    elementPruefen(text, neu, folieNr);
    return neu;
  }

  var FQ = {
    codeMaske: codeMaske,
    bloecke: bloecke,
    lesen: lesen,
    feldSetzen: feldSetzen,
    zeichenketten: zeichenketten,
    textSuchen: textSuchen,
    textFinden: textFinden,
    textErsetzen: textErsetzen,
    verschieben: verschieben,
    einfuegen: einfuegen,
    loeschen: loeschen,
    pruefen: pruefen,
    ketten: ketten,
    elementeIn: elementeIn,
    elementGrund: elementGrund,
    elementEntfernen: elementEntfernen,
    elementVerschieben: elementVerschieben,
    TEXTFELDER: TEXTFELDER
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = FQ;
  global.FQ = FQ;
})(typeof globalThis !== 'undefined' ? globalThis : this);
