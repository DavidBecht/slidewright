# Changelog

English since the project went public (0.13.0). Older versions are only in
German: [CHANGELOG.md](CHANGELOG.md).

## Unreleased

### New

- **Three looks for new talks.** When you create a talk you choose how it
  looks: *Slidewright* (light, dark title slide), *Blackboard* (dark
  throughout) or *Script* (white with serif titles). ‹ and › page through the
  sample slides of all three. Colours, fonts, buttons, sliders and the drawings
  of the components follow the look. The talk gets a copy (`thema.css`), and
  the model sees the sample slides when building. Existing talks stay as they
  are.
- **Change the look in the chat.** “Make the look greener”, “rounder buttons”:
  in a talk with a look, the chat can now also change its colours, fonts, title
  slide, buttons and sliders, for all slides at once. The card shows the
  difference, the test run measures every slide, and weak contrast is named.
  You can undo it in the history.
- **Your own looks.** In *New talk*, *Create your own look* makes a copy of the
  selected look. It opens with seven sample slides in the project *Vorlagen* (in
  your user folder under `Slidewright\Vorlagen`), where you edit it like a
  talk. Afterwards you can choose it for every new talk.
- **Several steps in one answer.** The chat can now change slides, insert new
  ones (also at the very start) and delete slides in one answer, mixed, up to
  16 steps – for example “change this slide and add a title slide after it”.
  The card names every step, with a diff per slide.
- **Change existing rules in eigen.css.** The model no longer only appends new
  classes: a rule with the same selector replaces the old one. If other slides
  use the class too, the card names them and the test run measures them. The
  diff shows the whole eigen.css.
- **CSS when building a whole talk.** Every slide may bring its own rules for
  eigen.css; they are written with *Accept all*.

### Changed

- **No more flashing terminal windows at startup.** With the Antigravity CLI
  installed, its updater briefly opened a window every time the sign-in state
  was checked. Slidewright now turns it off for its own calls and only asks
  Antigravity when you use it or open *Connection to the model*.
- **“Delete?” on a slide stays,** even while the preview is reloading. Before, the
  question sometimes disappeared and you had to click a third time.
- **A new talk always starts with a title slide.** Slidewright now sets it
  itself from the title and subtitle – dark and centred, without a request to
  the model. Before, the first slide was often white and looked like any other.
  You can rename or remove it in the outline.
- New talks no longer load web fonts but use the fonts of the system – so they
  look the same while editing as when published. In the *Slidewright* look,
  green, red and orange are darker so that they are readable.
- Named slides and neighbouring slides go to the model in full, without a
  character limit.
- **New folder in the project tree.** At the top and on every folder there is
  a button that only creates an empty folder. The “+” for a new talk now has
  its own icon – before, it created a talk where you expected a folder.

## 0.19.0 — 12 December 2026

### Security

- **Please update.** Opening a talk someone sent you by double-clicking its
  `.slidewright` file could start a foreign program: if the same folder held a
  file such as `claude.bat`, Windows took it instead of the real Claude Code,
  before the question whether you trust the folder. Slidewright now never
  looks for programs in a talk's folder. Found in our own review; we know of no
  case where this was used.

### New

- **PDF, Word, PowerPoint, Excel and LibreOffice as material.** The model can
  now read and search `.pdf`, `.docx`, `.pptx` (with notes), `.xlsx`, `.odt`,
  `.odp` and `.ods` – as text, with page and slide numbers, listed like every
  other read. It does not see pictures and drawings in them. What cannot be
  read gets a reason: scanned PDFs, password-protected documents, the old
  formats `.doc`, `.xls`, `.ppt`.
- **Delete in the project tree.** The bin on every file and folder asks once,
  then moves it to the Windows recycle bin – never for good. An open talk and
  its files stay.

### Changed

- The project tree no longer shows file sizes.

### Fixed

