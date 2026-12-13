# NAR: Hackathon Roadmap

> **NAR (North Africa wildfire Risk & response)**: forecast daily wildfire risk in north Tunisia, let regional agents negotiate where to send limited patrols, and prove with a backtest that this beats a fixed deployment.

**Format:** 2-day hackathon. The time covers the working prototype, the explanation and the presentation.
**Rule:** a step is finished only when its **Done when** criteria pass **and** its step document is written.

---

## 1. Status board

Update this table at the end of every step.

| ID | Step | Day | Slot | Status | Step doc |
|---|---|---|---|---|---|
| S00 | Kickoff & environment | 1 | H0–H1 | ✅ Done | `steps/S00-setup.md` |
| S01 | Data acquisition | 1 | H1–H2.5 | ✅ Done (2020–2024: 98 cells × every hour, 25 727 FIRMS detections) | `steps/S01-data.md` |
| S02 | HDFS data lake | 1 | H2.5–H3.5 | ✅ Done (5 weather years, replication 2, HEALTHY) | `steps/S02-hdfs.md` |
| S03 | MapReduce jobs | 1 | H3.5–H6 | ✅ Done (4 jobs on 2020–2024, = pandas) | `steps/S03-mapreduce.md` |
| S04 | Spark features & labels | 1 | H6–H8 | ✅ Done (170 226 rows, leakage test PASS) | `steps/S04-spark.md` |
| S05 | Machine learning | 1 | H8–H10 | ✅ Done (final test Jun 2023 → Dec 2024: recall@10 % 41.8 % vs 35.3 %) | `steps/S05-ml.md` |
| S06 | MongoDB serving store | 2 | H0–H0.5 | ✅ Done (final predictions + drivers loaded) | `steps/S06-mongodb.md` |
| S07 | Multi-agent system | 2 | H0.5–H3.5 | ✅ Done (Aug 2022 + 122 days of summer 2023, 83 Contract-Nets) | `steps/S07-agents.md` |
| S08 | Backtest (summer 2023) | 2 | H3.5–H4.5 | ✅ Done: **D45 rule not met** (+19 pts vs fixed bases proven; vs climatology not proven) | `steps/S08-backtest.md` |
| S09 | API (FastAPI) | 2 | H4.5–H5 | ✅ Done (final data, p95 ≤ 59 ms) | `steps/S09-api.md` |
| S10 | React dashboard | 2 | H5–H7.5 | ✅ Done (replays summer 2023) | `steps/S10-dashboard.md` |
| 🔒 | **Feature freeze** | 2 | **H7.5** | | Only fixes after this point |
| S11 | Integration & hardening | 2 | H7.5–H8.5 | ✅ Done (one-command start, 3 cold starts PASS, backup video) | `steps/S11-integration.md` |
| S12 | Presentation | 2 | H8.5–H10 | 🟦 Final deck ready (theme Signal chosen among 3, dashboard captures, 11 slides ending on « Merci » + separate annex deck, 6 min 25 s); rehearsals to do | `steps/S12-presentation.md` |

Status legend: ⬜ To do · 🟦 In progress · ✅ Done · ⚠️ Done with a fallback · ❌ Dropped

---

## 2. How we work

### 2.1 Roles
- **You:** run things on your machine, check the results, **understand every step well enough to explain it**, and own the presentation.

### 2.2 End-of-step ritual (about 10 minutes, never skipped)
1. **Verify:** run every **Done when** check of the step and keep the evidence (command output, numbers, screenshot).
2. **Document:** copy `steps/_TEMPLATE.md` to the step's file and fill it in.
3. **Teach-back:** you explain the step back in 3 sentences: *what it does, why this technology, what came out*. If you can't, we clarify before moving on.
4. **Decide:** any choice made during the step goes in `DECISIONS.md`.
5. **Update:** status board above + checkpoint (git commit, if git is set up in S00).

