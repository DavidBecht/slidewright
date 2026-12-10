# Slidewright – interactive HTML presentations from your own material

[![Checks](https://github.com/DavidBecht/slidewright/actions/workflows/pruefen.yml/badge.svg)](https://github.com/DavidBecht/slidewright/actions/workflows/pruefen.yml)
[![Release](https://img.shields.io/github/v/release/DavidBecht/slidewright?label=Release)](https://github.com/DavidBecht/slidewright/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Website](https://img.shields.io/badge/Website-Docs%20%26%20components-e06c3a)](https://davidbecht.github.io/slidewright/)
[![Windows](https://img.shields.io/badge/Windows-portable-0078d4)](https://github.com/DavidBecht/slidewright/releases/latest)

**Slidewright is a free, open-source (MIT) workbench for interactive
presentations.** From your lecture notes, source code and measurements it
builds talks with AI (Claude or Codex) that contain simulations your audience
can actually operate — published as a single HTML file that runs offline, no
account needed. Made for teaching, developer education and technical talks.

*Deutsch: [README.de.md](README.de.md) · Website: [davidbecht.github.io/slidewright/de/](https://davidbecht.github.io/slidewright/de/)*

**Explanations you can turn the knobs on.** Slidewright turns your material
into talks that run: the automaton your audience types their own words into;
the value iteration whose discount factor you drag; the SQL query whose
`WHERE` you switch and watch which rows survive; the UML diagram that opens
class by class. A talk is a web page; published, it is **one** `.html` file
that runs with a double-click, offline.

→ **[Try the components in your browser](https://davidbecht.github.io/slidewright/galerie.html)**
· [Example talk](https://davidbecht.github.io/slidewright/beispiel.html)
· [Docs](https://davidbecht.github.io/slidewright/docs.html)

## Download and run (Windows, portable)

**Windows:** [latest release](https://github.com/DavidBecht/slidewright/releases/latest)
→ unzip `Slidewright-<version>-win64.zip` (a USB stick works too) →
double-click `Slidewright.cmd`. No installer, no Python, no admin rights.
The workbench offers new versions when it starts.

The interface is available in **English and German** (*Settings → Language
of the interface*; by default it follows Windows).

**macOS, Linux, development:**

```
git clone https://github.com/DavidBecht/slidewright
cd slidewright
python -m pip install anthropic pypdf
python host/lokal/werkstatt.py
```

Continue with [Getting started](docs/en/getting-started.md).

## What it is: an AI workbench for talks that run

A workspace like an AI chat client — except that the result is a running
presentation right next to the chat:

- **Your material, not a prompt.** A project is a folder with your material.
  The model reads in it — every read shows up in the chat with path and size —
  and a number that only comes from the model is a draft with a question mark.
- **Point instead of describe.** Click an element on the slide, then edit the
  text yourself or tell the model what should change.
- **Tested components.** State machine, timeline, latency diagram, UML from
  PlantUML, bit field, pipeline, memory map, grid world, Q-learning, neural
  network, backpropagation, SQL query — operable, printable, with checks that
  recompute numbers from your material.
- **Every change is reversible.** Proposal → trial run in an isolated browser
  → diff → snapshot → your click. The model never writes on its own.
- **Worksheets** from the talk, with fresh exercises, an answer sheet and a
  source for every task, as HTML and PDF.

The model is reached through the **Anthropic API with your own key**,
**Claude Code with your claude.ai subscription**, **Codex with your
ChatGPT subscription**, or the **Antigravity CLI with your Google account**
(Gemini). There is no service of ours in between, no account, no usage
statistics.

## Status and caveats

Slidewright is early, and these questions are open:

- **Copyright:** who holds it is not finally settled. The license is MIT, see
  [LICENSE](LICENSE).
- **Using a claude.ai subscription:** Anthropic does not allow third-party
  developers to offer Claude.ai login in their apps or to route requests
  through their users' subscription credentials, but explicitly allows users
  to sign in to the unmodified Claude Code with their own subscription
  ([Legal and compliance](https://code.claude.com/docs/en/legal-and-compliance)).
  Slidewright starts the unmodified Claude Code under your own login and never
  touches credentials or tokens. Whether that counts as the allowed or the
  forbidden case is not settled; in the worst case Anthropic may suspend the
  account. Until it is clarified, the safe route is your own API key.
- **Using a ChatGPT subscription:** whether OpenAI allows calling Codex with
  your own ChatGPT login from another program is likewise unclear and is being
  clarified with OpenAI; in the worst case OpenAI may suspend the account.
- **Using a Google account (Antigravity CLI):** the same open question with
  Google, with the same worst case (a suspended account). A forum answer from
  Google says calling the unmodified CLI under your own login is fine; that
  is not part of the terms. Unlike Claude Code and Codex, the Antigravity CLI
  cannot switch off its built-in tools. Slidewright blocks every tool except
  its own reading tools with a hook before it runs (web search and sub-agents
  included) and watches the output stream as a second layer.

## Presenting a talk (keyboard, PDF)

| Key | Action |
| --- | --- |
| <kbd>→</kbd> <kbd>Space</kbd> | next step, then next slide |
| <kbd>←</kbd> | back |
| <kbd>↓</kbd> <kbd>↑</kbd> | whole slide forward and back |
| number + <kbd>Enter</kbd> | jump to that slide |
| <kbd>N</kbd> | speaker notes |
| <kbd>T</kbd> | clock |
| <kbd>F</kbd> | full screen |
| <kbd>O</kbd> <kbd>Esc</kbd> | overview of all slides |

`index.html#14.5` is slide 14 with five steps built up. As PDF: in the
browser <kbd>Ctrl</kbd>+<kbd>P</kbd> (landscape, background graphics on) or
`python werkzeug/pdf_erzeugen.py <talk>`.

## Repository layout

The code speaks German — identifiers, comments and file names — because it
grew in a German classroom. The documentation and this README are English.

```
kern/        the format: stage, navigation, helpers, components, worksheet —
             ships inside every published talk, stays backwards compatible
werkstatt/   the editor (interface, model connection, checks)
host/lokal/  the host: Python service, window, write path, read tools
vorlage/     an example talk; galerie/ every component on a slide
werkzeug/    test runner, zip build, PDF, preview, website
docs/        guides (docs/en English, docs German)
CLAUDE.md    the product view: goals, hard rules, roadmap (German)
```

## Contributing

Welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). Please report security
issues as described in [SECURITY.md](SECURITY.md). The
[code of conduct](CODE_OF_CONDUCT.md) applies.

## License

[MIT](LICENSE), for everything — including `kern/`, which is part of every
published talk (the license notice travels in its header comment). Third-party
parts: pdf.js (Apache-2.0) in the workbench; in the zip, Python (PSF) and the
packages listed in `DRITTE-LIZENZEN.txt`.
