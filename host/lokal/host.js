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

  function api(pfad, zusatz, einstellungen) {
    var frage = '?vortrag=' + encodeURIComponent(vortrag) +
                '&t=' + encodeURIComponent(token) + (zusatz || '');
    return fetch('/api/' + pfad + frage, einstellungen)
      .then(function (r) {
        if (!r.ok) return r.text().then(function (t) { throw new Error(t || r.status); });
        return r;
      });
  }

  function alsJson(r) { return r.json(); }

  window.HOST = {
    name: 'lokal',

    vortragName: function () { return vortrag; },

    vorschauUrl: function () {
      return '/' + encodeURIComponent(vortrag) + '/index.html';
    },

    lesen: function () {
      return api('folien').then(function (r) { return r.text(); });
    },

    schreiben: function (text) {
      return api('folien', '', {
        method: 'POST',
        headers: { 'Content-Type': 'text/plain; charset=utf-8' },
        body: text
      }).then(function () {});
    },

    dunkel: function () {
      return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
    },

    /* --------------------------------------------------- Unterlagen */

    /** Bestand mit Zahlen: was da ist, wie viele Zeichen, was fehlt. */
    unterlagenLesen: function () {
      return api('unterlagen').then(alsJson);
    },

    /** Speichert die Auswahl und liefert den neuen Bestand zurueck. */
    unterlagenSchreiben: function (daten) {
      return api('unterlagen', '', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        body: JSON.stringify(daten)
      }).then(alsJson);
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
