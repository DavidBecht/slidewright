/* markdown.js -- Markdown fuer den Dateibetrachter der Werkstatt.

   window.MD.setzen(text, basis) -> HTML. Nicht H.markdown aus kern/: Das
   kann nur, was ein Sprechzettel braucht, und laesst HTML durch. Ein
   Skriptum hat Codebloecke, Tabellen, Links und manchmal rohes HTML -
   hier wird ALLES maskiert, bevor ausgezeichnet wird; rohes HTML steht als
   Text da. Gesetzt wird in einem Rahmen ohne Skripte mit CSP, aber das ist
   das zweite Netz, nicht das erste.

   Jeder Block traegt data-von/data-bis (Zeilen der Datei, ab 1): So
   springt eine Quelle „k3.md (Zeilen 45-77)“ an die Stelle. Links auf
   Dateien im Projekt tragen data-rel (aufgeloest gegen basis, den Ordner
   der Datei); Links ins Netz sind nur Text mit Adresse im Tooltip - der
   Betrachter oeffnet nichts im Netz. Bilder stehen als [Bild: alt]. */

(function () {
  'use strict';

  function maske(t) {
    return String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  /** Ein relativer Pfad gegen den Ordner der Datei - oder null, wenn er
      hinaus zeigt, absolut ist oder ins Netz geht. */
  function aufloesen(basis, ziel) {
    ziel = String(ziel).split('#')[0].split('?')[0];
    if (!ziel || /^[a-z][a-z0-9+.-]*:/i.test(ziel) || /^[\/\\]/.test(ziel)) return null;
    try { ziel = decodeURIComponent(ziel); } catch (e) { return null; }
    var teile = (basis ? basis.split('/') : []).concat(ziel.replace(/\\/g, '/').split('/'));
    var aus = [];
    for (var i = 0; i < teile.length; i++) {
      var t = teile[i];
      if (!t || t === '.') continue;
      if (t === '..') { if (!aus.length) return null; aus.pop(); continue; }
      aus.push(t);
    }
    return aus.join('/') || null;
  }

  /** Inline: Code zuerst (darin nichts weiter), dann Links, fett, kursiv.
      Eingabe ist roher Text, Ausgabe HTML. */
  function inline(text, basis) {
    var teile = String(text).split(/(`+)([\s\S]*?)\1/);
    // split mit zwei Gruppen: [text, ticks, code, text, ticks, code, …]
    var aus = '';
    for (var i = 0; i < teile.length; i += 3) {
      aus += inlineText(teile[i], basis);
      if (i + 2 < teile.length) aus += '<code>' + maske(teile[i + 2]) + '</code>';
    }
    return aus;
  }

  function inlineText(t, basis) {
    if (!t) return '';
    var aus = '';
    var re = /(!?)\[([^\]\n]{0,300})\]\(([^)\s]{0,500})(?:\s+"[^"\n]{0,200}")?\)/g;
    var letzt = 0, m;
    while ((m = re.exec(t))) {
      aus += betont(t.slice(letzt, m.index));
      if (m[1]) {
        aus += '<span class="md-bild">[Bild: ' + maske(m[2] || m[3]) + ']</span>';
      } else {
        var rel = aufloesen(basis, m[3]);
        aus += rel
          ? '<a href="#" class="md-datei" data-rel="' + maske(rel) + '" title="' + maske(rel) + '">' + betont(m[2]) + '</a>'
          : '<span class="md-link" title="' + maske(m[3]) + '">' + betont(m[2]) + '</span>';
      }
      letzt = m.index + m[0].length;
    }
    return aus + betont(t.slice(letzt));
  }

  function betont(t) {
    return maske(t)
      .replace(/\*\*([^*\n]+?)\*\*/g, '<b>$1</b>')
      .replace(/__([^_\n]+?)__/g, '<b>$1</b>')
      .replace(/(^|[^\w*])\*([^*\n]+?)\*(?!\w)/g, '$1<i>$2</i>')
      .replace(/(^|[^\w])_([^_\n]+?)_(?!\w)/g, '$1<i>$2</i>');
  }

  function zellen(zeile) {
    var z = zeile.trim().replace(/^\|/, '').replace(/\|$/, '');
    return z.split(/(?<!\\)\|/).map(function (c) { return c.trim().replace(/\\\|/g, '|'); });
  }

  var TIEFE_MAX = 20;          // Zitat in Zitat … - sonst Rekursion ohne Grenze

  function setzen(text, basis, tiefe) {
    tiefe = tiefe || 0;
    var zeilen = String(text || '').replace(/\r\n?/g, '\n').split('\n');
    var aus = [];
    var i = 0;
    function block(tag, von, bis, innen, klasse) {
      aus.push('<' + tag + ' data-von="' + von + '" data-bis="' + bis + '"' +
               (klasse ? ' class="' + klasse + '"' : '') + '>' + innen + '</' + tag + '>');
    }
    while (i < zeilen.length) {
      var z = zeilen[i];
      var von = i + 1;
      if (!z.trim()) { i++; continue; }

      var zaun = z.match(/^\s{0,3}(`{3,}|~{3,})\s*([\w+#.-]*)/);
      if (zaun) {
        var code = [];
        i++;
        while (i < zeilen.length && zeilen[i].trim().indexOf(zaun[1]) !== 0) { code.push(zeilen[i]); i++; }
        i++;                                   // der schliessende Zaun
        block('pre', von, Math.min(i, zeilen.length), '<code>' + maske(code.join('\n')) + '</code>',
              zaun[2] ? 'md-code sprache-' + maske(zaun[2]) : 'md-code');
        continue;
      }
      var kopf = z.match(/^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$/);
      if (kopf) {
        block('h' + kopf[1].length, von, von, inline(kopf[2], basis));
        i++;
        continue;
      }
      if (/^\s{0,3}([-*_])(\s*\1){2,}\s*$/.test(z)) {
        aus.push('<hr data-von="' + von + '" data-bis="' + von + '">');
        i++;
        continue;
      }
      if (/^\s{0,3}>/.test(z)) {
        var zit = [];
        while (i < zeilen.length && /^\s{0,3}>/.test(zeilen[i])) { zit.push(zeilen[i].replace(/^\s{0,3}>\s?/, '')); i++; }
        block('blockquote', von, i, tiefe < TIEFE_MAX ? setzenInnen(zit.join('\n'), basis, tiefe + 1)
                                                      : '<p>' + maske(zit.join(' ')) + '</p>');
        continue;
      }
      if (/\|/.test(z) && i + 1 < zeilen.length && /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/.test(zeilen[i + 1])) {
        var kopfz = zellen(z);
        i += 2;
        var rumpf = [];
        while (i < zeilen.length && zeilen[i].trim() && /\|/.test(zeilen[i])) { rumpf.push(zellen(zeilen[i])); i++; }
        block('table', von, i,
              '<thead><tr>' + kopfz.map(function (c) { return '<th>' + inline(c, basis) + '</th>'; }).join('') +
              '</tr></thead><tbody>' + rumpf.map(function (r) {
                return '<tr>' + r.map(function (c) { return '<td>' + inline(c, basis) + '</td>'; }).join('') + '</tr>';
              }).join('') + '</tbody>');
        continue;
      }
      var liste = z.match(/^(\s*)([-*+]|\d+[.)])\s+/);
      if (liste) {
        var geordnet = /\d/.test(liste[2]);
        var punkte = [];
        while (i < zeilen.length) {
          var lz = zeilen[i];
          var lm = lz.match(/^(\s*)([-*+]|\d+[.)])\s+(.*)$/);
          if (lm) {
            punkte.push({ tiefe: Math.min(4, Math.floor(lm[1].replace(/\t/g, '    ').length / 2)), text: lm[3], z: i + 1 });
          } else if (lz.trim() && /^\s+/.test(lz) && punkte.length) {
            punkte[punkte.length - 1].text += ' ' + lz.trim();
          } else break;
          i++;
        }
        block(geordnet ? 'ol' : 'ul', von, i, punkte.map(function (p) {
          return '<li data-von="' + p.z + '" style="margin-left:' + (p.tiefe * 1.4) + 'em">' + inline(p.text, basis) + '</li>';
        }).join(''));
        continue;
      }
      // Absatz: bis zur Leerzeile oder zum naechsten Block
      var absatz = [];
      while (i < zeilen.length && zeilen[i].trim() &&
             !/^\s{0,3}(#{1,6}\s|>|`{3,}|~{3,})/.test(zeilen[i]) &&
             !(absatz.length && /^(\s*)([-*+]|\d+[.)])\s+/.test(zeilen[i]))) {
        absatz.push(zeilen[i].trim());
        i++;
      }
      if (!absatz.length) { absatz.push(zeilen[i]); i++; }
      block('p', von, i, inline(absatz.join(' '), basis));
    }
    return aus.join('\n');
  }

  // In einem Zitat: dieselben Regeln, ohne Zeilennummern der Datei
  function setzenInnen(text, basis, tiefe) {
    return setzen(text, basis, tiefe).replace(/ data-(von|bis)="\d+"/g, '');
  }

  window.MD = { setzen: setzen, maske: maske, aufloesen: aufloesen };
})();
