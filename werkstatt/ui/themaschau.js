/* Laedt fuer themaschau.html die thema.css der gewaehlten Vorlage und die
   Musterfolien in der Sprache der Oberflaeche. Beides mit document.write,
   damit helfer.js die Farben schon vorfindet - wie in einem Vortrag. */
window.THEMASCHAU = (function () {
  'use strict';
  var frage = new URLSearchParams(location.search);
  var thema = frage.get('thema') || '';
  if (thema === 'eigen') {
    // Eine eigene Vorlage: ihre gepruefte thema.css steht im Namen des Rahmens
    if (window.name.indexOf('<') < 0) document.write('<style>' + window.name + '</style>');
  } else if (/^[a-z]{1,40}$/.test(thema)) {
    document.write('<link rel="stylesheet" href="../themen/' + thema + '.css">');
  }
  return {
    muster: function () {
      var sprache = frage.get('sprache') === 'en' ? 'en' : 'de';
      document.write('<script src="../themen/muster.' + sprache + '.js"><\/script>');
    }
  };
})();
