---
name: NAR
description: Fire-danger map viewer for North Tunisia, with tomorrow's simulated patrol decision and its honest backtest beside the map.
colors:
  ground: "#e9eef2"
  paper: "#ffffff"
  rule: "#cbd3db"
  ink: "#1d2630"
  ink-2: "#4a5866"
  ink-3: "#66737f"
  low: "#9bc48a"
  elevated: "#f2c14e"
  high: "#d7301f"
  fire: "#b10026"
  patrol: "#1f3a5f"
  ok: "#2e7d4f"
typography:
  wordmark:
    fontFamily: "Public Sans Variable, system-ui, sans-serif"
    fontSize: "1.9rem"
    fontWeight: 800
    lineHeight: 1
    letterSpacing: "-0.02em"
  headline:
    fontFamily: "Public Sans Variable, system-ui, sans-serif"
    fontSize: "1.15rem"
    fontWeight: 700
    lineHeight: 1.25
  title:
    fontFamily: "Public Sans Variable, system-ui, sans-serif"
    fontSize: "1.05rem"
    fontWeight: 700
    lineHeight: 1.4
  body:
    fontFamily: "Public Sans Variable, system-ui, sans-serif"
    fontSize: "0.9rem"
    fontWeight: 400
    lineHeight: 1.5
    fontFeature: "tnum"
  body-small:
    fontFamily: "Public Sans Variable, system-ui, sans-serif"
    fontSize: "0.85rem"
    fontWeight: 400
    lineHeight: 1.45
    fontFeature: "tnum"
  label:
    fontFamily: "Public Sans Variable, system-ui, sans-serif"
    fontSize: "0.8rem"
    fontWeight: 500
    lineHeight: 1.4
  caption:
    fontFamily: "Public Sans Variable, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 400
    lineHeight: 1.4
rounded:
  sm: "0.25rem"
  md: "0.375rem"
  lg: "0.5rem"
  xl: "0.75rem"
  full: "9999px"
spacing:
  hairline: "1px"
  xs: "0.375rem"
  sm: "0.75rem"
  md: "1rem"
  lg: "1.5rem"
components:
  map-chip:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.xl}"
    padding: "0.75rem 1rem"
  side-panel:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    width: "27rem"
  panel-section:
    padding: "0.875rem 1.5rem 1rem"
    typography: "{typography.title}"
  layer-toggle-on:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    typography: "{typography.label}"
    rounded: "{rounded.lg}"
    padding: "0.375rem 0.625rem"
  layer-toggle-off:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink-3}"
    typography: "{typography.label}"
    rounded: "{rounded.lg}"
    padding: "0.375rem 0.625rem"
  segmented-tab-selected:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.md}"
    padding: "0.25rem 0.75rem"
  segmented-tab:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink-2}"
    rounded: "{rounded.md}"
    padding: "0.25rem 0.75rem"
  play-button:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.full}"
    size: "2.75rem"
  play-button-hover:
    backgroundColor: "{colors.patrol}"
  rank-badge:
    backgroundColor: "{colors.high}"
    textColor: "{colors.paper}"
    rounded: "{rounded.md}"
    size: "1.75rem"
  summary-note:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: "0.375rem 0.75rem"
  backtest-bar-best:
    backgroundColor: "{colors.patrol}"
    rounded: "{rounded.sm}"
    height: "1rem"
  backtest-bar:
    backgroundColor: "{colors.ink-3}"
    rounded: "{rounded.sm}"
    height: "1rem"
  alert:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: "0.75rem 1rem"
---

# Design System: NAR

## Overview

**Creative North Star: "The Field Map, Plus the Decision"**

NAR looks like the tools its field already trusts, EFFIS and NASA FIRMS: a light basemap, a coloured danger grid, crisp fire dots, and a white side panel ruled with hairlines. It adds one thing those viewers lack. The same screen shows where the 13 simulated patrol units were sent tomorrow and how that choice scored against real fires. The look is calm and institutional on purpose. The danger colours, the fires and the navy patrols are the only saturated things on screen; everything else is grey ground, white paper and dark ink.

The system is built for one setting: an unbriefed jury reading a projected 1920×1080 screen from the back of a room while a student drives. Type and map marks scale together with the root font size (clamped 14–18 px), so the projector shows larger text and larger dots, not a sparser layout. Density is moderate. One map, one panel, one time bar. Every number is French-formatted with tabular figures. The dark, glowing ops-room look is refused.

