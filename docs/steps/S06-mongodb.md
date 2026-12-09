# S06: MongoDB serving store

| | |
|---|---|
| **Status** | ✅ Done: reloaded with the final predictions (2 Jun 2023 → 31 Dec 2024, 56 742 risk docs), sample queries PASS |
| **Date & time spent** | 2026-12-09 · planned 0.5h / actual ~0.75h |
| **Technologies** | MongoDB 7 (container `nar-mongo`), pymongo 4.20, GeoJSON + `2dsphere` indexes, JSON-schema validators |

## 1. Goal
Put what the agents, the API and the dashboard need in a store that answers their questions in milliseconds.

## 2. Why this technology
- HDFS is built to **scan** big files, not to answer "risk of these 98 cells tomorrow" in a few ms. A serving store sits between the batch layer (HDFS/Spark) and the app: the classic **lambda / serving layer** pattern.
- **MongoDB** stores one JSON document per cell-day or event: the same shape as the API responses. It has built-in **geospatial** queries (`$geoNear`, 2dsphere index on GeoJSON), which we need for "fires within 20 km of a patrol". It also has **schema validation**, so a buggy agent cannot write a malformed message.

## 3. What we did
1. [`serving/load_mongo.py`](../../serving/load_mongo.py) builds 8 collections and their indexes (idempotent):

| Collection | One document = | Indexes | Docs (dev load) |
|---|---|---|---|
| `cells` | a grid cell: centre point + square polygon | 2dsphere, governorate | 98 |
| `risk_daily` | cell × target day: risk, rank of the day, class, all model scores, observed fire | (target_date, risk), (cell_id, target_date) unique, date, 2dsphere | 20 874 |
| `fire_events` | a fire event (S05): dates, size, FRP, centroid | start, end, 2dsphere | 1 375 |
| `fire_days` | a burning cell-day, with its event | date, event_id, 2dsphere | 3 460 |
| `resources` | a **simulated** patrol unit at a real town | region, 2dsphere | 13 |
| `models` | model metadata (features, split, metrics, versions), `active` flag | – | 1 |
| `agent_messages` | an agent message (S07): performative, sender, receiver, conversation | (conversation_id, ts), ts, sim_date | 0, schema-validated |
| `decisions` | a patrol allocation for a day and region (S07/S08) | (date, region), (strategy, date) | 0, schema-validated |

2. [`serving/resources.json`](../../serving/resources.json): 9 bases in Jendouba, Béja, Bizerte and El Kef, 13 units (invented numbers, D35).
3. [`serving/sample_queries.py`](../../serving/sample_queries.py): the 5 queries of the app, with timings, the plan Mongo chose, and a brute-force cross-check.

## 4. Inputs → outputs
| Inputs | Outputs |
|---|---|
| `data/outputs/predictions_final.parquet`, `fire_events.csv`, `data/clean/fires_daily.tsv`, `data/ref/grid.tsv`, `data/models/lightgbm_final.json`, `serving/resources.json` | database `nar` on `nar-mongo` (8 collections, 27 indexes including the 8 default `_id` ones) |

## 5. Evidence (Done when)
Full output: [`docs/evidence/S06_mongo_queries.txt`](../evidence/S06_mongo_queries.txt). Day **2023-07-25** (Jendouba fire), point = Béja patrol base. Final load: cells 98 · risk_daily 56 742 · fire_events 1 375 · fire_days 3 460 · resources 13 · models 2 (dev and final; `final` active). The first check was on 2022-08-12 with the dev predictions.

| Criterion | Result | Proof |
|---|---|---|
| Risk map of one day | ✅ 98 cells in **2.7 ms**, plan `IXSCAN(target_date_1_risk_-1)` (index, no collection scan) | Q1 |
| Fires within 20 km of a point | ✅ 1 fire cell-day (16.5 km) over 22–28 Jul 2023; 590 ms on the first call of a fresh process, about 10 ms warm through the API (S09) | Q2 |
| Geo query is correct | ✅ same set as a full scan with the haversine formula in Python | Q2 cross-check |
| Every fire cell-day belongs to one event | ✅ 0 unmatched | loader assert |
| Agent collections reject bad messages | ✅ inserting a malformed message raises `WriteError` | JSON-schema validator in `load_mongo.py` |

## 6. Problems & fixes
| Problem | Cause | Fix |
|---|---|---|
| First query took ~700 ms | Connection set-up counted in the timing | `ping` first; first-call vs warm times reported separately |
| First sample point found 0 fires, so the cross-check proved nothing | Badly chosen example | Example taken where fires happened (event `ev_20220811_000`, Aug 2022) |
| pymongo missing on the host | Not installed in S00 | Installed, added to `requirements.txt` |

## 7. Decisions taken
D33 extra collections `cells`, `fire_days` · D34 relative risk classes · D35 simulated patrols · D36 natural ids, UTC dates, idempotent loader. See [`DECISIONS.md`](../DECISIONS.md).

## 8. How to re-run
```powershell
cd D:\NAR
python -X utf8 serving\load_mongo.py --split dev
python -X utf8 serving\sample_queries.py --day 2022-08-12 --lat 36.725 --lon 9.182
```
After the final S05 run: `--split final` and a July 2023 day (e.g. `--day 2023-07-25`).

## 9. Teach-back (in your own words)
- **What it does:**
- **Why this technology:**
- **What came out:**

## 10. Slide material
- **One figure:** architecture strip "HDFS (batch) → Spark → model → **MongoDB (serving)** → API / agents", with "98-cell risk map in 3 ms".
- **One sentence for the jury:** "HDFS keeps all the history for batch processing; MongoDB keeps only what the app asks for, indexed by date and by location, so the map of tomorrow's risk comes back in a few milliseconds."
