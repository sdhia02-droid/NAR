# S10: React dashboard

| | |
|---|---|
| **Status** | ✅ Done: replays summer 2023 (final data); the switch from 2022 needed no code change |
| **Date & time spent** | 2026-12-09 · planned 2.5h / actual ~3h |
| **Technologies** | React 19, Vite, TypeScript (strict), Tailwind CSS v4, MapLibre GL 6 (react-map-gl), deck.gl 9, Motion (Framer Motion), Public Sans |

## 1. Goal
One screen, projected in front of the jury, that shows **which cells are at risk tomorrow and why**, replays a summer day by day with the real fires appearing, shows the patrols the agents decided and the live agent messages, and ends on the backtest result.

## 2. Why this technology
React + Vite gives a fast dev loop and a static build. MapLibre draws the base map for free (no token), and deck.gl draws the 98 cells, fires and units on the GPU, so replaying a day re-renders without blocking the page. Tailwind keeps the styling in the components. A simpler option (a Python map such as Folium, or Streamlit) cannot animate a replay smoothly or receive the live WebSocket feed.

## 3. What we did
1. **Design direction** with the `impeccable` skill:
   - wrote `PRODUCT.md`, then a direction round on a local decision page;
   - the user chose the **standard of the field**: a light map viewer with a white side panel, measured against EFFIS and NASA FIRMS;
   - the contract is written in `.impeccable/surfaces/dashboard.md`.
2. **Data the screen needed:**
   - `serving/load_mongo.py` now stores the eight model **drivers** in each `risk_daily` document (days without rain, VPD, wind, max temperature and its anomaly, minimum humidity, recent fires), so the panel can say *why* a cell is at risk;
   - new endpoint `GET /season?start&end` in `api/main.py`: fires per day and fires in high-risk cells, for the time bar.
3. **Dashboard** in `dashboard/` (manual Vite setup):
   - `src/api.ts`: the only data source is the API. Each day loads risk, fires, decisions and messages together, and the next 3 days are prefetched;
   - `src/MapView.tsx`:
     - CARTO Positron base map;
     - deck.gl layers for the cells (high / moderate / low), the rank of the 10 high cells, the fires observed that day, and the patrol units with a line back to their base;
     - French tooltips;
   - `src/TimeBar.tsx`:
     - one bar per day of the summer, dark where the fire was in a cell predicted high;
     - a real range input on top, a play button, and keyboard control (space plays, arrow keys step a day);
   - `src/Panel.tsx`:
     - the forecast day and the top 3 cells with plain-French reasons;
     - the backtest bars with 95 % intervals, on two tabs: all fires and new ignitions;
     - the agents' feed: the plan check, the loans between regions ("Jendouba prête P-TABA-1 à Bizerte (74 km)") and the refusals, from the stored messages or live from `WS /stream`;
     - on a large screen the whole panel fits without scrolling;
   - `src/format.ts`: French numbers and dates, the driver → sentence rules, and agent messages → feed lines.
4. **Checks:**
   - the in-app browser at 1920×1080;
   - a replay smoothness measurement;
   - the `impeccable` detector and first-viewport checks at 1440×900 and 390×844;
   - an independent design review (4 rounds), with fixes:
     - result above the fold;
     - feed folded into loans;
     - region names on the map;
     - marks that scale with the projector;
     - no shadows;
     - no overlaps;
   - the API check, re-run.

## 4. Inputs → outputs
| Inputs | Outputs (path, size, row count) |
|---|---|
| API on MongoDB (`risk_daily` 20 874 docs with drivers, `fire_events`, `decisions`, `messages`, `backtest_results`) | `dashboard/` app; production build `dashboard/dist/` (JS 1.30 MB, 380 kB gzip) |
| Redis stream `nar:all` through `WS /stream` | Live feed in the panel |
| — | Figure `presentation/fig_s10_dashboard_summer2022.png`; review screens in `.impeccable/review/` (local, not committed); design system `DESIGN.md`, `.impeccable/design.json` |

