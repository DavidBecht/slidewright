/* Alte Adressen der Doku (doku.html#vortrag-bauen.md, bis 0.15.3 per
   JavaScript gesetzt) fuehren auf ihre eigene Seite. Die Doku selbst steht
   seit dem 4. Dezember 2026 fertig im HTML (werkzeug/seite_bauen.py). */
(function () {
  'use strict';
  var ziele = { 'erste-schritte.md': 'erste-schritte.html', 'vortrag-bauen.md': 'vortrag-bauen.html',
                'CHANGELOG.md': 'aenderungen.html' };
  var ziel = ziele[location.hash.slice(1)];
  if (ziel) location.replace(ziel);
})();
