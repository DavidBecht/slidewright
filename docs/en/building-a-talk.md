# Building a talk

How a Slidewright talk is put together — for everyone who writes slides by
hand, wants to understand what the workbench produces, or hands on a talk
without the workbench. **If you just want to get going, read
[Getting started](getting-started.md) first.**

The workbench sends the German original of this guide
([vortrag-bauen.md](../vortrag-bauen.md), sections *Eine Folie* to *Fallen*)
to the model with every request — so what is written here applies to hand
and model alike.

A note on names: the format grew in a German classroom, so its file names,
fields and helpers are German (`folien.js` = slides, `titel` = title,
`notizen` = speaker notes, `kern/` = core). They are part of the format and
stay as they are.

## What it is

A talk is a **web page**: no PowerPoint, no Node, no build step. It consists
of four small files and the shared `kern/`:

```
my-talk/
  index.html     the frame: loads kern/ and the three files below
  folien.js      the slides - this is the actual work
  bilder.js      drawings for the topic (may be empty)
  eigen.css      classes only this talk needs (may be empty)
  README.md      where the numbers come from
  my-talk.slidewright   double-click opens it in Slidewright

kern/            belongs to Slidewright, never adapted per talk
  stil.css       stage 1280 × 720, design, recurring patterns
  vortrag.js     navigation, steps, overview, speaker notes, clock, print
  helfer.js      window.H - colours, timing, chart, bit row, map …
  bauteile.js    window.BAUTEIL - tested components to turn
```

**What you hand on** is not this folder but the file *File → Publish* writes
next to it: `<talk>.html`, a single file with `kern/` and everything inside.
It runs with a double-click and offline. The working folder is opened with
Slidewright; without it, `index.html` only shows a note.

## The one hard rule

**Nothing in `kern/` is changed to make a single talk work.** Whatever a talk
needs goes into its own files. When the same pattern shows up in an
`eigen.css` for the third time, it may move up into `kern/stil.css` — then
deliberately and for everyone.

Reason: every talk depends on `kern/`. A tweak "just quickly for this one
slide" breaks another talk later.

## Creating a new talk

**In the workbench:** *File → New talk* (or "+" on a folder in the project
tree). This creates `vortraege/<name>` with a title slide; the chat builds the
rest, or you write `folien.js` yourself.

**By hand**, in the cloned repository: copy `vorlage/` next to `kern/`, for
example to `my-talk/`. The template loads `../kern/…`, which is then right.

1. Adjust **`index.html`**: `<title>`, `<meta name="description">`. Nothing
   else — in particular the small loader at the end of the file stays; it
   passes `location.search` on to every script. Without it the workbench
   shows the old `folien.js` from the cache after saving.
2. Rewrite **`folien.js`**. This is the actual work.
3. **`bilder.js`** for drawings on the topic, **`eigen.css`** for classes only
   this talk needs. Both may stay empty.
4. **`README.md`** next to it: structure, where the numbers come from, what
   was added compared to the source.
5. **Click through.** See *Checking* below — this is not an optional step.

## A slide

```js
folien.push({
  akt: 'Part 2 · CISC and RISC',     // label bottom left, groups the overview
  karte: karte('cisc'),              // small map top right (function or HTML), optional
  kicker: 'The basic question',      // small line above the title
  titel: 'How much should one instruction do?',
  lead: 'One sentence below it.',
  inhalt: '<div class="buehnenbild">…</div>',   // text OR function
  fuss: 'Source, small and grey',
  notizen: 'What you say. **Markdown.**',       // speaker notes, key N
  material: 'where it comes from',              // shown below the speaker notes
  kurz: 'Title slide',               // name in the overview if there is no titel
  klasse: 'nacht mitte',             // nacht = dark, mitte = centred
  schritte: 3,                       // only needed if more clicks than data-ab reveals
  start: function (el) { … },        // when the slide opens; returns a stop function
  schritt: function (el, n) { … }    // on every click
});
```

Nothing is mandatory. `data-ab="n"` on an element means: appears from click
*n* on. **The engine counts the steps itself** from the highest `data-ab`;
`schritte` only raises the count when a slide needs clicks `data-ab` doesn't
reveal.

### Something to turn

When a slide contains a quantity that can change — a formula, a parameter,
a condition — give the audience something to operate: a component, or a
slider of your own whose `input` event recomputes the result in `start(el)`.
Elements you make clickable that are not `input` or `button` get
`data-bedienbar`, so a click on them doesn't advance the slide.

