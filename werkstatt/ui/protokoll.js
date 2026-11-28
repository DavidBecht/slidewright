/* protokoll.js - was in der Oberflaeche passiert, fuers Protokoll des
   Gehaeuses (host/lokal/protokoll.py). Es verlaesst den Rechner nie.

   Erfasst wird nur, was keinen Inhalt traegt:
   - ein Klick auf ein Bedienelement, benannt nach seiner id (oder der des
     naechsten Vorfahren mit id, dazu Tag und erste Klasse) - nie sein Text;
   - Tastenkuerzel mit Strg/Alt bzw. F-Tasten, Escape, Bild auf/ab - nie,
     was getippt wird;
   - JavaScript-Fehler (Meldung, Datei, Zeile), die das Gehaeuse noch
     einmal entschaerft;
   - was die Werkstatt selbst meldet (PROTOKOLL.ereignis).
   Ohne Gehaeuse, das mitschreibt, tut diese Datei nichts. */
(function () {
  'use strict';

  var senden = (window.HOST && HOST.protokoll) || window.HUELLE_PROTOKOLL;
  var puffer = [];
  var MAX = 400;

  function dazu(e) {
    if (!senden || !e || typeof e.art !== 'string') return;
    if (puffer.length < MAX) puffer.push(e);
  }

  function kennung(s) {
    s = String(s || '').toLowerCase();
    return /^[a-z0-9_.>:-]{1,80}$/.test(s) ? s : '';
  }

  function zielVon(el) {
    var bed = el && el.closest &&
      el.closest('button, a, input, select, textarea, summary, label, [role=button], [role=tab], li');
    if (!bed) return null;
    var ort = '';
    for (var p = bed; p && p !== document.body; p = p.parentElement) {
      if (p.id) ort = p.id;                     // der aeusserste mit id
    }
    if (bed.id) return { ziel: kennung(bed.id), ort: kennung(ort) };
    var vor = bed.parentElement;
    while (vor && !vor.id && vor !== document.body) vor = vor.parentElement;
    var klasse = (bed.classList && bed.classList[0]) || '';
    var name = (vor && vor.id ? vor.id + '>' : '') + bed.tagName.toLowerCase() +
               (/^[a-z][a-z0-9-]*$/.test(klasse) ? '.' + klasse : '');
    return { ziel: kennung(name), ort: kennung(ort) };
  }

  document.addEventListener('click', function (ev) {
    var z = zielVon(ev.target);
    if (z && z.ziel) dazu({ art: 'klick', ziel: z.ziel, ort: z.ort || null });
  }, true);

  document.addEventListener('keydown', function (ev) {
    var k = String(ev.key || '').toLowerCase();
    var mit = ev.ctrlKey || ev.altKey || ev.metaKey;
    if (!mit && !/^(f\d{1,2}|escape|pageup|pagedown)$/.test(k)) return;
    if (!/^([a-z0-9]|f\d{1,2}|escape|pageup|pagedown|arrow(up|down|left|right)|enter|home|end|backspace|delete|tab|\+|-)$/.test(k)) return;
    var t = [];
    if (ev.ctrlKey) t.push('strg');
    if (ev.altKey) t.push('alt');
    if (ev.metaKey) t.push('meta');
    if (ev.shiftKey) t.push('umschalt');
    t.push(k === '+' ? 'plus' : k === '-' ? 'minus' : k);
    dazu({ art: 'taste', taste: t.join('+') });
  }, true);

  function datei(url) {
    return kennung(String(url || '').split(/[?#]/)[0].split('/').pop());
  }

  function stapel(fehler) {
    // Nur Datei:Zeile, ohne Adressen (darin stuende der Token)
    var s = String((fehler && fehler.stack) || '');
    return s.split('\n').slice(0, 8).map(function (z) {
      var m = z.match(/([A-Za-z0-9_.-]+\.(?:js|html)):(\d+)/);
      var f = z.match(/at ([A-Za-z0-9_.$<>]+) /);
      return m ? (f ? f[1] + ' ' : '') + m[1] + ':' + m[2] : '';
    }).filter(Boolean).join(' < ');
  }

  window.addEventListener('error', function (e) {
    dazu({ art: 'ui_fehler', nachricht: String(e.message || ''), datei: datei(e.filename) || null,
           zeile: e.lineno || null, stapel: stapel(e.error) });
  });
  window.addEventListener('unhandledrejection', function (e) {
    var r = e.reason;
    dazu({ art: 'ui_fehler', nachricht: String((r && r.message) || r || ''), datei: null,
           stapel: stapel(r), verworfen: true });
  });

  function abschicken(beim_gehen) {
    if (!senden || !puffer.length) return;
    var liste = puffer;
    puffer = [];
    try { senden(liste, beim_gehen); } catch (e) { /* dann eben nicht */ }
  }

  setInterval(abschicken, 15000);
  window.addEventListener('pagehide', function () { abschicken(true); });
  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'hidden') abschicken(true);
  });

  window.PROTOKOLL = {
    /** Ein Ereignis der Werkstatt selbst: art aus karte, bau, meldung,
        ansicht; Felder nur Zahlen, Wahrheitswerte, kurze Kennungen. */
    ereignis: dazu,
    jetzt: function () { abschicken(false); }
  };
})();
