/* Alte Adressen der Doku (doku.html#vortrag-bauen.md, bis 0.15.3 per
   JavaScript gesetzt) fuehren auf ihre eigene Seite - seit 5. Dezember
   2026 unter de/, weil Englisch die Hauptsprache der Seite ist. */
(function () {
  'use strict';
  var ziele = { 'erste-schritte.md': 'de/erste-schritte.html', 'vortrag-bauen.md': 'de/vortrag-bauen.html',
                'CHANGELOG.md': 'de/aenderungen.html' };
  var ziel = ziele[location.hash.slice(1)];
  if (ziel) location.replace(ziel);
})();