- While building, good slides sometimes counted as broken ("window.FOLIEN
  fehlt") and the model rebuilt them: the service refused connections when
  several slides were checked at once.
- A published talk threw an error on every slide change in the SharePoint and
  OneDrive preview.

## 0.18.0 — 10 December 2026

### New

- **Fourth route to the model: the Antigravity CLI** (Gemini via your Google
  account, free plan with a weekly limit). Isolated with a throwaway home per
  round, permission rules, a hook that blocks every other tool before it
  runs, and a watch on the output stream; reviewed by the security check.
- **Publish button for slides** in the tab bar, like for worksheets.
- **Caveats visible:** the cards for Claude Code, Codex and the Antigravity
  CLI say that using a subscription or account this way is not settled.
- **New check `ueberRand`** (kern version 4): nothing may reach into the
  bottom margin of the stage (slide number, controls).

### Fixed

- The check measured component slides without their controls and counted
  the offset of later steps.

## 0.17.0 — 9 December 2026

### New

- **The tour.** On the website, a presentation shows what Slidewright can do
  and how to use it — itself a Slidewright talk. First real components to
  operate (grid world, latency, automaton, SQL, UML), then four tours through
  the workshop that you click through yourself: from folder to talk, point at
  a slide and change it, publish one file, a worksheet. In English and
  German; the pictures come from the real workshop via
  `werkzeug/anleitung_bilder.py`.
- **Your own slides as models.** Put good slides as `.js` files into
  `%APPDATA%\Slidewright\vorbilder\` and the model takes them as a model for
  the form — controls, layout, computation —, not for the content. In the
  measurement run Codex then had something to operate on 3 of 4 slides
  instead of one.
- **More of the interface in English.** The send line, building a talk,
  proposals, publishing and worksheets are translated (about 100 more
  texts).
- **English is the main language to the outside.** README, website and docs
  in English, German under `/de/` with a switch at the top; worksheets have
  their own page in the docs.

### Fixed

- After “Apply all” the send button still said “Build talk” although the
  talk was already there.
- An English worksheet with “Slide 2” as a source reported “source not
  read” — “Slide N” now counts like “Folie N”.

## 0.16.0 — 5 December 2026

### New

- **SQL as a component.** `BAUTEIL.sql` shows a small table and a SELECT
  query click by click: FROM, WHERE (true, false or *unknown* for each row),
  GROUP BY, result. The audience picks further queries with buttons, for
  example `= NULL` versus `IS NULL`. The component computes the result itself
  — with SQL's logic for NULL, checked against real SQLite.
- **Slides you can turn.** When a slide contains a quantity that can change —
  a formula, a parameter, a condition — the model now builds in something to
  operate: a slider, buttons or a component. When a whole talk is built, a
  slide without anything to operate is asked for once more. This applies to
  Claude and Codex; in the measurement run both then had something to operate
  on 5 of 6 slides (Codex had none before).
- **The interface in English.** *Settings* now has *Language of the
  interface*: same as Windows, German or English. Buttons, menu, sheets and
  the most common messages are translated; what is still missing appears in
  German.
- **Slides in the language of the talk.** English material gives an English
  talk; a German talk stays German even if you ask in English. The answer to
  you comes in the language of your question.

## 0.15.3 — 4 December 2026

### Fixed

- **Slides created in code are counted correctly.** A
  `folien.push(uebergang(…))` did not count as a slide — from there on every
  number pointed to the wrong slide, and a change through the chat landed next
  to it (or the model gave up after a long search). Now every such call
  counts; the slide is named after its call in the list, and the model can
  change it.
- If slides are created in a way that cannot be counted reliably (for example
  in a loop), the workbench says so above the slide list and does not change
  single slides, instead of hitting the wrong one.

## 0.15.2 — 4 December 2026

### Fixed

- **Slidewright keeps running after standby.** When the computer slept
  overnight, Slidewright quit on waking up, the window stayed open and empty,
  and ✕ said "The window could not be closed". Now waking up counts as a sign
  of life. If Slidewright does end by itself, its window goes too; and if
  nothing answers on ✕, it says "Slidewright is no longer running".

### Improved

- **Claude Desktop** now appears in the *Connection to the model* sheet as a
  card like the other routes — with status dot, state and the same buttons.

## 0.15.1 — 4 December 2026

### Improved

- **Slides build up.** A new content slide now explains step by step (click
  by click) or takes a suitable component. *(Replaced in 0.16.0 by "slides
  you can turn".)*
- **Codex thinks more thoroughly** (high reasoning effort). In the measurement
  run Codex then built 5 of 6 slides with steps instead of none; a slide takes
  about 50 instead of 30 seconds.
- **Claude Desktop** now shows in the middle of the top bar (reading / paused,
  click opens the list) and as its own section in the *Connection to the
  model* sheet instead of the settings.

## 0.15.0 — 3 December 2026

### New

- **Claude Desktop can read in Slidewright.** You share a project (with a
  second click) and save the extension; in Claude Desktop you drag
  `Slidewright.mcpb` into *Settings → Extensions*. Claude Desktop then sees
  the shared projects, their talks and material — read only, only while
  Slidewright is running, with the same block list as every route to the
  model. Every read appears right away as a message and in the list; *Pause*
  blocks everything further.
- *Caveat:* what Claude Desktop reads goes to your Claude account, with its
  settings, memory and connectors.

### Fixed

- Long sheets (settings) now scroll instead of ending below the window edge.

## 0.14.0 — 3 December 2026

### New

- **Codex as a route to the model** — with your ChatGPT subscription, next to
  the Anthropic API and Claude Code. Selectable in the top bar and in the
  *Connection to the model* sheet (use, sign in in the browser, sign out), at
  start with `--codex`. Codex is also found as the desktop app from the
  Microsoft Store.
- Codex gets the same limits as Claude Code: no shell, no file changes, no web
  search, no settings, extensions or sub-agents of its own, an empty working
  folder — it reads only through Slidewright's read tools, visible in the read
  list, and *try out* works as usual. If Codex tries anything else, the round
  is ended at once and the answer discarded.
- *Caveat:* whether OpenAI allows this use of the subscription is, as with the
  claude.ai subscription, not settled yet (README).

## 0.13.3 — 3 December 2026

### Fixed

- After 0.13.2 a transparent area with a border sat above the top bar instead
  of the light stripe: Windows 11 draws border and shadow around the whole
  window, including Edge's cut-off bar. The window no longer has a title or
  resize frame style; there is nothing above the top bar, and clicks go to the
  window behind.
- Maximising left a stripe free at the top (the page started 23 px below the
  screen edge). The workbench now maximises itself: the page fills exactly the
  work area, the taskbar stays free. Dragging the top bar restores the old
  size.

## 0.13.2 — 3 December 2026

### Fixed

- Under Windows 11 a light stripe with round corners appeared above the
  workbench's top bar: the backdrop (Mica) Windows puts behind Edge's title
  bar. It lay outside the window region and was still visible. The workbench
  now switches it off for its window. `pruefe_fenster.py` compares the pixels
  above the page with the background (without the fix: 55 of 72 different,
  with it: none).
- Since 0.12.0 `pruefe_fenster.py` checked "close when the page asks" without
  its own `Popen` object and so could never reach ending Edge. The workbench
  itself was not affected.

## 0.13.1 — 3 December 2026

### Docs with pictures

- *Getting started* shows the workbench in pictures: start page, workbench,
  an answer in the chat with diff, components, the *File* menu, settings.
  Recorded with `werkzeug/doku_bilder.py` from the real workbench, on an
  example project under a neutral path, with a simulated model (no network, no
  cost) — to be redone after every change to the interface.
- *Building a talk* is rewritten for outsiders: how a talk is structured,
  workbench or by hand, checking and PDF with today's tools.
- The gallery (*Components* on the website) has four more slides: `netz`,
  `backprop`, `gitterwelt` and `qlernen`, each with its tested example.

### Fixed

- A click on a talk's `index.html` or on `<talk>.slidewright` in the project
  tree now opens the talk as a tab. Before, the file viewer tried to show it
  and reported "not from Slidewright" or "Slidewright doesn't display this".
  If the file belongs to the open talk, the click leads to the slides.
- Markdown: bold around code (`` **`copy code`** ``) showed as `**` in the text
  — in the workbench's file viewer and on the website. Double backticks lose
  their inner spaces, as in CommonMark.
- On the website, pictures and links in the docs really show something: links
  between the documents stay on the site, other files lead to GitHub. In the
  workbench's file viewer everything stays as it was (no network, pictures
  only as text).

## 0.13.0 — 2 December 2026

### Public

Slidewright is now at
[github.com/DavidBecht/slidewright](https://github.com/DavidBecht/slidewright),
with a website (docs, all components to try in the browser, an example talk),
automatic checks on Windows, releases from a workflow, `SECURITY.md`,
`CONTRIBUTING.md` and issue templates. The README states the caveat: who
holds the copyright and whether the claude.ai subscription route is allowed is
still open.

### New versions from the workbench

- At start, the workbench asks GitHub once for the latest release (can be
  switched off in the settings; no identifier, no counter). If there is a
  newer one, the top bar says *Slidewright X is here · Update*.
- One click downloads the zip and checks it: **Ed25519 signature** (the
  private key is kept offline by the maintainer, never in CI), checksum,
  structure. Then Slidewright closes, a helper swaps the program folder — if
  anything fails, the old version stays complete — and starts the new one. The
  old folder is cleaned up afterwards.
- Only for the portable Windows version in a writable folder; otherwise the
  button leads to the release page.
- Edge no longer starts with the program folder as its working folder (it
  kept it locked).

### Fixed

- The service serves `.js`, `.mjs`, `.css`, `.html` and images with fixed
  types instead of asking the Windows registry. If something else was
  registered there for `.mjs` or `.js` (seen on GitHub's machines), the PDF
  viewer didn't load and a trial run reported "no slides".
- Claude Code signed out: if it ended immediately, the workbench sometimes
  said "no answer" instead of "please sign in" — stderr hadn't been read
  completely.
