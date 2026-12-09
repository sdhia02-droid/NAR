---
version: 1
slug: "dashboard"
primary_target: "dashboard"
related_targets: []
---

# Surface: NAR dashboard (dashboard/)

Mode: Operate. Audience: unbriefed hackathon jury watching a projected 1920×1080 screen while the student drives (~3 min). UI in French.

## Direction contract

THESIS: A fire-danger map viewer at the craft level of EFFIS and NASA FIRMS, with one addition those tools lack: tomorrow's patrol decision and its honest backtest beside the map. Refuses the dark glowing ops-room look.

OWN-WORLD: Light basemap (CARTO Positron) on a cool grey ground #E9EEF2; white side panel with hairline borders #CBD3DB; ink #1D2630; danger classes green #9BC48A, amber #F2C14E, red #D7301F, fires dark crimson #B10026 dots with white rim; patrols as navy #1F3A5F markers. One system sans, tabular numerals, sentence case.

STORY: In 30 s the visitor sees which cells are at high risk tomorrow and why (days without rain, dry air, wind, nearby fires), sees real fires land on those cells as the summer replays, sees where the 13 simulated patrols were sent, and reads that NAR puts a patrol within 20 km of 65 % of fires against 44 % for fixed bases.

FIRST VIEWPORT: Map takes ~74 % width, full height; title chip top-left over map; legend bottom-left; time bar (play button, date, daily fire counts as small bars, current day marked) along the map's bottom edge. Right panel 380–420 px: date + forecast day, layer checkboxes (risk, fires, patrols), "À risque demain" with top cells and drivers, agents feed, backtest bars with intervals.

FORM: canon (category standard, user's choice in the safer register), quality bar EFFIS + NASA FIRMS. seed:800092a4a4de54d9

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

## Recorded deviations (finish review, 2026-12-09)
- Legend sits **top-right**, not bottom-left: the time bar owns the bottom edge of the map.
- Right panel is **27rem** (≈ 410 px at 1440, ≈ 470 px at 1920), outside the 380–420 px range on purpose: the root font scales with the projector, and the panel scales with it.
- The panel shows the forecast day in its risk section; the backtest sits above the agents' feed so the result is visible without scrolling at 1920×1080 and 1440×900. The feed shows the negotiation lines and takes the remaining height.
