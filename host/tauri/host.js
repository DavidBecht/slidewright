/* Gehaeuse "tauri": Die Oberflaeche spricht mit dem Rust-Dienst auf
   127.0.0.1 - dieselben Adressen wie beim lokalen Python-Gehaeuse. Deshalb
   ist diese Datei fast gleich; nur der Name unterscheidet sich.

   Kein @tauri-apps/api, kein invoke: Die Oberflaeche braucht nur fetch, und
   damit kommt sie ohne npm aus. */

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
    name: 'tauri',
    vortragName: function () { return vortrag; },
    vorschauUrl: function () { return '/' + encodeURIComponent(vortrag) + '/index.html'; },
    lesen: function () { return api('folien').then(function (r) { return r.text(); }); },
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
