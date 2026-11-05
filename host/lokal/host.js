/* Gehaeuse "lokal": Die Oberflaeche laeuft in einem Fenster ohne Adresszeile,
   bedient von werkstatt.py. Das Lesen und Schreiben der Datei macht Python -
   der Browser fasst die Platte nie an.

   Diese Datei liefert der Server unter /werkstatt/ui/host.js aus. */

(function () {
  'use strict';

  var par = new URLSearchParams(location.search);
  var vortrag = par.get('vortrag') || '';

  function api(pfad, einstellungen) {
    return fetch('/api/' + pfad + '?vortrag=' + encodeURIComponent(vortrag), einstellungen)
      .then(function (r) {
        if (!r.ok) return r.text().then(function (t) { throw new Error(t || r.status); });
        return r;
      });
  }

  window.HOST = {
    name: 'lokal',

    vortragName: function () { return vortrag; },

    vorschauUrl: function () {
      return '/' + encodeURIComponent(vortrag) + '/index.html';
    },

    lesen: function () {
      return api('folien').then(function (r) { return r.text(); });
    },

    schreiben: function (text) {
      return api('folien', {
        method: 'POST',
        headers: { 'Content-Type': 'text/plain; charset=utf-8' },
        body: text
      }).then(function () {});
    },

    dunkel: function () {
      return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
    }
  };
})();
