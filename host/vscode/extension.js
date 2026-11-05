/* Slidewright Werkstatt - Gehaeuse "vscode".
 *
 * Reines CommonJS ohne Abhaengigkeiten: VS Code bringt Node selbst mit, es
 * gibt also nichts zu installieren und nichts zu buendeln. Das passt zum
 * Projekt - kein Build fuer die Praesentation, und auch keiner fuer das
 * Werkzeug, solange es ohne geht.
 *
 * Die Oberflaeche selbst liegt in ui/ und weiss nichts von VS Code. Hier
 * steht nur, was VS Code betrifft: Webview aufbauen, Dateien lesen und
 * schreiben, Aenderungen melden.
 */

const vscode = require('vscode');
const path = require('path');

/* ------------------------------------------------------------- Hilfsmittel */

/** Die Wurzel von Slidewright zu einer folien.js: der Ordner ueber dem Vortrag. */
function wurzelUndVortrag(folienJs) {
  const vortragsOrdner = path.dirname(folienJs.fsPath);
  return {
    wurzel: vscode.Uri.file(path.dirname(vortragsOrdner)),
    vortrag: path.basename(vortragsOrdner)
  };
}

/** Die folien.js, um die es geht: aktive Datei, sonst die einzige im Ordner. */
async function folienDateiFinden() {
  const aktiv = vscode.window.activeTextEditor;
  if (aktiv && path.basename(aktiv.document.uri.fsPath) === 'folien.js') {
    return aktiv.document.uri;
  }
  const treffer = await vscode.workspace.findFiles('**/folien.js', '**/node_modules/**', 50);
  if (treffer.length === 0) {
    vscode.window.showErrorMessage('Keine folien.js im Arbeitsbereich gefunden.');
    return null;
  }
  if (treffer.length === 1) return treffer[0];

  const wahl = await vscode.window.showQuickPick(
    treffer.map(function (u) {
      return { label: path.basename(path.dirname(u.fsPath)), beschreibung: u.fsPath, uri: u };
    }),
    { placeHolder: 'Welcher Vortrag?' }
  );
  return wahl ? wahl.uri : null;
}

function nonce() {
  let s = '';
  const zeichen = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
  for (let i = 0; i < 32; i++) s += zeichen.charAt(Math.floor(Math.random() * zeichen.length));
  return s;
}

/* ------------------------------------------------------------- Werkstatt */

const offeneFenster = new Map();   // Vortragspfad -> Panel

async function werkstattOeffnen(kontext) {
  const folienJs = await folienDateiFinden();
  if (!folienJs) return;

  const schon = offeneFenster.get(folienJs.fsPath);
  if (schon) { schon.reveal(); return; }

  const { wurzel, vortrag } = wurzelUndVortrag(folienJs);
  const uiOrdner = vscode.Uri.joinPath(kontext.extensionUri, 'ui');
  const kernOrdner = vscode.Uri.joinPath(kontext.extensionUri, 'kern');

  const panel = vscode.window.createWebviewPanel(
    'slidewrightWerkstatt',
    'Werkstatt: ' + vortrag,
    vscode.ViewColumn.Beside,
    {
      enableScripts: true,
      retainContextWhenHidden: true,
      // Lesen darf die Oberflaeche nur hier - und im Vortragsordner, den
      // sie als Vorschau einbettet. Sonst nichts.
      localResourceRoots: [uiOrdner, kernOrdner, wurzel]
    }
  );
  offeneFenster.set(folienJs.fsPath, panel);
  panel.onDidDispose(function () { offeneFenster.delete(folienJs.fsPath); });

  const w = panel.webview;
  const n = nonce();
  const url = function (ordner, datei) { return w.asWebviewUri(vscode.Uri.joinPath(ordner, datei)); };
  const vorschauUrl = w.asWebviewUri(vscode.Uri.joinPath(wurzel, vortrag, 'index.html'));

  w.html = `<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';
  img-src ${w.cspSource} data:; style-src ${w.cspSource} 'unsafe-inline';
  font-src ${w.cspSource} https://fonts.gstatic.com;
  script-src 'nonce-${n}' ${w.cspSource};
  frame-src ${w.cspSource};">
<link rel="stylesheet" href="${url(uiOrdner, 'werkstatt.css')}">
<title>Werkstatt</title>
</head>
<body class="${vscode.window.activeColorTheme.kind === vscode.ColorThemeKind.Dark ||
               vscode.window.activeColorTheme.kind === vscode.ColorThemeKind.HighContrast
               ? 'dunkel' : ''}">
${rumpf()}
<script nonce="${n}">window.SW_START = ${JSON.stringify({
    vortrag: vortrag,
    vorschauUrl: vorschauUrl.toString()
  })};</script>
<script nonce="${n}" src="${url(kernOrdner, 'folien_quelle.js')}"></script>
<script nonce="${n}" src="${url(uiOrdner, 'host.js')}"></script>
<script nonce="${n}" src="${url(uiOrdner, 'werkstatt.js')}"></script>
</body>
</html>`;

  /* --------------------------------------------------- Nachrichten */

  w.onDidReceiveMessage(async function (m) {
    try {
      if (m.sw === 'lesen') {
        const daten = await vscode.workspace.fs.readFile(folienJs);
        w.postMessage({ sw: 'gelesen', id: m.id, text: Buffer.from(daten).toString('utf8') });

      } else if (m.sw === 'schreiben') {
        // Ueber WorkspaceEdit statt fs.writeFile: dann greift Strg+Z von
        // VS Code, und die Aenderung erscheint im git-Vergleich wie jede
        // andere. Das ist der halbe Wert des Gehaeuses.
        const dokument = await vscode.workspace.openTextDocument(folienJs);
        const ganz = new vscode.Range(
          dokument.positionAt(0),
          dokument.positionAt(dokument.getText().length)
        );
        const bearbeitung = new vscode.WorkspaceEdit();
        bearbeitung.replace(folienJs, ganz, m.text);
        const gut = await vscode.workspace.applyEdit(bearbeitung);
        if (gut) await dokument.save();
        w.postMessage({ sw: 'geschrieben', id: m.id, gut: gut });

      } else if (m.sw === 'oeffnen') {
        const dokument = await vscode.workspace.openTextDocument(folienJs);
        const editor = await vscode.window.showTextDocument(dokument, vscode.ViewColumn.One);
        if (typeof m.stelle === 'number') {
          const pos = dokument.positionAt(m.stelle);
          editor.selection = new vscode.Selection(pos, pos);
          editor.revealRange(new vscode.Range(pos, pos), vscode.TextEditorRevealType.InCenter);
        }
      }
    } catch (e) {
      w.postMessage({ sw: 'fehler', id: m.id, grund: String(e && e.message || e) });
    }
  });

  // Wird die Datei ausserhalb geaendert, holt sich die Oberflaeche alles neu
  const wache = vscode.workspace.createFileSystemWatcher(
    new vscode.RelativePattern(vscode.Uri.file(path.dirname(folienJs.fsPath)), 'folien.js')
  );
  wache.onDidChange(function () { w.postMessage({ sw: 'datei-geaendert' }); });
  panel.onDidDispose(function () { wache.dispose(); });
  kontext.subscriptions.push(wache);
}

