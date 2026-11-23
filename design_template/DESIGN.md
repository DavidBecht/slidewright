---
name: Werkstatt Dark Technical Studio
colors:
  surface: '#10131c'
  surface-dim: '#10131c'
  surface-bright: '#363943'
  surface-container-lowest: '#0b0e17'
  surface-container-low: '#181b24'
  surface-container: '#1c1f29'
  surface-container-high: '#272a33'
  surface-container-highest: '#32343e'
  on-surface: '#e0e2ef'
  on-surface-variant: '#dec0b6'
  inverse-surface: '#e0e2ef'
  inverse-on-surface: '#2d303a'
  outline: '#a58b82'
  outline-variant: '#57423a'
  surface-tint: '#ffb599'
  primary: '#ffb599'
  on-primary: '#5a1c00'
  primary-container: '#e46f3d'
  on-primary-container: '#4f1800'
  inverse-primary: '#a23f0e'
  secondary: '#ffb95f'
  on-secondary: '#472a00'
  secondary-container: '#ee9800'
  on-secondary-container: '#5b3800'
  tertiary: '#7bd0ff'
  on-tertiary: '#00354a'
  tertiary-container: '#009bd1'
  on-tertiary-container: '#002d40'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#ffdbce'
  primary-fixed-dim: '#ffb599'
  on-primary-fixed: '#370e00'
  on-primary-fixed-variant: '#7f2b00'
  secondary-fixed: '#ffddb8'
  secondary-fixed-dim: '#ffb95f'
  on-secondary-fixed: '#2a1700'
  on-secondary-fixed-variant: '#653e00'
  tertiary-fixed: '#c4e7ff'
  tertiary-fixed-dim: '#7bd0ff'
  on-tertiary-fixed: '#001e2c'
  on-tertiary-fixed-variant: '#004c69'
  background: '#10131c'
  on-background: '#e0e2ef'
  surface-variant: '#32343e'
typography:
  headline-xl:
    fontFamily: Geist
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-xl-mobile:
    fontFamily: Geist
    fontSize: 26px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.015em
  headline-lg:
    fontFamily: Geist
    fontSize: 22px
    fontWeight: '600'
    lineHeight: 28px
    letterSpacing: -0.015em
  headline-md:
    fontFamily: Geist
    fontSize: 16px
    fontWeight: '500'
    lineHeight: 22px
    letterSpacing: -0.01em
  body-lg:
    fontFamily: Geist
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  body-md:
    fontFamily: Geist
    fontSize: 13px
    fontWeight: '400'
    lineHeight: 18px
  body-sm:
    fontFamily: Geist
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
  label-code-lg:
    fontFamily: JetBrains Mono
    fontSize: 13px
    fontWeight: '500'
    lineHeight: 18px
    letterSpacing: -0.01em
  label-code-md:
    fontFamily: JetBrains Mono
    fontSize: 11px
    fontWeight: '500'
    lineHeight: 14px
    letterSpacing: 0.02em
  label-code-sm:
    fontFamily: JetBrains Mono
    fontSize: 10px
    fontWeight: '400'
    lineHeight: 12px
    letterSpacing: 0.04em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  gutter: 0.75rem
  margin: 1rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 0.75rem
  space-lg: 1rem
  space-xl: 1.5rem
---

## Brand & Style

This design system delivers an engineering-grade, hyper-focused presentation ideation and authoring environment tailored for technical educators, software architects, and systems marketers. It moves away from consumer presentation software tropes (skittish colors, decorative slide carousels, playful micro-interactions) in favor of high-information-density tooling akin to modern developer workspaces (Cursor, Claude, Linear).

The visual movement blends **Engineering Modern** with **Technical Minimalism**:
- **Calm, High-Focus Ambiance**: Near-black graphite base tones minimize retinal fatigue over multi-hour authoring sessions.
- **Instrument Precision**: Information architecture relies on hairline dividers (1px), explicit container bounds, monospaced metadata telemetry, and strict structural alignment rather than floaty ambient shadows.
- **Tactile Technical Contrast**: Controlled, functional bursts of technical copper/amber indicate active machine states, syntax validation, AI generation steps, and active canvas transforms without visual noise.

## Colors

The palette operates in strict dark mode by default, engineered to render dense node trees, code blocks, and 16:9 canvas viewports with optical clarity.

### Functional Palette
- **Canvas Base (`#0f1117`)**: Root application backdrop and viewport surrounding frame.
- **Surface Level 1 (`#181b24`)**: Sidebar rails, bottom terminal trays, and inactive panel surfaces.
- **Surface Level 2 (`#1f2330`)**: Elevated cards, active tab surfaces, inspector fields, and modal containers.
- **Surface Level 3 (`#272c3d`)**: Hover states, active list selections, and interactive badges.
- **Hairline Border (`#2d3345`)**: Precise structural delimiters separating panes, inputs, and split views.
- **Primary / Action (`#e06c3a`)**: Industrial copper accent used for execution actions, generation triggers, and active focus boundaries.
- **Secondary / Signal (`#f59e0b`)**: Amber warning token, prompt attention markers, and draft delta indicators.
- **Tertiary / Telemetry (`#38bdf8`)**: Token counts, AST node types, and syntax-level identifiers.
- **Typography Levels**:
  - `Text Primary`: `#f1f5f9` (High-contrast code & headings)
  - `Text Secondary`: `#94a3b8` (Labels, metadata, inspector descriptors)
  - `Text Muted`: `#64748b` (Disabled states, hotkey hints, grid markers)

## Typography

