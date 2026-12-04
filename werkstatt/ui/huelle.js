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
  setTimeout(function () { aufgabenHolen(); }, 0);
  setTimeout(function () { updateHolen(0); }, 2000);
  window.addEventListener('pagehide', function () {
    try {
      navigator.sendBeacon('/api/tschuess?t=' + encodeURIComponent(token), new Blob([''], { type: 'text/plain' }));
    } catch (e) { /* dann endet er nach OHNE_ZEICHEN */ }
  });

  /* Ein Doppelklick auf eine .slidewright, waehrend die Werkstatt laeuft
     (2. Dezember 2026, Scheibe E): Die zweite Werkstatt gibt den Pfad an diese
     weiter, der Dienst prueft ihn und legt eine Aufgabe ab - ein neuer
     Reiter, eine Meldung, oder das Angebot, ins andere Projekt zu wechseln.
     Nichts wechselt ungefragt. */
  var aufgabeAb = 1e9;                 // beim ersten Mal: nur, was ab jetzt kommt
  function aufgabenHolen() {
    fetch('/api/aufgabe?t=' + encodeURIComponent(token) + '&ab=' + aufgabeAb).then(function (r) {
      return r.json();
    }).then(function (d) {
      aufgabeAb = typeof d.ab === 'number' ? d.ab : aufgabeAb;
      (d.aufgaben || []).forEach(aufgabeTun);
      setTimeout(aufgabenHolen, 2000);
    }).catch(function () { setTimeout(aufgabenHolen, 5000); });
  }

  function hinweisZeigen(text, knopf, tun) {
    var h = E('aufgabenhinweis');
    h.textContent = text;
    if (knopf) {
      var k = document.createElement('button');
      k.className = 'klein';
      k.textContent = knopf;
      k.addEventListener('click', tun);
      h.appendChild(k);
    }
    var weg = document.createElement('button');
    weg.className = 'klein nur-symbol';
    weg.textContent = '×';
    weg.title = 'Schließen';
    weg.addEventListener('click', function () { h.hidden = true; });
    h.appendChild(weg);
    h.hidden = false;
  }

  /* Neue Fassung (Schritt 3): Der Dienst sieht beim Start einmal nach; hier
     steht das Angebot. Laden und Einspielen nur auf Klick - und nicht, solange
     ein Reiter Ungespeichertes hat oder arbeitet. */
  var updateGezeigt = false;
  function updateHolen(versuch) {
    api('update').then(function (u) {
      if (u.gerade && !updateGezeigt) {
        updateGezeigt = true;
        hinweisZeigen('Slidewright ist jetzt auf ' + String(u.gerade).slice(0, 20) + '.');
      }
      if (u.phase === 'pruefe' && versuch < 20) { setTimeout(function () { updateHolen(versuch + 1); }, 3000); return; }
      if (u.phase === 'neu') updateAnbieten(u);
    }).catch(function () { /* Dienst weg: egal */ });
  }

  function belegt() {
    return reiter.filter(function (r) { return r.zustand && (r.zustand.ungespeichert || r.zustand.arbeitet); });
  }

  function updateAnbieten(u) {
    var v = String(u.version || '').slice(0, 20);
    var seite = typeof u.seite === 'string' && /^https:\/\/github\.com\//.test(u.seite) ? u.seite : null;
    if (u.kann || !u.signiert) {
      // Kein Einspielen hier (Git-Klon, Programme-Ordner, keine Signatur): nur die Seite
      hinweisZeigen('Slidewright ' + v + ' ist da.', seite ? 'Zur Seite' : null, function () { window.open(seite, '_blank', 'noopener'); });
      return;
    }
    hinweisZeigen('Slidewright ' + v + ' ist da.', 'Aktualisieren', function () {
      var b = belegt();
      if (b.length) {
        hinweisZeigen('Erst speichern bzw. die Anfrage abwarten in: ' + b.map(function (r) { return r.name; }).join(', '));
        return;
      }
      api('update', { tun: 'laden' }).then(function (r) {
        if (r.fehler) { hinweisZeigen(String(r.fehler).slice(0, 300)); return; }
        updateLaedt(v);
      });
    });
  }

  function updateLaedt(v) {
    api('update').then(function (u) {
      if (u.phase === 'laedt') {
        hinweisZeigen('Lade Slidewright ' + v + ' … ' + (u.fortschritt || 0) + ' %');
        setTimeout(function () { updateLaedt(v); }, 700);
      } else if (u.phase === 'bereit') {
        if (belegt().length) { hinweisZeigen('Geladen. Erst speichern, dann noch einmal.'); return; }
        hinweisZeigen('Geprüft. Slidewright schließt sich und startet als ' + v + ' neu …');
        verlassenErlaubt = true;
        api('update', { tun: 'einspielen' }).then(function (r) {
          if (r.fehler) { verlassenErlaubt = false; hinweisZeigen(String(r.fehler).slice(0, 300)); }
        });
      } else if (u.phase === 'fehler') {
        hinweisZeigen(String(u.fehler || 'Update gescheitert.').slice(0, 300));
      }
    });
  }

  function aufgabeTun(a) {
    if (!a || typeof a !== 'object') return;
    if (a.art === 'reiter' && typeof a.kennung === 'string') {
      laden(a.kennung).then(allenSagen);
    } else if (a.art === 'meldung') {
      hinweisZeigen(String(a.text || '').slice(0, 300));
    } else if (a.art === 'wechsel') {
      hinweisZeigen('„' + String(a.name || '').slice(0, 80) + '“ liegt in einem anderen Projekt.', 'Öffnen …', function () {
        var offen = reiter.filter(function (r) { return r.zustand && (r.zustand.ungespeichert || r.zustand.arbeitet); });
        if (offen.length) {
          hinweisZeigen('Erst speichern bzw. die Anfrage abwarten in: ' +
                        offen.map(function (r) { return r.name; }).join(', '));
          return;
        }
        // Projekt schliessen: die Startseite fragt dann, welchem Ordner vertraut wird
        api('projekt', { tun: 'schliessen' }).then(function () { location.reload(); });
      });
    }
  }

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
    obenZeichnen();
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
      var oben = { ki: d.ki && typeof d.ki === 'object' ? d.ki : null,
                   befehle: d.befehle && typeof d.befehle === 'object' ? d.befehle : {} };
      if (r.start) { startZustand = oben; obenZeichnen(); return; }
      r.zustand = { ungespeichert: !!d.ungespeichert, arbeitet: !!d.arbeitet, bau: !!d.bau,
                    ki: oben.ki, befehle: oben.befehle };
      zeichnen();
      obenZeichnen();
    } else if (d.art === 'reiter' && typeof d.kennung === 'string') {
      laden(d.kennung).then(allenSagen);
    } else if (d.art === 'neu laden') {
      location.reload();
    } else if (d.art === 'praesentieren' && r.kennung === aktiv) {
      // Der sichtbare Reiter traegt vor: Oberleiste weg, Vollbild
      praesentierend = !!d.an;
      document.body.classList.toggle('praesentieren', praesentierend);
      try {
        if (praesentierend && !document.fullscreenElement && document.documentElement.requestFullscreen) {
          document.documentElement.requestFullscreen().catch(function () { /* dann im Fenster */ });
        } else if (!praesentierend && document.fullscreenElement && document.exitFullscreen) {
          document.exitFullscreen().catch(function () { /* schon draussen */ });
        }
      } catch (x) { /* ohne Vollbild */ }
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

  // Esc im Vollbild nimmt der Browser - dann endet auch das Vortragen im Reiter
  var praesentierend = false;
  document.addEventListener('fullscreenchange', function () {
    if (document.fullscreenElement || !praesentierend) return;
    praesentierend = false;
    document.body.classList.remove('praesentieren');
    var r = reiter.filter(function (x) { return x.kennung === aktiv; })[0];
    if (r && r.rahmen && r.rahmen.contentWindow) {
      r.rahmen.contentWindow.postMessage({ sw6d: true, art: 'befehl', was: 'praesentieren-aus' }, location.origin);
    }
  });

  document.addEventListener('keydown', function (ev) {
    if (ev.ctrlKey && (ev.key === 'PageDown' || ev.key === 'PageUp') && reiter.length > 1) {
      ev.preventDefault();
      var i = reiter.findIndex(function (x) { return x.kennung === aktiv; });
      zeigen(reiter[(i + (ev.key === 'PageDown' ? 1 : -1) + reiter.length) % reiter.length].kennung);
    }
  });

  // Ein Neuladen oder Schliessen des Fensters mit Ungespeichertem: der Browser fragt -
  // ausser die Huelle hat schon selbst gefragt (schliessenFragen)
  var verlassenErlaubt = false;
  window.addEventListener('beforeunload', function (ev) {
    if (!verlassenErlaubt && reiter.some(function (r) { return r.zustand && r.zustand.ungespeichert; })) {
      ev.preventDefault();
      ev.returnValue = '';
    }
  });

  /* ------------------------------------------------ Oberleiste (28.11.)
     Menue, Weg zum Modell, Fensterknoepfe. Befehle gehen an den sichtbaren
     Rahmen (einen Reiter oder die Startseite) - dort stehen dieselben Wege
     wie bisher; hier wird nichts doppelt gebaut. */
  var startZustand = { ki: null, befehle: {} };

  function sichtbarerRahmen() {
    var r = reiter.filter(function (x) { return x.kennung === aktiv; })[0];
    return r ? r.rahmen : start;
  }

  function sichtbarerZustand() {
    var r = reiter.filter(function (x) { return x.kennung === aktiv; })[0];
    return r ? (r.zustand || {}) : startZustand;
  }

  function befehlSenden(was) {
    menueZu();
    if (was === 'beenden') { schliessenFragen(); return; }
    var f = sichtbarerRahmen();
    if (f && f.contentWindow) f.contentWindow.postMessage({ sw6d: true, art: 'befehl', was: was }, location.origin);
  }

  function obenZeichnen() {
    var z = sichtbarerZustand();
    var ki = z.ki;
    E('ki-text').textContent = ki ? ki.text : '…';
    E('ki-punkt').className = 'ki-punkt' + (ki && ki.ok ? ' ok' : ki ? ' fehlt' : '');
    E('ki-stand').title = ki ? (ki.ok ? ki.text + ' — bereit. Klicken: Verbindungen ansehen und wechseln.'
                                      : ki.text + ' — ' + (ki.warum || 'nicht bereit') + '. Klicken zum Einrichten.')
                             : 'Verbindung zum Modell';
    var b = z.befehle || {};
    Array.prototype.forEach.call(document.querySelectorAll('#oberleiste [data-braucht]'), function (k) {
      k.disabled = !b[k.dataset.braucht];
    });
  }

  function E(id) { return document.getElementById(id); }

  function menueZu() {
    E('m-datei-liste').hidden = true;
    E('m-datei').setAttribute('aria-expanded', 'false');
  }

  E('m-datei').addEventListener('click', function (ev) {
    ev.stopPropagation();
    var auf = E('m-datei-liste').hidden;
    E('m-datei-liste').hidden = !auf;
    E('m-datei').setAttribute('aria-expanded', String(auf));
    if (auf) {
      var erster = E('m-datei-liste').querySelector('button:not([disabled]):not([hidden])');
      if (erster) erster.focus();
    }
  });
  Array.prototype.forEach.call(document.querySelectorAll('#oberleiste [data-befehl]'), function (k) {
    k.addEventListener('click', function () { befehlSenden(k.dataset.befehl); });
  });
  E('ki-stand').addEventListener('click', function () { befehlSenden('verbindungen'); });

  /* Claude Desktop liest in Slidewright (desktop.py): Keine Wahl wie der Weg
     daneben, nur eine Anzeige - da, solange ein Projekt freigegeben ist,
     Kupfer, solange gelesen wird, Bernstein, wenn angehalten (Regel 6). */
  var desktopAb = 0, desktopLetztes = null, desktopUhr = null;
  function desktopNachsehen() {
    fetch('/api/desktop?t=' + encodeURIComponent(token) + '&ab=' + desktopAb).then(function (r) {
      return r.ok ? r.json() : null;
    }).then(function (s) {
      if (!s || !Array.isArray(s.projekte)) return;
      var neu = (s.eintraege || []).filter(function (e) { return e.art !== 'stopp' && e.art !== 'weiter'; });
      if (neu.length) desktopLetztes = neu[neu.length - 1];
      desktopAb = s.ab;
      var da = s.projekte.length > 0;
      var liest = da && !s.halt && s.zuletzt && (Date.now() / 1000 - s.zuletzt) < 8 && !!desktopLetztes;
      E('desktop-stand').hidden = !da;
      E('desktop-punkt').className = 'ki-punkt' + (s.halt ? ' fehlt' : liest ? ' liest' : ' ok');
      E('desktop-text').textContent = 'Claude Desktop' + (s.halt ? ' · angehalten' : liest ? ' · liest' : '');
      var l = desktopLetztes;
      E('desktop-stand').title = 'Claude Desktop liest in: ' + s.projekte.join(', ') +
        (l ? '\nZuletzt: ' + (l.art === 'abgelehnt' ? 'nicht gelesen' : l.art) + ' ' +
             [l.projekt, l.pfad].filter(Boolean).join(' / ') : '') +
        '\nKlicken: Liste ansehen, anhalten, Freigabe ändern.';
      clearTimeout(desktopUhr);
      desktopUhr = setTimeout(desktopNachsehen, da ? 2000 : 10000);
    }).catch(function () {
      clearTimeout(desktopUhr);
      desktopUhr = setTimeout(desktopNachsehen, 10000);
    });
  }
  E('desktop-stand').addEventListener('click', function () { befehlSenden('desktop'); });
  desktopNachsehen();
  document.addEventListener('click', function (ev) {
    if (!E('m-datei-liste').hidden && !E('m-datei-liste').contains(ev.target)) menueZu();
  });
  document.addEventListener('keydown', function (ev) {
    if (ev.key === 'Escape') menueZu();
    // Pfeiltasten im Menue
    if (!E('m-datei-liste').hidden && (ev.key === 'ArrowDown' || ev.key === 'ArrowUp')) {
      ev.preventDefault();
      var liste = Array.prototype.slice.call(E('m-datei-liste').querySelectorAll('button:not([disabled]):not([hidden])'));
      var i = liste.indexOf(document.activeElement);
      var n = liste[(i + (ev.key === 'ArrowDown' ? 1 : -1) + liste.length) % liste.length];
      if (n) n.focus();
    }
  });
  // Das Menue schliesst auch, wenn in einen Rahmen geklickt wird
  window.addEventListener('blur', menueZu);

  /* ------------------------------------------------ Das eigene Fenster
     Nur, wenn der Dienst es anbietet (fenster.py): Die Leiste von Edge wird
     abgeschnitten, diese Oberleiste ist die Titelleiste. Ziehen und Groesse
     aendern macht der Dienst - er folgt dem Mauszeiger, bis losgelassen. */
  var fensterDa = false;

  /* Schliessen (Nutzer, 2. Dezember 2026: „das Schliessen geht nicht immer,
     manchmal tut es nichts“). Gemessen: Mit Ungespeichertem fragte der
     Browser per beforeunload - als eigenes kleines Fenster neben dem
     zugeschnittenen, leicht uebersehen. Jetzt fragt die Huelle selbst, sichtbar
     an ihrem Knopf (zweiter Klick wie beim Reiter), und laesst die Frage des
     Browsers danach weg. Der Dienst beendet den eigenen Edge-Prozess, falls
     das Fenster trotzdem stehen bleibt (fenster.schliessen). */
  var schliessenFragt = false;
  var schliessenUhr = null;
  function schliessenFragen() {
    var offen = reiter.filter(function (r) { return r.zustand && (r.zustand.ungespeichert || r.zustand.arbeitet); });
    if (offen.length && !schliessenFragt) {
      schliessenFragt = true;
      var was = offen.some(function (r) { return r.zustand.arbeitet; }) ? 'eine Anfrage läuft noch' : 'nicht gespeichert';
      var knopf = E('f-zu');
      knopf.classList.add('fragt');
      knopf.title = 'In ' + offen.map(function (r) { return r.name || 'einem Reiter'; }).join(', ') + ': ' + was +
        '. Noch einmal klicken schließt trotzdem.';
      E('schliessenhinweis').textContent = was === 'nicht gespeichert'
        ? 'Ungespeichertes geht verloren — noch einmal klicken schließt.'
        : 'Eine Anfrage läuft noch — noch einmal klicken schließt.';
      E('schliessenhinweis').hidden = false;
      clearTimeout(schliessenUhr);
      schliessenUhr = setTimeout(function () {
        schliessenFragt = false;
        knopf.classList.remove('fragt');
        knopf.title = 'Schließen';
        E('schliessenhinweis').hidden = true;
      }, 4000);
      return;
    }
    verlassenErlaubt = true;
    E('schliessenhinweis').hidden = true;
    if (!fensterDa) {
      // Ohne eigenes Fenster (Browser-Reiter) darf ein Skript das Fenster oft
      // nicht schliessen - dann wenigstens sagen, was zu tun ist
      window.close();
      setTimeout(function () {
        E('schliessenhinweis').textContent = 'Dieses Fenster schließt der Browser - Strg+W oder Alt+F4.';
        E('schliessenhinweis').hidden = false;
      }, 400);
      return;
    }
    fenster('zu').then(function (st) {
      if (st && st.ok) return;
      if (!st) {
        // Keine Antwort: Der Dienst ist schon beendet (4. Dezember 2026 - nach
        // dem Schlaf des Rechners). Dann kann ihn niemand um das Schliessen
        // bitten; der Browser darf es vielleicht selbst
        window.close();
        setTimeout(function () {
          E('schliessenhinweis').textContent = 'Slidewright läuft nicht mehr - Alt+F4 schließt dieses Fenster.';
          E('schliessenhinweis').hidden = false;
        }, 400);
        return;
      }
      E('schliessenhinweis').textContent = 'Das Fenster ließ sich nicht schließen - Alt+F4 schließt es.';
      E('schliessenhinweis').hidden = false;
      verlassenErlaubt = false;
    });
  }

  function fenster(tun, mehr) {
    if (!fensterDa) {
      if (tun === 'zu') window.close();
      return Promise.resolve(null);
    }
    var d = { tun: tun };
    Object.keys(mehr || {}).forEach(function (k) { d[k] = mehr[k]; });
    return api('fenster', d).then(function (st) {
      if (st && typeof st.maximiert === 'boolean') {
        document.body.classList.toggle('maximiert', st.maximiert);
        E('f-max').title = st.maximiert ? 'Verkleinern' : 'Maximieren';
        E('f-max').setAttribute('aria-label', st.maximiert ? 'Verkleinern' : 'Maximieren');
      }
      return st;
    }).catch(function () { return null; });
  }

  function bereichSetzen() {
    var dpr = window.devicePixelRatio || 1;
    return fenster('bereich', { b: Math.round(window.innerWidth * dpr), h: Math.round(window.innerHeight * dpr) });
  }

  function fensterEinrichten() {
    fetch('/api/fenster?t=' + encodeURIComponent(token)).then(function (r) {
      return r.ok ? r.json() : null;
    }).then(function (st) {
      if (!st || !st.verfuegbar) return;
      fensterDa = true;
      var alt = document.title;
      var marke = 'swfenster' + Math.random().toString(36).slice(2, 12) + Date.now().toString(36);
      document.title = marke;
      return fenster('finden', { marke: marke }).then(function (r) {
        document.title = alt;
        if (!r || !r.gefunden) { fensterDa = false; return; }
        document.body.classList.add('eigenesfenster');
        E('fensterknoepfe').hidden = false;
        E('m-beenden').hidden = false;
        E('kanten').hidden = false;
        return bereichSetzen();
      });
    }).catch(function () { /* dann bleibt die Leiste des Browsers */ });
  }

  /** Wo gedrueckt wurde, in Bildschirmpixeln. */
  function zeigerStart(ev) {
    var dpr = window.devicePixelRatio || 1;
    return [Math.round(ev.screenX * dpr), Math.round(ev.screenY * dpr)];
  }

  var bereichUhr = null;
  window.addEventListener('resize', function () {
    if (!fensterDa) return;
    clearTimeout(bereichUhr);
    bereichUhr = setTimeout(bereichSetzen, 40);
  });
  E('f-min').addEventListener('click', function () { fenster('min'); });
  E('f-max').addEventListener('click', function () { fenster('max').then(bereichSetzen); });
  E('f-zu').addEventListener('click', schliessenFragen);
  // Ziehen an der freien Flaeche der Oberleiste, Doppelklick maximiert
  E('oberleiste').addEventListener('pointerdown', function (ev) {
    if (!fensterDa || ev.button !== 0 || ev.target.closest('button, a, input, .reiter-tab, .menueliste')) return;
    fenster('ziehen', { art: 'bewegen', start: zeigerStart(ev) });
  });
  E('oberleiste').addEventListener('dblclick', function (ev) {
    if (!fensterDa || ev.target.closest('button, a, input, .reiter-tab, .menueliste')) return;
    fenster('max').then(bereichSetzen);
  });
  Array.prototype.forEach.call(document.querySelectorAll('#kanten .kante'), function (k) {
    k.addEventListener('pointerdown', function (ev) {
      if (ev.button !== 0) return;
      ev.preventDefault();
      fenster('ziehen', { art: k.dataset.kante, start: zeigerStart(ev) });
    });
  });

  obenZeichnen();
  fensterEinrichten();
  laden();
})();
