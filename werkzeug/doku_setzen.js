/* doku_setzen.js -- Ein Markdown-Dokument der Doku als HTML, fuer die Projektseite.

     node werkzeug/doku_setzen.js <markdown.js> <datei.md> <pfad im Repository> <seiten.json> [bild-praefix]

   seiten.json: {"docs/erste-schritte.md": "erste-schritte.html", ...} - Links
   auf diese Dateien zeigen auf ihre Seite, andere Dateien des Repositorys
   auf GitHub, Links ins Netz nur mit https. Bilder nur aus docs/bilder/.
   Dieselben Regeln wie frueher seite/doku.js im Browser; gesetzt wird mit
   werkstatt/ui/markdown.js (maskiert alles, bevor es auszeichnet). Vorher
   stand die Doku erst nach dem Laden per JavaScript da - fuer eine
   Suchmaschine war die Seite leer (Nutzer, 4. Dezember 2026: „sodass das
   Projekt in Google gefunden wird“). */
'use strict';
const fs = require('fs');
const vm = require('vm');

const [, , mdJs, datei, pfad, seitenJson, bildVor] = process.argv;
const REPO = 'https://github.com/DavidBecht/slidewright/blob/main/';
const umgebung = { window: {} };
vm.createContext(umgebung);
vm.runInContext(fs.readFileSync(mdJs, 'utf8'), umgebung);
const MD = umgebung.window.MD;
const M = MD.maske;
const seiten = JSON.parse(fs.readFileSync(seitenJson, 'utf8'));

const optionen = {
  bild: function (rel, alt) {
    if (!rel || !/^docs\/bilder\/[\w.-]+\.(png|jpe?g|webp)$/i.test(rel)) return null;
    // Seiten unter de/ brauchen ../ vor docs/bilder/
    return '<img class="bild" src="' + M((bildVor || '') + rel) + '" alt="' + M(alt) + '" loading="lazy">';
  },
  link: function (rel, ziel, innen) {
    if (/^https:\/\//i.test(ziel)) return '<a href="' + M(ziel) + '" rel="noopener">' + innen + '</a>';
    if (!rel) return null;
    if (Object.prototype.hasOwnProperty.call(seiten, rel)) return '<a href="' + M(seiten[rel]) + '">' + innen + '</a>';
    return '<a href="' + M(REPO + rel.split('/').map(encodeURIComponent).join('/')) + '" rel="noopener">' +
      innen + '</a>';
  }
};

const ordner = pfad.indexOf('/') < 0 ? '' : pfad.slice(0, pfad.lastIndexOf('/'));
process.stdout.write(MD.setzen(fs.readFileSync(datei, 'utf8'), ordner, optionen));
