# Worksheets

For every talk, Slidewright makes a **worksheet** for the practice that
follows: set on A4, in two versions — the sheet for the class and the answer
sheet with the source of every task. Both go out as HTML and as PDF.

## Creating a sheet

1. In the open talk, choose **Worksheet** at the top (or *File → Worksheet
   …*). The sheet view opens above the stage, with the switch **Sheet |
   Answers**.
2. If there is none yet: *Create a worksheet from this talk …* — or say in the
   chat below what it should contain, for example "3 tasks, 30 minutes, with a
   gap text and a matching task". While this view is open, the chat asks about
   the sheet, not the slide.
3. The model reads the talk, its README and — as always — the material in
   the project; every read shows up in the chat. It tries out every draft and
   sees the typeset pages as an image before it answers.
4. The answer is a card: new and changed tasks, the typesetting result,
   sources, the difference in `blatt.js`. **Apply** writes; a snapshot is
   taken first.

After that you change it in the chat like a slide: "shorter task 2", "a table
instead of the multiple choice", "more room to write".

## What a sheet can contain

At the top a header (kicker, title, subtitle), **learning goals** ("I can …")
and, if wanted, boxes (*important*, *remember*, *tip*). Then the tasks. Each
has a title, a social form (individual, pairs, group), minutes, instructions —
also a longer case description — and **parts** that stand one below the other
(a, b, c …). Each part has a type:

| Type | what it is |
| --- | --- |
| `tabelle` | table with gaps in the cells |
| `reihenfolge` | steps in mixed order, to be numbered |
| `luecken` | gap text, with or without a word box |
| `code` | source code with syntax colours, with gaps or to read |
| `auswahl` | tick one or more correct answers |
| `frage` | open question with writing lines and a model answer |
| `zuordnen` | terms on the left, explanations on the right (A, B, C …), distractors allowed |
| `kasten` | a *remember*/*tip*/*important* box inside the task |
| `abbildung` | a component as a picture on paper (see below) |

At the end, if wanted, **Take away** (sentences) and a **self-assessment**
built from the learning goals.

### Components on paper

A figure is a component as a still picture, without controls: a UML class
diagram (`klassen`), a state machine, a bit field, a memory map, a pipeline,
a timeline, a grid world, a neural network, a sequence with waiting times.
`zeigen` says how far it is built up; if the task asks for the final state,
the sheet shows an earlier step and the answer sheet shows everything
(`"loesung": { "zeigen": "ende" }`). Whatever a component computes is
checked — on the sheet too. The workbench rejects diagrams drawn with
characters (`+---+`, `|…|`).

## The rules behind it

- **New cases, not the talk's examples.** The sheet practises with other
  numbers, classes, queries — otherwise the class just copies. A new case is
  allowed if its solution follows from the named source. *Try out* reports
  "like in the talk" when an example looks the same.
- **Every task names its source** ("Folie 3" = slide 3, "skript/k3.md
  (Zeilen 10-40)" = lines 10-40). On the answer sheet it appears in small
  print below the task; in the workbench as a link that opens the file at
  that place.
- **A solution lives in two places only:** the field `loesung` and a gap
  `[[…]]`. The student version is made by removing both — not by hiding them.
  A gap keeps its length, so both versions break lines the same way.
- **The typesetter makes the pages**; it breaks between two parts, never in
  the middle of one (with a continuation line). A task has to fit on one page.

## Checking

When trying out and before applying, the workbench typesets the sheet and
reports findings: a page that is only half full, a model answer longer than
its gap or lines, type below 7 pt, a task larger than a page. Applying only
works once the sheet fits.

## Handing it on

*Publish* in the sheet view puts next to `index.html`:

```
<talk>-arbeitsblatt.html   <talk>-arbeitsblatt.pdf   for the class
<talk>-loesung.html        <talk>-loesung.pdf        for you
```

The student version is written fresh from the checked sheet, and a
counter-check searches it for every solution — if one is found, nothing is
published. The PDFs are the print image of exactly these HTML files.

*Known limit:* a figure with `zeigen` only hides the later steps. Someone who
operates the student file in the browser's developer tools can see the
component's final state. When in doubt, hand on the PDF.

## The format

The sheet is stored as `blatt.js` next to `folien.js` — pure data, no code.
The field names are German, like the rest of the format:

```js
/* slidewright:blatt 1 */
BLATT.setze({
  "fassung": 2,
  "kopf": { "titel": "Queries with WHERE" },
  "lernziele": ["I can filter rows with WHERE."],
  "aufgaben": [{
    "titel": "Who is left?",
    "sozialform": "partner",
    "minuten": 10,
    "quellen": ["Folie 4"],
    "teile": [
      { "typ": "luecken", "text": "[[WHERE]] filters rows, [[IS NULL]] finds missing values." },
      { "typ": "frage", "text": "Why does city = NULL never return a row?", "zeilen": 2,
        "loesung": "A comparison with NULL is unknown, and WHERE keeps only true." }
    ]
  }]
});
```

The workbench always writes the file in exactly this form and checks it on
writing. Editing it by hand works as long as the form stays; it is typeset by
`kern/arbeitsblatt.js` through `blatt.html`, which the workbench creates the
first time you apply a sheet.
