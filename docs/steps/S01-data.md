# S01: Data acquisition

| | |
|---|---|
| **Status** | ✅ Done: weather 2020–2024 complete (98/98 cells, every hour), FIRMS done |
| **Date & time spent** | 2026-12-09 · planned 1.5h / actual: ~1h of work + unattended overnight download |
| **Technologies** | Python (requests, pandas, matplotlib), Open-Meteo archive API (ERA5), NASA FIRMS area API, geoBoundaries |

## 1. Goal
Get real, open data for north Tunisia 2020–2024: a grid of land cells, hourly weather for each cell, and every satellite fire detection, as plain TSV ready for HDFS.

## 2. Why this technology
Plain Python scripts calling public APIs are enough here: the volume is small (~0.4 GB) and the bottleneck is the providers' rate limits, not compute. TSV, not Parquet, at this stage because Hadoop Streaming (S03) reads text lines. Open-Meteo serves ERA5 instantly where the Copernicus CDS queue can take hours (D04).

## 3. What we did
1. Downloaded Tunisia's 24 governorate boundaries (geoBoundaries gbOpen ADM1, ODbL).
2. [`ingestion/build_grid.py`](../../ingestion/build_grid.py): 0.25° cells centred on ERA5 nodes over 8–11.25°E × 35–37.5°N; kept cells with ≥ 15 % of land in Tunisia (10×10 sub-sample) → **98 cells**, each tagged with its majority governorate.
3. [`ingestion/fetch_weather.py`](../../ingestion/fetch_weather.py): one request per cell-year, 10 hourly ERA5 variables, `timezone=GMT` (same clock as FIRMS). Paced to stay under Open-Meteo's free limits; waits automatically when a limit is hit; resumable (finished cell-years are skipped). Years ordered 2021→2024 then 2020 so the fallback period is complete first.
4. [`ingestion/fetch_firms.py`](../../ingestion/fetch_firms.py): VIIRS 375 m from S-NPP **and** NOAA-20 (two satellites → twice the overpasses), Standard Processing archive, 5-day windows over the bounding box, deduplicated.
5. [`ingestion/validate.py`](../../ingestion/validate.py): completeness and range checks → [`docs/data_catalogue.md`](../data_catalogue.md) + quick-look map.

## 4. Inputs → outputs
| Inputs | Outputs |
|---|---|
| geoBoundaries TUN ADM1 | `data/ref/grid.tsv` (98 rows) |
| Open-Meteo archive API | `data/raw/weather/<year>/<cell>.tsv`: 490 files (98 cells × 5 years), **4 297 104 hourly rows**, 319 MB |
| FIRMS area API | `data/raw/firms/firms_viirs.tsv`: **25 727 detections** (S-NPP 12 610, NOAA-20 13 117), 2.6 MB |

## 5. Evidence (Done when)
| Criterion | Result | Proof |
|---|---|---|
| Row counts = cells × hours | ✅ | 98 cells × 43 848 hours = 4 297 104 rows; every cell-year has 8 760 or 8 784 rows, 0 empty values (`docs/data_catalogue.md`) |
| No missing fire-season month | ✅ | every June–September 2020–2024 has detections; 2020: 6 795 · 2021: 7 220 · 2022: 5 312 · 2023: 3 815 · 2024: 2 585 |
| Sample checked on a map | ✅ | `presentation/fig_s01_map.png`: detections cluster in the Kroumirie/Mogods forests (Jendouba, Béja, Bizerte); 198 detections on 22–26 Jul 2023, the week of the big north-west fires |

## 6. Problems & fixes
| Problem | Cause | Fix |
|---|---|---|
| Weather can't be downloaded in one go | Open-Meteo free tier: 10 000 calls/day, and 1 cell-year counts as ~26 calls → ~12 700 calls needed | Paced background download that sleeps until the limit resets; runs overnight |
| 29 % of detections are not wildfires | FIRMS `type` 2 = static industrial source, 3 = offshore | Filter `type = 0` in the S03 MapReduce job (D18) |
| Many detections fall in Algeria | The bounding box crosses the border | Outside our cells, so dropped by the join; could feed a cross-border "fire nearby" feature |
| `validate.py` read the first cell as a header | `fire_events.py` downloaded the headerless HDFS copy of the grid over `data/ref/grid.tsv`, so the local grid lost its header and `load_hdfs.py` then skipped cell `c_3500_0825` for 2020, 2023 and 2024 | Restored the header; the HDFS copy now goes to `data/staging/`, and every reader of the local grid uses its header (found by the S03 per-year row count) |
| `ModuleNotFoundError: numpy` | `python -I` hides user-installed packages | `-I` only for scripts that read untrusted downloads from their own folder; our scripts live in `ingestion/` |

## 7. Decisions taken
D15 land mask = ≥ 15 % of the cell in Tunisia · D16 both VIIRS satellites, SP archive · D17 all times in UTC · D18 only `type = 0` detections become labels (29 % are industrial/offshore). See [`DECISIONS.md`](../DECISIONS.md).

## 8. How to re-run
```powershell
cd D:\NAR
python -X utf8 ingestion\build_grid.py
python -X utf8 ingestion\fetch_weather.py      # resumable, several hours because of rate limits
python -X utf8 ingestion\fetch_firms.py        # needs FIRMS_MAP_KEY in .env, ~20 min
python -X utf8 ingestion\validate.py
```

## 9. Teach-back (in your own words)
- **What it does:**
- **Why this technology:**
- **What came out:**

## 10. Slide material
- **One figure:** `presentation/fig_s01_map.png` (98 cells by governorate + every VIIRS detection 2020–2024)
- **One sentence for the jury:** "We rebuilt five years of hourly weather for 98 cells of north Tunisia, about 4.3 million records, and every satellite fire detection of the period, all from open data."