### 2.3 Golden rules
- **One storyline:** every feature must serve the demo (*"July 2023: NAR saw it coming and positioned the patrols"*). If it doesn't, it waits.
- **Small first, then scale:** each step runs on one month first, then on the full period.
- **Never block:** if a step overruns by more than 30 min, switch to its listed fallback and mark it ⚠️.
- **No secrets in code or chat:** keys live only in `NAR/.env`, which is never published.

---

## 3. Target architecture

```
Open-Meteo (ERA5, hourly)  ┐
NASA FIRMS (VIIRS fires)   ┴─► Python download scripts ─► TSV
                                         │
                                         ▼
                 HDFS data lake  /nar/raw → /nar/clean → /nar/features
                     │  MapReduce (Hadoop Streaming, Python)  raw → clean
                     │  Spark (PySpark)                       clean → features (Parquet)
                     ▼
              ML (scikit-learn / LightGBM) ─► daily risk + fire events
                                         │
                                         ▼
   Agents  ⇄  Redis Streams (live message bus)  ⇄  MongoDB (state + history)
                                         │
                                         ▼
                           FastAPI (REST + WebSocket) ─► React dashboard
```

| Technology | Its one job in NAR | Why it and not something simpler |
|---|---|---|
| HDFS | Store the raw, clean and feature data in zones | Replicated, distributed storage sized to grow to the whole Maghreb (about 40 GB) |
| MapReduce | One pass over raw data: hourly → daily, detections → cell-day, climatology | Per-key aggregation without iteration is exactly what MapReduce is built for |
| Spark | Rolling windows, joins, neighbour features, labels | Iterative, chained transformations: much simpler and faster than a chain of MR jobs |
| ML | Probability of fire in each cell tomorrow | Must beat two baselines, otherwise it adds nothing |
| MongoDB | Risk maps, fire events, agent messages, decisions | Nested documents of varying shape + geo queries (`2dsphere`) |
| Redis Streams | Carry agent messages live | Millisecond pub/sub between independent processes |
| Agents | Turn risk into decisions through negotiation | Distributed regions with conflicting needs = a real multi-agent problem |
| FastAPI + React | Show the replay, the negotiation and the backtest | Animated 3D map and live feed |

---

## 4. Project structure (built progressively, in `D:\NAR`)

```
NAR/
├─ README.md               how to run everything (finished in S11)
├─ .env                    secrets (FIRMS key): never shared
├─ docker-compose.yml      Hadoop ×3, Spark, MongoDB, Redis  (S00/S02)
├─ data/                   local downloads, not committed     (S01)
├─ ingestion/              download + TSV conversion scripts  (S01)
├─ mapreduce/              mappers, reducers, run scripts     (S03)
├─ spark/                  PySpark feature jobs               (S04)
├─ ml/                     training, evaluation, prediction   (S05)
├─ serving/                MongoDB loaders + indexes          (S06)
├─ agents/                 agents, protocol, simulator        (S07/S08)
├─ api/                    FastAPI                            (S09)
├─ dashboard/              React app                          (S10)
├─ presentation/           slides, speaker notes, video       (S12)
└─ docs/
   ├─ ROADMAP.md           this file
   ├─ DECISIONS.md         why we chose what we chose
   └─ steps/               one document per finished step
```

---

## 5. Steps in detail

### Day 1: data and intelligence

#### S00. Kickoff & environment (H0–H1)
- **Goal:** a ready machine and the downloads already running.
- **Actions:**
  - Check Docker Desktop, RAM, free disk, the existing Hadoop containers.
  - Create `.env` with the FIRMS key.
  - Optional: `git init` for checkpoints.
  - Write the `docker-compose.yml` (Hadoop master + 2 slaves, MongoDB, Redis).
  - **Check which Spark version the image ships and whether PySpark can read HDFS.**