/** Das Geruest der Oberflaeche. Gleich wie werkstatt/ui/index.html. */
function rumpf() {
  return `
<div id="leiste">
  <span class="marke">Slidewright</span>
  <span id="vortragname">—</span>
  <span class="luecke"></span>
  <button id="b-wahl" title="Element auf der Folie anklicken">Element wählen</button>
  <button id="b-neu" title="Vorschau neu laden">Neu laden</button>
  <span id="stand">bereit</span>
</div>
<div id="raum">
  <aside id="liste">
    <h2>Folien</h2>
    <ol id="folienliste"></ol>
    <p class="hinweis" id="listehinweis"></p>
  </aside>
  <main id="buehne">
    <div id="rahmen"><iframe id="vorschau" title="Vorschau"></iframe></div>
    <div id="schrittleiste">
      <button id="b-zurueck" title="Schritt zurück">‹</button>
      <span id="schrittanzeige">—</span>
      <button id="b-weiter" title="Schritt weiter">›</button>
    </div>
  </main>
  <aside id="felder">
    <h2>Folie <span id="feldernr">—</span></h2>
    <div id="feldliste"></div>
    <p class="hinweis" id="felderhinweis"></p>
  </aside>
</div>
<div id="meldung"></div>`;
}

/* ------------------------------------------------------------- Werkzeuge */

function werkzeugLaufen(unterbefehl, titel) {
  return async function () {
    const folienJs = await folienDateiFinden();
    if (!folienJs) return;
    const { wurzel, vortrag } = wurzelUndVortrag(folienJs);
    const python = vscode.workspace.getConfiguration('slidewright').get('python') || 'python';

    const terminal = vscode.window.createTerminal({ name: titel, cwd: wurzel.fsPath });
    terminal.show(true);
    terminal.sendText(`${python} werkzeug/${unterbefehl.replace('%v', vortrag)}`);
  };
}

/* ------------------------------------------------------------------ Start */

function activate(kontext) {
  kontext.subscriptions.push(
    vscode.commands.registerCommand('slidewright.werkstatt', function () {
      return werkstattOeffnen(kontext);
    }),
    vscode.commands.registerCommand('slidewright.pruefen',
      werkzeugLaufen('vorschau.py %v --pruefen', 'Slidewright prüfen')),
    vscode.commands.registerCommand('slidewright.pdf',
      werkzeugLaufen('pdf_erzeugen.py %v', 'Slidewright PDF'))
  );
}

function deactivate() {}

module.exports = { activate, deactivate };
