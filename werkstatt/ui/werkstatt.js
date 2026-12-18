/* Slidewright Werkstatt - die Oberflaeche.
 *
 * Weiss nichts davon, wo sie laeuft. Alles, was mit der Aussenwelt zu tun
 * hat, geht durch window.HOST (siehe host.js des jeweiligen Gehaeuses):
 *
 *   HOST.name          'vscode' | 'lokal' | 'tauri'
 *   HOST.vortragName() Anzeigename
 *   HOST.vorschauUrl() Adresse der index.html des Vortrags
 *   HOST.lesen()       -> Promise<string>  Inhalt von folien.js
 *   HOST.schreiben(t, grund, basis?) -> Promise<void>   (409, wenn basis nicht mehr auf der Platte steht)
 *   HOST.dunkel()      -> bool             dunkles Thema?  (freiwillig)
 *
 * Freiwillig, je nach Gehaeuse:
 *
 *   HOST.lage()                  -> Promise<{vortrag, extern, ordner}>
 *   HOST.unterlagenLesen/Schreiben, HOST.waehlen
 *   HOST.schluesselStand/Setzen/Loeschen
 *   HOST.verlauf/verlaufUnterschied/verlaufZurueck
 *
 * Fehlt eine davon, blendet die Oberflaeche den Bereich aus, statt zu
 * scheitern. Damit laesst sich das Gehaeuse tauschen, ohne diese Datei
 * anzufassen.
 *
 * Aufteilung: links Folien und Material, Mitte Buehne, rechts die
 * Eigenschaften in Aufklappern, unten ueber die volle Breite Sprechzettel
 * und Chat als Reiter.
 */

(function () {
  'use strict';

  var quelltext = '';     // folien.js, wie es auf der Platte steht
  var folien = [];        // FQ.lesen(quelltext)
  var jetzt = 0;          // nullbasiert
  var vorschauAnzahl = null;  // so viele Folien zaehlt die Vorschau

  /* Zaehlen Quelltext und Vorschau verschieden (eine Folie entsteht in
     einer Schleife o. ae.), zeigt jede Nummer ab dort auf einen anderen
     Block - eine Aenderung traefe die falsche Folie (Nutzer, 4. Dezember
     2026: 363 000 Token fuer eine Folie, die das Modell nie zu sehen bekam).
     Dann aendert die Werkstatt keine einzelne Folie, mit diesem Satz. */
  function zaehlungHindernis() {
    if (vorschauAnzahl === null || !folien.length || vorschauAnzahl === folien.length) return null;
    return T('w.js.zaehlung', { vorschau: vorschauAnzahl, quelle: folien.length });
  }
  function zaehlungMelden() {
    var h = zaehlungHindernis();
    if (h) melden(h, 'schlecht');
    return !!h;
  }
  var schritt = 0;
  var wahlAn = false;
  var gewaehlt = null;    // zuletzt angeklicktes Element der Folie
  var bestand = null;     // was HOST.unterlagenLesen() zuletzt lieferte
  var letzterVerlauf = [];
  var verlaufWahl = null;

  var E = function (id) { return document.getElementById(id); };
  var vorschau = E('vorschau');

  /* -------------------------------------------------------------- Meldungen */

  var meldeUhr = null;
  function protokoll(art, felder) {
    if (window.PROTOKOLL) PROTOKOLL.ereignis(Object.assign({ art: art }, felder || {}));
  }

  function melden(text, art) {
    // Was schiefgeht, ins Protokoll - das Gehaeuse entschaerft den Text
    // (Pfade, Zitiertes); gute Meldungen nicht
    if (art === 'schlecht' || art === 'warn') protokoll('meldung', { stufe: art, nachricht: String(text) });
    var m = E('meldung');
    m.textContent = text;
    m.className = 'da ' + (art || '');
    clearTimeout(meldeUhr);
    meldeUhr = setTimeout(function () { m.className = ''; }, art === 'schlecht' ? 6000 : 2600);
  }

  /** Eine Meldung mit einem Knopf daran - steht länger, damit man ihn trifft. */
  function meldenMitKnopf(text, art, knopfText, tun) {
    melden(text, art);
    var m = E('meldung');
    var k = document.createElement('button');
    k.type = 'button';
    k.className = 'meldeknopf';
    k.id = 'b-meldeknopf';
    k.textContent = knopfText;
    k.addEventListener('click', function () { m.className = ''; tun(); });
    m.appendChild(k);
    clearTimeout(meldeUhr);
    meldeUhr = setTimeout(function () { m.className = ''; }, 9000);
  }

  var standUhr = null;
  /** Die kleine Zeile in der Leiste: offen, gespeichert, Fehler. */
  // In der Huelle mit Reitern (6d)? Nur mit Fenster darueber und Schalter
  var EINGEBETTET = window.parent !== window &&
    new URLSearchParams(location.search).get('eingebettet') === '1';

  function speicherstand(text, art) {
    var s = E('speicherstand');
    s.textContent = text;
    s.className = art || '';
    clearTimeout(standUhr);
    if (art === 'gut') standUhr = setTimeout(function () { s.textContent = ''; }, 2000);
  }

  function zahl(n) { return (n || 0).toLocaleString('de-AT'); }

  /* --------------------------------------------------------------- Symbole */

  /* Eine Handvoll eigener Zeichen, 24er-Raster, nur Striche in currentColor.
     Kein Symbol-Font, nichts aus dem Netz - und jedes Symbol steht neben
     einem Wort oder hat einen title, nie allein als Bedeutungstraeger. */
  var SYMBOLE = {
    schluessel: '<circle cx="7.5" cy="12" r="3.5"/><path d="M11 12h10M18 12v3M21 12v2"/>',
    unterlagen: '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4M10 12h5M10 16h5"/>',
    zeiger: '<path d="M5 4l13 6.5-5.5 1.8L10.7 18z"/>',
    verlauf: '<circle cx="12" cy="12" r="8"/><path d="M12 8v4.5l3 2"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    bauteil: '<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>' +
             '<path d="M16.5 4v6M13.5 7h6"/>',
    ordner: '<path d="M3.5 7.5a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/>',
    datei: '<path d="M7 3.5h7l4 4v13H7z"/><path d="M14 3.5v4h4"/>',
    vortrag: '<rect x="3.5" y="5" width="17" height="11" rx="1.5"/><path d="M12 16v3.5M8.5 19.5h7M8 12.5l2.5-3 2 2 3-3.5"/>',
    schloss: '<rect x="6" y="11" width="12" height="9" rx="1.5"/><path d="M8.5 11V8a3.5 3.5 0 0 1 7 0v3"/>',
    export: '<path d="M12 4v11M7.5 10.5 12 15l4.5-4.5"/><path d="M5 19h14"/>',
    neu: '<path d="M19 12a7 7 0 1 1-2-4.9"/><path d="M19 4v4h-4"/>',
    einstellungen: '<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',
    text: '<path d="M4 20h4L18.5 9.5l-4-4L4 16z"/><path d="M13 7l4 4"/>',
    ki: '<path d="M12 3.5l1.7 5 5 1.7-5 1.7-1.7 5-1.7-5-5-1.7 5-1.7z"/><path d="M18.5 15.5l.7 2 2 .7-2 .7-.7 2-.7-2-2-.7 2-.7z"/>',
    zu: '<path d="M7 7l10 10M17 7L7 17"/>',
    hoch: '<path d="M12 19V5M6.5 10.5 12 5l5.5 5.5"/>',
    runter: '<path d="M12 5v14M6.5 13.5 12 19l5.5-5.5"/>',
    weg: '<path d="M5 7h14M10 7V4.5h4V7M7 7l1 12.5h8L17 7"/>',
    links: '<rect x="3.5" y="4.5" width="17" height="15" rx="2"/><path d="M9.5 4.5v15"/>',
    rechts: '<rect x="3.5" y="4.5" width="17" height="15" rx="2"/><path d="M14.5 4.5v15"/>',
    zettel: '<path d="M6 3.5h12v17H6z"/><path d="M9 8h6M9 12h6M9 16h4"/>',
    // Neuer Ordner und neuer Vortrag im Baum - zwei Dinge, zwei Zeichen
    // (Nutzer, 18. Dezember 2026: das „+“ legte einen Vortrag an, wo ein Ordner gemeint war)
    ordnerneu: '<path d="M3.5 7.5a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/><path d="M12 10.5v6M9 13.5h6"/>',
    vortragneu: '<rect x="3.5" y="5" width="17" height="11" rx="1.5"/><path d="M12 16v3.5M8.5 19.5h7M12 7.8v5.4M9.3 10.5h5.4"/>'
  };

  function symbol(name) {
    return '<svg class="sym" viewBox="0 0 24 24" aria-hidden="true">' +
           (SYMBOLE[name] || '') + '</svg>';
  }

  function symboleSetzen() {
    Array.prototype.forEach.call(document.querySelectorAll('[data-sym]'), function (el) {
      el.insertAdjacentHTML('afterbegin', symbol(el.dataset.sym));
    });
  }

  /* -------------------------------------------------------- Seitenleisten */

  /* Beide Seitenleisten lassen sich einklappen, damit die Buehne die ganze
     Breite haben kann. Der Zustand gilt je Rechner, nicht je Vortrag, und
     ist eine Bequemlichkeit - fehlt der Speicher, geht nichts kaputt. */
  var LEISTEN = { links: 'linkszu', rechts: 'rechtszu' };

  function leisteSetzen(seite, zu) {
    document.body.classList.toggle(LEISTEN[seite], zu);
    // Rechts kein Aufklapper: die Eigenschaften gehen mit einer Auswahl auf
    // (Nutzer, 28. November 2026), nicht von Hand
    E('b-' + seite + '-auf').hidden = seite === 'rechts' || !zu;
    if (seite === 'rechts') return;
    try { localStorage.setItem('slidewright.' + LEISTEN[seite], zu ? '1' : ''); } catch (e) { /* egal */ }
  }

  function leisteUmschalten(seite) {
    leisteSetzen(seite, !document.body.classList.contains(LEISTEN[seite]));
  }

  function leistenLaden() {
    Object.keys(LEISTEN).forEach(function (seite) {
      var zu = false;
      try { zu = localStorage.getItem('slidewright.' + LEISTEN[seite]) === '1'; } catch (e) { /* egal */ }
      // Die Eigenschaften sind zu, bis etwas gewaehlt ist
      leisteSetzen(seite, seite === 'rechts' ? !gewaehlt : zu);
      var b = null;
      try { b = parseInt(localStorage.getItem('slidewright.breite.' + seite), 10); } catch (e) { /* egal */ }
      if (isFinite(b) && b > 0) breiteSetzen(seite, b, false);
    });
  }

  /* Die Breite der Seitenleisten laesst sich an ihrer Innenkante ziehen
     (Nutzer, 27. November 2026) - wie die Hoehe des Bands unten: ziehen,
     Pfeiltasten (mit Umschalt groessere Schritte), Pos1/Ende, Enter klappt
     ein und aus, Doppelklick setzt zurueck. Gemerkt je Rechner. Gesetzt
     wird --links-breite/--rechts-breite, nicht --links: So ueberstimmt das
     Einklappen die Breite weiter. Nie so breit, dass von der Buehne weniger
     als MITTE_MIN bleibt. */
  var BREITE = { links: { min: 180, vorgabe: 240, raus: 1 }, rechts: { min: 220, vorgabe: 300, raus: -1 } };
  var MITTE_MIN = 360;
  var BREITE_SCHRITT = 16;

  function leiste(seite) { return E(seite === 'links' ? 'liste' : 'felder'); }

  function breiteJetzt(seite) { return leiste(seite).getBoundingClientRect().width; }

  function breiteMax(seite) {
    var andere = seite === 'links' ? 'rechts' : 'links';
    var dort = document.body.classList.contains(LEISTEN[andere]) ? 0 : breiteJetzt(andere);
    return Math.max(BREITE[seite].min, Math.floor(window.innerWidth - dort - MITTE_MIN));
  }

  /** Breite setzen (null: Vorgabe aus werkstatt.css), optional merken. */
  function breiteSetzen(seite, b, merken) {
    var raum = E('raum');
    if (b === null) raum.style.removeProperty('--' + seite + '-breite');
    else {
      b = Math.round(Math.max(BREITE[seite].min, Math.min(breiteMax(seite), b)));
      raum.style.setProperty('--' + seite + '-breite', b + 'px');
    }
    if (merken) {
      try {
        if (b === null) localStorage.removeItem('slidewright.breite.' + seite);
        else localStorage.setItem('slidewright.breite.' + seite, String(b));
      } catch (e) { /* egal */ }
    }
    var g = E(seite + 'griff');
    if (g) {
      g.setAttribute('aria-valuemin', BREITE[seite].min);
      g.setAttribute('aria-valuemax', breiteMax(seite));
      g.setAttribute('aria-valuenow', Math.round(breiteJetzt(seite)));
    }
    if (typeof einpassen === 'function') einpassen();
  }

  ['links', 'rechts'].forEach(function (seite) {
    var g = E(seite + 'griff');
    if (!g) return;
    var start = null;          // {x, breite}
    var plan = null;
    var richtung = BREITE[seite].raus;    // links waechst nach rechts, rechts nach links
    g.addEventListener('pointerdown', function (ev) {
      if (ev.button !== 0) return;
      ev.preventDefault();
      start = { x: ev.clientX, breite: breiteJetzt(seite) };
      try { g.setPointerCapture(ev.pointerId); } catch (e) { /* aeltere Browser */ }
      g.classList.add('zieht');
      document.body.classList.add('ziehenquer');
    });
    g.addEventListener('pointermove', function (ev) {
      if (!start) return;
      var b = start.breite + richtung * (ev.clientX - start.x);
      if (plan) cancelAnimationFrame(plan);
      plan = requestAnimationFrame(function () { plan = null; breiteSetzen(seite, b, false); });
    });
    function ende(ev) {
      if (!start) return;
      if (plan) { cancelAnimationFrame(plan); plan = null; }
      breiteSetzen(seite, start.breite + richtung * (ev.clientX - start.x), true);
      start = null;
      g.classList.remove('zieht');
      document.body.classList.remove('ziehenquer');
    }
    g.addEventListener('pointerup', ende);
    g.addEventListener('pointercancel', ende);
    g.addEventListener('dblclick', function () { breiteSetzen(seite, null, true); });
    g.addEventListener('keydown', function (ev) {
      var schritt = ev.shiftKey ? BREITE_SCHRITT * 4 : BREITE_SCHRITT;
      var b = null;
      if (ev.key === 'ArrowRight') b = breiteJetzt(seite) + richtung * schritt;
      else if (ev.key === 'ArrowLeft') b = breiteJetzt(seite) - richtung * schritt;
      else if (ev.key === 'Home') b = BREITE[seite].min;
      else if (ev.key === 'End') b = breiteMax(seite);
      else if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); leisteUmschalten(seite); return; }
      else return;
      ev.preventDefault();
      breiteSetzen(seite, b, true);
    });
  });

  // Wird das Fenster schmaler, darf keine Leiste die Buehne verdraengen
  window.addEventListener('resize', function () {
    ['links', 'rechts'].forEach(function (seite) {
      var gesetzt = E('raum').style.getPropertyValue('--' + seite + '-breite');
      if (gesetzt) breiteSetzen(seite, parseInt(gesetzt, 10), false);
    });
  });

  /* -------------------------------------------------------------- Einpassen */

  /* Die Buehne ist 1280x720 und wird per Transform eingepasst. Ein
     Transform aendert die Layoutgroesse nicht - ist der Massstab zu gross,
     laeuft die Folie unten aus dem Rahmen.

     Beim Start stimmt die Hoehe des Rahmens noch nicht: Das Band unten
     bekommt seine Hoehe erst, wenn alles steht. Deshalb nicht nur bei
     resize messen, sondern den Rahmen selbst beobachten - das deckt auch
     das Ein- und Ausklappen ab, ohne dass jeder Schalter daran denken
     muss. */
  // In einem versteckten Reiter (6d) laedt die Vorschau ohne Platz und
  // passt sich auf 0 x 0 ein - beim Aufdecken kommt bei ihr kein resize an.
  // Dann einmal neu laden, sobald Platz da ist.
  var vorschauVerdeckt = false;

  function einpassen() {
    var r = E('rahmen');
    if (!r.clientHeight) return;
    if (vorschauVerdeckt) { vorschauVerdeckt = false; vorschauLaden(); }
    var s = Math.min(r.clientWidth / 1280, r.clientHeight / 720);
    vorschau.style.transform = 'scale(' + s + ')';
    wahlLeisteSetzen();
  }

  /* ----------------------------------------------------------- Wahlleiste */

  /* Rahmen, Etikett und eine kleine Leiste an der gewaehlten Stelle. Die
     Lage meldet die Folienseite in Buehnenkoordinaten (wahlRahmen); hier
     wird sie nur mit dem eigenen Massstab umgerechnet. Meldet die Engine
     keine Lage (aeltere kern/), bleibt die Leiste weg - die rechte Spalte
     kann dasselbe. */
  var wahlRahmen = null;

  function wahlLeisteSetzen() {
    var rahmenEl = E('wahlrahmen');
    var leiste = E('wahlleiste');
    if (!gewaehlt || !wahlRahmen) {
      rahmenEl.hidden = true;
      leiste.hidden = true;
      return;
    }
    var rr = E('rahmen').getBoundingClientRect();
    var vr = vorschau.getBoundingClientRect();
    var s = vr.width / 1280;
    if (!s) return;
    var x = vr.left - rr.left + wahlRahmen.x * s;
    var y = vr.top - rr.top + wahlRahmen.y * s;
    var b = wahlRahmen.b * s;
    var h = wahlRahmen.h * s;

    rahmenEl.hidden = false;
    rahmenEl.style.left = x + 'px';
    rahmenEl.style.top = y + 'px';
    rahmenEl.style.width = b + 'px';
    rahmenEl.style.height = h + 'px';
    // Oben kein Platz fuer das Etikett: dann innen an die Kante
    rahmenEl.classList.toggle('innen', y < 24);

    leiste.hidden = false;
    var lb = leiste.offsetWidth;
    var lh = leiste.offsetHeight;
    var oben = y - lh - (y < 24 ? 8 : 30);      // ueber dem Etikett
    if (oben < 4) oben = y + h + 8;             // sonst darunter
    if (oben + lh > rr.height - 4) oben = Math.max(4, y + 8);  // sonst hinein
    var links = Math.max(4, Math.min(x, rr.width - lb - 4));
    leiste.style.left = links + 'px';
    leiste.style.top = oben + 'px';
  }

  /** Wie ein gewaehltes Element heisst: Tag und Klassen, ohne die
      Zustandsklassen der Engine - die sagen nichts darueber, *was* es ist. */
  function elementName(d) {
    return (d && d.element || 'Auswahl')
      .replace(/\.(sichtbar|weg|aktiv|sw-ueber)(?=\.|$)/g, '');
  }

  /** Die Zeile unter dem Spaltenkopf: woran die Felder darunter gerade
      arbeiten. Die feste Auswahl, sonst die Folie. */
  function kontextSetzen() {
    var f = folien[jetzt];
    if (gewaehlt) {
      E('kontextname').textContent = elementName(gewaehlt);
      E('kontextort').textContent = 'Auswahl · Folie ' + gewaehlt.folie;
    } else {
      E('kontextname').textContent = f ? ((f.felder.titel && f.felder.titel.wert) ||
        (f.felder.kurz && f.felder.kurz.wert) || 'Folie ' + (jetzt + 1)) : '—';
      E('kontextort').textContent = f ? 'Folie ' + (jetzt + 1) + ' / ' + folien.length : '';
    }
    E('kontext').classList.toggle('wahl', !!gewaehlt);
  }

  function wahlLeisteBeschriften(d) {
    var etikett = elementName(d);
    if (d.schrittAb) etikett += ' · ab Schritt ' + d.schrittAb;
    E('wahletikett').textContent = etikett;
    strukturKnoepfe(d);
    var knopf = E('b-wahl-text');
    knopf.disabled = !auswahlAenderbar();
    knopf.title = auswahlAenderbar()
      ? 'Den Text rechts in den Feldern ändern'
      : 'Dieser Text steht nicht eindeutig im Quelltext — änderbar über die KI';
  }

  function auswahlLoesen() {
    gewaehlt = null;
    if (typeof ziehFrageZu === 'function' && E('ziehfrage')) ziehFrageZu();
    auswahlZeigen(null, false);
  }

  /* Entfernen und Verschieben (Nutzer, 28. November 2026). Struktur, keine
     Pixel (Regel 4): Geaendert wird die Reihenfolge bzw. der Bestand im
     Quelltext (FQ.elementEntfernen/-Verschieben), mit Schnappschuss wie
     jede Aenderung von Hand. Was im Code entsteht, ist nicht greifbar -
     der Knopf sagt das und verweist auf den Chat. */

  /** Warum ein Element nicht greifbar ist - oder null. */
  function elementHindernis(m, nr) {
    if (!m) return 'Diese Vorschau kennt das noch nicht (älteres kern/ - links „kern/ aktualisieren“).';
    if (m.feld) return null;
    return FQ.elementGrund(quelltext, nr, m);
  }

  function strukturKnoepfe(d) {
    var nr = d.folie - 1;
    var weg = E('b-wahl-weg');
    var grund = elementHindernis(d.merkmal, nr);
    weg.disabled = !!grund;
    weg.title = grund || (d.merkmal && d.merkmal.feld ? 'Das Feld leeren - es verschwindet von der Folie'
                                                      : 'Das Element aus der Folie entfernen (zweimal klicken)');
    entfernenZurueck();
    [['b-wahl-hoch', d.vorher, 'davor', 'nach vorn'], ['b-wahl-runter', d.nachher, 'danach', 'nach hinten']]
      .forEach(function (x) {
        var k = E(x[0]);
        var g = grund || (d.merkmal && d.merkmal.feld ? 'Kicker, Titel, Lead und Fußzeile haben ihren festen Platz.' : null) ||
          (!x[1] ? 'Hier ist das Ende - weiter ' + x[3] + ' geht es nicht.' : elementHindernis(x[1], nr));
        k.disabled = !!g;
        k.title = g ? 'Eine Stelle ' + x[3] + ': ' + g : 'Eine Stelle ' + x[3];
      });
  }

  var entfernenUhr = null;
  function entfernenZurueck() {
    clearTimeout(entfernenUhr);
    var weg = E('b-wahl-weg');
    weg.classList.remove('sicher');
    weg.lastChild.textContent = 'Entfernen';
    weg.setAttribute('aria-label', 'Entfernen');
  }

  function auswahlEntfernen() {
    if (!gewaehlt || !gewaehlt.merkmal) return;
    var weg = E('b-wahl-weg');
    // Erst fragen: der zweite Klick entfernt
    if (!weg.classList.contains('sicher')) {
      weg.classList.add('sicher');
      weg.lastChild.textContent = 'Entfernen?';
      weg.setAttribute('aria-label', 'Entfernen? Noch einmal klicken');
      // Woertlich, was wegfiele - die Auswahl kommt aus der Vorschau, und
      // die koennte etwas anderes zeigen, als sie meldet
      melden('Entfernt würde: „' + kuerzen(gewaehlt.merkmal.text || gewaehlt.merkmal.tag, 80) +
             '“ - zum Entfernen noch einmal klicken.');
      entfernenUhr = setTimeout(entfernenZurueck, 6000);
      return;
    }
    entfernenZurueck();
    var m = gewaehlt.merkmal, nr = gewaehlt.folie - 1, text;
    if (zaehlungMelden()) return;
    try { text = m.feld ? FQ.feldSetzen(quelltext, nr, m.feld, '') : FQ.elementEntfernen(quelltext, nr, m); }
    catch (e) { melden(String(e.message || e), 'schlecht'); return; }
    auswahlLoesen();
    anwenden(text, 'hand', 'Entfernt: ' + kuerzen(m.text || m.tag, 50));
  }

  var ziehOffen = null;

  function ziehFrage(d) {
    ziehOffen = { von: d.von, nach: d.nach, wo: d.wo, nr: jetzt };
    E('ziehtext').textContent = '„' + kuerzen(d.von.text || d.von.tag, 40) + '“ ' +
      (d.wo === 'davor' ? 'vor' : 'hinter') + ' „' + kuerzen(d.nach.text || d.nach.tag, 40) + '“ setzen?';
    E('ziehfrage').hidden = false;
    E('b-zieh-ja').focus();
  }

  function ziehFrageZu() {
    ziehOffen = null;
    E('ziehfrage').hidden = true;
  }

  function elementVerschieben(von, nach, wo, nr) {
    var text;
    if (zaehlungMelden()) return;
    try { text = FQ.elementVerschieben(quelltext, nr, von, nach, wo); }
    catch (e) { melden(String(e.message || e), 'schlecht'); return; }
    auswahlLoesen();
    anwenden(text, 'hand', 'Verschoben: ' + kuerzen(von.text || von.tag, 50));
  }

  function kuerzen(t, n) {
    t = String(t || '');
    return t.length > n ? t.slice(0, n - 1) + '…' : t;
  }

  window.addEventListener('resize', einpassen);
  if (window.ResizeObserver) {
    new ResizeObserver(einpassen).observe(E('rahmen'));
  }

  /* ------------------------------------------------------------ Vorschau */

  function anVorschau(nachricht) {
    if (vorschau.contentWindow) vorschau.contentWindow.postMessage(nachricht, '*');
  }

  function gehe(nr, sch) {
    jetzt = Math.max(0, Math.min(folien.length - 1, nr));
    schritt = sch || 0;
    anVorschau({ sw: 'gehe', folie: jetzt + 1, schritt: schritt });
    zeichneListe();
    zeichneFelder();
  }

  /* Markdown setzt der Vortrag, nicht wir: H.markdown steht dort ohnehin,
     und eine zweite Fassung in der Oberflaeche waere die, die veraltet. */
  var markdownWarte = {};
  var markdownId = 1;

  function markdownSetzen(text) {
    return new Promise(function (fertig) {
      var id = markdownId++;
      markdownWarte[id] = fertig;
      anVorschau({ sw: 'markdown', id: id, text: text });
      setTimeout(function () {
        if (markdownWarte[id]) { delete markdownWarte[id]; fertig(null); }
      }, 1500);
    });
  }

  window.addEventListener('message', function (e) {
    var d = e.data;
    if (!d || typeof d !== 'object') return;
    // Nur die Vorschau spricht mit uns. Vorschlaege laufen im Gehaeuse,
    // nicht in einem Rahmen hier - aber was immer sonst eine Nachricht
    // schickt, darf weder Folie noch Auswahl verstellen.
    if (e.source !== vorschau.contentWindow) return;
    if (d.sw === 'bereit' || d.sw === 'stand') fernsteuerungDa();

    if (d.sw === 'markdown') {
      var ruf = markdownWarte[d.id];
      if (ruf) { delete markdownWarte[d.id]; ruf(d.html); }

    } else if (d.sw === 'taste') {
      // Nur eine Bitte der Vorschau: Sie kann damit die Praesentation
      // beenden oder das Chatfeld oeffnen, nie etwas senden oder schreiben
      if (praesentieren) praesTaste(String(d.taste), !!d.offen);

    } else if (d.sw === 'bereit') {
      vorschauLaedt = false;
      if (typeof d.anzahl === 'number') { vorschauAnzahl = d.anzahl; listenHinweis(); }
      clearTimeout(ladeUhr);
      anVorschau({ sw: 'gehe', folie: jetzt + 1, schritt: schritt });
      if (wahlAn) anVorschau({ sw: 'wahlmodus', an: true });
      if (praesentieren) anVorschau({ sw: 'tasten', an: true });
      anVorschau({ sw: 'namen?' });
      // Die frische Seite kennt die Wahl nicht mehr - zurueckgeben, damit
      // Rahmen und Leiste nach dem Speichern stehen bleiben
      if (gewaehlt && gewaehlt.pfad) {
        anVorschau({ sw: 'waehle', folie: gewaehlt.folie, pfad: gewaehlt.pfad });
      }

    } else if (d.sw === 'stand') {
      if (vorschauLaedt) return;
      jetzt = d.folie - 1;
      schritt = d.schritt;
      E('schrittanzeige').textContent =
        T('w.js.schrittanzeige', { folie: d.folie, anzahl: d.anzahl }) +
        (d.schritte ? T('w.js.schrittanzeige.schritt', { schritt: d.schritt, schritte: d.schritte }) : '');
      listeMarkieren();
      if (!offeneFelder()) { zeichneFelder(); zettelSetzen(); }
      sendezeileSetzen();
      if (gewaehlt) { wahlRahmen = d.wahlRahmen || null; wahlLeisteSetzen(); }

    } else if (d.sw === 'namen') {
      // Kommt aus der Vorschau, also von der Folie: nur, was wie ein
      // Bezeichner aussieht, und nicht beliebig viel davon
      var namen = function (l) {
        return (Array.isArray(l) ? l : []).map(String).filter(function (n) {
          return /^[A-Za-z_$][\w$]{0,40}$/.test(n);
        }).slice(0, 200);
      };
      vorschauNamenStand = { H: namen(d.H), BILD: namen(d.BILD) };

    } else if (d.sw === 'wahllage') {
      if (vorschauLaedt) return;
      if (gewaehlt) { wahlRahmen = d.wahlRahmen || null; wahlLeisteSetzen(); }

    } else if (d.sw === 'ueber') {
      if (!gewaehlt) auswahlZeigen(d.leer ? null : d, false);

    } else if (d.sw === 'ziehen') {
      // Die Vorschau ist nicht vertrauenswuerdig - eine Folie konnte per
      // Nachricht folien.js in einer Schleife umschreiben und so alle
      // Schnappschuesse verdraengen (sicherheits-pruefer, 0.6.7, M2). Jetzt:
      // nur im Wahlmodus der Werkstatt, nur mit fester Auswahl, und
      // geschrieben wird erst nach einem Klick hier im Werkstattfenster.
      if (wahlAn && gewaehlt && d.folie - 1 === jetzt && d.von && d.nach &&
          (d.wo === 'davor' || d.wo === 'danach')) {
        ziehFrage(d);
      }

    } else if (d.sw === 'wahl') {
      gewaehlt = d;
      auswahlZeigen(d, true);
      wahlRahmen = d.wahlRahmen || null;
      wahlLeisteBeschriften(d);
      wahlLeisteSetzen();
      if (d.folie - 1 !== jetzt) gehe(d.folie - 1, d.schritt);
    }
  });

  function vorschauLaden() {
    vorschauAnzahl = null;              // gilt erst wieder, wenn die neue Seite sich meldet
    // Der Zeitstempel gilt der ganzen Vorschau, nicht nur der index.html:
    // Die index.html des Vortrags haengt ihn an ihre eigenen Dateien weiter.
    // Ohne das laedt der Browser die alte folien.js aus dem Cache.
    var url = HOST.vorschauUrl();
    vorschauVerdeckt = !E('rahmen').clientHeight;
    // Gleich auf der richtigen Folie anfangen (#2.3 = Folie 2, Schritt 3),
    // sonst blitzt nach jedem Speichern Folie 1 auf.
    vorschau.src = url + (url.indexOf('?') < 0 ? '?' : '&') + 'w=' + Date.now() +
      '#' + (jetzt + 1) + (schritt > 0 ? '.' + schritt : '');
    // Bis 'bereit' kommt, zaehlt kein 'stand': Die frische Seite meldet beim
    // Aufbau ihren Startzustand, und frueher sprang die Werkstatt danach
    // auf Folie 1 - jede weitere Aenderung suchte dann in der falschen
    // Folie. Die Frist fuer Engines, die kein 'bereit' schicken.
    vorschauLaedt = true;
    clearTimeout(ladeUhr);
    ladeUhr = setTimeout(function () { vorschauLaedt = false; }, 4000);
    // Spricht die Seite nach 8 s noch kein Wort, laedt sie keine
    // kern/vortrag.js (eigene, aeltere Ablaufsteuerung) - dann gehen
    // Auswahl und Ziehen nicht, und das soll man erfahren,
    // statt ins Leere zu klicken
    clearTimeout(fernUhr);
    fernUhr = setTimeout(function () {
      if (fernsteuerung !== 'offen') return;
      fernsteuerung = 'fehlt';
      E('schrittanzeige').textContent = 'Vortrag ohne Fernsteuerung';
      E('b-wahl').title = OHNE_FERN;
      if (wahlAn) { wahlAn = false; E('b-wahl').classList.remove('an'); }
      melden(OHNE_FERN, 'warn');
    }, 8000);
    if (fernsteuerung !== 'fehlt') fernsteuerung = 'offen';
  }

  var vorschauLaedt = false;
  var ladeUhr = null;

  /* Antwortet die Vorschau? 'offen' (wird geladen), 'da', 'fehlt'.
     Bleibt 'fehlt' auch beim Neuladen stehen, bis die Seite doch spricht. */
  var fernsteuerung = 'offen';
  var fernUhr = null;
  var WAHL_TITEL = 'Element wählen: auf der Folie zeigen und anklicken (Esc löst)';
  var OHNE_FERN = 'Dieser Vortrag lädt nicht kern/vortrag.js, sondern eine eigene Ablaufsteuerung. ' +
    'Element wählen und Ziehen gehen hier nicht — Ändern geht über den Chat.';
  function fernsteuerungDa() {
    clearTimeout(fernUhr);
    if (fernsteuerung === 'fehlt') E('b-wahl').title = WAHL_TITEL;
    fernsteuerung = 'da';
  }

  /* --------------------------------------------------------------- Auswahl */

  /* Was angeklickt wurde, soll aenderbar sein - nicht nur auffindbar.
     Steht der Text des Elements genau einmal im Quelltext der Folie, wird
     er hier direkt geaendert. Sonst sagt die Oberflaeche, warum nicht, und
     reicht die Auswahl an den Chat weiter. */

  var auswahlText = null;      // das ganze Element, wenn es so im Quelltext steht
  var auswahlTeile = [];       // sonst je Textstueck: {alt, grund, anzahl}

  /* Steht das Element als Ganzes (innerHTML) genau einmal in einer
     Zeichenkette, ist es ein Feld - mit Auszeichnung, damit die Markierung
     geht. Sonst ein Feld je Textstueck, in Lesereihenfolge: Eine
     Tabellenzeile aus einem Array steht nirgends als Ganzes, ihre Zellen
     aber schon. Was sich nicht eindeutig finden laesst, steht gesperrt da,
     mit Grund - nicht stillschweigend weg. */
  function auswahlTeileBauen(d) {
    auswahlText = null;
    auswahlTeile = [];
    if (!d) return;
    if (d.html && FQ.textFinden(quelltext, jetzt, d.html)) { auswahlText = d.html; return; }
    // Aeltere Engines liefern nur texte (nach Laenge sortiert)
    var stuecke = d.stuecke || (d.texte || []).map(function (t) { return t.trim(); });
    var gesehen = {};
    stuecke.forEach(function (t) {
      if (!t || gesehen[t]) return;
      gesehen[t] = true;
      var r = FQ.textSuchen(quelltext, jetzt, t);
      auswahlTeile.push({ alt: t, grund: r.stelle ? null : r.grund, anzahl: r.anzahl || 0 });
    });
  }

  function auswahlAenderbar() {
    return !!auswahlText || auswahlTeile.some(function (t) { return !t.grund; });
  }

  var GESPERRT_WEIL = {
    fehlt: 'Wird im Code berechnet oder zusammengesetzt — änderbar über die KI.',
    kurz: 'Zu kurz, um es sicher im Quelltext zu finden — änderbar über die KI.'
  };

  function teilGrund(t) {
    if (t.grund === 'mehrfach') {
      return 'Steht ' + t.anzahl + '-mal in dieser Folie — welche Stelle gemeint ist, ' +
             'bleibt offen. Änderbar über die KI.';
    }
    return GESPERRT_WEIL[t.grund] || 'Nicht änderbar.';
  }

  function auswahlStueckeZeichnen() {
    var kasten = E('auswahlstuecke');
    kasten.innerHTML = '';
    kasten.hidden = !auswahlTeile.length;
    auswahlTeile.forEach(function (t, i) {
      var div = document.createElement('div');
      div.className = 'feld' + (t.grund ? ' gesperrt' : '');
      div.dataset.stueck = i;
      var label = document.createElement('label');
      label.textContent = 'Text ' + (i + 1) + (auswahlTeile.length > 1 ? ' von ' + auswahlTeile.length : '');
      div.appendChild(label);
      var feld = document.createElement('textarea');
      feld.rows = t.alt.length > 120 ? 3 : t.alt.length > 45 ? 2 : 1;
      feld.spellcheck = false;
      feld.value = t.alt;
      feld.id = 'auswahlstueck-' + i;
      label.htmlFor = feld.id;
      div.appendChild(feld);
      if (t.grund) {
        feld.readOnly = true;
        var warum = document.createElement('p');
        warum.className = 'warumgesperrt';
        warum.textContent = teilGrund(t);
        div.appendChild(warum);
      } else {
        feld.addEventListener('input', function () { stueckGeaendert(i); });
        feld.addEventListener('keydown', function (ev) {
          if (ev.key === 'Enter' && (ev.ctrlKey || ev.metaKey)) {
            ev.preventDefault(); stueckSchreiben(i);
          }
        });
      }
      kasten.appendChild(div);
    });
  }

  var stueckUhr = null, stueckOffen = null;
  function stueckGeaendert(i) {
    speicherstand(T('w.js.ungespeichert'), 'offen');
    // Wer schnell ins naechste Feld wechselt, verliert das vorige nicht
    if (stueckOffen !== null && stueckOffen !== i) stueckSchreiben(stueckOffen);
    clearTimeout(stueckUhr);
    stueckOffen = i;
    stueckUhr = setTimeout(function () { stueckSchreiben(i); }, 800);
  }

  function stueckSchreiben(i) {
    clearTimeout(stueckUhr);
    stueckOffen = null;
    var t = auswahlTeile[i];
    var feld = E('auswahlstueck-' + i);
    if (!t || t.grund || !feld) return;
    // So, wie es geschrieben wird: Ein Umbruch wird zum Leerzeichen (die
    // Zeichenkette vertraegt keinen). Das Feld zeigt danach dasselbe wie
    // die Datei - sonst findet die naechste Aenderung ihren Text nicht.
    var neu = feld.value.replace(/\r?\n/g, ' ');
    if (neu === t.alt) { feld.value = neu; return; }
    if (!neu.trim()) {
      melden('Leer lässt sich ein Stück hier nicht machen — zum Entfernen die KI fragen.', 'schlecht');
      return;
    }
    var text;
    if (zaehlungMelden()) return;
    try { text = FQ.textErsetzen(quelltext, jetzt, t.alt, neu); }
    catch (e) { melden(String(e.message || e), 'schlecht'); return; }
    t.alt = neu;
    if (feld.value !== neu) feld.value = neu;
    anwenden(text, 'hand', 'Text geändert');
  }

  function auswahlZeigen(d, fest) {
    if (fest || !d) sendezeileSetzen();
    // Eigenschaften auf, solange etwas gewaehlt ist; Werkzeuge nur dann
    if (fest && d) leisteSetzen('rechts', false);
    if (!d && !gewaehlt) {
      leisteSetzen('rechts', true);
      ['b-wahl-hoch', 'b-wahl-runter', 'b-wahl-weg'].forEach(function (id) { E(id).disabled = true; });
    }
    var falte = E('a-auswahl');
    falte.hidden = !d;
    kontextSetzen();
    if (!d) {
      auswahlTeileBauen(null);
      auswahlStueckeZeichnen();
      chatAuswahl(null);
      if (!gewaehlt) {
        wahlRahmen = null;
        wahlLeisteSetzen();
        anVorschau({ sw: 'wahl-weg' });
      }
      return;
    }
    falte.open = true;
    // Bei fester Wahl nennt die Kontextzeile den Namen schon - hier dann
    // nur noch, ab welchem Schritt es erscheint
    E('auswahlart').textContent = (fest ? '' : elementName(d)) +
      (d.schrittAb ? (fest ? '' : ' · ') + 'ab Schritt ' + d.schrittAb : '');
    E('auswahlart').hidden = !E('auswahlart').textContent;
    E('auswahltext').textContent = d.beschreibung || '(ohne Text)';

    auswahlTeileBauen(fest ? d : null);
    var feld = E('auswahlfeld');
    var grund = E('auswahlgrund');
    // Die Felder zeigen den Text schon - doppelt, und dazu nicht
    // aenderbar, verwirrte das nur
    E('auswahltext').hidden = fest && (!!auswahlText || auswahlTeile.length > 0);

    if (!fest) {
      feld.hidden = true;
      grund.hidden = false;
      grund.textContent = 'Klicken, um auszuwählen.';
    } else if (auswahlText) {
      feld.hidden = false;
      grund.hidden = true;
      E('auswahltextfeld').value = auswahlText;
    } else {
      feld.hidden = true;
      grund.hidden = auswahlAenderbar();
      grund.textContent = auswahlTeile.length
        ? 'Kein Stück davon steht eindeutig im Quelltext. Änderbar über die KI.'
        : 'Dieses Element hat keinen Text. Änderbar über die KI.';
    }
    auswahlStueckeZeichnen();
    if (fest) chatAuswahl(d);
  }

  function auswahlSchreiben() {
    var neu = E('auswahltextfeld').value.replace(/\r?\n/g, ' ');
    if (!auswahlText || neu === auswahlText) return;
    if (!neu.trim()) {
      melden('Leer lässt sich der Text hier nicht machen — zum Entfernen die KI fragen.', 'schlecht');
      return;
    }
    var text;
    if (zaehlungMelden()) return;
    try { text = FQ.textErsetzen(quelltext, jetzt, auswahlText, neu); }
    catch (e) { melden(String(e.message || e), 'schlecht'); return; }
    auswahlText = neu;
    if (E('auswahltextfeld').value !== neu) E('auswahltextfeld').value = neu;
    anwenden(text, 'hand', 'Text geändert');
  }

  /* ----------------------------------------------------------- Folienliste */

  function zeichneListe() {
    var ol = E('folienliste');
    ol.innerHTML = '';
    E('folienzahl').textContent = folien.length ? folien.length : '';
    folien.forEach(function (f, i) {
      var li = document.createElement('li');
      if (i === jetzt) li.className = 'hier';
      var titel = (f.felder.titel && f.felder.titel.wert) ||
                  (f.felder.kurz && f.felder.kurz.wert) ||
                  (f.felder.kicker && f.felder.kicker.wert) || '—';
      li.innerHTML = '<b>' + (i + 1) + '</b><span></span>' +
        '<span class="schub"><button data-hoch="' + i + '" title="nach vorn">↑</button>' +
        '<button data-runter="' + i + '" title="nach hinten">↓</button>' +
        '<button data-weg="' + i + '" title="Folie löschen (zweimal klicken)">✕</button></span>';
      li.querySelector('span').textContent = titel;
      li.addEventListener('click', function (ev) {
        if (ev.target.dataset.hoch !== undefined) { verschieben(i, i - 1); return; }
        if (ev.target.dataset.runter !== undefined) { verschieben(i, i + 1); return; }
        if (ev.target.dataset.weg !== undefined) { folieLoeschenFragen(ev.target, i); return; }
        // Eine Folie anklicken heisst: zurueck zu den Folien
        if (ansichtAktiv !== 'folien') ansichtZeigen('folien');
        gehe(i, 0);
      });
      ol.appendChild(li);
    });
    listenHinweis();
  }

  /** Nur die Markierung der aktuellen Folie. Die Vorschau meldet sich nach
      jedem Laden mehrmals; entstuende die Liste dabei neu, waere ein „Löschen?“
      am Knopf weg, und der zweite Klick fragte wieder nur (gesehen auf einem
      GitHub-Laeufer, 18. Dezember 2026). */
  function listeMarkieren() {
    var zeilen = E('folienliste').children;
    if (zeilen.length !== folien.length) { zeichneListe(); return; }
    Array.prototype.forEach.call(zeilen, function (li, i) { li.className = i === jetzt ? 'hier' : ''; });
  }

  /** Der Satz unter der Liste - er haengt auch davon ab, was die Vorschau zaehlt. */
  function listenHinweis() {
    var zh = zaehlungHindernis();
    E('listehinweis').textContent = zh || (folien.length
      ? T('w.js.liste.hinweis')
      : T('w.js.liste.leer'));
    E('listehinweis').classList.toggle('warnung', !!zh);
  }

  /* ---------------------------------------------------------------- Felder */

  /* Zwei Gruppen statt einer langen Liste. Der Sprechzettel steht hier
     nicht mehr - er gehoert nach unten, wo Platz ist. */

  var KOPF = ['kicker', 'titel', 'lead', 'fuss'];
  var REST = ['material', 'kurz', 'klasse', 'akt'];
  var BESCHRIFTUNG = {
    kicker: 'Kickerzeile', titel: 'Titel', lead: 'Einleitung',
    fuss: 'Fußzeile', material: 'Material', kurz: 'Kurzname',
    klasse: 'Klasse', akt: 'Abschnitt'
  };
  var MEHRZEILIG = { lead: 3 };
  var ANBIETEN = ['titel', 'kicker', 'lead', 'material'];

  var offen = {};          // Feldname -> noch nicht geschriebener Wert
  function offeneFelder() { return Object.keys(offen).length > 0; }

  function zeichneFelder() {
    var f = folien[jetzt];
    E('feldernr').textContent = f ? (jetzt + 1) : '—';
    kontextSetzen();
    offen = {};
    felderGruppe(E('feldliste'), KOPF, f);
    felderGruppe(E('feldliste-rest'), REST, f);
    E('felderhinweis').textContent = f && f.ausCode
      ? T('w.js.felder.auscode')
      : f
      ? T('w.js.felder.hinweis')
      : '';
  }

  function felderGruppe(kasten, namen, f) {
    kasten.innerHTML = '';
    if (!f) return;
    namen.forEach(function (name) {
      var feld = f.felder[name];
      if (!feld && ANBIETEN.indexOf(name) < 0) return;

      var div = document.createElement('div');
      div.className = 'feld' + (feld && !feld.aenderbar ? ' gesperrt' : '');
      div.dataset.feld = name;
      var label = document.createElement('label');
      label.textContent = BESCHRIFTUNG[name] || name;
      div.appendChild(label);

      var zeilen = MEHRZEILIG[name];
      var eingabe = document.createElement(zeilen ? 'textarea' : 'input');
      if (zeilen) eingabe.rows = zeilen;
      eingabe.value = feld ? feld.wert : '';
      eingabe.spellcheck = false;

      if (feld && !feld.aenderbar) {
        eingabe.readOnly = true;
        var warum = document.createElement('p');
        warum.className = 'warumgesperrt';
        warum.textContent = 'Zusammengesetzter Wert — nur im Code änderbar.';
        div.appendChild(eingabe);
        div.appendChild(warum);
      } else {
        eingabe.addEventListener('input', function () {
          var alt = feld ? feld.wert : '';
          if (eingabe.value === alt) delete offen[name];
          else offen[name] = eingabe.value;
          spaeterSpeichern();
        });
        eingabe.addEventListener('keydown', function (ev) {
          if (ev.key === 'Enter' && (ev.ctrlKey || ev.metaKey)) {
            ev.preventDefault(); jetztSpeichern();
          }
        });
        div.appendChild(eingabe);
      }
      kasten.appendChild(div);
    });
  }

  /* ----------------------------------------------------- Selbst speichern */

  /* Frueher gab es einen Knopf, und wer ihn nicht fand, wunderte sich,
     warum die Folie sich nicht aendert. Jetzt wird nach kurzer Pause von
     selbst geschrieben - gefahrlos, weil vor jedem Schreiben ein
     Schnappschuss entsteht und der Verlauf zurueckfuehrt. */

  var speicherUhr = null;

  function spaeterSpeichern() {
    speicherstand(T('w.js.ungespeichert'), 'offen');
    clearTimeout(speicherUhr);
    speicherUhr = setTimeout(jetztSpeichern, 800);
  }

  function jetztSpeichern() {
    clearTimeout(speicherUhr);
    var namen = Object.keys(offen);
    if (!namen.length) return;
    var neu = quelltext;
    if (zaehlungMelden()) return;
    try {
      namen.forEach(function (name) {
        neu = FQ.feldSetzen(neu, jetzt, name, offen[name]);
      });
    } catch (e) {
      speicherstand(T('w.js.fehler'), 'offen');
      melden(String(e.message || e), 'schlecht');
      return;
    }
    offen = {};
    anwenden(neu, 'hand');
  }

  /* ------------------------------------------------------- Veroeffentlichen */

  /* Der Vortrag als eine .html-Datei zum Weitergeben (Fahrplan 4b). Das
     Gehaeuse baut sie (host/lokal/einzeldatei.py) und legt sie neben die
     index.html (<Ordner>.html, 29. November 2026); ein Gehaeuse ohne
     HOST.veroeffentlichen bietet sie wie frueher zum Herunterladen an. Es
     geht nur hinaus, was die index.html selbst laedt - kein Chat, keine
     Unterlagen, kein Verlauf. */

  function entferntText(r) {
    return r.entfernt && r.entfernt.length
      ? T('w.ab.entfernt', { n: r.entfernt.length })
      : '';
  }

  function kbText(bytes) {
    return bytes < 1024 ? bytes + ' B' : Math.round(bytes / 1024).toLocaleString('de-AT') + ' KB';
  }

  var exportLaeuft = false;

  /** Beide Knoepfe (Kopfleiste und Reiterleiste) sperren bzw. freigeben. */
  function exportKnoepfe(gesperrt) {
    exportLaeuft = gesperrt;
    ['b-export', 'b-folien-veroeffentlichen'].forEach(function (id) {
      var k = E(id);
      if (k) k.disabled = gesperrt;
    });
  }

  function exportieren() {
    if (!HOST.exportieren || exportLaeuft) return;
    // Exportiert wird, was auf der Platte steht - Ungespeichertes fehlte
    if (E('speicherstand').classList.contains('offen')) {
      melden('Es gibt noch ungespeicherte Änderungen — kurz warten, dann noch einmal.', 'schlecht');
      return;
    }
    exportKnoepfe(true);
    if (HOST.veroeffentlichen) {
      HOST.veroeffentlichen().then(function (r) {
        if (!r.ok) { melden(T('w.ab.nicht_veroeffentlicht') + (r.fehler || T('w.ab.unbekannt')), 'schlecht'); return; }
        meldenMitKnopf(T('w.ab.neben_index', { name: r.name }) + ' · ' + kbText(r.bytes) +
                       T('w.ab.offline') + entferntText(r), 'gut',
                       T('w.ab.explorer'), function () {
                         HOST.veroeffentlichen(true).then(function (z) {
                           if (!z.ok) melden(z.fehler || 'Nicht gefunden.', 'schlecht');
                         });
                       });
      }).catch(function (e) {
        melden(T('w.ab.nicht_veroeffentlicht') + e, 'schlecht');
      }).then(function () { exportKnoepfe(false); });
      return;
    }
    HOST.exportieren().then(function (r) {
      if (!r.ok) { melden(T('w.ab.nicht_veroeffentlicht') + (r.fehler || T('w.ab.unbekannt')), 'schlecht'); return; }
      var blob = new Blob([r.html], { type: 'text/html;charset=utf-8' });
      var adresse = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = adresse;
      a.download = r.name;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(function () { URL.revokeObjectURL(adresse); }, 60000);
      melden(r.name + ' · ' + kbText(r.bytes) + T('w.ab.offline') +
             entferntText(r), 'gut');
    }).catch(function (e) {
      melden(T('w.ab.nicht_veroeffentlicht') + e, 'schlecht');
    }).then(function () { exportKnoepfe(false); });
  }

  /** Der einzige Weg, der die Datei anfasst. Erst rechnen, dann pruefen,
      dann schreiben - nie umgekehrt. */
  function anwenden(neuerText, grund, was, erwartet) {
    var p = FQ.pruefen(neuerText, erwartet === undefined ? folien.length : erwartet);
    if (!p.gut) {
      speicherstand(T('w.js.fehler'), 'offen');
      melden('Nicht gespeichert: ' + p.grund, 'schlecht');
      return Promise.resolve(false);
    }
    return HOST.schreiben(neuerText, grund || 'hand', quelltext).then(function () {
      quelltext = neuerText;
      folien = FQ.lesen(quelltext);
      zeichneListe();
      vorschauLaden();
      leerHinweis();
      speicherstand(T('w.js.gespeichert'), 'gut');
      if (was) melden(was, 'gut');
      return true;
    }).catch(function (e) {
      speicherstand(T('w.js.fehler'), 'offen');
      melden('Schreiben fehlgeschlagen: ' + e, 'schlecht');
      return false;
    });
  }

  function verschieben(von, nach) {
    if (nach < 0 || nach >= folien.length) return;
    var neu;
    try { neu = FQ.verschieben(quelltext, von, nach); }
    catch (e) { melden(String(e.message || e), 'schlecht'); return; }
    jetzt = nach;
    anwenden(neu, 'hand', 'Folie ' + (von + 1) + ' ist jetzt Nummer ' + (nach + 1)).then(function (ok) {
      if (ok) chatNummern(function (n) {
        if (n === von) return nach;
        if (von < nach && n > von && n <= nach) return n - 1;
        if (nach < von && n >= nach && n < von) return n + 1;
        return n;
      });
    });
  }

  /* Einfuegen und Loeschen (6c) - derselbe Schreibweg, mit Schnappschuss */

  var NEUE_FOLIE = "{\n    titel: 'Neue Folie',\n    lead: '',\n    notizen: ''\n  }";

  function folieNeu() {
    if (!folien.length) return;
    var neu;
    try { neu = FQ.einfuegen(quelltext, jetzt, NEUE_FOLIE); }
    catch (e) { melden(String(e.message || e), 'schlecht'); return; }
    var nach = jetzt;
    anwenden(neu, 'hand', 'Neue Folie ' + (nach + 2) + ' angelegt', folien.length + 1).then(function (ok) {
      if (!ok) return;
      chatNummern(function (n) { return n > nach ? n + 1 : n; });
      gehe(nach + 1, 0);
    });
  }

  /* Neue Folie mit Bauteil (7b): das Beispiel aus der kern/bauteile.js der
     Werkstatt, ohne Modell - derselbe Schreibweg wie „+“. Angeboten nur,
     wenn der Vortrag dieselbe Bibliothek laedt; sonst liefe die Folie dort
     nicht oder anders. */

  function bauteilBeispiel(name) {
    var text = window.BAUTEIL && typeof BAUTEIL.beispiel === 'function' ? BAUTEIL.beispiel(name) : null;
    if (typeof text !== 'string' || !/^\{[\s\S]*\}$/.test(text)) return null;
    // Eingerueckt wie NEUE_FOLIE: der Block steht zwei Leerzeichen tiefer
    return text.split('\n').map(function (z, i) { return i && z ? '  ' + z : z; }).join('\n');
  }

  /* Die Bauteilbibliothek (Nutzer, 27. November 2026): was es schon gibt,
     jedes auf seiner eigenen Folie zum Ausprobieren, einzufuegen mit einem
     Klick. Die Spielflaeche ist schaufenster.html - das Beispiel aus der
     kern/bauteile.js der Werkstatt, abgeschottet gerahmt. Ansehen geht
     immer; einfuegen nur, wenn der Vortrag dieselbe Bibliothek laedt
     (sonst liefe die Folie dort nicht oder anders). */

  var sfName = '';

  /** Zweck, Passt fuer ... aus der Beschreibung fuers Modell - eine Quelle. */
  function bauteilFelder(text) {
    var f = {};
    text.split('\n').forEach(function (z) {
      var m = /^(Zweck|Passt für|Passt nicht für|Schritte|Bedienung): ([\s\S]*)$/.exec(z);
      if (m) f[m[1]] = m[2].replace(/\s+/g, ' ');
    });
    return f;
  }

  function bauteileAlle() {
    if (!window.BAUTEIL || typeof BAUTEIL.beschreibungen !== 'function') return [];
    try { return BAUTEIL.beschreibungen(); } catch (e) { return []; }
  }

  function schaufensterOffen() { return !E('schaufenster').hidden; }

  /** Die Folie im Rahmen einpassen - wie einpassen() fuer die Vorschau. */
  function schaufensterEinpassen() {
    var b = E('sf-rahmen').parentNode;
    if (!b.clientWidth) return;
    E('sf-rahmen').style.transform = 'scale(' + Math.min(b.clientWidth / 1280, b.clientHeight / 720) + ')';
  }
  if (E('sf-rahmen') && window.ResizeObserver) {
    new ResizeObserver(schaufensterEinpassen).observe(E('sf-rahmen').parentNode);
  }

  function schaufensterZu() {
    if (!schaufensterOffen()) return;
    E('schaufenster').hidden = true;
    E('sf-rahmen').removeAttribute('src');
    ['b-bauteile', 'b-folie-bauteil'].forEach(function (id) {
      if (E(id)) E(id).setAttribute('aria-expanded', 'false');
    });
  }

  function schaufensterAuf(name) {
    var alle = bauteileAlle();
    var liste = E('sf-liste');
    liste.innerHTML = '';
    alle.forEach(function (b) {
      var zweck = bauteilFelder(b.text).Zweck || '';
      if (zweck.length > 90) zweck = zweck.slice(0, 88).replace(/\s\S*$/, '') + ' …';
      var k = liste.appendChild(el('button'));
      k.type = 'button';
      k.setAttribute('role', 'option');
      k.dataset.bauteil = b.name;
      k.appendChild(el('span', 'bt-name', 'BAUTEIL.' + b.name));
      k.appendChild(el('span', 'bt-zweck', zweck));
      k.addEventListener('click', function () { schaufensterZeigen(b.name); });
    });
    E('sf-zahl').textContent = alle.length + (alle.length === 1 ? ' Bauteil' : ' Bauteile');
    E('schaufenster').hidden = false;
    schaufensterEinpassen();
    ['b-bauteile', 'b-folie-bauteil'].forEach(function (id) {
      if (E(id)) E(id).setAttribute('aria-expanded', 'true');
    });
    if (alle.length) schaufensterZeigen(name && alle.some(function (b) { return b.name === name; }) ? name : (sfName || alle[0].name));
    var gewaehlt = liste.querySelector('[aria-selected="true"]');
    if (gewaehlt) gewaehlt.focus();
  }

  function schaufensterZeigen(name) {
    var b = bauteileAlle().filter(function (x) { return x.name === name; })[0];
    if (!b) return;
    sfName = name;
    Array.prototype.forEach.call(E('sf-liste').querySelectorAll('button'), function (k) {
      k.setAttribute('aria-selected', k.dataset.bauteil === name ? 'true' : 'false');
    });
    E('sf-rahmen').src = 'schaufenster.html?bauteil=' + encodeURIComponent(name);
    var f = bauteilFelder(b.text);
    var dl = E('sf-text');
    dl.innerHTML = '';
    [['Zweck', 'Wozu'], ['Passt für', 'Passt für'], ['Passt nicht für', 'Passt nicht für'],
     ['Bedienung', 'Bedienung'], ['Schritte', 'Schritte']].forEach(function (p) {
      if (!f[p[0]]) return;
      dl.appendChild(el('dt', '', p[1]));
      dl.appendChild(el('dd', '', f[p[0]]));
    });
    var geht = bauteileStand === 'aktuell' && folien.length > 0;
    E('b-sf-einfuegen').disabled = !geht;
    E('sf-hinweis').textContent = geht
      ? 'nach Folie ' + (jetzt + 1) + ', mit Schnappschuss - Inhalt danach im Chat oder in den Feldern anpassen'
      : !folien.length ? 'Erst einen Vortrag öffnen.'
      : bauteileStand === 'abweichend' ? 'Dieser Vortrag lädt eine andere Fassung von bauteile.js - einfügen geht hier nicht.'
      : 'Dieser Vortrag lädt keine Bauteile (älteres kern/) - links steht dann „kern/ aktualisieren“.';
  }

  function folieMitBauteil(name) {
    schaufensterZu();
    if (!folien.length || bauteileStand !== 'aktuell') return;
    var text = bauteilBeispiel(name);
    if (!text) { melden('Zu „' + name + '“ gibt es kein Beispiel.', 'schlecht'); return; }
    var neu;
    try { neu = FQ.einfuegen(quelltext, jetzt, text); }
    catch (e) { melden(String(e.message || e), 'schlecht'); return; }
    var nach = jetzt;
    anwenden(neu, 'hand', 'Neue Folie ' + (nach + 2) + ' mit BAUTEIL.' + name + ' - das Beispiel der Bibliothek, ' +
             'Inhalt noch anpassen', folien.length + 1).then(function (ok) {
      if (!ok) return;
      chatNummern(function (n) { return n > nach ? n + 1 : n; });
      gehe(nach + 1, 0);
    });
  }

  /* „kern/ aktualisieren“ (7c): Ist kern/ des Vortrags aelter als das der
     Werkstatt, steht ein Hinweis da. Der erste Klick fragt, der zweite
     schreibt - im Gehaeuse, mit Schnappschuss des alten Stands. */

  var kernStand = '';
  var kernDateien = [];
  var kernUhr = null;

  function kernLageSetzen(l) {
    kernStand = typeof l.kern === 'string' ? l.kern : '';
    kernDateien = Array.isArray(l.kernDateien) ? l.kernDateien : [];
    if (typeof l.bauteile === 'string') bauteileStand = l.bauteile;
  }

  /** Was der zweite Klick ersetzt, in Worten: die Dateien in kern/ und die
      eine Zeile der index.html (sicherheits-pruefer, 7c). */
  function kernWas() {
    var teile = kernDateien.filter(function (r) { return r !== 'index.html'; });
    var s = teile.join(', ');
    if (kernDateien.indexOf('index.html') >= 0) s += (s ? ' und ' : '') + 'die Ladezeile der index.html';
    return s || 'kern/';
  }

  function kernHinweisZeigen() {
    var box = E('kernhinweis');
    if (!box) return;
    box.innerHTML = '';
    box.hidden = !(kernStand === 'veraltet' && HOST.kernAktualisieren);
    if (box.hidden) return;
    box.appendChild(el('div', '', 'kern/ dieses Vortrags ist älter als die Werkstatt' +
      (bauteileStand === 'aktuell' ? '.' : ' - Bauteile gibt es darin noch nicht.')));
    var k = box.appendChild(knopf('kern/ aktualisieren', 'klein', function () {
      // Nie unter einer laufenden Frage: Die Antwort wird gegen den Stand
      // beim Senden geprueft - ein neues kern/ dazwischen liess sie scheitern
      // und kostete die Token (Nutzer, 29. November 2026)
      if (kiLaeuft) { melden('Erst, wenn die Antwort da ist — sonst passt sie nicht mehr zum Vortrag.', 'warn'); return; }
      if (!k.dataset.sicher) {
        k.dataset.sicher = '1';
        k.textContent = 'Ersetzen: ' + kernWas() + '? Der alte Stand kommt in den Verlauf';
        k.classList.add('sicher');
        kernUhr = setTimeout(kernHinweisZeigen, 4000);
        return;
      }
      clearTimeout(kernUhr);
      k.disabled = true;
      HOST.kernAktualisieren().then(function (d) {
        if (d.fehler) { melden(d.fehler, 'schlecht'); kernHinweisZeigen(); return; }
        kernLageSetzen(d);
        if (Array.isArray(d.verlauf)) letzterVerlauf = d.verlauf;
        melden('kern/ aktualisiert (' + (d.geschrieben || []).join(', ') +
          '). Zurück geht es über den Verlauf.', 'gut');
        kernHinweisZeigen();
        sendezeileSetzen();
        vorschauLaden();
      }).catch(function (e) { melden(String(e.message || e), 'schlecht'); kernHinweisZeigen(); });
    }));
    k.title = 'Ersetzt stil.css, vortrag.js, helfer.js und bauteile.js in kern/ durch die der Werkstatt ' +
      'und trägt bauteile.js in die index.html ein. folien.js bleibt, wie sie ist.';
    if (kiLaeuft) {
      k.disabled = true;
      k.title = 'Geht erst, wenn die laufende Anfrage fertig ist.';
    }
  }

  /** Eine Frage oder ein Bau laeuft: Senden und kern/ aktualisieren sind gesperrt. */
  function laeuftSetzen(an) {
    kiLaeuft = an;
    E('b-chat').disabled = an;
    kernHinweisZeigen();
  }

  var wegUhr = null;
  /** Zweimal klicken: Der erste Klick fragt, der zweite loescht. */
  function folieLoeschenFragen(knopf, i) {
    if (knopf.dataset.sicher) {
      clearTimeout(wegUhr);
      folieLoeschen(i);
      return;
    }
    knopf.dataset.sicher = '1';
    knopf.textContent = 'Löschen?';
    knopf.classList.add('sicher');
    wegUhr = setTimeout(function () {
      delete knopf.dataset.sicher;
      knopf.textContent = '✕';
      knopf.classList.remove('sicher');
    }, 3000);
  }

  function folieLoeschen(i) {
    var neu;
    try { neu = FQ.loeschen(quelltext, i); }
    catch (e) { melden(String(e.message || e), 'schlecht'); return; }
    anwenden(neu, 'hand', 'Folie ' + (i + 1) + ' gelöscht - der alte Stand liegt im Verlauf',
             folien.length - 1).then(function (ok) {
      if (!ok) return;
      chatNummern(function (n) { return n === i ? -1 : n > i ? n - 1 : n; });
      gehe(Math.min(i, folien.length - 1), 0);
    });
  }

  /** Foliennummern im Chatverlauf sind Positionen (CLAUDE.md, Was im Weg
      steht) - nach Einfuegen, Loeschen, Verschieben werden sie nachgezogen.
      Eine Runde zu einer geloeschten Folie bleibt stehen, ohne Folie. */
  function chatNummern(abbild) {
    var geaendert = false;
    kiBisher.forEach(function (r) {
      if (r.folieNr < 0) return;
      var n = abbild(r.folieNr);
      if (n !== r.folieNr) {
        geaendert = true;
        if (n < 0 && r.ergebnis.indexOf('Folie gelöscht') < 0) r.ergebnis += ' · Folie gelöscht';
        r.folieNr = n;
      }
    });
    if (geaendert) chatSpeichern();
  }

  /* ----------------------------------------------------------- Sprechzettel */

  /* Geschrieben wird unten, und daneben steht sofort, wie es gesetzt
     aussieht. Kein zweites Feld am Rand, kein Knopf dazwischen. */

  var zettelUhr = null;

  /* Seit 29. November 2026 steht der Sprechzettel unten auf der Buehne
     (#zettelfeld), nicht mehr als Reiter im Band: auf mit dem Knopf im
     Werkzeugkasten oder N, zu mit ✕, N oder Esc. */
  function zettelfeldSetzen(auf) {
    var feld = E('zettelfeld');
    if (!feld) return;
    feld.hidden = !auf;
    E('b-zettel').setAttribute('aria-pressed', String(!!auf));
    if (auf) {
      zettelSetzen();
      // Vom Anfang an lesen, nicht am Ende hineinspringen
      E('zetteleingabe').focus();
      E('zetteleingabe').setSelectionRange(0, 0);
      E('zetteleingabe').scrollTop = 0;
    } else if (document.activeElement === E('zetteleingabe')) {
      E('zetteleingabe').blur();
    }
  }

  var zettelFolie = -1;            // zu welcher Folie der Text im Feld gehoert

  function zettelSetzen() {
    var f = folien[jetzt];
    var feld = E('zetteleingabe');
    var notizen = f && f.felder.notizen;
    E('zettelkopf').textContent = 'Sprechzettel' + (f ? ' · Folie ' + (jetzt + 1) : '');
    E('zettelstand').textContent = notizen && !notizen.aenderbar ? 'nur lesen — wird im Code zusammengesetzt' : '';
    // Nicht beim Tippen - ausser die Folie hat gewechselt: dann gehoert der
    // Text nicht mehr hierher (sicherheits-pruefer, 0.7.0, N1)
    if (document.activeElement === feld && zettelFolie === jetzt) return;
    zettelFolie = jetzt;
    feld.readOnly = !!(notizen && !notizen.aenderbar);
    feld.value = notizen ? notizen.wert : '';
    zettelVorschau();
  }

  var ERLAUBT = {
    P: 1, BR: 1, B: 1, STRONG: 1, I: 1, EM: 1, U: 1, S: 1, CODE: 1, PRE: 1, KBD: 1,
    MARK: 1, SMALL: 1, SUB: 1, SUP: 1, SPAN: 1, DIV: 1, A: 1, UL: 1, OL: 1, LI: 1,
    BLOCKQUOTE: 1, H1: 1, H2: 1, H3: 1, H4: 1, H5: 1, H6: 1, HR: 1,
    TABLE: 1, THEAD: 1, TBODY: 1, TR: 1, TH: 1, TD: 1, IMG: 1
  };
  // Diese fliegen samt Inhalt raus; alles andere Unbekannte wird ausgepackt
  // /i: In SVG und MathML haben Elemente kleine tagNames
  var WEG_MIT_INHALT = /^(SCRIPT|STYLE|SVG|MATH|IFRAME|FRAME|FRAMESET|OBJECT|EMBED|TEMPLATE|NOSCRIPT|FORM|INPUT|BUTTON|SELECT|TEXTAREA|LINK|META|BASE|AUDIO|VIDEO|SOURCE|TRACK|CANVAS|PORTAL)$/i;

  /** HTML aus dem Sprechzettel, bevor es in die Werkstatt darf.

      H.markdown() laesst HTML-Bloecke unveraendert durch - fuer alte Zettel
      richtig, aber die Werkstatt setzt das Ergebnis in ihre eigene Seite.
      Eine Erlaubnisliste statt einer Sperrliste: nur die Auszeichnung, die
      ein Sprechzettel braucht. Keine Skripte, kein SVG (dort laesst sich
      href per <set> zu javascript: animieren), keine style-Attribute, keine
      Bilder von draussen - die Werkstatt fragt niemanden im Netz.
      (Befunde des sicherheits-pruefer.) */
  function entschaerfen(html) {
    var doc = new DOMParser().parseFromString('<div>' + html + '</div>', 'text/html');
    var wurzel = doc.body.firstChild;
    (function reinigen(knoten) {
      Array.prototype.slice.call(knoten.childNodes).forEach(function (k) {
        if (k.nodeType === 3) return;                          // Text
        if (k.nodeType !== 1) { k.remove(); return; }          // Kommentare u. a.
        if (WEG_MIT_INHALT.test(k.tagName)) { k.remove(); return; }
        reinigen(k);
        if (!ERLAUBT[k.tagName]) {                             // auspacken
          while (k.firstChild) k.parentNode.insertBefore(k.firstChild, k);
          k.remove();
          return;
        }
        Array.prototype.slice.call(k.attributes).forEach(function (a) {
          var n = a.name.toLowerCase();
          var w = String(a.value).replace(/[\s\u0000-\u001f]/g, '').toLowerCase();
          var bleibt =
            n === 'class' || n === 'title' ||
            (k.tagName === 'A' && n === 'href' && /^(https?:|#|\/|\.|[a-z0-9_-]+(\/|\.|$))/.test(w) &&
             !/^[a-z][a-z0-9+.-]*:/.test(w.replace(/^https?:/, '')) &&
             !/^[\/\\]{2}|^\/\\/.test(w)) ||
            (k.tagName === 'IMG' && n === 'alt') ||
            (k.tagName === 'IMG' && n === 'src' && /^data:image\/(png|gif|jpeg|webp);/.test(w)) ||
            (/^(TD|TH)$/.test(k.tagName) && /^(colspan|rowspan)$/.test(n));
          if (!bleibt) k.removeAttribute(a.name);
        });
        if (k.tagName === 'A' && k.hasAttribute('href')) {
          k.setAttribute('target', '_blank');
          k.setAttribute('rel', 'noopener noreferrer');
        }
        if (k.tagName === 'IMG' && !k.hasAttribute('src')) k.remove();
      });
    })(wurzel);
    return wurzel.innerHTML;
  }

  /* Nur die juengste Anfrage darf die Vorschau setzen. Sonst ueberschreibt
     eine alte, deren Frist spaeter ablaeuft, die richtige Anzeige - genau
     das passierte bei jedem Start: Die erste Anfrage geht an den noch
     ladenden iframe und verloren, die zweite wird beantwortet, und 1,5 s
     danach setzte die erste "Ungesetzt" mit dem Zettel der Startfolie. */
  var zettelNr = 0;

  function zettelVorschau() {
    var nr = ++zettelNr;
    var text = E('zetteleingabe').value;
    if (!text.trim()) {
      E('zettelvorschau').innerHTML = '<p class="leer">Kein Sprechzettel für diese Folie.</p>';
      return;
    }
    markdownSetzen(text).then(function (html) {
      if (nr !== zettelNr) return;          // laengst ueberholt
      if (html !== null) { E('zettelvorschau').innerHTML = entschaerfen(html); return; }
      // Ein aelterer Vortrag kennt den Befehl 'markdown' noch nicht. Dann
      // lieber roh zeigen als eine Fehlermeldung: Lesen kann man es so
      // auch, und wer seine Engine nachzieht, bekommt den Satz dazu.
      var kasten = E('zettelvorschau');
      kasten.textContent = text;
      var hinweis = document.createElement('p');
      hinweis.className = 'leer';
      hinweis.textContent = 'Ungesetzt — die Engine dieses Vortrags ist älter ' +
        'als der Befehl dafür. kern/ in den Vortrag kopieren hilft.';
      kasten.appendChild(hinweis);
    });
  }

  function zettelGeaendert() {
    // Der Text im Feld gehoert zu einer anderen Folie: nicht hineinschreiben
    if (zettelFolie !== jetzt) { zettelSetzen(); return; }
    zettelVorschau();
    var f = folien[jetzt];
    var notizen = f && f.felder.notizen;
    if (notizen && !notizen.aenderbar) return;
    // Nur, was sich geaendert hat - Schliessen schreibt sonst den unveraenderten Zettel neu
    if (notizen && notizen.wert === E('zetteleingabe').value && !('notizen' in offen)) return;
    offen.notizen = E('zetteleingabe').value;
    spaeterSpeichern();
  }

  /* ------------------------------------------------------------------ Chat */

  function chatAuswahl(d) {
    var k = E('chatauswahl');
    k.hidden = !d;
    if (d) E('chatauswahltext').textContent = '@' + d.element + ' · ' +
      (d.beschreibung || '').slice(0, 60);
  }

  /** Das Ergebnis einer Runde steht deutsch in chat.json (und wird so
      gelesen) - angezeigt wird sein erstes Wort in der Sprache der Oberflaeche. */
  function ergebnisText(e) {
    if (!e) return e;
    var m = /^(übernommen|verworfen|abgelehnt|offen)/.exec(e);
    return m ? T('w.js.ergebnis.' + m[1]) + e.slice(m[1].length) : e;
  }

  function chatSagen(wer, text) {
    var leer = E('chatverlauf').querySelector('.leer:not(.geladen)');
    if (leer) leer.remove();
    var n = document.createElement('div');
    n.className = 'nachricht' + (wer === 'ich' ? ' ich' : '');
    var w = document.createElement('div');
    w.className = 'wer';
    w.textContent = wer === 'ich' ? T('w.js.chat.du') : 'Slidewright';
    var t = document.createElement('div');
    t.className = 'text';
    t.textContent = text;
    n.appendChild(w);
    n.appendChild(t);
    E('chatverlauf').appendChild(n);
    E('chatverlauf').scrollTop = E('chatverlauf').scrollHeight;
    return n;
  }

  /* ----------------------------------------------------- KI-Schleife */

  /* Fahrplan Schritt 3, eng: eine Folie aendern.
       Wunsch -> Anfrage bauen (werkstatt/ki/ki.js) und vorher zeigen, was
       hinausgeht (Sendezeile, Regel 6) -> HOST.ki -> Antwort pruefen ->
       Probe im versteckten iframe -> Karte mit Diff -> Uebernehmen geht
       ueber anwenden(), also denselben Schreibweg mit Schnappschuss wie
       jede Aenderung von Hand (Regel 7). Das Modell schreibt nie selbst. */

  var kiStand = null;           // vom Gehaeuse: {paket, schluessel, modell, …}
  var anleitungMd = null;       // docs/vortrag-bauen.md, fuer das Prompt
  var kiLaeuft = false;
  // Was zu welcher Folie schon gefragt wurde - geht als <bisher> mit, damit
  // ein "kuerzer" einen Bezug hat. Liegt in werkstatt.json und wird beim
  // Oeffnen geladen (HOST.chatLesen), wenn das Gehaeuse das kann.
  var kiBisher = [];
  var CHAT_MAX = 200;

  function kannChatSpeichern() { return !!(HOST.chatLesen && HOST.chatSchreiben); }

  function jetztText() {
    var d = new Date();
    var z = function (n) { return (n < 10 ? '0' : '') + n; };
    return d.getFullYear() + '-' + z(d.getMonth() + 1) + '-' + z(d.getDate()) + ' ' +
           z(d.getHours()) + ':' + z(d.getMinutes());
  }

  var chatUhr = null;
  /** Den Verlauf ablegen - gebuendelt, damit ein Klick nicht drei Schreibvorgaenge macht. */
  function chatSpeichern() {
    if (!kannChatSpeichern()) return;
    clearTimeout(chatUhr);
    chatUhr = setTimeout(function () {
      HOST.chatSchreiben(kiBisher.slice(-CHAT_MAX).map(function (r) {
        var aus = { folie: r.folieNr + 1, wunsch: r.wunsch, antwort: r.antwort,
                    ergebnis: r.ergebnis, zeit: r.zeit, gelesen: r.gelesen || [] };
        if (r.art === 'blatt') {
          aus.art = 'blatt'; aus.folie = 0;
          if (r.pruefung) aus.pruefung = r.pruefung;
          if (r.pruefGelesen && r.pruefGelesen.length) aus.pruefGelesen = r.pruefGelesen;
        }
        // Aufgehoben wird nur, was sich noch neu pruefen laesst: abgelehnt
        // oder offen - ein uebernommener Vorschlag steht in folien.js
        if (r.roh && !/^(übernommen|verworfen)/.test(r.ergebnis || '')) aus.roh = r.roh;
        return aus;
      })).catch(function (e) { melden('Chatverlauf nicht gespeichert: ' + e, 'schlecht'); });
    }, 400);
  }

  /** Den gespeicherten Verlauf laden und zeigen. Alte Runden sind Text,
      keine Karten: Ein Vorschlag von gestern laesst sich nicht mehr
      uebernehmen - er passt womoeglich nicht mehr zur Datei. */
  function chatLaden() {
    if (!kannChatSpeichern()) return;
    HOST.chatLesen().then(function (liste) {
      if (!liste || !liste.length) return;
      var geladen = liste.map(function (r) {
        // .slidewright/ reist mit einem weitergegebenen Projekt mit - hart
        // in Form bringen (sicherheits-pruefer, 6c: eine Zahl als ergebnis
        // liess chatNummern nach dem Schreiben werfen)
        var text = function (x) { return typeof x === 'string' ? x : ''; };
        return { folieNr: Number.isInteger(r.folie) && r.folie >= 1 ? r.folie - 1 : -1,
                 wunsch: text(r.wunsch), antwort: text(r.antwort), ergebnis: text(r.ergebnis),
                 zeit: text(r.zeit), gelesen: Array.isArray(r.gelesen) ? r.gelesen : [],
                 roh: rohLesen(r.roh) ? r.roh : null, art: r.art === 'blatt' ? 'blatt' : undefined,
                 pruefung: text(r.pruefung), pruefGelesen: Array.isArray(r.pruefGelesen) ? r.pruefGelesen : [] };
      });
      kiBisher = geladen.concat(kiBisher);
      // Fruehere Eingaben fuer ↑ - die eigenen, aelteste zuerst
      // chat.json reist mit einem weitergegebenen Projekt - ein Wunsch daraus
      // ist im Feld als „aus dem gespeicherten Verlauf“ gekennzeichnet
      // (sicherheits-pruefer, 0.7.0, N5)
      var alt = geladen.map(function (r) { return r.wunsch; }).filter(Boolean)
        .filter(function (w, i, a) { return i === 0 || a[i - 1] !== w; }).slice(-CHAT_MAX);
      eingabenGeladen += alt.length;
      eingaben = alt.concat(eingaben);
      var trenner = document.createElement('p');
      trenner.className = 'leer geladen';
      trenner.textContent = 'Frühere Runden — zum Nachlesen. Eine abgelehnte Antwort lässt sich ' +
        'mit „Neu prüfen“ noch einmal gegen den Stand von jetzt prüfen.';
      var verlauf = E('chatverlauf');
      var leer = verlauf.querySelector('.leer:not(.geladen)');
      if (leer) leer.remove();
      verlauf.insertBefore(trenner, verlauf.firstChild);
      var vor = trenner.nextSibling;
      geladen.forEach(function (r) {
        var ich = chatSagen('ich', (r.art === 'blatt' ? T('w.ab.vor_blatt') : r.folieNr >= 0 ? T('w.ab.vor_folie', { n: r.folieNr + 1 }) : '') +
                            (r.wunsch || ''));
        var es = chatSagen('es', r.antwort || '(keine Antwort)');
        if (r.gelesen && r.gelesen.length) es.insertBefore(leselisteKarte(r.gelesen), es.querySelector('.text'));
        if (r.pruefung || (r.pruefGelesen && r.pruefGelesen.length)) {
          var pr = es.appendChild(el('div', 'pruefung'));
          pr.appendChild(el('div', 'befund', r.pruefung || T('w.ab.geprueft')));
          if (r.pruefGelesen && r.pruefGelesen.length) pr.appendChild(leselisteKarte(r.pruefGelesen));
        }
        ich.classList.add('alt');
        es.classList.add('alt');
        es.querySelector('.wer').textContent = 'Slidewright · ' +
          [ergebnisText(r.ergebnis), r.zeit].filter(Boolean).join(' · ');
        // Eine abgelehnte Antwort laesst sich auch nach einem Neustart neu pruefen
        // Beim Blatt auch „Korrigieren lassen“ - dort fehlt sonst jeder Weg zurueck zur Antwort
        if (r.roh && /^abgelehnt/.test(r.ergebnis)) nachpruefKnoepfe(es, r, null, r.art === 'blatt');
        verlauf.insertBefore(ich, vor);
        verlauf.insertBefore(es, vor);
      });
      verlauf.scrollTop = verlauf.scrollHeight;
      sendezeileSetzen();
    }).catch(function (e) { melden('Chatverlauf nicht lesbar: ' + e, 'schlecht'); });
  }

  function kannKi() {
    return !!(HOST.ki && HOST.kiStand && HOST.probe && typeof KI !== 'undefined');
  }

  /** Was window.H und window.BILD in der Vorschau wirklich koennen - aus
      der laufenden Seite, nicht aus einer Liste, die veralten kann. Die
      Vorschau hat eine andere Herkunft; die Namen kommen als Antwort auf
      {sw:'namen?'}. Eine aeltere Engine antwortet nicht - dann bleibt die
      Liste leer, und antwortPruefen() prueft die Helfer nicht. */
  var vorschauNamenStand = { H: [], BILD: [] };
  function vorschauNamen(name) {
    return (vorschauNamenStand[name] || []).slice();
  }

  /* Die Bauteile (Fahrplan 7): Was das Modell ueber sie erfaehrt, kommt aus
     der bauteile.js der Werkstatt selbst - nie aus der Vorschau, deren
     Nachrichten eine Folie faelschen koennte. Ob der Vortrag dieselbe laedt,
     sagt das Gehaeuse (lage().bauteile: aktuell, fehlt, abweichend). */
  var bauteileStand = '';
  function bauteileFuerKi() {
    if (bauteileStand !== 'aktuell' || !window.BAUTEIL || typeof BAUTEIL.beschreibungen !== 'function') return [];
    try { return BAUTEIL.beschreibungen(); } catch (e) { return []; }
  }

  // Die eigen.css des Vortrags (28.11.: das Modell darf neue Klassen
  // anhaengen): {text, summe, klassen} - oder null, wo das Gehaeuse es nicht kann
  var cssStand = null;
  function cssLaden() {
    if (!HOST.css) { cssStand = null; return Promise.resolve(null); }
    return HOST.css().then(function (d) { cssStand = d; return d; },
                           function () { cssStand = null; return null; });
  }

  // Die Gestaltungsvorlage des Vortrags (thema.css): {text, summe} - text leer ohne
  var themaStand = null;
  function themaLaden() {
    if (!HOST.thema) { themaStand = null; return Promise.resolve(null); }
    return HOST.thema().then(function (d) { themaStand = d; return d; },
                             function () { themaStand = null; return null; });
  }

  function kiAnfrage(wunsch) {
    return KI.anfrageBauen({
      thema: themaStand ? themaStand.text : '',
      eigenCss: cssStand ? cssStand.text : undefined,
      quelltext: quelltext,
      folieNr: jetzt,
      wunsch: wunsch,
      auswahl: gewaehlt && gewaehlt.folie - 1 === jetzt ? gewaehlt : null,
      anleitung: anleitungMd,
      helfer: vorschauNamen('H'),
      bilder: vorschauNamen('BILD'),
      bauteile: bauteileFuerKi(),
      vorbilder: folienVorbilder,
      bisher: kiBisher,
      // Der Name des Projekts, nicht seine Kennung - die ist zufaellig
      // und sagt dem Modell nichts
      vortrag: projektName || (kannProjekte() ? '' : (HOST.vortragName ? HOST.vortragName() : '')),
      ablage: ablagePfad,
      // Beim Praesentieren nur auf Grundlage der Praesentation selbst
      // (Nutzer, 29. November 2026): kein Lesen im Projekt, keine Quellen
      lesen: lesenAn() && !praesentieren,
      probieren: kannProbieren(),
      quellen: praesentieren ? [] : quellen
    });
  }

  /** Das Modell darf seine Folie zeichnen lassen (ausprobieren) - wo das
      Gehaeuse Runden kann, denn dort laeuft der Probelauf. */
  function kannProbieren() { return !!(HOST.kiRunde && HOST.kiRundeStand); }

  /* Fahrplan 5b: Das Modell darf im offenen Projekt nachschlagen. Das
     Vertrauen in den Ordner ist die Zustimmung (Regel 6); die Sendezeile
     nennt vorher den Rahmen, die Karte zeigt jedes Lesen, sobald es
     passiert. Nur, wo das Gehaeuse Runden kann (HOST.kiRunde) und ein
     Projekt offen ist. */
  // Obergrenzen fuers Lesen (Regel 6): von Haus aus keine, einstellbar.
  // Die Oberflaeche zeigt sie nur an - es gilt, was das Gehaeuse sagt.
  var lesenGrenzen = { lesen_anfrage: null, lesen_bau: null, min: 1000, max: 10000000 };

  function grenzenLaden() {
    if (!HOST.einstellungen) return Promise.resolve();
    return HOST.einstellungen().then(function (g) {
      lesenGrenzen = g;
      E('b-einstellungen').hidden = false;
      sendezeileSetzen();
    }).catch(function () { /* dann eben ohne Anzeige */ });
  }

  function einstellfeld(auf) {
    E('einstellfeld').hidden = !auf;
    if (!auf) return;
    [['anfrage', 'lesen_anfrage', 150000], ['bau', 'lesen_bau', 600000]].forEach(function (z) {
      var w = lesenGrenzen[z[1]];
      E('grenze-' + z[0] + '-an').checked = w !== null && w !== undefined;
      E('grenze-' + z[0]).value = w || z[2];
      E('grenze-' + z[0]).disabled = !E('grenze-' + z[0] + '-an').checked;
    });
    var mitProbe = typeof lesenGrenzen.ausprobieren === 'number';
    E('ausprobierzeile').hidden = E('ausprobierhinweis').hidden = !mitProbe;
    if (mitProbe) E('ausprobieren').value = lesenGrenzen.ausprobieren;
    var mitProtokoll = typeof lesenGrenzen.protokoll === 'boolean';
    E('protokollzeile').hidden = E('protokollhinweis').hidden = !mitProtokoll;
    if (mitProtokoll) {
      E('protokoll-an').checked = lesenGrenzen.protokoll;
      E('protokollort').textContent = lesenGrenzen.protokoll_ordner ? ' Ort: ' + lesenGrenzen.protokoll_ordner : '';
    }
    var mitSprache = typeof lesenGrenzen.sprache === 'string';
    E('sprachzeile').hidden = !mitSprache;
    if (mitSprache) E('sprache').value = lesenGrenzen.sprache;
    var mitUpdate = typeof lesenGrenzen.update === 'boolean';
    E('updatezeile').hidden = E('updatehinweis').hidden = !mitUpdate;
    if (mitUpdate) E('update-an').checked = lesenGrenzen.update;
    var en = lesenGrenzen.endung;
    E('endungzeile').hidden = E('endunghinweis').hidden = !en;
    if (en) {
      E('endung-an').checked = en.stand === 'an';
      E('endung-an').disabled = en.stand === 'fremd';
      E('endunghinweis').textContent =
        en.stand === 'fremd' ? 'Die Endung gehört einem anderen Programm — Slidewright lässt sie, wie sie ist.'
        : en.stand === 'anderes' ? 'Angemeldet für eine andere Slidewright-Kopie (' + (en.wurzel || '?') +
          '). Einschalten nimmt sie dorthin, wo diese Werkstatt liegt.'
        : 'Nur für deinen Benutzer, ohne Adminrechte. Der Doppelklick öffnet den Vortrag in seinem Projekt; ' +
          'einem Ordner, dem du noch nicht vertraust, wird erst nach deiner Frage vertraut.';
    }
    E('grenze-anfrage-an').focus();
  }

  function einstellungenSpeichern() {
    var neu = {};
    var fehler = '';
    [['anfrage', 'lesen_anfrage'], ['bau', 'lesen_bau']].forEach(function (z) {
      if (!E('grenze-' + z[0] + '-an').checked) { neu[z[1]] = null; return; }
      var w = parseInt(E('grenze-' + z[0]).value, 10);
      if (!(w >= lesenGrenzen.min && w <= lesenGrenzen.max)) {
        fehler = 'Eine Grenze liegt zwischen ' + zahl(lesenGrenzen.min) + ' und ' + zahl(lesenGrenzen.max) + ' Zeichen.';
      }
      neu[z[1]] = w;
    });
    if (fehler) { melden(fehler, 'schlecht'); return; }
    if (typeof lesenGrenzen.protokoll === 'boolean') neu.protokoll = E('protokoll-an').checked;
    if (typeof lesenGrenzen.update === 'boolean') neu.update = E('update-an').checked;
    var spracheVorher = lesenGrenzen.sprache_jetzt;
    if (typeof lesenGrenzen.sprache === 'string' && E('sprache').value !== lesenGrenzen.sprache) {
      neu.sprache = E('sprache').value;
    }
    var en = lesenGrenzen.endung;
    if (en && en.stand !== 'fremd' && E('endung-an').checked !== (en.stand === 'an')) neu.endung = E('endung-an').checked;
    if (typeof lesenGrenzen.ausprobieren === 'number') {
      var n = parseInt(E('ausprobieren').value, 10);
      if (!(n >= lesenGrenzen.ausprobieren_min && n <= lesenGrenzen.ausprobieren_max)) {
        melden('Ausprobieren: eine ganze Zahl von ' + lesenGrenzen.ausprobieren_min + ' bis ' +
               lesenGrenzen.ausprobieren_max + '.', 'schlecht');
        return;
      }
      neu.ausprobieren = n;
    }
    HOST.einstellungenSetzen(neu).then(function (g) {
      lesenGrenzen = g;
      einstellfeld(false);
      sendezeileSetzen();
      if (g.sprache_jetzt && g.sprache_jetzt !== spracheVorher && g.sprache_jetzt !== window.SPRACHE) {
        spracheWechseln(g.sprache_jetzt);
        return;
      }
      melden('Gespeichert.', 'gut');
    }).catch(function (e) { melden('Nicht gespeichert: ' + e, 'schlecht'); });
  }

  /** Die Oberflaeche in der neuen Sprache neu laden - die Huelle (sie
      bekommt die Adressen der Reiter vom Dienst, schon mit der neuen
      Sprache) oder diese Seite allein. Mit Ungespeichertem nicht: dann gilt
      sie ab dem naechsten Start. */
  function spracheWechseln(sprache) {
    var ziel = window;
    try { if (EINGEBETTET && window.top !== window && window.top.location.origin === location.origin) ziel = window.top; }
    catch (e) { ziel = window; }
    if (E('speicherstand').classList.contains('offen') || kiLaeuft) { melden(T('w.js.sprache.spaeter'), 'gut'); return; }
    melden(T('w.js.sprache.gewechselt'), 'gut');
    var u = new URL(ziel.location.href);
    u.searchParams.set('sprache', sprache);
    setTimeout(function () { ziel.location.replace(u.toString()); }, 400);
  }

  /* Claude Desktop (desktop.py, Scheibe 1): liest ueber eine Erweiterung in
     freigegebenen Projekten. Regel 6: jedes Lesen sofort sichtbar - als
     Meldung, solange eine Freigabe besteht, und als Liste im Blatt
     Einstellungen, mit Anhalten. Die Freigabe braucht einen zweiten Klick. */
  var desktop = { ab: 0, stand: null, liste: [], erstesMal: true, frage: 0, takt: null };
  var DESKTOP_ART = {};
  ['lesen', 'liste', 'suchen', 'abgelehnt', 'projekte', 'vortraege', 'stopp', 'weiter'].forEach(function (k) {
    DESKTOP_ART[k] = T('w.js.desktop.art.' + k);
  });

  function desktopZeile(e) {
    var was = DESKTOP_ART[e.art] || e.art;
    var wo = [e.projekt, e.pfad].filter(Boolean).join(' / ');
    return was + (wo ? ' — ' + wo : '') + (e.zeichen ? ' · ' + zahl(e.zeichen) + ' Zeichen' : '') +
           (e.grund ? ' (' + e.grund + ')' : '');
  }

  function desktopAnzeigen() {
    var s = desktop.stand;
    if (!s) return;
    E('desktopteil').hidden = false;
    var fb = E('b-desktop-freigabe');
    if (!desktop.frage) fb.textContent = s.freigegeben ? T('w.js.desktop.entziehen') : T('w.js.desktop.freigeben');
    fb.disabled = !projektName && !s.freigegeben;
    // Wie „Verwenden“ bei den Wegen: der naechste Schritt ist der gefuellte Knopf
    fb.className = s.freigegeben ? '' : 'speichern';
    var halt = E('b-desktop-halt');
    halt.textContent = s.halt ? T('w.js.desktop.erlauben') : T('w.js.desktop.anhalten');
    halt.setAttribute('aria-pressed', s.halt ? 'true' : 'false');
    halt.hidden = !s.halt && !s.projekte.length;
    E('b-desktop-einrichten').textContent = s.abgelegt ? T('w.js.desktop.neuablegen') : T('w.js.desktop.ablegen');
    var liest = s.bereit && s.projekte.length && !s.halt;
    E('desktoppunkt').className = 'vb-punkt' + (liest ? ' ok' : s.halt ? ' halt' : '');
    E('desktopkarte').className = liest ? 'aktiv' : (!s.bereit ? 'aus' : '');
    E('desktopmarke').hidden = !(s.projekte.length && s.bereit);
    E('desktopmarke').textContent = s.halt ? T('w.js.desktop.marke.halt') : T('w.js.desktop.marke.liest');
    if (!desktop.frage) {
      E('desktophinweis').textContent = !s.bereit
        ? T('w.js.desktop.ohnefenster')
        : s.projekte.length ? T('w.js.desktop.freigegeben', { projekte: s.projekte.join(', ') }) +
          (s.halt ? T('w.js.desktop.gerade.halt') : T('w.js.desktop.nurlesen'))
        : T('w.js.desktop.keins');
    }
    var ol = E('desktopliste');
    ol.textContent = '';
    desktop.liste.slice(-20).reverse().forEach(function (e) {
      var li = document.createElement('li');
      li.textContent = desktopZeile(e);
      if (e.art === 'abgelehnt' || e.art === 'stopp') li.className = 'abgelehnt';
      ol.appendChild(li);
    });
  }

  function desktopNachfragen() {
    if (!HOST.desktopStand) return Promise.resolve();
    return HOST.desktopStand(desktop.ab).then(function (s) {
      var neu = s.eintraege || [];
      desktop.stand = s;
      desktop.ab = s.ab;
      desktop.liste = desktop.liste.concat(neu).slice(-100);
      // Beim ersten Mal nur merken - Altes ist keine Neuigkeit
      var gelesen = neu.filter(function (e) { return e.art !== 'stopp' && e.art !== 'weiter'; });
      if (!desktop.erstesMal && gelesen.length) {
        var t = gelesen.slice(0, 3).map(desktopZeile).join('; ');
        melden('Claude Desktop: ' + t + (gelesen.length > 3 ? ' (+' + (gelesen.length - 3) + ')' : ''),
               'gut');      // nicht 'warn': das ginge mit Pfaden ins Protokoll
      }
      desktop.erstesMal = false;
      if (!E('verbindungsfeld').hidden) desktopAnzeigen();
      // Nachfragen nur, solange es etwas zu sehen gibt
      var noetig = (s.projekte && s.projekte.length) || !E('verbindungsfeld').hidden;
      clearTimeout(desktop.takt);
      if (noetig) desktop.takt = setTimeout(desktopNachfragen, 3000);
    }).catch(function () { /* der Dienst meldet sich selbst, wenn er weg ist */ });
  }

  function desktopTun(tun) {
    return HOST.desktopTun(tun).then(function (a) {
      if (a && a.ok === false) melden(a.fehler || 'Ging nicht.', 'schlecht');
      else if (tun === 'einrichten') {
        melden('Die Erweiterung liegt im Benutzerordner von Slidewright und ist im Explorer markiert. ' +
               'In Claude Desktop unter Einstellungen → Erweiterungen hineinziehen.', 'gut');
      }
      return desktopNachfragen();
    }).catch(function (e) { melden(String(e.message || e), 'schlecht'); });
  }

  // Die Beschriftungen der Sendezeile kommen deutsch aus werkstatt/ki/ - beim
  // Anzeigen Wort fuer Wort uebersetzt (laengste zuerst: „Vorige Folie“ vor „Folie“)
  var TEILE = {"Anleitung Arbeitsblatt": "anleitung_blatt", "Anleitung Prüfung": "anleitung_pruefung", "Anleitung": "anleitung", "Bauteile": "bauteile", "Gliederung": "gliederung", "Titel": "titel", "Dateikopf": "dateikopf", "gekürzt": "gekuerzt", "Nachbarfolien": "nachbarfolien", "Genannte Folien": "genannte", "Vorige Folie": "vorige", "Vorbilder": "vorbilder", "Gestaltungsvorlage": "gestaltung", "Musterfolien": "musterfolien", "Auswahl": "auswahl", "Bisher": "bisher", "Quellen": "quellen", "Wunsch": "wunsch", "Auftrag": "auftrag", "Rahmen": "rahmen", "Folientexte": "folientexte", "Gespeichertes Blatt": "gespeichert", "Angezeigter Vorschlag": "angezeigt", "Prüfhinweise": "pruefhinweise", "Vortrag": "vortrag", "Folien": "folien", "Folie": "folie", "Blatt": "blatt"};
  var teilMuster = null;
  function teilName(was) {
    if (window.SPRACHE === 'de' || !window.SPRACHE) return was;
    if (!teilMuster) {
      teilMuster = new RegExp('(^|[\\s(])(' + Object.keys(TEILE).sort(function (a, b) { return b.length - a.length; })
        .join('|') + ')(?=$|[\\s)])', 'g');
    }
    return String(was).replace(teilMuster, function (alles, vor, wort) { return vor + T('w.teil.' + TEILE[wort]); });
  }

  function grenzeText(w) {
    return w ? T('w.ab.grenze', { n: zahl(w) }) : T('w.ab.ohne_grenze');
  }

  function lesenAn() {
    return !!(HOST.kiRunde && HOST.kiRundeStand && kannProjekte() && projektName);
  }

  var ART_TEXT = { liste: 'Ordner angesehen', lesen: 'gelesen', suchen: 'gesucht', abgelehnt: 'nicht gelesen',
                   ausprobiert: 'auf der Bühne angesehen' };

  /** Eine Zeile der Leseliste: Art, Pfad (und Grund), Zeichen. */
  function leseZeile(e) {
    var li = document.createElement('li');
    li.className = 'lese-' + e.art;
    var art = document.createElement('span');
    art.className = 'leseart';
    art.textContent = (e.art === 'abgelehnt' ? '⊘ ' : '▸ ') + (ART_TEXT[e.art] || e.art);
    var pfad = document.createElement('span');
    pfad.className = 'lesepfad';
    // Steuer- und Bidi-Zeichen sichtbar machen: Ein Pfad soll so aussehen, wie er ist
    var sichtbar = function (t) {
      return String(t).replace(/[\u0000-\u001f\u007f-\u009f\u00ad\u061c\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]/g,
        function (c) { return '\u2039U+' + c.charCodeAt(0).toString(16).toUpperCase() + '\u203a'; });
    };
    pfad.textContent = (e.art === 'suchen' && e.text ? '„' + sichtbar(e.text) + '“ in ' : '') + sichtbar(e.pfad || '.') +
      (e.grund ? ' — ' + sichtbar(e.grund) : '') + (e.art === 'liste' && e.anzahl ? ' · ' + e.anzahl + ' Einträge' : '') +
      (e.art === 'suchen' && e.dateien && e.dateien.length
        ? ' · Treffer aus ' + e.dateien.map(sichtbar).join(', ') : '');
    pfad.title = pfad.textContent;
    var z = document.createElement('span');
    z.className = 'lesezahl';
    z.textContent = e.zeichen ? zahl(e.zeichen) : '';
    li.appendChild(art);
    li.appendChild(pfad);
    li.appendChild(z);
    return li;
  }

  function leseSumme(liste) {
    var n = { lesen: 0, suchen: 0, liste: 0, abgelehnt: 0 }, zeichen = 0;
    liste.forEach(function (e) { n[e.art] = (n[e.art] || 0) + 1; zeichen += e.zeichen || 0; });
    var teile = [];
    if (n.lesen) teile.push(n.lesen + (n.lesen === 1 ? ' Datei' : ' Dateien') + ' gelesen');
    if (n.suchen) teile.push(n.suchen + (n.suchen === 1 ? ' Suche' : ' Suchen'));
    if (n.liste) teile.push(n.liste + (n.liste === 1 ? ' Ordner' : ' Ordner') + ' angesehen');
    // Ausprobieren: das Modell hat seinen Entwurf gezeichnet und das Bild
    // angesehen, bevor es antwortete (Nutzer, 28.11.: „was bedeutet 2× ausprobiert“)
    if (n.ausprobiert) teile.push('Entwurf ' + n.ausprobiert + '× auf der Bühne angesehen');
    var text = teile.join(', ') || 'nichts gelesen';
    if (zeichen || n.lesen || n.suchen || n.liste) text += ' · ' + zahl(zeichen) + ' Zeichen gelesen';
    else if (n.ausprobiert) text += ' · nichts aus dem Projekt gelesen';
    if (n.abgelehnt) text += ' · ' + n.abgelehnt + ' nicht gelesen';
    return text;
  }

  /** Die zugeklappte Leseliste auf einer Karte - auch fuer gespeicherte Runden. */
  function leselisteKarte(liste) {
    var d = document.createElement('details');
    d.className = 'leseliste';
    var s = document.createElement('summary');
    s.textContent = leseSumme(liste);
    d.appendChild(s);
    var ul = document.createElement('ul');
    liste.forEach(function (e) { ul.appendChild(leseZeile(e)); });
    d.appendChild(ul);
    return d;
  }

  /** Fragt das Modell. Mit Runden: im Hintergrund, jedes Lesen sofort in
      die wartende Nachricht, mit Stopp. Sonst der alte, blockierende Weg. */
  function modellFragen(anfrage, warte, zusatz) {
    var daten = { system: anfrage.system, nachricht: anfrage.nachricht, schema: anfrage.schema };
    if (!HOST.kiRunde || !HOST.kiRundeStand) return HOST.ki(daten);
    daten.lesen = anfrage.lesen;
    // Ein Arbeitsblatt probiert das Modell als ganzes Blatt aus (werkstatt.blattprobierer)
    if (anfrage.probeBlatt) daten.probe_blatt = true;
    // Ausprobieren: der Rahmen geht an den Dienst, der damit zeichnet
    if (anfrage.probeRahmen) {
      daten.probe_rahmen = anfrage.probeRahmen;
      daten.probe_folie = anfrage.probeFolie;
      if (anfrage.probeOriginale) daten.probe_originale = anfrage.probeOriginale;
    }
    if (zusatz && zusatz.bau) daten.bau = zusatz.bau;     // fuer die Lesegrenze je Vortrag
    var ul = document.createElement('ul');
    ul.className = 'leseliste-live';
    var summe = document.createElement('div');
    summe.className = 'lesesumme';
    var stopp = document.createElement('button');
    stopp.className = 'stopp klein';
    stopp.textContent = 'Stopp';
    stopp.title = 'Die Runde anhalten - danach wird nichts mehr gelesen';
    var gesehen = [];
    // Eine Zeile mit dem jeweils letzten Lesen (Pfad, Zeichen) und der Summe,
    // die ganze Liste aufklappbar - jedes Lesen erscheint sofort (Regel 6),
    // ohne dass ein Bau den Chat mit Listen fuellt
    var lesebox = document.createElement('details');
    lesebox.className = 'lesebox';
    var lesekopf = document.createElement('summary');
    var letzte = document.createElement('span');
    letzte.className = 'leseletzte';
    letzte.textContent = anfrage.lesen ? 'noch nichts gelesen' : 'liest nichts';
    var abgelehnt = document.createElement('span');
    abgelehnt.className = 'leseabgelehnt';
    lesekopf.appendChild(letzte);
    lesekopf.appendChild(abgelehnt);
    if (anfrage.lesen) lesekopf.appendChild(summe);
    lesebox.appendChild(lesekopf);
    lesebox.appendChild(ul);
    warte.appendChild(lesebox);
    warte.appendChild(stopp);
    return HOST.kiRunde(daten).then(function (s) {
      if (!s.runde) return s;                         // gleich abgelehnt: {ok:false, fehler}
      stopp.addEventListener('click', function () {
        stopp.disabled = true;
        stopp.textContent = 'Wird angehalten …';
        HOST.kiStopp(s.runde).catch(function () { /* dann eben nicht */ });
      });
      // Ein Aussetzer beim Nachfragen (Fenster kurz eingefroren, Dienst
      // beschaeftigt) gibt die Runde nicht verloren: Sie laeuft im Dienst
      // weiter und hielte sonst einen der drei Plaetze besetzt
      var aussetzer = 0;
      return (function nachfragen() {
        return HOST.kiRundeStand(s.runde, gesehen.length).catch(function (e) {
          aussetzer++;
          if (aussetzer > 5) {
            HOST.kiStopp(s.runde).catch(function () { /* dann eben nicht */ });
            return { fertig: true, ereignisse: [], ergebnis: { ok: false, art: 'verbindung',
              fehler: 'Die Verbindung zur Werkstatt riss ab (' + String(e && e.message || e).slice(0, 80) + ').' } };
          }
          return new Promise(function (ok) { setTimeout(ok, 1000 * aussetzer); }).then(function () {
            return { ereignisse: [], fertig: false, aussetzer: true };
          });
        }).then(function (st) {
          if (!st.aussetzer) aussetzer = 0;
          (st.ereignisse || []).forEach(function (e) {
            gesehen.push(e);
            var zeile = leseZeile(e);
            ul.appendChild(zeile);
            letzte.textContent = zeile.textContent;
          });
          var nein = gesehen.filter(function (e) { return e.art === 'abgelehnt'; }).length;
          abgelehnt.textContent = nein ? '⊘ ' + nein + ' nicht gelesen' : '';
          summe.textContent = 'bisher ' + zahl(gesehen.reduce(function (a, e) { return a + (e.zeichen || 0); }, 0)) +
            (lesenGrenzen.lesen_anfrage ? ' / ' + zahl(lesenGrenzen.lesen_anfrage) : '') + ' Zeichen';
          if (st.fertig) {
            var r = st.ergebnis || { ok: false, fehler: 'Keine Antwort.' };
            // Was die Runde gemeldet hat, ist die vollstaendige Liste - der
            // API-Weg nennt in gelesen nur das Lesen, nicht das Ausprobieren
            if (!r.gelesen || gesehen.length > r.gelesen.length) r.gelesen = gesehen;
            return r;
          }
          return nachfragen();
        });
      })();
    });
  }

  /* Was ein Fehler des Modellwegs bedeutet (Nutzer, 28. November 2026:
     Re-Login, Wochen- und Tageslimit, Verbindungsabbrueche). Die Art kommt
     aus dem Gehaeuse (KiFehler.art). Dauerhaft: Ein Bau haelt an, die
     uebrigen Folien bleiben offen - vorher scheiterte jede uebrige Folie
     zweimal am selben Grund, und die Karte sagte „Fertig gebaut“.
     Voruebergehend: gleich noch einmal, ohne den Grund dem Modell als
     <bisher> unterzuschieben - es hat nichts falsch gemacht. */
  var ART_DAUERHAFT = { anmeldung: 1, schluessel: 1, guthaben: 1, limit: 1 };
  var ART_GLEICH = { verbindung: 1, ueberlastet: 1, drossel: 1 };
  var GLEICH_PAUSEN = [5000, 15000, 30000];

  /** Nach einem Fehler: den Stand neu holen und das Blatt oeffnen, mit dem
      man ihn behebt (Anmelden, Schluessel). */
  function kiFehlerFolgen(r) {
    if (!r || !r.art || !ART_DAUERHAFT[r.art]) return;
    kiLaden();
    if (r.art === 'anmeldung' && (wegGewaehlt() === 'codex' || wegGewaehlt() === 'agy')) verbindungsfeld(true);
    else if (r.art === 'anmeldung' && kannAbo()) abofeld(true);
    else if (r.art === 'schluessel' || r.art === 'guthaben') schluesselfeld(true);
  }

  /** Warum gerade nicht gesendet werden kann - oder null. */
  function kiHindernis() {
    if (!kannKi()) return 'Dieses Gehäuse kann kein Modell rufen.';
    if (!kiStand) return 'Prüfe, ob ein Modell erreichbar ist …';
    if (!kiStand.paket) return kiStand.hinweis || 'Das Paket anthropic fehlt.';
    if (!kiStand.schluessel) {
      if (kiStand.weg === 'abo') return kiStand.hinweis || T('w.js.ki.abo.nicht');
      if (kiStand.weg === 'codex') return kiStand.hinweis || T('w.js.ki.codex.nicht');
      if (kiStand.weg === 'agy') return kiStand.hinweis || T('w.js.ki.agy.nicht');
      return (kiStand.wege || []).length > 1 ? T('w.js.ki.schluessel.fehlt.wege') : T('w.js.ki.schluessel.fehlt');
    }
    if (!folien.length) return T('w.js.ki.ungelesen');
    // Bevor lage() da ist, kennt die Werkstatt weder Projekt noch Ablage -
    // eine Runde ginge still ohne Lesen und ohne ausprobieren hinaus
    // (Messlauf Arbeitsblatt, 29. November 2026)
    if (lageErwartet && !lageGeladen) return 'Der Vortrag wird noch geladen …';
    return zaehlungHindernis();
  }

  var sendeUhr = null;
  function sendezeileSetzen() {
    clearTimeout(sendeUhr);
    sendeUhr = setTimeout(function () {
      var z = E('sendezeile');
      var hindernis = kiHindernis();
      z.classList.toggle('gesperrt', !!hindernis);
      if (hindernis) { z.textContent = hindernis; return; }
      try {
        // Ein leerer Vortrag wird ganz gebaut - die Zeile nennt dann, was
        // die Gliederung schickt, nicht eine Aenderung der Titelfolie
        sendezeileAus(blattOffen() && kannBlatt() ? blattAnfrage(E('chateingabe').value.trim()) :
          vortragIstLeer() && kannBauen() && !praesentieren
          ? BAU.gliederungAnfrage({ wunsch: E('chateingabe').value.trim(), vortrag: projektName,
                                    projekt: projektName, dauer: 20, lesen: lesenAn(), quellen: quellen })
          : kiAnfrage(E('chateingabe').value.trim()), false);
      } catch (e) {
        z.textContent = String(e.message || e);
      }
    }, 150);
  }

  /** Schreibt eine gebaute Anfrage in die Sendezeile. Beim Senden wird
      genau die Anfrage eingetragen, die hinausgeht - nicht eine, die vor
      150 ms fuer die Anzeige gebaut wurde. */
  function sendezeileAus(a, gesendet) {
    clearTimeout(sendeUhr);
    var z = E('sendezeile');
    z.classList.remove('gesperrt');
    // Ueber das Abo nennt die Zeile den Weg mit: Dort gelten andere
    // Bedingungen als beim API-Schluessel (host/lokal/ki_abo.py)
    z.textContent = (gesendet ? T('w.ab.gesendet') : '→ ') + (kiStand.ziel || kiStand.modell) + ' · ' +
      a.teile.map(function (t) { return teilName(t.was) + ' ' + zahl(t.zeichen); }).join(' · ') + T('w.ab.zeichen') +
      (a.lesen ? T('w.ab.darf_lesen', { projekt: projektName, grenze: grenzeText(lesenGrenzen.lesen_anfrage) })
               : T('w.ab.ohne_unterlagen')) +
      // Vorher sagen, was fehlt - nicht erst, wenn die Antwort scheitert
      (kernStand === 'veraltet' && bauteileStand !== 'aktuell' && !gesendet
        ? ' · ⚠ ohne Bauteile: kern/ ist veraltet — erst links „kern/ aktualisieren“?' : '') +
      (a.nachher ? ' · danach: ' + a.nachher : '');
    var mitQuellen = a.teile.some(function (t) { return /^Quellen /.test(t.was); });
    z.title = (gesendet ? 'Das ist hinausgegangen' : 'Genau das ginge beim Senden hinaus') +
      ', zusammen ' + zahl(a.zeichen) + ' Zeichen.' +
      (mitQuellen && quellen.length ? ' Quellen: ' + quellen.join(', ') + '.' : '') +
      (gesendet ? '' : ' Nichts davon verlässt den Rechner, bevor du sendest.') +
      (a.lesen ? ' Dazu darf das Modell im Projektordner nachschlagen — jedes Lesen erscheint sofort ' +
                 'in der Antwort, Schlüssel und Punktdateien sind gesperrt.' : '') +
      (kiStand.abo_hinweis ? ' ' + kiStand.abo_hinweis : '');
  }

  /* Der Weg zum Modell steht in der Kopfleiste, an genau einer Stelle:
     [Schluessel] [Claude Code]. Ein Klick auf den anderen Weg stellt um,
     einer auf den gewaehlten oeffnet sein Blatt. Gibt es nur den
     Schluessel (kein Claude Code, oder ein Gehaeuse ohne HOST.kiWeg),
     bleibt es die eine Pille von frueher. */

  var schluesselDa = false;      // nur ob - der Wert kommt nie hierher
  var schluesselEndung = '';     // die letzten vier Zeichen, sonst nichts

  function kannAbo() {
    return !!(HOST.kiWeg && HOST.aboStand && kiStand && kiStand.abo &&
              (kiStand.wege || []).some(function (w) { return w.weg === 'abo'; }));
  }

  /** Codex (ChatGPT-Abo) - wie Claude Code, ein eigener Weg mit eigener Anmeldung. */
  function kannCodex() {
    return !!(HOST.kiWeg && HOST.codexStand && kiStand && kiStand.codex &&
              (kiStand.wege || []).some(function (w) { return w.weg === 'codex'; }));
  }


  /** Die Antigravity CLI (Google-Konto, seit 0.18.0) - wie Codex. */
  function kannAgy() {
    return !!(HOST.kiWeg && HOST.agyStand && kiStand && kiStand.agy &&
              (kiStand.wege || []).some(function (w) { return w.weg === 'agy'; }));
  }

  function wegGewaehlt() { return (kiStand && kiStand.weg) || 'api'; }

  function kiWegSetzen() {
    var mitAbo = kannAbo(), mitCodex = kannCodex(), mitAgy = kannAgy();
    var zwei = mitAbo || mitCodex || mitAgy;
    var abo = E('b-abo'), schl = E('b-schluessel'), cx = E('b-codex'), ag = E('b-agy');
    E('kiwege').classList.toggle('zwei', zwei);
    abo.hidden = !mitAbo;
    cx.hidden = !mitCodex;
    ag.hidden = !mitAgy;
    var weg = wegGewaehlt();
    var sichtbar = [[schl, 'api'], [abo, 'abo'], [cx, 'codex'], [ag, 'agy']].filter(function (p) { return !p[0].hidden || p[1] === 'api'; });
    sichtbar.forEach(function (p, i) {
      var an = zwei && weg === p[1];
      p[0].classList.toggle('gewaehlt', an);
      p[0].classList.toggle('erst', i === 0);
      p[0].classList.toggle('letzt', i === sichtbar.length - 1);
      p[0].setAttribute('aria-pressed', zwei ? String(an) : 'false');
      p[0].disabled = kiLaeuft && zwei && !an;
    });
    // Ein fehlender Schluessel ist nur eine Warnung, wenn er gebraucht wird
    schl.classList.toggle('fehlt', !schluesselDa && weg === 'api');
    if (mitCodex) {
      var c = kiStand.codex || {};
      cx.textContent = 'Codex' + (c.laeuft ? ' · Anmeldung läuft' : c.angemeldet ? ' ✓' : ' · abgemeldet');
      cx.classList.toggle('fehlt', !c.angemeldet && weg === 'codex');
      cx.title = weg === 'codex'
        ? 'Das Modell geht über Codex und dein ChatGPT-Abo — Verbindung verwalten'
        : 'Auf Codex und dein ChatGPT-Abo umstellen';
    }
    if (mitAgy) {
      var g = kiStand.agy || {};
      // pruefe: noch nie gefragt - das geschieht erst im Blatt (verbindungsfeld),
      // nicht beim Start. Bis dahin nichts behaupten
      ag.textContent = 'Antigravity' + (g.pruefe && !g.laeuft ? '' : g.laeuft ? ' · ' + T('w.js.vb.laeuft') : g.angemeldet ? ' ✓' : ' · ' + T('w.js.vb.agy.ab'));
      ag.classList.toggle('fehlt', !g.angemeldet && weg === 'agy');
      ag.title = weg === 'agy' ? T('w.kopf.agy.title.an') : T('w.kopf.agy.title');
    }
    if (zwei && weg !== 'api') schl.title = 'Auf den API-Schlüssel umstellen';
    if (mitAbo) {
      var a = kiStand.abo || {};
      abo.textContent = 'Claude Code' +
        (a.laeuft ? ' · Anmeldung läuft' : a.angemeldet ? ' ✓' : ' · abgemeldet');
      abo.classList.toggle('fehlt', !a.angemeldet && weg === 'abo');
      abo.title = weg === 'abo'
        ? 'Das Modell geht über Claude Code und dein claude.ai-Abo — Anmeldung verwalten'
        : 'Auf Claude Code und dein claude.ai-Abo umstellen';
      if (weg === 'api' && schluesselDa) schl.title = 'Das Modell geht über den API-Schlüssel — ändern';
      else if (weg === 'abo') schl.title = 'Auf den API-Schlüssel umstellen';
    }
    aboStandZeigen(kiStand && kiStand.abo);
    if (!E('verbindungsfeld').hidden) verbindungenZeichnen();
  }

  /** Umstellen. Ist der neue Weg noch nicht bereit, geht gleich sein Blatt auf. */
  function wegWechseln(weg) {
    if (!HOST.kiWeg || kiLaeuft) return;
    HOST.kiWeg(weg).then(function (s) {
      kiStand = s;
      kiWegSetzen();
      sendezeileSetzen();
      melden(weg === 'abo' ? 'Das Modell geht jetzt über Claude Code und dein claude.ai-Abo.'
             : weg === 'codex' ? 'Das Modell geht jetzt über Codex und dein ChatGPT-Abo.'
             : weg === 'agy' ? T('w.js.ki.agy.jetzt')
             : 'Das Modell geht jetzt über den API-Schlüssel.', 'gut');
      if (weg === 'abo' && !(s.abo && s.abo.angemeldet)) abofeld(true);
      if (weg === 'codex' && !(s.codex && s.codex.angemeldet)) verbindungsfeld(true);
      if (weg === 'agy' && !(s.agy && s.agy.angemeldet)) verbindungsfeld(true);
      if (weg === 'api' && !schluesselDa) schluesselfeld(true);
    }).catch(function (e) {
      kiWegSetzen();
      melden('Weg nicht umgestellt: ' + e, 'schlecht');
    });
  }

  function aboStandZeigen(a) {
    if (!a) return;
    var text;
    if (a.laeuft) {
      text = 'Die Anmeldeseite ist im Browser offen. Dort anmelden — ' +
             'die Werkstatt merkt es von selbst.';
    } else if (a.angemeldet) {
      text = 'Angemeldet' + (a.art ? ' über ' + a.art : '') +
             (a.ablauf ? ', gültig bis ' + datumText(a.ablauf) : '') + '.';
    } else if (a.lesbar === false) {
      text = 'Der Anmeldestand von Claude Code ließ sich nicht lesen.';
    } else {
      text = 'Nicht angemeldet.';
    }
    E('abostand').textContent = text;
    E('b-abo-anmelden').disabled = !!a.laeuft;
    E('b-abo-anmelden').textContent = a.angemeldet ? 'Neu anmelden' : 'Im Browser anmelden';
    E('b-abo-abmelden').disabled = !a.angemeldet && !a.laeuft;
  }

  function datumText(iso) {
    var d = new Date(iso);
    if (isNaN(d)) return iso;
    var z = function (n) { return (n < 10 ? '0' : '') + n; };
    return z(d.getDate()) + '.' + z(d.getMonth() + 1) + '.' + d.getFullYear() +
           ' ' + z(d.getHours()) + ':' + z(d.getMinutes());
  }

  function abofeld(auf) {
    E('abofeld').hidden = !auf;
    if (auf) aboNachfragen();
  }

  /** Den Stand neu holen; waehrend eine Anmeldung laeuft, alle zwei Sekunden. */
  var aboUhr = null;
  function aboNachfragen() {
    if (!HOST.aboStand) return;
    clearTimeout(aboUhr);
    HOST.aboStand().then(function (a) {
      var vorher = kiStand && kiStand.abo;
      if (kiStand) kiStand.abo = a;
      kiWegSetzen();
      if (a.laeuft) { aboUhr = setTimeout(aboNachfragen, 2000); return; }
      // Hat sich geaendert, ob gesendet werden darf: alles neu holen
      if (!vorher || vorher.angemeldet !== a.angemeldet) kiLaden();
      if (a.angemeldet && vorher && !vorher.angemeldet) {
        melden('Claude Code ist angemeldet.', 'gut');
        abofeld(false);
      }
    }).catch(function (e) { melden('Anmeldestand nicht lesbar: ' + e, 'schlecht'); });
  }

  /* Die Verbindung zum Modell (Nutzer, 28. November 2026): ein Blatt fuer
     alle Wege - der gewaehlte, die anderen zum Wechseln, und die, die es
     noch nicht gibt, ehrlich als „kommt noch“. Die Oberleiste der Huelle
     zeigt nur den gewaehlten (kiStatus). */
  var WEITERE_WEGE = [
    { name: 'ChatGPT', unter: 'OpenAI-API' }
  ];

  function kiStatus() {
    if (!kiStand) return { text: 'Kein Modell', ok: false };
    if (wegGewaehlt() === 'agy') {
      var g = kiStand.agy || {};
      return { text: 'Antigravity CLI · ' + T('w.js.vb.agy.konto'), ok: !!g.angemeldet,
               warum: g.angemeldet ? '' : T('w.js.vb.agy.warum') };
    }
    if (wegGewaehlt() === 'codex') {
      var c = kiStand.codex || {};
      return { text: 'Codex · ChatGPT-Abo', ok: !!c.angemeldet, warum: c.angemeldet ? '' : 'nicht angemeldet' };
    }
    if (wegGewaehlt() === 'abo') {
      var a = kiStand.abo || {};
      return { text: 'Claude Code · claude.ai-Abo', ok: !!a.angemeldet,
               warum: a.angemeldet ? '' : 'nicht angemeldet' };
    }
    return { text: 'Anthropic-API' + (schluesselDa ? ' ••••' + schluesselEndung : ''), ok: schluesselDa,
             warum: schluesselDa ? '' : 'kein Schlüssel' };
  }

  function verbindungKnopf(text, was, art) {
    var b = document.createElement('button');
    b.textContent = text;
    if (art) b.className = art;
    b.addEventListener('click', was);
    return b;
  }

  function verbindungenZeichnen() {
    var ul = E('verbindungsliste');
    ul.innerHTML = '';
    var weg = wegGewaehlt();
    var zeile = function (name, unter, stand, ok, aktiv, knoepfe, aus, vorbehalt) {
      var li = document.createElement('li');
      li.className = (aktiv ? 'aktiv ' : '') + (aus ? 'aus' : '');
      var kopf = document.createElement('div');
      kopf.className = 'vb-kopf';
      var punkt = document.createElement('i');
      punkt.className = 'vb-punkt' + (ok ? ' ok' : '');
      var n = document.createElement('b');
      n.textContent = name;
      var u = document.createElement('span');
      u.className = 'vb-unter';
      u.textContent = unter;
      kopf.appendChild(punkt);
      kopf.appendChild(n);
      kopf.appendChild(u);
      if (aktiv) {
        var g = document.createElement('span');
        g.className = 'vb-gewaehlt';
        g.textContent = T('w.js.vb.gewaehlt');
        kopf.appendChild(g);
      }
      var st = document.createElement('div');
      st.className = 'vb-stand';
      st.textContent = stand;
      var kn = document.createElement('div');
      kn.className = 'vb-knoepfe';
      knoepfe.forEach(function (k) { kn.appendChild(k); });
      li.appendChild(kopf);
      li.appendChild(st);
      // Ein Weg ueber ein Abo/Konto, dessen Nutzung so nicht geklaert ist
      // (Nutzer, 10. Dezember 2026: „weise beides mal aus“) - sichtbar dort,
      // wo man waehlt, nicht nur im README
      if (vorbehalt) {
        var vb = document.createElement('div');
        vb.className = 'vb-vorbehalt';
        vb.textContent = vorbehalt;
        li.appendChild(vb);
      }
      li.appendChild(kn);
      ul.appendChild(li);
    };
    // Claude Code
    if (kannAbo()) {
      var a = (kiStand && kiStand.abo) || {};
      var kn = [];
      if (weg !== 'abo') kn.push(verbindungKnopf(T('w.js.vb.verwenden'), function () { wegWechseln('abo'); }, 'speichern'));
      if (a.angemeldet) {
        kn.push(verbindungKnopf(T('w.js.vb.neuanmelden'), function () { aboTun('anmelden'); }));
        kn.push(verbindungKnopf(T('w.js.vb.abmelden'), function () { aboTun('abmelden'); }));
      } else {
        kn.push(verbindungKnopf(a.laeuft ? T('w.js.vb.laeuft') : T('w.js.vb.anmelden'), function () { aboTun('anmelden'); }));
      }
      zeile('Claude Code', T('w.js.vb.abo.unter'), a.angemeldet ? T('w.js.vb.angemeldet', { art: a.art ? ' (' + a.art + ')' : '' })
            : a.laeuft ? T('w.js.vb.abo.laeuft') : T('w.js.vb.nichtangemeldet'), !!a.angemeldet, weg === 'abo', kn, false, T('w.js.vb.abo.vorbehalt'));
    } else {
      zeile('Claude Code', T('w.js.vb.abo.unter'), T('w.js.vb.abo.fehlt'), false, false, [], true);
    }
    // Codex (ChatGPT-Abo)
    if (kannCodex()) {
      var c = (kiStand && kiStand.codex) || {};
      var knc = [];
      if (weg !== 'codex') knc.push(verbindungKnopf(T('w.js.vb.verwenden'), function () { wegWechseln('codex'); }, 'speichern'));
      if (c.angemeldet) {
        knc.push(verbindungKnopf(T('w.js.vb.neuanmelden'), function () { cliTun('codex', 'anmelden'); }));
        knc.push(verbindungKnopf(T('w.js.vb.abmelden'), function () { cliTun('codex', 'abmelden'); }));
      } else {
        knc.push(verbindungKnopf(c.laeuft ? T('w.js.vb.laeuft') : T('w.js.vb.anmelden'), function () { cliTun('codex', 'anmelden'); }));
      }
      zeile('Codex', T('w.js.vb.codex.unter'), c.angemeldet ? T('w.js.vb.angemeldet', { art: c.art ? ' (' + c.art + ')' : '' })
            : c.laeuft ? T('w.js.vb.codex.laeuft')
            : T('w.js.vb.nichtangemeldet'), !!c.angemeldet, weg === 'codex', knc, false, T('w.js.vb.codex.vorbehalt'));
    } else {
      zeile('Codex', T('w.js.vb.codex.unter'), T('w.js.vb.codex.fehlt'), false, false, [], true);
    }
    // Antigravity CLI (Google-Konto). Abmelden geht nur in agy selbst (/logout):
    // die Werkstatt loescht keine Zugangsdaten eines fremden Programms.
    if (kannAgy()) {
      var g = (kiStand && kiStand.agy) || {};
      var kng = [];
      if (weg !== 'agy') kng.push(verbindungKnopf(T('w.js.vb.verwenden'), function () { wegWechseln('agy'); }, 'speichern'));
      var anm = verbindungKnopf(g.laeuft ? T('w.js.vb.laeuft') : g.angemeldet ? T('w.js.vb.neuanmelden') : T('w.js.vb.anmelden'),
                                function () { cliTun('agy', 'anmelden'); });
      anm.title = T('w.js.vb.agy.konsole');
      kng.push(anm);
      zeile('Antigravity CLI', T('w.js.vb.agy.unter'), g.angemeldet
              ? T('w.js.vb.angemeldet', { art: ' (' + T('w.js.vb.agy.konto') + ')' }) +
                (g.rahmen != null ? ' ' + T('w.js.vb.agy.rahmen', { p: g.rahmen }) : '')
            : g.laeuft ? T('w.js.vb.agy.laeuft')
            : g.pruefe ? T('w.js.vb.agy.fragt')
            : T('w.js.vb.nichtangemeldet'), !!g.angemeldet, weg === 'agy', kng, false, T('w.js.vb.agy.vorbehalt'));
    } else {
      zeile('Antigravity CLI', T('w.js.vb.agy.unter'), T('w.js.vb.agy.fehlt'), false, false, [], true);
    }
    // Anthropic-API
    var kns = [];
    if (weg !== 'api' && (kannAbo() || kannCodex() || kannAgy())) kns.push(verbindungKnopf(T('w.js.vb.verwenden'), function () { wegWechseln('api'); }, 'speichern'));
    if (kannSchluessel()) {
      kns.push(verbindungKnopf(schluesselDa ? T('w.js.vb.schluessel.aendern') : T('w.js.vb.schluessel.eintragen'), function () {
        verbindungsfeld(false);
        schluesselfeld(true);
      }));
    }
    zeile('Anthropic-API', T('w.js.vb.api.unter'), schluesselDa ? T('w.js.vb.schluessel.da', { ende: schluesselEndung })
          : T('w.js.vb.schluessel.fehlt'), schluesselDa, weg === 'api', kns);
    // Was es noch nicht gibt
    WEITERE_WEGE.forEach(function (w) {
      var k = verbindungKnopf(T('w.js.vb.kommtnoch'), function () {});
      k.disabled = true;
      k.title = T('w.js.vb.kommtnoch.title');
      zeile(w.name, w.unterT ? T(w.unterT) : w.unter, T('w.js.vb.nichtangebunden'), false, false, [k], true);
    });
  }

  function verbindungsfeld(auf) {
    E('verbindungsfeld').hidden = !auf;
    if (!auf) return;
    verbindungenZeichnen();
    if (kannAgy()) cliNachfragen('agy');
    if (HOST.desktopStand) { desktopAnzeigen(); desktopNachfragen(); }
    var erster = E('verbindungsliste').querySelector('button:not([disabled])') || E('b-verbindung-zu');
    erster.focus();
  }

  /** Ein CLI-Weg (codex, agy) an- oder abmelden; waehrend die Anmeldung
      laeuft, alle zwei Sekunden nachfragen, bis sie fertig ist. */
  var CLI_NAME = { codex: 'Codex', agy: 'Antigravity CLI' };
  var cliUhr = {};
  function cliTun(weg, tun) {
    var tunF = HOST[weg + 'Tun'];
    if (!tunF) return;
    tunF(tun).then(function (c) {
      if (kiStand) kiStand[weg] = c;
      kiWegSetzen();
      if (tun === 'abmelden') { melden(CLI_NAME[weg] + ' ist abgemeldet.', 'gut'); kiLaden(); }
      else cliNachfragen(weg);
    }).catch(function (e) { melden('Hat nicht geklappt: ' + e, 'schlecht'); });
  }

  function cliNachfragen(weg) {
    var standF = HOST[weg + 'Stand'];
    if (!standF) return;
    clearTimeout(cliUhr[weg]);
    standF().then(function (c) {
      var vorher = kiStand && kiStand[weg];
      if (kiStand) kiStand[weg] = c;
      kiWegSetzen();
      if (c.laeuft) { cliUhr[weg] = setTimeout(function () { cliNachfragen(weg); }, 2000); return; }
      if (!vorher || vorher.angemeldet !== c.angemeldet) kiLaden();
      // Der Platzhalter „kommt noch“ (pruefe) war keine Abmeldung - keine Meldung,
      // sonst ueberschreibt sie beim Start, was gerade wichtiger ist
      if (c.angemeldet && vorher && !vorher.angemeldet && !vorher.pruefe) melden(CLI_NAME[weg] + ' ist angemeldet.', 'gut');
    }).catch(function (e) { melden('Anmeldestand nicht lesbar: ' + e, 'schlecht'); });
  }

  function aboTun(tun) {
    HOST.aboTun(tun).then(function (a) {
      if (kiStand) kiStand.abo = a;
      kiWegSetzen();
      if (tun === 'abmelden') { melden('Claude Code ist abgemeldet.', 'gut'); kiLaden(); }
      else aboNachfragen();
    }).catch(function (e) { melden('Hat nicht geklappt: ' + e, 'schlecht'); });
  }

  function kiLaden() {
    if (!kannKi()) { sendezeileSetzen(); return; }
    HOST.kiStand().then(function (s) { kiStand = s; kiWegSetzen(); sendezeileSetzen(); })
      .catch(function () { kiStand = null; sendezeileSetzen(); });
    // Die Anleitung liegt neben dem Projekt; fehlt sie, geht es ohne
    fetch('../../docs/vortrag-bauen.md').then(function (r) { return r.ok ? r.text() : null; })
      .then(function (t) { anleitungMd = t; sendezeileSetzen(); })
      .catch(function () { anleitungMd = null; });
  }

  /** Ein neu angelegter Vortrag (ablage.leere_folien): eine Folie und die
      Marke im Kopf. Dann baut der Chat den ganzen Vortrag (Nutzer, 27.
      November 2026); „Alle übernehmen“ schreibt eine folien.js ohne Marke. */
  function vortragIstLeer() {
    return typeof BAU !== 'undefined' && typeof BAU.istLeer === 'function' && BAU.istLeer(quelltext);
  }

  function chatSenden() {
    var feld = E('chateingabe');
    var text = feld.value.trim();
    if (!text || kiLaeuft) return;
    if (blattOffen() && kannBlatt()) return blattSenden(text);
    // Beim Praesentieren nie ein ganzer Bau - der liest im Projekt (sicherheits-pruefer 0.8.0, N4)
    if (vortragIstLeer() && kannBauen() && !praesentieren) return bauStarten();
    var hindernis = kiHindernis();
    chatSagen('ich', (gewaehlt ? '@' + elementName(gewaehlt) + ' · ' : '') + text);
    feld.value = '';
    if (hindernis) { chatSagen('es', hindernis); sendezeileSetzen(); return; }

    var anfrage;
    try { anfrage = kiAnfrage(text); }
    catch (e) { chatSagen('es', String(e.message || e)); return; }
    // Ein abgelehnter Vorschlag geht genau einmal mit (sicherheits-pruefer, 0.7.0, N4)
    kiBisher.forEach(function (r) { delete r.vorschlag; });
    sendezeileAus(anfrage, true);

    // Was galt, als gefragt wurde - geprueft und geschrieben wird dagegen
    var lage = lageJetzt(jetzt, text);
    var warte = chatSagen('es', T('w.js.chat.denkt', { modell: kiStand.modell, zeichen: zahl(anfrage.zeichen) }));
    warte.classList.add('wartet');
    eingabeMerken(text);
    laeuftSetzen(true);
    kiWegSetzen();

    modellFragen(anfrage, warte)
      .then(function (r) {
        warte.remove();
        if (!r.ok) {
          var f = chatSagen('es', r.fehler || 'Unbekannter Fehler.');
          f.classList.add('fehler');
          kiFehlerFolgen(r);
          // Auch bei Abbruch: was bis dahin gelesen wurde, bleibt sichtbar
          if (r.gelesen && r.gelesen.length) f.appendChild(leselisteKarte(r.gelesen));
          return;
        }
        var g = KI.antwortPruefen(r.antwort, lage);
        var runde = { folieNr: lage.folieNr, wunsch: text, antwort: g.antwort || '',
                      ergebnis: rundeErgebnis(g), zeit: jetztText(), gelesen: r.gelesen || [],
                      roh: rohFassung(r.antwort) };
        kiBisher.push(runde);
        if (kiBisher.length > CHAT_MAX) kiBisher.shift();
        chatSpeichern();
        karteZeigen(g, r, lage, runde);
      })
      .catch(function (e) {
        warte.remove();
        chatSagen('es', 'Das Gehäuse antwortet nicht: ' + e).classList.add('fehler');
      })
      .then(function () {
        laeuftSetzen(false);
        kiWegSetzen();
        sendezeileSetzen();
      });
  }

  /** Was jetzt gilt: Quelltext, Helfer, Bauteile, eigen.css. Gegen diesen
      Stand wird eine Antwort geprueft und geschrieben. */
  function lageJetzt(folieNr, wunsch) {
    return {
      quelltext: quelltext, folieNr: folieNr, wunsch: wunsch,
      helfer: vorschauNamen('H'), bilder: vorschauNamen('BILD'), bauteile: bauteileFuerKi(),
      // Neue Klassen: nur, wenn das Gehaeuse eigen.css kennt - sonst lehnt die Pruefung ab
      cssKlassen: cssStand ? cssStand.klassen : null, cssStand: cssStand,
      thema: themaStand ? themaStand.text : ''
    };
  }

  function rundeErgebnis(g) {
    return g.fehler ? 'abgelehnt: ' + g.fehler : g.aendert ? 'vorgeschlagen' : 'nichts geändert';
  }

  /* Eine Antwort, die etwas aendern wollte, wird aufgehoben - roh, wie sie
     vom Modell kam (Nutzer, 29. November 2026: Eine Antwort scheiterte,
     weil kern/ waehrend der Frage aktualisiert wurde, und die Token waren
     weg). „Neu prüfen“ prueft sie gegen den Stand von jetzt, ohne das
     Modell zu fragen. Was im Verlauf liegt, ist Material wie jeder
     Vorschlag: Es geht durch dieselbe Pruefung, den Probelauf, den Diff
     und den Klick. */
  var ROH_MAX = 200000;          // wie unterlagen.CHAT_ROH - so gross wie ein Blatt sein darf

  function rohFassung(antwort) {
    if (!antwort || typeof antwort !== 'object' || !antwort.folie && !(antwort.weitere || []).length) return null;
    try {
      var s = JSON.stringify(antwort);
      return s.length <= ROH_MAX ? s : null;
    } catch (e) { return null; }
  }

  function rohLesen(s) {
    if (typeof s !== 'string' || !s || s.length > ROH_MAX) return null;
    try {
      var o = JSON.parse(s);
      return o && typeof o === 'object' && !Array.isArray(o) ? o : null;
    } catch (e) { return null; }
  }

  /** Dieselbe Antwort gegen den Stand von jetzt pruefen - keine Anfrage, keine Token. */
  function neuPruefen(runde, r) {
    if (runde.art === 'blatt') return blattNeuPruefen(runde, r);
    var roh = rohLesen(runde.roh);
    if (!roh) { melden('Von dieser Antwort ist nichts aufgehoben.', 'schlecht'); return; }
    if (kiLaeuft) { melden('Erst, wenn die laufende Anfrage fertig ist.', 'warn'); return; }
    if (runde.folieNr < 0 || runde.folieNr >= folien.length) {
      melden('Die Folie dieser Antwort gibt es nicht mehr.', 'schlecht');
      return;
    }
    var lage = lageJetzt(runde.folieNr, runde.wunsch);
    var g = KI.antwortPruefen(roh, lage);
    runde.ergebnis = rundeErgebnis(g);
    chatSpeichern();
    protokoll('klick', { id: 'neu-pruefen' });
    karteZeigen(g, { ok: true, gelesen: [], neuGeprueft: true, ausVerlauf: !r, modell: r && r.modell }, lage, runde);
  }

  /** Das Modell soll seinen abgelehnten Vorschlag ausbessern: dieselbe
      Folie, der Grund und der Vorschlag gehen ueber <bisher-K> mit. */
  function korrigierenLassen(runde) {
    if (runde.art === 'blatt') return blattKorrigierenLassen(runde);
    if (kiLaeuft) return;
    // Sonst ginge der Wunsch zur Folie als Anfrage zum Blatt hinaus (sicherheits-pruefer 0.8.1, N1)
    if (blattOffen()) blattZu();
    if (runde.folieNr < 0 || runde.folieNr >= folien.length) {
      melden('Die Folie dieser Antwort gibt es nicht mehr.', 'schlecht');
      return;
    }
    if (runde.folieNr !== jetzt) gehe(runde.folieNr, 0);
    var roh = rohLesen(runde.roh);
    runde.vorschlag = roh && typeof roh.folie === 'string' ? roh.folie.slice(0, 12000) : '';
    E('chateingabe').value = 'Dein letzter Vorschlag zu dieser Folie wurde abgelehnt (Grund unter Ergebnis). ' +
      'Bessere ihn aus, statt neu anzufangen.';
    // Nicht selbst senden: Die Sendezeile zeigt erst, was mitgeht - auch der
    // abgelehnte Vorschlag (Regel 6; sicherheits-pruefer, 0.7.0, M1)
    sendezeileSetzen();
    E('chateingabe').focus();
  }

  /** Die Knoepfe unter einer abgelehnten oder veralteten Antwort. */
  function nachpruefKnoepfe(ziel, runde, r, korrigieren) {
    if (!runde || !rohLesen(runde.roh)) return;
    // Ein Gehaeuse ohne Arbeitsblatt zeigt fuer Blatt-Runden keine Knoepfe (sicherheits-pruefer 0.8.1, N2)
    if (runde.art === 'blatt' && !kannBlatt()) return;
    var leiste = document.createElement('div');
    leiste.className = 'knoepfe nachpruefen';
    var neu = document.createElement('button');
    neu.className = 'neupruefen';
    neu.textContent = 'Neu prüfen';
    neu.title = 'Dieselbe Antwort gegen den Stand von jetzt prüfen — ohne neue Anfrage, ohne Token.';
    neu.addEventListener('click', function () { leiste.remove(); neuPruefen(runde, r); });
    leiste.appendChild(neu);
    if (korrigieren && kannKi()) {
      var bess = document.createElement('button');
      bess.textContent = 'Korrigieren lassen';
      bess.title = 'Das Modell bessert seinen Vorschlag mit dem Grund der Ablehnung aus — eine neue Anfrage, ' +
        'aber das meiste kommt aus dem Cache.';
      bess.addEventListener('click', function () { if (!kiLaeuft) { leiste.remove(); korrigierenLassen(runde); } });
      leiste.appendChild(bess);
    }
    ziel.appendChild(leiste);
  }

  /* ↑/↓ im Eingabefeld holen fruehere Eingaben zurueck, wie in einer
     Konsole (Nutzer, 29. November 2026). Nur in der ersten bzw. letzten
     Zeile - sonst bewegen die Pfeile den Cursor im mehrzeiligen Wunsch.
     Was gerade getippt war, steht ganz unten wieder da. */
  var eingaben = [];
  var eingabenGeladen = 0;           // so viele vorn kommen aus chat.json
  var eingabeStelle = -1;            // -1: der eigene Entwurf
  var eingabeEntwurf = '';

  function eingabeKennzeichnen(feld) {
    var geladen = eingabeStelle >= 0 && eingabeStelle < eingabenGeladen;
    feld.classList.toggle('ausverlauf', geladen);
    feld.title = geladen ? 'Aus dem gespeicherten Verlauf dieses Projekts — vor dem Senden lesen: ' +
      'der Verlauf reist mit einem weitergegebenen Projekt mit.' : '';
  }

  function eingabeMerken(text) {
    if (text && eingaben[eingaben.length - 1] !== text) eingaben.push(text);
    if (eingaben.length > CHAT_MAX) eingaben.shift();
    eingabeStelle = -1;
    eingabeEntwurf = '';
    eingabeKennzeichnen(E('chateingabe'));
  }

  function eingabeBlaettern(feld, rauf) {
    if (!eingaben.length) return false;
    var vor = feld.value.slice(0, feld.selectionStart);
    var nach = feld.value.slice(feld.selectionEnd);
    if (rauf && vor.indexOf('\n') >= 0) return false;
    if (!rauf && nach.indexOf('\n') >= 0) return false;
    if (rauf) {
      if (eingabeStelle === -1) { eingabeEntwurf = feld.value; eingabeStelle = eingaben.length; }
      if (eingabeStelle === 0) return true;
      eingabeStelle--;
      feld.value = eingaben[eingabeStelle];
    } else {
      if (eingabeStelle === -1) return false;
      eingabeStelle++;
      if (eingabeStelle >= eingaben.length) { eingabeStelle = -1; feld.value = eingabeEntwurf; }
      else feld.value = eingaben[eingabeStelle];
    }
    var ende = rauf ? Math.min(feld.value.length, (feld.value + '\n').indexOf('\n')) : feld.value.length;
    feld.setSelectionRange(ende, ende);
    eingabeKennzeichnen(feld);
    feld.dispatchEvent(new Event('input'));
    return true;
  }

  function nutzungText(r) {
    var n = r.nutzung || {};
    return (r.modell || '') + ' · ' + zahl(n.ein) + ' Token hin' +
      (n.cache_gelesen ? ' (davon ' + zahl(n.cache_gelesen) + ' aus dem Cache)' : '') +
      ', ' + zahl(n.aus) + ' zurück';
  }

  /** Die Antwort als Karte: was das Modell sagt, und - wenn es etwas
      aendern will - der Unterschied, der Befund aus dem versteckten
      iframe und die zwei Knoepfe. Kein Fliesstext, der nur erzaehlt. */
  function karteZeigen(g, r, lage, runde) {
    protokoll('karte', { ergebnis: g.fehler ? 'abgelehnt' : g.aendert ? 'vorschlag' : 'nichts',
                         aenderung: g.art || null, css: !!g.css,
                         ausprobiert: (r.gelesen || []).filter(function (e) { return e.art === 'ausprobiert'; }).length });
    var leer = E('chatverlauf').querySelector('.leer:not(.geladen)');
    if (leer) leer.remove();
    var k = document.createElement('div');
    k.className = 'nachricht karte-ki';
    var kopf = document.createElement('div');
    kopf.className = 'wer';
    kopf.textContent = !g.aendert ? 'Slidewright'
      : g.art === 'mehrere' && g.schritte ? T('w.ab.vorschlag_mehr', { liste: g.schritte.slice().sort(function (a, b) {
          return a.nr - b.nr; }).map(function (s) {
          return s.art === 'einfuegen' ? (s.nr ? T('w.ab.teil_neu', { n: s.nr }) : T('w.ab.teil_vorn'))
            : s.art === 'loeschen' ? T('w.ab.teil_weg', { n: s.nr }) : T('w.ab.teil_aendern', { n: s.nr });
        }).join(', ') })
      : g.art === 'thema' ? T('w.ab.vorschlag_aussehen')
      : g.art === 'einfuegen' ? T('w.ab.neue_folie_nach', { n: lage.folieNr + 1 })
      : g.art === 'loeschen' ? T('w.ab.folie_loeschen', { n: lage.folieNr + 1 })
      : g.folien && g.folien.length > 1 ? T('w.ab.vorschlag_folien', { liste:
          g.folien.map(function (n) { return n + 1; }).sort(function (a, b) { return a - b; }).join(', ') })
      : T('w.ab.vorschlag_folie', { n: (g.folien ? g.folien[0] : lage.folieNr) + 1 });
    k.appendChild(kopf);

    if (r && r.gelesen && r.gelesen.length) k.appendChild(leselisteKarte(r.gelesen));

    var satz = document.createElement('div');
    satz.className = 'text';
    satz.textContent = g.antwort || (g.aendert ? '' : '(keine Antwort)');
    if (satz.textContent) k.appendChild(satz);

    if (g.fehler) {
      var ab = document.createElement('div');
      ab.className = 'befund schlecht';
      ab.textContent = 'Nicht übernommen, weil: ' + g.fehler;
      k.appendChild(ab);
      nachpruefKnoepfe(k, runde, r, true);
    }

    if (g.aendert && !g.fehler) {
      var befund = document.createElement('div');
      befund.className = 'befund';
      befund.textContent = 'Wird im versteckten iframe geprüft …';
      k.appendChild(befund);

      // Das Bild aufklappbar - offen steht der Diff, das ist die Pruefung
      var bildbox = document.createElement('details');
      bildbox.className = 'bildbox';
      bildbox.hidden = true;                  // erst, wenn es ein Bild gibt
      var bildkopf = document.createElement('summary');
      bildkopf.textContent = T('w.ab.bild_der_folie');
      bildbox.appendChild(bildkopf);
      var bild = document.createElement('div');
      bild.className = 'probebild';
      bildbox.appendChild(bild);
      k.appendChild(bildbox);

      g.hinweise.forEach(function (h) {
        var w = document.createElement('div');
        w.className = 'befund warn';
        w.textContent = h;
        k.appendChild(w);
      });

      var diff = document.createElement('pre');
      diff.className = 'kidiff';
      g.diff.forEach(function (z, i) {
        // Unveraenderte Zeilen nur in der Naehe einer Aenderung
        var nah = g.diff.slice(Math.max(0, i - 2), i + 3).some(function (x) { return x.art !== ' '; });
        if (z.art === ' ' && !nah) return;
        var zeile = document.createElement('div');
        zeile.className = z.art === '+' ? 'dazu' : z.art === '-' ? 'weg' : z.art === '@' ? 'stelle' : '';
        zeile.textContent = z.art === '@' ? '── ' + z.text + ' ──' : z.art + ' ' + z.text;
        diff.appendChild(zeile);
      });
      if (g.diff.length) k.appendChild(diff);
      var themaPlatz = g.thema ? k.appendChild(document.createElement('div')) : null;
      if (g.css) {
        // Was an eigen.css angehaengt wird - ganz Plus, nichts sonst
        var cssKopf = document.createElement('div');
        cssKopf.className = 'kidiffkopf';
        cssKopf.textContent = 'eigen.css';
        k.appendChild(cssKopf);
        var cssDiff = document.createElement('pre');
        cssDiff.className = 'kidiff';
        g.cssDiff.forEach(function (z, i) {
          var nah = g.cssDiff.slice(Math.max(0, i - 2), i + 3).some(function (x) { return x.art !== ' '; });
          if (z.art === ' ' && !nah) return;
          var zeile = document.createElement('div');
          zeile.className = z.art === '+' ? 'dazu' : z.art === '-' ? 'weg' : '';
          zeile.textContent = z.art + ' ' + z.text;
          cssDiff.appendChild(zeile);
        });
        k.appendChild(cssDiff);
      }

      var knoepfe = document.createElement('div');
      knoepfe.className = 'knoepfe';
      var ja = document.createElement('button');
      ja.className = 'speichern';
      ja.textContent = T('w.ab.uebernehmen');
      ja.disabled = true;
      var nein = document.createElement('button');
      nein.textContent = T('w.ab.verwerfen');
      knoepfe.appendChild(ja);
      knoepfe.appendChild(nein);
      k.appendChild(knoepfe);

      var erledigt = function (text, art) {
        knoepfe.innerHTML = '';
        var s = document.createElement('span');
        s.className = 'erledigt ' + (art || '');
        s.textContent = text;
        knoepfe.appendChild(s);
      };
      // Was von einem Vorschlag schon auf der Platte steht: Aussehen, eigen.css
      // und Folie sind drei Dateien nacheinander. Scheitert eine spaetere, sagt
      // die Karte das, und ein zweiter Klick macht dort weiter (M4)
      var getan = {};
      nein.addEventListener('click', function () {
        if (runde) { runde.ergebnis = 'verworfen'; chatSpeichern(); }
        protokoll('karte', { ergebnis: 'verworfen', aenderung: g.art, css: !!g.css });
        erledigt(getan.thema || getan.css ? T('w.ab.verworfen_teil') : 'Verworfen.');
      });
      ja.addEventListener('click', function () {
        if (quelltext !== lage.quelltext) {
          melden('Die Datei hat sich seit der Frage geändert — „Neu prüfen“ setzt den Vorschlag auf den Stand von jetzt.', 'warn');
          erledigt('Veraltet — die Datei hat sich seither geändert.', 'warn');
          nachpruefKnoepfe(knoepfe, runde, r, false);
          return;
        }
        // Erst die neuen Klassen, dann die Folie: Scheitert die Folie, bleibt
        // eine ungenutzte Klasse - harmlos (sie gilt nur fuer neue Namen)
        ja.disabled = true;
        var vorher = (g.thema && !getan.thema ? HOST.themaAendern(g.thema, themaRechnung.summe).then(function () {
          getan.thema = true;
          return themaLaden();
        }) : Promise.resolve()).then(function () {
          if (!g.css || getan.css) return null;
          if (!lage.cssStand) throw new Error('eigen.css ist hier nicht bekannt.');
          return HOST.cssAnhaengen(g.css, lage.cssStand.summe).then(function () {
            getan.css = true;
            return cssLaden();
          });
        });
        vorher.then(function () {
          if (g.art === 'thema') { vorschauLaden(); melden(T('w.ab.aussehen_uebernommen'), 'gut'); return true; }
          return anwenden(g.neuText, 'ki', 'KI-Vorschlag übernommen' + (g.css ? ' (mit neuen Klassen in eigen.css)' : ''),
                          g.erwartet);
        }, function (e) {
          melden('Nicht übernommen: ' + String(e && e.message || e), 'schlecht');
          return false;
        }).then(function (ok) {
          if (!ok) {
            ja.disabled = false;
            if (getan.thema || getan.css) {
              befund.className = 'befund schlecht';
              befund.textContent = T(getan.thema ? 'w.ab.teil_aussehen' : 'w.ab.teil_css');
              vorschauLaden();
              verlaufLaden();
            }
          }
          if (ok) {
            if (runde) runde.ergebnis = 'übernommen';
            protokoll('karte', { ergebnis: 'uebernommen', aenderung: g.art, css: !!g.css,
                                 zeilen: g.diff.filter(function (z) { return z.art !== ' '; }).length });
            // Einfuegen und Loeschen verschieben die Nummern dahinter (6c)
            var nr = lage.folieNr;
            if (g.umnummern) {
              // Mehrere Schritte auf einmal (17. Dezember 2026): jede alte Stelle hat ihre neue
              chatNummern(function (n) { return n < g.umnummern.length ? g.umnummern[n] : n; });
              gehe(Math.min(g.zielNr, folien.length - 1), 0);
            } else if (g.art === 'einfuegen') {
              chatNummern(function (n) { return n > nr ? n + 1 : n; });
              gehe(nr + 1, 0);
            } else if (g.art === 'loeschen') {
              chatNummern(function (n) { return n === nr ? -1 : n > nr ? n - 1 : n; });
              gehe(Math.min(nr, folien.length - 1), 0);
            }
            if (runde) chatSpeichern();
            erledigt(T('w.ab.uebernommen'), 'gut');
            verlaufLaden();
          }
        });
      });

      // Gerendert wird die neue Folie, beim Loeschen die, die nachrueckt
      var probieren = function (thema) {
        probePruefen(g.neuText, g.art === 'einfuegen' ? lage.folieNr + 1
          : g.art === 'loeschen' ? Math.min(lage.folieNr, g.erwartet - 1) : g.folien ? g.folien[0] : lage.folieNr,
          befund, bild, ja, g.erwartet, g.css && lage.cssStand ? KI.cssAnhaengen(lage.cssStand.text, g.css) : undefined,
          (g.folien ? g.folien.slice(1) : []).concat((g.cssAuch || []).filter(function (n) {
            return !g.folien || g.folien.indexOf(n) < 0;
          })), thema);
      };
      // Das Aussehen rechnet das Gehaeuse (thema.py): Diff und Kontrast kommen
      // von dort, und der Probelauf misst damit alle Folien
      var themaRechnung = null;
      if (!g.thema) probieren();
      else HOST.themaRechnen(g.thema).then(function (t) {
        if (!t.ok) {
          befund.className = 'befund schlecht';
          befund.textContent = T('w.ab.aussehen_geht_nicht', { grund: (t.fehler || []).join(' ') });
          nachpruefKnoepfe(k, runde, r, true);
          return;
        }
        themaRechnung = t;
        themaPlatz.appendChild(el('div', 'kidiffkopf', T('w.ab.aussehen_kopf')));
        var td = themaPlatz.appendChild(el('pre', 'kidiff'));
        var zeilen = KI.zeilenDiff(t.alt, t.text);
        zeilen.forEach(function (z, i) {
          if (z.art === ' ' && !zeilen.slice(Math.max(0, i - 1), i + 2).some(function (x) { return x.art !== ' '; })) return;
          td.appendChild(el('div', z.art === '+' ? 'dazu' : z.art === '-' ? 'weg' : '', z.art + ' ' + z.text));
        });
        if (t.schwach.length) {
          themaPlatz.appendChild(el('div', 'befund warn', T('w.ab.aussehen_schwach', { liste: t.schwach.slice(0, 6).join(' · ') })));
        }
        probieren(t.text);
      }).catch(function (e) {
        befund.className = 'befund schlecht';
        befund.textContent = 'Probelauf nicht möglich: ' + e;
      });
    }

    var fuss = document.createElement('div');
    fuss.className = 'zahl kifuss';
    fuss.textContent = r && r.neuGeprueft ? 'Neu geprüft gegen den Stand von jetzt — ohne Anfrage, keine Token.' +
        (r.ausVerlauf ? ' Die Antwort stammt aus dem gespeicherten Verlauf dieses Projekts (.slidewright/chat.json) — ' +
                        'wer das Projekt weitergegeben hat, kann sie geschrieben haben.' : '')
                                          : nutzungText(r);
    k.appendChild(fuss);

    E('chatverlauf').appendChild(k);
    E('chatverlauf').scrollTop = E('chatverlauf').scrollHeight;
  }

  /** Laesst den Vorschlag laufen, bevor er geschrieben werden darf - aber
      nicht hier. Ein Vorschlag ist Code, den noch niemand uebernommen hat,
      und in einem Rahmen der Werkstatt konnte er sich trotz sandbox und
      CSP selbst zu einer fremden Adresse navigieren oder per WebRTC
      senden. Deshalb laeuft er im Gehaeuse, in einem eigenen Chrome ohne
      Netz (host/lokal/probelauf.py). Zurueck kommen der Befund der Engine
      und ein Bild der Folie - kein laufender Code. */
  /** Befund-Teile einer Folie aus dem Probelauf. */
  function befundTeile(b) {
    var teile = [];
    if (b.ueberstand > 0) teile.push('läuft ' + b.ueberstand + ' px unten aus der Bühne');
    teile.push.apply(teile, ragtText(b));
    if (b.leer) teile.push('zeigt nichts an');
    return teile;
  }

  function probePruefen(neuText, folieNr, befund, bild, ja, erwartet, css, weitere, thema) {
    weitere = weitere || [];
    befund.textContent = 'Probelauf im Gehäuse, ohne Netz …';
    var bildDazu = function (r, nr) {
      if (!r.bild) return;
      var img = document.createElement('img');
      img.alt = 'Folie ' + (nr + 1) + ' mit diesem Vorschlag';
      img.title = weitere.length ? 'Folie ' + (nr + 1) : '';
      img.src = r.bild;
      bild.appendChild(img);
      if (bild.parentNode && bild.parentNode.tagName === 'DETAILS') bild.parentNode.hidden = false;
    };
    probeSicher(neuText, folieNr + 1, css, thema).then(function (r) {
      bildDazu(r, folieNr);
      var fehler = (r.fehler || []).map(String);
      if (!r.ok || !r.befunde) {
        befund.className = 'befund schlecht';
        befund.textContent = fehler.length
          ? 'Läuft nicht: ' + fehler.join(' · ')
          : 'Die Seite baut sich mit diesem Vorschlag nicht auf.';
        return;
      }
      // Zur Laufzeit so viele Folien wie gezaehlt - sonst steckt eine
      // zweite im Vorschlag, die keine Zaehlung sieht (sicherheits-pruefer, 6c)
      if (!Array.isArray(r.befunde) || !r.befunde[folieNr] ||
          (erwartet !== undefined && r.befunde.length !== erwartet)) {
        befund.className = 'befund schlecht';
        befund.textContent = 'Im Probelauf stehen ' + (Array.isArray(r.befunde) ? r.befunde.length : 0) +
          ' Folien, erwartet waren ' + (erwartet !== undefined ? erwartet : folieNr + 1) +
          ' - nicht übernehmbar.';
        return;
      }
      var teile = [];
      if (fehler.length) teile.push('wirft unterwegs: ' + fehler.join(' · '));
      // Neues Aussehen trifft jede Folie: alle zaehlen, im Bild zusaetzlich
      // die erste (Titel) und eine weitere
      var zaehlen = weitere;
      if (thema) {
        zaehlen = r.befunde.map(function (_, n) { return n; }).filter(function (n) { return n !== folieNr; });
        weitere = weitere.concat(zaehlen.filter(function (n) { return weitere.indexOf(n) < 0; })
          .slice(0, Math.max(0, 2 - weitere.length)));
      }
      // Mehrere Folien: der Befund jeder geaenderten (ein Probelauf misst alle)
      [folieNr].concat(zaehlen).forEach(function (n) {
        var t = befundTeile(r.befunde[n] || { leer: true });
        teile.push.apply(teile, zaehlen.length ? t.map(function (x) { return 'Folie ' + (n + 1) + ' ' + x; }) : t);
      });
      // Die Bilder der weiteren Folien, nacheinander
      weitere.reduce(function (kette, n) {
        return kette.then(function () { return probeSicher(neuText, n + 1, css, thema).then(function (r2) { bildDazu(r2, n); }); });
      }, Promise.resolve()).catch(function () { /* ohne Bild - der Befund steht */ });
      befund.className = 'befund ' + (teile.length ? 'warn' : 'gut');
      // Der Befund kommt von der Folienseite selbst - eine Folie koennte ihn
      // faelschen. Was zaehlt, ist der Unterschied darunter.
      befund.textContent = teile.length
        ? 'Probelauf: ' + teile.join(' · ') + '.'
        : zaehlen.length ? T('w.ab.probe_gut_alle', { n: zaehlen.length + 1 }) : T('w.ab.probe_gut');
      befund.title = 'So meldet es die Folienseite selbst. Maßgeblich ist der Unterschied darunter.';
      ja.disabled = false;
    }).catch(function (e) {
      befund.className = 'befund schlecht';
      befund.textContent = 'Probelauf nicht möglich: ' + e;
    });
  }

  function chatLeer() {
    E('chatverlauf').innerHTML =
      '<p class="leer">Sag, was an dieser Folie anders werden soll — oder zeig ' +
      'erst auf ein Element. Das Modell macht einen Vorschlag, du siehst den ' +
      'Unterschied und entscheidest. Geschrieben wird erst, wenn du übernimmst.</p>';
  }

  /* --------------------------------------------------------------- Verlauf */

  function kannVerlauf() {
    return !!(HOST.verlauf && HOST.verlaufUnterschied && HOST.verlaufZurueck);
  }

  function verlaufZeichnen(eintraege) {
    var ul = E('verlaufliste');
    ul.innerHTML = '';
    if (!eintraege.length) {
      E('verlaufhinweis').textContent =
        'Noch keine früheren Stände. Der erste entsteht bei der nächsten Änderung.';
      E('verlaufdiff').textContent = '';
      return;
    }
    E('verlaufhinweis').textContent =
      eintraege.length + ' Stände, neueste zuerst. Sie liegen im Vortragsordner ' +
      'unter .slidewright.';
    eintraege.forEach(function (e) {
      var li = document.createElement('li');
      li.className = (e.marke === verlaufWahl) ? 'hier' : '';
      var zeit = document.createElement('span');
      zeit.className = 'stoffname';
      zeit.textContent = e.zeit;
      var grund = document.createElement('span');
      grund.className = 'zahl';
      grund.textContent = e.art === 'kern' ? 'kern/' : e.art === 'css' ? 'eigen.css' : e.art === 'thema' ? T('w.ab.aussehen') : e.art === 'blatt' ? 'Arbeitsblatt'
        : (e.grund || '—');
      li.appendChild(zeit);
      li.appendChild(grund);
      li.addEventListener('click', function () { verlaufWaehlen(e.marke); });
      ul.appendChild(li);
    });
  }

  function verlaufWaehlen(marke) {
    verlaufWahl = marke;
    E('b-verlauf-zurueck').disabled = false;
    verlaufZeichnen(letzterVerlauf);
    HOST.verlaufUnterschied(marke).then(function (zeilen) {
      var k = E('verlaufdiff');
      k.innerHTML = '';
      if (!zeilen.length) { k.textContent = 'Kein Unterschied zum jetzigen Stand.'; return; }
      zeilen.forEach(function (z) {
        var d = document.createElement('div');
        d.className = z[0] === '+' ? 'dazu' : z[0] === '-' ? 'weg'
                    : z[0] === '@' ? 'stelle' : '';
        d.textContent = z;
        k.appendChild(d);
      });
    }).catch(function (e) { melden('Unterschied nicht lesbar: ' + e, 'schlecht'); });
  }

  function verlaufLaden() {
    if (!kannVerlauf()) return Promise.resolve();
    return HOST.verlauf().then(function (e) {
      letzterVerlauf = e;
      E('b-verlauf').hidden = false;
      verlaufZeichnen(e);
    }).catch(function (e) { melden('Verlauf nicht lesbar: ' + e, 'schlecht'); });
  }

  function verlauffeld(auf) {
    E('verlauffeld').hidden = !auf;
    if (auf) {
      verlaufWahl = null;
      E('b-verlauf-zurueck').disabled = true;
      E('verlaufdiff').textContent = 'Links einen Stand wählen.';
      verlaufLaden();
    }
  }

  function verlaufZurueck() {
    if (!verlaufWahl) return;
    // Wie kern/ aktualisieren: nie unter einer laufenden Frage (sicherheits-pruefer, 0.7.0)
    if (kiLaeuft) { melden('Erst, wenn die laufende Anfrage fertig ist.', 'warn'); return; }
    var thema = /-thema$/.test(verlaufWahl), kern = /-kern$/.test(verlaufWahl), css = /-css$/.test(verlaufWahl), blatt = /-blatt$/.test(verlaufWahl);
    HOST.verlaufZurueck(verlaufWahl).then(function (e) {
      letzterVerlauf = e;
      verlaufWahl = null;
      verlauffeld(false);
      melden((thema ? T('w.ab.aussehen_zurueck') : kern ? 'kern/ wiederhergestellt.' : css ? 'eigen.css wiederhergestellt.' : blatt ? 'Arbeitsblatt wiederhergestellt.'
        : 'Stand wiederhergestellt.') + ' Auch das lässt sich zurücknehmen.', 'gut');
      if (blatt) return blattOffen() ? blattAuf() : null;
      if (css) return cssLaden().then(vorschauLaden);
      if (thema) return themaLaden().then(vorschauLaden);
      if (!kern) return neuLesen().then(vorschauLaden);
      // kern/ und index.html geaendert: Stand neu fragen, Vorschau neu laden
      return (HOST.lage ? HOST.lage().then(function (l) {
        kernLageSetzen(l);
        kernHinweisZeigen();
        sendezeileSetzen();
      }) : Promise.resolve()).then(vorschauLaden);
    }).catch(function (e) { melden('Nicht wiederhergestellt: ' + (e.message || e), 'schlecht'); });
  }

  /* ------------------------------------------------------------ Schluessel */

  /* Der Schluessel geht nur in eine Richtung. Was eingetippt wurde, geht
     direkt aus dem Eingabefeld in den Aufruf; eine Variable, die ihn
     haelt, gibt es hier nicht. */

  function kannSchluessel() {
    return !!(HOST.schluesselStand && HOST.schluesselSetzen);
  }

  function schluesselStandZeigen(stand) {
    // Ein neuer oder entfernter Schluessel aendert, ob gesendet werden kann
    schluesselDa = !!stand.da;
    schluesselEndung = stand.da ? String(stand.endung || '') : '';
    if (kiStand && wegGewaehlt() === 'api' && kiStand.schluessel !== schluesselDa) kiLaden();
    var knopf = E('b-schluessel');
    knopf.hidden = false;
    // Nur die letzten vier Zeichen - mehr bekommt die Oberflaeche nie
    knopf.innerHTML = symbol('schluessel') + '<span></span>';
    knopf.querySelector('span').textContent =
      stand.da ? '••••' + (stand.endung || '') : T('w.js.chip.schluessel.fehlt');
    knopf.title = stand.da
      ? (stand.quelle === 'umgebung' ? T('w.js.chip.schluessel.umgebung') : T('w.js.chip.schluessel.da'))
      : T('w.js.chip.schluessel.ohne');
    kiWegSetzen();
    var text;
    if (stand.quelle === 'umgebung') {
      text = 'Aus der Umgebungsvariablen ' + stand.umgebungsname + ' (…' +
             stand.endung + '). Sie hat Vorrang — ein hier eingetragener ' +
             'Schlüssel bliebe ungenutzt, solange sie gesetzt ist.';
    } else if (stand.quelle === 'datei') {
      text = 'Hinterlegt (…' + stand.endung + ').';
    } else {
      text = 'Noch keiner hinterlegt. Ohne ihn funktioniert alles außer dem Chat.';
    }
    E('schluesselstand').textContent = text;
    E('schluesselablage').textContent = stand.ablage;
    E('b-schluessel-weg').disabled = !stand.datei_da;
  }

  function schluesselLaden() {
    if (!kannSchluessel()) return Promise.resolve();
    return HOST.schluesselStand().then(schluesselStandZeigen)
      .catch(function (e) { melden('Schlüsselstand nicht lesbar: ' + e, 'schlecht'); });
  }

  function schluesselfeld(auf) {
    E('schluesselfeld').hidden = !auf;
    if (auf) { E('schluesseleingabe').value = ''; E('schluesseleingabe').focus(); }
  }

  function schluesselSetzen() {
    var feld = E('schluesseleingabe');
    if (!feld.value.trim()) { melden('Nichts eingegeben.', 'schlecht'); return; }
    HOST.schluesselSetzen(feld.value).then(function (stand) {
      feld.value = '';
      schluesselStandZeigen(stand);
      melden(stand.warnung || 'Schlüssel eingetragen.', stand.warnung ? 'schlecht' : 'gut');
      if (!stand.warnung) schluesselfeld(false);
    }).catch(function (e) {
      feld.value = '';
      melden('Nicht eingetragen: ' + e, 'schlecht');
    });
  }

  /* ------------------------------------------------------------ Unterlagen */

  function kannUnterlagen() {
    return !!(HOST.unterlagenLesen && HOST.unterlagenSchreiben && HOST.waehlen);
  }

  function unterlagenLaden() {
    if (!kannUnterlagen()) return Promise.resolve();
    return HOST.unterlagenLesen().then(function (b) {
      bestand = b;
      zeichneUnterlagen();
    }).catch(function (e) { melden('Unterlagen nicht lesbar: ' + e, 'schlecht'); });
  }

  function unterlagenSetzen(neu, was) {
    return HOST.unterlagenSchreiben(neu).then(function (b) {
      bestand = b;
      zeichneUnterlagen();
      if (was) melden(was, 'gut');
    }).catch(function (e) { melden('Nicht gespeichert: ' + e, 'schlecht'); });
  }

  function alsEinstellungen() {
    return {
      unterlagen: bestand.unterlagen.map(function (u) {
        return { pfad: u.pfad, aktiv: u.aktiv };
      }),
      vorlagen: bestand.vorlagen.map(function (v) { return { pfad: v.pfad }; })
    };
  }

  /** Zeichen sagen niemandem etwas. Woerter schon. */
  function umfang(u) {
    if (!u.da) return 'fehlt';
    var woerter = Math.round(u.zeichen / 6);
    if (u.art === 'ordner') return u.dateien + ' Dateien · ' + zahl(woerter) + ' Wörter';
    return zahl(woerter) + ' Wörter';
  }

  function zeichneUnterlagen() {
    if (!bestand) return;
    E('material').hidden = false;

    var ul = E('unterlagenliste');
    ul.innerHTML = '';
    bestand.unterlagen.forEach(function (u, i) {
      var li = document.createElement('li');
      li.className = (u.aktiv ? '' : 'aus') + (u.da ? '' : ' fehlt');
      li.title = u.pfad;

      var haken = document.createElement('input');
      haken.type = 'checkbox';
      haken.checked = !!u.aktiv;
      haken.title = 'Mitschicken';
      haken.addEventListener('change', function () {
        var neu = alsEinstellungen();
        neu.unterlagen[i].aktiv = haken.checked;
        unterlagenSetzen(neu);
      });

      var name = document.createElement('span');
      name.className = 'stoffname';
      name.textContent = (u.art === 'ordner' ? '▾ ' : '') + u.name;

      var mass = document.createElement('span');
      mass.className = 'zahl';
      mass.textContent = umfang(u);

      var weg = document.createElement('button');
      weg.className = 'weg';
      weg.textContent = '✕';
      weg.title = 'Entfernen';
      weg.addEventListener('click', function () {
        var neu = alsEinstellungen();
        neu.unterlagen.splice(i, 1);
        unterlagenSetzen(neu, u.name + ' entfernt');
      });

      li.appendChild(haken);
      li.appendChild(name);
      li.appendChild(weg);
      li.appendChild(mass);
      ul.appendChild(li);
    });

    var vl = E('vorlagenliste');
    vl.innerHTML = '';
    bestand.vorlagen.forEach(function (v, i) {
      var li = document.createElement('li');
      li.className = v.da ? '' : 'fehlt';
      li.title = v.pfad;
      var name = document.createElement('span');
      name.className = 'stoffname';
      name.textContent = v.name;
      var mass = document.createElement('span');
      mass.className = 'zahl';
      mass.textContent = v.da ? 'Vortrag' : 'keine folien.js';
      var weg = document.createElement('button');
      weg.className = 'weg';
      weg.textContent = '✕';
      weg.title = 'Entfernen';
      weg.addEventListener('click', function () {
        var neu = alsEinstellungen();
        neu.vorlagen.splice(i, 1);
        unterlagenSetzen(neu, v.name + ' entfernt');
      });
      li.appendChild(document.createElement('span'));
      li.appendChild(name);
      li.appendChild(weg);
      li.appendChild(mass);
      vl.appendChild(li);
    });

    var aktiv = bestand.unterlagen.filter(function (u) { return u.aktiv && u.da; });
    E('materialsumme').textContent = bestand.unterlagen.length
      ? aktiv.length + ' von ' + bestand.unterlagen.length : '';
    E('materialhinweis').textContent = hinweisText();

    // Derselbe Stand in der Kopfleiste: was an ein Modell ginge
    var woerter = aktiv.reduce(function (s, u) { return s + Math.round(u.zeichen / 6); }, 0);
    E('k-unterlagen').hidden = false;
    E('k-unterlagen-text').textContent = aktiv.length +
      (aktiv.length === 1 ? ' Unterlage' : ' Unterlagen');
    E('k-unterlagen').title = aktiv.length
      ? aktiv.length + ' mit Haken, zusammen etwa ' + zahl(woerter) + ' Wörter — das ginge an ein Modell'
      : 'Keine Unterlage mit Haken — an ein Modell ginge nur die Folie';
  }

  function hinweisText() {
    var fehlend = bestand.unterlagen.filter(function (u) { return !u.da; }).length;
    if (fehlend) {
      return fehlend + (fehlend === 1 ? ' Unterlage ist' : ' Unterlagen sind') +
             ' nicht mehr am angegebenen Ort.';
    }
    if (!bestand.unterlagen.length) {
      return 'Material, aus dem der Vortrag entsteht.';
    }
    return 'Der Haken entscheidet, was an ein Modell ginge.';
  }

  function anhaengen(art) {
    HOST.waehlen(art).then(function (pfad) {
      if (!pfad) return;
      var neu = alsEinstellungen();
      if (neu.unterlagen.some(function (u) { return u.pfad === pfad; })) {
        melden('Das hängt schon dran.');
        return;
      }
      neu.unterlagen.push({ pfad: pfad, aktiv: true });
      unterlagenSetzen(neu, 'Angehängt: ' + pfad);
    }).catch(function (e) { melden('Auswahl nicht möglich: ' + e, 'schlecht'); });
  }

  function vorlageAnhaengen() {
    HOST.waehlen('ordner').then(function (pfad) {
      if (!pfad) return;
      var neu = alsEinstellungen();
      if (neu.vorlagen.some(function (v) { return v.pfad === pfad; })) {
        melden('Diese Vorlage ist schon verlinkt.');
        return;
      }
      neu.vorlagen.push({ pfad: pfad });
      unterlagenSetzen(neu, 'Vorlage verlinkt: ' + pfad);
    }).catch(function (e) { melden('Auswahl nicht möglich: ' + e, 'schlecht'); });
  }

  /* ------------------------------------------------------------------ Start */

  function neuLesen() {
    return HOST.lesen().then(function (text) {
      quelltext = text;
      folien = FQ.lesen(quelltext);
      zeichneListe();
      zeichneFelder();
      zettelSetzen();
      leerHinweis();
      sendezeileSetzen();
    }).catch(function (e) {
      melden('folien.js nicht lesbar: ' + e, 'schlecht');
    });
  }

  /** Ein neuer, leerer Vortrag: unten gleich der Chat, und das Feld sagt,
      was hineingehört. Einmal je Seite - wer danach den Sprechzettel
      wählt, bleibt dort. */
  var leerGezeigt = false;
  function leerHinweis() {
    var leer = vortragIstLeer() && kannBauen();
    E('chateingabe').placeholder = leer
      ? T('w.js.chat.leer.platzhalter')
      : T('w.js.chat.platzhalter');
    E('b-chat').textContent = leer ? T('w.js.chat.bauen') : T('w.js.chat.senden');
    // Einen eigenen Knopf „Ganzer Vortrag“ gibt es nicht mehr (Nutzer, 28.
    // November 2026: „verwirrend“): Ein neuer Vortrag entsteht ueber „+“ und
    // ist leer - dann baut Senden ihn ganz; sonst aendert Senden die Folie.
    var hinweis = E('chatverlauf').querySelector('p.leer:not(.geladen)');
    if (hinweis) {
      hinweis.textContent = leer
        ? T('w.ab.leer_neu')
        : T('w.ab.leer_folie');
    }
    if (leer && !leerGezeigt) {
      leerGezeigt = true;
      reiterWaehlen('chat');
      E('chateingabe').focus();
    }
  }

  function reiterWaehlen(name) {
    Array.prototype.forEach.call(document.querySelectorAll('.reiter'), function (r) {
      r.classList.toggle('an', r.dataset.seite === name);
    });
    Array.prototype.forEach.call(document.querySelectorAll('.seite'), function (s) {
      s.hidden = s.dataset.seite !== name;
    });
    document.body.classList.toggle('chatoffen', name === 'chat');
    document.body.classList.remove('untenzu');
    E('b-unten').textContent = '▾';
    untenLaden();
  }

  function untenUmschalten() {
    var zu = document.body.classList.toggle('untenzu');
    E('b-unten').textContent = zu ? '▴' : '▾';
    einpassen();
    griffStand();
  }

  /* ------------------------------------------------- Hoehe des Bands unten */

  /* Die Trennlinie zur Buehne laesst sich ziehen. Gemerkt je Reiter: Der
     Chat braucht fuer Karten mit Bild und Diff mehr Hoehe als der
     Sprechzettel. Nie so hoch, dass die Buehne verschwindet, nie so
     niedrig, dass vom Band nichts bleibt. Ohne gemerkte Hoehe gilt die
     Vorgabe aus werkstatt.css (--unten). Wie die Seitenleisten: eine
     Bequemlichkeit je Rechner - fehlt der Speicher, geht nichts kaputt. */

  var UNTEN_MIN = 90;            // wie min-height von #untenraum
  var BUEHNE_MIN = 180;          // so viel Buehne bleibt immer
  // Und so viel Hoehe behalten die Seitenleisten ueber dem Band: Bei
  // 248 px lag die Folienliste ganz unter dem Chat (Nutzer, 27.11.)
  var RAUM_MIN = 340;
  var UNTEN_SCHRITT = 16;

  function untenReiter() {
    return document.body.classList.contains('chatoffen') ? 'chat' : 'zettel';
  }

  function untenMax() {
    var kopf = E('leiste').getBoundingClientRect().height;
    var reiter = E('untenreiter').getBoundingClientRect().height;
    var unterBuehne = E('buehne').getBoundingClientRect().height - E('rahmen').getBoundingClientRect().height;
    return Math.max(UNTEN_MIN, Math.floor(Math.min(window.innerHeight - kopf - reiter - unterBuehne - BUEHNE_MIN,
                                                   window.innerHeight - kopf - reiter - RAUM_MIN)));
  }

  function untenHoehe() { return E('untenraum').getBoundingClientRect().height; }

  function untenBegrenzt(h) { return Math.round(Math.max(UNTEN_MIN, Math.min(untenMax(), h))); }

  /** Hoehe setzen (null: Vorgabe), optional merken. */
  function untenSetzen(h, merken) {
    var reiter = untenReiter();
    if (h === null) {
      document.body.style.removeProperty('--unten');
      // Die Vorgabe aus werkstatt.css (beim Chat bis 46 % der Hoehe) kann
      // auf einem kleinen Fenster ueber der Grenze liegen - dann die Grenze
      var max = untenMax();
      if (untenHoehe() > max + 0.5) document.body.style.setProperty('--unten', max + 'px');
    } else {
      h = untenBegrenzt(h);
      document.body.style.setProperty('--unten', h + 'px');
      // Die Grenze ist aus der bisherigen Anordnung geschaetzt - die kann
      // gerade nicht stimmen (Fenster eben verkleinert). Nachmessen und
      // nachregeln, bis die Buehne ihr Minimum hat.
      for (var i = 0; i < 3 && h > UNTEN_MIN; i++) {
        var fehlt = BUEHNE_MIN - E('rahmen').getBoundingClientRect().height;
        if (fehlt <= 0.5) break;
        h = Math.max(UNTEN_MIN, Math.floor(h - fehlt));
        document.body.style.setProperty('--unten', h + 'px');
      }
    }
    if (merken) {
      try {
        if (h === null) localStorage.removeItem('slidewright.unten.' + reiter);
        else localStorage.setItem('slidewright.unten.' + reiter, String(h));
      } catch (e) { /* egal */ }
    }
    einpassen();
    griffStand();
  }

  /** Die gemerkte Hoehe des aktiven Reiters - oder die Vorgabe. */
  function untenLaden() {
    var h = null;
    try { h = parseInt(localStorage.getItem('slidewright.unten.' + untenReiter()), 10); } catch (e) { /* egal */ }
    untenSetzen(isFinite(h) && h > 0 ? h : null, false);
  }

  /** Was ein Bildschirmleser ueber die Trennlinie erfahren soll. */
  function griffStand() {
    var g = E('untengriff');
    var zu = document.body.classList.contains('untenzu');
    g.setAttribute('aria-valuemin', UNTEN_MIN);
    g.setAttribute('aria-valuemax', untenMax());
    g.setAttribute('aria-valuenow', zu ? 0 : Math.round(untenHoehe()));
  }

  function untenAufklappen() {
    if (!document.body.classList.contains('untenzu')) return;
    document.body.classList.remove('untenzu');
    E('b-unten').textContent = '▾';
  }

  (function () {
    var g = E('untengriff');
    var start = null;          // {y, hoehe, id}
    var plan = null;
    g.addEventListener('pointerdown', function (ev) {
      if (ev.button !== 0) return;
      ev.preventDefault();
      untenAufklappen();
      start = { y: ev.clientY, hoehe: untenHoehe(), id: ev.pointerId };
      try { g.setPointerCapture(ev.pointerId); } catch (e) { /* aeltere Browser */ }
      document.body.classList.add('ziehen');
    });
    g.addEventListener('pointermove', function (ev) {
      if (!start) return;
      var h = start.hoehe + (start.y - ev.clientY);
      // Ein Bild je Frame genuegt - einpassen() misst und skaliert
      if (plan) cancelAnimationFrame(plan);
      plan = requestAnimationFrame(function () { plan = null; untenSetzen(h, false); });
    });
    function ende(ev) {
      if (!start) return;
      if (plan) { cancelAnimationFrame(plan); plan = null; }
      untenSetzen(start.hoehe + (start.y - ev.clientY), true);
      start = null;
      document.body.classList.remove('ziehen');
    }
    g.addEventListener('pointerup', ende);
    g.addEventListener('pointercancel', ende);
    g.addEventListener('dblclick', function () { untenAufklappen(); untenSetzen(null, true); });
    g.addEventListener('keydown', function (ev) {
      var schritt = ev.shiftKey ? UNTEN_SCHRITT * 4 : UNTEN_SCHRITT;
      var h = null;
      if (ev.key === 'ArrowUp') h = untenHoehe() + schritt;
      else if (ev.key === 'ArrowDown') h = untenHoehe() - schritt;
      else if (ev.key === 'Home') h = UNTEN_MIN;
      else if (ev.key === 'End') h = untenMax();
      else if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); untenUmschalten(); return; }
      else return;
      ev.preventDefault();
      untenAufklappen();
      untenSetzen(h, true);
    });
    // Wird das Fenster kleiner, darf das Band die Buehne nicht verdraengen
    window.addEventListener('resize', function () {
      var gesetzt = document.body.style.getPropertyValue('--unten');
      if (gesetzt) untenSetzen(parseInt(gesetzt, 10), false);
      else griffStand();
    });
  })();

  if (typeof HOST === 'undefined') {
    document.body.innerHTML = '<p style="padding:40px;font-family:sans-serif">' +
      'Kein Gehäuse geladen. Diese Oberfläche braucht ein host.js.</p>';
    return;
  }

  /* ------------------------------------------------------------- Bedienung */

  E('b-wahl').addEventListener('click', function () {
    if (fernsteuerung === 'fehlt') { melden(OHNE_FERN, 'warn'); return; }
    wahlAn = !wahlAn;
    E('b-wahl').classList.toggle('an', wahlAn);
    gewaehlt = null;
    auswahlZeigen(null, false);
    anVorschau({ sw: 'wahlmodus', an: wahlAn });
    melden(wahlAn
      ? 'Zeigen hebt hervor, Klicken wählt aus.'
      : 'Wahlmodus aus.');
  });

  E('auswahltextfeld').addEventListener('input', function () {
    speicherstand(T('w.js.ungespeichert'), 'offen');
    clearTimeout(speicherUhr);
    speicherUhr = setTimeout(auswahlSchreiben, 800);
  });
  E('auswahltextfeld').addEventListener('keydown', function (ev) {
    if (ev.key === 'Enter' && (ev.ctrlKey || ev.metaKey)) {
      ev.preventDefault(); clearTimeout(speicherUhr); auswahlSchreiben();
    }
  });
  E('b-auswahl-ki').addEventListener('click', function () {
    reiterWaehlen('chat');
    E('chateingabe').focus();
  });

  // Die Leiste an der Auswahl fuehrt auf dieselben zwei Wege wie die
  // rechte Spalte - es gibt keinen dritten.
  E('b-wahl-text').addEventListener('click', function () {
    if (!auswahlAenderbar()) return;
    leisteSetzen('rechts', false);
    E('a-auswahl').open = true;
    var feld = auswahlText ? E('auswahltextfeld')
      : E('auswahlstuecke').querySelector('textarea:not([readonly])');
    feld.focus();
    feld.select();
  });
  E('b-wahl-weg').addEventListener('click', auswahlEntfernen);
  E('b-zieh-ja').addEventListener('click', function () {
    var z = ziehOffen;
    ziehFrageZu();
    if (z && z.nr === jetzt) elementVerschieben(z.von, z.nach, z.wo, z.nr);
  });
  E('b-zieh-nein').addEventListener('click', ziehFrageZu);
  E('ziehfrage').addEventListener('keydown', function (ev) {
    if (ev.key === 'Escape') { ev.stopPropagation(); ziehFrageZu(); }
  });
  E('b-wahl-hoch').addEventListener('click', function () {
    if (gewaehlt && gewaehlt.vorher) elementVerschieben(gewaehlt.merkmal, gewaehlt.vorher, 'davor', gewaehlt.folie - 1);
  });
  E('b-wahl-runter').addEventListener('click', function () {
    if (gewaehlt && gewaehlt.nachher) elementVerschieben(gewaehlt.merkmal, gewaehlt.nachher, 'danach', gewaehlt.folie - 1);
  });
  E('b-wahl-ki').addEventListener('click', function () {
    reiterWaehlen('chat');
    E('chateingabe').focus();
  });
  E('b-wahl-los').addEventListener('click', auswahlLoesen);

  E('zetteleingabe').addEventListener('input', function () {
    clearTimeout(zettelUhr);
    zettelUhr = setTimeout(zettelGeaendert, 250);
  });
  E('zetteleingabe').addEventListener('keydown', function (ev) {
    if (ev.key === 'Enter' && (ev.ctrlKey || ev.metaKey)) {
      ev.preventDefault(); clearTimeout(zettelUhr); zettelGeaendert(); jetztSpeichern();
    }
    if (ev.key === 'Escape') {
      ev.preventDefault(); clearTimeout(zettelUhr); zettelGeaendert(); zettelfeldSetzen(false);
    }
  });
  E('b-zettel').addEventListener('click', function () { zettelfeldSetzen(E('zettelfeld').hidden); });
  E('b-zettel-zu').addEventListener('click', function () { clearTimeout(zettelUhr); zettelGeaendert(); zettelfeldSetzen(false); });

  Array.prototype.forEach.call(document.querySelectorAll('.reiter'), function (r) {
    r.addEventListener('click', function () { reiterWaehlen(r.dataset.seite); });
  });
  E('b-unten').addEventListener('click', untenUmschalten);

  E('b-chat').addEventListener('click', chatSenden);
  E('b-folie-neu').addEventListener('click', folieNeu);
  if (E('schaufenster') && window.BAUTEIL && typeof BAUTEIL.beispiel === 'function') {
    ['b-bauteile', 'b-folie-bauteil'].forEach(function (id) {
      if (!E(id)) return;
      E(id).hidden = false;
      E(id).addEventListener('click', function () {
        if (schaufensterOffen()) schaufensterZu(); else schaufensterAuf();
      });
    });
    E('b-sf-zu').addEventListener('click', schaufensterZu);
    E('b-sf-einfuegen').addEventListener('click', function () { if (sfName) folieMitBauteil(sfName); });
    E('schaufenster').addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { e.stopPropagation(); schaufensterZu(); E('b-bauteile').focus(); return; }
      var k = e.target.closest && e.target.closest('#sf-liste button');
      if (!k || (e.key !== 'ArrowDown' && e.key !== 'ArrowUp')) return;
      e.preventDefault();
      var n = e.key === 'ArrowDown' ? k.nextElementSibling : k.previousElementSibling;
      if (n) { n.focus(); schaufensterZeigen(n.dataset.bauteil); }
    });
  }
  E('chateingabe').addEventListener('input', sendezeileSetzen);
  E('chateingabe').addEventListener('keydown', function (ev) {
    if (ev.key === 'Enter' && !ev.shiftKey) { ev.preventDefault(); chatSenden(); return; }
    if ((ev.key === 'ArrowUp' || ev.key === 'ArrowDown') && !ev.shiftKey && !ev.altKey && !ev.ctrlKey && !ev.metaKey &&
        eingabeBlaettern(E('chateingabe'), ev.key === 'ArrowUp')) ev.preventDefault();
  });
  E('b-chatauswahl-weg').addEventListener('click', auswahlLoesen);

  E('b-verlauf').addEventListener('click', function () { verlauffeld(true); });
  E('b-export').addEventListener('click', exportieren);
  E('b-verlauf-zu').addEventListener('click', function () { verlauffeld(false); });
  E('b-verlauf-zurueck').addEventListener('click', verlaufZurueck);
  E('verlauffeld').addEventListener('click', function (ev) {
    if (ev.target === E('verlauffeld')) verlauffeld(false);
  });

  E('b-schluessel').addEventListener('click', function () {
    if ((kannAbo() || kannCodex() || kannAgy()) && wegGewaehlt() !== 'api') wegWechseln('api');
    else schluesselfeld(true);
  });
  E('b-codex').addEventListener('click', function () {
    if (wegGewaehlt() !== 'codex') wegWechseln('codex');
    else verbindungsfeld(true);
  });
  E('b-agy').addEventListener('click', function () {
    if (wegGewaehlt() !== 'agy') wegWechseln('agy');
    else verbindungsfeld(true);
  });
  E('b-abo').addEventListener('click', function () {
    if (wegGewaehlt() !== 'abo') wegWechseln('abo');
    else abofeld(true);
  });
  E('b-abo-anmelden').addEventListener('click', function () { aboTun('anmelden'); });
  E('b-abo-abmelden').addEventListener('click', function () { aboTun('abmelden'); });
  E('b-abo-zu').addEventListener('click', function () { abofeld(false); });
  E('abofeld').addEventListener('click', function (ev) {
    if (ev.target === E('abofeld')) abofeld(false);
  });
  E('abofeld').addEventListener('keydown', function (ev) {
    if (ev.key === 'Escape') abofeld(false);
  });
  E('b-schluessel-zu').addEventListener('click', function () { schluesselfeld(false); });
  E('b-schluessel-setzen').addEventListener('click', schluesselSetzen);
  E('b-schluessel-weg').addEventListener('click', function () {
    HOST.schluesselLoeschen().then(function (stand) {
      schluesselStandZeigen(stand);
      melden('Schlüssel entfernt.', 'gut');
    }).catch(function (e) { melden('Nicht entfernt: ' + e, 'schlecht'); });
  });
  E('schluesseleingabe').addEventListener('keydown', function (ev) {
    if (ev.key === 'Enter') { ev.preventDefault(); schluesselSetzen(); }
    if (ev.key === 'Escape') schluesselfeld(false);
  });
  E('schluesselfeld').addEventListener('click', function (ev) {
    if (ev.target === E('schluesselfeld')) schluesselfeld(false);
  });

  E('b-ordner').addEventListener('click', function () { anhaengen('ordner'); });
  E('b-datei').addEventListener('click', function () { anhaengen('datei'); });
  E('b-vorlage').addEventListener('click', vorlageAnhaengen);

  E('b-neu').addEventListener('click', function () {
    neuLesen().then(unterlagenLaden).then(vorschauLaden);
  });
  E('b-weiter').addEventListener('click', function () { anVorschau({ sw: 'weiter' }); });
  E('b-zurueck').addEventListener('click', function () { anVorschau({ sw: 'zurueck' }); });

  E('b-links-zu').addEventListener('click', function () { leisteSetzen('links', true); });
  E('b-links-auf').addEventListener('click', function () { leisteSetzen('links', false); });
  E('b-rechts-zu').addEventListener('click', function () { leisteSetzen('rechts', true); });
  E('b-rechts-auf').addEventListener('click', function () { leisteSetzen('rechts', false); });

  // Der Chip fuehrt zu den Unterlagen - auch wenn die linke Leiste zu ist
  E('k-unterlagen').addEventListener('click', function () {
    leisteSetzen('links', false);
    E('material').scrollIntoView({ block: 'nearest' });
  });

  /* -------------------------------------------------------- Arbeitsblatt */

  /* Ein Arbeitsblatt zum Vortrag (Nutzer, 29. November 2026; entworfen vom
     architekt). Die Ansicht liegt ueber der Buehne wie die Bauteile; solange
     sie offen ist, fragt der Chat nach dem Blatt statt nach der Folie. Das
     Blatt ist Daten (blatt.js), gesetzt vom Renderer aus kern/arbeitsblatt.js
     der Werkstatt - in einem Rahmen ohne Skripte (sandbox allow-same-origin),
     den nur die Werkstatt fuellt. Geschrieben wird erst nach dem Klick,
     ueber /api/blatt, mit dem alten Stand im Verlauf (Regel 7). */

  var blattStand = null;          // {text, summe, fehler} - was auf der Platte steht
  var blattFassung = 'blatt';     // 'blatt' | 'loesung'
  var blattGezeigt = null;        // das Objekt in der Ansicht
  var blattVorschlag = false;     // ist es ein Vorschlag (noch nicht geschrieben)?
  function blattRunden() { return kiBisher.filter(function (r) { return r.art === 'blatt'; }); }

  /** Die rohe Antwort eines Blatts, wenn sie sich noch pruefen liesse. */
  function blattRoh(antwort) {
    if (!antwort || typeof antwort !== 'object' || typeof antwort.blatt !== 'string' || !antwort.blatt) return null;
    try {
      var s = JSON.stringify(antwort);
      return s.length <= ROH_MAX ? s : null;
    } catch (e) { return null; }
  }
  var readmeText = '';

  var BLATT_SEITE = '<!doctype html><html lang="de"><head><meta charset="utf-8">' +
    '<link rel="stylesheet" href="/kern/arbeitsblatt.css"></head><body><main id="blatt"></main></body></html>';

  function kannBlatt() {
    return !!(HOST.blatt && HOST.blattSchreiben && typeof BLATT !== 'undefined' && typeof BLATTKI !== 'undefined' &&
              kannKi());
  }

  function blattOffen() { return !E('blattansicht').hidden; }

  function blattLaden() {
    var readme = HOST.readmeLesen ? HOST.readmeLesen().catch(function () { return ''; }) : Promise.resolve('');
    return Promise.all([HOST.blatt(), readme]).then(function (x) {
      blattStand = x[0] || { text: '', summe: '', fehler: '' };
      readmeText = typeof x[1] === 'string' ? x[1] : '';
      return blattStand;
    });
  }

  /** Setzt obj in den Rahmen der Ansicht. Liefert den Befund der Loesungsfassung
      (sie ist die vollere) - gezeigt wird die gewaehlte. */
  function blattSetzen(obj) {
    var f = E('bl-rahmen');
    return new Promise(function (fertig) {
      f.onload = function () {
        f.onload = null;
        var doc = f.contentDocument;
        var w = doc && doc.getElementById('blatt');
        if (!w) { fertig({ seiten: 0, ueberlauf: [], zuViel: [], fehler: ['Die Ansicht lässt sich nicht setzen.'] }); return; }
        var befund = BLATT.rendern(w, obj, { loesung: true });
        if (blattFassung !== 'loesung') {
          var b2 = BLATT.rendern(w, obj, { loesung: false });
          befund.ueberlauf = befund.ueberlauf.concat(b2.ueberlauf.filter(function (n) { return befund.ueberlauf.indexOf(n) < 0; }));
          befund.seitenBlatt = b2.seiten;
        }
        var breite = f.clientWidth || 800;
        doc.body.style.zoom = String(Math.min(1, Math.max(0.4, (breite - 24) / 820)));
        blattQuellenVerlinken(doc);
        fertig(befund);
      };
      f.srcdoc = BLATT_SEITE;
    });
  }

  function befundText(b) {
    var t = [];
    if (b.fehler && b.fehler.length) t.push(b.fehler.join('; '));
    t.push(T('w.ab.seiten', { n: b.seiten }));
    if (b.ueberlauf.length) t.push('läuft über: Aufgabe ' + b.ueberlauf.join(', ') + ' ist größer als eine Seite');
    if (b.zuViel.length) t.push('Lösung passt nicht in die Zeilen: Aufgabe ' + b.zuViel.join(', '));
    return t.join(' · ');
  }

  function blattZeigen(obj, vorschlag) {
    blattGezeigt = obj;
    blattVorschlag = !!(obj && vorschlag);
    var fehler = !vorschlag && blattStand && blattStand.fehler;
    E('bl-leer').hidden = !!obj || !!fehler;
    E('bl-rahmen').hidden = !obj;
    E('bl-vorschlagzeile').hidden = !blattVorschlag;
    E('b-bl-veroeffentlichen').disabled = !(blattStand && blattStand.text && !blattStand.fehler);
    E('bl-stand').textContent = fehler ? 'blatt.js lässt sich nicht lesen: ' + fehler : '';
    if (!obj) return Promise.resolve(null);
    return blattSetzen(obj).then(function (b) {
      if (!fehler) E('bl-stand').textContent = (blattVorschlag ? T('w.ab.vorschlag_vor') : '') + befundText(b);
      return b;
    });
  }

  function blattAuf() {
    if (!kannBlatt()) return;
    E('schaufenster').hidden = true;
    E('dateiansicht').hidden = true;
    E('blattansicht').hidden = false;
    E('b-blatt').setAttribute('aria-expanded', 'true');
    ansichtGesetzt('blatt');
    sendezeileSetzen();
    return blattLaden().then(function () {
      return blattZeigen(BLATTKI.lesen(blattStand.text), false);
    }).catch(function (e) { melden('Das Arbeitsblatt lässt sich nicht laden: ' + e, 'schlecht'); });
  }

  function blattZu() {
    E('blattansicht').hidden = true;
    E('b-blatt').setAttribute('aria-expanded', 'false');
    if (ansichtAktiv === 'blatt') ansichtGesetzt('folien');
    sendezeileSetzen();
  }

  function blattFassungSetzen(f) {
    blattFassung = f;
    E('b-bl-blatt').setAttribute('aria-pressed', String(f === 'blatt'));
    E('b-bl-loesung').setAttribute('aria-pressed', String(f === 'loesung'));
    if (blattGezeigt) {
      var doc = E('bl-rahmen').contentDocument;
      var w = doc && doc.getElementById('blatt');
      if (w) BLATT.rendern(w, blattGezeigt, { loesung: f === 'loesung' });
    }
  }

  // Die blatt.js anderer Vortraege im Projekt (aus lage()): Vorbilder
  var blattVorbilder = [];
  // „Hinweise einarbeiten“: gehen mit der naechsten Anfrage als Material mit
  var pruefHinweiseOffen = null;

  function blattAnfrage(text) {
    return BLATTKI.anfrageBauen({
      vorbilder: praesentieren ? [] : blattVorbilder,
      pruefhinweise: pruefHinweiseOffen,
      quelltext: quelltext, readme: readmeText, wunsch: text,
      blatt: blattStand ? blattStand.text : '',
      vorschlag: blattVorschlag && blattGezeigt ? blattGezeigt : null,
      lesen: lesenAn() && !praesentieren, ablage: ablagePfad,
      quellen: praesentieren ? [] : quellen,
      vortrag: projektName || '', bisher: blattRunden(), probieren: kannProbieren(),
      pruefen: !praesentieren
    });
  }

  /** Nach dem Entwurf: eine zweite, kurze Anfrage prueft ihn gegen die
      Quellen (Schritt 6, 1. Dezember 2026). Laeuft in der Karte, haelt das
      Uebernehmen nicht auf; ihre Hinweise lassen sich einarbeiten - nur auf
      Klick, gesendet wird erst nach dem Blick auf die Sendezeile. */
  function blattPruefen(k, obj, runde, ziel) {
    if (!kannKi() || !lesenAn() || praesentieren || !BLATTKI.pruefAnfrageBauen) return null;
    if (ziel && (kiStand.ziel || kiStand.modell) !== ziel) {
      k.appendChild(el('div', 'befund warn', 'Nicht gegen die Quellen geprüft: Der Weg zum Modell wurde inzwischen ' +
                                              'umgestellt - angekündigt war der vorige.'));
      return null;
    }
    var anfrage = BLATTKI.pruefAnfrageBauen({ blatt: obj, quelltext: quelltext, quellen: quellen, lesen: true,
                                              vortrag: projektName || '' });
    var box = k.appendChild(el('div', 'pruefung'));
    var kopf = box.appendChild(el('div', 'befund', 'Wird gegen die Quellen geprüft … (' + zahl(anfrage.zeichen) +
                                                    ' Zeichen gesendet, darf im Projekt lesen)'));
    var warte = box.appendChild(el('div', 'wartet'));
    var handle = {
      anhalten: function () {
        var s = warte.querySelector('.stopp');
        if (s && !s.disabled) s.click();
      }
    };
    modellFragen(anfrage, warte).then(function (r) {
      warte.remove();
      if (runde && r.gelesen && r.gelesen.length) { runde.pruefGelesen = r.gelesen.slice(0, 200); chatSpeichern(); }
      if (!r.ok) {
        kopf.textContent = 'Prüfung nicht möglich: ' + (r.fehler || 'unbekannter Fehler');
        kopf.className = 'befund warn';
        return;
      }
      if (r.gelesen && r.gelesen.length) box.insertBefore(leselisteKarte(r.gelesen), kopf.nextSibling);
      var p = BLATTKI.pruefAntwortPruefen(r.antwort, obj);
      if (p.fehler) { kopf.textContent = p.fehler; kopf.className = 'befund warn'; return; }
      protokoll('ansicht', { was: 'blatt_pruefung_' + p.urteil });
      if (p.urteil === 'gut') {
        kopf.textContent = T('w.ab.geprueft_gut');
        kopf.className = 'befund gut';
        if (runde) { runde.pruefung = T('w.ab.geprueft_gut'); chatSpeichern(); }
        return;
      }
      kopf.textContent = T('w.ab.geprueft_hinweise', { n: p.hinweise.length });
      kopf.className = 'befund warn';
      var ul = box.appendChild(el('ul', 'pruefhinweise'));
      p.hinweise.forEach(function (h) {
        ul.appendChild(el('li', '', (h.aufgabe ? 'Aufgabe ' + h.aufgabe + ': ' : '') + h.text));
      });
      var knopf = box.appendChild(el('button', 'klein', 'Hinweise einarbeiten'));
      knopf.title = 'Die Hinweise gehen mit der nächsten Anfrage als Material mit - gesendet wird erst mit Senden';
      knopf.addEventListener('click', function () {
        // Als Material, nicht als Wunsch: Die Pruefung hat Projektdateien
        // gelesen, ein Hinweis kann daraus stammen (sicherheits-pruefer 0.11.0, N5)
        pruefHinweiseOffen = p.hinweise.map(function (h) {
          return (h.aufgabe ? 'Aufgabe ' + h.aufgabe + ': ' : '') + h.text;
        });
        E('chateingabe').value = 'Arbeite die Hinweise der Prüfung in das angezeigte Blatt ein.';
        E('chateingabe').dispatchEvent(new Event('input'));
        E('chateingabe').focus();
      });
      if (runde) {
        runde.pruefung = 'Gegen die Quellen geprüft: ' + p.hinweise.length + ' Hinweis' + (p.hinweise.length === 1 ? '' : 'e');
        chatSpeichern();
      }
    }).catch(function (e) {
      warte.remove();
      kopf.textContent = 'Prüfung nicht möglich: ' + (e.message || e);
      kopf.className = 'befund warn';
    });
    return handle;
  }

  function blattSenden(text) {
    var hindernis = kiHindernis();
    chatSagen('ich', T('w.ab.vor_blatt') + text);
    E('chateingabe').value = '';
    if (hindernis) { chatSagen('es', hindernis); sendezeileSetzen(); return; }
    var anfrage;
    try { anfrage = blattAnfrage(text); }
    catch (e) { chatSagen('es', String(e.message || e)); return; }
    sendezeileAus(anfrage, true);
    // Die Pruefung danach laeuft nur ueber den Weg, den die Zeile genannt hat
    var zielBeimSenden = kiStand.ziel || kiStand.modell;
    // Hinweise der Pruefung gingen jetzt mit - danach nicht noch einmal
    pruefHinweiseOffen = null;
    // Ein abgelehnter Vorschlag geht genau einmal mit (wie bei Folien)
    kiBisher.forEach(function (x) { if (x.art === 'blatt') delete x.vorschlag; });
    // Gegen diesen Stand wird geschrieben - aendert sich blatt.js inzwischen, sagt der Dienst 409
    var stand = { text: blattStand ? blattStand.text : '', summe: blattStand ? blattStand.summe : '' };
    var warte = chatSagen('es', kiStand.modell + ' denkt nach … (Arbeitsblatt, ' + zahl(anfrage.zeichen) + ' Zeichen gesendet)');
    warte.classList.add('wartet');
    eingabeMerken(text);
    laeuftSetzen(true);
    kiWegSetzen();
    modellFragen(anfrage, warte)
      .then(function (r) {
        warte.remove();
        if (!r.ok) {
          var f = chatSagen('es', r.fehler || 'Unbekannter Fehler.');
          f.classList.add('fehler');
          kiFehlerFolgen(r);
          if (r.gelesen && r.gelesen.length) f.appendChild(leselisteKarte(r.gelesen));
          return;
        }
        var g = BLATTKI.antwortPruefen(r.antwort, { blatt: stand.text, gelesen: r.gelesen || [] });
        var runde = { art: 'blatt', folieNr: -1, wunsch: text, antwort: g.antwort || '', ergebnis: blattErgebnis(g),
                      zeit: jetztText(), gelesen: r.gelesen || [], roh: blattRoh(r.antwort) };
        kiBisher.push(runde);
        if (kiBisher.length > CHAT_MAX) kiBisher.shift();
        chatSpeichern();
        blattKarte(g, r, stand, runde, false, anfrage.nachher ? { ziel: zielBeimSenden } : null);
      })
      .catch(function (e) {
        warte.remove();
        chatSagen('es', 'Das Gehäuse antwortet nicht: ' + e).classList.add('fehler');
      })
      .then(function () {
        laeuftSetzen(false);
        kiWegSetzen();
        sendezeileSetzen();
      });
  }

  function blattErgebnis(g) {
    return g.fehler ? 'abgelehnt: ' + g.fehler : g.aendert ? 'vorgeschlagen' : 'nichts geändert';
  }

  /** Eine aufgehobene Antwort zum Blatt gegen den Stand von jetzt pruefen -
      ohne Anfrage, ohne Token (wie neuPruefen fuer Folien). */
  function blattNeuPruefen(runde, r) {
    if (!kannBlatt()) return;
    var roh = rohLesen(runde.roh);
    if (!roh) { melden('Von dieser Antwort ist nichts aufgehoben.', 'schlecht'); return; }
    if (kiLaeuft) { melden('Erst, wenn die laufende Anfrage fertig ist.', 'warn'); return; }
    protokoll('klick', { id: 'neu-pruefen' });
    blattLaden().then(function () {
      var stand = { text: blattStand.text || '', summe: blattStand.summe || '' };
      var g = BLATTKI.antwortPruefen(roh, { blatt: stand.text, gelesen: (r && r.gelesen) || runde.gelesen || [] });
      runde.ergebnis = blattErgebnis(g);
      chatSpeichern();
      blattKarte(g, { gelesen: [] }, stand, runde, true);
    }).catch(function (e) { melden('Das Arbeitsblatt lässt sich nicht laden: ' + e, 'schlecht'); });
  }

  /** Das Modell bessert sein abgelehntes Blatt aus: der Vorschlag geht einmal
      ueber <bisher-K> mit. Nicht selbst senden - die Sendezeile zeigt erst,
      was mitgeht (Regel 6). */
  function blattKorrigierenLassen(runde) {
    if (kiLaeuft || !kannBlatt()) return;
    var roh = rohLesen(runde.roh);
    runde.vorschlag = roh && typeof roh.blatt === 'string' ? roh.blatt : '';
    if (!blattOffen()) blattAuf();
    E('chateingabe').value = 'Dein letztes Arbeitsblatt wurde abgelehnt (Grund unter Ergebnis). ' +
      'Bessere es aus, statt neu anzufangen.';
    sendezeileSetzen();
    E('chateingabe').focus();
  }

  // Die Aufgabentypen nennt werkstatt/ki/blatt.js mit ihren Namen im Format
  // („(zuordnen + luecken)“) - in einer anderen Sprache beim Anzeigen uebersetzt
  function typenText(text) {
    if (window.SPRACHE === 'de' || !window.SPRACHE) return text;
    return String(text).replace(/\(([a-z +]+)\)$/, function (alles, innen) {
      return '(' + innen.split(' + ').map(function (w) { return T.hat('w.typ.' + w) ? T('w.typ.' + w) : w; }).join(' + ') + ')';
    });
  }

  function blattKarte(g, r, stand, runde, neuGeprueft, pruefen) {
    var k = el('div', 'nachricht karte-ki karte-blatt');
    k.appendChild(el('div', 'wer', g.aendert && !g.fehler ? (stand.text ? T('w.ab.blatt_vorschlag') : T('w.ab.blatt_neu'))
                                                       : 'Slidewright'));
    if (r && r.gelesen && r.gelesen.length) k.appendChild(leselisteKarte(r.gelesen));
    if (g.antwort) k.appendChild(el('div', 'text', g.antwort));
    if (neuGeprueft) k.appendChild(el('div', 'befund', 'Neu geprüft gegen den Stand von jetzt — ohne neue Anfrage.'));
    E('chatverlauf').appendChild(k);
    E('chatverlauf').scrollTop = E('chatverlauf').scrollHeight;
    protokoll('karte', { ergebnis: g.fehler ? 'abgelehnt' : g.aendert ? 'vorschlag' : 'nichts', aenderung: 'blatt' });
    if (g.fehler) {
      k.appendChild(el('div', 'befund schlecht', 'Nicht übernommen, weil: ' + g.fehler));
      if (runde) nachpruefKnoepfe(k, runde, r, true);
      return;
    }
    if (!g.aendert) return;
    var befund = k.appendChild(el('div', 'befund', 'Wird gesetzt …'));
    var liste = k.appendChild(el('pre', 'kidiff'));
    g.aufgaben.forEach(function (z) {
      liste.appendChild(el('div', z.art === '+' ? 'dazu' : z.art === '-' ? 'weg' : '',
                           (z.art === '~' ? '~ ' : z.art + ' ') + typenText(z.text) + (z.art === '~' ? T('w.ab.geaendert') : '')));
    });
    g.hinweise.forEach(function (h) { k.appendChild(el('div', 'befund warn', h)); });
    var mehr = k.appendChild(el('details', 'bildbox'));
    mehr.appendChild(el('summary', '', T('w.ab.blatt_zeilen')));
    var diff = mehr.appendChild(el('pre', 'kidiff'));
    g.diff.forEach(function (z, i) {
      var nah = g.diff.slice(Math.max(0, i - 2), i + 3).some(function (x) { return x.art !== ' '; });
      if (z.art === ' ' && !nah) return;
      diff.appendChild(el('div', z.art === '+' ? 'dazu' : z.art === '-' ? 'weg' : '', z.art + ' ' + z.text));
    });
    var knoepfe = k.appendChild(el('div', 'knoepfe'));
    var ansehen = knoepfe.appendChild(el('button', '', T('w.ab.ansehen')));
    var ja = knoepfe.appendChild(el('button', 'speichern', T('w.ab.uebernehmen')));
    var nein = knoepfe.appendChild(el('button', '', T('w.ab.verwerfen')));
    ja.disabled = true;
    var erledigt = function (text, art) {
      knoepfe.innerHTML = '';
      knoepfe.appendChild(el('span', 'erledigt ' + (art || ''), text));
    };
    var zeigen = function () {
      if (!blattOffen()) {
        E('schaufenster').hidden = true;
        E('dateiansicht').hidden = true;
        E('blattansicht').hidden = false;
        E('b-blatt').setAttribute('aria-expanded', 'true');
        ansichtGesetzt('blatt');
      }
      return blattZeigen(g.obj, true);
    };
    // Erst setzen und messen, dann darf uebernommen werden
    // Nur, was die Sendezeile angekuendigt hat - und nie bei „Neu pruefen“
    // (ohne neue Anfrage) (sicherheits-pruefer 0.11.0, N3)
    var pruefung = !neuGeprueft && pruefen ? blattPruefen(k, g.obj, runde, pruefen.ziel) : null;
    zeigen().then(function (b) {
      if (!b) return;
      befund.textContent = befundText(b);
      var schlimm = (b.fehler && b.fehler.length) || b.ueberlauf.length;
      befund.className = 'befund ' + (schlimm ? 'schlecht' : b.zuViel.length ? 'warn' : 'gut');
      ja.disabled = !!schlimm;
      if (schlimm) ja.title = 'Erst, wenn das Blatt auf seine Seiten passt.';
    });
    ansehen.addEventListener('click', zeigen);
    nein.addEventListener('click', function () {
      // Eine laufende Pruefung eines verworfenen Vorschlags kostet nur noch
      if (pruefung) pruefung.anhalten();
      if (runde) { runde.ergebnis = 'verworfen'; chatSpeichern(); }
      protokoll('karte', { ergebnis: 'verworfen', aenderung: 'blatt' });
      erledigt('Verworfen.');
      if (blattVorschlag && blattGezeigt === g.obj) blattZeigen(BLATTKI.lesen(blattStand ? blattStand.text : ''), false);
    });
    ja.addEventListener('click', function () {
      if (kiLaeuft) { melden('Erst, wenn die laufende Anfrage fertig ist.', 'warn'); return; }
      // Ein Blatt der Fassung 2 braucht das neue kern/ - sonst bliebe blatt.html weiss
      if (kernStand === 'veraltet') {
        melden('Erst links „kern/ aktualisieren“ - das Blatt braucht den neuen Renderer und die Bauteile.', 'warn');
        return;
      }
      ja.disabled = true;
      HOST.blattSchreiben(g.neuText, stand.summe).then(function (d) {
        if (runde) { runde.ergebnis = 'übernommen'; chatSpeichern(); }
        protokoll('karte', { ergebnis: 'uebernommen', aenderung: 'blatt' });
        erledigt(d.html_angelegt ? 'Übernommen — blatt.js und blatt.html liegen im Vortragsordner.' : 'Übernommen.', 'gut');
        return blattLaden().then(function () { return blattZeigen(BLATTKI.lesen(blattStand.text), false); });
      }).catch(function (e) {
        ja.disabled = false;
        melden('Nicht geschrieben: ' + String(e.message || e).replace(/^Error: /, ''), 'schlecht');
      });
    });
  }

  function blattVeroeffentlichen() {
    var knopf = E('b-bl-veroeffentlichen');
    knopf.disabled = true;
    HOST.veroeffentlichen(false, true).then(function (r) {
      if (!r.ok) { melden(T('w.ab.nicht_veroeffentlicht') + (r.fehler || T('w.ab.unbekannt')), 'schlecht'); return; }
      var namen = r.namen || [r.name];
      // Die neuen Dateien stehen gleich im Baum
      if (typeof baumNeu === 'function' && E('baum')) baumNeu();
      var pdf = namen.filter(function (n) { return /-arbeitsblatt\.pdf$/.test(n); })[0];
      var ordner = typeof baumVortrag === 'string' && baumVortrag ? baumVortrag + '/' : '';
      meldenMitKnopf(T('w.ab.neben_index', { name: namen.join(', ') }) +
                     (r.warnung ? ' · ⚠ ' + (r.warnung_name && T.hat(r.warnung_name) ? T(r.warnung_name) : r.warnung) : ''), 'warn',
                     pdf && kannDateien() ? T('w.ab.pdf_ansehen') : T('w.ab.explorer'), function () {
                       if (pdf && kannDateien()) { dateiOeffnen(ordner + pdf); return; }
                       HOST.veroeffentlichen(true, true).then(function (z) {
                         if (!z.ok) melden(z.fehler || 'Nicht gefunden.', 'schlecht');
                       });
                     });
    }).catch(function (e) {
      melden(T('w.ab.nicht_veroeffentlicht') + e, 'schlecht');
    }).then(function () { knopf.disabled = false; });
  }

  E('b-blatt').addEventListener('click', function () { if (blattOffen()) blattZu(); else blattAuf(); });
  E('b-bl-zu').addEventListener('click', blattZu);
  E('b-bl-blatt').addEventListener('click', function () { blattFassungSetzen('blatt'); });
  E('b-bl-loesung').addEventListener('click', function () { blattFassungSetzen('loesung'); });
  E('b-bl-veroeffentlichen').addEventListener('click', blattVeroeffentlichen);
  E('b-bl-jetzt').addEventListener('click', function () {
    blattZeigen(BLATTKI.lesen(blattStand ? blattStand.text : ''), false);
  });
  E('b-bl-erzeugen').addEventListener('click', function () {
    E('chateingabe').value = T('w.ab.blatt_wunsch');
    E('chateingabe').dispatchEvent(new Event('input'));
    // Nicht selbst senden: Die Sendezeile zeigt erst, was mitgeht (Regel 6)
    E('chateingabe').focus();
  });
  E('blattansicht').addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { e.stopPropagation(); blattZu(); }
  });

  /* ------------------------------------------- Reiter ueber der Buehne */

  /* Folien | Arbeitsblatt | geoeffnete Dateien (Nutzer, 30. November 2026:
     „man kommt aus dem Arbeitsblatt-Viewer nicht wieder zurueck zum
     Vortrag“, „es nervt, dass man die nicht anklicken und oeffnen kann“).
     Folien ist immer da und hat kein ✕. Eine Datei ansehen ist kein Lesen
     des Modells: Es zaehlt nicht und steht in keiner Leseliste. */

  var ansichtAktiv = 'folien';          // 'folien' | 'blatt' | 'datei:<rel>'
  var dateiReiter = [];                 // [{rel, name}]
  var DATEI_REITER_MAX = 12;
  var dateiStand = null;                // was gerade im Betrachter steht: {rel, d, stelle, quelltext}

  function kannDateien() { return !!(HOST.datei && HOST.dateiRoh && window.MD); }

  function ansichtenZeichnen() {
    var leiste = E('ansichten');
    if (!leiste) return;
    var zeigen = mitVortrag() && (kannDateien() || kannBlatt());
    leiste.hidden = !zeigen;
    document.body.classList.toggle('mitansichten', zeigen);
    leiste.innerHTML = '';
    if (!zeigen) return;
    var eintraege = [{ id: 'folien', name: T('w.js.ansicht.folien'), fest: true }];
    if (kannBlatt()) eintraege.push({ id: 'blatt', name: T('w.js.ansicht.blatt'), fest: true });
    dateiReiter.forEach(function (r) { eintraege.push({ id: 'datei:' + r.rel, name: r.name, rel: r.rel }); });
    eintraege.forEach(function (a) {
      var k = leiste.appendChild(el('button', 'ansicht' + (a.fest ? ' fest' : '')));
      k.type = 'button';
      k.setAttribute('role', 'tab');
      k.setAttribute('aria-selected', String(a.id === ansichtAktiv));
      k.dataset.ansicht = a.id;
      k.title = a.rel || (a.id === 'folien' ? 'Zurück zu den Folien' : 'Das Arbeitsblatt zu diesem Vortrag');
      k.appendChild(el('span', 'an-name', a.name));
      if (!a.fest) {
        var zu = k.appendChild(el('span', 'an-zu', '×'));
        zu.title = 'Schließen';
        zu.setAttribute('aria-label', a.name + ' schließen');
        zu.addEventListener('click', function (ev) { ev.stopPropagation(); dateiSchliessen(a.rel); });
      }
      k.addEventListener('click', function () { ansichtZeigen(a.id); });
      k.addEventListener('auxclick', function (ev) { if (ev.button === 1 && a.rel) dateiSchliessen(a.rel); });
    });
    // Veroeffentlichen auch bei den Folien sichtbar, wie beim Arbeitsblatt
    // (Nutzer, 9. Dezember 2026) - in der Huelle faellt die Kopfleiste weg,
    // dort stand es sonst nur im Menue. Derselbe Weg wie b-export.
    if (ansichtAktiv === 'folien' && HOST.exportieren) {
      var pub = leiste.appendChild(el('button', 'klein an-aktion', T('w.b-export')));
      pub.type = 'button';
      pub.id = 'b-folien-veroeffentlichen';
      pub.title = T('w.b-export.title');
      pub.disabled = exportLaeuft;
      pub.addEventListener('click', exportieren);
    }
  }

  /** Nur den Zustand setzen - wer die Ebene oeffnet oder schliesst, ruft das. */
  function ansichtGesetzt(id) {
    ansichtAktiv = id;
    if (id !== 'datei:' + (dateiStand && dateiStand.rel)) E('dateiansicht').hidden = true;
    ansichtenZeichnen();
  }

  function ansichtZeigen(id) {
    if (id === 'folien') {
      schaufensterZu();
      E('dateiansicht').hidden = true;
      if (blattOffen()) blattZu();
      ansichtGesetzt('folien');
      einpassen();
    } else if (id === 'blatt') {
      E('dateiansicht').hidden = true;
      blattAuf();
    } else if (id.indexOf('datei:') === 0) {
      dateiOeffnen(id.slice(6));
    }
  }

  function dateiSchliessen(rel) {
    dateiReiter = dateiReiter.filter(function (r) { return r.rel !== rel; });
    if (ansichtAktiv === 'datei:' + rel) {
      dateiStand = null;
      E('da-rumpf').innerHTML = '';
      ansichtZeigen('folien');
    } else {
      ansichtenZeichnen();
    }
  }

  /** Eine Datei als Reiter oeffnen. stelle: {ab, bis} - Zeilen, die
      markiert und angesprungen werden (aus einer Quelle des Arbeitsblatts). */
  function dateiOeffnen(rel, stelle) {
    if (!kannDateien() || !rel) return Promise.resolve();
    var name = rel.split('/').pop();
    if (!dateiReiter.some(function (r) { return r.rel === rel; })) {
      dateiReiter.push({ rel: rel, name: name });
      if (dateiReiter.length > DATEI_REITER_MAX) dateiReiter.shift();
    }
    schaufensterZu();
    if (blattOffen()) blattZu();
    dateiStand = null;
    E('dateiansicht').hidden = false;
    ansichtGesetzt('datei:' + rel);
    E('dateiansicht').hidden = false;
    E('da-titel').textContent = rel;
    E('da-titel').title = rel;
    E('da-stand').textContent = '';
    E('da-umschalter').hidden = true;
    E('b-da-extern').hidden = true;
    var rumpf = E('da-rumpf');
    rumpf.innerHTML = '';
    rumpf.appendChild(el('p', 'da-meldung', 'Wird geladen …'));
    return HOST.datei(rel).then(function (d) {
      if (ansichtAktiv !== 'datei:' + rel) return;
      if (d.fehler) { dateiMeldung(d.fehler); return; }
      dateiStand = { rel: rel, d: d, stelle: stelle || null, quelltext: false };
      E('da-stand').textContent = groesse(d.bytes || 0) + (d.hinweis ? ' · ' + d.hinweis : '');
      E('b-da-extern').hidden = !(d.extern && d.art !== 'pdf' && HOST.extern);
      dateiDarstellen();
      protokoll('ansicht', { was: 'datei_' + d.art });
    }).catch(function (e) {
      if (ansichtAktiv === 'datei:' + rel) dateiMeldung('Die Datei lässt sich nicht öffnen: ' + e.message);
    });
  }

  function htmlWeggeleitet() {
    dateiMeldung('Diese Datei wollte eine andere Seite öffnen — die Anzeige ist angehalten.',
                 'Eine veröffentlichte Datei von Slidewright tut das nicht. Mit „Extern öffnen“ geht sie im Browser auf.');
  }

  function dateiMeldung(text, hinweis) {
    var rumpf = E('da-rumpf');
    rumpf.innerHTML = '';
    var m = rumpf.appendChild(el('div', 'da-meldung'));
    m.appendChild(el('p', '', text));
    if (hinweis) m.appendChild(el('p', 'hinweis', hinweis));
    return m;
  }

  // Gesetzt wird in einem Rahmen ohne Skripte, mit CSP: Markdown und Text
  // sind maskiert, das ist das zweite Netz
  var DA_STIL =
    'html,body{margin:0;background:#0f1117;color:#cbd5e1;font:14px/1.6 system-ui,"Segoe UI",sans-serif}' +
    '.md{max-width:860px;margin:0 auto;padding:22px 28px 60px}' +
    '.md h1,.md h2,.md h3,.md h4,.md h5,.md h6{color:#f1f5f9;line-height:1.3;margin:1.4em 0 .5em}' +
    '.md h1{font-size:24px}.md h2{font-size:20px;border-bottom:1px solid #2d3345;padding-bottom:4px}' +
    '.md h3{font-size:17px}.md h4,.md h5,.md h6{font-size:15px}' +
    '.md code{font-family:"Cascadia Mono",ui-monospace,monospace;font-size:12.5px;background:#1f2330;' +
    'border:1px solid #2d3345;border-radius:4px;padding:0 4px}' +
    '.md pre{background:#181b24;border:1px solid #2d3345;border-radius:8px;padding:12px 14px;overflow:auto}' +
    '.md pre code{background:none;border:0;padding:0;font-size:12.5px;line-height:1.5}' +
    '.md blockquote{margin:0;padding:2px 14px;border-left:3px solid #3e475e;color:#94a3b8}' +
    '.md table{border-collapse:collapse;margin:10px 0;font-size:13px}' +
    '.md th,.md td{border:1px solid #2d3345;padding:4px 9px;text-align:left;vertical-align:top}' +
    '.md th{background:#1f2330;color:#f1f5f9}.md hr{border:0;border-top:1px solid #2d3345;margin:20px 0}' +
    '.md a{color:#ea7a49}.md .md-link{text-decoration:underline dotted;color:#f1f5f9}' +
    '.md .md-bild{color:#94a3b8;font-style:italic}' +
    '.md .markiert{background:rgba(245,158,11,.13);box-shadow:-10px 0 0 rgba(245,158,11,.13),-13px 0 0 #f59e0b}' +
    '.zl{font:12.5px/1.55 "Cascadia Mono",ui-monospace,monospace;padding:10px 0 60px;white-space:pre;tab-size:4}' +
    '.zl div{padding-right:16px}.zl .n{display:inline-block;width:5ch;padding-right:14px;text-align:right;' +
    'color:#64748b;user-select:none}.zl .markiert{background:rgba(245,158,11,.13)}' +
    '.zl .markiert .n{color:#f59e0b}';
  var DA_CSP = "default-src 'none'; style-src 'unsafe-inline'";

  function dateiRahmen(sandbox) {
    var f = document.createElement('iframe');
    f.setAttribute('sandbox', sandbox);
    f.setAttribute('referrerpolicy', 'no-referrer');
    f.title = 'Datei';
    var rumpf = E('da-rumpf');
    rumpf.innerHTML = '';
    rumpf.appendChild(f);
    return f;
  }

  function dateiDarstellen() {
    var s = dateiStand;
    if (!s) return;
    var d = s.d;
    var rumpf = E('da-rumpf');
    if (d.art === 'markdown' || d.art === 'text') {
      E('da-umschalter').hidden = d.art !== 'markdown';
      E('b-da-gesetzt').setAttribute('aria-pressed', String(!s.quelltext));
      E('b-da-quelltext').setAttribute('aria-pressed', String(s.quelltext));
      var innen;
      if (d.art === 'markdown' && !s.quelltext) {
        var basis = s.rel.indexOf('/') >= 0 ? s.rel.slice(0, s.rel.lastIndexOf('/')) : '';
        innen = '<main class="md">' + MD.setzen(d.text, basis) + '</main>';
      } else {
        var zeilen = String(d.text).replace(/\r\n?/g, '\n').split('\n');
        if (zeilen.length > 1 && zeilen[zeilen.length - 1] === '') zeilen.pop();
        innen = '<main class="zl">' + zeilen.map(function (z, i) {
          return '<div data-von="' + (i + 1) + '" data-bis="' + (i + 1) + '"><span class="n">' + (i + 1) +
                 '</span>' + MD.maske(z) + '</div>';
        }).join('') + '</main>';
      }
      var f = dateiRahmen('allow-same-origin');
      f.addEventListener('load', function () { dateiGesetzt(f); }, { once: true });
      f.srcdoc = '<!doctype html><html lang="de"><head><meta charset="utf-8">' +
        '<meta http-equiv="Content-Security-Policy" content="' + DA_CSP + '">' +
        '<style>' + DA_STIL + '</style></head><body>' + innen + '</body></html>';
    } else if (d.art === 'bild') {
      HOST.dateiRoh(s.rel).then(function (buf) {
        if (dateiStand !== s) return;
        var typ = /\.svg$/i.test(s.rel) ? 'image/svg+xml' : '';
        var url = URL.createObjectURL(new Blob([buf], typ ? { type: typ } : {}));
        rumpf.innerHTML = '';
        var huelle = rumpf.appendChild(el('div', 'da-bild'));
        var img = huelle.appendChild(document.createElement('img'));
        img.alt = d.name;
        img.onload = function () {
          E('da-stand').textContent = groesse(d.bytes) + ' · ' + img.naturalWidth + ' × ' + img.naturalHeight;
          // Freigeben: sonst bleibt die Adresse in der Herkunft der Werkstatt
          // offen („Bild in neuem Tab“ liefe dort als Dokument) und haelt den
          // Speicher (sicherheits-pruefer 0.10.0, N1)
          URL.revokeObjectURL(url);
        };
        img.onerror = function () { URL.revokeObjectURL(url); };
        img.src = url;          // ein SVG als <img> fuehrt keine Skripte aus
      }).catch(function (e) { dateiMeldung('Das Bild lässt sich nicht laden: ' + e.message); });
    } else if (d.art === 'pdf' || d.art === 'html') {
      var rahmen = dateiRahmen('allow-scripts');
      rahmen.dataset.art = d.art;
      if (d.art === 'html') {
        // Eine Weiterleitung der Datei meldet htmlansicht.html selbst (die Datei
        // steht dort in einem inneren Rahmen, art 'weg'). Diese Seite selbst
        // laedt genau einmal - ein zweites load hiesse, sie ist weg
        // (sicherheits-pruefer 0.10.0 M2, 0.11.0 M1). Den ersten Aufruf haelt
        // ein Rahmen nicht auf.
        var loads = 0;
        rahmen.addEventListener('load', function () {
          if (++loads > 1) htmlWeggeleitet();
        });
      }
      rahmen.src = d.art === 'pdf' ? 'pdfansicht.html' : 'htmlansicht.html';
    } else if (/\.slidewright$/i.test(d.rel)) {
      dateiMeldung('Das ist die Datei eines Vortrags, kein Inhalt zum Ansehen.',
                   'Geöffnet wird der Vortrag im Projektbaum: Klick auf seinen Ordner oder auf diese Datei.');
    } else if (/\.html?$/i.test(d.rel)) {
      dateiMeldung('Diese Webseite stammt nicht von Slidewright und wird hier nicht angezeigt.',
                   d.extern ? 'Mit „Extern öffnen“ geht sie im Browser auf.' : '');
    } else {
      dateiMeldung('Diese Art von Datei zeigt Slidewright nicht an.',
                   d.extern ? 'Mit „Extern öffnen“ geht sie im Programm auf, das Windows dafür eingestellt hat.' : '');
    }
  }

  /** Nach dem Setzen: Links auf Dateien im Projekt, Sprung an die Stelle. */
  function dateiGesetzt(f) {
    var doc;
    try { doc = f.contentDocument; } catch (e) { return; }
    if (!doc) return;
    doc.addEventListener('click', function (ev) {
      var a = ev.target.closest && ev.target.closest('a[data-rel]');
      if (!a) return;
      ev.preventDefault();
      dateiOeffnen(a.getAttribute('data-rel'));
    });
    var st = dateiStand && dateiStand.stelle;
    if (!st || !st.ab) return;
    var bis = st.bis || st.ab;
    var erster = null;
    Array.prototype.forEach.call(doc.querySelectorAll('[data-von]'), function (b) {
      var von = +b.getAttribute('data-von'), ende = +(b.getAttribute('data-bis') || von);
      if (ende >= st.ab && von <= bis) {
        b.classList.add('markiert');
        if (!erster) erster = b;
      }
    });
    if (erster) erster.scrollIntoView({ block: 'start' });
  }

  // Die zwei abgeschotteten Betrachter melden sich, wenn sie bereit sind
  window.addEventListener('message', function (e) {
    var f = E('da-rumpf') && E('da-rumpf').querySelector('iframe[data-art]');
    if (!f || e.source !== f.contentWindow) return;
    var d = e.data;
    if (!d || typeof d !== 'object' || !dateiStand) return;
    var s = dateiStand;
    if (d.art === 'fehler' && d.sw === 'pdf') { E('da-stand').textContent = 'PDF: ' + String(d.text).slice(0, 120); return; }
    if (d.art === 'weg' && d.sw === 'html' && f.dataset.art === 'html') { htmlWeggeleitet(); return; }
    if (d.art === 'gezeichnet' && d.sw === 'pdf') {
      E('da-stand').textContent = groesse(s.d.bytes) + ' · ' + (+d.seiten) + (+d.seiten === 1 ? ' Seite' : ' Seiten');
      return;
    }
    if (d.art !== 'bereit') return;
    // Nur der Betrachter selbst (ohne Herkunft), und nur einmal je Rahmen -
    // eine weggeleitete Seite bekommt nichts, eine Schleife aus „bereit“
    // klont nicht immer wieder 50 MB (sicherheits-pruefer 0.10.0, N2)
    if (e.origin !== 'null' || f.dataset.gesendet === '1') return;
    f.dataset.gesendet = '1';
    if (f.dataset.art === 'html' && d.sw === 'html' && s.d.art === 'html') {
      f.contentWindow.postMessage({ sw: 'html-daten', text: s.d.text }, '*');
    } else if (f.dataset.art === 'pdf' && d.sw === 'pdf' && s.d.art === 'pdf') {
      HOST.dateiRoh(s.rel).then(function (buf) {
        if (dateiStand === s && f.contentWindow) f.contentWindow.postMessage({ sw: 'pdf-daten', daten: buf }, '*', [buf]);
      }).catch(function (x) { dateiMeldung('Das PDF lässt sich nicht laden: ' + x.message); });
    }
  });

  if (E('b-da-gesetzt')) {
    E('b-da-gesetzt').addEventListener('click', function () {
      if (dateiStand && dateiStand.quelltext) { dateiStand.quelltext = false; dateiDarstellen(); }
    });
    E('b-da-quelltext').addEventListener('click', function () {
      if (dateiStand && !dateiStand.quelltext) { dateiStand.quelltext = true; dateiDarstellen(); }
    });
    E('b-da-extern').addEventListener('click', function () {
      if (!dateiStand || !HOST.extern) return;
      var name = dateiStand.d.name;
      HOST.extern(dateiStand.rel).then(function (r) {
        if (r.ok) melden('Geöffnet: ' + name, 'gut');
        else melden(r.fehler || 'Nicht geöffnet.', 'schlecht');
      }).catch(function (e) { melden('Nicht geöffnet: ' + e.message, 'schlecht'); });
    });
    E('dateiansicht').addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { e.stopPropagation(); ansichtZeigen('folien'); }
    });
  }

  /** Eine Quelle des Arbeitsblatts („skript/k3.md (Zeilen 45-77)“) ist ein
      Pfad im Projekt - im Loesungsblatt anklickbar (Regel 5 mit einem Klick
      nachpruefen). Der Rahmen hat keine Skripte; die Werkstatt haengt die
      Klicks von aussen an. */
  var QUELLE_PFAD = /([\w.\-À-ɏ]+(?:\/[\w.\-À-ɏ]+)*\.[A-Za-z0-9]{1,8})(?:\s*\((?:Zeilen?|Z\.)\s*(\d+)(?:\s*[-–]\s*(\d+))?\))?/g;
  function blattQuellenVerlinken(doc) {
    if (!doc || !kannDateien()) return;
    Array.prototype.forEach.call(doc.querySelectorAll('.bl-quelle'), function (q) {
      if (q.dataset.verlinkt) return;
      q.dataset.verlinkt = '1';
      var gehen = function (knoten) {
        Array.prototype.slice.call(knoten.childNodes).forEach(function (k) {
          if (k.nodeType === 1) { gehen(k); return; }
          if (k.nodeType !== 3) return;
          var t = k.nodeValue;
          // Der Ausdruck ist bei langen Ketten aus a/ quadratisch und laeuft im
          // Hauptfaden aller Reiter - eine Quelle ist kurz (sicherheits-pruefer
          // 0.10.0, M3)
          if (t.length > 2000) return;
          var m, letzt = 0, frag = doc.createDocumentFragment(), treffer = false;
          QUELLE_PFAD.lastIndex = 0;
          while ((m = QUELLE_PFAD.exec(t))) {
            if (!/\//.test(m[1]) && !/\.(md|markdown|txt|pdf|docx|pptx|xlsx|odt|odp|ods|cs|py|java|js|html?)$/i.test(m[1])) continue;
            treffer = true;
            frag.appendChild(doc.createTextNode(t.slice(letzt, m.index)));
            var a = doc.createElement('a');
            a.href = '#';
            a.textContent = m[0];
            a.style.color = 'inherit';
            a.dataset.rel = m[1];
            if (m[2]) a.dataset.ab = m[2];
            if (m[3]) a.dataset.bis = m[3];
            frag.appendChild(a);
            letzt = m.index + m[0].length;
          }
          if (!treffer) return;
          frag.appendChild(doc.createTextNode(t.slice(letzt)));
          k.parentNode.replaceChild(frag, k);
        });
      };
      gehen(q);
    });
    if (!doc.documentElement.dataset.quellenKlick) {
      doc.documentElement.dataset.quellenKlick = '1';
      doc.addEventListener('click', function (ev) {
        var a = ev.target.closest && ev.target.closest('.bl-quelle a[data-rel]');
        if (!a) return;
        ev.preventDefault();
        dateiOeffnen(a.dataset.rel, a.dataset.ab ? { ab: +a.dataset.ab, bis: +(a.dataset.bis || a.dataset.ab) } : null);
      });
    }
  }

  /* ------------------------------------------------------- Praesentieren */

  /* Vortragen aus der Werkstatt (Nutzer, 29. November 2026): die Buehne
     allein, Vollbild. Strg+K holt unten den Chat herauf - fuer eine
     Kleinigkeit waehrend des Vortrags, gefragt wird nur auf Grundlage der
     Praesentation (kein Lesen im Projekt, keine Quellen). Der Weg bleibt
     derselbe wie sonst: Probelauf, Diff, Klick, Schnappschuss (Regel 7).
     Esc schliesst erst den Chat, dann die Praesentation; F5 schaltet. */

  var praesentieren = false;

  function vollbild(an) {
    try {
      if (an && !document.fullscreenElement && document.documentElement.requestFullscreen) {
        document.documentElement.requestFullscreen().catch(function () { /* dann eben im Fenster */ });
      } else if (!an && document.fullscreenElement && document.exitFullscreen) {
        document.exitFullscreen().catch(function () { /* schon draussen */ });
      }
    } catch (e) { /* aeltere Huelle ohne Vollbild */ }
  }

  function praesChat(an) {
    document.body.classList.toggle('praeschat', !!an);
    if (an) {
      untenAufklappen();
      E('chateingabe').focus();
    } else if (document.activeElement && E('unten').contains(document.activeElement)) {
      document.activeElement.blur();
    }
    sendezeileSetzen();
  }

  function praesentierenSetzen(an) {
    an = !!an;
    if (an === praesentieren) return;
    if (an && document.body.classList.contains('ohneprojekt')) return;
    praesentieren = an;
    document.body.classList.toggle('praesentieren', an);
    if (an) {
      if (gewaehlt) auswahlLoesen();
      if (wahlAn) E('b-wahl').click();
      zettelfeldSetzen(false);
      E('schaufenster').hidden = true;
      blattZu();
    }
    praesChat(false);
    anVorschau({ sw: 'tasten', an: an });
    anHuelle({ art: 'praesentieren', an: an });
    if (!EINGEBETTET) vollbild(an);
    E('b-praesentieren').setAttribute('aria-pressed', String(an));
    einpassen();
    setTimeout(einpassen, 60);
    if (!an) melden('Präsentation beendet', 'gut');
  }

  /** F5, Esc, Strg+K - aus der Werkstatt oder als Bitte aus der Vorschau. */
  function praesTaste(taste, vorschauHatteOffen) {
    if (taste === 'F5') praesentierenSetzen(!praesentieren);
    else if (taste === 'strg+k' && praesentieren) praesChat(!document.body.classList.contains('praeschat'));
    else if (taste === 'Escape' && praesentieren && !vorschauHatteOffen) {
      if (document.body.classList.contains('praeschat')) praesChat(false);
      else praesentierenSetzen(false);
    }
  }

  // Esc im Vollbild nimmt der Browser selbst - dann endet auch die Praesentation
  document.addEventListener('fullscreenchange', function () {
    if (!document.fullscreenElement && praesentieren && !EINGEBETTET) praesentierenSetzen(false);
  });

  E('b-praesentieren').addEventListener('click', function () { praesentierenSetzen(!praesentieren); });

  document.addEventListener('keydown', function (e) {
    var strgK = (e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === 'k';
    if (e.key === 'F5' && !e.ctrlKey && !e.shiftKey) {
      // Sonst laedt F5 die Werkstatt neu
      e.preventDefault();
      praesTaste('F5');
      return;
    }
    if (!praesentieren) return;
    if (strgK || e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      praesTaste(strgK ? 'strg+k' : 'Escape');
      return;
    }
    if (e.target.matches('input, textarea, select')) return;
    // Wie im Vortrag: Leertaste und Bild ab/auf blaettern auch
    if (e.key === ' ' || e.key === 'PageDown' || e.key === 'Enter') { e.preventDefault(); anVorschau({ sw: 'weiter' }); }
    if (e.key === 'PageUp' || e.key === 'Backspace') { e.preventDefault(); anVorschau({ sw: 'zurueck' }); }
  }, true);

  document.addEventListener('keydown', function (e) {
    // Wie in VS Code: Strg+B links, Strg+Alt+B rechts. Auch aus einem
    // Eingabefeld heraus - fett gibt es dort ohnehin nicht.
    if ((e.ctrlKey || e.metaKey) && !e.shiftKey && e.key.toLowerCase() === 'b') {
      e.preventDefault();
      leisteUmschalten(e.altKey ? 'rechts' : 'links');
      return;
    }
    if (e.target.matches('input, textarea')) return;
    if (praesentieren && e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    if (e.key === 'Escape' && gewaehlt) { auswahlLoesen(); return; }
    if (e.key === 'ArrowRight') anVorschau({ sw: 'weiter' });
    if (e.key === 'ArrowLeft') anVorschau({ sw: 'zurueck' });
    if (e.key === 'ArrowDown') gehe(jetzt + 1, 0);
    if (e.key === 'ArrowUp') gehe(jetzt - 1, 0);
    if ((e.key === 'n' || e.key === 'N') && !e.ctrlKey && !e.metaKey && !e.altKey) {
      // Sonst landet das „n“ im eben fokussierten Feld - und mit Esc im Zettel
      e.preventDefault();
      zettelfeldSetzen(E('zettelfeld').hidden);
    }
  });

  /* ---------------------------------------------------------------- Projekte */

  /* Ein Projekt ist ein Ordner mit einem Vortrag, den der Nutzer waehlt
     (Fahrplan 5a). Oben links das offene, ein Klick zeigt die letzten.
     Gewechselt wird, indem das Gehaeuse das neue Projekt oeffnet und eine
     neue Adresse nennt - die Oberflaeche laedt dorthin neu. Ein alter Tab
     bekommt danach 409 und schreibt nicht ins neue Projekt. */

  function kannProjekte() { return !!(HOST.projekte && HOST.projektTun); }

  var projektStand = null;
  var projektName = '';          // aus HOST.lage(); die Kennung ist kein Name
  var lageErwartet = false, lageGeladen = false;
  var ablagePfad = null;         // aus HOST.lage(): wo der Vortrag im Projekt liegt
  var musterText = '';           // aus HOST.lage(): die Musterfolien der Gestaltungsvorlage
  var folienVorbilder = [];      // aus HOST.lage(): gelungene Folien als Vorbild (Benutzerordner)

  function projekteLaden() {
    if (!kannProjekte()) return Promise.resolve();
    return HOST.projekte().then(function (s) {
      projektStand = s;
      projekteZeichnen();
    }).catch(function (e) { melden('Projekte nicht lesbar: ' + e, 'schlecht'); });
  }

  /** Die Rueckfrage nach einem Doppelklick auf eine .slidewright (Scheibe D). */
  function oeffnenZeichnen() {
    var o = (projektStand || {}).oeffnen;
    var karte = E('oeffnenkarte');
    if (!karte) return;
    karte.hidden = !o;
    if (!o) return;
    var knoepfe = E('oeffnenknoepfe');
    knoepfe.innerHTML = '';
    E('oeffnenrueckfrage').hidden = true;
    if (o.meldung) {
      E('oeffnentitel').textContent = 'Der Vortrag lässt sich nicht öffnen';
      E('oeffnentext').textContent = o.meldung;
      E('oeffneninternet').hidden = true;
      return;
    }
    E('oeffnentitel').textContent = 'Vortrag „' + o.name + '“ öffnen?';
    E('oeffnentext').textContent = 'Er liegt in ' + o.pfad + '. Öffnen heißt, einem Ordner zu vertrauen: ' +
      'Slidewright und das Modell dürfen darin lesen, geschrieben wird nur in die Vorträge darin. Welchem?';
    E('oeffneninternet').hidden = !o.internet;
    o.angebote.forEach(function (a, i) {
      var k = el('button', i === 0 ? 'speichern' : '', a.art === 'vertraut'
        ? 'Im Projekt „' + a.name + '“ öffnen'
        : a.art === 'vortrag' ? 'Nur diesem Vortrag vertrauen'
        : 'Dem Ordner „' + a.name + '“ vertrauen (mit allem darin)');
      k.title = a.pfad;
      k.dataset.wahl = String(i);
      k.addEventListener('click', function () { oeffnenWaehlen(i, false, a.pfad); });
      knoepfe.appendChild(k);
    });
    var nein = knoepfe.appendChild(el('button', '', 'Abbrechen'));
    nein.addEventListener('click', function () {
      HOST.projektTun({ tun: 'doppelklick', nein: true }).then(function () { return projekteLaden(); });
    });
  }

  function oeffnenWaehlen(i, bestaetigt, pfad) {
    HOST.projektTun({ tun: 'doppelklick', wahl: i, pfad: pfad, bestaetigt: bestaetigt }).then(function (r) {
      if (r.fehler) { melden(r.fehler, 'schlecht'); return; }
      if (r.rueckfrage) {
        E('oeffnenrueckfrage').textContent = r.rueckfrage;
        E('oeffnenrueckfrage').hidden = false;
        var k = E('oeffnenknoepfe').querySelector('[data-wahl="' + i + '"]');
        if (k) {
          k.textContent = 'Trotzdem vertrauen';
          k.onclick = function (ev) { ev.stopImmediatePropagation(); oeffnenWaehlen(i, true, pfad); };
        }
        return;
      }
      if (r.adresse && EINGEBETTET) { anHuelle({ art: 'neu laden' }); return; }
      if (r.adresse) location.replace(r.adresse);
    }).catch(function (e) { melden('Nicht geöffnet: ' + (e.message || e), 'schlecht'); });
  }

  function projekteZeichnen() {
    oeffnenZeichnen();
    var s = projektStand || { liste: [] };
    var hier = s.offen ? s.offen.ordner : null;
    E('projektname').textContent = s.offen ? s.offen.name : '—';
    E('b-projekt').title = s.offen ? s.offen.ordner + ' — Projekt wechseln' : 'Projekt wechseln';
    listeZeichnen(E('projektliste'), s.liste, hier);
    listeZeichnen(E('startliste'), s.liste, hier);
    E('startleer').hidden = s.liste.length > 0;
    vortraegeZeichnen();
  }

  /** Die Vortraege im offenen Projekt (6a). Der offene ist markiert; ein
      Klick auf einen anderen ist ein Wechsel, wie bei einem Projekt. */
  function vortraegeZeichnen() {
    var o = (projektStand || {}).offen;
    var liste = o ? (o.vortraege || []) : [];
    var offene = o && Array.isArray(o.offene) ? o.offene : [];
    E('vortraege').hidden = !o;
    E('vortragzahl').textContent = liste.length ? String(liste.length) : '';
    E('startprojekt').hidden = !o;
    if (o) {
      E('startprojektname').textContent = o.name;
      E('startprojekthinweis').textContent = liste.length
        ? T('w.ab.kein_vortrag_offen')
        : T('w.startprojekthinweis');
    }
    var ul = E('vortragliste');
    ul.innerHTML = '';
    liste.forEach(function (v) {
      var li = document.createElement('li');
      var hier = o.vortrag === v.rel;
      li.className = hier ? 'hier' : '';
      var wahl = document.createElement('button');
      wahl.className = 'projektwahl';
      wahl.disabled = hier;
      wahl.title = v.rel ? v.rel : 'in der Projektwurzel';
      var n = document.createElement('span');
      n.className = 'pname';
      n.textContent = v.name;
      var ort = document.createElement('span');
      ort.className = 'portort';
      ort.textContent = '\u200E' + (v.rel || '(Projektwurzel)');
      wahl.appendChild(n);
      wahl.appendChild(ort);
      if (offene.indexOf(v.rel) >= 0 && !hier) {
        li.classList.add('offen');
        wahl.title += ' · schon als Reiter offen';
      }
      wahl.addEventListener('click', function () {
        if (EINGEBETTET && HOST.reiterAuf) return reiterOeffnen(v.rel);
        projektTun({ tun: 'vortrag_oeffnen', rel: v.rel });
      });
      li.appendChild(wahl);
      ul.appendChild(li);
    });
  }

  /* ------------------------------------------- Dateibaum (wie in VS Code) */

  /* Das ganze Projekt links: Ordner auf- und zuklappen, ein Vortrag öffnet
     sich als Reiter, an einem Ordner legt „+“ dort einen neuen an, und
     Dateien lassen sich als Quellen dieses Vortrags markieren - die liest
     das Modell zuerst. Geholt wird je Ordner erst beim Aufklappen
     (HOST.baum): nur Namen, kein Inhalt, zählt nicht als Lesen.
     Was aufgeklappt war, merkt sich der Browser (nur Bequemlichkeit). */

  function kannBaum() { return kannProjekte() && !!HOST.baum; }

  var baumOffen = {};          // rel -> true
  var baumDaten = {};          // rel -> {eintraege, mehr} | {fehler}
  var baumWahl = null;         // gewählter Ordner: dort entsteht „Neuer Vortrag“ ('' = Wurzel)
  var baumVortrag = null;      // der Vortrag dieses Reiters, relativ zum Projekt
  var quellen = [];            // die markierten Quellen dieses Vortrags
  var baumWeg = null;          // {rel, ordner, dateien, mehr, vortrag}: Rückfrage vor dem Papierkorb

  function baumSchluessel() {
    var o = (projektStand || {}).offen;
    return 'sw-baum:' + (o ? o.ordner : '');
  }

  function baumMerken() {
    try { localStorage.setItem(baumSchluessel(), JSON.stringify(Object.keys(baumOffen))); } catch (e) { /* egal */ }
  }

  function baumLaden(rel) {
    return HOST.baum(rel).then(function (d) {
      baumDaten[rel] = d || { fehler: 'leer' };
      if (d && typeof d.offen === 'string') baumVortrag = d.offen;
    }).catch(function (e) {
      baumDaten[rel] = { fehler: String(e && e.message || e) };
      if (rel) delete baumOffen[rel];
    });
  }

  var baumZiel = 'baum';        // links in der Leiste - oder auf der Startseite

  function mitVortrag() { return !!(HOST.vortragName && HOST.vortragName()); }

  /* Projektbaum und Folienliste klappen einzeln zu (Nutzer, 29. November
     2026), gemerkt je Rechner. Wer eines zuklappt, gibt dem anderen die
     ganze Hoehe der Leiste. */
  function klappSetzen(was, zu, merken) {
    var knopf = E(was === 'baum' ? 'b-baum-klapp' : 'b-folien-klapp');
    if (!knopf) return;
    if (was === 'baum') E('explorer').classList.toggle('zu', zu);
    else E('liste').classList.toggle('folienzu', zu);
    knopf.setAttribute('aria-expanded', String(!zu));
    knopf.title = (was === 'baum' ? 'Projektbaum ' : 'Folienliste ') + (zu ? 'ausklappen' : 'einklappen');
    if (merken) {
      try { localStorage.setItem('slidewright.klapp.' + was, zu ? '1' : ''); } catch (e) { /* egal */ }
    }
  }
  ['baum', 'folien'].forEach(function (was) {
    var zu = false;
    try { zu = localStorage.getItem('slidewright.klapp.' + was) === '1'; } catch (e) { /* egal */ }
    klappSetzen(was, zu, false);
    var knopf = E(was === 'baum' ? 'b-baum-klapp' : 'b-folien-klapp');
    if (knopf) knopf.addEventListener('click', function () {
      klappSetzen(was, knopf.getAttribute('aria-expanded') === 'true', true);
    });
  });

  function baumStart() {
    if (!kannBaum()) return;
    if (document.body.classList.contains('ohneprojekt')) {
      // Startseite: nur mit offenem Projekt - dort wählt man den Ordner
      // für den ersten Vortrag
      if (!(projektStand && projektStand.offen)) return;
      baumZiel = 'startbaum';
      E('startbaumfeld').hidden = false;
    } else {
      E('explorer').hidden = false;
      E('vortraege').hidden = true;          // der Baum zeigt die Vorträge mit
    }
    try {
      (JSON.parse(localStorage.getItem(baumSchluessel()) || '[]') || []).forEach(function (r) {
        if (typeof r === 'string') baumOffen[r] = true;
      });
    } catch (e) { /* egal */ }
    baumOffen[''] = true;
    Promise.all(Object.keys(baumOffen).map(baumLaden)).then(function () {
      // Den Weg zum offenen Vortrag aufklappen, damit man sieht, wo er liegt
      var teile = (baumVortrag || '').split('/').filter(Boolean);
      var weg = [];
      for (var i = 0; i < teile.length - 1; i++) {
        weg.push(teile.slice(0, i + 1).join('/'));
      }
      var fehlen = weg.filter(function (r) { return !baumDaten[r]; });
      weg.forEach(function (r) { baumOffen[r] = true; });
      return Promise.all(fehlen.map(baumLaden));
    }).then(baumZeichnen);
    if (HOST.quellen && mitVortrag()) {
      HOST.quellen().then(function (q) {
        quellen = q;
        // Jede markierte Quelle soll zu sehen sein - auch eine, die aus einem
        // weitergegebenen Projekt mitkam: ihre Ordner aufklappen
        var laden = [];
        q.forEach(function (pfad) {
          var t = pfad.split('/');
          for (var i = 1; i < t.length; i++) {
            var r = t.slice(0, i).join('/');
            if (!baumOffen[r]) { baumOffen[r] = true; laden.push(r); }
          }
        });
        return Promise.all(laden.filter(function (r) { return !baumDaten[r]; }).map(baumLaden));
      }).then(function () { baumZeichnen(); sendezeileSetzen(); })
        .catch(function () { /* ohne Quellen geht es auch */ });
    }
  }

  function baumNeu() {
    var offen = Object.keys(baumOffen);
    baumDaten = {};
    Promise.all(offen.map(baumLaden)).then(baumZeichnen);
  }

  function groesse(b) {
    if (b < 1024) return b + ' B';
    if (b < 1024 * 1024) return Math.round(b / 1024) + ' KB';
    return (b / 1024 / 1024).toFixed(1).replace('.', ',') + ' MB';
  }

  function baumZeichnen() {
    var ul = E(baumZiel);
    if (!ul) return;
    ul.innerHTML = '';
    zweig(ul, '', 0);
    var n = quellen.length;
    E(baumZiel + 'hinweis').title = n ? 'Quellen: ' + quellen.join(', ') : '';
    E(baumZiel + 'hinweis').textContent = !mitVortrag()
      ? T('w.js.baum.leer')
      : n
      ? T('w.js.baum.quellen', { n: n })
      : T('w.js.baum.hinweis');
  }

  function baumHinweis(ul, text, tiefe) {
    var li = el('li', 'bhinweis', text);
    li.style.paddingLeft = (22 + tiefe * 14) + 'px';
    ul.appendChild(li);
  }

  function zweig(ul, rel, tiefe) {
    var d = baumDaten[rel];
    if (!d) return baumHinweis(ul, '…', tiefe);
    if (d.fehler) return baumHinweis(ul, d.fehler, tiefe);
    if (!d.eintraege.length) baumHinweis(ul, '(leer)', tiefe);
    d.eintraege.forEach(function (e) {
      var r = rel ? rel + '/' + e.name : e.name;
      var li = document.createElement('li');
      li.setAttribute('role', 'treeitem');
      var zeile = el('div', 'bzeile');
      zeile.style.paddingLeft = (6 + tiefe * 14) + 'px';
      zeile.dataset.rel = r;
      li.appendChild(zeile);
      if (e.ordner) {
        var auf = !!baumOffen[r] && !e.verweis;
        li.setAttribute('aria-expanded', String(auf));
        var b = zeile.appendChild(el('button', 'bname'));
        b.appendChild(el('span', 'bpfeil', e.verweis ? '' : (auf ? '▾' : '▸')));
        b.insertAdjacentHTML('beforeend', symbol(e.vortrag ? 'vortrag' : 'ordner'));
        b.appendChild(el('span', 'btext', e.name));
        if (e.vortrag) {
          zeile.classList.add('vortrag');
          if (r === baumVortrag) zeile.classList.add('hier');
        }
        if (r === baumWahl) zeile.classList.add('gewaehlt');
        b.title = e.verweis ? 'Verknüpfung — wird nicht geöffnet'
          : e.vortrag ? (r === baumVortrag ? 'Dieser Vortrag ist hier offen' : 'Vortrag — Klick öffnet ihn als Reiter') : r;
        b.addEventListener('click', function () {
          if (e.vortrag && r !== baumVortrag) return vortragOeffnen(r);
          if (e.verweis) return;
          baumWahl = r;
          E('b-baum-vortrag').title = 'Neuer Vortrag in „' + r + '“';
          if (baumOffen[r]) { delete baumOffen[r]; baumMerken(); return baumZeichnen(); }
          baumOffen[r] = true;
          baumMerken();
          (baumDaten[r] ? Promise.resolve() : baumLaden(r)).then(baumZeichnen);
          baumZeichnen();
        });
        if (e.vortrag) {
          // Auch ein Vortrag ist ein Ordner: der Pfeil klappt ihn auf
          var p = b.querySelector('.bpfeil');
          p.title = 'Aufklappen';
          p.addEventListener('click', function (ev) {
            ev.stopPropagation();
            if (baumOffen[r]) delete baumOffen[r]; else baumOffen[r] = true;
            baumMerken();
            (baumDaten[r] || !baumOffen[r] ? Promise.resolve() : baumLaden(r)).then(baumZeichnen);
          });
        } else if (!e.verweis) {
          var neuOrdner = zeile.appendChild(el('button', 'baktion bordner'));
          neuOrdner.insertAdjacentHTML('beforeend', symbol('ordnerneu'));
          neuOrdner.title = T('w.js.baum.ordner_hier', { ordner: r });
          neuOrdner.setAttribute('aria-label', neuOrdner.title);
          neuOrdner.addEventListener('click', function (ev) { ev.stopPropagation(); baumWahl = r; ordnerfeld(true); });
          var plus = zeile.appendChild(el('button', 'baktion bvortrag'));
          plus.insertAdjacentHTML('beforeend', symbol('vortragneu'));
          plus.title = 'Neuer Vortrag in „' + r + '“';
          plus.setAttribute('aria-label', plus.title);
          plus.addEventListener('click', function (ev) { ev.stopPropagation(); baumWahl = r; vortragfeld(true, r); });
        }
        if (!e.verweis) loeschKnopf(zeile, r, e.name);
        ul.appendChild(li);
        loeschFrage(li, r, tiefe);
        if (auf) {
          var unter = document.createElement('ul');
          unter.setAttribute('role', 'group');
          zweig(unter, r, tiefe + 1);
          li.appendChild(unter);
        }
        return;
      }
      var istQuelle = quellen.indexOf(r) >= 0;
      var n = zeile.appendChild(el('span', 'bname datei'));
      n.appendChild(el('span', 'bpfeil', ''));
      n.insertAdjacentHTML('beforeend', symbol(e.gesperrt ? 'schloss' : 'datei'));
      n.appendChild(el('span', 'btext', e.name));
      var zuVortrag = e.gesperrt ? null : vortragZurDatei(rel, e.name, d.eintraege);
      if (zuVortrag !== null) {
        // index.html eines Vortrags und <Ordner>.slidewright öffnen den
        // Vortrag, statt die Datei anzuzeigen (Nutzer, 3. Dezember 2026:
        // „wie soll ich denn einen anderen Vortrag öffnen?“)
        n.classList.add('ansehbar');
        n.title = zuVortrag === baumVortrag ? 'Dieser Vortrag ist hier offen'
          : 'Vortrag „' + (zuVortrag || 'Projektwurzel') + '“ — Klick öffnet ihn als Reiter';
        n.addEventListener('click', function () {
          if (zuVortrag === baumVortrag) return ansichtZeigen('folien');
          vortragOeffnen(zuVortrag);
        });
      } else if (!e.gesperrt && !e.online && kannDateien() && mitVortrag()) {
        n.classList.add('ansehbar');
        n.title = 'Ansehen: ' + r;
        n.addEventListener('click', function () { dateiOeffnen(r); });
      }
      if (e.gesperrt) {
        zeile.classList.add('gesperrt');
        n.title = 'Gesperrt — das Modell liest diese Datei nie';
      } else if (e.online) {
        zeile.classList.add('gesperrt');
        n.title = 'Liegt nur in OneDrive — wird nicht gelesen, solange sie nicht heruntergeladen ist';
      } else if (HOST.quellenSetzen && mitVortrag()) {
        var q = zeile.appendChild(el('button', 'baktion bquelle' + (istQuelle ? ' an' : ''), '◎'));
        q.title = istQuelle ? 'Quelle dieses Vortrags — Klick nimmt sie heraus'
                            : 'Als Quelle markieren — das Modell liest sie für diesen Vortrag zuerst';
        q.setAttribute('aria-pressed', String(istQuelle));
        q.setAttribute('aria-label', 'Quelle: ' + e.name);
        q.addEventListener('click', function () { quelleUmschalten(r); });
        if (istQuelle) zeile.classList.add('quelle');
      }
      if (!e.verweis) loeschKnopf(zeile, r, e.name);
      ul.appendChild(li);
      loeschFrage(li, r, tiefe);
    });
    if (d.mehr) baumHinweis(ul, '… und ' + d.mehr + ' weitere', tiefe);
  }

  /* Löschen im Baum (Nutzer, 12. Dezember 2026): immer in den Papierkorb, nie
     endgültig. Der erste Klick fragt das Gehäuse, was es ist (wie viele
     Dateien, ein Vortrag?), und zeigt die Frage unter der Zeile; erst der
     zweite löscht. Ein offener Vortrag und seine Dateien bleiben. */
  function loeschKnopf(zeile, r, name) {
    var k = zeile.appendChild(el('button', 'baktion bweg'));
    k.insertAdjacentHTML('beforeend', symbol('weg'));
    k.title = T('w.js.baum.weg');
    k.setAttribute('aria-label', T('w.js.baum.weg') + ': ' + name);
    k.addEventListener('click', function (ev) {
      ev.stopPropagation();
      HOST.projektTun({ tun: 'loeschen', rel: r }).then(function (d) {
        if (d.fehler) { melden(d.fehler, 'schlecht'); return; }
        baumWeg = d;
        baumZeichnen();
        // Der Fokus auf Abbrechen: ein gehaltenes Enter bestätigte sonst gleich mit
        var nein = E(baumZiel).querySelectorAll('.bfrage button')[1];
        if (nein) { nein.parentNode.scrollIntoView({ block: 'nearest' }); nein.focus({ preventScroll: true }); }
      }).catch(function (e) { melden(T('w.js.baum.weg.nicht', { grund: e.message || e }), 'schlecht'); });
    });
  }

  function loeschFrage(li, r, tiefe) {
    if (!baumWeg || baumWeg.rel !== r) return;
    var d = baumWeg;
    var f = li.appendChild(el('div', 'bfrage'));
    f.setAttribute('role', 'alertdialog');
    f.style.marginLeft = (22 + tiefe * 14) + 'px';
    var name = r.split('/').pop();
    f.appendChild(el('p', '', (!d.ordner ? T('w.js.baum.weg.datei', { name: r })
      : d.mehr ? T('w.js.baum.weg.ordner_viele', { name: r, zahl: d.dateien })
      : T(d.vortrag ? 'w.js.baum.weg.vortrag' : 'w.js.baum.weg.ordner', { name: r, n: d.dateien })) +
      (d.vortraege ? ' ' + T('w.js.baum.weg.darin', { n: d.vortraege }) : '') +
      (d.versteckt ? ' ' + T('w.js.baum.weg.versteckt') : '')));
    f.setAttribute('aria-label', f.textContent);
    var ja = f.appendChild(el('button', 'klein', T('w.js.baum.weg.ja')));
    var nein = f.appendChild(el('button', 'klein', T('w.js.baum.weg.nein')));
    function zu() { baumWeg = null; baumZeichnen(); }
    nein.addEventListener('click', zu);
    f.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') { ev.stopPropagation(); zu(); } });
    ja.addEventListener('click', function () {
      ja.disabled = nein.disabled = true;
      HOST.projektTun({ tun: 'loeschen', rel: r, marke: d.marke }).then(function (d) {
        baumWeg = null;
        if (d.fehler) { melden(d.fehler, 'schlecht'); baumNeu(); return; }
        melden(T('w.js.baum.weg.fertig', { name: name }), 'gut');
        baumVergessen(r);
        baumNeu();
      }).catch(function (e) { zu(); melden(T('w.js.baum.weg.nicht', { grund: e.message || e }), 'schlecht'); });
    });
  }

  /** Was gelöscht ist, steht auch sonst nirgends mehr: aufgeklappte Ordner,
      der gewählte Ordner, offene Dateien, die Quellen dieses Vortrags. */
  function baumVergessen(r) {
    function darin(x) { return x === r || String(x).indexOf(r + '/') === 0; }
    Object.keys(baumOffen).filter(darin).forEach(function (x) { delete baumOffen[x]; });
    baumMerken();
    if (baumWahl !== null && darin(baumWahl)) baumWahl = null;
    dateiReiter.map(function (x) { return x.rel; }).filter(darin).forEach(dateiSchliessen);
    var bleiben = quellen.filter(function (q) { return !darin(q); });
    if (bleiben.length === quellen.length || !HOST.quellenSetzen) return;
    HOST.quellenSetzen(bleiben).then(function (d) {
      if (d.fehler) { melden(d.fehler, 'schlecht'); return; }
      quellen = d.quellen || [];
      baumZeichnen();
      sendezeileSetzen();
    }).catch(function () { /* die Quelle gibt es nicht mehr - gelesen wird sie so nie */ });
  }

  /** Gehört eine Datei im Baum zu einem Vortrag? Die index.html neben einer
      folien.js (dieselbe Regel wie lesen.baum) und <Name>.slidewright neben
      dem Vortragsordner <Name>. Liefert dessen Pfad oder null. */
  function vortragZurDatei(ordner, name, eintraege) {
    if (/^index\.html$/i.test(name) && eintraege.some(function (x) { return !x.ordner && x.name === 'folien.js'; })) {
      return ordner;
    }
    var m = /^(.+)\.slidewright$/i.exec(name);
    if (m && eintraege.some(function (x) { return x.ordner && x.vortrag && x.name === m[1]; })) {
      return (ordner ? ordner + '/' : '') + m[1];
    }
    return null;
  }

  function quelleUmschalten(r) {
    var neu = quellen.indexOf(r) >= 0 ? quellen.filter(function (x) { return x !== r; }) : quellen.concat([r]);
    HOST.quellenSetzen(neu).then(function (d) {
      if (d.fehler) { melden(d.fehler, 'schlecht'); return; }
      quellen = d.quellen || [];
      baumZeichnen();
      sendezeileSetzen();
    }).catch(function (e) { melden('Quellen nicht gespeichert: ' + e, 'schlecht'); });
  }

  function vortragOeffnen(rel) {
    if (EINGEBETTET && HOST.reiterAuf) return reiterOeffnen(rel);
    projektTun({ tun: 'vortrag_oeffnen', rel: rel });
  }

  var ortVonHand = false;
  var vortragBasis = 'vortraege';      // wo „Neuer Vortrag“ ihn anlegt; im Baum der gewählte Ordner

  function vortragfeld(auf, basis) {
    E('vortragfeld').hidden = !auf;
    if (!auf) { if (E('themenwahl')) E('themenwahl').innerHTML = ''; return; }
    ortVonHand = false;
    // Ohne ausdrücklichen Ort wie seit 6a: vortraege/<Name>. Den im Baum
    // gewählten Ordner nimmt nur das „+“ des Baums - ein bloß aufgeklappter
    // Ordner wird nie still zum Ziel (sonst landete ein Vortrag in skript/)
    vortragBasis = typeof basis === 'string' ? basis : 'vortraege';
    E('vortragneuname').value = '';
    E('vortragneuort').value = '';
    E('vortragneuort').placeholder = (vortragBasis ? vortragBasis + '/' : '') + 'Pipelining';
    E('vortragfeldort').textContent = vortragBasis ? 'in „' + vortragBasis + '“' : 'in der Projektwurzel';
    E('vortragneuname').focus();
    themenZeigen();
  }

  /* Die Gestaltungsvorlagen (Nutzer, 18. Dezember 2026): drei Karten, jede
     mit derselben Musterfolie; ‹ › blaettert alle zugleich - so vergleicht
     man. Der Vortrag bekommt eine Kopie. */
  var MUSTERFOLIEN = 7;
  var themaGewaehlt = null;
  var themaFolie = 1;

  function themenZeigen() {
    if (!HOST.themen || !E('themenfeld')) return;
    HOST.themen().then(function (t) {
      if (E('vortragfeld').hidden || !t || !Array.isArray(t.namen)) return;
      themaGewaehlt = t.gewaehlt;
      themaFolie = 1;
      var box = E('themenwahl');
      box.innerHTML = '';
      var alle = t.namen.map(function (n) {
        return { wahl: n, titel: T('w.thema.' + n), hinweis: T('w.thema.' + n + '.fuer') };
      }).concat((t.eigene || []).map(function (e) {
        return { wahl: 'eigen:' + e.name, titel: e.name, eigen: e.name, css: e.css, fehler: e.fehler,
                 hinweis: e.fehler || T('w.thema.eigen') };
      }));
      alle.forEach(function (e) {
        var name = e.wahl;
        var karte = box.appendChild(el('label', 'themakarte' + (e.fehler ? ' kaputt' : '')));
        var bild = karte.appendChild(el('span', 'themabild'));
        var rahmen = el('iframe');
        rahmen.setAttribute('sandbox', 'allow-scripts');
        rahmen.setAttribute('tabindex', '-1');
        rahmen.setAttribute('aria-hidden', 'true');
        // Eine eigene reist als Name des Rahmens mit: Ihr CSS ist im Dienst
        // geprueft, und nur CSS - der Code ihrer Folien laeuft hier nie. Der
        // Name gilt nur, wenn er vor dem Einhaengen dasteht
        if (e.css) rahmen.name = e.css;
        bild.appendChild(rahmen);
        if (!e.fehler) {
          rahmen.src = 'themaschau.html?thema=' + (e.eigen ? 'eigen' : encodeURIComponent(name)) + '&sprache=' + window.SPRACHE;
        }
        var zeile = karte.appendChild(el('span', 'themazeile'));
        var wahl = zeile.appendChild(el('input'));
        wahl.type = 'radio';
        wahl.name = 'thema';
        wahl.value = name;
        wahl.checked = name === themaGewaehlt;
        wahl.disabled = !!e.fehler;
        wahl.addEventListener('change', function () { themaGewaehlt = name; });
        zeile.appendChild(el('b', '', e.titel));
        if (e.eigen) {
          var auf = zeile.appendChild(knopf(T('w.thema.aendern'), 'klein', function (ev) {
            ev.preventDefault();
            vorlageTun({ tun: 'vorlage_oeffnen', name: e.eigen });
          }));
          auf.type = 'button';
        }
        karte.appendChild(el('span', 'hinweis', e.hinweis));
      });
      E('themenfeld').hidden = false;
      E('vorlagenname').value = '';
      E('vorlagenort').textContent = t.ordner || '';
      E('vortragfeld').querySelector('.blatt').classList.add('mit-themen');
      themenEinpassen();
      themaBlaettern(0);
    }).catch(function () { /* dann ohne Auswahl, wie frueher */ });
  }

  /** Eine eigene Vorlage ist ein Vortrag im Projekt „Vorlagen“ - anlegen und
      aendern oeffnen dieses Projekt. */
  function vorlageTun(daten) {
    vortragfeld(false);
    projektTun(daten);
  }

  function vorlageAnlegen() {
    var name = E('vorlagenname').value.trim();
    if (!name) { melden(T('w.thema.name_fehlt'), 'schlecht'); E('vorlagenname').focus(); return; }
    vorlageTun({ tun: 'vorlage_neu', name: name, thema: themaGewaehlt });
  }

  function themenEinpassen() {
    Array.prototype.forEach.call(E('themenwahl').querySelectorAll('.themabild'), function (b) {
      if (b.clientWidth) b.firstChild.style.transform = 'scale(' + b.clientWidth / 1280 + ')';
    });
  }
  window.addEventListener('resize', function () { if (E('themenwahl')) themenEinpassen(); });

  function themaBlaettern(um) {
    themaFolie = (themaFolie - 1 + um + MUSTERFOLIEN) % MUSTERFOLIEN + 1;
    E('themafolie').textContent = themaFolie + ' / ' + MUSTERFOLIEN;
    Array.prototype.forEach.call(E('themenwahl').querySelectorAll('iframe'), function (r) {
      if (um) themaStellen(r);
    });
  }

  /** Der Rahmen hat keine Herkunft (sandbox), also '*' - es steht nur eine Nummer darin. */
  function themaStellen(rahmen) {
    rahmen.contentWindow.postMessage({ sw: 'gehe', folie: themaFolie }, '*');
  }

  // Wer blaettert, bevor ein Rahmen geladen ist, dessen Nachricht hoert noch
  // niemand - deshalb stellt sich jeder, sobald er bereit ist
  window.addEventListener('message', function (e) {
    if (!e.data || e.data.sw !== 'bereit' || !E('themenwahl')) return;
    Array.prototype.forEach.call(E('themenwahl').querySelectorAll('iframe'), function (r) {
      if (r.contentWindow === e.source && themaFolie !== 1) themaStellen(r);
    });
  });

  function vortragAnlegen() {
    var ort = E('vortragneuort').value.trim().replace(/\\/g, '/').replace(/^\/+|\/+$/g, '');
    if (!ort) { melden('Erst einen Namen oder Ordner eingeben.', 'schlecht'); E('vortragneuname').focus(); return; }
    // Der Name wird die Titelfolie - der Rest entsteht im Chat
    var titel = E('vortragneuname').value.trim() || ort.split('/').pop();
    vortragfeld(false);
    projektTun({ tun: 'vortrag_neu', rel: ort, titel: titel, thema: themaGewaehlt || undefined, reiter: EINGEBETTET || undefined });
  }

  function listeZeichnen(ul, liste, hier) {
    ul.innerHTML = '';
    liste.forEach(function (p) {
      var li = document.createElement('li');
      li.className = (p.pfad === hier ? 'hier' : '') + (p.fehlt ? ' fehlt' : '');
      var wahl = document.createElement('button');
      wahl.className = 'projektwahl';
      wahl.title = p.fehlt ? 'Diesen Ordner gibt es nicht mehr (oder ohne index.html)' : p.pfad;
      wahl.disabled = p.fehlt || p.pfad === hier;
      var n = document.createElement('span');
      n.className = 'pname';
      n.textContent = p.name;
      var o = document.createElement('span');
      o.className = 'portort';
      // Rechts abgeschnitten waere der Name weg - links kuerzen
      o.textContent = '\u200E' + p.pfad;
      wahl.appendChild(n);
      wahl.appendChild(o);
      wahl.addEventListener('click', function () { projektTun({ tun: 'oeffnen', pfad: p.pfad }); });
      // Im Explorer zeigen: Loeschen tut die Werkstatt nie - ein Projekt
      // sind die Unterlagen des Nutzers; dort geht es in den Papierkorb
      var zeigen = document.createElement('button');
      zeigen.className = 'zeigen nur-symbol';
      zeigen.innerHTML = symbol('ordner');
      zeigen.title = 'Im Explorer zeigen — dort lässt sich der Ordner löschen';
      zeigen.setAttribute('aria-label', 'Im Explorer zeigen: ' + p.name);
      zeigen.hidden = !!p.fehlt;
      zeigen.addEventListener('click', function (ev) {
        ev.stopPropagation();
        projektTun({ tun: 'zeigen', pfad: p.pfad });
      });
      var weg = document.createElement('button');
      weg.className = 'vergessen nur-symbol';
      weg.textContent = '✕';
      // Das offene Projekt bleibt in der Liste, solange es offen ist
      weg.disabled = p.pfad === hier;
      weg.title = p.pfad === hier ? 'Das offene Projekt — erst ein anderes öffnen, dann entfernen'
        : 'Aus der Liste entfernen — der Ordner auf der Platte bleibt, wie er ist';
      weg.setAttribute('aria-label', 'Aus der Liste entfernen: ' + p.name);
      weg.addEventListener('click', function (ev) {
        ev.stopPropagation();
        projektTun({ tun: 'vergessen', pfad: p.pfad });
      });
      li.appendChild(wahl);
      li.appendChild(zeigen);
      li.appendChild(weg);
      ul.appendChild(li);
    });
  }

  function projektwahl(auf) {
    E('projektwahl').hidden = !auf;
    E('b-projekt').setAttribute('aria-expanded', String(!!auf));
    if (auf) projekteLaden();
  }

  /** Ein Auftrag ans Gehaeuse - und was mit seiner Antwort geschieht. */
  function projektTun(daten) {
    if (daten.tun !== 'vergessen' && daten.tun !== 'zeigen' && E('speicherstand').classList.contains('offen')) {
      melden('Es gibt noch ungespeicherte Änderungen — kurz warten, dann noch einmal.', 'schlecht');
      return Promise.resolve();
    }
    var wechsel = daten.tun === 'oeffnen' || daten.tun === 'neu' || daten.tun === 'schliessen' ||
      daten.tun === 'vorlage_neu' || daten.tun === 'vorlage_oeffnen';
    // In der Huelle schliesst ein Projektwechsel alle Reiter - vorher fragen,
    // ob in einem anderen noch etwas ungespeichert ist oder arbeitet
    var frei = EINGEBETTET && wechsel ? huelleFragen('wechsel?') : Promise.resolve({ frei: true });
    return frei.then(function (f) {
      if (!f.frei) { melden(f.grund || 'Ein anderer Reiter ist noch nicht so weit.', 'schlecht'); return null; }
      return HOST.projektTun(daten);
    }).then(function (r) {
      if (!r) return;
      if (r.reiter && EINGEBETTET) { anHuelle({ art: 'reiter', kennung: r.reiter }); return; }
      if (r.adresse && EINGEBETTET) { anHuelle({ art: 'neu laden' }); return; }
      if (r.adresse) { location.replace(r.adresse); return; }
      if (r.rueckfrage) {
        E('rueckfrage').textContent = r.rueckfrage;
        E('rueckfeld').hidden = false;
        E('b-rueck-ja').onclick = function () {
          E('rueckfeld').hidden = true;
          projektTun(/^vorlage_/.test(daten.tun) ? Object.assign({}, daten, { bestaetigt: true })
            : { tun: 'oeffnen', pfad: r.pfad, bestaetigt: true });
        };
        E('b-rueck-ja').focus();
        return;
      }
      if (r.fehler) { melden(r.fehler, 'schlecht'); return; }
      if (r.liste) { projektStand = projektStand || {}; projektStand.liste = r.liste; projekteZeichnen(); }
      if (r.gezeigt) melden('Im Explorer geöffnet. Was du dort löschst, landet im Papierkorb.', 'gut');
    }).catch(function (e) { melden('Das ging nicht: ' + e, 'schlecht'); });
  }

  function ordnerfeld(auf) {
    E('ordnerfeld').hidden = !auf;
    if (!auf) return;
    E('ordnerneuort').value = baumWahl ? baumWahl + '/' : '';
    E('ordnerneuort').focus();
  }

  function ordnerAnlegen() {
    var rel = E('ordnerneuort').value.trim().replace(/\\/g, '/').replace(/^\/+|\/+$/g, '');
    if (!rel) { melden('Erst einen Namen eingeben.', 'schlecht'); return; }
    HOST.projektTun({ tun: 'ordner_neu', rel: rel }).then(function (r) {
      if (r.fehler) { melden(r.fehler, 'schlecht'); return; }
      ordnerfeld(false);
      melden('Ordner „' + r.ordner + '“ angelegt.', 'gut');
      if (typeof baumNeu === 'function') {
        // Den Weg zum neuen Ordner aufklappen, damit man ihn sieht
        var teile = String(r.ordner).split('/');
        for (var i = 1; i < teile.length; i++) baumOffen[teile.slice(0, i).join('/')] = true;
        baumMerken();
        baumNeu();
      }
    }).catch(function (e) { melden('Nicht angelegt: ' + (e.message || e), 'schlecht'); });
  }

  E('b-ordner-anlegen').addEventListener('click', ordnerAnlegen);
  E('b-ordner-zu').addEventListener('click', function () { ordnerfeld(false); });
  E('ordnerneuort').addEventListener('keydown', function (ev) {
    if (ev.key === 'Enter') { ev.preventDefault(); ordnerAnlegen(); }
    if (ev.key === 'Escape') ordnerfeld(false);
  });
  E('b-verbindung-zu').addEventListener('click', function () { verbindungsfeld(false); });

  E('b-vortrag-neu').addEventListener('click', function () { vortragfeld(true); });
  E('b-start-vortrag').addEventListener('click', function () { vortragfeld(true); });
  E('b-vortrag-anlegen').addEventListener('click', vortragAnlegen);
  E('b-vortrag-zu').addEventListener('click', function () { vortragfeld(false); });
  if (E('themenfeld')) {
    E('b-vorlage-neu').addEventListener('click', vorlageAnlegen);
    E('b-thema-zurueck').addEventListener('click', function () { themaBlaettern(-1); });
    E('b-thema-weiter').addEventListener('click', function () { themaBlaettern(1); });
  }
  E('vortragneuname').addEventListener('input', function () {
    var n = E('vortragneuname').value.trim();
    if (!ortVonHand) E('vortragneuort').value = n ? (vortragBasis ? vortragBasis + '/' : '') + n : '';
  });
  E('vortragneuort').addEventListener('input', function () { ortVonHand = true; });
  ['vortragneuname', 'vortragneuort'].forEach(function (id) {
    E(id).addEventListener('keydown', function (ev) {
      if (ev.key === 'Enter') { ev.preventDefault(); vortragAnlegen(); }
      if (ev.key === 'Escape') vortragfeld(false);
    });
  });
  E('b-einstellungen').addEventListener('click', function () { einstellfeld(true); });
  E('b-einstellungen-zu').addEventListener('click', function () { einstellfeld(false); });
  E('b-einstellungen-speichern').addEventListener('click', einstellungenSpeichern);
  E('b-desktop-freigabe').addEventListener('click', function () {
    var s = desktop.stand;
    if (!s) return;
    if (s.freigegeben) { desktop.frage = 0; desktopTun('entziehen'); return; }
    if (!desktop.frage) {
      // Zweiter Klick: Claude Desktop ist ein fremdes Programm mit eigenen
      // Werkzeugen, Erinnerungen und Konnektoren - was es liest, verlaesst
      // diesen Rechner ueber das Konto von Claude Desktop
      desktop.frage = setTimeout(function () { desktop.frage = 0; desktopAnzeigen(); }, 8000);
      E('b-desktop-freigabe').textContent = 'Wirklich freigeben';
      E('desktophinweis').textContent = 'Claude Desktop darf dann alles in „' + projektName + '“ lesen, was ' +
        'auch das Modell der Werkstatt lesen darf, und schickt es an dein Claude-Konto — mit dessen ' +
        'Einstellungen, Erinnerungen und Konnektoren. Noch einmal klicken zum Freigeben.';
      return;
    }
    clearTimeout(desktop.frage);
    desktop.frage = 0;
    desktopTun('freigeben');
  });
  E('b-desktop-einrichten').addEventListener('click', function () { desktopTun('einrichten'); });
  E('b-desktop-halt').addEventListener('click', function () {
    if (desktop.stand) desktopTun(desktop.stand.halt ? 'weiter' : 'anhalten');
  });
  if (HOST.desktopStand) desktopNachfragen();
  ['anfrage', 'bau'].forEach(function (n) {
    E('grenze-' + n + '-an').addEventListener('change', function () {
      E('grenze-' + n).disabled = !this.checked;
      if (this.checked) E('grenze-' + n).focus();
    });
    E('grenze-' + n).addEventListener('keydown', function (ev) {
      if (ev.key === 'Enter') { ev.preventDefault(); einstellungenSpeichern(); }
    });
  });
  E('b-projekt').addEventListener('click', function () { projektwahl(E('projektwahl').hidden); });
  E('b-baum-vortrag').addEventListener('click', function () {
    vortragfeld(true, baumWahl !== null ? baumWahl : 'vortraege');
  });
  E('b-baum-neu').addEventListener('click', baumNeu);
  E('b-baum-ordner').addEventListener('click', function () { ordnerfeld(true); });
  E('b-projekt-oeffnen').addEventListener('click', function () {
    projektwahl(false);
    projektTun({ tun: 'oeffnen' });
  });
  E('b-start-oeffnen').addEventListener('click', function () { projektTun({ tun: 'oeffnen' }); });
  E('b-rueck-nein').addEventListener('click', function () { E('rueckfeld').hidden = true; });
  document.addEventListener('click', function (ev) {
    if (!E('projektwahl').hidden && !E('projektkopf').contains(ev.target)) projektwahl(false);
  });
  document.addEventListener('keydown', function (ev) {
    if (ev.key !== 'Escape') return;
    projektwahl(false);
    E('rueckfeld').hidden = true;
    E('vortragfeld').hidden = true;
    E('einstellfeld').hidden = true;
    E('verbindungsfeld').hidden = true;
    E('ordnerfeld').hidden = true;
  });

  /* ------------------------------------------- Ganzer Vortrag (6b) */

  /* Ablauf (CLAUDE.md, Fahrplan 6b): Gliederung -> bearbeiten -> Folie fuer
     Folie bauen, jede im Probelauf -> durchblaettern -> Alle uebernehmen.
     Geschrieben wird erst beim letzten Klick, ueber denselben Weg wie
     jede Aenderung (Schnappschuss im Gehaeuse). Bei einem neuen Vortrag
     ist das Durchblaettern der Diff (Regel 7): Jedes Byte, das geschrieben
     wird, steht in einer Folie, deren Quelltext sich aufklappen laesst. */

  var bau = null;               // der laufende Bau, oder null

  function kannBauen() {
    return kannKi() && typeof BAU !== 'undefined' && !!(HOST.bauSichern && HOST.readmeSchreiben &&
      HOST.kiRunde && HOST.schreiben);
  }

  function bauNr() {
    return 'b' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  }

  /** Was gesichert wird: alles ausser den Bildern - die entstehen neu. */
  /** Nutzung zusammenzaehlen - fuer den Zwischenstand und den Messlauf. */
  function nutzungDazu(alt, neu) {
    if (!neu) return alt || null;
    var a = alt || { ein: 0, aus: 0, cache_gelesen: 0, anfragen: 0 };
    return { ein: a.ein + (neu.ein || 0), aus: a.aus + (neu.aus || 0),
             cache_gelesen: a.cache_gelesen + (neu.cache_gelesen || 0), anfragen: a.anfragen + 1 };
  }

  function bauSichern() {
    if (!bau) return;
    var stand = {
      nr: bau.nr, wunsch: bau.wunsch, titel: bau.titel, dauer: bau.dauer, zeit: bau.zeit,
      gliederung: bau.gliederungStand || null,
      folien: bau.folien.map(function (f) {
        return { titel: f.titel, kernaussage: f.kernaussage, quellen: f.quellen, titelfolie: !!f.titelfolie,
                 notizen: f.notizen || '', status: f.status === 'laeuft' ? 'offen' : f.status,
                 objekt: f.objekt || '', css: f.css || '', antwort: f.antwort || '', hinweise: f.hinweise || [],
                 befund: f.befund || '', befundArt: f.befundArt || '', gelesen: f.gelesen || [],
                 nutzung: f.nutzung || null, ms: f.ms || 0 };
      })
    };
    HOST.bauSichern(bau.nr, stand).catch(function (e) { melden('Zwischenstand nicht gesichert: ' + e, 'schlecht'); });
  }

  function bauFolieNeu(f) {
    return { titel: f.titel, kernaussage: f.kernaussage || '', quellen: f.quellen || [], status: f.status || 'offen',
             titelfolie: f.titelfolie === true, notizen: f.notizen || '',
             objekt: f.objekt || '', css: f.css || '', antwort: f.antwort || '', hinweise: f.hinweise || [], befund: f.befund || '',
             befundArt: f.befundArt || '', gelesen: f.gelesen || [], bild: '',
             nutzung: f.nutzung || null, ms: f.ms || 0 };
  }

  function el(tag, klasse, text) {
    var e = document.createElement(tag);
    if (klasse) e.className = klasse;
    if (text !== undefined) e.textContent = text;
    return e;
  }

  function knopf(text, klasse, fn) {
    var b = el('button', klasse || 'klein', text);
    b.addEventListener('click', fn);
    return b;
  }

  /** Die Karte des Baus im Chat - eine, die sich je nach Phase neu zeichnet. */
  function bauKarte() {
    if (bau.karte && bau.karte.parentNode) return bau.karte;
    var leer = E('chatverlauf').querySelector('.leer:not(.geladen)');
    if (leer) leer.remove();
    var k = el('div', 'nachricht karte-bau');
    k.appendChild(el('div', 'wer', T('w.ab.neuer_vortrag')));
    bau.kopf = k.appendChild(el('div', 'text'));
    // Erst Balken und Folien, darunter die laufenden Anfragen - sonst
    // schieben drei Wartezeilen den Stand aus dem Blick (Nutzer, 27.11.)
    bau.inhalt = k.appendChild(el('div', 'bauinhalt'));
    bau.lauf = k.appendChild(el('div', 'baulauf'));
    E('chatverlauf').appendChild(k);
    bau.karte = k;
    return k;
  }

  function bauRollen() { E('chatverlauf').scrollTop = E('chatverlauf').scrollHeight; }

  function bauOrt() {
    return { helfer: vorschauNamen('H'), bilder: vorschauNamen('BILD'), bauteile: bauteileFuerKi() };
  }

  /* ------------------------------------------------------ 1. Gliederung */

  function bauStarten() {
    var wunsch = E('chateingabe').value.trim();
    if (kiLaeuft || bau && bau.laeuft) return;
    var hindernis = kiHindernis();
    if (hindernis) { melden(hindernis, 'schlecht'); return; }
    if (!wunsch) {
      melden('Erst beschreiben, was der Vortrag zeigen soll - etwa „Vortrag zu skript/kapitel3.md, 45 Minuten“.', 'schlecht');
      E('chateingabe').focus();
      return;
    }
    E('chateingabe').value = '';
    protokoll('bau', { schritt: 'start' });
    chatSagen('ich', T('w.ab.vor_bau') + wunsch);
    // „15 Minuten“, „45 min“, „1 Stunde“ im Wunsch: das ist die Dauer
    var m = /(\d{1,3})\s*(min\b|minuten|stunden?|h\b)/i.exec(wunsch);
    var dauer = m ? parseInt(m[1], 10) * (/^(stunde|h)/i.test(m[2]) ? 60 : 1) : 20;
    bau = { nr: bauNr(), wunsch: wunsch, titel: '', dauer: Math.max(1, Math.min(600, dauer)),
            zeit: jetztText(), folien: [], laeuft: true };
    bauKarte();
    bau.kopf.textContent = 'Das Modell liest im Projekt und schlägt eine Gliederung vor …';
    var anfrage = BAU.gliederungAnfrage({ wunsch: wunsch, vortrag: projektName, projekt: projektName,
                                           dauer: bau.dauer, lesen: lesenAn(), quellen: quellen });
    sendezeileAus(anfrage, true);
    bauLaeuft(true);
    var warte = bau.lauf.appendChild(el('div', 'wartet'));
    var t0 = Date.now();
    modellFragen(anfrage, warte, { bau: bau.nr }).then(function (r) {
      warte.remove();
      bauLaeuft(false);
      bau.gliederungStand = { gelesen: r.gelesen || [], nutzung: nutzungDazu(null, r.nutzung), ms: Date.now() - t0 };
      if (!r.ok) {
        bau.kopf.textContent = 'Keine Gliederung: ' + (r.fehler || 'unbekannter Fehler');
        bau.laeuft = false;
        kiFehlerFolgen(r);
        return;
      }
      var g = BAU.gliederungPruefen(r.antwort, r.gelesen || []);
      if (r.gelesen && r.gelesen.length) bau.lauf.appendChild(leselisteKarte(r.gelesen));
      if (g.fehler || g.leer) {
        bau.kopf.textContent = (g.antwort ? g.antwort + ' ' : '') + (g.fehler || '');
        bau.laeuft = false;
        return;
      }
      bau.titel = g.titel;
      bau.folien = g.folien.map(bauFolieNeu);
      bau.kopf.textContent = g.antwort || '';
      bau.laeuft = false;
      bauSichern();
      gliederungZeigen();
    }).catch(function (e) {
      warte.remove();
      bauLaeuft(false);
      bau.laeuft = false;
      bau.kopf.textContent = 'Das Gehäuse antwortet nicht: ' + e;
    });
  }

  function bauLaeuft(an) { laeuftSetzen(an); }

  function quellenText(f) {
    return f.quellen.length ? f.quellen.map(function (q) { return BAU.quelleText(q) + (q.gelesen ? '' : ' ?'); }).join(', ') : '—';
  }

  function gliederungZeigen() {
    var box = bau.inhalt;
    box.innerHTML = '';
    var kopf = box.appendChild(el('div', 'baukopf'));
    var titel = kopf.appendChild(el('input', 'bautitel'));
    titel.value = bau.titel;
    titel.setAttribute('aria-label', 'Titel des Vortrags');
    titel.addEventListener('input', function () {
      // Die Titelfolie heisst wie der Vortrag - solange sie niemand umbenannt hat
      bau.folien.forEach(function (f, i) {
        if (!f.titelfolie || f.titel !== bau.titel) return;
        f.titel = titel.value;
        box.querySelectorAll('.gtitel')[i].value = titel.value;
      });
      bau.titel = titel.value;
    });
    var dauer = kopf.appendChild(el('input', 'baudauer'));
    dauer.type = 'number'; dauer.min = '1'; dauer.max = '600'; dauer.value = String(bau.dauer);
    dauer.setAttribute('aria-label', T('w.ab.dauer_label'));
    dauer.addEventListener('input', function () { bau.dauer = parseInt(dauer.value, 10) || 20; });
    kopf.appendChild(el('span', 'hinweis', T('w.ab.minuten')));

    var ol = box.appendChild(el('ol', 'gliederung'));
    bau.folien.forEach(function (f, i) {
      var li = ol.appendChild(el('li'));
      var t = li.appendChild(el('input', 'gtitel'));
      t.value = f.titel;
      t.setAttribute('aria-label', T('w.ab.titel_label', { n: i + 1 }));
      t.addEventListener('input', function () { f.titel = t.value; });
      var k = li.appendChild(el('input', 'gkern'));
      k.value = f.kernaussage;
      k.setAttribute('aria-label', T('w.ab.kern_label', { n: i + 1 }));
      k.addEventListener('input', function () { f.kernaussage = k.value; });
      var q = li.appendChild(el('span', 'gquellen', f.titelfolie ? T('w.ab.titelfolie') : quellenText(f)));
      q.title = f.titelfolie ? T('w.ab.titelfolie_title') : T('w.ab.quellen_title');
      var tasten = li.appendChild(el('span', 'gtasten'));
      tasten.appendChild(knopf('↑', 'klein', function () {
        if (i > 0) { bau.folien.splice(i - 1, 0, bau.folien.splice(i, 1)[0]); gliederungZeigen(); }
      })).disabled = i === 0;
      tasten.appendChild(knopf('↓', 'klein', function () {
        if (i < bau.folien.length - 1) { bau.folien.splice(i + 1, 0, bau.folien.splice(i, 1)[0]); gliederungZeigen(); }
      })).disabled = i === bau.folien.length - 1;
      tasten.appendChild(knopf('✕', 'klein', function () {
        bau.folien.splice(i, 1); gliederungZeigen();
      })).title = T('w.ab.streichen');
    });
    var fuss = box.appendChild(el('div', 'knoepfe'));
    fuss.appendChild(knopf(T('w.ab.plus_folie'), 'klein', function () {
      bau.folien.push(bauFolieNeu({ titel: T('w.ab.neue_folie'), kernaussage: '', quellen: [] }));
      gliederungZeigen();
    }));
    var los = fuss.appendChild(knopf(T('w.ab.folien_bauen', { n: bau.folien.length }), 'speichern', function () {
      bau.folien = bau.folien.filter(function (f) { return f.titel.trim(); });
      if (bau.folien.length < BAU.FOLIEN_MIN) { melden(T('w.ab.mindestens', { n: BAU.FOLIEN_MIN }), 'schlecht'); return; }
      bauSichern();
      folienBauen();
    }));
    los.disabled = bau.folien.length < BAU.FOLIEN_MIN;
    fuss.appendChild(knopf(T('w.ab.verwerfen'), '', bauVerwerfen));
    box.appendChild(el('p', 'hinweis', T('w.ab.eine_anfrage')));
    bauRollen();
  }

  function bauVerwerfen() {
    if (!bau) return;
    HOST.bauSichern(bau.nr, null).catch(function () { /* nichts zu verwerfen */ });
    if (bau.karte) bau.karte.querySelector('.wer').textContent = T('w.ab.neuer_vortrag_verworfen');
    if (bau.inhalt) bau.inhalt.innerHTML = '';
    bau = null;
  }

  /* ---------------------------------------------------- 2. Folien bauen */

  function folienBauen() {
    var hindernis = kiHindernis();
    if (hindernis) { melden(hindernis, 'schlecht'); return; }
    bau.laeuft = true;
    bau.stopp = false;
    bau.abbruch = null;
    bauLaeuft(true);
    bauUebersicht();
    var offen = bau.folien.map(function (f, i) { return i; })
      .filter(function (i) { return bau.folien[i].status === 'offen' || bau.folien[i].status === 'fehler'; });
    // Mehrere Folien zugleich (Nutzer, 27. November 2026: „das Bauen dauert
    // zu lange“). Die erste offene baut allein - sie ist das Vorbild für Ton
    // und Aufbau der übrigen (sie bekommen die nächste fertige davor als
    // <vorige>). Danach BAU_ZUGLEICH auf einmal: so viele Runden lässt der
    // Dienst zu (RUNDEN_ZUGLEICH, wegen der sechs Verbindungen je Herkunft).
    // Die Titelfolie setzt Slidewright selbst, sie ist kein Vorbild.
    var naechste = 0, laufend = 0, inhaltBegonnen = false;
    function eins(i) {
      laufend++;
      folieBauen(i, 0).then(function () {
        laufend--;
        bauSichern();
        bauUebersicht();
        weiter();
      });
    }
    function weiter() {
      if (bau.stopp || naechste >= offen.length) {
        if (laufend) return;
        bau.laeuft = false;
        bauLaeuft(false);
        protokoll('bau', {
          schritt: bau.abbruch ? 'abgebrochen' : bau.stopp ? 'angehalten' : 'fertig',
          folien: bau.folien.length,
          fertig: bau.folien.filter(function (x) { return x.status === 'fertig'; }).length,
          befund: bau.folien.filter(function (x) { return x.status === 'fertig' && x.befund; }).length,
          gescheitert: bau.folien.filter(function (x) { return x.status === 'fehler'; }).length
        });
        bau.kopf.textContent = bau.abbruch ? T('w.ab.bau_angehalten', { grund: bau.abbruch }) :
          bau.stopp ? T('w.ab.angehalten') : T('w.ab.fertig_gebaut');
        bauUebersicht();
        return;
      }
      // Allein nur, solange es noch kein Vorbild gibt - beim Fortsetzen
      // ist schon eine fertig, dann gleich BAU_ZUGLEICH (Nutzer, 27.11.:
      // „es war nur ein Kreis“)
      var vorbild = bau.folien.some(function (f) { return f.status === 'fertig' && !f.titelfolie; });
      var grenze = !inhaltBegonnen && !vorbild ? 1 : BAU_ZUGLEICH;
      while (laufend < grenze && naechste < offen.length && !bau.stopp) {
        if (!bau.folien[offen[naechste]].titelfolie) inhaltBegonnen = true;
        eins(offen[naechste++]);
      }
    }
    weiter();
  }

  var BAU_ZUGLEICH = 3;

  /** Ein Grund, an dem jede weitere Folie scheitern wuerde (Limit,
      Anmeldung, Guthaben, dauerhaft keine Verbindung): Der Bau haelt an,
      diese Folie und alle uebrigen bleiben offen - nach dem Anmelden oder
      wenn das Limit wieder frei ist, baut „Weiter bauen“ genau dort weiter. */
  function bauAbbrechen(f, r) {
    f.status = 'offen';
    f.befund = '';
    if (!bau.abbruch) {
      bau.abbruch = r.fehler || 'Unbekannter Fehler.';
      kiFehlerFolgen(r);
    }
    bau.stopp = true;
    // Die anderen laufenden Folien anhalten - sie scheiterten sonst am selben Grund
    Array.prototype.forEach.call(bau.lauf.querySelectorAll('.wartet .stopp'), function (k) {
      if (!k.disabled) k.click();
    });
    return null;
  }

  /** Welche Folien gerade gebaut werden - für die Kopfzeile der Karte. */
  function bauKopfLaufend() {
    var nr = [];
    bau.folien.forEach(function (f, i) { if (f.status === 'laeuft') nr.push(i + 1); });
    if (!nr.length) return;
    bau.kopf.textContent = (nr.length === 1 ? 'Baue Folie ' : 'Baue Folien ') + nr.join(', ') + ' von ' +
      bau.folien.length + ' …';
  }

  /** Die Titelfolie: ohne Anfrage ans Modell, aber durch dieselbe Pruefung
      und denselben Probelauf wie jede andere. */
  function titelfolieBauen(f) {
    var ort = bauOrt();
    var t = BAU.titelFolie(f, !!HOST.css);
    var schlecht = function (grund) { f.status = 'fehler'; f.befund = grund; f.befundArt = 'schlecht'; };
    var p = BAU.foliePruefen({ antwort: '', folie: t.objekt, quellen: [], css: t.css },
                             { helfer: ort.helfer, bilder: ort.bilder, bauteile: ort.bauteile,
                               gliederung: { folien: [] }, nr: 0 });
    if (p.fehler) { schlecht(p.fehler); return Promise.resolve(); }
    return probeSicher(BAU.satzBauen(bau.titel, bau.dauer, [p.objekt]), 1, bauCss([p.css])).then(function (r) {
      var b = probeBefund(r, 0);
      if (b.art === 'schlecht') { schlecht('Probelauf: ' + b.text); return; }
      f.status = 'fertig';
      f.objekt = p.objekt;
      f.css = p.css;
      f.antwort = '';
      f.hinweise = [];
      f.befund = b.text;
      f.befundArt = b.art;
      f.bild = r.bild || '';
    }).catch(function (e) { schlecht('Das Gehäuse antwortet nicht: ' + e); });
  }

  function folieBauen(i, versuch, bisher) {
    var f = bau.folien[i];
    f.status = 'laeuft';
    bauKopfLaufend();
    bauUebersicht();
    if (f.titelfolie) return titelfolieBauen(f);
    var vorige = '';
    for (var j = i - 1; j >= 0; j--) if (bau.folien[j].status === 'fertig' && !bau.folien[j].titelfolie) { vorige = bau.folien[j].objekt; break; }
    var ort = bauOrt();
    var anfrage = BAU.folieAnfrage({ gliederung: bau, nr: i, vorige: vorige, wunsch: bau.wunsch,
                                     anleitung: anleitungMd, helfer: ort.helfer, bilder: ort.bilder,
                                     bauteile: ort.bauteile, quellen: quellen, vorbilder: folienVorbilder, muster: musterText,
                                     lesen: lesenAn(), probieren: kannProbieren(), bisher: bisher || '',
                                     eigenCss: cssStand ? cssStand.text : undefined });
    sendezeileAus(anfrage, true);
    // Je laufende Folie eine Wartezeile - mehrere laufen zugleich
    var warte = bau.lauf.appendChild(el('div', 'wartet'));
    warte.appendChild(el('div', 'wartetitel', 'Folie ' + (i + 1) + ': ' + f.titel + (versuch ? ' (zweiter Versuch)' : '')));
    var t0 = Date.now();
    return modellFragen(anfrage, warte, { bau: bau.nr }).then(function (r) {
      warte.remove();
      // Der Dienst laesst nur so viele Runden zu - ist gerade eine in einem
      // anderen Reiter dazwischengekommen: kurz warten, derselbe Versuch
      if (!r.ok && /Es laufen schon/.test(r.fehler || '') && !bau.stopp) {
        return new Promise(function (ok) { setTimeout(ok, 2500); }).then(function () {
          return folieBauen(i, versuch, bisher);
        });
      }
      f.gelesen = (f.gelesen || []).concat(r.gelesen || []);
      f.nutzung = nutzungDazu(f.nutzung, r.nutzung);
      f.ms = (f.ms || 0) + (Date.now() - t0);
      if (!r.ok && (r.art === 'angehalten' || (bau.stopp && /Angehalten/.test(r.fehler || '')))) {
        f.status = 'offen';                      // angehalten ist nicht gescheitert
        return null;
      }
      if (!r.ok && ART_DAUERHAFT[r.art]) return bauAbbrechen(f, r);
      if (!r.ok && ART_GLEICH[r.art] && !bau.stopp) {
        f.wiederholt = (f.wiederholt || 0) + 1;
        if (f.wiederholt > GLEICH_PAUSEN.length) {
          return bauAbbrechen(f, { fehler: r.fehler + ' (' + GLEICH_PAUSEN.length + '-mal neu versucht)',
                                   art: r.art });
        }
        var pause = GLEICH_PAUSEN[f.wiederholt - 1];
        var pw = bau.lauf.appendChild(el('div', 'wartet'));
        pw.appendChild(el('div', 'wartetitel', 'Folie ' + (i + 1) + ': ' + r.fehler + ' Neuer Versuch in ' +
                          (pause / 1000) + ' s …'));
        return new Promise(function (ok) { setTimeout(ok, pause); }).then(function () {
          pw.remove();
          if (bau.stopp) { f.status = 'offen'; return null; }
          return folieBauen(i, versuch, bisher);
        });
      }
      if (!r.ok) return fehlschlag(r.fehler || 'Keine Antwort.');
      delete f.wiederholt;
      var p = BAU.foliePruefen(r.antwort, { helfer: ort.helfer, bilder: ort.bilder, bauteile: ort.bauteile,
                                           gliederung: bau, nr: i,
                                           wunsch: bau.wunsch, gelesen: r.gelesen || [] });
      if (p.fehler) return fehlschlag(p.fehler);
      if (p.css && !HOST.css) return fehlschlag('eigen.css lässt sich hier nicht ändern - ohne CSS bauen.');
      return probeSicher(BAU.satzBauen(bau.titel, bau.dauer, [p.objekt]), 1, bauCss([p.css])).then(function (pr) {
        var befund = probeBefund(pr, 0);
        if (befund.art === 'schlecht') return fehlschlag('Probelauf: ' + befund.text);
        // Ein Bauteil mit falschen Optionen zeigt einen Befund statt sich selbst -
        // einmal mit dem Grund noch einmal fragen (Fahrplan 7)
        var btFehler = (pr.fehler || []).map(String).filter(function (z) { return /^Bauteil /.test(z); });
        if (btFehler.length && versuch === 0) return fehlschlag('Probelauf: ' + btFehler.join(' · '));
        var ergebnis = {
          objekt: p.objekt,
          css: p.css || '',
          antwort: p.antwort,
          hinweise: p.hinweise,
          quellen: p.quellen.length ? p.quellen.map(function (q) {
            return { pfad: q, gelesen: (r.gelesen || []).some(function (e) { return e.art === 'lesen' && e.pfad === q; }) };
          }) : f.quellen,
          befund: befund.text,
          befundArt: befund.art,
          bild: pr.bild || ''
        };
        // Zu hoch: Der Probelauf misst es, aber bleibt die Folie so, laeuft
        // sie im Vortrag unten hinaus (und mittig gesetzt auch oben ueber
        // den Titel). Einmal mit dem Mass noch einmal fragen; der erste
        // Versuch bleibt als Rueckfall, falls der zweite gar nichts bringt.
        var pb = (pr.befunde || [])[0] || {};
        var zuHoch = pb.ueberstand || 0;
        if (zuHoch > 0 && versuch === 0) {
          f.rueckfall = ergebnis;
          return fehlschlag('Probelauf: Die Folie ist ' + zuHoch + ' px höher als die Bühne (720 px) - ' +
            'auch mit allen Schritten sichtbar muss sie passen. Weniger Inhalt, kürzere Texte, ' +
            'kleinere Codeblöcke oder zwei Spalten statt einer langen.');
        }
        // Ebenso, wenn der Inhalt in Titel/Lead oder die Fusszeile ragt: Er
        // ist hoeher als sein Bereich und quillt mittig gesetzt nach beiden
        // Seiten (gesehen beim OOP-Vortrag: ein SVG-Kasten ueber dem Titel)
        // Seit kern-fassung 4 auch der untere Rand der Buehne (Foliennummer,
        // Steuerung); ein altes kern/ meldet ueberRand nicht - dann 0
        var ragt = Math.max(pb.ueberKopf || 0, pb.ueberFuss || 0, pb.ueberRand || 0);
        if (ragt > 0 && versuch === 0) {
          f.rueckfall = ergebnis;
          return fehlschlag('Probelauf: Der Inhalt ist zu hoch für seinen Bereich - er ragt ' +
            (pb.ueberKopf || 0) + ' px in Titel und Lead, ' + (pb.ueberFuss || 0) + ' px in die Fußzeile ' +
            'und ' + (pb.ueberRand || 0) + ' px in den unteren Rand der Bühne (Foliennummer, Steuerung) ' +
            '(alle Schritte sichtbar). Um mindestens ' +
            Math.max((pb.ueberKopf || 0) + (pb.ueberFuss || 0), pb.ueberRand || 0) +
            ' px niedriger: weniger Zeilen, kleinere Zeichnung (viewBox statt fester Höhe), zwei Spalten.');
        }
        // Nichts zum Bedienen und kein Grund (Regel 8, seit 5. Dezember 2026 -
        // vorher Schritte): einmal mit dem Befund noch einmal, der erste
        // Versuch bleibt als Rueckfall. Die erste Folie ist die Titelfolie;
        // wer den Grund in antwort nennt, wird nicht gefragt. Ein altes kern/
        // meldet bedienbar nicht - dann nie.
        if (pb.bedienbar === 0 && i > 0 && versuch === 0 &&
            !/ohne Bedienung|keine Bedienung|nichts zu(m)? bedienen|without (any )?(controls?|interaction)|no (controls?|interaction)|nothing to (operate|control|interact)/i
              .test(p.antwort || '')) {
          f.rueckfall = ergebnis;
          return fehlschlag('Probelauf: Auf der Folie gibt es nichts zum Bedienen. Steckt darin eine Größe, ' +
            'die sich ändern lässt (Formel, Parameter, Bedingung, Zustand), bau einen Regler, Knöpfe oder ' +
            'nimm ein passendes Bauteil (Regel 8). Hat die Folie keine solche Größe, liefere sie wieder und ' +
            'nenne den Grund in antwort („ohne Bedienung, weil …“).');
        }
        annehmen(ergebnis);
      });
    }).catch(function (e) {
      warte.remove();
      return fehlschlag('Das Gehäuse antwortet nicht: ' + e);
    });

    function annehmen(e) {
      delete f.rueckfall;
      f.status = 'fertig';
      f.objekt = e.objekt;
      f.css = e.css || '';
      f.antwort = e.antwort;
      f.hinweise = e.hinweise;
      f.quellen = e.quellen;
      f.befund = e.befund;
      f.befundArt = e.befundArt;
      f.bild = e.bild;
    }

    function fehlschlag(grund) {
      // Einmal von selbst noch einmal - mit dem Grund als <bisher>
      if (versuch === 0 && !bau.stopp && !/Angehalten/.test(grund)) return folieBauen(i, 1, grund);
      // Der zweite Versuch scheitert, der erste lief nur zu hoch: lieber die
      // Folie mit Befund als keine
      if (f.rueckfall) {
        var e = f.rueckfall;
        e.befund += ' · zweiter Versuch: ' + grund;
        annehmen(e);
        return null;
      }
      f.status = 'fehler';
      f.befund = grund;
      f.befundArt = 'schlecht';
      return null;
    }
  }

  /** Inhalt, der in Kopf oder Fusszeile ragt (Pruefbefund seit 27.11.) -
      scrollHeight sah das nicht, die Schrift lag ueber dem Titel. */
  function ragtText(b) {
    var t = [];
    if (b.ueberKopf > 0) t.push('ragt ' + b.ueberKopf + ' px in Titel und Lead');
    if (b.ueberFuss > 0) t.push('ragt ' + b.ueberFuss + ' px in die Fußzeile');
    if (b.ueberRand > 0) t.push(T('w.ab.ragt_rand', { px: b.ueberRand }));
    return t;
  }

  /** Die eigen.css fuer einen Probelauf beim Bau: die jetzige, darin die
      Regeln dieser Folien eingearbeitet - undefined, wenn keine dazukommt. */
  function bauCss(teile) {
    var css = (teile || []).map(function (t) { return (t || '').trim(); }).filter(Boolean).join('\n');
    return css ? KI.cssAnhaengen(cssStand && typeof cssStand.text === 'string' ? cssStand.text : '', css) : undefined;
  }

  /** HOST.probe, aber ein Probelauf ohne Befund und ohne Fehler wird
      einmal wiederholt: Dann hat sich Chrome unter Last nicht rechtzeitig
      gemeldet, die Folie ist nicht schuld (gesehen 28.11. beim Bau mit drei
      Folien zugleich - eine gute Folie galt als gescheitert). */
  function probeSicher(text, folie, css, thema) {
    var leer = function (r) { return r && r.ok && !r.befunde && !(r.fehler || []).length; };
    return HOST.probe(text, folie, css, thema).then(function (r) {
      if (!leer(r)) return r;
      return new Promise(function (fertig) { setTimeout(fertig, 1000); }).then(function () {
        return HOST.probe(text, folie, css, thema);
      });
    });
  }

  /** Befund aus dem Probelauf, wie bei der Karte eines Vorschlags. */
  function probeBefund(r, nr) {
    var fehler = (r.fehler || []).map(String);
    if (!r.ok || !r.befunde) {
      return { art: 'schlecht', text: fehler.length ? 'läuft nicht: ' + fehler.join(' · ') : 'baut sich nicht auf' };
    }
    var b = r.befunde[nr] || {};
    var teile = [];
    if (fehler.length) teile.push('wirft unterwegs: ' + fehler.join(' · '));
    if (b.ueberstand > 0) teile.push('läuft ' + b.ueberstand + ' px unten aus der Bühne');
    teile.push.apply(teile, ragtText(b));
    if (b.leer) teile.push('zeigt nichts an');
    return teile.length ? { art: 'warn', text: teile.join(' · ') } : { art: 'gut', text: 'läuft, passt auf die Bühne' };
  }

  /* ------------------------------------------ 3. Durchblaettern, uebernehmen */

  var STATUS = { offen: '·', laeuft: '⟳', fertig: '✓', fehler: '✕', weg: '–' };

  function bauUebersicht() {
    var box = bau.inhalt;
    box.innerHTML = '';
    var fertig = bau.folien.filter(function (f) { return f.status === 'fertig'; }).length;
    var mit = bau.folien.filter(function (f) { return f.status !== 'weg'; }).length;
    var befundZahl = bau.folien.filter(function (f) { return f.status === 'fertig' && f.befundArt === 'warn'; }).length;
    box.appendChild(el('div', 'baustand', T('w.ab.baustand', { titel: bau.titel, fertig: fertig, mit: mit }) +
      (befundZahl ? T('w.ab.baustand_befund', { n: befundZahl }) : '')));
    // Ein Abschnitt je Folie: man sieht, wie weit es ist und woran gerade
    // gebaut wird - auch wenn drei zugleich laufen
    var balken = box.appendChild(el('div', 'baubalken'));
    balken.setAttribute('role', 'img');
    balken.setAttribute('aria-label', T('w.ab.bau_fortschritt', { fertig: fertig, mit: mit }));
    bau.folien.forEach(function (f, i) {
      var teil = balken.appendChild(el('span', 'bb-' + f.status + (f.befundArt === 'warn' ? ' bb-warn' : '')));
      teil.title = (i + 1) + '. ' + f.titel + ' — ' + ({ offen: 'offen', laeuft: 'wird gebaut', fertig: 'fertig',
        fehler: 'gescheitert', weg: 'weggelassen' }[f.status] || f.status);
    });

    // Eine Zeile je Folie; ein Klick klappt sie auf: das Bild aus dem
    // Probelauf (nicht live - ungepruefter Code laeuft nie in der
    // Werkstatt), Hinweise, Knoepfe. Von selbst klappt nichts auf
    // (Nutzer, 27. November 2026: „wirkt alles ein bisschen ueberladen“).
    var z = typeof bau.zeige === 'number' ? bau.zeige : -1;
    var ol = box.appendChild(el('ol', 'bauliste'));
    bau.folien.forEach(function (f, i) {
      var auf = i === z;
      var li = ol.appendChild(el('li', 'bau-' + f.status + (auf ? ' gezeigt' : '')));
      li.appendChild(el('span', 'bstatus', STATUS[f.status] || '?'));
      var wahl = li.appendChild(knopf((auf ? '▾ ' : '▸ ') + (i + 1) + '. ' + f.titel, 'btitel', function () {
        bau.zeige = auf ? -1 : i;
        bauUebersicht();
      }));
      wahl.setAttribute('aria-expanded', String(auf));
      wahl.disabled = f.status === 'laeuft';
      var b = li.appendChild(el('span', 'befund ' + (f.befundArt || ''), f.befund || ''));
      if (f.hinweise && f.hinweise.length) b.title = f.hinweise.join('\n');
      if (!auf) return;
      var offen = li.appendChild(el('div', 'bauoffen'));
      if (f.status === 'fertig') {
        var bild = offen.appendChild(el('div', 'baubild'));
        if (f.bild) {
          var img = bild.appendChild(el('img'));
          img.src = f.bild;
          img.alt = 'Folie ' + (i + 1) + ': ' + f.titel;
        } else {
          bild.appendChild(knopf('Bild erzeugen', 'klein', function () { bildNeu(i); }));
        }
      }
      if (f.status === 'fertig' && f.hinweise && f.hinweise.length) {
        offen.appendChild(el('div', 'bhinweis', f.hinweise.join(' · ')));
      }
      if (!bau.laeuft) {
        var t = offen.appendChild(el('span', 'btasten'));
        if (f.status === 'fertig') {
          t.appendChild(knopf('Quelltext', 'klein', function () {
            var pre = offen.querySelector('pre');
            if (pre) { pre.remove(); return; }
            offen.appendChild(el('pre', 'bquelle', f.objekt));
          }));
        }
        if (f.status !== 'weg') {
          t.appendChild(knopf('neu machen', 'klein', function () {
            f.status = 'offen'; f.objekt = ''; f.bild = ''; f.befund = '';
            folienBauen();
          }));
        }
        t.appendChild(knopf(f.status === 'weg' ? 'zurückholen' : 'weglassen', 'klein', function () {
          f.status = f.status === 'weg' ? (f.objekt ? 'fertig' : 'offen') : 'weg';
          bauSichern();
          bauUebersicht();
        }));
      }
    });

    var fuss = box.appendChild(el('div', 'knoepfe'));
    if (bau.laeuft) {
      fuss.appendChild(knopf('Bau anhalten', 'stopp', function () {
        bau.stopp = true;
        // Alle laufenden Folien anhalten, nicht nur eine
        Array.prototype.forEach.call(bau.lauf.querySelectorAll('.wartet .stopp'), function (s) {
          if (!s.disabled) s.click();
        });
      }));
    } else {
      var offen = bau.folien.filter(function (f) { return f.status === 'offen' || f.status === 'fehler'; }).length;
      if (offen) fuss.appendChild(knopf(T('w.ab.weiter_bauen', { n: offen }), 'klein', folienBauen));
      var ja = fuss.appendChild(knopf(T('w.ab.alle_uebernehmen', { n: fertig }), 'speichern', alleUebernehmen));
      ja.disabled = !fertig || offen > 0;
      ja.title = offen ? T('w.ab.erst_uebrige') : T('w.ab.ersetzt_alle');
      fuss.appendChild(knopf(T('w.ab.verwerfen'), '', bauVerwerfen));
    }
    bauRollen();
  }

  function bildNeu(i) {
    var f = bau.folien[i];
    probeSicher(BAU.satzBauen(bau.titel, bau.dauer, [f.objekt]), 1, bauCss([f.css])).then(function (r) {
      f.bild = r.bild || '';
      bauUebersicht();
    }).catch(function (e) { melden('Kein Bild: ' + e, 'schlecht'); });
  }

  function alleUebernehmen() {
    protokoll('bau', { schritt: 'uebernehmen', folien: bau && bau.folien ? bau.folien.length : null });
    var gewaehlt = bau.folien.filter(function (f) { return f.status === 'fertig'; });
    // Jedes Objekt noch einmal durch die Pruefung - auch eines, das aus
    // einem Zwischenstand kommt, den jemand mitgeliefert haben kann
    // (sicherheits-pruefer, 6b: Bidi und erfundene Helfer kamen so durch)
    var ort = bauOrt();
    if (!ort.helfer.length) {
      // Ohne die Namen aus der Vorschau entfiele die Pruefung auf erfundene Helfer still
      melden('Die Vorschau lädt noch - gleich noch einmal.', 'schlecht');
      return;
    }
    var durchgefallen = gewaehlt.filter(function (f) {
      var p = BAU.foliePruefen({ antwort: '', folie: f.objekt, quellen: [], css: f.css || '' },
                               { helfer: ort.helfer, bilder: ort.bilder, bauteile: ort.bauteile,
                                 gliederung: bau, nr: 0, wunsch: '' });
      if (p.fehler || p.objekt !== f.objekt || p.css !== (f.css || '').trim()) {
        f.status = 'fehler';
        f.befund = p.fehler || 'Das Objekt hat nicht die geprüfte Form.';
        f.befundArt = 'schlecht';
        return true;
      }
      return false;
    });
    if (durchgefallen.length) {
      melden(durchgefallen.length + ' Folie(n) bestehen die Prüfung nicht - neu machen oder weglassen.', 'schlecht');
      bauSichern();
      bauUebersicht();
      return;
    }
    var objekte = gewaehlt.map(function (f) { return f.objekt; });
    // Das CSS aller Folien, in ihrer Reihenfolge - der Dienst arbeitet es
    // Regel fuer Regel ein, genau wie bauCss fuer den Probelauf
    var gesamtCss = gewaehlt.map(function (f) { return (f.css || '').trim(); }).filter(Boolean).join('\n');
    if (gesamtCss && !HOST.css) { melden('eigen.css lässt sich hier nicht ändern.', 'schlecht'); return; }
    var text;
    try { text = BAU.satzBauen(bau.titel, bau.dauer, objekte); }
    catch (e) { melden(String(e.message || e), 'schlecht'); return; }
    var p = BAU.satzPruefen(text, bau.titel, bau.dauer, objekte);
    if (!p.gut) { melden('Nicht übernommen: ' + p.grund, 'schlecht'); return; }
    bau.laeuft = true;
    bauLaeuft(true);
    bau.kopf.textContent = 'Der ganze Satz läuft einmal im Probelauf …';
    // Der Gesamtsatz einmal im Probelauf: alle Folien da, keine wirft
    probeSicher(text, 1, bauCss([gesamtCss])).then(function (r) {
      var fehler = (r.fehler || []).map(String);
      if (!r.ok || !r.befunde || r.befunde.length !== objekte.length || fehler.length) {
        throw new Error('Der ganze Satz läuft nicht: ' + (fehler.join(' · ') ||
          (r.befunde ? r.befunde.length + ' statt ' + objekte.length + ' Folien' : 'baut sich nicht auf')));
      }
      // Erst eigen.css, dann folien.js - scheitert die Folie, bleiben ungenutzte Regeln
      // Mit dem Stand von jetzt: eigen.css kann sich seit dem Laden geaendert haben
      return (gesamtCss ? cssLaden().then(function (d) {
        if (!d || typeof d.summe !== 'string') throw new Error('eigen.css lässt sich nicht lesen' + (d && d.fehler ? ': ' + d.fehler : '.'));
        return HOST.cssAnhaengen(gesamtCss, d.summe);
      }).then(cssLaden) : Promise.resolve()).then(function () { return HOST.schreiben(text, 'bau', quelltext); });
    }).then(function () {
      quelltext = text;
      folien = FQ.lesen(quelltext);
      zeichneListe();
      vorschauLaden();
      // Der Vortrag ist nicht mehr leer: Senden aendert ab jetzt eine Folie
      // (vorher hiess der Knopf weiter „Vortrag bauen“, 9. Dezember 2026)
      leerHinweis();
      speicherstand(T('w.js.gespeichert'), 'gut');
      return HOST.readmeLesen().then(function (alt) {
        var abschnitt = BAU.readmeAbschnitt(jetztText().slice(0, 10), gewaehlt);
        return HOST.readmeSchreiben(BAU.readmeEinsetzen(alt, bau.titel, abschnitt));
      }).catch(function (e) { melden('Vortrag übernommen, README nicht geschrieben: ' + e, 'schlecht'); });
    }).then(function () {
      var runde = { folieNr: -1, wunsch: T('w.ab.vor_bau') + bau.wunsch,
                    antwort: T('w.ab.gebaut', { titel: bau.titel, n: objekte.length }),
                    ergebnis: 'übernommen', zeit: jetztText(),
                    gelesen: [].concat.apply([], gewaehlt.map(function (f) { return f.gelesen || []; })) };
      kiBisher.push(runde);
      chatSpeichern();
      HOST.bauSichern(bau.nr, null).catch(function () { /* schon weg */ });
      bau.karte.querySelector('.wer').textContent = T('w.ab.neuer_vortrag_uebernommen');
      bau.kopf.textContent = runde.antwort + T('w.ab.alter_stand');
      bau.inhalt.innerHTML = '';
      bauLaeuft(false);
      bau = null;
      melden(T('w.ab.vortrag_uebernommen'), 'gut');
      verlaufLaden();
    }).catch(function (e) {
      bau.laeuft = false;
      bauLaeuft(false);
      bau.kopf.textContent = String(e.message || e);
      bauUebersicht();
    });
  }

  /** Nach einem Absturz: ein unterbrochener Bau wartet. */
  function bauFortsetzenAnbieten() {
    if (!kannBauen() || !HOST.bauLesen) return;
    HOST.bauLesen().then(function (stand) {
      if (!stand || !Array.isArray(stand.folien) || !stand.folien.length) return;
      // Ein Zwischenstand ist Material, kein gepruefter Vorschlag: Er kann
      // mit dem Projektordner weitergegeben worden sein. Titel und Quellen
      // werden gesaeubert, jedes Objekt beim Uebernehmen neu geprueft, und
      // eine Folie gilt erst wieder als fertig, wenn sie hier geprueft ist -
      // beim Klick auf Fortsetzen, wenn die Vorschau ihre Helfer genannt hat.
      var nr = /^b[a-z0-9]{4,39}$/.test(String(stand.nr)) ? stand.nr : bauNr();
      bau = { nr: nr, wunsch: BAU.sauber(stand.wunsch, 2000), titel: BAU.sauber(stand.titel, 120),
              dauer: Math.max(1, Math.min(600, parseInt(stand.dauer, 10) || 20)),
              zeit: BAU.sauber(stand.zeit, 40), laeuft: false,
              folien: stand.folien.slice(0, BAU.FOLIEN_MAX).map(function (f) {
                f = f && typeof f === 'object' ? f : {};
                var neu = bauFolieNeu({
                  titel: BAU.sauber(f.titel, 120) || 'Folie', kernaussage: BAU.sauber(f.kernaussage, 400),
                  quellen: (Array.isArray(f.quellen) ? f.quellen : []).map(function (q) {
                    // Zeilenbereich bleibt, wenn er taugt - ueber denselben Zerleger wie die Gliederung
                    var z = BAU.quelleZerlegen(BAU.quelleText({ pfad: BAU.sauber(q && q.pfad, 300),
                      von: q && parseInt(q.von, 10), bis: q && parseInt(q.bis, 10) })) || { pfad: '' };
                    var aus = { pfad: z.pfad, gelesen: !!(q && q.gelesen) };
                    if (z.von) { aus.von = z.von; aus.bis = z.bis; }
                    return aus;
                  }).filter(function (q) { return BAU.quelleTaugt(q.pfad); }).slice(0, 8),
                  status: f.status === 'weg' ? 'weg' : 'offen', objekt: typeof f.objekt === 'string' ? f.objekt : '',
                  css: typeof f.css === 'string' ? f.css : '',
                  titelfolie: f.titelfolie === true, notizen: BAU.sauber(f.notizen, 1200)
                });
                neu.warFertig = f.status === 'fertig' && !!neu.objekt;
                return neu;
              }) };
      bauKarte();
      var fertig = bau.folien.filter(function (f) { return f.warFertig; }).length;
      bau.kopf.textContent = 'Ein unterbrochener Bau vom ' + bau.zeit + ': ' + fertig + ' von ' +
        bau.folien.length + ' Folien fertig. Die Lesegrenze je Vortrag zählt nach einem Neustart von vorn.';
      var t = bau.inhalt.appendChild(el('div', 'knoepfe'));
      t.appendChild(knopf('Fortsetzen', 'speichern', function () {
        var ort = bauOrt();
        if (fertig && !ort.helfer.length) {
          melden('Die Vorschau lädt noch - gleich noch einmal.', 'schlecht');
          return;
        }
        bau.folien.forEach(function (f) {
          if (!f.warFertig) return;
          delete f.warFertig;
          var p = BAU.foliePruefen({ antwort: '', folie: f.objekt, quellen: [], css: f.css || '' },
                                   { helfer: ort.helfer, bilder: ort.bilder, bauteile: ort.bauteile,
                                     gliederung: { folien: [] }, nr: 0 });
          if (!p.fehler && p.objekt === f.objekt && p.css === (f.css || '').trim()) {
            f.status = 'fertig';
            f.befund = 'aus dem Zwischenstand - Bild neu erzeugen';
            f.befundArt = 'warn';
            f.hinweise = p.hinweise;
          } else {
            f.status = 'fehler';
            f.befund = 'aus dem Zwischenstand: ' + (p.fehler || 'nicht in der geprüften Form');
            f.befundArt = 'schlecht';
          }
        });
        if (fertig || bau.folien.some(function (f) { return f.status !== 'offen'; })) bauUebersicht();
        else gliederungZeigen();
      }));
      t.appendChild(knopf('Verwerfen', '', bauVerwerfen));
    }).catch(function () { /* kein Zwischenstand */ });
  }

  /* ---------------------------------------------------------------- Loslegen */

  if (HOST.dunkel && HOST.dunkel()) document.body.classList.add('dunkel');
  // Mit Projekten ist vortragName() die Kennung - der Name kommt aus lage()
  E('vortragname').textContent = kannProjekte() ? '' : (HOST.vortragName ? HOST.vortragName() : '');
  if (HOST.lage && HOST.vortragName && HOST.vortragName()) {
    lageErwartet = true;
    HOST.lage().then(function (l) {
      lageGeladen = true;
      projektName = l.projekt || l.name || '';
      ablagePfad = typeof l.ablage === 'string' ? l.ablage : null;
      blattVorbilder = Array.isArray(l.blaetter) ? l.blaetter.filter(function (x) { return typeof x === 'string'; }) : [];
      folienVorbilder = Array.isArray(l.vorbilder) ? l.vorbilder.filter(function (x) {
        return x && typeof x.name === 'string' && typeof x.text === 'string';
      }) : [];
      musterText = typeof l.muster === 'string' ? l.muster : '';
      cssLaden();
      themaLaden();
      bauteileStand = typeof l.bauteile === 'string' ? l.bauteile : '';
      kernLageSetzen(l);
      kernHinweisZeigen();
      sendezeileSetzen();
      E('vortragname').textContent = l.name || l.vortrag;
      E('vortragname').title = l.ordner;
      document.title = (l.name || l.vortrag) + ' · Slidewright';
    }).catch(function () {
      // Dann eben nur der Name - und ohne Lesen, das sagt die Sendezeile
      lageGeladen = true;
      sendezeileSetzen();
    });
  }
  E('projektkopf').hidden = !kannProjekte();
  projekteLaden().then(baumStart);
  grenzenLaden();

  // Ohne offenes Projekt: nur die Startseite - nichts lesen, nichts laden
  /* ---------------------------------------------------- Reiter (6d) */

  /* In der Huelle (huelle.html) laeuft diese Seite als ein Rahmen je
     Vortrag. Sie meldet, ob sie Ungespeichertes hat oder arbeitet, und
     bittet die Huelle, einen anderen Vortrag als Reiter zu oeffnen. Nur
     mit dem eigenen Fenster darueber, nur mit derselben Herkunft - die
     Vorschau (anderer Port) kommt damit nicht an die Huelle heran. */
  var huelleWarte = {};
  var huelleNr = 0;

  function anHuelle(nachricht) {
    if (!EINGEBETTET) return;
    nachricht.sw6d = true;
    window.parent.postMessage(nachricht, location.origin);
  }

  function huelleFragen(frage) {
    return new Promise(function (fertig) {
      var id = 'f' + (++huelleNr);
      huelleWarte[id] = fertig;
      anHuelle({ art: frage, id: id });
      // Antwortet die Huelle nicht, lieber nicht wechseln
      setTimeout(function () {
        if (huelleWarte[id]) { delete huelleWarte[id]; fertig({ frei: false, grund: 'Die Reiterleiste antwortet nicht.' }); }
      }, 3000);
    });
  }

  function reiterOeffnen(rel) {
    HOST.reiterAuf(rel).then(function (r) {
      if (r.fehler) { melden(r.fehler, 'schlecht'); return; }
      anHuelle({ art: 'reiter', kennung: r.kennung });
    }).catch(function (e) { melden('Das ging nicht: ' + e, 'schlecht'); });
  }

  function reiterZustand() {
    var da = function (id) { return !!E(id) && !E(id).hidden; };
    return {
      ungespeichert: E('speicherstand').classList.contains('offen'),
      arbeitet: !!(kiLaeuft || (bau && bau.laeuft)),
      bau: !!(bau && bau.laeuft),
      // Fuer die Oberleiste der Huelle: der Weg zum Modell und was geht
      ki: kiStatus(),
      befehle: {
        // Ein Projekt ist offen - auch auf seiner Startseite ohne Vortrag
        projekt: kannProjekte(), vortrag: kannProjekte() && !!(projektStand && projektStand.offen),
        schliessen: kannProjekte() && !!(projektStand && projektStand.offen),
        veroeffentlichen: da('b-export'), verlauf: da('b-verlauf'), praesentieren: da('b-praesentieren'), arbeitsblatt: da('b-blatt'),
        bauteile: da('b-bauteile'), einstellungen: da('b-einstellungen'),
        neuladen: !document.body.classList.contains('ohneprojekt')
      }
    };
  }

  /** Ein Befehl aus der Oberleiste der Huelle (Menue Datei, Bauteile,
      Einstellungen, die Verbindung). Dieselben Wege wie die Knoepfe hier. */
  function befehl(was) {
    var klick = function (id) { if (E(id) && !E(id).hidden && !E(id).disabled) E(id).click(); };
    if (was === 'projekt-oeffnen') projektTun({ tun: 'oeffnen' });
    else if (was === 'projekt-schliessen') projektTun({ tun: 'schliessen' });
    else if (was === 'vortrag-neu') vortragfeld(true, baumWahl !== null ? baumWahl : 'vortraege');
    else if (was === 'ordner-neu') ordnerfeld(true);
    else if (was === 'veroeffentlichen') klick('b-export');
    else if (was === 'praesentieren') praesentierenSetzen(true);
    else if (was === 'arbeitsblatt') klick('b-blatt');
    else if (was === 'praesentieren-aus') praesentierenSetzen(false);
    else if (was === 'verlauf') klick('b-verlauf');
    else if (was === 'neu-laden') klick('b-neu');
    else if (was === 'bauteile') klick('b-bauteile');
    else if (was === 'einstellungen') klick('b-einstellungen');
    else if (was === 'verbindungen') verbindungsfeld(true);
    else if (was === 'desktop') {
      verbindungsfeld(true);
      if (HOST.desktopStand) E('desktopteil').scrollIntoView({ block: 'end' });
    }
  }

  if (EINGEBETTET) {
    document.body.classList.add('eingebettet');
    window.addEventListener('message', function (e) {
      if (e.source !== window.parent || e.origin !== location.origin) return;
      var d = e.data;
      if (!d || typeof d !== 'object' || !d.sw6d) return;
      if (d.art === 'antwort' && huelleWarte[d.id]) {
        var f = huelleWarte[d.id];
        delete huelleWarte[d.id];
        f({ frei: !!d.frei, grund: typeof d.grund === 'string' ? d.grund : '' });
      } else if (d.art === 'befehl' && typeof d.was === 'string') {
        befehl(d.was);
      } else if (d.art === 'neu?') {
        // Ein anderer Reiter hat einen Vortrag angelegt oder geoeffnet
        if (kannProjekte()) projekteLaden();
      }
    });
    var zuletzt = '';
    setInterval(function () {
      var z = reiterZustand();
      var s = JSON.stringify(z);
      if (s !== zuletzt) { zuletzt = s; z.art = 'zustand'; anHuelle(z); }
    }, 500);
    document.addEventListener('keydown', function (ev) {
      // Strg+Bild auf/ab wie im Browser: zum Reiter daneben
      if (ev.ctrlKey && (ev.key === 'PageDown' || ev.key === 'PageUp')) {
        ev.preventDefault();
        anHuelle({ art: 'weiter', um: ev.key === 'PageDown' ? 1 : -1 });
      }
    });
  }

  if (kannProjekte() && !HOST.vortragName()) {
    document.body.classList.add('ohneprojekt');
    E('startseite').hidden = false;
    E('vortragname').textContent = '';
    symboleSetzen();
    kiLaden();
    schluesselLaden();
    return;
  }

  symboleSetzen();
  leistenLaden();
  document.body.classList.add('chatoffen');      // das Band unten ist der Chat
  untenLaden();
  kiLaden();
  // Veroeffentlichen nur, wenn das Gehaeuse es kann (eingefrorene nicht)
  E('b-export').hidden = !HOST.exportieren;
  E('b-blatt').hidden = !kannBlatt();
  ansichtenZeichnen();
  chatLeer();
  chatLaden();
  bauFortsetzenAnbieten();
  auswahlZeigen(null, false);
  einpassen();
  vorschauLaden();
  neuLesen();
  unterlagenLaden();
  schluesselLaden();
  verlaufLaden();
  if (HOST.beiAenderung) HOST.beiAenderung(function () { neuLesen(); vorschauLaden(); });
})();