- **Output:** environment report (versions, resources), containers up.
- **Done when:** `docker ps` shows every service; a one-line PySpark count runs on an HDFS file.
- **Fallback:** if Spark can't talk to Hadoop 2.7 → PySpark in local mode on the host, reading HDFS over WebHDFS or from a copy.
- **Outcome:** the image's Spark is 2.2.0 (too old), so Spark 3.5.3 runs in its own container and reads HDFS natively. See `steps/S00-setup.md`.

#### S01. Data acquisition (H1–H2.5)
- **Goal:** real data for north Tunisia, 2020–2024.
- **Actions:**
  - Build the 0.25° grid (land cells only, with governorate).
  - Download hourly weather from Open-Meteo for every cell (temperature, humidity, dew point, wind, gusts, precipitation, soil moisture).
  - Download FIRMS VIIRS detections through the API in 10-day windows.
  - Convert everything to TSV.
- **Output:** `grid.tsv`, `weather_hourly.tsv`, `firms.tsv`, data catalogue (source, licence, period, rows, size).
- **Done when:** row counts match expectations (cells × hours), no missing month, a sample checked by eye on a map.
- **Fallback:** if rate limits hit → fewer years (2021–2024) or a coarser grid.

#### S02. HDFS data lake (H2.5–H3.5)
- **Goal:** the data stored in organised zones on the cluster.
- **Actions:** create `/nar/raw`, `/nar/ref`, `/nar/clean`, `/nar/features`, `/nar/models`, `/nar/outputs`; upload; check replication and block spread.
- **Output:** lake layout + `hdfs dfs -du -h` + NameNode UI screenshot.
- **Done when:** every raw file is in HDFS with replication = 2 and readable from the master.

#### S03. MapReduce jobs (H3.5–H6)
- **Goal:** clean daily tables, produced in a distributed way.
- **Jobs:**

  | Job | Key → value | Output |
  |---|---|---|
  | J1 hourly → daily weather | `(cell, date)` → hourly values | max temp, min humidity, max wind, total rain, mean soil moisture |
  | J3 persistent hot spots (added in S03) | `(spot ~1 km, year)` → date | spots burning ≥ 10 days/year = industrial sources, excluded by J2 |
  | J2 detections → cell-day | `(cell, date)` → `(1, frp)` after filtering confidence/type; grid joined via `-files` | detection count, total and max FRP |
  | J4 climatology | `(cell, month)` → `(fire?, 1)` | historical fire frequency = baseline 1 |

- **Actions:** test each job locally (`cat | map | sort | reduce`), then on the cluster; run J1 with and without a combiner.
- **Output:** `/nar/clean/*`, YARN counters, combiner comparison.
- **Done when:** outputs equal a pandas computation on one month (exact match); jobs SUCCEEDED in YARN.
- **Constraint:** Python 3.5 in the containers, so no f-strings.

#### S04. Spark features & labels (H6–H8)
- **Goal:** the modelling table, one row per `cell × day`.
- **Features:** daily weather, anomalies vs climatology, days since last rain > 1 mm, rainfall over 7/30/90 days, soil moisture trend, fire activity in neighbouring cells during the **previous** days, day of year, weekend.
- **Label:** at least one fire detection in the cell on **D+1**.
- **Output:** Parquet in `/nar/features/daily`, feature dictionary, 3–4 analysis figures (seasonality, top cells, drought vs fire).
- **Done when:** no nulls left in the features; a test proves no feature uses information after day D.

#### S05. Machine learning (H8–H10)
- **Goal:** a model that clearly beats the baselines.
- **Split:** train 2020–2022 · validation 2023 (Jan–May) · **test summer 2023 + 2024**, used once.
- **Models:** baseline 1 climatology · baseline 2 hot-dry-windy rule · logistic regression · Random Forest · **LightGBM**.
- **Metrics:** PR-AUC, **recall@top 10% of cells**, calibration (Brier score).
- **Output:** saved model + metadata, results table, feature importance, predictions for every cell-day of the test period, fire events (detections grouped in space and time).
- **Done when:** LightGBM beats both baselines on PR-AUC and recall@10% on the test set.
- **Fallback:** if LightGBM won't install → Random Forest.

