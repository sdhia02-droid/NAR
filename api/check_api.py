"""S09 - Check the running API: every endpoint answers correctly and in under 300 ms; the WebSocket
pushes the agents' messages live.

Needs the API running on --base (default http://127.0.0.1:8000).
Run: python -X utf8 api/check_api.py --day 2023-07-25
"""
import argparse
import asyncio
import json
import os
import statistics
import subprocess
import sys
import time

import httpx
import websockets

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "agents"))
from datetime import timedelta  # noqa: E402

from protocol import connect, haversine_km, to_date  # noqa: E402

BUDGET_MS = 300


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8000")
    ap.add_argument("--day", default="2023-07-25")
    ap.add_argument("--n", type=int, default=50, help="timed requests per endpoint (pass = p95 < 300 ms)")
    a = ap.parse_args()
    _, db = connect()
    d = a.day
    y = d[:4]
    s0, s1 = y + "-06-02", y + "-09-30"  # the replayed summer of that year (first forecast day = June 2)
    h0 = (to_date(d) - timedelta(days=11)).date().isoformat()
    n_units = db.resources.count_documents({})
    n_msgs = db.agent_messages.count_documents({"run": "NAR", "sim_date": to_date(d)})
    n_fires_day = db.fire_days.count_documents({"date": to_date(d)})
    season_fires = db.risk_daily.count_documents({"target_date": {"$gte": to_date(s0),
                                                                  "$lte": to_date(s1)}, "observed_fire": 1})
    lo = to_date(d) - timedelta(days=3)
    near_expected = {(f["cell_id"], f["date"].date().isoformat())
                     for f in db.fire_days.find({"date": {"$gte": lo, "$lte": to_date(d)}})
                     if haversine_km(36.725, 9.182, f["location"]["coordinates"][1],
                                     f["location"]["coordinates"][0]) <= 20}

    checks = [  # (path, check on the JSON, what it checks)
        ("/health", lambda j: j["mongo"] and j["cells"] == 98, "Mongo up, 98 cells"),
        ("/risk?date=" + d, lambda j: j["n"] == 98 and "days_since_rain" in j["features"][0]["properties"]["drivers"] and all(
            j["features"][k]["properties"]["risk"] >= j["features"][k + 1]["properties"]["risk"] for k in range(97)),
         "98 cells, sorted by risk"),
        ("/risk/dates", lambda j: j["first"] <= d <= j["last"], "day inside the range"),
        ("/season?start=%s&end=%s" % (s0, s1), lambda j: len(j["days"]) == 121 and sum(x["fires"] for x in j["days"])
         == season_fires and all(x["fires_in_high"] <= x["fires"] for x in j["days"]), "121 days, fires = Mongo"),
        ("/cells/c_3675_0925/history?start=%s&end=%s" % (h0, d), lambda j: len(j["history"]) == 12, "12 days"),
        ("/fires?date=" + d, lambda j: j["n"] == n_fires_day, "%d fire cell-days (as in Mongo)" % n_fires_day),
        ("/fires?date=%s&days_before=3&lat=36.725&lon=9.182&km=20" % d,
         lambda j: {(f["properties"]["cell_id"], f["properties"]["date"]) for f in j["features"]} == near_expected,
         "= haversine scan (%d)" % len(near_expected)),
        ("/decisions?date=" + d, lambda j: len(j["features"]) == n_units and len(j["regions"]) == 4,
         "%d units, 4 regions" % n_units),
        ("/decisions?date=%s&strategy=FIXED" % d,
         lambda j: all(f["properties"]["status"] == "at base" for f in j["features"]), "all at base"),
        ("/resources", lambda j: len(j) == n_units, "%d units" % n_units),
        ("/messages?date=" + d, lambda j: j["n"] == n_msgs, "%d messages (as in Mongo)" % n_msgs),
        ("/backtest", lambda j: len(j["rows"]) >= 6, "results table"),
    ]
    errors = [("/risk?date=1999-01-01", 404), ("/decisions?date=%s&strategy=XYZ" % d, 422),
              ("/fires?date=%s&lat=36.7" % d, 422), ("/cells/nope/history", 404)]

    ok = True
    with httpx.Client(base_url=a.base, timeout=10) as c:
        c.get("/health")  # warm-up: first call opens the connections
        print("%-62s %7s %7s %7s  %s" % ("endpoint", "median", "p95", "max", "check"))
        for path, test, what in checks:
            times, j = [], None
            c.get(path)  # untimed warm-up of this endpoint
            for _ in range(a.n):
                t = time.perf_counter()
                resp = c.get(path)
                times.append(1000 * (time.perf_counter() - t))
                resp.raise_for_status()
                j = resp.json()
            p95 = statistics.quantiles(times, n=20)[-1]
            good = test(j) and p95 < BUDGET_MS
            ok &= good
            print("%-62s %5.1f ms %5.1f ms %5.1f ms  %s %s" % (path[:62], statistics.median(times), p95, max(times),
                                                               "OK " if good else "FAIL", what))
        for path, code in errors:
            got = c.get(path).status_code
            ok &= got == code
            print("%-62s  status %d (expected %d) %s" % (path, got, code, "OK" if got == code else "FAIL"))

    # WebSocket: connect, then let the agents replay one day (run TEST), count what arrives live
    async def ws_check():
        url = a.base.replace("http", "ws") + "/stream"
        got = []
        async with websockets.connect(url) as ws:
            await asyncio.sleep(0.3)
            t0 = time.perf_counter()
            proc = await asyncio.create_subprocess_exec(
                sys.executable, "-X", "utf8", os.path.join(ROOT, "agents", "launch.py"), "--start", d, "--days", "1",
                "--reset", "--run", "TEST", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            async def reader():
                while True:
                    got.append((time.perf_counter() - t0, json.loads(await ws.recv())))
            task = asyncio.create_task(reader())
            await proc.wait()          # agents start (~5 s), replay the day, stop
            await asyncio.sleep(1.0)   # let the last messages arrive
            task.cancel()
        return got

    got = asyncio.run(ws_check())
    stored = db.agent_messages.count_documents({"run": "TEST"})
    test_msgs = [m for _, m in got if m.get("run") == "TEST"]
    good = len(test_msgs) == stored > 0
    ok &= good
    print("\nWS /stream: %d messages pushed live during a 1-day agent run, %d stored in Mongo: %s"
          % (len(test_msgs), stored, "OK" if good else "FAIL"))
    if test_msgs:
        print("   first: %s -> %s %s | last: %s -> %s %s" % (
            test_msgs[0]["sender"], test_msgs[0]["receiver"], test_msgs[0]["performative"],
            test_msgs[-1]["sender"], test_msgs[-1]["receiver"], test_msgs[-1]["content"].get("type")))
    db.agent_messages.delete_many({"run": "TEST"}), db.decisions.delete_many({"strategy": "TEST"})
    print("\nAPI CHECK", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
