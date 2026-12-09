"""S08 - Backtest: do the NAR decisions put patrols closer to the fires that actually happened?

Strategies (same 13 simulated units, same 4 regions):
  A FIXED        every unit stays at its base
  B CLIMATOLOGY  the S07 agents, same rules, fed with the J4 climatology instead of the model
  C NAR          the S07 agents fed with the model forecasts
B and C differ ONLY in the risk they perceive, so B -> C measures what the model adds;
A -> B measures what moving the patrols at all adds.

Each day, a unit is at the centre of the cell it was sent to, or at its base if not sent.
For every fire cell-day in the 4 regions, MongoDB $geoNear finds the nearest unit of that strategy
that day: % of fires within 20 km, mean distance. 95 % intervals: bootstrap over days.

Run: python -X utf8 backtest/run_backtest.py --start 2022-06-02 --end 2022-09-30 --label summer2022
"""
import argparse
import os
import subprocess
import sys
from datetime import timedelta

import numpy as np
import pandas as pd
from pymongo import ASCENDING, GEOSPHERE, IndexModel

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "agents"))
from protocol import REGIONS, connect, haversine_km, to_date  # noqa: E402

COVER_KM = 20
STRATEGIES = ["FIXED", "CLIMATOLOGY", "NAR"]  # replaced by --strategies


def run_agents(run, start, days):
    print("running the agents for %s (%d days)..." % (run, days), flush=True)
    out = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "agents", "launch.py"), "--start", start,
                          "--days", str(days), "--reset", "--run", run, "--timeout", "3600"],
                         capture_output=True, text=True, encoding="utf-8")
    if out.returncode:
        sys.exit("agents failed for %s:\n%s" % (run, out.stdout[-2000:] + out.stderr[-2000:]))
    lines = out.stdout.splitlines()
    bad = [x for x in lines if "[verifier]" in x and ": OK |" not in x]
    print("   %s" % lines[1])
    if bad:
        sys.exit("verifier found problems:\n" + "\n".join(bad))


def positions(db, days, start, end):
    """One doc per strategy x day x unit: where the unit is."""
    units = list(db.resources.find({}, {"region": 1, "base": 1}))
    cells = {c["_id"]: c["centre"] for c in db.cells.find()}
    docs = []
    for s in STRATEGIES:
        plans = {} if s == "FIXED" else {
            (d["date"].replace(tzinfo=None), a["unit_id"]): a["cell_id"]  # pymongo returns naive UTC
            for d in db.decisions.find({"strategy": s, "date": {"$gte": start, "$lte": end}}) for a in d["assignments"]}
        for day in days:
            for u in units:
                cell = plans.get((day.replace(tzinfo=None), u["_id"]))
                docs.append({"strategy": s, "date": day, "unit_id": u["_id"], "region": u["region"],
                             "moved": cell is not None, "location": cells[cell] if cell else u["base"]})
    db.drop_collection("patrol_positions")
    db.patrol_positions.insert_many([dict(d) for d in docs])
    db.patrol_positions.create_indexes([IndexModel([("location", GEOSPHERE)]),
                                        IndexModel([("strategy", ASCENDING), ("date", ASCENDING)])])
    pos = pd.DataFrame(docs)
    pos["date"] = pd.to_datetime(pos.date).dt.tz_localize(None)
    moved = pos[pos.moved].groupby("strategy").size()
    assert moved.get("FIXED", 0) == 0 and moved.get("CLIMATOLOGY", 0) > 0 and moved.get("NAR", 0) > 0, moved
    return pos


def score(db, start, end):
    fires = list(db.fire_days.find({"date": {"$gte": start, "$lte": end}, "governorate": {"$in": REGIONS}}))
    rows = []
    for f in fires:
        for s in STRATEGIES:
            near = next(db.patrol_positions.aggregate([
                {"$geoNear": {"near": f["location"], "distanceField": "m", "spherical": True,
                              "query": {"strategy": s, "date": f["date"]}}},
                {"$limit": 1}]))
            rows.append({"strategy": s, "date": f["date"], "cell_id": f["cell_id"], "governorate": f["governorate"],
                         "frp": f["frp_sum"], "unit_id": near["unit_id"], "km": near["m"] / 1000,
                         "lat": f["location"]["coordinates"][1], "lon": f["location"]["coordinates"][0],
                         "u_lat": near["location"]["coordinates"][1], "u_lon": near["location"]["coordinates"][0]})
    return pd.DataFrame(rows)


def bootstrap(df, fn, n=2000, seed=0):
    """95 % interval of fn(sample) when resampling whole days (fires of one day are not independent)."""
    days = df.date.unique()
    groups = {d: g for d, g in df.groupby("date")}
    rng = np.random.default_rng(seed)
    vals = [fn(pd.concat([groups[d] for d in rng.choice(days, len(days))])) for _ in range(n)]
    return np.percentile(vals, [2.5, 97.5])


