# S11: Integration & hardening

| | |
|---|---|
| **Status** | ✅ Done: one-command start + smoke test; 3 cold starts in a row PASS with no manual fix; backup video recorded |
| **Date & time spent** | 2026-12-09 · planned 1h / actual ~1h |
| **Technologies** | PowerShell, Docker Compose, Python (httpx, pymongo, redis-py), Chrome DevTools protocol, ffmpeg |

## 1. Goal
A demo that never breaks on stage: start everything with one command, know in seconds whether it is ready, and have a fallback that tells the same story if it is not.

## 2. Why this technology
A PowerShell script is what the demo laptop (Windows) runs natively, with no extra tool to install; it drives Docker Compose, which already describes the six services (S00). The smoke test is Python because it reuses the agents' own connection code (`agents/protocol.py`), so it checks MongoDB and Redis exactly as the application reaches them. The backup video is recorded from the real dashboard by a script, so it can be re-recorded in two minutes after any change instead of being a hand-made screen capture.

## 3. What we did
1. [`scripts/smoke_test.py`](../../scripts/smoke_test.py): 6 checks: the 6 containers; HDFS paths (features, clean weather, models); MongoDB holds the **final** data (98 cells, risk from 2023, 4 NAR region plans on the demo day 25 July 2023, `summer2023` backtest, active model); Redis PING; 6 API endpoints answer 200 in under 300 ms and `/backtest` shows `summer2023`; dashboard page served. Prints one line per check, exits 1 on any failure.
2. [`scripts/start.ps1`](../../scripts/start.ps1): `docker compose up -d` → waits for MongoDB and Redis → **starts HDFS + YARN if the NameNode is not running** and waits for safe mode OFF → starts the API and the dashboard in minimised windows (skipped if already up) → smoke test → opens the dashboard. [`scripts/stop.ps1`](../../scripts/stop.ps1) stops the two servers and the containers (data kept).
3. Made [`api/check_api.py`](../../api/check_api.py) year-independent: the summer and the history window now follow `--day`, so the S09 check runs on 2023 as it did on 2022.
4. [`scripts/record_demo.py`](../../scripts/record_demo.py): headless Chrome opens the dashboard, holds 6 s on the opening day, jumps to 2 June, presses play and records until the replay ends; ffmpeg assembles the frames with their real timing → `presentation/demo_backup.mp4` (2 min 02 s, 5.6 MB, local only).
5. [`README.md`](../../README.md): what NAR is, the final results with the honest verdict, run-the-demo steps, rebuild-from-scratch commands, repository map.

## 4. Inputs → outputs
| Inputs | Outputs |
|---|---|
| the running stack (S00–S10) | `scripts/start.ps1`, `stop.ps1`, `smoke_test.py`, `record_demo.py`; `README.md`; `docs/evidence/S11_smoke_test.txt` |
| dashboard on summer 2023 | `presentation/demo_backup.mp4` (not in git), `presentation/fig_s10_dashboard.png` |

## 5. Evidence (Done when)
| Criterion | Result | Proof |
|---|---|---|
| Full demo runs 3 times in a row with no manual fix | ✅ | `stop.ps1` then `start.ps1`, three times: **SMOKE TEST PASS × 3**, 68 s / 75 s / 71 s from stopped containers (`docs/evidence/S11_smoke_test.txt`) |
| Smoke test catches a real fault | ✅ | first cold start: `FAIL HDFS a path is missing` (daemons down) → fixed in `start.ps1` |
| API check on the final data | ✅ | `check_api.py --day 2023-07-25`: API CHECK PASS (S09) |
| Backup video | ✅ | 25 Jul 2023 → 3 Jun → … → 22 Sep 2023, checked frame by frame |

## 6. Problems & fixes
| Problem | Cause | Fix |
|---|---|---|
| HDFS check failed after a cold start | Hadoop daemons are started by hand in the TP image, not by the container entrypoint | `start.ps1` runs `start-hadoop.sh` when `jps` shows no NameNode, then waits for safe mode OFF (D55) |
| Smoke test expected 1 decision per day | The agents store **one decision per region** (4 per day) | Check fixed to 4/4 |
| `check_api.py` failed outside 2022 | Season and history dates were written for summer 2022 | Derived from `--day` |
| The `*.mp4` backup is not in git | `.gitignore` excludes videos (size) | Re-recordable with one command; copy it to the presentation laptop (D56) |

## 7. Decisions taken
D55 one-command start includes HDFS, never formats · D56 backup video recorded by script, kept local. See [`DECISIONS.md`](../DECISIONS.md).

## 8. How to re-run
```powershell
powershell -ExecutionPolicy Bypass -File scripts\start.ps1
python -X utf8 scripts\smoke_test.py          # alone, any time
python -X utf8 api\check_api.py --day 2023-07-25
python -X utf8 scripts\record_demo.py http://127.0.0.1:5173 presentation\demo_backup.mp4
powershell -ExecutionPolicy Bypass -File scripts\stop.ps1
```

## 9. Teach-back (in your own words)
- **What it does:**
- **Why this technology:**
- **What came out:**

## 10. Slide material
- **One figure:** the smoke-test output (6 × OK, SMOKE TEST PASS).
- **One sentence for the jury:** "One command starts the whole platform and checks it in about 70 seconds; if anything fails on stage, the same demo is ready as a video."
