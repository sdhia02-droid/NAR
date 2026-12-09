"""S06 - The queries the app will run, with timing, index used, and an independent cross-check.

Q1 risk map of one day         Q2 fires within 20 km of a point (with a haversine cross-check)
Q3 high-risk cells near each patrol base    Q4 history of one cell    Q5 fire events active on a day

Run: python -X utf8 serving/sample_queries.py --day 2022-08-12 --lat 36.725 --lon 9.182
"""
import argparse
import math
import os
import sys
import time
from datetime import datetime, timedelta, timezone

from pymongo import MongoClient

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "ingestion"))
from config import load_env  # noqa: E402


def timed(fn):
    t = time.perf_counter()
    out = fn()
    return out, 1000 * (time.perf_counter() - t)


def stages(plan):
    """Names of the stages in a winning plan (to show which index is used)."""
    out, todo = [], [plan]
    while todo:
        p = todo.pop()
        out.append(p.get("stage", "") + ("(" + p["indexName"] + ")" if "indexName" in p else ""))
        todo += [p[k] for k in ("inputStage",) if k in p] + p.get("inputStages", [])
    return " <- ".join(out)


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default="2022-08-12", help="target day of the risk map")
    ap.add_argument("--lat", type=float, default=36.725)  # Béja patrol base
    ap.add_argument("--lon", type=float, default=9.182)
    ap.add_argument("--km", type=float, default=20)
    a = ap.parse_args()
    env = load_env()
    db = MongoClient(env["MONGO_URI"])[env["MONGO_DB"]]
    day = datetime.fromisoformat(a.day).replace(tzinfo=timezone.utc)
    db.command("ping")  # open the connection first: timings below are query times, not connection set-up
    ok = True

    # Q1 ------------------------------------------------------------------
    q1 = {"target_date": day}
    docs, ms = timed(lambda: list(db.risk_daily.find(q1, {"_id": 0, "cell_id": 1, "risk": 1, "rank": 1,
                                                          "risk_class": 1, "governorate": 1, "observed_fire": 1})
                                  .sort("risk", -1)))
    plan = db.command("explain", {"find": "risk_daily", "filter": q1, "sort": {"risk": -1}},
                      verbosity="queryPlanner")["queryPlanner"]["winningPlan"]
    print("Q1 risk map for %s: %d cells in %.1f ms | plan %s" % (a.day, len(docs), ms, stages(plan)))
    for d in docs[:5]:
        print("   #%-2d %-12s %-10s risk %.3f  %s  fire that day: %d"
              % (d["rank"], d["cell_id"], d["governorate"], d["risk"], d["risk_class"], d["observed_fire"]))
    ok &= len(docs) == db.cells.count_documents({}) and "IXSCAN" in stages(plan)

    # Q2 ------------------------------------------------------------------
    lo, hi = day - timedelta(days=3), day + timedelta(days=3)
    pipe = [{"$geoNear": {"near": {"type": "Point", "coordinates": [a.lon, a.lat]}, "distanceField": "dist_m",
                          "maxDistance": a.km * 1000, "spherical": True, "key": "location",
                          "query": {"date": {"$gte": lo, "$lte": hi}}}},
            {"$project": {"_id": 0, "cell_id": 1, "date": 1, "n_det": 1, "frp_sum": 1, "event_id": 1,
                          "km": {"$round": [{"$divide": ["$dist_m", 1000]}, 1]}}}]
    near, ms = timed(lambda: list(db.fire_days.aggregate(pipe)))
    print("\nQ2 fire cell-days within %g km of (%.3f, %.3f), %s..%s: %d in %.1f ms"
          % (a.km, a.lat, a.lon, lo.date(), hi.date(), len(near), ms))
    for d in near[:6]:
        print("   %s %s  %5.1f km  %3d detections  %s" % (d["date"].date(), d["cell_id"], d["km"], d["n_det"], d["event_id"]))
    # cross-check: scan every fire day of the window in Python with the haversine formula
    brute = {(d["cell_id"], d["date"]) for d in db.fire_days.find({"date": {"$gte": lo, "$lte": hi}})
             if haversine_km(a.lat, a.lon, d["location"]["coordinates"][1], d["location"]["coordinates"][0]) <= a.km}
    same = brute == {(d["cell_id"], d["date"]) for d in near}
    print("   cross-check with a full scan + haversine: %s (%d found)" % ("same set" if same else "DIFFERENT", len(brute)))
    ok &= same

    # Q3 ------------------------------------------------------------------
    def per_base():
        out = []
        for u in db.resources.find({}, {"base_name": 1, "region": 1, "base": 1}).sort("_id"):
            if any(o["base"] == u["base_name"] for o in out):
                continue
            hits = list(db.risk_daily.aggregate([
                {"$geoNear": {"near": u["base"], "distanceField": "d", "maxDistance": 30000, "spherical": True,
                              "key": "location", "query": {"target_date": day, "risk_class": "high"}}},
                {"$project": {"cell_id": 1}}]))
            out.append({"base": u["base_name"], "region": u["region"], "high_cells_30km": len(hits)})
        return out
    bases, ms = timed(per_base)
    print("\nQ3 'high' risk cells within 30 km of each patrol base (%d bases, %.1f ms):" % (len(bases), ms))
    print("   " + " | ".join("%s %d" % (b["base"], b["high_cells_30km"]) for b in bases))

    # Q4 ------------------------------------------------------------------
    cell = docs[0]["cell_id"]
    hist, ms = timed(lambda: list(db.risk_daily.find({"cell_id": cell, "target_date": {"$gte": day - timedelta(days=13),
                                                                                       "$lte": day}},
                                                     {"_id": 0, "target_date": 1, "risk": 1}).sort("target_date", 1)))
    print("\nQ4 last 14 days of %s: %d docs in %.1f ms: %s" % (cell, len(hist), ms,
          " ".join("%.2f" % h["risk"] for h in hist)))
    ok &= len(hist) == 14

    # Q5 ------------------------------------------------------------------
    act, ms = timed(lambda: list(db.fire_events.find({"start": {"$lte": day}, "end": {"$gte": day}})
                                 .sort("frp_sum", -1)))
    print("\nQ5 fire events active on %s: %d in %.1f ms" % (a.day, len(act), ms))
    for e in act[:3]:
        print("   %s %s..%s  %d cells  FRP %.0f MW  %s" % (e["_id"], e["start"].date(), e["end"].date(),
                                                         e["n_cells"], e["frp_sum"], e["governorate"]))
    print("\nSAMPLE QUERIES", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
