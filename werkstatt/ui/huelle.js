/* Die Huelle mit Reitern (Fahrplan 6d).

   Ein Rahmen je offenem Vortrag, jeder die ganze Werkstatt mit eigener
   Kennung (index.html?vortrag=…&eingebettet=1). Die Huelle kennt nur die
   Reiter: welche offen sind (GET /api/reiter), oeffnen, schliessen, den
   zuletzt aktiven merken (POST /api/reiter). Alles andere macht der Rahmen.

   Mit den Rahmen spricht sie nur per postMessage, nur mit derselben
   Herkunft und nur mit ihren eigenen Rahmen. Eine Vorschau (anderer Port)
   koennte parent.parent erreichen - ihre Herkunft passt nie.

   Gebaut wird in einem Reiter zur Zeit; das setzt der Dienst durch
   (runde_erlaubt), nicht die Huelle. */

(function () {
  'use strict';

  var token = new URLSearchParams(location.search).get('t') || '';

  // Fuer protokoll.js: was in der Huelle geklickt wird (Reiter), ins
  // Protokoll im Benutzerordner - nie aus dem Rechner hinaus
  window.HUELLE_PROTOKOLL = function (liste, beimGehen) {
    var rumpf = JSON.stringify({ ereignisse: liste });
    var adresse = '/api/protokoll?t=' + encodeURIComponent(token);
    if (beimGehen && navigator.sendBeacon) {
      navigator.sendBeacon(adresse, new Blob([rumpf], { type: 'application/json' }));
      return;
    }
    fetch(adresse, { method: 'POST', headers: { 'Content-Type': 'application/json; charset=utf-8' }, body: rumpf })
      .catch(function () { /* dann eben nicht */ });
  };
  var reiter = [];          // {kennung, name, rel, adresse, rahmen, zustand, fragt}
  var aktiv = null;
  var start = null;         // der Rahmen der Startseite, solange kein Vortrag offen ist
  var leiste = document.getElementById('reiterleiste');
  var raum = document.getElementById('reiterrahmen');

  /* Der Dienst endet mit diesem Fenster (werkstatt.py, mit_fenster_enden):
     Lebenszeichen gleich und alle 20 s, beim Schliessen ein Abschied. Ein
     Neuladen meldet sich sofort wieder - dann bleibt er. Ohne das lief
     pythonw nach dem Schliessen ewig weiter, und ein ausgepackter Ordner
     liess sich nicht loeschen. */
  function leben() {
    fetch('/api/leben?t=' + encodeURIComponent(token)).catch(function () { /* Dienst weg: egal */ });
  }
  leben();
  setInterval(leben, 20000);
  window.addEventListener('pagehide', function () {
    try {
      navigator.sendBeacon('/api/tschuess?t=' + encodeURIComponent(token), new Blob([''], { type: 'text/plain' }));
    } catch (e) { /* dann endet er nach OHNE_ZEICHEN */ }
  });

  function api(pfad, daten) {
    var mehr = daten === undefined ? {} : {
      method: 'POST',
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
      body: JSON.stringify(daten)
    };
    return fetch('/api/' + pfad + '?t=' + encodeURIComponent(token), mehr).then(function (r) {
      return r.json().catch(function () { return { fehler: 'Antwort ' + r.status }; });
    });
  }

  function rahmenBauen(adresse, titel) {
    var f = document.createElement('iframe');
    f.src = adresse;
    f.title = titel;
    f.hidden = true;
    raum.appendChild(f);
    return f;
  }

  /** Was der Dienst offen hat, mit dem abgleichen, was hier steht -
      vorhandene Rahmen bleiben, wie sie sind (nichts wird neu geladen). */
  function abgleichen(daten) {
    var neu = daten.reiter || [];
    reiter = reiter.filter(function (r) {
      var bleibt = neu.some(function (n) { return n.kennung === r.kennung; });
      if (!bleibt) r.rahmen.remove();
      return bleibt;
    });
    neu.forEach(function (n) {
      if (reiter.some(function (r) { return r.kennung === n.kennung; })) return;
      reiter.push({ kennung: n.kennung, name: n.name, rel: n.rel, adresse: n.adresse,
                    rahmen: rahmenBauen(n.adresse, n.name), zustand: {}, fragt: false });
    });
    if (!reiter.length && !start) start = rahmenBauen(daten.start, 'Startseite');
    if (reiter.length && start) { start.remove(); start = null; }
    document.title = (daten.projekt ? daten.projekt + ' · ' : '') + 'Slidewright Werkstatt';
  }

  function laden(zeigeDen) {
    return api('reiter').then(function (d) {
      abgleichen(d);
      zeigen(zeigeDen || (reiter.some(function (r) { return r.kennung === aktiv; }) ? aktiv : d.aktiv));
    });
  }

  function zeigen(kennung) {
    var r = reiter.filter(function (x) { return x.kennung === kennung; })[0] || reiter[0];
    aktiv = r ? r.kennung : null;
    reiter.forEach(function (x) { x.rahmen.hidden = x !== r; });
    if (start) start.hidden = !!r;
    zeichnen();
    if (r) {
      try { r.rahmen.focus(); } catch (e) { /* egal */ }
      // Nur mitgeteilt, nicht abgewartet - ist der Dienst gerade weg, ist das
      // kein Fehler der Seite (sonst eine unbehandelte Ausnahme, pruefe_reiter.py)
      api('reiter', { tun: 'aktiv', kennung: r.kennung }).catch(function () { /* egal */ });
    }
  }

  function zeichnen() {
    leiste.innerHTML = '';
    leiste.hidden = !reiter.length;
    reiter.forEach(function (r, i) {
      var z = r.zustand || {};
      var tab = document.createElement('div');
      tab.className = 'reiter-tab' + (r.kennung === aktiv ? ' hier' : '') + (r.fragt ? ' fragt' : '');
      var wahl = document.createElement('button');
      wahl.className = 'reiter-wahl';
      wahl.setAttribute('role', 'tab');
      wahl.setAttribute('aria-selected', String(r.kennung === aktiv));
      wahl.title = r.rel || '(Projektwurzel)';
      var name = document.createElement('span');
      name.className = 'reiter-name';
      name.textContent = r.name;
      wahl.appendChild(name);
      if (z.arbeitet) {
        var s = document.createElement('span');
        s.className = 'reiter-marke arbeitet';
        s.textContent = '⟳';
        s.title = z.bau ? 'baut einen ganzen Vortrag' : 'eine Frage läuft';
        wahl.appendChild(s);
      } else if (z.ungespeichert) {
        var u = document.createElement('span');
        u.className = 'reiter-marke ungespeichert';
        u.textContent = '●';
        u.title = 'ungespeichert';
        wahl.appendChild(u);
      }
      wahl.addEventListener('click', function () { zeigen(r.kennung); });
      var zu = document.createElement('button');
      zu.className = 'reiter-zu nur-symbol';
      zu.textContent = r.fragt ? 'Schließen?' : '✕';
      zu.title = r.fragt ? (z.arbeitet ? 'Die laufende Frage wird angehalten' : 'Ungespeichertes geht verloren')
                         : 'Reiter schließen — der Vortrag bleibt, wie er ist';
      zu.setAttribute('aria-label', 'Reiter ' + r.name + ' schließen');
      zu.addEventListener('click', function (ev) { ev.stopPropagation(); schliessen(r); });
      tab.appendChild(wahl);
      tab.appendChild(zu);
      leiste.appendChild(tab);
    });
  }

  function schliessen(r) {
    var z = r.zustand || {};
    // Was noch arbeitet oder ungespeichert ist, schliesst erst beim zweiten Klick
    if ((z.arbeitet || z.ungespeichert) && !r.fragt) {
      r.fragt = true;
      zeichnen();
      setTimeout(function () { if (r.fragt) { r.fragt = false; zeichnen(); } }, 4000);
      return;
    }
    var stelle = reiter.indexOf(r);
    api('reiter', { tun: 'zu', kennung: r.kennung }).then(function (d) {
      // Nur, wenn der Dienst ihn wirklich geschlossen hat - sonst gilt
      // seine Kennung weiter, und der Rahmen kaeme beim naechsten Laden wieder
      if (!d || !d.ok) { r.fragt = false; zeichnen(); return laden(aktiv); }
      r.rahmen.remove();
      reiter = reiter.filter(function (x) { return x !== r; });
      var naechster = reiter[Math.min(stelle, reiter.length - 1)];
      return laden(r.kennung === aktiv ? (naechster && naechster.kennung) : aktiv);
    }).then(allenSagen);
  }

  /** Die anderen Rahmen sollen ihre Vortragsliste neu holen (offen-Marken). */
  function allenSagen() {
    reiter.forEach(function (r) {
      r.rahmen.contentWindow.postMessage({ sw6d: true, art: 'neu?' }, location.origin);
    });
  }

  function vonWem(quelle) {
    if (start && start.contentWindow === quelle) return { start: true };
    return reiter.filter(function (r) { return r.rahmen.contentWindow === quelle; })[0] || null;
  }

  window.addEventListener('message', function (e) {
    if (e.origin !== location.origin) return;
    var d = e.data;
    if (!d || typeof d !== 'object' || !d.sw6d) return;
    var r = vonWem(e.source);
    if (!r) return;
    if (d.art === 'zustand') {
      if (r.start) return;
      r.zustand = { ungespeichert: !!d.ungespeichert, arbeitet: !!d.arbeitet, bau: !!d.bau };
      zeichnen();
    } else if (d.art === 'reiter' && typeof d.kennung === 'string') {
      laden(d.kennung).then(allenSagen);
    } else if (d.art === 'neu laden') {
      location.reload();
    } else if (d.art === 'wechsel?') {
      var halt = reiter.filter(function (x) {
        return x !== r && x.zustand && (x.zustand.ungespeichert || x.zustand.arbeitet);
      })[0];
      e.source.postMessage({ sw6d: true, art: 'antwort', id: d.id, frei: !halt,
                             grund: halt ? 'Im Reiter „' + halt.name + '“ ist noch etwas ' +
                               (halt.zustand.arbeitet ? 'am Laufen' : 'ungespeichert') +
                               ' — erst dort abschließen.' : '' }, location.origin);
    } else if (d.art === 'weiter' && reiter.length > 1) {
      var i = reiter.findIndex(function (x) { return x.kennung === aktiv; });
      zeigen(reiter[(i + (d.um > 0 ? 1 : -1) + reiter.length) % reiter.length].kennung);
    }
  });

  document.addEventListener('keydown', function (ev) {
    if (ev.ctrlKey && (ev.key === 'PageDown' || ev.key === 'PageUp') && reiter.length > 1) {
      ev.preventDefault();
      var i = reiter.findIndex(function (x) { return x.kennung === aktiv; });
      zeigen(reiter[(i + (ev.key === 'PageDown' ? 1 : -1) + reiter.length) % reiter.length].kennung);
    }
  });

  // Ein Neuladen oder Schliessen des Fensters mit Ungespeichertem: der Browser fragt
  window.addEventListener('beforeunload', function (ev) {
    if (reiter.some(function (r) { return r.zustand && r.zustand.ungespeichert; })) {
      ev.preventDefault();
      ev.returnValue = '';
    }
  });

  laden();
})();