All UI text is French, in sentence case, and plain. Risk classes are relative per day (top 10 % high, next 20 % moderate), and the wording says so. Anything simulated (units, bases) is labelled "simulé" wherever it appears.

**Key Characteristics:**
- Light field-standard map viewer: CARTO Positron basemap on a cool grey ground.
- Three-step danger scale (green, amber, red) plus crimson fires and navy patrols; colour never carries meaning alone (ranks, labels, legend).
- Flat white paper surfaces with 1 px hairline borders; no shadows.
- One sans family (Public Sans Variable) with tabular numerals throughout.
- Root font clamp drives both text and map-mark size, tuned for the projector.
- Quiet, purposeful motion; all of it collapses under reduced motion.

## Colors

A cool, near-neutral grey-and-white canvas where only the danger scale, the fires and the patrols carry hue.

### Primary
- **Patrol Navy** (patrol): the decision colour. Patrol markers and their base links on the map, the winning strategy's bar in the backtest, the "ask" tone in the agents' feed, the focus ring, and the play button's hover.

### Secondary
- **Danger Red** (high): high-risk cells (top 10 % of the day), the rank badges in the panel, the "NAR" wordmark, the refusal tone in the feed, and the API error border.
- **Danger Amber** (elevated): moderate-risk cells (next 20 %). Also the text-selection highlight.
- **Danger Green** (low): low-risk cells, always drawn translucent (about 27 % opacity on the map, 60 % in legend swatches) so the basemap reads through.

### Tertiary
- **Fire Crimson** (fire): observed fires (VIIRS detections) as dots with a white rim, the "feu observé" tag, and the daily fire bars in the time bar (full strength for fires inside high-risk cells, 30 % for the rest).
- **Verified Green** (ok): the "plan vérifié", loan-accepted and "flux connecté" tones. Status only, never a map fill.

### Neutral
- **Cool Ground** (ground): page and offline-map background, the summary note, and the empty track behind backtest bars.
- **Paper** (paper): panel, map chips, time bar, tooltips, region-name pills, rims on fire and patrol marks.
- **Hairline** (rule): every border and divider, unselected toggle borders, scrollbar thumb.
- **Ink** (ink): primary text, selected toggles and tabs, the play button, the current-day bar and slider thumb, confidence-interval whiskers.
- **Ink Secondary** (ink-2): supporting sentences, cell drivers, neutral feed lines.
- **Ink Tertiary** (ink-3): captions, axis dates, unselected toggle text, non-winning backtest bars (at 45 %).

### Named Rules
**The Map Owns the Colour Rule.** Hue is reserved for the four data meanings: danger class, fire, patrol, verified status. Chrome is ground, paper, hairline and ink. A new surface that wants an accent uses Patrol Navy, not a new hue.

**The Never Colour Alone Rule.** Every coloured mark is paired with a second channel: high-risk cells carry their rank number, fires are round with a white rim while cells are square, patrols are linked to their base, and the legend names every class in words.

## Typography

**Display Font:** Public Sans Variable (with system-ui, sans-serif)
**Body Font:** Public Sans Variable (with system-ui, sans-serif)

**Character:** One sober, government-grade sans in every role. Hierarchy comes from weight (400 to 800) and a tight size step, not from a second family. Tabular numerals are on for the whole page so dates, percentages and counts line up as the replay runs.

Sizes are in rem against a root of `clamp(14px, 0.6vw + 6px, 18px)`: about 14.6 px at 1440 wide and 17.5 px at 1920.

### Hierarchy
- **Wordmark** (800, 1.9rem, tracking -0.02em, Danger Red): "NAR" at the top of the panel only.
- **Headline** (700, 1.15rem, tight leading): the question in the map's title chip.
- **Title** (700, 1.05rem): panel section headings, which state the finding ("10 cellules en risque élevé"), and the replayed date (600) in the time bar.
- **Body** (400, 0.9rem, about 1.5 leading): panel sentences and backtest rows. Emphasis is 600–700 in Ink.
- **Body small** (400, 0.85–0.88rem): drivers under each ranked cell, the agents' feed, the summary note, legend lines.
- **Label** (500, 0.8rem): layer toggles, section asides ("top 10 %"), the feed's connection status.
- **Caption** (400, 0.75rem, Ink Tertiary): data sources, time-axis month dates, the phone legend.
- **Map text:** cell ranks 700 at 17 px × scale, white with a dark red outline; region names 700 at 15 px × scale in Ink on white pills.

