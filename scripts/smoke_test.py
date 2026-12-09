"""S11 - Smoke test: is everything the demo needs up and holding the final data?

Checks, in order: the 6 Docker containers, HDFS (features and model in place), MongoDB (final split loaded,
summer decisions and backtest stored), Redis, the API (main endpoints answer in time) and the dashboard
(page served). Prints one line per check and exits 1 if any fails. Takes a few seconds.

Run: python -X utf8 scripts/smoke_test.py            (after scripts/start.ps1, or with the API and dashboard up)
"""
import os
import subprocess
import sys
import time

import httpx

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "agents"))
from protocol import connect, to_date  # noqa: E402

API = os.environ.get("NAR_API", "http://127.0.0.1:8000")
DASH = os.environ.get("NAR_DASHBOARD", "http://127.0.0.1:5173")
CONTAINERS = ["nar-hadoop-master", "nar-hadoop-slave1", "nar-hadoop-slave2", "nar-spark", "nar-mongo", "nar-redis"]
DEMO_DAY = "2023-07-25"  # Jendouba fire of 24-26 July 2023, used in the live demo

results = []


def check(name, fn):
    t = time.perf_counter()
    try:
        ok, detail = fn()
    except Exception as e:  # a check that crashes is a failed check, with the reason shown
        ok, detail = False, "%s: %s" % (type(e).__name__, str(e)[:120])
    results.append(ok)
    print("%-4s %-34s %-60s %5.0f ms" % ("OK" if ok else "FAIL", name, detail, 1000 * (time.perf_counter() - t)))


def containers():
    out = subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True, timeout=20).stdout
    up = set(out.split())
    missing = [c for c in CONTAINERS if c not in up]
    return not missing, "all 6 running" if not missing else "not running: " + ", ".join(missing)


def hdfs():
    paths = ["/nar/features/daily", "/nar/clean/weather_daily", "/nar/models"]
    cmd = " && ".join("hdfs dfs -test -e " + p for p in paths)
    r = subprocess.run(["docker", "exec", "nar-hadoop-master", "bash", "-c", cmd], capture_output=True, timeout=60)
    return r.returncode == 0, "features, clean weather and models present" if r.returncode == 0 else "a path is missing"


def mongo():
    _, db = connect()
    n_cells = db.cells.count_documents({})
    first = db.risk_daily.find_one(sort=[("target_date", 1)])["target_date"].date().isoformat()
    n_dec = db.decisions.count_documents({"strategy": "NAR", "date": to_date(DEMO_DAY)})
    labels = sorted(db.backtest_results.distinct("label"))
    model = db.models.find_one({"active": True}, {"_id": 1})
    ok = n_cells == 98 and first.startswith("2023") and n_dec == 4 and "summer2023" in labels and model is not None
    return ok, "98 cells=%s, risk from %s, NAR plans on %s=%d/4, backtest %s, model %s" % (
        n_cells == 98, first, DEMO_DAY, n_dec, "summer2023" in labels, model and model["_id"])


def redis():
    r, _ = connect()
    return bool(r.ping()), "PING answered"


def api():
    paths = ["/health", "/risk?date=" + DEMO_DAY, "/season?start=2023-06-02&end=2023-09-30",
             "/decisions?date=" + DEMO_DAY, "/messages?date=" + DEMO_DAY, "/backtest"]
    slow, bad = [], []
    with httpx.Client(base_url=API, timeout=10) as c:
        for p in paths:
            c.get(p)  # warm-up
            t = time.perf_counter()
            resp = c.get(p)
            ms = 1000 * (time.perf_counter() - t)
            if resp.status_code != 200:
                bad.append("%s -> %d" % (p, resp.status_code))
            elif ms > 300:
                slow.append("%s %.0f ms" % (p, ms))
        label = c.get("/backtest").json().get("label")
    ok = not bad and not slow and label == "summer2023"
    return ok, "%d endpoints OK, backtest shown = %s" % (len(paths), label) if ok else "; ".join(bad + slow) or label


def dashboard():
    resp = httpx.get(DASH, timeout=10)
    ok = resp.status_code == 200 and 'id="root"' in resp.text
    return ok, "page served (%d)" % resp.status_code


def main():
    print("NAR smoke test  (API %s, dashboard %s)\n" % (API, DASH))
    check("Docker containers", containers)
    check("HDFS", hdfs)
    check("MongoDB (final data)", mongo)
    check("Redis", redis)
    check("API", api)
    check("Dashboard", dashboard)
    print("\nSMOKE TEST", "PASS" if all(results) else "FAIL (%d of %d)" % (results.count(False), len(results)))
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