### Speaker notes are Markdown

`notizen` is rendered by `H.markdown()`. It does little, on purpose:
paragraphs separated by blank lines, `#` to `###`, `-` and `1.` for lists,
`>` for quotes, `**bold**`, `*italic*`, `` `code` `` and `[text](address)`.
HTML in between is kept, so `<kbd>N</kbd>` is still written like that.

Inside `` `code` `` you may write `<p class="riesig">` instead of `&lt;p&gt;` —
escaping happens there and nowhere else.

Several paragraphs in the source:

```js
notizen: '**How this is built:** `klasse: "nacht"` makes the slide dark.\n\n' +
  'Second paragraph. The workbench shows this as one text field and writes ' +
  'it back the same way.',
```

**Old notes stay.** If the text starts with an HTML block element (`<p>`,
`<ul>`, `<div>` …), it passes through unchanged. A talk whose speaker notes
are written in HTML doesn't need to be touched.

`window.VORTRAG_DAUER = 50;` at the top of the file sets the clock (minutes).

## What `kern/stil.css` already offers

Look here first before writing something new into `eigen.css`.

**Layout** `.buehnenbild` (fills the space below the header, centred) ·
`.buehnenbild.mittig` (column instead of row) · `.spalten.zwei/.drei/.vier/.fuenf`

**Text** `.riesig` `.gross` `.lead` `.kicker` `.fuss` `.fest` (monospace) ·
`.hervor` `.gut` `.schlecht` `.warn` · `<mark>`

**Building blocks** `.karte` (+ `.betont`, `.gut-rand`, `.schlecht-rand`,
inside `.nummer`, `h3`, `p`, `p.bsp`) · `.vokabel` in `.vokabelliste` ·
`.merkzeile` in `.merkliste` · `.erklaerzeile` · `.vzeile` in
`.vergleichstabelle` (+ `.vkopf`, `.hebt`) · `.station` in `.kette` ·
`.zahlkarte` with `.zahlgross` · `.zaesur` with `.aufgabe` · `.dreierliste` ·
`.videokarte` · `.regel` in `.regler` · `pre.code` (+ `.mini`, `.klein`,
`.gross-code`; inside `.kom .schl .zahl .txt .reg`) · `.formel` · `.zeitknopf`

**Drawings** `.kurve` draws itself once it gets `.gezeichnet`
(`H.zeichne(el)`) · `.ruhig` on a `[data-ab]` fades in without moving

## What `window.H` offers (`kern/helfer.js`)

| Call | for |
| --- | --- |
| `H.F` | the colours as hex — SVG can't read CSS variables |
| `H.weich(farbe)` | the pale tone of a signal colour |
| `H.folge([{bei, tu}])` · `H.takt(ms, tu)` · `H.stoppAlle([…])` | timing; all return a stop function |
| `H.zaehle(el, a, b, dauer)` | count a number up |
| `H.neu(el)` · `H.einmal(el, name, tu)` | do something exactly once per build-up |
| `H.kasten({x, y, b, h, text, unter, rand, …})` | labelled rectangle |
| `H.pfeil(x1, y1, x2, y2, farbe, 'p')` | arrow with a head |
| `H.diagramm({xMax, yMax, reihen, yTicks, …})` | line chart |
| `H.zeichne(el, id)` · `H.loescheKurven(el)` | let curves run |
| `H.punktraster(n, spalten, farbe)` | n dots — compare two numbers |
| `H.plaetze(n, {…})` · `H.faerbe(el, wahl, farbe)` | a row of equal fields, each can be coloured |
| `H.bitreihe(werte, {felder, nummern})` | row of boxes with field brackets |
| `H.landkarte(teile, aktiv)` | the small map top right |
| `H.videokarte({id, titel, quelle})` | YouTube, opens a new tab |

## Components (`kern/bauteile.js`)