### Named Rules
**The One Family Rule.** Public Sans Variable everywhere, including deck.gl map text and tooltips. No display face, no monospace.

**The Tabular Figures Rule.** `font-variant-numeric: tabular-nums` is set on the body; numbers use French formatting (decimal comma, a space before %, °C and km).

## Layout

The desktop layout is a full-height row: the map fills the remaining width, and a fixed side panel of 27rem (about 410 px at 1440, 470 px at 1920) sits on the right behind a hairline left border. The panel scales with the root font on purpose, so it grows on the projector. Its three sections (high-risk cells, backtest, agents' feed) stack without scrolling at 1920×1080 and 1440×900; the agents' feed takes the leftover height and scrolls inside itself with a soft fade at the bottom.

The map carries floating chips inset 1rem from its edges: the title chip top-left, the legend top-right (left of the zoom control), and the time bar across the bottom edge, inset 1rem on each side. The legend sits top-right because the time bar owns the bottom edge. The initial view fits North Tunisia with extra top and bottom padding so the grid clears the chips.

Spacing rhythm inside the panel: 1.5rem side padding, sections of 0.875rem top and 1rem bottom padding, 0.75rem gaps between rows, 0.375rem between toggles.

Responsive behaviour:
- **Below 1024 px** the layout stacks: the map takes 75vh on top and the panel follows at full width, scrolling with the page; a source footer appears at the bottom of the panel.
- **Below 768 px** the map legend card is hidden and replaced by a one-line legend under the layer toggles; region-name pills are hidden on the map.
- **Below 640 px** the time bar shows a short date ("11 sept.") instead of the long one.
- **From 1280 px** the time bar shows its own fire-bar legend and the day's fire count at the right.

## Elevation & Depth

The system is flat. There are no box shadows on any surface. Depth is a 1 px Hairline border plus a white fill: panel, map chips, time bar, tooltip, segmented control and alert all use the same treatment. Chips over the map use 95 % opaque Paper so the map is hinted at but text stays crisp. The only layering cue on the map itself is the white rim around fire and patrol marks and the white outline between grid cells.

### Named Rules
**The Hairline Not Shadow Rule.** Elevation is a 1 px Hairline border on Paper. Never add a drop shadow, glow or blur to lift a surface. The one box-shadow in the build is the white halo around the day slider's thumb, which separates it from the bars beneath; it is a legibility ring, not elevation.

## Shapes

Corners are gently rounded and step down with size: floating map chips and the time bar 0.75rem, toggles, the segmented control, the summary note and the alert 0.5rem, rank badges and selected tabs 0.375rem, legend swatches and bar fills 0.25rem. Circles are reserved for things that are points in the world (fires, patrols, bases) and for the play button. Grid cells are square, as the 0.25° grid really is. The tooltip uses an 8 px radius with the same hairline.

## Components

### Layer toggles
Three pill-ish switches ("Risque prévu", "Feux observés", "Patrouilles") at the top of the panel, `role="switch"`.
- **Shape:** gently rounded (0.5rem), 0.375rem × 0.625rem padding, Label type.
- **On:** Ink fill, Paper text, Ink border; a small 1rem swatch tile in the layer's own colour (Danger Red, Fire Crimson, Patrol Navy) with a white line icon.
- **Off:** Paper fill, Hairline border, Ink Tertiary text, swatch greyed to Hairline. Hover darkens the border to Ink Tertiary.

### Segmented tabs
The backtest's "Tous les feux / Nouveaux départs" switch: a Hairline-bordered 0.5rem container with 2 px inner padding; the selected tab is Ink with Paper text (0.375rem), the other is Ink Secondary turning Ink on hover.

### Map chips
Title chip and legend card: Paper (95 % for the title), Hairline border, 0.75rem radius, 0.75rem × 1rem padding. They do not catch pointer events, so the map stays draggable beneath them. Legend swatches are 0.875rem squares for cell classes and rimmed circles for fires and patrols.

### Time bar
The summer replay along the map's bottom edge. A 2.75rem round Ink play button (hover Patrol Navy), the replayed date in Title weight, then one thin bar per day: Fire Crimson for fires in high-risk cells stacked on Fire Crimson at 30 % for the rest; the current day is Ink. A real range input sits over the bars; its thumb is a 3 px Ink line the full height of the bars with a white halo, and its focus ring adds Patrol Navy outside the halo. Space plays, arrow keys step a day; replay runs at 0.9 s per day.

### Ranked cell list
Up to three high-risk cells: a 1.75rem Danger Red badge with the white rank number, the region name in 600, an optional "feu observé" tag in Fire Crimson, and two plain-French drivers ("19 jours sans pluie · air très sec (3,1 kPa)") in Ink Secondary. Under it, a Cool Ground summary note states the day's fires and how many landed in high-risk cells.

### Backtest bars
One row per strategy: label, a 1rem track in Cool Ground with a 0.25rem radius, the fill, and the value right-aligned. The best strategy is Patrol Navy with a bold label and value; the others are Ink Tertiary at 45 %. A thin Ink line with end ticks draws the 95 % interval over each bar. Width animates over 0.5 s on subset change.

### Agents' feed
A list of negotiation lines: agent name in 600 Ink, then the message in its tone colour (Patrol Navy for requests, Verified Green for accepted loans and the verified plan, Danger Red for refusals, Ink Secondary for neutral). New lines slide 6 px down into place over 0.25 s. A status aside shows "flux connecté" / "en direct" in Verified Green or "hors ligne" in Ink Tertiary.

### Map marks
- **Grid cell:** square fill per danger class (red 78 %, amber 73 %, green 27 % opacity) with a near-white 1 px outline; hover darkens with a translucent Ink highlight; fills cross-fade over 350 ms when the day changes.
- **Rank label:** white bold number in the cell's top-left corner, dark red outline, so fires and patrols at the centre never cover it.
- **Fire:** Fire Crimson circle, 7–12 px × scale by detection count, 2.5 px white rim; grows in over 450 ms.
- **Patrol:** Patrol Navy circle, 7 px × scale, 2 px white rim, placed in the lower-right of its cell; a translucent navy line links it to a small white base ring with a navy stroke. Moves over 700 ms, ease-out.
- **Region name:** bold Ink text on a white pill at each region's outer edge (sea, border, southern edge), where marks never sit. Positron's own city labels inside the four regions are filtered out so the names are not duplicated; Tunis, Sousse and the Algerian towns stay as landmarks.
- **Tooltip:** Paper, Hairline border, 8 px radius, 14 px Public Sans; names the region, rank, forecast probability and the drivers, and marks simulated units as "(simulée)".

All map mark sizes multiply by the root font size ÷ 16, so marks grow with the text on the projector.

### Alert
When the API is unreachable: Paper with a Danger Red border and a 5 % red wash, 0.5rem radius, a bold first sentence and the exact command to run.

## Do's and Don'ts

### Do:
- **Do** keep the canvas light: Cool Ground (#e9eef2) behind a Positron basemap, Paper surfaces, Ink text.
- **Do** use the three danger colours only for relative daily classes (top 10 % high, next 20 % moderate) and state the share in words where the class is explained ("10 % des cellules", "20 % suivants", "top 10 %").
- **Do** draw elevation as a 1 px Hairline (#cbd3db) border on Paper, nothing else.
- **Do** size type in rem and map marks as a multiple of the root font size, so both grow together on the projector.
- **Do** label every simulated thing as simulated ("unités simulées", "Patrouille (simulée)").
- **Do** write all UI text in French, sentence case, with French number formatting and tabular figures.
- **Do** pair every colour meaning with a second channel: rank numbers, shape, a link line, or a word.
- **Do** keep motion short and purposeful (250–700 ms, ease-out) and let `prefers-reduced-motion` reduce it to nothing.

### Don't:
- **Don't** use the dark, glowing ops-room look: no dark basemap, no neon, no glows.
- **Don't** add drop shadows to lift panels, chips or cards.
- **Don't** introduce a new hue for chrome; reach for Patrol Navy or Ink.
- **Don't** present risk classes as absolute probabilities.
- **Don't** let Positron's city labels inside the four regions compete with the region-name pills.
- **Don't** add a second type family.
