/* Gehaeuse "vscode": Die Oberflaeche redet ueber Nachrichten mit der
   Erweiterung. Lesen und Schreiben macht die Erweiterung in Node - der
   Webview fasst die Platte nie an.

   Geschrieben wird ueber WorkspaceEdit, nicht ueber fs.writeFile: Dann
   greift Strg+Z von VS Code, und die Aenderung sieht im git-Vergleich aus
   wie jede andere. */

(function () {
  'use strict';

  var vscode = acquireVsCodeApi();
  var start = window.SW_START || {};
  var naechsteId = 1;
  var wartend = {};          // id -> {gut, schlecht}
  var beiAenderungRuf = null;

  function frage(sw, zusatz) {
    return new Promise(function (gut, schlecht) {
      var id = naechsteId++;
      wartend[id] = { gut: gut, schlecht: schlecht };
      var n = { sw: sw, id: id };
      for (var k in zusatz) n[k] = zusatz[k];
      vscode.postMessage(n);
      setTimeout(function () {
        if (wartend[id]) {
          delete wartend[id];
          schlecht(new Error('Keine Antwort von VS Code.'));
        }
      }, 15000);
    });
  }

  window.addEventListener('message', function (e) {
    var d = e.data;
    if (!d || !d.sw) return;

    if (d.sw === 'datei-geaendert') {
      if (beiAenderungRuf) beiAenderungRuf();
      return;
    }
    var w = d.id && wartend[d.id];
    if (!w) return;
    delete wartend[d.id];
    if (d.sw === 'fehler') w.schlecht(new Error(d.grund));
    else if (d.sw === 'gelesen') w.gut(d.text);
    else if (d.sw === 'geschrieben') {
      d.gut ? w.gut() : w.schlecht(new Error('VS Code hat die Änderung abgelehnt.'));
    }
  });

  window.HOST = {
    name: 'vscode',
    vortragName: function () { return start.vortrag || ''; },
    vorschauUrl: function () { return start.vorschauUrl; },
    lesen: function () { return frage('lesen'); },
    schreiben: function (text) { return frage('schreiben', { text: text }); },
    dunkel: function () { return document.body.classList.contains('dunkel'); },
    beiAenderung: function (ruf) { beiAenderungRuf = ruf; },
    /** Springt im Editor an eine Stelle der folien.js. */
    imCodeOeffnen: function (stelle) { vscode.postMessage({ sw: 'oeffnen', stelle: stelle }); }
  };
})();