### Day 2: decisions, interface, presentation

#### S06. MongoDB serving store (H0–H0.5)
- **Goal:** what the app needs, queryable in milliseconds.
- **Collections:** `risk_daily`, `fire_events`, `resources`, `agent_messages`, `decisions`, `models`.
- **Actions:** load predictions and events; create indexes `(date)`, `(cell_id, date)`, `2dsphere`.
- **Done when:** the sample queries run (risk map of one day, fires within 20 km of a point).

#### S07. Multi-agent system (H0.5–H3.5)
- **Goal:** independent agents that perceive, decide, negotiate and verify.
- **Agents:** Clock (replays days) · Data Quality · Forecaster · **4 regional agents** (Jendouba, Béja, Bizerte, Kef) · Verifier.
- **Protocol:** JSON messages with a performative (`inform`, `request`, `cfp`, `propose`, `accept`, `reject`) on Redis Streams; **Contract-Net** when a region's risk exceeds its patrols; every message stored in MongoDB.
- **Output:** agents running as separate processes, message schema, sequence diagram.
- **Done when:** 10 simulated days run without intervention and one reallocation can be traced message by message.
- **Fallback:** 2 regions instead of 4.

#### S08. Backtest, summer 2023 (H3.5–H4.5)
- **Goal:** prove the *decisions* are better, not only the predictions.
- **Strategies:** A fixed patrols at bases · B allocation by climatology · C **NAR** (model + agents).
- **Metrics:** % of fires with a patrol within 20 km, average distance to the nearest patrol (via MongoDB `$geoNear`).
- **Done when:** results table for the 3 strategies.

#### S09. API (H4.5–H5)
- **Goal:** one door between MongoDB and the dashboard.
- **Endpoints:** `/risk?date=`, `/fires?date=`, `/decisions?date=`, `/backtest`, `/stream` (WebSocket of agent messages).
- **Done when:** each endpoint answers in under 300 ms.

#### S10. React dashboard (H5–H7.5)
- **Goal:** one screen that tells the whole story.
- **Content:** 3D risk map (deck.gl hexagons) + time slider replaying summer 2023 with real fires appearing + live agent feed + backtest panel.
- **Stack:** React + Vite + TypeScript + Tailwind, MapLibre + deck.gl, Framer Motion; design with `impeccable`, motion with `animate` / `choreograph`.
- **Done when:** someone who wasn't briefed understands in 30 seconds what is at risk and why; replay runs smoothly.
- **Fallback:** map + slider only.

#### 🔒 Feature freeze (H7.5)
Nothing new after this point. Only fixes, rehearsal and presentation.

#### S11. Integration & hardening (H7.5–H8.5)
- **Goal:** a demo that never breaks on stage.
- **Actions:** one-command start, a smoke-test script, README "how to run", **backup video** of the demo.
- **Done when:** the full demo runs 3 times in a row with no manual fix.

#### S12. Presentation (H8.5–H10)
- **Goal:** a clear 7-minute talk + a confident Q&A.
- **Storyline:**
  1. The problem (fires in north-western Tunisia).
  2. Why it isn't the usual student project.
  3. Architecture: one job per technology.
  4. **Live demo:** July 2023.
  5. Results: ML vs baselines, backtest.
  6. Honest limits.
  7. Roadmap (Maghreb scale, escalation, post-fire floods).
- **Output:** slides built from the "Slide material" sections of the step docs, speaker notes, 10 likely jury questions with answers.
- **Done when:** two full rehearsals within 7 minutes.

---

## 6. Future work (for the last slide, not for this hackathon)
- Whole Maghreb at 0.1°, 2012–2024 (about 40 GB): the architecture is already designed for it.
- Vegetation (MODIS NDVI), land cover, slope, roads and population features.
- Escalation model and triage of active fires.
- Post-fire flood risk on burned slopes.
- Optimal allocation (maximum coverage location problem).
