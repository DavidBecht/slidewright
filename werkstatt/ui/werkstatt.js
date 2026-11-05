/* Slidewright Werkstatt - die Oberflaeche.
 *
 * Weiss nichts davon, wo sie laeuft. Alles, was mit der Aussenwelt zu tun
 * hat, geht durch window.HOST (siehe host.js des jeweiligen Gehaeuses):
 *
 *   HOST.name          'vscode' | 'lokal' | 'tauri'
 *   HOST.vortragName() Anzeigename
 *   HOST.vorschauUrl() Adresse der index.html des Vortrags
 *   HOST.lesen()       -> Promise<string>  Inhalt von folien.js
 *   HOST.schreiben(t)  -> Promise<void>    folien.js schreiben
 *   HOST.dunkel()      -> bool             dunkles Thema?  (freiwillig)
 *
 * Damit laesst sich das Gehaeuse tauschen, ohne diese Datei anzufassen.
 */

(function () {
  'use strict';

  var quelltext = '';     // folien.js, wie es auf der Platte steht
  var folien = [];        // FQ.lesen(quelltext)
  var jetzt = 0;          // nullbasiert
  var schritt = 0;
  var wahlAn = false;
  var offen = {};         // Feldname -> geaenderter Wert, noch nicht gespeichert

  var E = function (id) { return document.getElementById(id); };
  var vorschau = E('vorschau');

  /* -------------------------------------------------------------- Meldungen */

  var meldeUhr = null;
  function melden(text, art) {
    var m = E('meldung');
    m.textContent = text;
    m.className = 'da ' + (art || '');
    clearTimeout(meldeUhr);
    meldeUhr = setTimeout(function () { m.className = ''; }, art === 'schlecht' ? 6000 : 2600);
  }

  function stand(text) { E('stand').textContent = text; }

  /* -------------------------------------------------------------- Einpassen */

  function einpassen() {
    var r = E('rahmen');
    var s = Math.min(r.clientWidth / 1280, r.clientHeight / 720);
    vorschau.style.transform = 'scale(' + s + ')';
  }
  window.addEventListener('resize', einpassen);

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

  window.addEventListener('message', function (e) {
    var d = e.data;
    if (!d || typeof d !== 'object') return;
    if (d.sw === 'bereit') {
      stand(d.anzahl + ' Folien');
      anVorschau({ sw: 'gehe', folie: jetzt + 1, schritt: schritt });
      if (wahlAn) anVorschau({ sw: 'wahlmodus', an: true });
    } else if (d.sw === 'stand') {
      jetzt = d.folie - 1;
      schritt = d.schritt;
      E('schrittanzeige').textContent =
        'Folie ' + d.folie + ' / ' + d.anzahl +
        (d.schritte ? '   ·   Schritt ' + d.schritt + ' / ' + d.schritte : '');
      zeichneListe();
      if (!Object.keys(offen).length) zeichneFelder();
    } else if (d.sw === 'wahl') {
      gehe(d.folie - 1, d.schritt);
      melden('Folie ' + d.folie + ' gewählt: ' + (d.beschreibung || d.element));
    }
  });

  function vorschauLaden() {
    var url = HOST.vorschauUrl();
    vorschau.src = url + (url.indexOf('?') < 0 ? '?' : '&') + 'w=' + Date.now();
  }

  /* ----------------------------------------------------------- Folienliste */

  function zeichneListe() {
    var ol = E('folienliste');
    ol.innerHTML = '';
    folien.forEach(function (f, i) {
      var li = document.createElement('li');
      if (i === jetzt) li.className = 'hier';
      var titel = (f.felder.titel && f.felder.titel.wert) ||
                  (f.felder.kurz && f.felder.kurz.wert) ||
                  (f.felder.kicker && f.felder.kicker.wert) || '—';
      li.innerHTML = '<b>' + (i + 1) + '</b><span></span>' +
        '<span class="schub"><button data-hoch="' + i + '" title="nach vorn">↑</button>' +
        '<button data-runter="' + i + '" title="nach hinten">↓</button></span>';
      li.querySelector('span').textContent = titel;
      li.addEventListener('click', function (ev) {
        if (ev.target.dataset.hoch !== undefined) { verschieben(i, i - 1); return; }
        if (ev.target.dataset.runter !== undefined) { verschieben(i, i + 1); return; }
        gehe(i, 0);
      });
      ol.appendChild(li);
    });
    E('listehinweis').textContent = folien.length
      ? 'Pfeile verschieben die Folie. Kommentarköpfe im Code bleiben dabei stehen.'
      : 'Keine Folien gefunden.';
  }

  /* ---------------------------------------------------------------- Felder */

  var BESCHRIFTUNG = {
    kicker: 'Kickerzeile', titel: 'Titel', lead: 'Einleitung',
    fuss: 'Fußzeile', notizen: 'Sprechzettel', material: 'Material',
    kurz: 'Kurzname', klasse: 'Klasse', akt: 'Abschnitt'
  };
  var MEHRZEILIG = { notizen: 7, lead: 3, inhalt: 6 };

  function zeichneFelder() {
    var f = folien[jetzt];
    E('feldernr').textContent = f ? (jetzt + 1) : '—';
    var k = E('feldliste');
    k.innerHTML = '';
    offen = {};
    if (!f) return;

    FQ.TEXTFELDER.forEach(function (name) {
      var feld = f.felder[name];
      // Felder, die es noch nicht gibt, nur fuer die wichtigsten anbieten
      if (!feld && ['titel', 'kicker', 'lead', 'notizen', 'material'].indexOf(name) < 0) return;

      var div = document.createElement('div');
      div.className = 'feld' + (feld && !feld.aenderbar ? ' gesperrt' : '');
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
          div.classList.toggle('geaendert', name in offen);
          knoepfeSetzen();
        });
        eingabe.addEventListener('keydown', function (ev) {
          if (ev.key === 'Enter' && (ev.ctrlKey || ev.metaKey)) { ev.preventDefault(); speichern(); }
          if (ev.key === 'Escape') { eingabe.blur(); zeichneFelder(); }
        });
        div.appendChild(eingabe);
      }
      k.appendChild(div);
    });

    var knoepfe = document.createElement('div');
    knoepfe.className = 'knoepfe';
    knoepfe.innerHTML = '<button class="speichern" id="b-speichern">Speichern</button>' +
                        '<button id="b-verwerfen">Verwerfen</button>';
    k.appendChild(knoepfe);
    E('b-speichern').addEventListener('click', speichern);
    E('b-verwerfen').addEventListener('click', function () { zeichneFelder(); });
    knoepfeSetzen();

    E('felderhinweis').textContent =
      'Strg+Enter speichert. Was hier nicht steht — Inhalt, Animation, ' +
      'Schritte — gehört in folien.js.';
  }

  function knoepfeSetzen() {
    var etwas = Object.keys(offen).length > 0;
    var s = E('b-speichern'), v = E('b-verwerfen');
    if (s) s.disabled = !etwas;
    if (v) v.disabled = !etwas;
  }

  /* -------------------------------------------------------------- Schreiben */

  /** Der einzige Weg, der die Datei anfasst. Erst rechnen, dann pruefen,
      dann schreiben - nie umgekehrt. */
  function anwenden(neuerText, was) {
    var p = FQ.pruefen(neuerText, folien.length);
    if (!p.gut) {
      melden('Nicht gespeichert: ' + p.grund, 'schlecht');
      return false;
    }
    return HOST.schreiben(neuerText).then(function () {
      quelltext = neuerText;
      folien = FQ.lesen(quelltext);
      offen = {};
      zeichneListe();
      zeichneFelder();
      vorschauLaden();
      melden(was, 'gut');
      return true;
    }).catch(function (e) {
      melden('Schreiben fehlgeschlagen: ' + e, 'schlecht');
      return false;
    });
  }

  function speichern() {
    var namen = Object.keys(offen);
    if (!namen.length) return;
    var neu = quelltext;
    try {
      namen.forEach(function (name) {
        neu = FQ.feldSetzen(neu, jetzt, name, offen[name]);
      });
    } catch (e) {
      melden(String(e.message || e), 'schlecht');
      return;
    }
    anwenden(neu, namen.length + (namen.length === 1 ? ' Feld' : ' Felder') + ' gespeichert');
  }

  function verschieben(von, nach) {
    if (nach < 0 || nach >= folien.length) return;
    var neu;
    try { neu = FQ.verschieben(quelltext, von, nach); }
    catch (e) { melden(String(e.message || e), 'schlecht'); return; }
    jetzt = nach;
    anwenden(neu, 'Folie ' + (von + 1) + ' ist jetzt Nummer ' + (nach + 1));
  }

  /* ------------------------------------------------------------------ Start */

  function neuLesen() {
    return HOST.lesen().then(function (text) {
      quelltext = text;
      folien = FQ.lesen(quelltext);
      zeichneListe();
      zeichneFelder();
      stand(folien.length + ' Folien');
    }).catch(function (e) {
      melden('folien.js nicht lesbar: ' + e, 'schlecht');
    });
  }

  E('b-wahl').addEventListener('click', function () {
    wahlAn = !wahlAn;
    E('b-wahl').classList.toggle('an', wahlAn);
    anVorschau({ sw: 'wahlmodus', an: wahlAn });
    melden(wahlAn ? 'Klick auf die Folie wählt ein Element.' : 'Wahlmodus aus.');
  });

  E('b-neu').addEventListener('click', function () { neuLesen().then(vorschauLaden); });
  E('b-weiter').addEventListener('click', function () { anVorschau({ sw: 'weiter' }); });
  E('b-zurueck').addEventListener('click', function () { anVorschau({ sw: 'zurueck' }); });

  document.addEventListener('keydown', function (e) {
    if (e.target.matches('input, textarea')) return;
    if (e.key === 'ArrowRight') anVorschau({ sw: 'weiter' });
    if (e.key === 'ArrowLeft') anVorschau({ sw: 'zurueck' });
    if (e.key === 'ArrowDown') gehe(jetzt + 1, 0);
    if (e.key === 'ArrowUp') gehe(jetzt - 1, 0);
  });

  if (typeof HOST === 'undefined') {
    document.body.innerHTML = '<p style="padding:40px;font-family:sans-serif">' +
      'Kein Gehäuse geladen. Diese Oberfläche braucht ein host.js.</p>';
    return;
  }

  if (HOST.dunkel && HOST.dunkel()) document.body.classList.add('dunkel');
  E('vortragname').textContent = HOST.vortragName ? HOST.vortragName() : '';
  einpassen();
  vorschauLaden();
  neuLesen();
  // Falls das Gehaeuse die Datei von aussen aendert
  if (HOST.beiAenderung) HOST.beiAenderung(function () { neuLesen(); vorschauLaden(); });
})();
