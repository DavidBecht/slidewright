/* Die Doku auf der Projektseite: Markdown aus dem Repository, gesetzt mit
   werkstatt/ui/markdown.js (maskiert alles). Welches Dokument, steht im
   Anker (#vortrag-bauen.md); nur Dateien aus der Liste werden geladen.

   Die Dateien liegen auf der Seite wie im Repository (docs/…, CHANGELOG.md),
   damit Bilder (docs/bilder/…) und Links hier wie auf GitHub stimmen.
   Bilder nur aus docs/bilder/, Links ins Netz nur https, Links auf andere
   Dateien des Repositorys gehen zu GitHub. */
(function () {
  'use strict';
  var REPO = 'https://github.com/DavidBecht/slidewright/blob/main/';
  var knoepfe = Array.prototype.slice.call(document.querySelectorAll('[data-datei]'));
  var pfade = {};
  knoepfe.forEach(function (k) { pfade[k.dataset.datei] = k.dataset.pfad; });
  var erlaubt = knoepfe.map(function (k) { return k.dataset.datei; });
  var inhalt = document.getElementById('inhalt');
  var M = window.MD.maske;

  function ordner(pfad) { return pfad.indexOf('/') < 0 ? '' : pfad.slice(0, pfad.lastIndexOf('/')); }

  var optionen = {
    bild: function (rel, alt) {
      if (!rel || !/^docs\/bilder\/[\w.-]+\.(png|jpe?g|webp)$/i.test(rel)) return null;
      return '<img class="bild" src="' + M(rel) + '" alt="' + M(alt) + '" loading="lazy">';
    },
    link: function (rel, ziel, innen) {
      if (/^https:\/\//i.test(ziel)) return '<a href="' + M(ziel) + '" rel="noopener">' + innen + '</a>';
      if (!rel) return null;
      for (var i = 0; i < erlaubt.length; i++) {
        if (pfade[erlaubt[i]] === rel) return '<a href="#' + M(erlaubt[i]) + '">' + innen + '</a>';
      }
      return '<a href="' + M(REPO + rel.split('/').map(encodeURIComponent).join('/')) + '" rel="noopener">' +
        innen + '</a>';
    }
  };

  function zeigen(datei) {
    if (erlaubt.indexOf(datei) < 0) datei = erlaubt[0];
    knoepfe.forEach(function (k) { k.setAttribute('aria-current', String(k.dataset.datei === datei)); });
    var pfad = pfade[datei];
    fetch(pfad).then(function (r) {
      if (!r.ok) throw new Error(r.status);
      return r.text();
    }).then(function (text) {
      inhalt.innerHTML = window.MD.setzen(text, ordner(pfad), optionen);
      window.scrollTo(0, 0);
    }).catch(function (e) { inhalt.textContent = 'Nicht geladen: ' + datei + ' (' + e.message + ')'; });
  }
  knoepfe.forEach(function (k) {
    k.addEventListener('click', function () { location.hash = k.dataset.datei; });
  });
  window.addEventListener('hashchange', function () { zeigen(location.hash.slice(1)); });
  zeigen(location.hash.slice(1));
})();
