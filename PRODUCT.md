# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
- **Primary:** a hackathon jury (ISIMA Mahdia), not briefed beforehand, watching a projected screen (1920×1080) while the student presents for about 3 minutes and drives the dashboard. They must understand in 30 seconds what is at risk and why.
- **Implied end user (the story told to the jury):** a regional forest-fire coordinator in North Tunisia deciding each morning where to send a small number of patrol units.

## Product Purpose
NAR (North Africa wildfire Risk & response) forecasts, for each 0.25° cell of North Tunisia, the chance of fire tomorrow, and lets software agents decide where 13 patrol units go. Success for the dashboard: the replay of a summer shows risk, real fires appearing, and patrols moving, and the jury sees why the decisions are better than fixed bases.

## Positioning
Not only a risk map: the same screen shows the decision (patrols placed by negotiating agents) and its honest evaluation (backtest against real fires, with confidence intervals, including where it does not win).

## Operating Context
- Data comes only from the NAR API (FastAPI, `http://127.0.0.1:8000`): `/risk`, `/fires`, `/decisions`, `/messages`, `/backtest`, `/health`, WebSocket `/stream`.
- Replay uses summer 2022 (development data) now; summer 2023 (final test) replaces it after the final run with no code change.
- Live demo on a laptop with Docker running; no internet guarantee beyond the base-map tiles.

## Capabilities and Constraints
- 98 grid cells, 4 regions (Jendouba, Béja, Bizerte, Le Kef), 13 simulated patrol units at 9 towns.
- Risk classes are relative per day (top 10 % = high, next 20 % = elevated), not absolute probabilities.
- Patrol units are **simulated**; this must stay visible.
- Strategies: FIXED (bases), CLIMATOLOGY, NAR, PREVENT1/3.
- Stack (decision D10): React + Vite + TypeScript + Tailwind, MapLibre + deck.gl, Framer Motion.

## Brand Commitments
- Name: **NAR** (Arabic for fire). UI text in **French**; place names in French spelling.

## Evidence on Hand
- Backtest summer 2022: NAR covers 64.6 % of fires within 20 km vs 43.9 % for fixed bases and 57.6 % for climatology; prevention mode best on new ignitions (56.6 %), not proven. Source: `docs/steps/S08-backtest.md`.
- Model quality (dev test): PR-AUC 0.21–0.23, recall@top10 % 43–46 % vs 31.8 % climatology. Source: `docs/steps/S05-ml.md`.
- No users, testimonials or deployments exist; none may be invented.

## Product Principles
1. Show the decision, not only the prediction.
2. Honest numbers: intervals and losses are shown, not hidden.
3. Readable from the back of the room: few elements, large text, one story at a time.
4. Simulated parts are labelled as simulated.

## Accessibility & Inclusion
Projector use: high contrast, no meaning carried by color alone (risk also by height/label), large type.
