/* Slidewright - Ablaufsteuerung.
   MIT-Lizenz, (c) 2026 David Bechtold. Siehe LICENSE.
   kern-fassung: 4
   (Steigt, sobald kern/ neue oeffentliche Flaeche bekommt - Bauteil, Option,
   H.*, CSS-Klasse, Feld. Weggenommen wird nie etwas: Ein Vortrag ohne eigenes
   kern/ laeuft mit dem der Werkstatt, geprueft von pruefe_kern_kompat.py.)

   Erwartet window.FOLIEN aus der folien.js des Vortrags. Kein Framework,
   kein Build, keine Abhaengigkeit ausser den Google-Schriften.

   Diese Datei wird nie je Vortrag angepasst. Alles Thematische kommt ueber
   die Folienobjekte herein - auch die Landkarte in der Ecke, die eine Folie
   als f.karte liefert. Die Laenge fuer die Uhr steht in
   window.VORTRAG_DAUER (Minuten, Standard 50). */

(function () {
  'use strict';

  // ?pruefen: Laufzeitfehler in die Seite schreiben, statt sie nur in die
  // Konsole zu werfen. Sonst bricht der Aufbau ab, es gibt keinen Befund,
  // und wer prueft - vorschau.py, der versteckte iframe der Werkstatt -
  // sieht nur eine leere Seite und nicht, woran es lag.
  var PRUEFEN = /(^|[?&])pruefen($|[=&])/.test(location.search);
  var pruefGemeldet = 0;

  /** Nur mit ?pruefen: einen Fehler in die Seite schreiben und melden.
      Auch als Nachricht - die Werkstatt laesst Vorschlaege in einem
      abgeschotteten Rahmen laufen und kann nicht hineinsehen. */
  function pruefMelden(zeile) {
    if (!PRUEFEN) return;
    pruefGemeldet++;
    var k = document.getElementById('prueffehler');
    if (!k) {
      k = document.createElement('pre');
      k.id = 'prueffehler';
      k.style.display = 'none';
      document.body.appendChild(k);
    }
    k.textContent += zeile + '\n';
    hinaus({ sw: 'prueffehler', text: zeile });
  }

  function pruefWurf(e, wo) {
    pruefMelden(((e && e.message) || String(e)) + ' (' + wo + ')');
  }

  if (PRUEFEN) {
    window.addEventListener('error', function (e) {
      // Aus einer Datei fremder Herkunft (abgeschotteter Rahmen) kommt nur
      // "Script error." an. Hat pruefWurf() denselben Fehler schon mit
      // Folie und Stelle gemeldet, ist diese Zeile nur Rauschen.
      if (/^Script error\.?$/.test(e.message || '') && pruefGemeldet) return;
      pruefMelden((e.message || 'Fehler') +
        (e.lineno ? ' (' + String(e.filename || '').split('/').pop().split('?')[0] +
                    ' Zeile ' + e.lineno + ')' : ''));
    });
    if (!window.FOLIEN) pruefMelden('folien.js hat keine Folien geliefert (window.FOLIEN fehlt).');
  }

  var folien = window.FOLIEN;
  var buehne = document.getElementById('buehne');
  var balken = document.getElementById('balken');
  var marke = document.getElementById('marke');
  var notizen = document.getElementById('notizen');
  var uebersicht = document.getElementById('uebersicht');
  var uhr = document.getElementById('uhr');
  var rahmen = document.getElementById('rahmen');
  var minikarte = document.getElementById('minikarte');

  var DAUER_MIN = window.VORTRAG_DAUER || 50;

  var jetzt = 0;         // Index der aktuellen Folie
  var schritt = 0;       // aktueller Schritt innerhalb der Folie
  var knoten = [];       // die gebauten <section>-Elemente
  var aufraeumen = null; // Stoppfunktion der laufenden Folienanimation
  var tippPuffer = '';
  var tippZeit = 0;

  /* ---------------------------------------------------------- Folien bauen */

  folien.forEach(function (f, i) {
    var s = document.createElement('section');
    s.className = 'folie' + (f.klasse ? ' ' + f.klasse : '');
    s.setAttribute('data-nr', i + 1);
    var teile = [];
    if (f.kicker) teile.push('<p class="kicker">' + f.kicker + '</p>');
    if (f.titel) teile.push('<h1>' + f.titel + '</h1>');
    if (f.lead) teile.push('<p class="lead">' + f.lead + '</p>');
    var inhalt;
    try {
      inhalt = typeof f.inhalt === 'function' ? f.inhalt() : (f.inhalt || '');
    } catch (e) {
      pruefWurf(e, 'Folie ' + (i + 1) + ', inhalt()');
      throw e;
    }
    teile.push(inhalt);
    if (f.fuss) teile.push('<p class="fuss">' + f.fuss + '</p>');
    s.innerHTML = teile.join('\n');
    buehne.appendChild(s);
    knoten.push(s);
  });

  // Die Zahl der Schritte zaehlt die Engine selbst: der hoechste data-ab-Wert.
  folien.forEach(function (f, i) {
    var hoechster = 0;
    knoten[i].querySelectorAll('[data-ab]').forEach(function (el) {
      hoechster = Math.max(hoechster, parseInt(el.getAttribute('data-ab'), 10) || 0);
    });
    f._schritte = Math.max(f.schritte || 0, hoechster);
  });

  /* -------------------------------------------------------------- Anzeigen */

  function zeige(index, startSchritt) {
    index = Math.max(0, Math.min(folien.length - 1, index));
    if (aufraeumen) { try { aufraeumen(); } catch (e) {} aufraeumen = null; }

    knoten[jetzt].classList.remove('aktiv');
    jetzt = index;
    var f = folien[jetzt];
    var el = knoten[jetzt];
    el.classList.add('aktiv');

    document.body.classList.toggle('nacht-chrome', /nacht/.test(f.klasse || ''));
    marke.textContent = f.akt ? f.akt + ' · ' + (jetzt + 1) + ' / ' + folien.length
                              : (jetzt + 1) + ' / ' + folien.length;
    balken.style.width = ((jetzt + 1) / folien.length * 100) + '%';

    var karte = typeof f.karte === 'function' ? f.karte() : f.karte;
    minikarte.innerHTML = karte || '';
    minikarte.classList.toggle('da', !!karte);
    buehne.classList.toggle('hat-karte', !!karte);

    // erst aufbauen, dann die Schritte setzen - sonst laeuft schritt() vor start()
    if (typeof f.start === 'function') aufraeumen = f.start(el, api) || null;

    schritt = startSchritt === 'ende' ? f._schritte
                                      : Math.min(f._schritte, parseInt(startSchritt, 10) || 0);
    setzeSchritt(schritt, true);

    zeigeNotiz();
    merkeHash();
    markiereUebersicht();
    standMelden();
  }

  /** Adresszeile: #12 fuer die Folie, #12.3 fuer Folie 12 im dritten Schritt.
      In einem abgeschotteten Rahmen (Vorschau von SharePoint und OneDrive:
      about:srcdoc, Herkunft null) darf die Seite ihre Adresse nicht aendern -
      replaceState wirft dort, und ohne Abfangen fielen Uebersicht und
      Fernsteuerung bei jedem Schritt mit aus. Dann bleibt die Adresse, wie sie ist. */
  var hashGesperrt = false;
  function merkeHash() {
    if (hashGesperrt) return;
    var h = '#' + (jetzt + 1) + (schritt > 0 ? '.' + schritt : '');
    if (location.hash === h) return;
    try { history.replaceState(null, '', h); } catch (e) { hashGesperrt = true; }
  }

  function setzeSchritt(n, sofort) {
    schritt = n;
    var el = knoten[jetzt];
    el.querySelectorAll('[data-ab]').forEach(function (e) {
      var ab = parseInt(e.getAttribute('data-ab'), 10);
      var bis = e.getAttribute('data-bis');
      if (sofort) {
        e.style.transition = 'none';
        requestAnimationFrame(function () { e.style.transition = ''; });
      }
      e.classList.toggle('sichtbar', schritt >= ab);
      e.classList.toggle('weg', bis !== null && bis !== undefined && schritt > parseInt(bis, 10));
    });
    var f = folien[jetzt];
    if (typeof f.schritt === 'function') f.schritt(el, schritt, api);
    merkeHash();
    standMelden();
  }

  function weiter() {
    if (schritt < folien[jetzt]._schritte) setzeSchritt(schritt + 1);
    else if (jetzt < folien.length - 1) zeige(jetzt + 1, 0);
  }

  function zurueck() {
    if (schritt > 0) setzeSchritt(schritt - 1);
    else if (jetzt > 0) zeige(jetzt - 1, 'ende');
  }

  function nochmal() { zeige(jetzt, 0); }

  var api = { weiter: weiter, zurueck: zurueck, zeige: zeige, nochmal: nochmal };

  /* ----------------------------------------------------------------- Druck */

  /**
   * Baut jede Folie einmal vollstaendig auf.
   *
   * Vor dem Drucken noetig: Die Druckansicht blendet zwar alle data-ab-Stufen
   * ein, aber was eine Folie erst in start() erzeugt (der Baukasten) oder in
   * schritt() sichtbar macht (Pfeile in einer SVG-Zeichnung, per Attribut
   * statt per CSS), gibt es bis dahin gar nicht. Solche Folien kaemen leer
   * oder halbfertig aufs Papier.
   *
   * Laufende Animationen werden sofort wieder gestoppt - was sie gezeichnet
   * haben, bleibt stehen.
   */
  function druckVorbereiten() {
    folien.forEach(function (f, i) {
      var el = knoten[i];
      // Die aktuelle Folie laeuft schon; sie ein zweites Mal zu starten wuerde
      // ihre Animation abwuergen.
      if (i !== jetzt && typeof f.start === 'function') {
        var stopp = null;
        // Im Vortrag geschluckt, damit eine Folie das PDF nicht verhindert;
        // mit ?pruefen gemeldet - frueher sah das niemand
        try { stopp = f.start(el, api); } catch (e) { pruefWurf(e, 'Folie ' + (i + 1) + ', start()'); }
        if (typeof stopp === 'function') {
          try { stopp(); } catch (e) { pruefWurf(e, 'Folie ' + (i + 1) + ', Stoppfunktion'); }
        }
      }
      if (typeof f.schritt === 'function') {
        try { f.schritt(el, f._schritte, api); } catch (e) { pruefWurf(e, 'Folie ' + (i + 1) + ', schritt()'); }
      }
    });
  }

  api.druck = druckVorbereiten;

  /**
   * Misst jede Folie und legt den Befund als JSON in die Seite.
   *
   * Fuer werkzeug/vorschau.py --pruefen: Ob der Inhalt unten aus der Buehne
   * laeuft, sieht man im Code nicht und im Browser nur, wenn man jede Folie
   * aufschlaegt. Hier wird es gemessen. Im Vortrag selbst passiert nichts -
   * die Funktion laeuft nur mit ?pruefen in der Adresse.
   */
  /* Wie weit ragt der Inhalt in den Kopf (Kicker, Titel, Lead) und in die
     Fusszeile? scrollHeight sieht das nicht: Ein mittig gesetzter Inhalt,
     der zu hoch ist, quillt nach oben UND unten aus seinem Bereich - nach
     oben zaehlt kein scrollHeight, und solange er die Buehne nicht verlaesst,
     auch nach unten nicht. So lag ein UML-Kasten 47 px ueber dem Titel, und
     die Pruefung sagte „nichts zu beanstanden“ (27. November 2026).
     Gemessen in Buehnenpixeln, alle Schritte sichtbar (ruhig heisst
     unsichtbar, nimmt aber Platz).

     Dazu (kern-fassung 4, 10. Dezember 2026): Ragt irgendetwas der Folie -
     Kopf, Inhalt oder Fusszeile - in den unteren Rand (padding-bottom)? Dort
     stehen Marke, Steuerung und im Druck die Foliennummer; eine Quellenzeile
     lief in die Marke, und keine Pruefung sah es. Gemessen wird ohne die
     12 px, um die [data-ab] vor dem Erscheinen nach unten verschoben ist -
     sonst zaehlte die Verschiebung mit (auch bei kopf und fuss). */
  function ueberlappung(el) {
    var verschoben = [];
    Array.prototype.forEach.call(el.querySelectorAll('[data-ab]'), function (e) {
      verschoben.push([e, e.style.transform, e.style.transition]);
      e.style.transition = 'none';
      e.style.transform = 'none';
    });
    try {
      return ueberlappungMessen(el);
    } finally {
      verschoben.forEach(function (v) { v[0].style.transform = v[1]; v[0].style.transition = v[2]; });
    }
  }

  function ueberlappungMessen(el) {
    var R = el.getBoundingClientRect();
    var mass = R.height > 0 ? el.offsetHeight / R.height : 1;
    var innenUnten = R.bottom - (parseFloat(getComputedStyle(el).paddingBottom) || 0) / mass;
    var ganzUnten = -Infinity;
    Array.prototype.forEach.call(el.querySelectorAll('*'), function (d) {
      var r = d.getBoundingClientRect();
      if (r.width >= 1 && r.height >= 1) ganzUnten = Math.max(ganzUnten, r.bottom);
    });
    var kopfUnten = null, fussOben = null, oben = Infinity, unten = -Infinity;
    var imKopf = true;     // Kopf ist nur, was vor dem Inhalt steht - ein
                           // .lead im Inhalt einer Titelfolie gehoert zum Inhalt
    Array.prototype.forEach.call(el.children, function (k) {
      if (imKopf && k.matches('.kicker, h1, .lead')) {
        var q = k.getBoundingClientRect();
        if (q.height > 0) kopfUnten = Math.max(kopfUnten === null ? -Infinity : kopfUnten, q.bottom);
        return;
      }
      if (k.matches('.fuss')) {
        var p = k.getBoundingClientRect();
        if (p.height > 0) fussOben = fussOben === null ? p.top : Math.min(fussOben, p.top);
        return;
      }
      imKopf = false;
      [k].concat(Array.prototype.slice.call(k.querySelectorAll('*'))).forEach(function (d) {
        var r = d.getBoundingClientRect();
        if (r.width < 1 || r.height < 1) return;
        oben = Math.min(oben, r.top);
        unten = Math.max(unten, r.bottom);
      });
    });
    function px(v) { return Math.max(0, Math.round(v * mass)); }
    return {
      kopf: kopfUnten !== null && oben !== Infinity ? px(kopfUnten - oben) : 0,
      fuss: fussOben !== null && unten !== -Infinity ? px(unten - fussOben) : 0,
      rand: ganzUnten !== -Infinity ? px(ganzUnten - innenUnten) : 0
    };
  }

  function pruefbefund() {
    var merker = jetzt;
    var befunde = folien.map(function (f, i) {
      var el = knoten[i];
      var warAktiv = el.classList.contains('aktiv');
      el.classList.add('aktiv');              // nur sichtbar hat sie eine Hoehe
      // Gemessen wird die Folie, wie sie in der Praesentation laeuft: Die
      // Bedienung eines Bauteils (Knoepfe, Regler) baut erst start() auf, und
      // druckVorbereiten() hat sie schon wieder abgebaut. Ohne sie fehlten der
      // SQL-Folie aus dem Anlass 31 px (10. Dezember 2026, kern-fassung 4).
      // Die gezeigte Folie laeuft schon - nie zweimal starten.
      var stopp = null;
      if (i !== jetzt && typeof f.start === 'function') {
        try { stopp = f.start(el, api); } catch (e) { pruefWurf(e, 'Folie ' + (i + 1) + ', start()'); }
        if (typeof f.schritt === 'function') {
          try { f.schritt(el, f._schritte, api); } catch (e) { pruefWurf(e, 'Folie ' + (i + 1) + ', schritt()'); }
        }
      }
      var ueberstand = Math.max(0, el.scrollHeight - 720);
      var ragt = ueberlappung(el);
      var text = el.textContent.replace(/\s+/g, ' ').trim();
      // Was das Publikum bedienen kann (kern-fassung 3): Eingaben, Knoepfe,
      // Bauteile und was die Folie mit data-bedienbar markiert - gezaehlt,
      // solange die Folie laeuft
      var bedienbar = el.querySelectorAll('input, select, textarea, button, [data-bedienbar], .bauteil').length;
      if (typeof stopp === 'function') {
        try { stopp(); } catch (e) { pruefWurf(e, 'Folie ' + (i + 1) + ', Stoppfunktion'); }
        if (typeof f.schritt === 'function') {
          try { f.schritt(el, f._schritte, api); } catch (e) { pruefWurf(e, 'Folie ' + (i + 1) + ', schritt()'); }
        }
      }
      if (!warAktiv) el.classList.remove('aktiv');
      return {
        nr: i + 1,
        titel: (f.titel || f.kurz || f.akt || '').replace(/<[^>]+>/g, ''),
        ueberstand: ueberstand,
        ueberKopf: ragt.kopf,
        ueberFuss: ragt.fuss,
        // In den unteren Rand der Buehne (Marke, Steuerung, Foliennummer im
        // Druck) - kern-fassung 4
        ueberRand: ragt.rand,
        leer: text.length < 3,
        ohneNotizen: !f.notizen,
        ohneMaterial: !f.material,
        schritte: f._schritte,
        bedienbar: bedienbar
      };
    });
    var kasten = document.createElement('pre');
    kasten.id = 'pruefbefund';
    kasten.style.display = 'none';
    kasten.textContent = JSON.stringify(befunde);
    document.body.appendChild(kasten);
    hinaus({ sw: 'pruefbefund', befunde: befunde });
    zeige(merker, 'ende');
  }

  window.addEventListener('beforeprint', druckVorbereiten);
  // Nach dem Drucken steht die aktuelle Folie sonst auf ihrem letzten Schritt
  window.addEventListener('afterprint', function () { zeige(jetzt, schritt); });

  /* ---------------------------------------------------------- Fernsteuerung */

  /* Eine eingebettete oder zweite Folienseite laesst sich von aussen
     bedienen - ueber window.postMessage, ohne gemeinsamen Code.

     Das brauchen die Werkstatt (Vorschau neben dem Editor) und die
     Referentenansicht (zweites Fenster am Beamer). Deshalb steht es hier
     und nicht in einem Werkzeug: Es gehoert zum Vortrag, nicht zum Editor.

     Herein:  {sw:'gehe', folie, schritt} · {sw:'weiter'} · {sw:'zurueck'}
              {sw:'nochmal'} · {sw:'wahlmodus', an} · {sw:'stand?'}
              {sw:'tasten', an}  F5, Strg+K, Esc hinausmelden statt behandeln
     Hinaus:  {sw:'bereit', anzahl}
              {sw:'stand', folie, schritt, schritte, anzahl, titel,
                           notizen, notizenHtml, material}
              {sw:'ueber', folie, element, beschreibung, schrittAb}
              {sw:'wahl',  folie, schritt, element, beschreibung, schrittAb,
                           texte, stuecke, html, wahlRahmen, pfad}
              {sw:'wahllage', folie, wahlRahmen}
              {sw:'taste', taste: 'F5'|'Escape'|'strg+k', offen}
              {sw:'namen', H, BILD}   Antwort auf {sw:'namen?'}
              {sw:'pruefbefund', befunde} · {sw:'prueffehler', text}
                           nur mit ?pruefen - dasselbe wie #pruefbefund und
                           #prueffehler in der Seite, fuer Rahmen, in die
                           man nicht hineinsehen kann (sandbox)

     'wahl' traegt ausserdem pfad: die Kindindizes von der Folie bis zum
     Element. Nach einem Neuladen gibt die Werkstatt ihn mit
     {sw:'waehle', folie, pfad} zurueck, und die Wahl steht wieder -
     beantwortet mit 'wahllage'. Passt der Pfad nicht mehr, bleibt es
     still; die Werkstatt zeigt dann eben keinen Rahmen.
     'ueber' und 'wahl' gibt es nur im Wahlmodus.

     wahlRahmen ist {x, y, b, h} in Buehnenkoordinaten (1280 x 720,
     unskaliert) oder null, wenn das gewaehlte Element gerade nicht zu
     sehen ist. Er kommt mit 'wahl', mit jedem 'stand', solange eine Wahl
     besteht, und einmal danach als 'wahllage', wenn ein Uebergang
     durch ist - so kann die Werkstatt ihre Leiste am Element halten.
     Herein loest {sw:'wahl-weg'} die Wahl. Fehlt das Feld ganz, ist die
     Engine aelter, und die Werkstatt zeigt keine Leiste.   */

  var wahlmodus = false;
  var gewaehltEl = null;

  /** Wo ein Element auf der Buehne liegt - oder null, wenn es nicht zu sehen ist. */
  function rahmenVon(el) {
    if (!el || !el.isConnected) return null;
    // Ein Schritt, der noch nicht dran ist, zeigt nichts - auch wenn das
    // Element seinen Platz schon einnimmt
    if (el.closest('[data-ab]:not(.sichtbar), [data-ab].weg')) return null;
    var r = el.getBoundingClientRect();
    if (!r.width || !r.height) return null;
    var rb = buehne.getBoundingClientRect();
    var s = rb.width / 1280 || 1;
    return {
      x: Math.round((r.left - rb.left) / s),
      y: Math.round((r.top - rb.top) / s),
      b: Math.round(r.width / s),
      h: Math.round(r.height / s)
    };
  }

  var tastenHinaus = false;    // {sw:'tasten'} - die Werkstatt praesentiert

  function hinaus(nachricht) {
    nachricht.sw = nachricht.sw || 'stand';
    try {
      if (window.parent && window.parent !== window) {
        window.parent.postMessage(nachricht, '*');
      }
      if (window.opener) window.opener.postMessage(nachricht, '*');
    } catch (e) { /* anderer Ursprung, nicht zu aendern */ }
  }

  var lageUhr = null;

  /** Kindindizes von der Folie bis zum Element - ueberlebt ein Neuladen,
      solange sich am Aufbau nichts geaendert hat. */
  function pfadVon(el) {
    var pfad = [];
    while (el && !el.classList.contains('folie')) {
      var eltern = el.parentElement;
      if (!eltern) return null;
      pfad.unshift(Array.prototype.indexOf.call(eltern.children, el));
      el = eltern;
    }
    return el ? pfad : null;
  }

  function elementBeiPfad(folieNr, pfad) {
    var el = knoten[folieNr - 1];
    if (!el || !Array.isArray(pfad)) return null;
    for (var i = 0; i < pfad.length && el; i++) el = el.children[pfad[i]];
    return el || null;
  }

  /** Nur die Lage der Wahl - ein eigener Typ, damit kein 'stand' ohne
      Sprechzettel bei einer Referentenansicht den Zettel leert. */
  function lageMelden() {
    if (gewaehltEl) hinaus({ sw: 'wahllage', folie: jetzt + 1, wahlRahmen: rahmenVon(gewaehltEl) });
  }

  function standMelden() {
    var f = folien[jetzt];
    var stand = {
      sw: 'stand',
      folie: jetzt + 1,
      schritt: schritt,
      schritte: f._schritte,
      anzahl: folien.length,
      titel: (f.titel || f.kurz || f.akt || '').replace(/<[^>]+>/g, ''),
      notizen: f.notizen || '',
      // fertig gesetzt, damit ein Gehaeuse den Zettel zeigen kann, ohne
      // den Markdown-Wandler zu kennen
      notizenHtml: notizHtml(f),
      material: f.material || ''
    };
    if (gewaehltEl) {
      stand.wahlRahmen = rahmenVon(gewaehltEl);
      // Schritte blenden mit Uebergang ein; die Lage stimmt erst danach.
      // Einmal nachmelden, nicht laufend.
      clearTimeout(lageUhr);
      lageUhr = setTimeout(lageMelden, 450);
    }
    hinaus(stand);
  }

  window.addEventListener('message', function (e) {
    var d = e.data;
    if (!d || typeof d !== 'object' || !d.sw) return;
    switch (d.sw) {
      case 'gehe':
        zeige((parseInt(d.folie, 10) || 1) - 1,
              d.schritt === undefined ? 0 : d.schritt);
        break;
      case 'weiter':  weiter(); break;
      case 'zurueck': zurueck(); break;
      case 'nochmal': nochmal(); break;
      case 'tasten': tastenHinaus = !!d.an; break;
      case 'wahlmodus':
        wahlmodus = !!d.an;
        document.body.classList.toggle('wahlmodus', wahlmodus);
        if (!wahlmodus) { zeigerMerken(null); griffZeigen(false); gewaehltEl = null; }
        break;
      case 'wahl-weg': griffZeigen(false); gewaehltEl = null; break;
      case 'waehle':
        gewaehltEl = elementBeiPfad(parseInt(d.folie, 10), d.pfad);
        if (gewaehltEl) lageMelden();
        break;
      case 'stand?': standMelden(); break;
      // Was H und BILD koennen - fuer eine Werkstatt, die nicht hineinsehen
      // darf, weil die Vorschau eine andere Herkunft hat
      case 'namen?':
        hinaus({ sw: 'namen',
                 H: Object.keys(window.H || {}).sort(),
                 BILD: Object.keys(window.BILD || {}).sort() });
        break;
      // Markdown setzen, ohne dass die Werkstatt einen eigenen Wandler
      // braucht - H.markdown steht hier ohnehin. Eine Kopie davon in der
      // Oberflaeche waere die zweite Fassung, die veraltet.
      case 'markdown':
        hinaus({ sw: 'markdown', id: d.id,
                 html: notizHtml({ notizen: d.text }) });
        break;
    }
  });

  /* Im Wahlmodus zeigt die Folie unter dem Zeiger, was ein Klick treffen
     wuerde, und meldet es laufend hinaus. Klicken friert die Wahl ein.

     Erst zeigen, dann waehlen: Welcher Kasten getroffen wird, sieht man
     einer Folie nicht an - Karten liegen ineinander, SVG-Gruppen decken
     sich. Ohne Umriss waehlt man blind.

     Die Beschreibung ist fuer Menschen und fuer ein Sprachmodell gedacht -
     sie soll die Stelle wiedererkennbar machen, nicht adressieren. */

  var WAEHLBAR = '[data-ab], .karte, .vokabel, .merkzeile, .schritt, ' +
                 'li, td, svg, h1, h2, h3, p, img';
  var unterZeiger = null;

  /** Was an dieser Stelle gewaehlt wuerde - oder null. */
  function waehlbaresBei(ziel) {
    if (!ziel || !ziel.closest) return null;
    if (ziel.closest('#steuerung, #uebersicht, #notizen, #uhr')) return null;
    var el = ziel.closest(WAEHLBAR);
    // Die ganze Folie ist keine Wahl - dafuer gibt es die Folienliste
    return el && el.closest('.folie') ? el : null;
  }

  /**
   * Was die Werkstatt ueber ein gewaehltes Element wissen muss.
   *
   * `texte` sind die einzelnen Textknoten, nicht nur der zusammengesetzte
   * textContent. Das ist der Unterschied zwischen "anzeigen" und
   * "aendern": Im Quelltext steht `'Eine Praesentation,<br>' + 'die eine
   * …'`, also kommt der zusammengesetzte Text dort nirgends vor - die
   * einzelnen Stuecke aber sehr wohl. Die Werkstatt sucht sich daraus
   * das laengste, das eindeutig ist.
   */
  function textVon(el) {
    return (el && el.textContent || '').replace(/\s+/g, ' ').trim();
  }

  /** Woran die Werkstatt ein Element im Quelltext wiederfindet (28.
      November 2026: Entfernen, Verschieben): Tag, Text, und unter den
      gleichen das wievielte - und ob es ein Feld der Folie ist (Kicker,
      Titel, Lead, Fusszeile stehen nicht als HTML im Quelltext). */
  function merkmalVon(el) {
    var s = el && el.closest && el.closest('.folie');
    if (!s) return null;
    var tag = el.tagName.toLowerCase();
    var text = textVon(el);
    var gleiche = Array.prototype.filter.call(s.querySelectorAll(tag), function (x) {
      return textVon(x) === text;
    });
    var feld = null;
    if (el.parentElement === s) {
      var f = folien[knoten.indexOf(s)] || {};
      var art = el.matches('p.kicker') ? 'kicker' : el.matches('h1') ? 'titel' :
                el.matches('p.lead') ? 'lead' : el.matches('p.fuss') ? 'fuss' : null;
      var wert = art && typeof f[art] === 'string'
        ? f[art].replace(/<[^>]*>/g, '').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim()
        : null;
      if (art && wert === text) feld = art;
    }
    return { tag: tag, text: text.slice(0, 20000), index: gleiche.indexOf(el), anzahl: gleiche.length, feld: feld };
  }

  /** Das Element davor bzw. danach - fuer „eine Stelle nach vorn/hinten“. */
  function nachbarVon(el, richtung) {
    var n = el;
    while ((n = richtung < 0 ? n.previousElementSibling : n.nextElementSibling)) {
      if (!n.matches('.bt-marke, script, style, template') && n.getClientRects().length) return n;
    }
    return null;
  }

  function beschreibe(el) {
    var texte = [];
    var laeufer = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
    var k;
    while ((k = laeufer.nextNode())) {
      var t = k.nodeValue;
      if (t && t.trim()) texte.push(t);
    }
    // In Lesereihenfolge, ohne Rand: ein Feld je Stueck in der Werkstatt.
    // Eine Tabellenzeile aus einem Array gibt es als Ganzes nirgends im
    // Quelltext - ihre Zellen aber schon.
    var stuecke = texte.slice(0, 40).map(function (s) { return s.trim().slice(0, 2000); });
    texte.sort(function (a, b) { return b.length - a.length; });
    return {
      element: el.tagName.toLowerCase() +
        (el.className && el.className.baseVal === undefined
          ? '.' + String(el.className).trim().split(/\s+/).join('.') : ''),
      beschreibung: (el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 160),
      texte: texte.slice(0, 12),
      stuecke: stuecke,
      html: (el.innerHTML || '').slice(0, 4000),
      schrittAb: el.hasAttribute && el.hasAttribute('data-ab')
        ? parseInt(el.getAttribute('data-ab'), 10) : null,
      merkmal: merkmalVon(el),
      vorher: nachbarVon(el, -1) ? merkmalVon(nachbarVon(el, -1)) : null,
      nachher: nachbarVon(el, 1) ? merkmalVon(nachbarVon(el, 1)) : null
    };
  }

  /* Ziehen (28. November 2026): Im Wahlmodus laesst sich das gewaehlte
     Element vor oder hinter ein anderes ziehen. Kein freies Positionieren
     (Regel 4) - die Werkstatt aendert nur die Reihenfolge im Quelltext. Ein
     Strich zeigt, wo es landet: oben/unten, bei schmalen Nachbarn (Spalten,
     Karten nebeneinander) links/rechts. */
  var zug = null;
  var klickSchlucken = false;

  /* Gezogen wird am Rand (Nutzer, 28. November 2026): Zeigt die Maus auf den
     Rand des gewaehlten Elements, leuchtet er auf und der Zeiger wird zum
     Verschiebe-Symbol - nur von dort aus laesst es sich ziehen. Ein Klick in
     die Mitte waehlt wie bisher. Der Rand ist RAND Pixel breit, innen und
     aussen, im Fenster gemessen (die Buehne ist skaliert). */
  var RAND = 9;

  function amRand(e) {
    if (!gewaehltEl || !gewaehltEl.isConnected) return false;
    var r = gewaehltEl.getBoundingClientRect();
    var x = e.clientX, y = e.clientY;
    if (x < r.left - RAND || x > r.right + RAND || y < r.top - RAND || y > r.bottom + RAND) return false;
    return x <= r.left + RAND || x >= r.right - RAND || y <= r.top + RAND || y >= r.bottom - RAND;
  }

  function griffZeigen(an) {
    document.body.classList.toggle('sw-rand', !!an);
    if (gewaehltEl) gewaehltEl.classList.toggle('sw-griff', !!an);
  }

  function zugZiel(t, e) {
    if (zug.ziel) zug.ziel.classList.remove('sw-ziel-vor', 'sw-ziel-nach', 'sw-quer');
    zug.ziel = t;
    zug.wo = null;
    if (!t) return;
    var r = t.getBoundingClientRect();
    var eltern = t.parentElement && t.parentElement.getBoundingClientRect();
    var quer = !!eltern && r.width < eltern.width * 0.6;
    var vor = quer ? e.clientX < r.left + r.width / 2 : e.clientY < r.top + r.height / 2;
    zug.wo = vor ? 'davor' : 'danach';
    t.classList.add(vor ? 'sw-ziel-vor' : 'sw-ziel-nach');
    if (quer) t.classList.add('sw-quer');
  }

  document.addEventListener('pointerdown', function (e) {
    klickSchlucken = false;          // ein Loslassen ausserhalb soll keinen spaeteren Klick schlucken
    if (!wahlmodus || !gewaehltEl || e.button !== 0 || !amRand(e)) return;
    e.preventDefault();                    // keine Textauswahl beim Ziehen
    zug = { el: gewaehltEl, x: e.clientX, y: e.clientY, aktiv: false, ziel: null, wo: null };
  }, true);

  document.addEventListener('pointermove', function (e) {
    if (!zug) return;
    if (!zug.aktiv) {
      if (Math.abs(e.clientX - zug.x) + Math.abs(e.clientY - zug.y) < 8) return;
      zug.aktiv = true;
      document.body.classList.add('sw-zieht');
    }
    e.preventDefault();
    var t = waehlbaresBei(document.elementFromPoint(e.clientX, e.clientY));
    if (t && (zug.el.contains(t) || t.contains(zug.el))) t = null;
    zugZiel(t, e);
  }, true);

  document.addEventListener('pointerup', function () {
    if (!zug) return;
    var z = zug;
    zug = null;
    document.body.classList.remove('sw-zieht');
    griffZeigen(false);
    if (z.ziel) z.ziel.classList.remove('sw-ziel-vor', 'sw-ziel-nach', 'sw-quer');
    if (!z.aktiv) return;
    klickSchlucken = true;                 // der Klick danach waehlt nicht neu
    if (!z.ziel || !z.wo) return;
    hinaus({ sw: 'ziehen', folie: jetzt + 1, von: merkmalVon(z.el), nach: merkmalVon(z.ziel), wo: z.wo });
  }, true);

  function zeigerMerken(el) {
    if (el === unterZeiger) return;
    if (unterZeiger) unterZeiger.classList.remove('sw-ueber');
    unterZeiger = el;
    if (!el) { hinaus({ sw: 'ueber', folie: jetzt + 1, leer: true }); return; }
    el.classList.add('sw-ueber');
    var d = beschreibe(el);
    d.sw = 'ueber';
    d.folie = jetzt + 1;
    hinaus(d);
  }

  document.addEventListener('mousemove', function (e) {
    if (!wahlmodus) return;
    if (zug) return;
    var rand = amRand(e);
    griffZeigen(rand);
    // Auf dem Rand gilt der Zeiger dem gewaehlten Element, nicht dem darunter
    if (!rand) zeigerMerken(waehlbaresBei(e.target));
  }, true);

  document.addEventListener('mouseleave', function () {
    if (wahlmodus) zeigerMerken(null);
  });

  document.addEventListener('click', function (e) {
    if (!wahlmodus) return;
    e.preventDefault();
    e.stopPropagation();
    if (klickSchlucken) { klickSchlucken = false; return; }
    var el = waehlbaresBei(e.target) || e.target;
    var d = beschreibe(el);
    d.sw = 'wahl';
    d.folie = jetzt + 1;
    d.schritt = schritt;
    griffZeigen(false);
    gewaehltEl = el;
    d.wahlRahmen = rahmenVon(el);
    d.pfad = pfadVon(el);
    hinaus(d);
  }, true);

  // Aendert sich die Fenstergroesse, verschiebt sich das Element auf der
  // Buehne nicht - aber die Skalierung kann es auf Bruchteile, also melden
  window.addEventListener('resize', function () {
    clearTimeout(lageUhr);
    lageUhr = setTimeout(lageMelden, 120);
  });

  /* ------------------------------------------------------------ Skalierung */

  function skaliere() {
    var hoeheAbzug = notizen.classList.contains('offen') ? notizen.offsetHeight : 0;
    var b = window.innerWidth;
    var h = window.innerHeight - hoeheAbzug;
    buehne.style.transform = 'scale(' + Math.min(b / 1280, h / 720) + ')';
    rahmen.style.height = h + 'px';
  }

  window.addEventListener('resize', skaliere);

  /* ------------------------------------------------------- Sprechernotizen */

  /**
   * Der Sprechzettel einer Folie als HTML.
   *
   * Geschrieben wird er in Markdown - dafuer gibt es H.markdown(). Wer ihn
   * in HTML geschrieben hat, bekommt ihn unveraendert zurueck; das erkennt
   * der Wandler selbst. Ohne helfer.js bleibt der Text, wie er ist: Der
   * Vortrag soll an einer fehlenden Datei nicht scheitern, sondern haesslich
   * werden.
   */
  function notizHtml(f) {
    var roh = f && f.notizen;
    if (!roh) return '';
    return (window.H && H.markdown) ? H.markdown(roh) : roh;
  }

  function zeigeNotiz() {
    var f = folien[jetzt];
    var naechste = folien[jetzt + 1];
    function nurText(s) { return (s || '').replace(/<[^>]+>/g, ''); }
    // Ein Schliessknopf: Wer den Zettel mit der Maus aufmacht, kennt N
    // nicht unbedingt (Nutzer, 29. November 2026)
    notizen.innerHTML = ZU_KNOPF.replace(/%s/g, 'Sprechzettel schließen (N)') +
      '<h4>Folie ' + (jetzt + 1) + ' · ' + (f.titel ? nurText(f.titel) : f.akt || '') + '</h4>' +
      (notizHtml(f) || '<p><em>Nichts sagen.</em></p>') +
      (f.material ? '<p class="material">Material: ' + f.material + '</p>' : '') +
      (naechste ? '<p class="material">Danach: ' +
        nurText(naechste.titel || naechste.kurz || naechste.akt) + '</p>' : '');
  }

  function notizenUmschalten() {
    notizen.classList.toggle('offen');
    skaliere();
  }

  var ZU_KNOPF = '<button type="button" class="sw-zu" title="%s" aria-label="%s">' +
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 7l10 10M17 7L7 17"/></svg></button>';

  notizen.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('.sw-zu')) notizenUmschalten();
  });

  /* ------------------------------------------------------------- Uebersicht */

  var liste = document.createElement('ol');
  var letzterAkt = null;
  folien.forEach(function (f, i) {
    if (f.akt && f.akt !== letzterAkt) {
      var kopf = document.createElement('li');
      kopf.className = 'akttrenner';
      kopf.textContent = f.akt;
      liste.appendChild(kopf);
      letzterAkt = f.akt;
    }
    var li = document.createElement('li');
    li.innerHTML = '<b>' + (i + 1) + '</b> <span>' +
      ((f.titel || f.kurz || '').replace(/<[^>]+>/g, '') || '—') + '</span>';
    li.addEventListener('click', function () {
      uebersicht.classList.remove('offen');
      zeige(i, 0);
    });
    liste.appendChild(li);
  });
  uebersicht.querySelector('#liste').appendChild(liste);
  // Schliessen mit der Maus - Esc und ein Klick daneben kennt nicht jeder
  uebersicht.insertAdjacentHTML('afterbegin', ZU_KNOPF.replace(/%s/g, 'Übersicht schließen (O)'));
  uebersicht.querySelector('.sw-zu').addEventListener('click', function (e) {
    e.stopPropagation();
    uebersicht.classList.remove('offen');
  });
  var liEintraege = Array.prototype.filter.call(liste.children, function (el) {
    return !el.classList.contains('akttrenner');
  });

  function markiereUebersicht() {
    liEintraege.forEach(function (el, i) { el.classList.toggle('hier', i === jetzt); });
  }

  /* ------------------------------------------------------------------- Uhr */

  var uhrStart = null;
  var uhrLaeuft = false;

  function uhrUmschalten() {
    if (!uhrLaeuft) { uhrStart = Date.now(); uhrLaeuft = true; uhr.classList.add('an'); }
    else { uhrLaeuft = false; uhr.classList.remove('an'); }
  }

  function zweistellig(n) { return (n < 10 ? '0' : '') + n; }

  setInterval(function () {
    if (!uhrLaeuft) return;
    var s = Math.floor((Date.now() - uhrStart) / 1000);
    var m = Math.floor(s / 60);
    uhr.textContent = zweistellig(m) + ':' + zweistellig(s % 60) +
      '  von ' + zweistellig(DAUER_MIN) + ':00';
    uhr.classList.toggle('knapp', m >= DAUER_MIN);
  }, 1000);

  /* --------------------------------------------------------------- Eingaben */

  // Die Werkstatt praesentiert (29. November 2026, {sw:'tasten', an}): F5,
  // Strg+K und Esc gehoeren dann ihr, auch wenn der Fokus hier liegt. Nur
  // eine Nachricht - was sie ausloest, entscheidet die Werkstatt, schreiben
  // kann sie damit nichts. Ohne die Bitte bleibt alles wie im Browser (in
  // einem fremden Rahmen, etwa Moodle, laedt F5 weiter neu). Vor der eigenen
  // Behandlung (capture), damit „offen“ sagt, ob Esc hier noch etwas zu
  // schliessen hatte.
  if (window.parent && window.parent !== window) {
    document.addEventListener('keydown', function (e) {
      if (!tastenHinaus) return;
      var t = e.key;
      var strgK = (e.ctrlKey || e.metaKey) && !e.altKey && (t === 'k' || t === 'K');
      if (t !== 'F5' && t !== 'Escape' && !strgK) return;
      if (t !== 'Escape') e.preventDefault();
      var offen = !!document.querySelector('#notizen.offen, #uebersicht.offen');
      hinaus({ sw: 'taste', taste: strgK ? 'strg+k' : t, offen: offen });
    }, true);
  }

  document.addEventListener('keydown', function (e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    var t = e.key;
    // Pfeiltasten auf einem Schieberegler gehoeren dem Schieberegler
    if (e.target.closest && e.target.closest('input, select, textarea') &&
        /^(Arrow|Page|Home|End| )/.test(t)) return;

    if (t >= '0' && t <= '9') {
      if (Date.now() - tippZeit > 1200) tippPuffer = '';
      tippPuffer += t;
      tippZeit = Date.now();
      return;
    }
    if (t === 'Enter' && tippPuffer) {
      var n = parseInt(tippPuffer, 10);
      tippPuffer = '';
      if (n >= 1 && n <= folien.length) zeige(n - 1, 0);
      return;
    }

    switch (t) {
      case 'ArrowRight': case ' ': case 'PageDown': case 'Enter':
        e.preventDefault(); weiter(); break;
      case 'ArrowLeft': case 'PageUp': case 'Backspace':
        e.preventDefault(); zurueck(); break;
      case 'ArrowDown':
        e.preventDefault(); zeige(jetzt + 1, 0); break;
      case 'ArrowUp':
        e.preventDefault(); zeige(jetzt - 1, 0); break;
      case 'Home': zeige(0, 0); break;
      case 'End': zeige(folien.length - 1, 'ende'); break;
      case 'r': case 'R': nochmal(); break;
      case 'n': case 'N': notizenUmschalten(); break;
      case 't': case 'T': uhrUmschalten(); break;
      case 'o': case 'O':
        uebersicht.classList.toggle('offen'); markiereUebersicht(); break;
      case 'Escape':
        if (uebersicht.classList.contains('offen')) uebersicht.classList.remove('offen');
        else { uebersicht.classList.add('offen'); markiereUebersicht(); }
        break;
      case 'f': case 'F':
        if (document.fullscreenElement) document.exitFullscreen();
        else {
          // In einem fremden Rahmen ohne allowfullscreen (SharePoint) abgelehnt
          var v = document.documentElement.requestFullscreen && document.documentElement.requestFullscreen();
          if (v && v.catch) v.catch(function () {});
        }
        break;
    }
  });

  // Bedienelemente schlucken den Klick. Wichtig beim Schieberegler: Wer zieht
  // und ausserhalb loslaesst, erzeugt einen click auf dem gemeinsamen
  // Elternelement - deshalb zaehlt, wo die Maus gedrueckt wurde.
  // [data-bedienbar] (kern-fassung 3): was eine Folie selbst anklickbar macht -
  // ein Klick darauf schaltet dort, statt weiterzublaettern
  var BEDIENUNG = 'button, a, input, select, textarea, label, .kein-klick, [data-bedienbar]';
  var gedruecktAufBedienung = false;
  rahmen.addEventListener('pointerdown', function (e) {
    gedruecktAufBedienung = !!e.target.closest(BEDIENUNG);
  });
  rahmen.addEventListener('click', function (e) {
    var ignorieren = gedruecktAufBedienung || e.target.closest(BEDIENUNG);
    gedruecktAufBedienung = false;
    if (ignorieren) return;
    if (e.shiftKey) zurueck(); else weiter();
  });

  var tippX = null;
  rahmen.addEventListener('touchstart', function (e) { tippX = e.touches[0].clientX; }, { passive: true });
  rahmen.addEventListener('touchend', function (e) {
    if (tippX === null) return;
    var d = e.changedTouches[0].clientX - tippX;
    if (Math.abs(d) > 50) { d < 0 ? weiter() : zurueck(); }
    tippX = null;
  }, { passive: true });

  document.getElementById('b-weiter').addEventListener('click', weiter);
  document.getElementById('b-zurueck').addEventListener('click', zurueck);
  document.getElementById('b-nochmal').addEventListener('click', nochmal);
  document.getElementById('b-notizen').addEventListener('click', notizenUmschalten);
  document.getElementById('b-uebersicht').addEventListener('click', function () {
    uebersicht.classList.toggle('offen'); markiereUebersicht();
  });
  uebersicht.addEventListener('click', function (e) {
    if (e.target === uebersicht) uebersicht.classList.remove('offen');
  });

  /* -------------------------------------------------------------- Loslegen */

  skaliere();
  var adresse = (location.hash || '').slice(1).split('.');
  var startFolie = parseInt(adresse[0], 10);
  var startSchritt = parseInt(adresse[1], 10);
  knoten[0].classList.add('aktiv');
  zeige(isNaN(startFolie) ? 0 : startFolie - 1, isNaN(startSchritt) ? 0 : startSchritt);

  // index.html?druck baut gleich beim Laden alles auf. Dafuer gedacht, dass
  // ein Programm die Seite druckt und kein Mensch: beforeprint kommt beim
  // Drucken aus der Kommandozeile nicht zuverlaessig an.
  // ?pruefen misst zusaetzlich jede Folie, siehe pruefbefund().
  if (/(^|[?&])(druck|pruefen)($|[=&])/.test(location.search)) druckVorbereiten();
  if (PRUEFEN) pruefbefund();

  hinaus({ sw: 'bereit', anzahl: folien.length });
  window.VORTRAG = api;
})();