## 5. Evidence (Done when)
| Criterion | Result | Proof |
|---|---|---|
| Shows what is at risk and why, without a briefing | ✅ | At 1920×1080 the opening day (11 Sept 2022) shows, without scrolling:<br>• the 10 ranked high-risk cells;<br>• the reasons ("a brûlé cette semaine · 19 jours sans pluie");<br>• "12 feux observés ce jour, dont 7 dans une cellule prévue à risque élevé";<br>• the agents' plan check (9/10 cells patrolled);<br>• the backtest (NAR 65 % vs fixed bases 44 %).<br>Screenshot: `presentation/fig_s10_dashboard_summer2022.png` |
| Replay runs smoothly | ✅ | 6 replayed days: **0 long tasks** (> 50 ms) on the main thread; frames median 33 ms |
| Data only through the API | ✅ | Network log: only `127.0.0.1:8000` calls (`/health`, `/season`, `/risk`, `/fires`, `/decisions`, `/messages`, `/backtest`) and `WS /stream` connected |
| API still correct after the new fields | ✅ | `docs/evidence/S09_api_check.txt`: API CHECK PASS, `/season` 121 days = Mongo, p95 ≤ 120 ms |
| Summer 2023 after the final reload | ✅ | No code change: opens on **25 July 2023** (13 fires, 5 in high-risk cells, Jendouba ranked 1st with "a brûlé cette semaine · 39 jours sans pluie", plan check 8/8), backtest panel shows 47 / 59 / 65 / 44 %. Screenshot `presentation/fig_s10_dashboard.png` (1440×900) |
| Backtest sentence follows the test | ✅ | The line under the bars is now built from the paired gains in `/backtest` ("+19 pts face aux bases fixes (écart prouvé), +6 pts face à la climatologie (non prouvé)") instead of a fixed claim written for 2022 |
| Clean build and types | ✅ | `npm run build` (tsc strict + vite) succeeds; console has no errors |
| Design checks | ✅ | `impeccable detect`: 0 findings; first viewport: map and play button visible at 1440 and 390 px; independent review: all material fixes resolved |

## 6. Problems & fixes
| Problem | Cause | Fix |
|---|---|---|
| `npm create vite` blocked | Interactive prompt | Wrote package.json, vite.config.ts, tsconfig.json and index.html by hand |
| Map empty: "Worker failed to load" | Vite pre-bundles maplibre-gl 6 and moves the module away from its worker file | `optimizeDeps.exclude: ["maplibre-gl"]` |
| Ranks, fires and patrols on top of each other | All drawn at the cell centre | Rank in the cell's top-left corner, patrol in its lower-right part, fire at the centre |
| Legend covered the time bar at 1440 px | Legend placed above the bar | Legend moved to the top-right |
| Broken layout on a phone | Fixed side panel | Below 1024 px the map comes first and the panel moves under it |
| Backtest result below the fold at 1920×1080 | Panel was a long scrolling column | Panel fits the screen: header, risk (top 3), backtest, then the feed takes the remaining height |
| Feed showed agents asking, never agreeing | Every message shown in order | Request + offer + award folded into one loan line; plan check first |
| Region names in the panel could not be found on the map | Basemap labels hidden under cells and markers | Region names on white pills at each region's outer edge; basemap city labels inside the regions filtered out |
| Screenshots with blank basemap | Capture tool shot before the tiles loaded | Captures taken through the Chrome DevTools protocol after a 12 s settle |

## 7. Decisions taken
- D49: visual direction = the field's standard (light map viewer, EFFIS / NASA FIRMS level), relative risk classes as colours.
- D50: drivers stored in `risk_daily`; reasons shown in plain French from fixed thresholds.
- D51: the dashboard reads only the API; the season (dates) comes from `/health`, so summer 2023 needs no code change.

## 8. How to re-run
```bash
docker compose up -d                      # Mongo + Redis
python -X utf8 -m uvicorn main:app --app-dir api --port 8000
npm --prefix dashboard install
npm --prefix dashboard run dev            # http://127.0.0.1:5173
# optional, live feed (TEST run, leaves the NAR decisions untouched):
python -X utf8 agents/launch.py --run TEST --start 2022-08-12 --days 1
```

## 9. Teach-back (in your own words)
- **What it does:**
- **Why this technology:**
- **What came out:**

## 10. Slide material
- **One figure:** `presentation/fig_s10_dashboard.png` (dashboard at 1440×900, 25 July 2023)
- **One sentence for the jury:** "Chaque matin, la carte montre les 10 cellules où le feu risque de prendre, explique pourquoi, et les agents y envoient les patrouilles."
