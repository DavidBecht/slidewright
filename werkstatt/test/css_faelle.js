/* Dieselben Faelle fuer beide Pruefungen neuer CSS-Klassen: cssPruefen in
   werkstatt/ki/ki.js (test.html laedt diese Datei) und css_regeln.pruefen
   in host/lokal (pruefe_werkstatt.py liest sie als JSON hinter dem =).
   ok: true heisst keine Meldung; sonst steht "meldet" in einer der Meldungen.
   Nur JSON zwischen den eckigen Klammern - keine Kommentare darin. */
window.CSS_FAELLE = [
  {"css": ".folie2-code { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 20px; }", "ok": true},
  {"css": "", "ok": true},
  {"css": ".neu { color: var(--primaer); } .neu2 > .karte { margin: 0 }", "ok": true},
  {"css": ".neu:hover, .neu:nth-child(2) { opacity: 0.5 }", "ok": true},
  {"css": ".neu { width: calc(100% - 20px); grid-template-columns: repeat(3, 1fr) }", "ok": true},
  {"css": ".neu { position: relative }", "ok": true},
  {"css": ".buehnenbild { gap: 4px; }", "meldet": "neue Klasse"},
  {"css": "p { color: red; }", "meldet": "nur Klassen"},
  {"css": ".Neu { gap: 1px }", "meldet": "nur Klassen"},
  {"css": "#id { gap: 1px }", "meldet": "#"},
  {"css": ".neu ~ .folie { display: none }", "meldet": "nur Klassen"},
  {"css": ".neu + .folie { display: none }", "meldet": "nur Klassen"},
  {"css": "* { gap: 1px }", "meldet": "nur Klassen"},
  {"css": ".neu:not(.a) { gap: 1px }", "meldet": "nur Klassen"},
  {"css": ".neu { position: absolute; }", "meldet": "position"},
  {"css": ".neu { position: fixed }", "meldet": "position"},
  {"css": ".neu { top: 10px }", "meldet": "top"},
  {"css": ".neu { inset: 0 }", "meldet": "inset"},
  {"css": ".neu { transform: translateX(400px) }", "meldet": "transform"},
  {"css": ".neu { content: x }", "meldet": "content"},
  {"css": ".neu { background: url(x) }", "meldet": "url("},
  {"css": ".neu { color: rgb(1, 2, 3) }", "meldet": "rgb("},
  {"css": ".neu { color: #f00 }", "meldet": "#"},
  {"css": ".neu { gap: 1px !important }", "meldet": "!important"},
  {"css": "@import x;", "meldet": "@"},
  {"css": ".neu { gap: 1px } /* x */", "meldet": "Kommentare"},
  {"css": ".neu { font-family: \"X\" }", "meldet": "Anführungszeichen"},
  {"css": ".neu { gap: 1px } .rest", "meldet": "nur aus Regeln"},
  {"css": ".neu { gap 1px }", "meldet": "eigenschaft: wert"},
  {"css": ".neu { g@p: 1px }", "meldet": "@"},
  {"css": ".neu { gap: 1px; } </style>", "meldet": "spitze"},
  {"css": ".neu { background: e\\78 pression(1) }", "meldet": "Backslash"},
  {"css": ".a{gap:1px}.b{gap:1px}.c{gap:1px}.d{gap:1px}.e{gap:1px}.f{gap:1px}.g{gap:1px}.h{gap:1px}.i{gap:1px}.j{gap:1px}.k{gap:1px}.l{gap:1px}.m{gap:1px}.n{gap:1px}.o{gap:1px}.p{gap:1px}", "meldet": "Höchstens 15"},
  {"css": ".a{gap:1px}.b{gap:1px}.c{gap:1px}.d{gap:1px}.e{gap:1px}.f{gap:1px}.g{gap:1px}.h{gap:1px}.i{gap:1px}.j{gap:1px}.k{gap:1px}.l{gap:1px}.m{gap:1px}.n{gap:1px}.o{gap:1px}", "ok": true}
];
