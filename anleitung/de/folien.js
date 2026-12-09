/* Slidewright - Anleitung (deutsch).
   Die Bilder kommen aus bilder.js (werkzeug/anleitung_bilder.py, echte
   Werkstatt mit nachgebautem Modell); hier stehen nur die Folien und der
   Helfer bild(), der ein Bild mit nummerierten Markierungen zeichnet. */

(function () {
  'use strict';

  var folien = [];
  var A = window.ANLEITUNG || {};

  window.VORTRAG_DAUER = 10;

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  /* Ein Bildschirmfoto mit Markierungen.
     schritte: [{m: 'marke' oder 'anderesbild:marke' oder null, t: Titel, s: Satz}]
     Markierung n erscheint mit Schritt n; ein Klick auf sie oder ihre Zeile hebt beide hervor. */
  function bild(name, schritte, ganz) {
    var d = A[name];
    if (!d) return '<p class="anl-vorher">Bild „' + esc(name) + '“ fehlt - werkzeug/anleitung_bilder.py ausführen.</p>';
    function rechteck(m) {
      if (!m) return null;
      if (Array.isArray(m)) {         // mehrere Elemente, eine Markierung
        var rs = m.map(rechteck).filter(Boolean);
        if (!rs.length) return null;
        var l = Math.min.apply(null, rs.map(function (q) { return q[0]; })),
          o = Math.min.apply(null, rs.map(function (q) { return q[1]; })),
          r = Math.max.apply(null, rs.map(function (q) { return q[0] + q[2]; })),
          u = Math.max.apply(null, rs.map(function (q) { return q[1] + q[3]; }));
        return [l, o, r - l, u - o];
      }
      var t = m.split(':');
      var q = t.length > 1 ? A[t[0]] : d;
      return q && q.p[t[t.length - 1]] || null;
    }
    // Ausschnitt: alle Markierungen samt Rand, im Seitenverhältnis 16:9
    var r = schritte.map(function (s) { return rechteck(s.m); }).filter(Boolean);
    var x0 = 0, y0 = 0, x1 = d.b, y1 = d.h;
    if (r.length && !ganz) {
      x0 = Math.min.apply(null, r.map(function (q) { return q[0]; })) - 70;
      y0 = Math.min.apply(null, r.map(function (q) { return q[1]; })) - 60;
      x1 = Math.max.apply(null, r.map(function (q) { return q[0] + q[2]; })) + 70;
      y1 = Math.max.apply(null, r.map(function (q) { return q[1] + q[3]; })) + 60;
      var w = Math.max(x1 - x0, 620), h = Math.max(y1 - y0, w * 0.52);
      w = Math.max(w, h / 0.52);
      var cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
      w = Math.min(w, d.b); h = Math.min(h, d.h);
      x0 = Math.max(0, Math.min(cx - w / 2, d.b - w));
      y0 = Math.max(0, Math.min(cy - h / 2, d.h - h));
      x1 = x0 + w; y1 = y0 + h;
    }
    var rad = Math.round((x1 - x0) / 45);
    var svg = '<svg class="anl-bild" viewBox="' + [x0, y0, x1 - x0, y1 - y0].map(Math.round).join(' ') +
      '" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Bildschirmfoto der Werkstatt">' +
      // Als Muster, nicht als <image>: so ist nur der Ausschnitt ein Element (die Pruefung
      // des Ueberstands misst jedes Element, auch was das SVG abschneidet)
      '<defs><pattern id="anl-' + name + '" patternUnits="userSpaceOnUse" x="0" y="0" width="' + d.b +
      '" height="' + d.h + '"><image href="' + d.src + '" x="0" y="0" width="' + d.b + '" height="' + d.h +
      '"/></pattern></defs>' +
      '<rect x="' + x0 + '" y="' + y0 + '" width="' + (x1 - x0) + '" height="' + (y1 - y0) + '" fill="url(#anl-' + name + ')"/>';
    var liste = '<ol class="anl-schritte">';
    var plaetze = [];
    schritte.forEach(function (s, i) {
      var nr = i + 1;
      var q = rechteck(s.m);
      if (q) {
        var px = q[0] - 6, py = q[1] - 6;
        // Die Nummer mittig über der Markierung, im Bild, und nie auf einer anderen
        var mx = Math.min(Math.max(px + (q[2] + 12) / 2, x0 + rad + 2), x1 - rad - 2);
        var my = Math.min(Math.max(py - rad - 3, y0 + rad + 2), y1 - rad - 2);
        while (plaetze.some(function (pl) { return Math.abs(pl[0] - mx) < rad * 2.3 && Math.abs(pl[1] - my) < rad * 2.3; })) {
          mx += rad * 2.4;
        }
        plaetze.push([mx, my]);
        svg += '<g class="marke ruhig" data-ab="' + nr + '" data-nr="' + nr + '" data-bedienbar>' +
          '<rect x="' + px + '" y="' + py + '" width="' + (q[2] + 12) + '" height="' + (q[3] + 12) + '" rx="8" ' +
          'vector-effect="non-scaling-stroke"/>' +
          '<circle cx="' + mx + '" cy="' + my + '" r="' + rad + '" vector-effect="non-scaling-stroke"/>' +
          '<text class="anl-nr" x="' + mx + '" y="' + (my + rad * 0.38) + '" text-anchor="middle" ' +
          'font-size="' + Math.round(rad * 1.1) + '">' + nr + '</text></g>';
      }
      liste += '<li data-ab="' + nr + '" data-nr="' + nr + '" data-bedienbar><span class="nr">' + nr + '</span>' +
        '<div><b>' + s.t + '</b><span class="text">' + s.s + '</span></div></li>';
    });
    svg += '</svg>';
    liste += '</ol>';
    return '<div class="anl"><div>' + liste + '</div>' +
      svg + '</div>';
  }

  function markieren(el, nr) {
    Array.prototype.forEach.call(el.querySelectorAll('[data-nr]'), function (e) {
      e.classList.toggle('an', String(nr) === e.getAttribute('data-nr'));
    });
  }

  // Für jede Bild-Folie dieselbe Bedienung
  function mitBild(f) {
    f.start = function (el) {
      function klick(e) {
        var z = e.target.closest && e.target.closest('[data-nr]');
        if (z && el.contains(z)) markieren(el, z.getAttribute('data-nr'));
      }
      el.addEventListener('click', klick);
      return function () { el.removeEventListener('click', klick); };
    };
    f.schritt = function (el, n) { markieren(el, n); };
    return f;
  }

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'Titel',
    kicker: 'Slidewright · Anleitung',
    inhalt: '<p class="riesig">Vom Skript zum <span class="hervor">Vortrag</span><br>– und zum Arbeitsblatt.</p>' +
      '<p class="aufgabe">Weiter mit → oder Leertaste · jede Nummer im Bild lässt sich anklicken</p>',
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Diese Anleitung ist selbst ein Slidewright-Vortrag. Jedes Bild stammt aus der echten Werkstatt.'
  });

  folien.push(mitBild({
    kicker: 'Schritt 1',
    titel: 'Projekt öffnen',
    inhalt: bild('projekt', [
      { m: null, t: 'Laden und starten', s: 'Zip von GitHub laden, auspacken, <code>Slidewright.cmd</code> doppelklicken. Keine Installation.' },
      { m: 'baum', t: 'Deine Unterlagen', s: '<i>Datei → Projekt öffnen</i>: den Ordner mit Skripten und Übungen wählen. Das Modell darf darin lesen.' },
      { m: 'neu', t: 'Neuer Vortrag', s: 'Ein Vortrag entsteht als Ordner im Projekt.' }
    ]),
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Ein Projekt ist ein Ordner, den du schon hast. Geschrieben wird nur in die Vorträge darin.'
  }));

  folien.push(mitBild({
    kicker: 'Schritt 2',
    titel: 'Einen Namen geben',
    inhalt: bild('neuer-vortrag', [
      { m: 'name', t: 'Name', s: 'Daraus wird der Ordner und später der Name der veröffentlichten Datei.' },
      { m: 'anlegen', t: 'Anlegen', s: 'Der Vortrag ist leer – eine Titelfolie, sonst nichts.' }
    ]),
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Der Ordner im Projekt wird vorgeschlagen, man kann ihn ändern.'
  }));

  folien.push(mitBild({
    kicker: 'Schritt 3',
    titel: 'Sagen, was er zeigen soll',
    inhalt: bild('wunsch', [
      { m: 'eingabe', t: 'Wunsch', s: 'Thema, Dauer, Publikum und woraus – etwa „aus skript/kapitel-3.md, 15 Minuten“.' },
      { m: 'bauen', t: 'Vortrag bauen', s: 'Das Modell liest deine Unterlagen und schlägt eine Gliederung vor.' }
    ]),
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Die Zeile unter dem Feld sagt vorher, was mitgeht und was gelesen werden darf.'
  }));

  folien.push(mitBild({
    kicker: 'Schritt 4',
    titel: 'Die Gliederung prüfen',
    inhalt: bild('gliederung', [
      { m: 'titel', t: 'Je Folie eine Zeile', s: 'Titel, Kernaussage und die Quelle. Alles lässt sich ändern, verschieben oder streichen.' },
      { m: 'bauen', t: 'Folien bauen', s: 'Jetzt entsteht Folie für Folie – jede wird gleich ausprobiert.' }
    ]),
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Hier ist der billigste Moment, etwas zu ändern: vor dem Bauen.'
  }));

  folien.push(mitBild({
    kicker: 'Schritt 5',
    titel: 'Durchblättern und übernehmen',
    inhalt: bild('gebaut', [
      { m: 'liste', t: 'Jede Folie mit Befund', s: 'Grün heißt: läuft und passt auf die Bühne. Einzelne neu machen oder weglassen.' },
      { m: 'alle', t: 'Alle übernehmen', s: 'Erst jetzt wird geschrieben – der alte Stand bleibt im Verlauf.' }
    ]),
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Bis zu diesem Klick ist nichts auf der Platte.'
  }));

  folien.push(mitBild({
    kicker: 'Das Ergebnis',
    titel: 'Ein Vortrag, an dem man drehen kann',
    inhalt: bild('vortrag', [
      { m: 'folien', t: 'Die Folien', s: 'Ein Klick öffnet eine Folie, ↑ ↓ verschieben, ✕ löscht.' },
      { m: 'buehne', t: 'Die Bühne', s: 'Die Folie läuft wirklich: hier dreht das Publikum an der RTT, die Zeiten sind gerechnet.' }
    ]),
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Zahlen kommen aus dem Bauteil, nicht aus dem Modell.'
  }));

  folien.push(mitBild({
    kicker: 'Ändern',
    titel: 'Eine Folie ändern',
    inhalt: bild('aendern', [
      { m: 'eingabe', t: 'Wunsch zur Folie', s: 'Etwa „die Schritte als Karten“. Oder auf der Bühne ein Element wählen und es direkt ändern.' },
      { m: 'karte', t: 'Der Vorschlag', s: 'Ausprobiert, mit Bild und Unterschied Zeile für Zeile.' },
      { m: 'uebernehmen', t: 'Übernehmen', s: 'Oder Verwerfen. Jede Änderung lässt sich im Verlauf zurücknehmen.' }
    ]),
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Es gibt nur einen Schreibweg: Vorschlag, Probelauf, Unterschied, Klick.'
  }));

  folien.push(mitBild({
    kicker: 'Weitergeben',
    titel: 'Veröffentlichen',
    inhalt: bild('veroeffentlichen', [
      { m: 'datei', t: 'Datei', s: 'Das Menü oben links.' },
      { m: 'veroeffentlichen', t: 'Veröffentlichen', s: 'Macht aus dem Vortrag eine einzige <code>.html</code>-Datei.' }
    ]),
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Präsentieren geht im selben Menü (F5).'
  }));

  folien.push(mitBild({
    kicker: 'Weitergeben',
    titel: 'Eine Datei, die überall läuft',
    inhalt: bild('veroeffentlicht', [
      { m: 'meldung', t: 'Fertig', s: 'Die Datei liegt neben dem Vortrag. Doppelklick, offline, ohne Slidewright.' },
      { m: null, t: 'Weitergeben', s: 'Per Mail, Moodle, USB-Stick oder als Webseite – sie gehört dir.' }
    ]),
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Nichts aus der Werkstatt geht mit: kein Chat, keine Pfade, keine Unterlagen.'
  }));

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'Arbeitsblatt',
    inhalt: '<div class="zaesur"><p class="riesig">Und jetzt das <span class="hervor">Arbeitsblatt</span>.</p>' +
      '<p class="aufgabe">aus demselben Vortrag, mit Lösung</p></div>',
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Ein Blatt je Vortrag. Es entsteht aus den Folien und den Unterlagen.'
  });

  folien.push(mitBild({
    kicker: 'Arbeitsblatt · 1',
    titel: 'Das Blatt öffnen',
    inhalt: bild('blatt-leer', [
      { m: null, t: 'Arbeitsblatt', s: 'Im Menü <i>Datei → Arbeitsblatt</i> oder im Reiter über der Bühne.' },
      { m: 'erzeugen', t: 'Arbeitsblatt erzeugen', s: 'Schreibt einen Wunsch ins Feld unten – ändern kannst du ihn noch.' }
    ], true),
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Solange das Blatt offen ist, geht jeder Wunsch im Chat an das Blatt, nicht an die Folien.'
  }));

  folien.push(mitBild({
    kicker: 'Arbeitsblatt · 2',
    titel: 'Wunsch senden',
    inhalt: bild('blatt-wunsch', [
      { m: 'eingabe', t: 'Der Wunsch', s: 'Wie viele Aufgaben, wie lange, welche Arten – frei anpassen.' },
      { m: 'senden', t: 'Senden', s: 'Das Modell setzt das Blatt und sieht es sich selbst an, bevor es antwortet.' }
    ]),
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Gesendet wird nie von selbst: Die Zeile darunter zeigt erst, was mitgeht.'
  }));

  folien.push(mitBild({
    kicker: 'Arbeitsblatt · 3',
    titel: 'Vorschlag übernehmen',
    inhalt: bild('blatt-karte', [
      { m: 'karte', t: 'Der Vorschlag', s: 'Welche Aufgaben, was fehlt, ob es auf die Seiten passt.' },
      { m: 'uebernehmen', t: 'Übernehmen', s: 'Wie bei den Folien – und im Verlauf zurücknehmbar.' }
    ]),
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Jede Aufgabe nennt ihre Quelle; sie steht klein auf dem Lösungsblatt.'
  }));

  folien.push(mitBild({
    kicker: 'Arbeitsblatt · 4',
    titel: 'Blatt und Lösung',
    inhalt: bild('loesung', [
      { m: ['blatt:umschalter', 'loesung'], t: 'Blatt oder Lösung', s: 'Das Blatt bekommen die Schülerinnen und Schüler – ohne eine einzige Lösung.' },
      { m: 'seite', t: 'Die Lösung', s: 'Dasselbe Blatt mit der Musterlösung in Rot, gleich umgebrochen.' },
      { m: 'veroeffentlichen', t: 'Veröffentlichen', s: 'Schreibt beide Fassungen als HTML und als PDF.' }
    ], true),
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Die Schülerfassung entsteht durch Abziehen der Lösung, nicht durch Ausblenden.'
  }));

  folien.push(mitBild({
    kicker: 'Arbeitsblatt · 5',
    titel: 'Vier Dateien zum Drucken',
    inhalt: bild('blatt-veroeffentlicht', [
      { m: 'meldung', t: 'Fertig', s: 'Arbeitsblatt und Lösung, je als HTML und PDF, neben dem Vortrag.' },
      { m: null, t: 'Drucken oder hochladen', s: 'Das PDF für den Kopierer, die HTML-Datei für Moodle.' }
    ]),
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Ändert sich der Vortrag, einfach neu erzeugen oder per Chat anpassen.'
  }));

  folien.push({
    klasse: 'nacht mitte',
    kurz: 'Los',
    inhalt: '<div class="zaesur"><p class="riesig">Das war alles.</p>' +
      '<p class="aufgabe">Laden: <a class="anl-link" data-bedienbar href="https://github.com/DavidBecht/slidewright/releases/latest">' +
      'github.com/DavidBecht/slidewright/releases</a></p>' +
      '<p class="aufgabe">Mehr Einzelheiten: <a class="anl-link" data-bedienbar ' +
      'href="https://davidbecht.github.io/slidewright/de/doku.html">Referenz</a></p></div>',
    material: 'Bilder: werkzeug/anleitung_bilder.py (echte Werkstatt)',
    notizen: 'Die Referenz beschreibt das Format eines Vortrags, Arbeitsblätter im Einzelnen und alle Änderungen.'
  });

  window.FOLIEN = folien;
})();
