# S04: Spark features & labels

| | |
|---|---|
| **Status** | ✅ Done: full run on 2020–2024 (climatology from 2020–2022), no nulls, leakage test PASS, manual check PASS |
| **Date & time spent** | 2026-12-09 · planned 2h / actual ~1.5h |
| **Technologies** | Spark 3.5.3 (PySpark DataFrames, window functions), Parquet, pandas (checks), matplotlib |

## 1. Goal
Build the modelling table: one row per cell × day D with ~40 features known at the end of D, and the label "the cell burns on D+1".

## 2. Why this technology
The features are chained transformations (joins with neighbours and normals, rolling windows over 7/30/90/365 days per cell, a "lead" for the label). In MapReduce each would be a separate job writing to disk; Spark plans them as one job and keeps intermediate data in memory. Spark runs in local mode (8 cores) and reads/writes HDFS; at the 40 GB design scale the same code runs on a cluster unchanged.

## 3. What we did
1. [`spark/features.py`](../../spark/features.py): reads the S03 tables from HDFS, builds the complete cell-day frame (weather for every day, fires joined in), then:
   - **windows on an integer day number** (`rangeBetween`), so a missing day can never shift a window;
   - neighbour activity via a self-join of the grid (8 neighbours, 0.25° apart);
   - anomalies against **training-years** normals per cell and month;
   - label = fire on D+1, checked to really be the next calendar day;
   - drops rows with less than 90 days of history (so every window is complete) and the last day (no D+1).
2. Output: Parquet `/nar/features/daily`, partitioned by `year`. Dictionary: [`docs/feature_dictionary.md`](../feature_dictionary.md).
3. [`spark/checks/test_no_leakage.py`](../../spark/checks/test_no_leakage.py): truncation test + **mutant** (a deliberate one-day leak must make it fail).
4. [`spark/checks/check_features_manual.py`](../../spark/checks/check_features_manual.py): 11 features recomputed in plain pandas on 300 random rows.
5. [`spark/s04_figures.py`](../../spark/s04_figures.py): seasonality, top cells, drought vs fire.

## 4. Inputs → outputs
| Inputs | Outputs |
|---|---|
| `/nar/clean/weather_daily`, `/nar/clean/fires_daily`, `/nar/ref/grid` | `/nar/features/daily` (Parquet): **170 226 rows** (98 cells, 30 Mar 2020 → 30 Dec 2024), **3 412 positives (2.0 %)**; per year 763 · 771 · 826 · 547 · 505 fire-next-day labels (2020 starts after the 90-day warm-up) |
| | `presentation/fig_s04_seasonality.png`, `fig_s04_top_cells.png`, `fig_s04_drought.png` |

## 5. Evidence (Done when)
| Criterion | Result | Proof |
|---|---|---|
| No nulls in features | ✅ | `NULLS none` in the job report |
| No feature uses information after D | ✅ | truncation at 2023-07-20: 118 384 rows up to the cut, **0 features changed**; mutant (tomorrow's t_max) → **FAIL, 98 changes** as expected (first check: 2021-08-15 on the 2021 run) |
| Label = fire on D+1 | ✅ | 0 of 170 226 labels differ from the fire table |
| Features computed correctly | ✅ | 11 features recomputed in pandas on 300 random rows: all OK |

## 6. Problems & fixes
| Problem | Cause | Fix |
|---|---|---|
| First version of the leakage test could not see a **one-day** leak | It compared rows strictly before the cut | Compare up to the cut day included, without requiring its label; null-safe comparison |
| First mutant passed the test | The leak was computed *before* truncation, so it was baked into the input | Inject the leak *inside* the pipeline (test-only hook), as a real bug would be |
| `fire_365d` differed from pandas (3 vs 4) | Fires cover 2020–2024 but weather (hence the frame) only 2021 for now | Check limited to the weather period; with all years loaded both agree. Limitation: `fire_365d` is partial during the first year |
| Drought curve not monotonic (peak at 50–60 dry days, drop after 100) | Longest-dry cells are the southern steppes: little vegetation to burn | Neutral figure title; location features (`lat`, `lon`, `fire_365d`) let the model separate climate from fuel |

## 7. Decisions taken
D25 J4 climatology is a baseline, not a feature · D26 windows on day numbers + 90-day history rule · D27 calendar features describe the target day D+1. See [`DECISIONS.md`](../DECISIONS.md).

## 8. How to re-run
```powershell
cd D:\NAR
docker exec nar-spark /opt/spark/bin/spark-submit --master "local[8]" --driver-memory 3g /opt/nar/spark/features.py --train-years 2020,2021,2022
docker exec nar-spark /opt/spark/bin/spark-submit --master "local[8]" --driver-memory 3g /opt/nar/spark/checks/test_no_leakage.py --cut 2023-07-20 --train-years 2020,2021,2022
docker exec nar-spark /opt/spark/bin/spark-submit --master "local[8]" --driver-memory 3g /opt/nar/spark/checks/test_no_leakage.py --cut 2023-07-20 --train-years 2020,2021,2022 --inject-leak
docker exec nar-spark /opt/spark/bin/spark-submit --master "local[4]" --driver-memory 3g /opt/nar/spark/checks/check_features_manual.py --n 300 --train-years 2020,2021,2022
python -X utf8 spark\s04_figures.py
```

## 9. Teach-back (in your own words)
- **What it does:**
- **Why this technology:**
- **What came out:**

## 10. Slide material
- **One figure:** `presentation/fig_s04_seasonality.png` (fire risk by month) or the leakage test PASS/FAIL pair.
- **One sentence for the jury:** "Each row describes what we know about a cell at the end of a day; we proved no feature peeks at tomorrow by deleting the future and checking nothing changes, and by showing the test catches a deliberate one-day leak."
