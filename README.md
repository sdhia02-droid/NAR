# NAR: North Africa wildfire Risk & response

Next-day wildfire risk for north-western Tunisia (98 cells of 0.25°, Bizerte · Béja · Jendouba · Le Kef), and a
team of software agents that move 13 patrol units towards the riskiest areas each day. Built in a 2-day
hackathon (ISIMA Mahdia, licence 3) on real data: hourly ERA5-Land weather (Open-Meteo) and NASA FIRMS VIIRS
fire detections, 2020–2024.

**One job per technology:** HDFS stores, MapReduce cleans and aggregates, Spark builds the features, LightGBM
predicts, MongoDB serves, Redis Streams carries the agents' negotiation (Contract-Net), FastAPI exposes it, and a
React dashboard replays a summer.

![Dashboard replaying summer 2023](presentation/fig_s10_dashboard.png)

## Results (final split: train 2020–2022, test June 2023 → December 2024)

| Question | Answer on unseen data | Baseline |
|---|---|---|
| Watching only the 10 % riskiest cells each day, what share of next-day fires is caught? | **41.8 %** (LightGBM) | 35.3 % historical fire map · 8.0 % hot-dry-windy index |
| Same, for new ignitions only (no fire in the cell the week before) | **34.2 %** | 28.1 % historical fire map |
| Summer 2023 replay, 13 patrols: fires with a patrol within 20 km | **65 %** (agents + model) | 47 % fixed bases (**+19 pts, proven**) · 59 % agents + historical map (+6 pts, **not proven**: 95 % interval −3 to +15) |

The success rule for the patrols was written down before summer 2023 was looked at (D45): beat both baselines with
a 95 % interval above zero. **It is not met**: NAR clearly beats fixed bases, but its edge over agents guided by the
historical fire map is not proven on one summer, and the prevention mode does not beat it on new ignitions.

Full reasoning, evidence and limits for each step are in [`docs/steps/`](docs/steps/); every design choice is in
[`docs/DECISIONS.md`](docs/DECISIONS.md); the plan and status board are in [`docs/ROADMAP.md`](docs/ROADMAP.md).

## Run the demo (data already loaded)

Needs Docker Desktop, Python 3.12+ and Node 20+.

1. Copy `.env.example` to `.env` and fill in `FIRMS_MAP_KEY` (only needed to download fires again).
   `.env` holds the keys and is never committed.
2. Install the host dependencies once:

   ```powershell
   pip install -r requirements.txt
   ```

3. Start everything and run the smoke test:

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\start.ps1
   ```

   It starts the Docker stack, waits for MongoDB and Redis, starts the API (http://127.0.0.1:8000/docs) and the
   dashboard (http://127.0.0.1:5173), runs [`scripts/smoke_test.py`](scripts/smoke_test.py) and opens the
   dashboard if every check passes.

4. Stop with `scripts\stop.ps1` (containers and data are kept).

**If the live demo fails on stage:** play `presentation/demo_backup.mp4` (kept locally, not in git; re-record it with
`python -X utf8 scripts\record_demo.py http://127.0.0.1:5173 presentation\demo_backup.mp4`),
or show [`presentation/fig_s10_dashboard.png`](presentation/fig_s10_dashboard.png). The demo script is in
[`presentation/demo_script.md`](presentation/demo_script.md).

## Rebuild the data from scratch

Each line is one roadmap step; the step doc says what it checks and how long it takes.

```powershell
# S00 platform (first time only)
docker compose up -d
docker exec nar-hadoop-master bash -c "hdfs namenode -format -nonInteractive -force && ./start-hadoop.sh"
docker exec nar-hadoop-master bash -c "hdfs dfs -mkdir -p /nar/raw /nar/ref /nar/clean /nar/features /nar/models /nar/outputs"

# S01 data (weather download is resumable and takes hours because of the API rate limit)
python -X utf8 ingestion\build_grid.py
python -X utf8 ingestion\fetch_weather.py
python -X utf8 ingestion\fetch_firms.py
python -X utf8 ingestion\validate.py

# S02 HDFS, S03 MapReduce (4 jobs + pandas cross-check)
python -X utf8 ingestion\load_hdfs.py
docker exec nar-hadoop-master bash /root/nar/mapreduce/run_all.sh 2020,2021,2022
python -X utf8 mapreduce\verify_pandas.py --month 2023-07 --train 2020,2021,2022

# S04 Spark features + leakage test
docker exec nar-spark /opt/spark/bin/spark-submit --master "local[8]" --driver-memory 3g /opt/nar/spark/features.py --train-years 2020,2021,2022
docker exec nar-spark /opt/spark/bin/spark-submit --master "local[8]" --driver-memory 3g /opt/nar/spark/checks/test_no_leakage.py --cut 2023-07-20 --train-years 2020,2021,2022

# S05 model, S06 MongoDB
cd ml; python -X utf8 train.py --split final; python -X utf8 fire_events.py; cd ..
python -X utf8 serving\load_mongo.py --split final

# S07-S08 agents and backtest of summer 2023 (also stores the decisions the dashboard replays)
python -X utf8 backtest\run_backtest.py --start 2023-06-01 --end 2023-09-30 --label summer2023 --strategies CLIMATOLOGY,NAR,PREVENT3

# S09 API check (API running)
python -X utf8 api\check_api.py --day 2023-07-25
```

## Repository map

| Folder | What it holds | Step |
|---|---|---|
| `ingestion/` | grid, weather and FIRMS download, validation, HDFS load | S01–S02 |
| `mapreduce/` | 4 Hadoop Streaming jobs (Python mappers/reducers) + pandas cross-check | S03 |
| `spark/` | feature table (PySpark) and its leakage and manual checks | S04 |
| `ml/` | training, metrics, fire events, figures | S05 |
| `serving/` | MongoDB loader and sample geo queries | S06 |
| `agents/` | Redis Streams agents (regions, units, coordinator) | S07 |
| `backtest/` | strategies compared on a past summer | S08 |
| `api/` | FastAPI service and its check | S09 |
| `dashboard/` | React + MapLibre + deck.gl dashboard | S10 |
| `scripts/` | start, stop, smoke test, backup-video recorder | S11 |
| `presentation/` | slides (`NAR_presentation.pptx`, 11, ends on « Merci »; `NAR_annexes.pptx` for questions), dashboard captures, figures, demo script, jury Q&A, rejected theme variants | S12 |

Data sources: Open-Meteo historical weather API (ERA5-Land, CC BY 4.0), NASA FIRMS VIIRS (S-NPP, NOAA-20),
geoBoundaries (ODbL). Details and sizes: [`docs/data_catalogue.md`](docs/data_catalogue.md).
