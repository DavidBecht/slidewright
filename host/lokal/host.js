/* Gehaeuse "lokal": Die Oberflaeche laeuft in einem Fenster ohne Adresszeile,
   bedient von werkstatt.py. Das Lesen und Schreiben der Datei macht Python -
   der Browser fasst die Platte nie an.

   Jeder /api/-Aufruf traegt den Token aus der Adresse. Er wird beim Start
   des Dienstes gewuerfelt; ohne ihn antwortet er mit 403. Noetig, seit die
   Werkstatt Unterlagen von ueberall auf der Platte liest - ein Dienst auf
   127.0.0.1 ist sonst von jeder offenen Webseite aus erreichbar.

   Diese Datei liefert der Server unter /werkstatt/ui/host.js aus. */

(function () {
  'use strict';

  var par = new URLSearchParams(location.search);
  var vortrag = par.get('vortrag') || '';
  var token = par.get('t') || '';
  // Die Vorschauadresse kommt vom Dienst mit: Ein Vortrag ausserhalb des
  // Projekts liegt unter /extern/, einer darin direkt unter seinem Namen.
  // Das auszurechnen ist Sache des Gehaeuses, nicht der Oberflaeche.
  var vorschau = par.get('v') || '/projekt/index.html';

  function api(pfad, zusatz, einstellungen) {
    var frage = '?vortrag=' + encodeURIComponent(vortrag) +
                '&t=' + encodeURIComponent(token) + (zusatz || '');
    return fetch('/api/' + pfad + frage, einstellungen)
      // Nur ein Netzfehler landet hier (der Dienst ist weg) - statt
      // „Failed to fetch“ ein Satz, was zu tun ist
      .catch(function () {
        throw new Error('Die Werkstatt im Hintergrund antwortet nicht mehr. Slidewright neu starten — ' +
                        'was gesichert ist, bleibt, und ein unterbrochener Bau lässt sich fortsetzen.');
      })
      .then(function (r) {
        if (!r.ok) return r.text().then(function (t) { throw new Error(t || r.status); });
        return r;
      });
  }

  function alsJson(r) { return r.json(); }

  /** SHA-256 eines Texts als Hex - oder '' ohne Text oder ohne crypto.subtle. */
  function pruefsumme(text) {
    if (typeof text !== 'string' || !(window.crypto && crypto.subtle && window.TextEncoder)) {
      return Promise.resolve('');
    }
    return crypto.subtle.digest('SHA-256', new TextEncoder().encode(text)).then(function (b) {
      return Array.prototype.map.call(new Uint8Array(b), function (x) {
        return ('0' + x.toString(16)).slice(-2);
      }).join('');
    });
  }

  window.HOST = {
    name: 'lokal',

    vortragName: function () { return vortrag; },

    /* ----------------------------------------------------- Projekte */

    /** {offen: {name, ordner} | null, liste: [{pfad, name, zuletzt, fehlt}]} */
    projekte: function () { return api('projekte').then(alsJson); },

    /** {tun: 'oeffnen'|'neu'|'vergessen', …} - siehe werkstatt.py _projekt.
        Liefert {adresse} (dorthin neu laden), {rueckfrage, pfad},
        {abgebrochen}, {fehler} oder {liste}. */
    projektTun: function (daten) {
      return api('projekt', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify(daten)
      }).then(alsJson);
    },

    /** Einen Vortrag des Projekts als Reiter oeffnen (6d): {kennung, name, rel, adresse} | {fehler} */
    reiterAuf: function (rel) {
      return api('reiter', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ tun: 'auf', rel: rel })
      }).then(alsJson);
    },

    vorschauUrl: function () { return vorschau; },

    /** Wo der Vortrag liegt: {vortrag, extern, ordner, vorschau} */
    lage: function () { return api('lage').then(alsJson); },

    lesen: function () {
      return api('folien').then(function (r) { return r.text(); });
    },

    /** grund landet im Namen des Schnappschusses: 'hand', 'ki', …
        basis: der Text, auf dem die Aenderung gerechnet ist. Steht auf
        der Platte inzwischen etwas anderes (Editor, git), lehnt der Dienst
        mit 409 ab, statt es still zu ueberschreiben. */
    schreiben: function (text, grund, basis) {
      return pruefsumme(basis).then(function (summe) {
        var kopf = { 'Content-Type': 'text/plain; charset=utf-8' };
        if (summe) kopf['X-Basis'] = summe;
        return api('folien', '&grund=' + encodeURIComponent(grund || 'hand'), {
          method: 'POST', headers: kopf, body: text
        });
      }).then(function () {});
    },

    /** Die eigen.css des Vortrags: {text, summe, klassen} - klassen sind
        die, die es schon gibt (stil.css, Bauteile, eigen.css). */
    css: function () {
      return api('css').then(alsJson).then(function (d) {
        if (d.fehler) throw new Error(d.fehler);
        return d;
      });
    },

    /** Neue Klassen an eigen.css anhaengen (nur das, geprueft im Dienst).
        summe: die Pruefsumme der eigen.css, auf der gerechnet wurde. */
    cssAnhaengen: function (anhang, summe) {
      return api('css', '', {
        method: 'POST',
        headers: { 'Content-Type': 'text/css; charset=utf-8', 'X-Basis': summe || '' },
        body: anhang
      }).then(alsJson).then(function (d) {
        if (!d.ok) throw new Error((d.fehler || ['Nicht angehängt.']).join(' '));
      });
    },

    /** Die Gestaltungsvorlage des Vortrags (thema.css): {text, summe} -
        text "" ohne Vorlage. */
    thema: function () {
      return api('thema').then(alsJson).then(function (d) {
        if (d.fehler) throw new Error(d.fehler);
        return d;
      });
    },

    /** Eine Aenderung {werte, regeln} nur rechnen lassen: {ok, fehler} oder
        {ok, alt, text, schwach, summe}. Geschrieben wird nichts. */
    themaRechnen: function (a) {
      return api('thema', '', {
        method: 'POST', headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ werte: a.werte, regeln: a.regeln, nur: true })
      }).then(alsJson);
    },

    /** Dieselbe Aenderung schreiben, auf dem Stand mit dieser Pruefsumme. */
    themaAendern: function (a, summe) {
      return api('thema', '', {
        method: 'POST', headers: { 'Content-Type': 'application/json; charset=utf-8', 'X-Basis': summe || '' },
        body: JSON.stringify({ werte: a.werte, regeln: a.regeln })
      }).then(alsJson).then(function (d) {
        if (!d.ok) throw new Error((d.fehler || ['Nicht geändert.']).join(' '));
      });
    },

    /* ------------------------------------------------------ Verlauf */

    /** Die Schnappschuesse, neueste zuerst. */
    verlauf: function () {
      return api('verlauf').then(alsJson).then(function (d) { return d.verlauf; });
    },

    /** Was sich seit diesem Schnappschuss geaendert hat, als diff-Zeilen. */
    verlaufUnterschied: function (marke) {
      return api('verlauf', '&marke=' + encodeURIComponent(marke))
        .then(alsJson).then(function (d) { return d.unterschied; });
    },

    /** Zuruecknehmen - geht durch denselben Schreibweg wie alles andere. */
    verlaufZurueck: function (marke) {
      return api('verlauf', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ marke: marke })
      }).then(alsJson).then(function (d) {
        // Ein Stand von kern/ (7c) antwortet mit {fehler} statt 400
        if (d.fehler) throw new Error(d.fehler);
        return d.verlauf;
      });
    },

    dunkel: function () {
      return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
    },

    /** Auswahldialog des Betriebssystems: 'ordner' oder 'datei'.
        Liefert einen Pfad oder null, wenn abgebrochen wurde. Der Browser
        darf den Pfad einer Datei nicht erfahren - deshalb waehlt das
        Gehaeuse, nicht die Oberflaeche. */
    waehlen: function (art) {
      return api('waehlen', '&art=' + encodeURIComponent(art))
        .then(alsJson).then(function (d) { return d.pfad; });
    },

    /** Die Vortraege neben diesem - fuer die Auswahl einer Vorlage. */
    vortraege: function () {
      return api('vortraege').then(alsJson).then(function (d) { return d.vortraege; });
    },

    /* -------------------------------------------------------- Modell */

    /** Ob ein Modell gerufen werden kann: {paket, schluessel, modell,
        max_zeichen, hinweis}. Nie der Schluessel. */
    kiStand: function () {
      return api('ki').then(alsJson);
    },

    /** Den Weg zum Modell umstellen: 'api' (Schluessel) oder 'abo'
        (Claude Code mit dem claude.ai-Abo). Liefert den neuen Stand. */
    /** Einstellungen: {lesen_anfrage, lesen_bau} - je null (keine
        Obergrenze) oder Zeichen; dazu min, max. */
    /** Ganzer Vortrag (6b): Zwischenstand je Bau, README des Vortrags. */
    bauLesen: function () {
      return api('bau').then(alsJson).then(function (d) { return d.bau; });
    },

    bauSichern: function (nr, stand) {
      return api('bau', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ nr: nr, stand: stand })
      }).then(alsJson);
    },

    readmeLesen: function () {
      return api('readme').then(alsJson).then(function (d) {
        if (d.fehler) throw new Error(d.fehler);
        return d.text;
      });
    },

    /** Ein Ordner des Projekts fuer den Dateibaum: {rel, eintraege, mehr,
        offen} | {fehler}. Nur Namen und Groessen, zaehlt nicht als Lesen. */
    baum: function (rel) {
      return api('baum', '&rel=' + encodeURIComponent(rel || '')).then(alsJson);
    },

    /** Die Quellen dieses Vortrags (Pfade relativ zum Projekt): [pfad] */
    quellen: function () {
      return api('quellen').then(alsJson).then(function (d) { return d.quellen || []; });
    },

    /** Ersetzt die Quellen: {quellen} | {fehler} */
    quellenSetzen: function (liste) {
      return api('quellen', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ quellen: liste })
      }).then(alsJson);
    },

    /** Eine Datei des Projekts fuer den Betrachter: {art, rel, name, bytes,
        extern, text?, hinweis?} | {fehler}. Kein Lesen des Modells. */
    datei: function (rel) {
      return api('datei', '&rel=' + encodeURIComponent(rel || '')).then(alsJson);
    },

    /** Bild oder PDF als ArrayBuffer (wirft mit Satz, wenn nicht). */
    dateiRoh: function (rel) {
      return api('datei', '&roh=1&rel=' + encodeURIComponent(rel || '')).then(function (r) {
        if (/json/.test(r.headers.get('Content-Type') || '')) {
          return r.json().then(function (d) { throw new Error(d.fehler || 'nicht lesbar'); });
        }
        return r.arrayBuffer();
      });
    },

    /** Mit dem Programm von Windows oeffnen: {ok} | {ok: false, fehler} */
    extern: function (rel) {
      return api('extern', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ rel: rel })
      }).then(alsJson);
    },

    /** kern/ des Vortrags auf den Stand der Werkstatt (7c):
        {geschrieben, kern, bauteile} | {fehler} */
    kernAktualisieren: function () {
      return api('kern', '', { method: 'POST' }).then(alsJson);
    },

    readmeSchreiben: function (text) {
      return api('readme', '', {
        method: 'POST',
        headers: { 'Content-Type': 'text/plain; charset=utf-8' },
        body: text
      }).then(function (r) { if (!r.ok) throw new Error('README nicht geschrieben (' + r.status + ')'); });
    },

    einstellungen: function () {
      return api('einstellungen').then(alsJson);
    },

    /** Ereignisse fuers Protokoll im Benutzerordner (protokoll.py) - es
        verlaesst den Rechner nie. beimGehen: per sendBeacon, damit es beim
        Schliessen noch ankommt. */
    protokoll: function (liste, beimGehen) {
      var rumpf = JSON.stringify({ ereignisse: liste });
      var adresse = '/api/protokoll?vortrag=' + encodeURIComponent(vortrag) + '&t=' + encodeURIComponent(token);
      if (beimGehen && navigator.sendBeacon) {
        navigator.sendBeacon(adresse, new Blob([rumpf], { type: 'application/json' }));
        return Promise.resolve();
      }
      return fetch(adresse, { method: 'POST', headers: { 'Content-Type': 'application/json; charset=utf-8' },
                              body: rumpf }).then(function () {}, function () {});
    },

    /** Die Gestaltungsvorlagen: {namen, gewaehlt}. Angelegt wird mit
        projektTun({tun: 'vortrag_neu', …, thema: name}). */
    themen: function () { return api('themen').then(alsJson); },

    einstellungenSetzen: function (daten) {
      return api('einstellungen', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify(daten)
      }).then(alsJson);
    },

    kiWeg: function (weg) {
      return api('kiweg', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ weg: weg })
      }).then(alsJson);
    },

    /** Anmeldestand von Claude Code: {angemeldet, art, ablauf, laeuft}.
        Nie die E-Mail-Adresse. */
    aboStand: function () {
      return api('abo').then(alsJson);
    },

    /** 'anmelden' startet `claude auth login` - die Anmeldeseite oeffnet
        sich im Browser; die Werkstatt sieht keine Zugangsdaten.
        'abmelden' meldet Claude Code ab. Liefert den neuen Stand. */
    aboTun: function (tun) {
      return api('abo', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ tun: tun })
      }).then(alsJson);
    },

    /** Dasselbe fuer Codex (ChatGPT-Abo): Stand {angemeldet, art, laeuft},
        'anmelden' startet `codex login` im Browser, 'abmelden' meldet ab. */
    codexStand: function () {
      return api('codex').then(alsJson);
    },

    codexTun: function (tun) {
      return api('codex', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ tun: tun })
      }).then(alsJson);
    },

    /** Dasselbe fuer die Antigravity CLI (Google-Konto): Stand {angemeldet,
        art, laeuft, rahmen, frei_ab}; 'anmelden' oeffnet agy in einem
        Konsolenfenster. Abmelden geht nur in agy selbst (/logout). */
    agyStand: function () {
      return api('agy').then(alsJson);
    },

    agyTun: function (tun) {
      return api('agy', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ tun: tun })
      }).then(alsJson);
    },

    /** Claude Desktop (desktop.py): {freigegeben, projekte, eintraege, ab,
        halt, bereit, abgelegt} - die Leseliste ab n, nie Inhalt. */
    desktopStand: function (ab) {
      return api('desktop', '&ab=' + (ab || 0)).then(alsJson);
    },

    /** 'freigeben' | 'entziehen' (das offene Projekt), 'anhalten' | 'weiter',
        'einrichten' (legt die .mcpb ab und zeigt sie im Explorer). */
    desktopTun: function (tun) {
      return api('desktop', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ tun: tun })
      }).then(alsJson);
    },

    /** Der Vortrag als eine Datei: {ok, name, html, bytes, eingebettet,
        entfernt} oder {ok: false, fehler}. Geschrieben wird nichts - die
        Oberflaeche bietet die Datei zum Herunterladen an. */
    exportieren: function () {
      return api('export').then(alsJson);
    },

    /** Dieselbe Datei, neben die index.html des Vortrags geschrieben
        (<Ordner>.html, 29. November 2026): {ok, name, bytes, entfernt}
        oder {ok: false, fehler}. Mit {zeigen: true} zeigt der Explorer sie. */
    veroeffentlichen: function (zeigen, blatt) {
      var was = {};
      if (zeigen) was.zeigen = true;
      if (blatt) was.blatt = true;
      return api('veroeffentlichen', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify(was)
      }).then(alsJson);
    },

    /** Das Arbeitsblatt (29. November 2026): {text, summe, fehler} -
        text ist "" ohne blatt.js. */
    blatt: function () {
      return api('blatt').then(alsJson);
    },

    /** blatt.js schreiben - nur die gepruefte Form; summe: die des Stands,
        auf dem gerechnet wurde (sonst 409). */
    blattSchreiben: function (text, summe) {
      return api('blatt', '', {
        method: 'POST',
        headers: { 'Content-Type': 'text/plain; charset=utf-8', 'X-Basis': summe || '' },
        body: text
      }).then(alsJson).then(function (d) {
        if (!d.ok) throw new Error(d.fehler || 'Nicht geschrieben.');
        return d;
      });
    },

    /** Eine Anfrage im Hintergrund, bei der das Modell im Projekt lesen
        darf: {system, nachricht, schema, lesen, obergrenze} -> {runde}.
        Dann kiRundeStand(runde, ab) bis fertig; kiStopp(runde) haelt an. */
    kiRunde: function (anfrage) {
      return api('ki/runde', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify(anfrage)
      }).then(alsJson);
    },

    /** {ereignisse (ab Nummer ab), fertig, ergebnis?} - wartet bis zu 8 s. */
    kiRundeStand: function (runde, ab) {
      return api('ki/runde', '&runde=' + encodeURIComponent(runde) + '&ab=' + (ab || 0)).then(alsJson);
    },

    kiStopp: function (runde) {
      return api('ki/stopp', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ runde: runde })
      }).then(alsJson);
    },

    /** Schickt, was werkstatt/ki/ki.js gebaut und die Oberflaeche gezeigt
        hat: {system, nachricht, schema}. Liefert {ok, antwort, nutzung,
        modell} oder {ok: false, fehler}. Der Netzaufruf passiert im
        Gehaeuse (host/lokal/ki.py), nie im Browser. */
    ki: function (anfrage) {
      return api('ki', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify(anfrage)
      }).then(alsJson);
    },

    /** Legt eine ungeschriebene Fassung der folien.js ab und laesst sie
        im Gehaeuse laufen - in einem eigenen Chrome ohne Netz, nicht in
        der Werkstatt. Liefert {ok, befunde, fehler, bild (data:-PNG)}.
        folie ist einsbasiert. */
    probe: function (text, folie, css, thema) {
      // Mit css bzw. thema (die ganze eigen.css, thema.css der Probe) als JSON, sonst wie bisher
      var mitCss = typeof css === 'string' || typeof thema === 'string';
      return api('probe', '', {
        method: 'POST',
        headers: { 'Content-Type': mitCss ? 'application/json; charset=utf-8' : 'text/plain; charset=utf-8' },
        body: mitCss ? JSON.stringify({ folien: text, css: css, thema: thema }) : text
      }).then(alsJson).then(function (d) {
        return api('probelauf', '&probe=' + encodeURIComponent(d.probe) +
                   '&folie=' + encodeURIComponent(folie)).then(alsJson);
      });
    },

    /* ---------------------------------------------------------- Chat */

    /** Der gespeicherte Chatverlauf aus werkstatt.json: [{folie, wunsch,
        antwort, ergebnis, zeit}]. folie ist einsbasiert. */
    chatLesen: function () {
      return api('chat').then(alsJson).then(function (d) { return d.chat || []; });
    },

    /** Ersetzt den gespeicherten Verlauf; der Rest von werkstatt.json bleibt. */
    chatSchreiben: function (chat) {
      return api('chat', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ chat: chat })
      }).then(alsJson).then(function (d) { return d.chat || []; });
    },

    /* ---------------------------------------------------- Schluessel */

    /** Was es ueber den Schluessel zu wissen gibt - nie er selbst.
        {da, quelle, endung, datei_da, umgebung_da, umgebungsname, ablage} */
    schluesselStand: function () {
      return api('schluessel').then(alsJson);
    },

    /** Eintragen. Geht nur in diese Richtung: Der Dienst legt ihn im
        Benutzerprofil ab und gibt wieder nur den Stand zurueck. */
    schluesselSetzen: function (wert) {
      return api('schluessel', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ schluessel: wert })
      }).then(alsJson);
    },

    schluesselLoeschen: function () {
      return api('schluessel', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ loeschen: true })
      }).then(alsJson);
    }
  };
})();
