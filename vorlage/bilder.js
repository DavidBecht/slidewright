/* Zeichnungen, die nur dieser Vortrag braucht.

   Die Regel: Was in jedem Fach vorkommt, steht in ../kern/helfer.js. Was zum
   Thema gehoert - eine Gitterwelt, eine Registerdatei, ein Zustandsdiagramm -
   steht hier. Alles liefert HTML-Text zurueck.

   Hier steht genau ein Beispiel, damit das Muster sichtbar ist. */

window.BILD = (function () {
  'use strict';

  var F = H.F;

  /**
   * Drei Kaesten mit Pfeilen dazwischen - das haeufigste Bild ueberhaupt.
   *   schritte  [{name, unter}]
   * Jeder Kasten bekommt ein data-ab, erscheint also nacheinander.
   */
  function ablauf(schritte) {
    var kb = 200, kh = 78, luft = 70;
    var breite = schritte.length * kb + (schritte.length - 1) * luft;
    var t = ['<svg viewBox="0 0 ' + breite + ' 110" width="' + breite + '" height="110">'];

    schritte.forEach(function (s, i) {
      var x = i * (kb + luft);
      t.push('<g data-ab="' + i + '" class="ruhig">' + H.kasten({
        x: x, y: 16, b: kb, h: kh,
        text: s.name, unter: s.unter,
        rand: i === schritte.length - 1 ? F.gut : F.primaer,
        textfarbe: i === schritte.length - 1 ? F.gut : F.tinte
      }) + '</g>');
      if (i > 0) {
        t.push('<g data-ab="' + i + '" class="ruhig">' +
          H.pfeil(x - luft + 8, 55, x - 10, 55, F.leise, 's') + '</g>');
      }
    });

    t.push('</svg>');
    return t.join('');
  }

  return { ablauf: ablauf };
})();
