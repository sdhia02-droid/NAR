# Decision log

One line per important choice: what we decided, why, and what we gave up. Add to it at the end of each step.

| # | Date | Decision | Why | Trade-off / alternative rejected |
|---|---|---|---|---|
| D01 | 2026-11-27 | Project = **NAR**, wildfire risk & response | Real problem in Tunisia, clean labels (satellite fire detections), every technology has a real job | Water/drought had more impact but labels are weak; taxis were safer but less original |
| D02 | 2026-11-27 | Differentiate through **decisions**, not only prediction | The usual student project is the UCI Algerian fires CSV + a Random Forest | More work on agents and the backtest |
| D03 | 2026-11-27 | **2-day hackathon** scope: north Tunisia, 0.25° grid, 2020–2024 | Time available | About 1 GB of data instead of 40 GB; the architecture is still sized for the full scale |
| D04 | 2026-11-27 | Weather from **Open-Meteo** (ERA5), fires from the **FIRMS API** | Instant access, no queue | Copernicus CDS has the native ERA5-Land files but its queue can take hours |
| D05 | 2026-11-27 | **MapReduce** for raw → clean (one pass, per-key aggregation) | That's what MapReduce does best | Not used for iterative work or ML |
| D06 | 2026-11-27 | **Spark** for features (windows, joins, neighbours) | Chained, iterative transformations | Needs a version check against Hadoop 2.7 |
| D07 | 2026-11-27 | **Temporal split**: train 2020–2022, test summer 2023 + 2024 | Avoids leakage, same logic as the subject split in the CK+ notebook | Less training data than a random split |
| D08 | 2026-11-27 | **MongoDB** = operational serving store (risk maps, fire events, agent messages, decisions, resources, model registry) | Nested documents of varying shape + `2dsphere` geo queries | Not used for raw data or features; replaces DuckDB in the API |
| D09 | 2026-11-27 | **Redis Streams** = live message bus between agents | Millisecond pub/sub between independent processes | One more container |
| D10 | 2026-11-27 | Dashboard in **React** (Vite, Tailwind, MapLibre + deck.gl, Framer Motion) | Futuristic animated map and transitions | Streamlit would be faster to build but can't animate like this |
| D11 | 2026-12-09 | Project lives in **`D:\NAR`** | C: had only ~11 GB free; Docker's disk is already on D: | Creating the folder needed admin rights once |
| D12 | 2026-12-09 | **Spark 3.5.3 in its own container** (`spark:3.5.3-python3`), not the image's Spark | The Hadoop image ships Spark 2.2.0 + Python 3.5: no pandas UDFs, no modern PySpark | One more image (~1 GB); Python pinned to 3.8-compatible libs (pandas 2.0.3, pyarrow 14) |
| D13 | 2026-12-09 | Spark acts as `HADOOP_USER_NAME=root` on HDFS | HDFS zones are created by root on hadoop-master | Acceptable on a single-user dev cluster, not in production (there: Kerberos/ACLs) |
| D14 | 2026-12-09 | Separate `nar-*` stack (own network `nar`, NameNode UI on **9870**) | Doesn't collide with the TP containers; host port 50070 is reserved on this Windows | Two HDFS clusters exist on the machine (only one should run at a time) |
| D15 | 2026-12-09 | Grid = 98 cells of 0.25° centred on ERA5 nodes, kept if ≥ 15 % land in Tunisia | Each cell gets exactly one reanalysis series; coastal forest cells are kept | Cells along the coast mix land and sea weather |
| D16 | 2026-12-09 | Fires = VIIRS 375 m from **S-NPP + NOAA-20**, Standard Processing archive | Two satellites = twice the overpasses; SP is the science-quality version | MODIS (1 km) not used: coarser, adds little |
| D17 | 2026-12-09 | All timestamps in **UTC** | FIRMS is UTC; weather requested with `timezone=GMT`, so no conversion bugs in joins | Local day boundaries are shifted by 1 h (negligible at daily scale) |
| D18 | 2026-12-09 | Keep only FIRMS `type = 0` (vegetation fire) as labels (applied in S03) | 29 % of detections are static industrial sources (type 2) or offshore (type 3) and would be false fires | Requires the SP archive, which carries the `type` field |
| D19 | 2026-12-09 | HDFS files have **no header**; column names in a `_schema.tsv` beside them | Mappers never need to detect/skip a header line; Hadoop ignores `_` files | Schema lives apart from the data (Parquet will fix that from S04 on) |
| D20 | 2026-12-09 | Weather merged into **one file per year**, partitioned `year=YYYY` | Avoids the small-files problem (490 × 650 KB → 5 × 64 MB) | One map task per year at most unless HDFS splits a larger file |
| D21 | 2026-12-09 | Mappers emit **mergeable partial aggregates**; the reducer code doubles as combiner | A combiner must give the same result in any order: sums/counts/max/min do, means do not | Wider intermediate records (18 fields for J1) |
| D22 | 2026-12-09 | Climatology baseline computed on **training years only** | Using 2023–2024 would leak the test answer into the baseline | Fewer years behind each monthly frequency |
| D23 | 2026-12-09 | **Persistent-source mask** (J3): ~1 km spots active ≥ 10 distinct days in a year are excluded | FIRMS type 0 still contains industrial sites (Radès, …) that "burn" 100+ days a year | A genuine multi-week fire in one pixel would be lost (not observed in the data) |
| D24 | 2026-12-09 | A **fire day** = at least one kept detection in the cell that UTC day | Simple, reproducible label | Ignores fire size; FRP kept as a column for later |
| D25 | 2026-12-09 | J4 climatology is **baseline 1, not a feature** | On training years it contains the label itself (target-encoding leak) | `fire_365d` gives the "this cell burns" signal legitimately |
| D26 | 2026-12-09 | Windows on an **integer day number** (`rangeBetween`), rows need **90 days of history** | A missing day can never shift a window; every window is complete | First 90 days of the data are not modelled (January–March 2020, outside fire season) |
| D27 | 2026-12-09 | Calendar features (`doy`, `dow`, `is_weekend`) describe the **target day D+1** | They are known in advance; human-caused fires follow the week | - |
| D28 | 2026-12-09 | Provisional **dev split** (train 2021 · valid Jan–May 2022 · test Jun–Dec 2022) while 2023–2024 weather downloads | Lets S05 be built and checked now; same logic as D07 shifted one year | Numbers are provisional; the final split (D07) reruns with one command |
| D29 | 2026-12-09 | Fire events = touching cells (8-neighbourhood) on **consecutive days** | Allowing a 1-day gap chained a whole season into one 48-day, 46-cell "event" | Two fires that touch on consecutive days are merged |
| D30 | 2026-12-09 | Baseline 2 = **hot-dry-windy index** `vpd_max × wind_max` (Srock et al. 2018) | A published weather-only rule, no training needed | Not a probability: no Brier score |
| D31 | 2026-12-09 | The served model is chosen on **validation**, never on test; test is scored once | Choosing on test would overstate the result | On dev, logistic regression is slightly ahead on test but LightGBM is best on validation |
| D32 | 2026-12-09 | Report a **new-ignitions** metric (no fire in the cell in the last 7 days) | Top features are fire persistence; this shows the model also anticipates fires that have not started | - |
| D33 | 2026-12-09 | Two collections added to the plan: **`cells`** (grid polygons) and **`fire_days`** (one doc per burning cell-day) | The map needs cell shapes; the backtest counts fires per cell-day, not per event | 8 collections instead of 6 |
| D34 | 2026-12-09 | Risk classes are **relative per day**: top 10 % `high`, next 20 % `elevated`, rest `low` | Matches the operational question (which cells to watch today) and recall@10 % | A calm day still has "high" cells; the absolute `risk` is stored too |
| D35 | 2026-12-09 | Patrol units are **simulated** (13 units at 9 real towns of the 4 northwest governorates), flagged `simulated: true` | No public data on civil-protection resources | To be stated on the slides |
| D36 | 2026-12-09 | Natural `_id` (`cell_id|date`, `event_id`), dates as UTC `Date`, loader rebuilds data collections | Re-running the loader never duplicates; date range queries use indexes | Agent collections are kept unless `--reset-agents` |
| D37 | 2026-12-09 | **One Redis stream per agent inbox**, read with a consumer group, XACK after handling; every message also stored in MongoDB | Messages to a stopped agent wait for it; full audit trail | Replay of a message interrupted by a crash (XPENDING) is not automated |
| D38 | 2026-12-09 | A region patrols cells that are **`high` and risk ≥ 5 %**, riskiest first, nearest unit, **≤ 80 km** from its base | Relative classes alone would send patrols on calm days; 80 km ≈ 1 h drive | Far cells (e.g. east Bizerte from El Kef) can stay uncovered |
| D39 | 2026-12-09 | **Contract-Net** between regions: proposed units are reserved; 3 s deadline; nearest offers win; manager waits for `inform done` | Classic decentralised protocol; reservation prevents promising a unit twice | Greedy (not optimal) assignment |
| D40 | 2026-12-09 | If Data Quality reports a problem, the Forecaster uses the **J4 climatology** and labels it `climatology_fallback` | The system keeps working without the model; the degraded mode is visible | - |
