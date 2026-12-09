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