def new_ignition(db, r):
    """True for a fire cell-day whose cell had no fire in the 7 previous days."""
    fd = {(f["cell_id"], f["date"]) for f in db.fire_days.find({}, {"cell_id": 1, "date": 1})}
    return [not any((c, pd.Timestamp(d).to_pydatetime() - timedelta(days=k)) in fd for k in range(1, 8))
            for c, d in zip(r.cell_id, r.date)]


def summarise(r, pos, days, subset):
    cov = lambda d: 100 * (d.km <= COVER_KM).mean()  # noqa: E731
    res = []
    for s in STRATEGIES:
        d = r[r.strategy == s]
        lo, hi = bootstrap(d, cov)
        res.append({"fires": subset, "strategy": s, "n": len(d), "covered_20km_pct": cov(d), "ci95_low": lo,
                    "ci95_high": hi, "mean_km": d.km.mean(), "median_km": d.km.median(),
                    "units_moved_per_day": pos[(pos.strategy == s) & pos.moved].shape[0] / len(days)})
    res = pd.DataFrame(res)
    paired = r.pivot_table(index=["date", "cell_id"], columns="strategy", values="km").reset_index()
    for s in STRATEGIES[1:]:
        for b in [x for x in ("FIXED", "CLIMATOLOGY") if x != s]:
            g = (paired[s] <= COVER_KM).astype(int) - (paired[b] <= COVER_KM).astype(int)
            lo, hi = bootstrap(paired.assign(g=g), lambda d: 100 * d.g.mean())
            res.loc[res.strategy == s, "vs_%s" % b] = "%+.1f [%.1f, %.1f]" % (100 * g.mean(), lo, hi)
    return res


def main():
    global STRATEGIES
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--strategies", default="CLIMATOLOGY,NAR",
                    help="agent strategies to compare with FIXED (CLIMATOLOGY, NAR, PREVENT1, PREVENT3)")
    ap.add_argument("--skip-agents", action="store_true", help="reuse the decisions already in MongoDB")
    a = ap.parse_args()
    runs = a.strategies.split(",")
    STRATEGIES = ["FIXED"] + runs
    _, db = connect()
    start, end = to_date(a.start), to_date(a.end)
    days = [start + timedelta(days=k) for k in range((end - start).days + 1)]

    if not a.skip_agents:
        for run in runs:
            run_agents(run, a.start, len(days))
    for s in runs:
        n = db.decisions.count_documents({"strategy": s, "date": {"$gte": start, "$lte": end}})
        assert n == len(days) * len(REGIONS), "%s: %d decisions for %d days" % (s, n, len(days))

    pos = positions(db, days, start, end)
    r = score(db, start, end)
    # cross-check the $geoNear distances with a full haversine scan
    check = r.sample(min(200, len(r)), random_state=1)
    worst = 0.0
    for x in check.itertuples():
        p = pos[(pos.strategy == x.strategy) & (pos.date == x.date)]
        best = min(haversine_km(x.lat, x.lon, q["coordinates"][1], q["coordinates"][0]) for q in p.location)
        worst = max(worst, abs(best - x.km))
    print("cross-check on %d fires: max |geoNear - haversine| = %.3f km" % (len(check), worst))
    assert worst < 0.5

    r["new_ignition"] = new_ignition(db, r)
    res = pd.concat([summarise(r, pos, days, "all"), summarise(r[r.new_ignition], pos, days, "new_ignitions")])

    out = os.path.join(ROOT, "data", "outputs")
    res.to_csv(os.path.join(out, "s08_results_%s.csv" % a.label), index=False)
    db.backtest_results.delete_many({"label": a.label})  # served by the API (S09)
    db.backtest_results.insert_many([dict({k: (None if pd.isna(v) else v) for k, v in row.items()}, label=a.label,
                                          start=a.start, end=a.end, days=len(days)) for row in res.to_dict("records")])
    r.to_csv(os.path.join(out, "s08_fire_distances_%s.csv" % a.label), index=False)
    pd.set_option("display.width", 200)
    n_fires = len(r) // len(STRATEGIES)
    print("\nBacktest %s -> %s (%d days), fires in %s: %d fire cell-days, of which %d new ignitions\n"
          % (a.start, a.end, len(days), ", ".join(REGIONS), n_fires, r.new_ignition.sum() // len(STRATEGIES)))
    print(res.to_string(index=False, float_format=lambda v: "%.1f" % v))
    by_month = r.assign(month=r.date.dt.strftime("%Y-%m"), cov=r.km <= COVER_KM).pivot_table(
        index="month", columns="strategy", values="cov", aggfunc="mean")[STRATEGIES] * 100
    print("\n% of fires covered within 20 km, by month:\n" + by_month.round(1).to_string())


if __name__ == "__main__":
    main()
