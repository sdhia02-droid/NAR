# S07: Multi-agent system

| | |
|---|---|
| **Status** | ✅ Done: Done when met on Aug 2022 (dev), then rerun on the final predictions: 122 days of summer 2023 without intervention, 83 Contract-Nets |
| **Date & time spent** | 2026-12-09 · planned 3h / actual ~1.5h |
| **Technologies** | Redis 7 Streams + consumer groups (redis-py 8.2), MongoDB (audit trail, decisions), Python processes, FIPA-ACL-style messages, Contract-Net protocol |

## 1. Goal
Independent agents that perceive (data, forecasts), decide (where to patrol), negotiate (lend patrols between regions) and verify (check plans against reality), each in its own process, talking only through messages.

## 2. Why this technology
- **Separate processes + message bus**: no agent calls another one's code; they only exchange messages. One agent can crash, be restarted or be replaced without touching the others: the property that makes a *multi-agent* system rather than a program with functions.
- **Redis Streams**: an append-only log per inbox, with **consumer groups** and acknowledgements. Unlike plain pub/sub, a message sent while the receiver is down is not lost: it waits in the stream.
- **Contract-Net** (Smith, 1980): the classic negotiation protocol: a manager announces a task (call for proposals), contractors bid or refuse, the manager awards the best bids, the winners confirm. It needs no central planner: each region keeps control of its own units.
- **MongoDB** keeps every message (audit trail, the dashboard's "agent conversation" panel) and every decision.

## 3. What we did
| File | Role |
|---|---|
| [`agents/protocol.py`](../../agents/protocol.py) | message format, `Bus` (send = XADD to the receiver's stream + insert in Mongo; receive = XREADGROUP; XACK after handling) |
| [`agents/agents.py`](../../agents/agents.py) | the 5 agent types (8 agents) |
| [`agents/run.py`](../../agents/run.py) | starts **one** agent in its process |
| [`agents/launch.py`](../../agents/launch.py) | starts the 8 processes, waits until all listen, starts the Clock, stops everything if one crashes |
| [`agents/trace.py`](../../agents/trace.py) | prints a conversation from MongoDB, message by message |

**The agents**
| Agent | Perceives | Decides / does |
|---|---|---|
| Clock | – | replays the days one by one; waits for the Verifier's report (60 s timeout → `failure`, next day) |
| Data Quality | `risk_daily` for day T | 98 forecasts present, risk in [0, 1] → `data_ok` or `data_issue` |
| Forecaster | data status, forecasts | sends each region the risk of its cells; **falls back to climatology** if the data is bad |
| Region ×4 (Jendouba, Béja, Bizerte, El Kef) | its cells' risk, its units | patrols cells that are `high` **and** risk ≥ 5 %, riskiest first, nearest own unit (≤ 80 km). If cells remain: **Contract-Net manager**. Answers others' calls as **contractor** |
| Verifier | the 4 plans, fires of day T | no unit used twice, units exist, counts lent/uncovered, fires with a patrol within 20 km → report to Clock |

**Message schema** (stored in `agent_messages`, enforced by a JSON-schema validator)
```json
{"msg_id": "3f9c0a1b2c4d", "ts": "2026-12-09T18:58:41.120+00:00", "sim_date": "2022-08-12",
 "sender": "region:Bizerte", "receiver": "region:Jendouba", "performative": "cfp",
 "conversation_id": "cn-2022-08-12-Bizerte", "in_reply_to": null,
 "content": {"type": "patrol_request", "region": "Bizerte", "cells": [{"cell_id": "c_3700_0925", "risk": 0.14, "...": "..."}], "deadline_s": 3}}
```
Performatives: `inform`, `request`, `cfp`, `propose`, `accept`, `reject`, `failure`.

**One simulated day (sequence diagram)**
```mermaid
sequenceDiagram
    participant C as Clock
    participant DQ as Data Quality
    participant F as Forecaster
    participant BZ as Region Bizerte
    participant JE as Region Jendouba
    participant BE as Region Béja / El Kef
    participant V as Verifier
    C->>DQ: request check(T)
    DQ->>F: inform data_ok / data_issue
    F->>BZ: inform risk(T) of its cells
    F->>JE: inform risk(T)
    F->>BE: inform risk(T)
    Note over BZ: 4 high-risk cells, 3 units: 1 uncovered
    BZ->>JE: cfp (cell, deadline 3 s)
    BZ->>BE: cfp
    JE-->>BZ: propose (P-TABA-1, 44 km)
    BE-->>BZ: reject (no spare unit within 80 km)
    BZ->>JE: accept (P-TABA-1)
    JE-->>BZ: inform done
    JE->>V: inform plan
    BE->>V: inform plan
    BZ->>V: inform plan (incl. borrowed unit)
    V->>C: inform day_done (report)
```

## 4. Inputs → outputs
| Inputs | Outputs |
|---|---|
| Mongo `risk_daily`, `cells`, `resources`, `fire_days`; `data/clean/climatology.tsv` (fallback) | Mongo `agent_messages` (190 messages for 10 days), `decisions` (one per region-day), `resources` positions/status; logs in `data/outputs/agents/` |

## 5. Evidence (Done when)
Full output: [`docs/evidence/S07_agents_run.txt`](../evidence/S07_agents_run.txt), trace: [`docs/evidence/S07_contract_net_trace.txt`](../evidence/S07_contract_net_trace.txt).

| Criterion | Result | Proof |
|---|---|---|
| 8 agents in separate processes | ✅ 8 PIDs, all exit code 0 | launcher output |
| 10 simulated days without intervention | ✅ 5–14 Aug 2022 in **8.7 s**, Verifier `OK` (consistent) every day | `S07_agents_run.txt` |
| One reallocation traced message by message | ✅ `cn-2022-08-12-Bizerte`: 8 messages, cfp → propose/reject → accept → done in about 25 ms; stored decision shows `P-TABA-1 LENT by Jendouba` | `S07_contract_net_trace.txt` |
| Reallocations happen when needed | ✅ 7 Contract-Nets awarded, 10 units lent over 10 days (always to Bizerte: 8 cells, 3 units) | `trace.py` |
| Degraded mode | ✅ 2022-06-01 has no forecast: Data Quality `data_issue` → Forecaster uses climatology, labelled `climatology_fallback` down to the Verifier | same file |
| Deterministic | ✅ two full runs gave identical reports | rerun |

Messages over the 12 days: 141 inform, 27 cfp, 20 reject, 12 propose, 12 request, 7 accept.

**Rerun on the final predictions (summer 2023)**, through the S08 backtest: the agents ran 1 June → 30 September 2023
(122 days) once per strategy, every process exiting with code 0. Run NAR: **83 Contract-Nets** lent units, mostly
between Bizerte and Béja. Example the day the Jendouba fire started, `cn-2023-07-24-Beja`: Béja calls for one
cell, three regions bid (34, 50 and 79 km), the nearest (P-SEJN-1 from Bizerte) is awarded in 23 ms
([`docs/evidence/S07_contract_net_trace_2023.txt`](../evidence/S07_contract_net_trace_2023.txt)).

## 6. Problems & fixes
| Problem | Cause | Fix |
|---|---|---|
| First run hung for 10 minutes | Regions crashed at start (`self.cn` set only when a day starts); the launcher waited for the global timeout | Initialised in the constructor; launcher now stops everything as soon as one agent crashes |
| A call for proposals could arrive before the contractor's own forecast | Forecaster sends to the 4 regions one after the other: a fast region can call a slow one | Contractor buffers the cfp and answers after placing its own units (it must know its spare units first) |
| Two managers could be promised the same unit | Two cfps at the same time | A proposed unit is **reserved** until accept/reject |
| Docstring claimed crashed messages are replayed | With `XREADGROUP ">"` a message interrupted by a crash stays pending but is not re-read | Docstring corrected; replay from XPENDING is not automated (limitation) |
| Only 8 of 26 fires (Aug 5–14) had a patrol within 20 km | Patrol = one cell per unit; fires are scattered, many outside "high" cells | That is what S08 measures against the other strategies |

## 7. Decisions taken
D37 one stream per inbox + consumer groups · D38 patrol rule (high + ≥ 5 %, ≤ 80 km) · D39 Contract-Net with reservations and 3 s deadline · D40 climatology fallback. See [`DECISIONS.md`](../DECISIONS.md).

## 8. How to re-run
```powershell
cd D:\NAR\agents
python -X utf8 launch.py --start 2022-08-05 --days 10 --reset
python -X utf8 trace.py
python -X utf8 trace.py cn-2022-08-12-Bizerte
python -X utf8 trace.py day-2022-08-12
```
One agent by hand (e.g. to show a restart): `python -X utf8 run.py region:Bizerte`.

## 9. Teach-back (in your own words)
- **What it does:**
- **Why this technology:**
- **What came out:**

## 10. Slide material
- **One figure:** the sequence diagram above, next to the real trace of 12 August 2022.
- **One sentence for the jury:** "No central planner: each region places its own patrols, and when it has more fire-risk cells than units it negotiates with its neighbours. Every message is stored, so each reallocation can be explained step by step."
