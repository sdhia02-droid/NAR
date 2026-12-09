# S09: API (FastAPI)

| | |
|---|---|
| **Status** | ✅ Done on the final data: every endpoint answers in under 300 ms (95th percentile, in practice 5–59 ms), and live agent messages arrive on the WebSocket |
| **Date & time spent** | 2026-12-09 · planned 0.5h / actual ~0.75h |
| **Technologies** | FastAPI 0.166, uvicorn, pymongo, redis-py (asyncio), WebSocket, GeoJSON, OpenAPI (Swagger docs) |

## 1. Goal
One door between the stores (MongoDB, Redis) and the dashboard. The React app (S10) never talks to a database.

## 2. Why this technology / method
- **FastAPI**: typed parameters (`date: Date`) are checked for free (bad input → 422), the docs page `/docs` is generated automatically, and WebSockets are built in.
- **GeoJSON** output: the map library in S10 draws it directly (cells are squares, fires and patrols are points).
- **Read-only** (D46): the API only reads. Decisions are written by the agents, forecasts by the ML step.
- **Redis stream `nar:all`** (D47): each agent message is also copied to one shared stream, which the API reads. The agents' own inboxes stay untouched, so watching never disturbs the system.

## 3. What we did
1. [`api/main.py`](../../api/main.py): 10 endpoints + the WebSocket; `/` redirects to `/docs`.
2. [`agents/protocol.py`](../../agents/protocol.py): `send()` also writes to `nar:all`.
3. [`backtest/run_backtest.py`](../../backtest/run_backtest.py): results also stored in Mongo `backtest_results` (served by `/backtest`).
4. [`api/check_api.py`](../../api/check_api.py): checks each answer against Mongo or an independent computation, times 50 calls per endpoint, tests error codes, and runs the agents for one day (run `TEST`, then cleaned) while listening to the WebSocket.

| Endpoint | Returns |
|---|---|
| `GET /health` | Mongo status, active model, first/last forecast day |
| `GET /risk?date=` | 98 cells (GeoJSON squares) with risk, rank, class, observed fire, climatology |
| `GET /risk/dates` | first and last forecast day |
| `GET /cells/{id}/history?start=&end=` | risk of one cell over time + observed fires |
| `GET /fires?date=&days_before=&lat=&lon=&km=` | burning cells (points), optionally near a point (`$geoNear`), + active fire events |
| `GET /decisions?date=&strategy=` | the 13 units' positions (points) with status: patrolling / lent to another region / at base, + each region's plan |
| `GET /resources` | the 13 simulated units |
| `GET /messages?date=&conversation_id=&run=` | stored agent messages |
| `GET /backtest?label=` | the S08 results table |
| `WS /stream` | every new agent message, live |

## 4. Inputs → outputs
| Inputs | Outputs |
|---|---|
| Mongo `cells`, `risk_daily`, `fire_days`, `fire_events`, `resources`, `decisions`, `agent_messages`, `models`, `backtest_results`; Redis `nar:all` | JSON / GeoJSON over HTTP on port 8000; WebSocket messages |

## 5. Evidence (Done when)
Full output: [`docs/evidence/S09_api_check.txt`](../evidence/S09_api_check.txt) (day **2023-07-25**, final data, 50 calls per endpoint after one warm-up). `check_api.py` now derives the summer and the history window from `--day`, so the same check runs on any year. First run: 2022-08-12 on the dev data.

| Check | Result |
|---|---|
| 11 endpoints, 95th percentile < 300 ms | ✅ medians 5–32 ms, worst p95 59 ms (`/season`, 121 days aggregated) |
| Answers match the store | ✅ 98 cells sorted by risk; fires and messages = Mongo counts; near-fires = haversine scan; 13 units, 4 region plans; FIXED all at base |
| Bad input rejected | ✅ unknown day/cell → 404, bad strategy / only `lat` → 422 |
| `WS /stream` live | ✅ 18 messages pushed during a 1-day agent run = 18 stored in Mongo |
| Docs page | ✅ `http://localhost:8000/docs` lists all endpoints |

## 6. What it means (say it to the jury)
The whole system can now be read through one door. The map, the patrols and the agents' conversation reach the dashboard in about 10 ms, and agent messages appear live, as they are sent.

## 7. Problems & fixes
| Problem | Cause | Fix |
|---|---|---|
| WebSocket received 0 of 26 messages | Reading from `$` with a 1 s timeout: messages sent between two reads were skipped | Start from the newest id at connection, then always continue from the last id read |
| `/fires` failed once at 916 ms | One pause of Windows/Python; the same query takes 9 ms and uses its index (IXSCAN) | Untimed warm-up + 95th percentile, max still printed (D48) |
| `/` returned 404 | No root route | Redirect to `/docs` |

## 8. Decisions taken
D46 read-only API on Mongo · D47 `nar:all` stream for observers · D48 how latency is measured. See [`DECISIONS.md`](../DECISIONS.md).

## 9. How to re-run
```powershell
cd D:\NAR
python -X utf8 -m uvicorn main:app --app-dir api --port 8000
```
In a second terminal:
```powershell
python -X utf8 api\check_api.py --day 2022-08-12
```

## 10. Teach-back (in your own words)
- **What it does:**
- **Why this technology:**
- **What came out:**

## 11. Slide material
- **One figure:** a screenshot of `http://localhost:8000/docs` (the list of endpoints).
- **One sentence for the jury:** "One API serves the risk map, the fires, the patrol plan and the agents' live conversation, in about 10 milliseconds."
