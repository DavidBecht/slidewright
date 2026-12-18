/* Laedt fuer themaschau.html die thema.css der gewaehlten Vorlage und die
   Musterfolien in der Sprache der Oberflaeche. Beides mit document.write,
   damit helfer.js die Farben schon vorfindet - wie in einem Vortrag. */
window.THEMASCHAU = (function () {
  'use strict';
  var frage = new URLSearchParams(location.search);
  var thema = frage.get('thema') || '';
  if (/^[a-z]{1,40}$/.test(thema)) {
    document.write('<link rel="stylesheet" href="../themen/' + thema + '.css">');
  }
  return {
    muster: function () {
      var sprache = frage.get('sprache') === 'en' ? 'en' : 'de';
      document.write('<script src="../themen/muster.' + sprache + '.js"><\/script>');
    }
  };
})();
