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
  {"css": ".buehnenbild { gap: 4px; }", "ok": true},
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
  {"css": ".r0{gap:1px}.r1{gap:1px}.r2{gap:1px}.r3{gap:1px}.r4{gap:1px}.r5{gap:1px}.r6{gap:1px}.r7{gap:1px}.r8{gap:1px}.r9{gap:1px}.r10{gap:1px}.r11{gap:1px}.r12{gap:1px}.r13{gap:1px}.r14{gap:1px}.r15{gap:1px}.r16{gap:1px}.r17{gap:1px}.r18{gap:1px}.r19{gap:1px}.r20{gap:1px}.r21{gap:1px}.r22{gap:1px}.r23{gap:1px}.r24{gap:1px}.r25{gap:1px}.r26{gap:1px}.r27{gap:1px}.r28{gap:1px}.r29{gap:1px}.r30{gap:1px}.r31{gap:1px}.r32{gap:1px}.r33{gap:1px}.r34{gap:1px}.r35{gap:1px}.r36{gap:1px}.r37{gap:1px}.r38{gap:1px}.r39{gap:1px}.r40{gap:1px}.r41{gap:1px}.r42{gap:1px}.r43{gap:1px}.r44{gap:1px}.r45{gap:1px}.r46{gap:1px}.r47{gap:1px}.r48{gap:1px}.r49{gap:1px}.r50{gap:1px}.r51{gap:1px}.r52{gap:1px}.r53{gap:1px}.r54{gap:1px}.r55{gap:1px}.r56{gap:1px}.r57{gap:1px}.r58{gap:1px}.r59{gap:1px}.r60{gap:1px}.r61{gap:1px}.r62{gap:1px}.r63{gap:1px}.r64{gap:1px}.r65{gap:1px}.r66{gap:1px}.r67{gap:1px}.r68{gap:1px}.r69{gap:1px}.r70{gap:1px}.r71{gap:1px}.r72{gap:1px}.r73{gap:1px}.r74{gap:1px}.r75{gap:1px}.r76{gap:1px}.r77{gap:1px}.r78{gap:1px}.r79{gap:1px}.r80{gap:1px}", "meldet": "Höchstens 80"},
  {"css": ".r0{gap:1px}.r1{gap:1px}.r2{gap:1px}.r3{gap:1px}.r4{gap:1px}.r5{gap:1px}.r6{gap:1px}.r7{gap:1px}.r8{gap:1px}.r9{gap:1px}.r10{gap:1px}.r11{gap:1px}.r12{gap:1px}.r13{gap:1px}.r14{gap:1px}.r15{gap:1px}.r16{gap:1px}.r17{gap:1px}.r18{gap:1px}.r19{gap:1px}.r20{gap:1px}.r21{gap:1px}.r22{gap:1px}.r23{gap:1px}.r24{gap:1px}.r25{gap:1px}.r26{gap:1px}.r27{gap:1px}.r28{gap:1px}.r29{gap:1px}.r30{gap:1px}.r31{gap:1px}.r32{gap:1px}.r33{gap:1px}.r34{gap:1px}.r35{gap:1px}.r36{gap:1px}.r37{gap:1px}.r38{gap:1px}.r39{gap:1px}.r40{gap:1px}.r41{gap:1px}.r42{gap:1px}.r43{gap:1px}.r44{gap:1px}.r45{gap:1px}.r46{gap:1px}.r47{gap:1px}.r48{gap:1px}.r49{gap:1px}.r50{gap:1px}.r51{gap:1px}.r52{gap:1px}.r53{gap:1px}.r54{gap:1px}.r55{gap:1px}.r56{gap:1px}.r57{gap:1px}.r58{gap:1px}.r59{gap:1px}.r60{gap:1px}.r61{gap:1px}.r62{gap:1px}.r63{gap:1px}.r64{gap:1px}.r65{gap:1px}.r66{gap:1px}.r67{gap:1px}.r68{gap:1px}.r69{gap:1px}.r70{gap:1px}.r71{gap:1px}.r72{gap:1px}.r73{gap:1px}.r74{gap:1px}.r75{gap:1px}.r76{gap:1px}.r77{gap:1px}.r78{gap:1px}.r79{gap:1px}", "ok": true}
];

/* Einarbeiten: derselbe Selektor ersetzt die Angaben, sonst angehaengt.
   Beide Seiten (KI.cssAnhaengen, css_regeln.einarbeiten) bekommen diese
   Faelle; JSON zwischen dem ersten "= [" und dem letzten "]". */
window.CSS_EINARBEITEN = [
  {"alt": "", "anhang": ".b { }", "neu": ".b { }\n"},
  {"alt": ".a { }\n\n\n", "anhang": " .b { } ", "neu": ".a { }\n\n.b { }\n"},
  {"alt": ".a { gap: 1px }\n.b { gap: 2px }\n", "anhang": ".a { gap: 9px; color: var(--x) }", "neu": ".a { gap: 9px; color: var(--x) }\n.b { gap: 2px }\n"},
  {"alt": "/* eigen */\n.a,\n.b > .c { gap: 1px }\n", "anhang": ".a, .b>.c { gap: 3px }", "neu": "/* eigen */\n.a,\n.b > .c { gap: 3px }\n"},
  {"alt": "/* eigen */\n.a,\n.b .c { gap: 1px }\n", "anhang": ".a, .b   .c { gap: 3px }", "neu": "/* eigen */\n.a,\n.b .c { gap: 3px }\n"},
  {"alt": "@media print { .a { gap: 1px } }\n", "anhang": ".a { gap: 2px }", "neu": "@media print { .a { gap: 1px } }\n\n.a { gap: 2px }\n"},
  {"alt": ".a { gap: 1px }\n.a { gap: 2px }\n", "anhang": ".a { gap: 3px }", "neu": ".a { gap: 1px }\n.a { gap: 2px }\n\n.a { gap: 3px }\n"},
  {"alt": ".x { content: '}' }\n.a { gap: 1px }\n", "anhang": ".a { gap: 5px }", "neu": ".x { content: '}' }\n.a { gap: 5px }\n"},
  {"alt": ".a { gap: 1px }", "anhang": ".a { gap: 2px } .neu { gap: 1px } .a { gap: 3px }", "neu": ".a { gap: 3px }\n\n.neu { gap: 1px }\n"}
];
