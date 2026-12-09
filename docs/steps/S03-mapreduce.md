# S03: MapReduce jobs

| | |
|---|---|
| **Status** | ✅ Done: the 4 jobs SUCCEEDED on 2020–2024 and match pandas (checked on July 2021, then July 2023) |
| **Date & time spent** | 2026-12-09 · planned 2.5h / actual ~1.5h |
| **Technologies** | Hadoop MapReduce 2.7.2 on YARN, Hadoop Streaming, Python 3.5 mappers/reducers, pandas (verification) |

## 1. Goal
Turn raw data (hourly weather, individual satellite detections) into clean daily tables per cell, in a distributed way, and compute the first baseline (fire climatology).

## 2. Why this technology
Every job here is one pass of "group by key, then aggregate": exactly what MapReduce does, and it scales linearly with the data (more blocks → more map tasks on more nodes). Hadoop Streaming lets us write the logic in Python. Iterative or multi-join work goes to Spark in S04 (D05/D06).

## 3. What we did
Four jobs, each `mapper.py` + `reducer.py` in [`mapreduce/`](../../mapreduce/), launched by [`run_job.sh`](../../mapreduce/run_job.sh), whole chain in [`run_all.sh`](../../mapreduce/run_all.sh).

| Job | Key → value | Output (HDFS) | Notes |
|---|---|---|---|
| **J3** persistent hot spots | `(spot ~1 km, year)` → date | `/nar/ref/persistent_sources` | spots active ≥ 10 distinct days in a year = industrial sources FIRMS missed |
| **J2** detections → cell-day | `(cell, date)` → `(1, frp, sat, night)` | `/nar/clean/fires_daily` | filters type/confidence/J3 mask; grid + mask joined **map-side** via `-files` |
| **J1** hourly → daily weather | `(cell, date)` → partial aggregate | `/nar/clean/weather_daily` | t max/min/mean, RH min/mean, wind max/mean, gusts, rain, soil moisture, VPD, ET0, hot-dry-windy hours |
| **J4** climatology (baseline 1) | `(cell, month)` → `(1, fire?)` | `/nar/clean/climatology` | **training years only** (no leakage); fire days joined map-side from J2 |

Method for each job: test locally inside the container (`cat | map | sort | reduce`, Python 3.5), then on YARN, then compare with an independent pandas computation ([`verify_pandas.py`](../../mapreduce/verify_pandas.py)).

**Combiner design:** mappers emit *mergeable partial aggregates* (counts, sums, max, min), so the same reducer code runs as combiner (`--combine`) and as reducer. Means are only computed at the very end (sum / count), because a "mean of means" would be wrong.

## 4. Inputs → outputs
| Inputs | Outputs |
|---|---|
| `/nar/raw/firms` (25 727 detections) | `/nar/ref/persistent_sources` (24 spot-years, 12 spots) |
| `/nar/raw/firms` + grid + J3 | `/nar/clean/fires_daily`: **3 460 fire cell-days** from 11 926 kept detections |
| `/nar/raw/weather/year=2020…2024` (4 297 104 hours) | `/nar/clean/weather_daily`: **179 046 rows = 98 cells × 1 827 days** |
| J1 + J2 | `/nar/clean/climatology`: 1 176 rows = 98 cells × 12 months |

What happened to the 25 727 detections (J2 counters):

| Kept | Industrial (type 2) | Outside grid (Algeria, sea) | Low confidence | Persistent source (J3) | Offshore (type 3) |
|---|---|---|---|---|---|
| **11 926** | 7 367 | ≈2 900 | 2 617 | 902 | 70 |

## 5. Evidence (Done when)
| Criterion | Result | Proof |
|---|---|---|
| Jobs SUCCEEDED in YARN | ✅ | `yarn application -list -appStates ALL` → all FINISHED / SUCCEEDED |
| J1 = pandas on one month | ✅ | July 2021, then July 2023 on the full run: 3 038 rows, same keys, max diff 0.0005 (display rounding) |
| J2 = pandas | ✅ | 3 460 rows, max diff 4.5e-13 |
| J4 = pandas | ✅ | 1 176 rows, max diff 4.9e-06 (climatology from 2020–2022) |
| Combiner comparison | ✅ | see below; identical output (same md5) |

| J1 | 2021 without combiner | 2021 with | 2020–2024 without | 2020–2024 with |
|---|---|---|---|---|
| Records shuffled to reducers | 858 480 | 35 771 (**24× fewer**) | 4 297 104 | 179 051 (**24× fewer**) |
| Bytes shuffled | 81.7 MB | 5.4 MB (**15× fewer**) | 408.7 MB | 27.3 MB (**15× fewer**) |
| Wall time | 35 s | 36 s | 92 s | **59 s** |

On one year (64 MB) job start-up dominates and the wall time does not move; on five years the saved shuffle already cuts it by a third. Network traffic is the bottleneck at the 40 GB design scale.

Full counters: [`docs/evidence/S03_mapreduce.txt`](../evidence/S03_mapreduce.txt).

## 6. Problems & fixes
| Problem | Cause | Fix |
|---|---|---|
| J2 crashed on "Béja" (local test) | Python 3.5 in the container reads files as ASCII | `open(..., encoding="utf-8")` |
| Cluster gave 5 044 rows instead of 4 033; same day split in 2 rows | The **combiner runs as a reducer**: Streaming re-parses its output with `stream.num.reduce.output.key.fields` (default 1), so the key lost the date and records were no longer sorted by date | `-D stream.num.reduce.output.key.fields=2` on every job; caught because we compared with the local result |
| One Tunis-suburb cell "burned" 23 days out of 31 in August | Industrial sites (Radès, a site near 36.68°N 9.92°E…) labelled as vegetation fires by FIRMS | New job **J3** finds spots burning ≥ 10 days/year; J2 drops them (902 detections, 573 false fire cell-days) |

## 7. Decisions taken
D21 combiner = reducer code on mergeable partials · D22 climatology on training years only · D23 persistent-source mask (J3) · D24 a fire day = ≥ 1 kept detection in the cell. See [`DECISIONS.md`](../DECISIONS.md).

## 8. How to re-run
```powershell
cd D:\NAR
docker exec nar-hadoop-master bash /root/nar/mapreduce/run_all.sh 2020,2021,2022
python -X utf8 mapreduce\verify_pandas.py --month 2023-07 --train 2020,2021,2022
```

## 9. Teach-back (in your own words)
- **What it does:**
- **Why this technology:**
- **What came out:**

## 10. Slide material
- **One figure:** funnel "25 727 detections → 11 926 real wildfire detections → 3 460 fire cell-days" + the combiner table.
- **One sentence for the jury:** "MapReduce turned 4.3 million hourly records and 25 000 satellite detections into clean daily tables, and the data checks we built into it removed industrial sites that would have taught the model that a power plant is a forest fire."
