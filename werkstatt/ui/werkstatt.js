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
 *   HOST.imCodeOeffnen(stelle)             im Editor aufschlagen (freiwillig)
 *
 * Freiwillig, nur fuer Gehaeuse mit Unterlagen:
 *
 *   HOST.unterlagenLesen()      -> Promise<Bestand>
 *   HOST.unterlagenSchreiben(d) -> Promise<Bestand>
 *   HOST.waehlen('ordner'|'datei') -> Promise<string|null>
 *
 * Fehlt eine davon, blendet die Oberflaeche den Bereich aus, statt zu
 * scheitern. Damit laesst sich das Gehaeuse tauschen, ohne diese Datei
 * anzufassen.
 */

(function () {
  'use strict';

  var quelltext = '';     // folien.js, wie es auf der Platte steht
  var folien = [];        // FQ.lesen(quelltext)
  var jetzt = 0;          // nullbasiert
  var schritt = 0;
  var wahlAn = false;
  var zettelAn = true;    // wie in PowerPoint: standardmaessig sichtbar
  var gewaehlt = null;    // zuletzt angeklicktes Element der Folie
  var offen = {};         // Feldname -> geaenderter Wert, noch nicht gespeichert
  var bestand = null;     // was HOST.unterlagenLesen() zuletzt lieferte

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
      zettelSetzen(d);
      zeichneListe();
      if (!Object.keys(offen).length) zeichneFelder();
    } else if (d.sw === 'ueber') {
      // Zeiger wandert ueber die Folie - nur anzeigen, nichts festhalten
      if (!gewaehlt) auswahlZeigen(d.leer ? null : d, false);
    } else if (d.sw === 'wahl') {
      gewaehlt = d;
      auswahlZeigen(d, true);
      if (d.folie - 1 !== jetzt) gehe(d.folie - 1, d.schritt);
    }
  });

  function vorschauLaden() {
    // Der Zeitstempel gilt der ganzen Vorschau, nicht nur der index.html:
    // Die index.html des Vortrags haengt ihn an ihre eigenen Dateien weiter.
    // Ohne das laedt der Browser die alte folien.js aus dem Cache, und die
    // Folie aendert sich nach dem Speichern scheinbar nicht.
    var url = HOST.vorschauUrl();
    gewaehlt = null;
    auswahlZeigen(null, false);
    vorschau.src = url + (url.indexOf('?') < 0 ? '?' : '&') + 'w=' + Date.now();
  }

  /* --------------------------------------------------------------- Auswahl */

  /** Zeigt, was unter dem Zeiger liegt (fest = false) oder gewaehlt ist. */
  function auswahlZeigen(d, fest) {
    var kasten = E('auswahl');
    E('auswahltext').textContent = d
      ? (d.beschreibung || '(ohne Text)')
      : (wahlAn ? 'Auf der Folie zeigen und klicken.' : 'Wahlmodus ist aus.');
    E('auswahlelement').textContent = d
      ? (d.element + (d.schrittAb !== null && d.schrittAb !== undefined
          ? '  ·  ab Schritt ' + d.schrittAb : ''))
      : '';
    kasten.classList.toggle('leer', !d);
    kasten.classList.toggle('zeigt', !!d && !fest);
    kasten.classList.toggle('fest', !!fest);
    E('b-code').disabled = !HOST.imCodeOeffnen;
  }

  /* ----------------------------------------------------------- Sprechzettel */

  /** Der Zettel kommt fertig gesetzt aus dem Vortrag - siehe standMelden(). */
  function zettelSetzen(d) {
    E('zettelinhalt').innerHTML =
      (d.notizenHtml || '<p class="leer">Kein Sprechzettel für diese Folie.</p>') +
      (d.material ? '<p class="leer">Material: ' + d.material + '</p>' : '');
  }

  function zettelUmschalten(an) {
    zettelAn = an === undefined ? !zettelAn : !!an;
    E('zettel').hidden = !zettelAn;
    E('b-zettel').classList.toggle('an', zettelAn);
    einpassen();
  }

  /* --------------------------------------------------------------- Verlauf */

  /* Vor jedem Schreiben legt das Gehaeuse den alten Stand weg. Das ist das
     Rueckgaengig, das dieses Fenster nie hatte - und die Vorbedingung
     dafuer, dass spaeter ein Modell schreiben darf (harte Regel 7).

     Dieselbe Darstellung wird die Aenderungskarte des Chats benutzen:
     einheitliches diff-Format vom Dienst, hier nur eingefaerbt. */

  var verlaufWahl = null;

  function kannVerlauf() {
    return !!(HOST.verlauf && HOST.verlaufUnterschied && HOST.verlaufZurueck);
  }

  function verlaufZeichnen(eintraege) {
    var ul = E('verlaufliste');
    ul.innerHTML = '';
    if (!eintraege.length) {
      E('verlaufhinweis').textContent =
        'Noch keine früheren Stände. Der erste entsteht beim nächsten Speichern.';
      E('verlaufdiff').textContent = '';
      return;
    }
    E('verlaufhinweis').textContent =
      eintraege.length + ' Stände, neueste zuerst. Es werden höchstens die ' +
      'letzten aufgehoben; sie liegen im Vortragsordner unter .slidewright.';

    eintraege.forEach(function (e) {
      var li = document.createElement('li');
      li.className = (e.marke === verlaufWahl) ? 'hier' : '';
      var zeit = document.createElement('span');
      zeit.className = 'stoffname';
      zeit.textContent = e.zeit;
      var grund = document.createElement('span');
      grund.className = 'zahl';
      grund.textContent = (e.grund || '—') + '  ·  ' + zahl(e.bytes) + ' B';
      li.appendChild(zeit);
      li.appendChild(grund);
      li.addEventListener('click', function () { verlaufWaehlen(e.marke); });
      ul.appendChild(li);
    });
  }

  function verlaufWaehlen(marke) {
    verlaufWahl = marke;
    E('b-verlauf-zurueck').disabled = false;
    HOST.verlaufUnterschied(marke).then(function (zeilen) {
      var k = E('verlaufdiff');
      k.innerHTML = '';
      if (!zeilen.length) {
        k.textContent = 'Kein Unterschied zum jetzigen Stand.';
        return;
      }
      zeilen.forEach(function (z) {
        var d = document.createElement('div');
        d.className = z[0] === '+' ? 'dazu'
                    : z[0] === '-' ? 'weg'
                    : z[0] === '@' ? 'stelle' : '';
        d.textContent = z;
        k.appendChild(d);
      });
      verlaufZeichnen(letzterVerlauf);         // Auswahl hervorheben
    }).catch(function (e) {
      melden('Unterschied nicht lesbar: ' + e, 'schlecht');
    });
  }

  var letzterVerlauf = [];

  function verlaufLaden() {
    if (!kannVerlauf()) return Promise.resolve();
    return HOST.verlauf().then(function (e) {
      letzterVerlauf = e;
      E('b-verlauf').hidden = false;
      verlaufZeichnen(e);
    }).catch(function (e) {
      melden('Verlauf nicht lesbar: ' + e, 'schlecht');
    });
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
    HOST.verlaufZurueck(verlaufWahl).then(function (e) {
      letzterVerlauf = e;
      verlaufWahl = null;
      E('b-verlauf-zurueck').disabled = true;
      verlaufZeichnen(e);
      E('verlaufdiff').textContent = '';
      melden('Stand wiederhergestellt. Auch das lässt sich zurücknehmen.', 'gut');
      neuLesen().then(vorschauLaden);
      verlauffeld(false);
    }).catch(function (e) {
      melden('Nicht wiederhergestellt: ' + e, 'schlecht');
    });
  }

  /* ------------------------------------------------------------ Schluessel */

  /* Der Schluessel gehoert dem Nutzer. Er wird hier eingegeben und geht von
     da nur in eine Richtung - zum Gehaeuse. Zurueck kommt nie der Wert,
     sondern nur, ob einer da ist, woher er kommt und wie er endet.

     Deshalb steht in dieser Datei auch nirgends eine Variable, die ihn
     haelt: Was eingetippt wurde, geht direkt aus dem Eingabefeld in den
     Aufruf und wird danach geloescht. */

  function kannSchluessel() {
    return !!(HOST.schluesselStand && HOST.schluesselSetzen);
  }

  function schluesselStandZeigen(stand) {
    var knopf = E('b-schluessel');
    knopf.hidden = false;
    knopf.textContent = stand.da ? 'Schlüssel ✓' : 'Schlüssel fehlt';
    knopf.classList.toggle('fehlt', !stand.da);

    var text;
    if (stand.quelle === 'umgebung') {
      text = 'Aus der Umgebungsvariablen ' + stand.umgebungsname +
             ' (…' + stand.endung + '). Sie hat Vorrang — ein hier ' +
             'eingetragener Schlüssel bliebe ungenutzt, solange sie gesetzt ist.';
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
    return HOST.schluesselStand().then(schluesselStandZeigen).catch(function (e) {
      melden('Schlüsselstand nicht lesbar: ' + e, 'schlecht');
    });
  }

  function schluesselfeld(auf) {
    E('schluesselfeld').hidden = !auf;
    if (auf) {
      E('schluesseleingabe').value = '';
      E('schluesseleingabe').focus();
    }
  }

  function schluesselSetzen() {
    var feld = E('schluesseleingabe');
    var wert = feld.value;
    if (!wert.trim()) { melden('Nichts eingegeben.', 'schlecht'); return; }
    HOST.schluesselSetzen(wert).then(function (stand) {
      feld.value = '';                       // nicht im Feld stehen lassen
      schluesselStandZeigen(stand);
      melden(stand.warnung || 'Schlüssel eingetragen.',
             stand.warnung ? 'schlecht' : 'gut');
      if (!stand.warnung) schluesselfeld(false);
    }).catch(function (e) {
      feld.value = '';
      melden('Nicht eingetragen: ' + e, 'schlecht');
    });
  }

  function schluesselLoeschen() {
    HOST.schluesselLoeschen().then(function (stand) {
      schluesselStandZeigen(stand);
      melden('Schlüssel entfernt.', 'gut');
    }).catch(function (e) {
      melden('Nicht entfernt: ' + e, 'schlecht');
    });
  }

  /* ------------------------------------------------------------ Unterlagen */

  /* Das Material, aus dem ein Vortrag entsteht - und die Vortraege, die ihm
     als Vorbild dienen. Noch ohne Modell: Hier wird nur verwaltet und
     gezaehlt.

     Gezaehlt wird, weil harte Regel 6 verlangt, dass vor dem Senden auf dem
     Bildschirm steht, was gesendet wird. Die Zahl oben in der Leiste ist
     dafuer schon da, bevor es ueberhaupt etwas zu senden gibt. */

  function kannUnterlagen() {
    return !!(HOST.unterlagenLesen && HOST.unterlagenSchreiben && HOST.waehlen);
  }

  function zahl(n) {
    return n.toLocaleString('de-AT');
  }

  function unterlagenLaden() {
    if (!kannUnterlagen()) return Promise.resolve();
    return HOST.unterlagenLesen().then(function (b) {
      bestand = b;
      zeichneUnterlagen();
    }).catch(function (e) {
      melden('Unterlagen nicht lesbar: ' + e, 'schlecht');
    });
  }

  /** Der einzige Weg, der werkstatt.json aendert. */
  function unterlagenSetzen(neu, was) {
    return HOST.unterlagenSchreiben(neu).then(function (b) {
      bestand = b;
      zeichneUnterlagen();
      if (was) melden(was, 'gut');
    }).catch(function (e) {
      melden('Nicht gespeichert: ' + e, 'schlecht');
    });
  }

  /** Der aktuelle Stand als das, was gespeichert werden kann. */
  function alsEinstellungen() {
    return {
      unterlagen: bestand.unterlagen.map(function (u) {
        return { pfad: u.pfad, aktiv: u.aktiv };
      }),
      vorlagen: bestand.vorlagen.map(function (v) { return { pfad: v.pfad }; })
    };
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
      name.textContent = u.name;

      var mass = document.createElement('span');
      mass.className = 'zahl';
      mass.textContent = u.da
        ? (u.art === 'ordner' ? u.dateien + ' · ' : '') + zahl(u.zeichen)
        : 'fehlt';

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
      li.appendChild(mass);
      li.appendChild(weg);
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
      li.appendChild(name);
      li.appendChild(mass);
      li.appendChild(weg);
      vl.appendChild(li);
    });

    standMaterial();
    E('materialhinweis').textContent = hinweisText();
  }

  function hinweisText() {
    var fehlend = bestand.unterlagen.filter(function (u) { return !u.da; }).length;
    if (fehlend) {
      return fehlend + (fehlend === 1 ? ' Unterlage ist' : ' Unterlagen sind') +
             ' nicht mehr am angegebenen Ort.';
    }
    var gekappt = bestand.unterlagen.filter(function (u) {
      return u.abgeschnitten || u.zu_gross;
    }).length;
    if (gekappt) {
      return 'Bei ' + gekappt + ' Unterlage(n) wurde gekürzt — zu viele oder ' +
             'zu große Dateien. Die Zahl oben sagt, was wirklich zählt.';
    }
    if (!bestand.unterlagen.length) {
      return 'Noch nichts angehängt. Hier kommt das Material hin, aus dem ' +
             'der Vortrag entsteht.';
    }
    return 'Der Haken entscheidet, was an ein Modell ginge.';
  }

  /** Die Zahl in der Kopfleiste: Grundlage der harten Regel 6. */
  function standMaterial() {
    var s = E('materialstand');
    if (!bestand || !bestand.unterlagen.length) { s.hidden = true; return; }
    var aktiv = bestand.unterlagen.filter(function (u) { return u.aktiv && u.da; });
    s.hidden = false;
    s.textContent = aktiv.length + ' von ' + bestand.unterlagen.length +
      ' · ' + zahl(bestand.summe_aktiv) + ' Zeichen';
    E('materialsumme').textContent = zahl(bestand.summe_aktiv);
  }

  function anhaengen(art) {
    HOST.waehlen(art).then(function (pfad) {
      if (!pfad) return;                       // abgebrochen
      var neu = alsEinstellungen();
      var schon = neu.unterlagen.some(function (u) { return u.pfad === pfad; });
      if (schon) { melden('Das hängt schon dran.'); return; }
      neu.unterlagen.push({ pfad: pfad, aktiv: true });
      unterlagenSetzen(neu, 'Angehängt: ' + pfad);
    }).catch(function (e) {
      melden('Auswahl nicht möglich: ' + e, 'schlecht');
    });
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
    }).catch(function (e) {
      melden('Auswahl nicht möglich: ' + e, 'schlecht');
    });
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
  var MEHRZEILIG = { notizen: 8, lead: 3, inhalt: 6 };
  var FELDHINWEIS = {
    notizen: 'Markdown: **fett**, *kursiv*, `code`, - Liste, Leerzeile = Absatz.'
  };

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
        if (FELDHINWEIS[name]) {
          var h = document.createElement('p');
          h.className = 'hinweis feldhinweis';
          h.textContent = FELDHINWEIS[name];
          div.appendChild(h);
        }
      }
      div.dataset.feld = name;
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
    gewaehlt = null;
    auswahlZeigen(null, false);
    anVorschau({ sw: 'wahlmodus', an: wahlAn });
    melden(wahlAn
      ? 'Zeigen hebt hervor, Klicken wählt aus. Rechts oben steht, was es ist.'
      : 'Wahlmodus aus.');
  });

  // Klick auf die Folie im Code aufschlagen. Die Stelle kennt die Oberflaeche
  // aus FQ.lesen(): Dort steht, wo der folien.push({...})-Block anfaengt.
  E('b-code').addEventListener('click', function () {
    if (!HOST.imCodeOeffnen) { melden('Dieses Gehäuse hat keinen Editor.', 'schlecht'); return; }
    var f = folien[jetzt];
    if (f) HOST.imCodeOeffnen(f.start);
  });

  E('b-zettel').addEventListener('click', function () { zettelUmschalten(); });

  // Klick in den Zettel springt dorthin, wo man ihn ändert
  E('zettel').addEventListener('click', function () {
    var feld = document.querySelector('.feld[data-feld="notizen"] textarea');
    if (feld) feld.focus();
  });

  E('b-verlauf').addEventListener('click', function () { verlauffeld(true); });
  E('b-verlauf-zu').addEventListener('click', function () { verlauffeld(false); });
  E('b-verlauf-zurueck').addEventListener('click', verlaufZurueck);
  E('verlauffeld').addEventListener('click', function (ev) {
    if (ev.target === E('verlauffeld')) verlauffeld(false);
  });

  E('b-schluessel').addEventListener('click', function () { schluesselfeld(true); });
  E('b-schluessel-zu').addEventListener('click', function () { schluesselfeld(false); });
  E('b-schluessel-setzen').addEventListener('click', schluesselSetzen);
  E('b-schluessel-weg').addEventListener('click', schluesselLoeschen);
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

  document.addEventListener('keydown', function (e) {
    if (e.target.matches('input, textarea')) return;
    if (e.key === 'ArrowRight') anVorschau({ sw: 'weiter' });
    if (e.key === 'ArrowLeft') anVorschau({ sw: 'zurueck' });
    if (e.key === 'ArrowDown') gehe(jetzt + 1, 0);
    if (e.key === 'ArrowUp') gehe(jetzt - 1, 0);
    if (e.key === 'n' || e.key === 'N') zettelUmschalten();
  });

  if (typeof HOST === 'undefined') {
    document.body.innerHTML = '<p style="padding:40px;font-family:sans-serif">' +
      'Kein Gehäuse geladen. Diese Oberfläche braucht ein host.js.</p>';
    return;
  }

  if (HOST.dunkel && HOST.dunkel()) document.body.classList.add('dunkel');
  E('vortragname').textContent = HOST.vortragName ? HOST.vortragName() : '';

  // Wo liegt der Vortrag? Wer an Material ausserhalb des Projekts
  // arbeitet, soll das sehen und nicht raten muessen.
  if (HOST.lage) {
    HOST.lage().then(function (l) {
      E('vortragname').textContent = l.vortrag + (l.extern ? ' ·  extern' : '');
      E('vortragname').title = l.ordner;
    }).catch(function () { /* dann eben nur der Name */ });
  }
  auswahlZeigen(null, false);
  einpassen();
  vorschauLaden();
  neuLesen();
  unterlagenLaden();
  schluesselLaden();
  verlaufLaden();
  // Falls das Gehaeuse die Datei von aussen aendert
  if (HOST.beiAenderung) HOST.beiAenderung(function () { neuLesen(); vorschauLaden(); });
})();
