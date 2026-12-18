# Getting started

Slidewright is a workbench for talks that run. You attach your material,
build a talk in the chat, point at what should change on the slide — and in
the end you hand on a single `.html` file.

The pictures on this page come from the real workbench, recorded with
`werkzeug/doku_bilder.py` on an example project "Netzwerktechnik"
(networking). They show the German interface; the English one has the same
layout (*Settings → Language of the interface*).

## 1 · Download and start (Windows)

1. Download the zip `Slidewright-<version>-win64.zip` from the
   [*Releases*](https://github.com/DavidBecht/slidewright/releases) page.
2. Unzip it — a USB stick works too. Not into `C:\Program Files`: nothing may
   be written there, and Slidewright doesn't need to.
3. Double-click `Slidewright.cmd`.

No installer, no Python, no admin rights. Python, the libraries and
everything else are in the folder. On macOS and Linux: clone the repository,
`pip install anthropic pypdf`, then `python host/lokal/werkstatt.py`.

## 2 · Open a project

![The start page with the button "Open or create project …" and the list of recent projects](../bilder/startseite.png)
*The start page. Below are the projects you already trust.*

A **project** is a folder with your material — scripts, exercises, source
code, other talks. *Open or create project …* shows the Windows folder
dialog. Opening it means trusting it: the model may **read** in it. The
workbench only writes into the talks inside, and every read appears in the
chat with path and size while the answer is being written. It reads text,
Markdown and source code, plus the text in PDF, Word (`.docx`), PowerPoint
(`.pptx`), Excel (`.xlsx`) and LibreOffice files — not the pictures in them,
and no scanned PDFs.

## 3 · The workbench

![The workbench: project and slides on the left, the stage with a running slide in the middle, the chat at the bottom](../bilder/werkstatt.png)
*On the left the project folder and the slides, in the middle the stage, at the bottom the chat. At the top the open talks as tabs and the route to the model.*

- **On the left** is the project as a file tree. A talk opens as a tab with
  one click. The bin on a row asks once, then moves the file or folder to the
  Windows recycle bin. Below it are the slides of the open talk.
- **In the middle** the slide runs as the audience sees it — with steps
  (click or →) and everything you can turn. In the picture, the slider for
  the round-trip time.
- **At the bottom** is the chat. The very last line says **before** sending
  what goes out: which model, which parts with how many characters, and
  which folders may be read.

## 4 · Choose the route to the model

The middle of the top bar shows which route is used to ask the model — in
the picture the *Anthropic API* with the last four characters of the key. A
click opens the choice:

- **Anthropic API** with your own key. You enter it once; it is stored in
  your user folder and never comes back into the interface, a talk or a log.
- **Claude Code** with your claude.ai subscription, if Claude Code is
  installed. You sign in in the browser; Slidewright never takes credentials.
  *Note:* whether this route complies with Anthropic's terms is not settled
  yet — see the README.
- **Codex** with your ChatGPT subscription, if Codex is installed (the desktop
  app from the Microsoft Store or the command line). You sign in in the
  browser as well. Codex gets no tools of its own — no shell, no file
  changes, no web search — only Slidewright's read tools. The same note
  applies to OpenAI's terms.

## 5 · Build and change a talk

*File → New talk* creates `vortraege/<name>` in the project, with a title
slide. You choose how it looks: *Slidewright*, *Blackboard* or *Script*; ‹ and ›
show the sample slides. *Create your own look* there makes one of your own. Write in the chat what it should become — for example "15 minutes on
chapter 3 from script/chapter-3.md, for beginners". Slidewright drafts an
outline you can edit, builds slide by slide, tries each one on the stage and
shows you the whole talk to page through. Only *Apply all* writes.

The slides come out in the language of your material and request; the
answers to you come in the language you wrote in.

After that you change single slides: point at a slide (selection mode, at
the top of the toolbox on the right), edit text directly, or say in the chat
what should be different.

![An answer in the chat: proposal for slide 2 with the trial-run result, diff and the buttons Apply and Discard](../bilder/chat.png)
*A request for slide 2. The answer is a card: what the model wants to change, whether the draft runs and fits on the stage, and the difference line by line.*

Every change arrives like this, as a card with a diff. Only **Apply** writes —
before that Slidewright takes a snapshot, and *File → History* takes it back.
**Discard** leaves everything as it was.

## 6 · Components

![The component library: the list of components on the left, an example state machine to try on the right](../bilder/bauteile.png)
*Components in the top bar: each component with a running example, to try out and to insert as a new slide.*

Components are tested pieces of explanation the audience can turn: a state
machine that reads input character by character, a timeline, a sequence with
waiting times, a UML class diagram from PlantUML, bit fields, a pipeline,
small neural networks, a SQL query on a table and more. The model knows them
and takes one when it fits; the numbers inside are computed by the
component, not by the model.

## 7 · Hand it on

![The File menu with New talk, Present, Worksheet, Publish and History](../bilder/menue-datei.png)
*The File menu.*

*File → Publish* writes `<talk>.html` next to the talk: **one** file with
everything inside that runs with a double-click and offline. Send it by
mail, Moodle or USB stick. *Present* (F5) shows the talk full screen straight
from the workbench. A *worksheet* for the talk is published the same way, as
HTML and PDF, in a version without and a version with answers — more in
[Worksheets](worksheets.md).

## 8 · Settings

![The settings: read limits, try-outs, log, update check and double-click on .slidewright](../bilder/einstellungen.png)
*Settings in the top bar. Everything applies only on this computer and is never stored in a talk.*

- **Language of the interface**: same as Windows, German or English.
- **Read limits**: none by default; set one per request or per whole talk if
  you want.
- **Log**: only on your computer, without slide text, prompt or paths from
  the project. It is never sent anywhere.
- **New version**: at start, Slidewright asks GitHub for the latest release.
  Downloading only happens on click, and only a zip with a valid signature.
- **Double-click on `.slidewright`**: every talk has a file
  `<talk>.slidewright`. With the switch on, double-clicking it opens
  Slidewright — only for your user, without admin rights. If the talk lies in
  a project you trust, it opens there; otherwise Slidewright first asks which
  folder to trust.

## What does not happen

- Nothing is counted; there is no account and no service of ours.
- At start, Slidewright only asks GitHub whether there is a new version (can
  be switched off). Otherwise only the route to the model you chose receives
  anything.
- The model never writes on its own. Every change goes through a trial run,
  a diff and your click.

If you want to write slides by hand or understand how a talk is built:
[Building a talk](building-a-talk.md).
