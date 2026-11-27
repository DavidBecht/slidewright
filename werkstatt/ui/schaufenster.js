/* Die Spielflaeche der Bauteilbibliothek: baut aus ?bauteil=<name> genau
   eine Folie - das Beispiel aus kern/bauteile.js der Werkstatt, Zeichen fuer
   Zeichen das, was „Als neue Folie einfuegen“ in folien.js schreibt. So
   probiert man aus, was man danach bekommt.

   Der Text ist Code der Werkstatt selbst (kern/bauteile.js, ausgeliefert
   vom Hauptport), nie etwas aus dem Projekt oder vom Modell. */
(function () {
  'use strict';

  function text(t) {
    return String(t).replace(/[&<>"']/g, function (z) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[z];
    });
  }

  var name = '';
  try { name = new URLSearchParams(location.search).get('bauteil') || ''; } catch (e) { /* alt */ }
  var beispiel = window.BAUTEIL && typeof BAUTEIL.beispiel === 'function' && /^[a-z]+$/.test(name)
    ? BAUTEIL.beispiel(name) : null;

  var folie;
  if (typeof beispiel === 'string') {
    try {
      folie = new Function('"use strict"; return (' + beispiel + ');')();
    } catch (e) {
      folie = { titel: 'Das Beispiel lässt sich nicht bauen', lead: text(e && e.message || e) };
    }
  } else {
    folie = { titel: 'Kein Bauteil gewählt', lead: name ? '„' + text(name) + '“ gibt es nicht.' : '' };
  }
  window.FOLIEN = [folie];
})();
