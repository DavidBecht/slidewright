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
   * Alle folien.push({...}) der Datei, in Reihenfolge.
   * Je Block: {nr, start, ende, objStart, objEnde}
   *   start..ende   schliesst "folien.push(" bis ");" ein
   *   objStart..objEnde  nur das { ... } dazwischen
   * Alle Angaben sind Zeichenpositionen, ende und objEnde einschliesslich.
   */
  function bloecke(text) {
    var maske = codeMaske(text);
    var liste = [];
    var von = 0;
    while (true) {
      var p = text.indexOf(PUSH, von);
      if (p < 0) break;
      von = p + PUSH.length;
      if (!maske[p]) continue;                 // steht in einer Zeichenkette

      // Erste geschweifte Klammer nach dem Aufruf
      var objStart = -1;
      for (var i = p + PUSH.length; i < text.length; i++) {
        if (!maske[i]) continue;
        if (text[i] === '{') { objStart = i; break; }
        if (!/\s/.test(text[i])) break;        // etwas anderes - kein Objekt
      }
      if (objStart < 0) continue;

      var objEnde = klammerEnde(text, maske, objStart, '}');
      if (objEnde < 0) continue;

      var klammerZu = klammerEnde(text, maske, p + PUSH.length - 1, ')');
      if (klammerZu < 0) continue;

      // Semikolon und Zeilenende mitnehmen, damit Verschieben sauber bleibt
      var ende = klammerZu;
      if (text[ende + 1] === ';') ende++;

      liste.push({
        nr: liste.length,
        start: p,
        ende: ende,
        objStart: objStart,
        objEnde: objEnde
      });
      von = ende;
    }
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
      TEXTFELDER.forEach(function (name) {
        var st = feldStelle(text, maske, b.objStart, b.objEnde, name);
        if (!st) return;
        var roh = text.slice(st.wertStart, st.wertEnde);
        var wert = textWert(roh);
        felder[name] = {
          wert: wert === null ? roh : wert,
          aenderbar: wert !== null
        };
      });
      return {
        nr: b.nr,
        start: b.start,
        ende: b.ende,
        quelltext: text.slice(b.start, b.ende + 1),
        felder: felder
      };
    });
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
    TEXTFELDER: TEXTFELDER
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = FQ;
  global.FQ = FQ;
})(typeof globalThis !== 'undefined' ? globalThis : this);
