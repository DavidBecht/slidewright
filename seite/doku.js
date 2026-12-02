/* Die Doku auf der Projektseite: Markdown aus dem Repository, gesetzt mit
   werkstatt/ui/markdown.js (maskiert alles). Welches Dokument, steht im
   Anker (#vortrag-bauen.md); nur Dateien aus der Liste werden geladen. */
(function () {
  'use strict';
  var knoepfe = Array.prototype.slice.call(document.querySelectorAll('[data-datei]'));
  var erlaubt = knoepfe.map(function (k) { return k.dataset.datei; });
  var inhalt = document.getElementById('inhalt');

  function zeigen(datei) {
    if (erlaubt.indexOf(datei) < 0) datei = erlaubt[0];
    knoepfe.forEach(function (k) { k.setAttribute('aria-current', String(k.dataset.datei === datei)); });
    fetch(datei).then(function (r) {
      if (!r.ok) throw new Error(r.status);
      return r.text();
    }).then(function (text) {
      inhalt.innerHTML = window.MD.setzen(text, '');
      window.scrollTo(0, 0);
    }).catch(function (e) { inhalt.textContent = 'Nicht geladen: ' + datei + ' (' + e.message + ')'; });
  }
  knoepfe.forEach(function (k) {
    k.addEventListener('click', function () { location.hash = k.dataset.datei; });
  });
  window.addEventListener('hashchange', function () { zeigen(location.hash.slice(1)); });
  zeigen(location.hash.slice(1));
})();