Tested pieces of explanation the audience can turn — for example
`BAUTEIL.automat` (a finite automaton; the audience types its own input),
`BAUTEIL.zeitstrahl` (events on a timeline; clicking two shows the distance),
`BAUTEIL.latenz` (where waiting time goes: messages between parties, a slider
for the round-trip time, phases to switch off) and `BAUTEIL.sql` (a SELECT
query on a small table, clause by clause, with SQL's three-valued logic for
NULL). Also `klassen` (UML from PlantUML), `bitfeld`, `pipeline`,
`speicherkarte`, `gitterwelt`, `qlernen`, `netz` and `backprop`. With
`latenz`, the sequence and durations are on the slide; the component knows no
protocol: a duration that depends on the round-trip time is `faktor`; a fixed
`dauer` needs `quelle`, otherwise the slide shows a finding. A slider value
without a source appears as "assumed" on the slide. A slide uses a component
with `inhalt: function () { return BAUTEIL.automat({…}); }` and wires it with
`start: BAUTEIL.start` and `schritt: BAUTEIL.schritt`; the component counts
its steps itself. What each can do is in its definition, examples are in
`galerie/`. The component computes the numbers (verdicts, distances, query
results); with `belege` it checks figures from your material.

In the workbench, the button next to "+" in the slide tree creates a slide
with a component's example — without the model, ready to adapt.

## Conventions

- **The slides speak the language of the talk.** The code of the format is
  German (see above); your slide text is whatever your audience speaks.
- **Not a single image file.** Everything is SVG in code. It stays sharp on
  the projector, and a talk as one file, `kern/` included, is around 165 KB.
- **Speaker notes are part of the work**, not an extra. They hold what is
  said, including the places where the source is imprecise. Keywords on the
  slide, sentences in the notes.
- **Break slides** every 15 to 20 minutes: dark, centred, "Your turn". Which
  exercise is meant goes into the speaker notes — then the talk works without
  the exercise material too.
- **Be sparing with steps.** Two table rows may share a click. Ten clicks for
  one table are boring.
- **Check numbers, don't compute them.** Where a talk shows numbers, machine
  words or measurements, they are produced with the real tool (compiler,
  disassembler, measurement script) and the check is recorded in the README.

## Traps that have already snapped

- **`schritt(el, n)` must produce the right state from any state** — reset
  everything first, then build the state for *n*. Otherwise paging back is
  wrong, and so is the PDF.
- **`start()` must clean up.** What it returns is called when leaving.
  Without a stop function, a `setInterval` keeps running for the whole talk.
- **Controls need `class="kein-klick"`** on their container. A click anywhere
  on the stage advances; a drag on a slider released outside produces exactly
  such a click.
- **Several slides may carry the same SVG ids** (`zelle-0`, `reg-24`). That
  is tolerated, but **every query must be `el.querySelector(...)`**, never
  `document.querySelector(...)`.
- **Special characters** (umlauts, accents): real characters in `folien.js`
  (the file is UTF-8), in SVG text too. Don't write "ae" — you see that on the
  projector.
- **`.ruhig`** on drawing parts with `data-ab`, otherwise boxes slide in while
  fading in and the picture wobbles.
- **The stage is 1280 × 720 and doesn't grow.** The header (kicker + title +
  lead) costs about 150 px, padding top and bottom 114 px. Around 450 px
  remain for the picture. Whatever doesn't fit is cut off at the bottom — you
  only see that in the browser, not in the code.

## Checking

Clicking through is mandatory, at least for the complex slides. In the
workbench every proposal runs in a **trial run** first (Chrome without
network): the card says whether the slide runs and fits on the stage. By
hand:

```bash
python werkzeug/vorschau.py my-talk --pruefen   # measures every slide
python werkzeug/vorschau.py my-talk 4           # slide 4 as PNG
python werkzeug/js_pruefen.py                   # syntax of all .js
```

`--pruefen` finds what is invisible in the code: slides running off the
bottom of the stage or over the title, empty slides, missing speaker notes.
A missing `}` leaves the page blank without anything in the console — hence
`js_pruefen.py`.

In the browser, `window.VORTRAG.zeige(index, 'ende')` jumps to a slide in its
final state (`index` is zero-based, the display one-based).

## As PDF

```bash
python werkzeug/pdf_erzeugen.py my-talk
```

Starts Chrome or Edge without a window, one slide per page, 1280 × 720. In
the browser, `Ctrl+P` does the same.

To make it complete, `vortrag.js` builds up **every** slide once beforehand —
in the browser on `beforeprint`, from the command line via `?druck` in the
address. `start()` is called and its stop function right afterwards, and
`schritt(el, n)` once with the last step.

**That makes a trap:** whatever only a timer from `start()` produces is
missing in the PDF — the stop function clears the timer. If you need a
delayed animation, also produce the final state in `schritt(el, n)`. Slide 4
of the template does exactly that.
