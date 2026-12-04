/* texte.js -- Die Sprache der Oberflaeche (Nutzer, 4. Dezember 2026: „zwei
   files machen, eines mit deutschen Texten und eines mit englischen“).

   Die Texte stehen in werkstatt/texte/de.js und en.js, je ein Name zu
   einem Text. Im Code: T('name') oder T('name', {n: 3}). Im HTML:
     data-t="name"          der Text des Elements
     data-t-html="name"     Text mit <em>, <code>, <kbd> (aus der eigenen Datei)
     data-t-title / data-t-placeholder / data-t-aria-label
   Das HTML behaelt den deutschen Text - die eingefrorenen Gehaeuse lesen
   es -; ersetzt wird nur, wenn eine andere Sprache gewaehlt ist.

   Ein Wert ist ein Text, {html: "…"} oder {eins: "…", mehr: "…"} (Zahl in
   werte.n). Platzhalter {name}. Fehlt ein Name in der gewaehlten Sprache,
   gilt der deutsche; fehlt er ganz, steht der Name da (die Pruefung
   werkzeug/texte_pruefen.py meldet das vorher).

   Welche Sprache: ?sprache= in der Adresse - der Dienst setzt sie aus den
   Einstellungen bzw. der Sprache von Windows. Ohne: Deutsch. */
(function () {
  'use strict';
  var TEXTE = window.TEXTE = window.TEXTE || {};
  window.TEXTE_SETZEN = function (sprache, werte) { TEXTE[sprache] = werte; };

  var gewaehlt = (function () {
    try { return new URLSearchParams(location.search).get('sprache') || 'de'; }
    catch (e) { return 'de'; }
  })();
  window.SPRACHE = /^[a-z]{2}$/.test(gewaehlt) ? gewaehlt : 'de';

  function roh(name) {
    var s = TEXTE[window.SPRACHE];
    if (s && Object.prototype.hasOwnProperty.call(s, name)) return s[name];
    if (TEXTE.de && Object.prototype.hasOwnProperty.call(TEXTE.de, name)) return TEXTE.de[name];
    return null;
  }

  function einsetzen(text, werte) {
    if (!werte) return text;
    return text.replace(/\{([a-z_][a-z0-9_]*)\}/gi, function (alles, k) {
      return Object.prototype.hasOwnProperty.call(werte, k) ? String(werte[k]) : alles;
    });
  }

  function T(name, werte) {
    var w = roh(name);
    if (w === null) return name;
    if (typeof w === 'object') {
      if (typeof w.eins === 'string') w = (werte && werte.n === 1) ? w.eins : w.mehr;
      else w = w.html;
    }
    return einsetzen(String(w), werte);
  }
  /** Wie T, aber fuer einen Wert {html: …}: ohne Maskieren (eigene Datei). */
  T.html = function (name, werte) { return T(name, werte); };
  T.hat = function (name) { return roh(name) !== null; };

  /** Alle markierten Texte unter wurzel in die gewaehlte Sprache setzen. */
  T.anwenden = function (wurzel) {
    if (window.SPRACHE === 'de') return;
    wurzel = wurzel || document;
    Array.prototype.forEach.call(wurzel.querySelectorAll('[data-t]'), function (e) {
      if (T.hat(e.dataset.t)) e.textContent = T(e.dataset.t);
    });
    Array.prototype.forEach.call(wurzel.querySelectorAll('[data-t-html]'), function (e) {
      if (T.hat(e.dataset.tHtml)) e.innerHTML = T.html(e.dataset.tHtml);
    });
    ['title', 'placeholder', 'aria-label'].forEach(function (a) {
      var feld = 'data-t-' + a;
      Array.prototype.forEach.call(wurzel.querySelectorAll('[' + feld + ']'), function (e) {
        var n = e.getAttribute(feld);
        if (T.hat(n)) e.setAttribute(a, T(n));
      });
    });
  };
  window.T = T;

  document.documentElement.lang = window.SPRACHE;
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { T.anwenden(); });
  } else {
    T.anwenden();
  }
})();