Typography prioritizes tabular legibility, compact metric scales, and distinction between user interface navigation and code/parameter operations.

- **Primary UI & Headings**: `Geist` handles all structural navigation, panel headers, form titles, and conversational AI streams. Its precise tracking and geometric balance keep high-density layouts breathable.
- **Machine & Property Labels**: `JetBrains Mono` handles dimension readouts, aspect-ratio flags (`16:9`), slide indexes (`03/24`), AST tokens, hotkey badges, and inline slide parameter modifiers.
- **Diff & Code Blocks**: Code lines within diff cards enforce strict non-proportional alignment using `label-code-lg` and `label-code-md` with tabular numerals enabled (`tnum`).

## Layout & Spacing

The layout philosophy uses a disciplined **three-column workbench** optimized for ultra-wide and standard desktop viewports (1440px+ standard, downscaling cleanly to 1024px minimum).

### Structural Architecture
1. **Left Panel (260px Fixed)**: Navigation & Asset Rail (`Folien` slide tree, `Unterlagen` source documents, `Vorlagen` layout templates).
2. **Center Stage (Fluid)**:
   - **Canvas Header**: Breadcrumbs, aspect lock toggles (`16:9`, `1280x720` physical target), zoom scale percentage, and presentation mode trigger.
   - **Viewport**: Centered presentation preview frame surrounded by dark canvas space (`#0f1117`).
   - **Bottom Step Bar**: Horizontal timeline runner showing sequential reveal states, micro-transitions, and collapsible speaker notes tray.
3. **Right Panel (360px - 420px Split/Collapsible)**:
   - **Inspector & AI Studio**: Segmented tabs toggle between conversational code/slide synthesis (`Chat`) and granular property overrides (`Felder`).

### Responsive Adaptation
- **Desktop (>= 1280px)**: Persistent 3-column split view with 1px structural dividers.
- **Tablet (768px - 1279px)**: Left slide rail collapses into an icon bar; Inspector becomes an off-canvas drawer or tabbed toggle over stage.
- **Mobile (< 768px)**: Stacked canvas with collapsible bottom inspector sheet; preview enforces fit-to-width letterboxing.

## Elevation & Depth

This system intentionally eliminates blurred, soft ambient drop shadows in favor of **structural layering** and **low-contrast micro-outlines**:

- **Layer 0 (Base)**: `#0f1117` — The main framing canvas and deep background.
- **Layer 1 (Panels)**: `#181b24` bordered by `1px solid #2d3345` — Lateral sidebars and step bars.
- **Layer 2 (Canvas Elements & Cards)**: `#1f2330` with `1px solid #2d3345` — Draggable component modules, diff patches, slide thumbnail frames.
- **Focus / Active Elevation**: Active elements receive a sharp `0 0 0 1px #e06c3a` outline instead of diffuse drop shadows. Popovers and drop-downs utilize a crisp, high-opacity contour: `0 8px 16px rgba(0, 0, 0, 0.45)`, bounded by `#2d3345`.

## Shapes

The environment strictly adheres to **Soft (0.25rem / 4px)** geometry. 

- Form inputs, buttons, status indicators, and list selections use `rounded` (4px).
- Structural containers (Canvas viewport frame, floating toolbars, diff cards) use `rounded-lg` (8px).
- Large dialogs and modal prompt surfaces cap at `rounded-xl` (12px).
- Fully circular or pill shapes are avoided except for status telemetry indicators (3px dot status indicators).

## Components

### Buttons
- **Primary**: Solid technical copper (`#e06c3a`) text in pure white (`#ffffff`), `4px` radius, hover state `#ea7a49`. No shadow; 1px subtle inset highlight.
- **Secondary / Tooling**: Surface `#1f2330`, border `1px solid #2d3345`, text `#f1f5f9`. On hover, background shifts to `#272c3d` with border `#3e475e`.
- **Ghost / Action**: Borderless `#94a3b8` text, hover background `#1f2330`.

### Slide Navigation & List Items (Folien Rail)
- **Thumbnail Card**: 16:9 mini ratio, `#0f1117` base with `1px solid #2d3345`.
- **Selected State**: Border shifts to `#e06c3a` with an active slide indicator index badge in `JetBrains Mono`.
- **Draggable Handle**: Minimal 6-dot indicator displaying only on row hover.

### Element-Selection Chips & Inspector Tabs
- **Tabs (`Chat` / `Felder`)**: Underline-free, boxed segment switcher with a `#1f2330` background; active segment uses `#272c3d` text `#f1f5f9` with subtle top highlight.
- **Node Selection Chips**: Monospaced chip container showing node type (e.g., `Slide.Heading_01`), padding `2px 6px`, font size `11px`, border `1px solid #2d3345`.

### Diff Cards (AI Code/AST Proposals)
- **Container**: Elevated `#181b24` panel with unified header displaying execution metadata (generation time, token usage).
- **Line Additions**: Background `rgba(34, 197, 94, 0.12)`, text `#4ade80`, left border `2px solid #22c55e`.
- **Line Deletions**: Background `rgba(239, 68, 68, 0.12)`, text `#f87171`, left border `2px solid #ef4444`.
- **Actions Bar**: Embedded compact button cluster (`Accept Change [Cmd+K]`, `Discard`).

### Inputs & Direct Editing Fields
- **Inspector Input**: Background `#0f1117`, border `1px solid #2d3345`, font `JetBrains Mono` for values (coordinates, padding, hex colors) and `Geist` for textual overrides. Focus state replaces border with `#e06c3a`.