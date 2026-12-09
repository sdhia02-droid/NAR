"""S06 - Load the serving store (MongoDB): what the agents, the API and the dashboard read.

Collections
  cells          grid reference: centre point + square polygon (GeoJSON)          [2dsphere]
  risk_daily     one doc per cell x target day: risk, rank of the day, class, scores [target_date], [cell_id,target_date], [2dsphere]
  fire_events    grouped fires (S05): dates, size, FRP, centroid                     [start], [2dsphere]
  fire_days      one doc per burning cell-day, with its event                        [date], [2dsphere]
  resources      SIMULATED patrol units at real towns                                [region], [2dsphere]
  models         model metadata (features, split, metrics, versions)
  agent_messages empty, schema-validated (filled by the agents in S07)              [conversation_id, ts], [ts]
  decisions      empty, schema-validated (filled in S07/S08)                         [date, region]

Idempotent: the data collections are rebuilt; agent_messages/decisions are kept unless --reset-agents.
Run: python -X utf8 serving/load_mongo.py --split dev
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

import pandas as pd
from pymongo import ASCENDING, DESCENDING, GEOSPHERE, IndexModel, MongoClient

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "ingestion"))
from config import load_env  # noqa: E402

DATA = os.path.join(ROOT, "data")
HALF = 0.125  # half a cell, degrees
HIGH, ELEVATED = 0.10, 0.30  # share of cells per day: top 10 % = high, next 20 % = elevated
DRIVERS = ["days_since_rain", "vpd_max", "wind_max", "t_max", "t_max_anom", "rh_min", "fire_7d", "nb_fire_3d"]


def utc(d):
    d = pd.Timestamp(d)
    return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)


def point(lon, lat):
    return {"type": "Point", "coordinates": [round(float(lon), 4), round(float(lat), 4)]}


def square(lon, lat):
    w, e, s, n = lon - HALF, lon + HALF, lat - HALF, lat + HALF
    return {"type": "Polygon", "coordinates": [[[w, s], [e, s], [e, n], [w, n], [w, s]]]}


def rebuild(db, name, docs, indexes):
    db.drop_collection(name)
    if docs:
        db[name].insert_many(docs, ordered=False)
    if indexes:
        db[name].create_indexes(indexes)
    return db[name].count_documents({})


MESSAGE_SCHEMA = {"$jsonSchema": {
    "bsonType": "object",
    "required": ["ts", "sender", "receiver", "performative", "conversation_id", "content"],
    "properties": {
        "ts": {"bsonType": "date"}, "sim_date": {"bsonType": ["date", "null"]},
        "sender": {"bsonType": "string"}, "receiver": {"bsonType": "string"},
        "performative": {"enum": ["inform", "request", "cfp", "propose", "accept", "reject", "failure"]},
        "conversation_id": {"bsonType": "string"}, "content": {"bsonType": "object"}}}}
DECISION_SCHEMA = {"$jsonSchema": {
    "bsonType": "object",
    "required": ["date", "region", "strategy", "assignments"],
    "properties": {"date": {"bsonType": "date"}, "region": {"bsonType": "string"},
                   "strategy": {"bsonType": "string"}, "assignments": {"bsonType": "array"}}}}


def ensure_agent_collections(db, reset):
    for name, schema, idx in (
            ("agent_messages", MESSAGE_SCHEMA, [IndexModel([("conversation_id", ASCENDING), ("ts", ASCENDING)]),
                                                IndexModel([("ts", ASCENDING)]),
                                                IndexModel([("sim_date", ASCENDING)])]),
            ("decisions", DECISION_SCHEMA, [IndexModel([("date", ASCENDING), ("region", ASCENDING)]),
                                            IndexModel([("strategy", ASCENDING), ("date", ASCENDING)])])):
        if reset:
            db.drop_collection(name)
        if name in db.list_collection_names():
            db.command("collMod", name, validator=schema, validationLevel="strict")
        else:
            db.create_collection(name, validator=schema)
        db[name].create_indexes(idx)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="final")
    ap.add_argument("--reset-agents", action="store_true")
    a = ap.parse_args()
    env = load_env()
    db = MongoClient(env["MONGO_URI"], serverSelectionTimeoutMS=5000)[env["MONGO_DB"]]

    grid = pd.read_csv(os.path.join(DATA, "ref", "grid.tsv"), sep="\t", header=None,
                       names=["cell_id", "lat", "lon", "governorate", "land_frac"])
    cells = [{"_id": r.cell_id, "governorate": r.governorate, "land_frac": float(r.land_frac),
              "lat": float(r.lat), "lon": float(r.lon), "centre": point(r.lon, r.lat), "geometry": square(r.lon, r.lat)}
             for r in grid.itertuples()]
    n_cells = rebuild(db, "cells", cells, [IndexModel([("centre", GEOSPHERE)]), IndexModel([("governorate", ASCENDING)])])

    # ---- risk_daily
    p = pd.read_parquet(os.path.join(DATA, "outputs", "predictions_%s.parquet" % a.split))
    p["rank"] = p.groupby("date")["risk"].rank(ascending=False, method="first").astype(int)
    n_day = p.groupby("date")["cell_id"].transform("size")
    p["risk_class"] = "low"
    p.loc[p["rank"] <= (ELEVATED * n_day).round(), "risk_class"] = "elevated"
    p.loc[p["rank"] <= (HIGH * n_day).round(), "risk_class"] = "high"
    score_cols = [c for c in p.columns if c.startswith("score_")]
    # drivers shown by the dashboard (S10): weather and fire features of day J, i.e. what the model saw
    feats = pd.read_parquet(os.path.join(DATA, "features", "daily"), columns=["cell_id", "date"] + DRIVERS)
    feats["date"] = pd.to_datetime(feats["date"])
    p["date"] = pd.to_datetime(p["date"])
    p = p.merge(feats, on=["cell_id", "date"], how="left", validate="one_to_one")
    assert p[DRIVERS[0]].notna().all(), "features missing for some predictions"
    risk = [{"_id": "%s|%s" % (r.cell_id, pd.Timestamp(r.target_date).date()),
             "cell_id": r.cell_id, "date": utc(r.date), "target_date": utc(r.target_date),
             "risk": round(float(r.risk), 6), "rank": int(r.rank), "risk_class": r.risk_class,
             "observed_fire": int(r.label), "governorate": r.governorate, "location": point(r.lon, r.lat),
             "scores": {c[6:]: round(float(getattr(r, c)), 6) for c in score_cols},
             "drivers": {d: (None if pd.isna(getattr(r, d)) else round(float(getattr(r, d)), 2)) for d in DRIVERS}}
            for r in p.itertuples()]
    n_risk = rebuild(db, "risk_daily", risk, [
        IndexModel([("target_date", ASCENDING), ("risk", DESCENDING)]),
        IndexModel([("cell_id", ASCENDING), ("target_date", ASCENDING)], unique=True),
        IndexModel([("date", ASCENDING)]),
        IndexModel([("location", GEOSPHERE)])])

    # ---- fire_events and fire_days
    ev = pd.read_csv(os.path.join(DATA, "outputs", "fire_events.csv"))
    events = [{"_id": r.event_id, "start": utc(r.start), "end": utc(r.end), "duration_days": int(r.duration_days),
               "n_cells": int(r.n_cells), "n_cell_days": int(r.n_cell_days), "n_det": int(r.n_det),
               "frp_sum": float(r.frp_sum), "frp_max": float(r.frp_max), "governorate": r.governorate,
               "centroid": point(r.lon, r.lat), "cells": r.cells.split(",")} for r in ev.itertuples()]
    n_ev = rebuild(db, "fire_events", events, [IndexModel([("start", ASCENDING)]), IndexModel([("end", ASCENDING)]),
                                               IndexModel([("centroid", GEOSPHERE)])])

    fd = pd.read_csv(os.path.join(DATA, "clean", "fires_daily.tsv"), sep="\t", header=None,
                     names=["cell_id", "date", "n_det", "frp_sum", "frp_max", "n_snpp", "n_noaa20", "n_night"])
    fd = fd.merge(grid, on="cell_id")
    owner = {}
    for r in ev.itertuples():
        for c in r.cells.split(","):
            for d in pd.date_range(r.start, r.end):
                owner[(c, d.strftime("%Y-%m-%d"))] = r.event_id
    days = [{"_id": "%s|%s" % (r.cell_id, r.date), "cell_id": r.cell_id, "date": utc(r.date),
             "n_det": int(r.n_det), "frp_sum": float(r.frp_sum), "frp_max": float(r.frp_max),
             "governorate": r.governorate, "event_id": owner.get((r.cell_id, r.date)),
             "location": point(r.lon, r.lat)} for r in fd.itertuples()]
    unmatched = sum(d["event_id"] is None for d in days)
    n_days = rebuild(db, "fire_days", days, [IndexModel([("date", ASCENDING)]), IndexModel([("event_id", ASCENDING)]),
                                             IndexModel([("location", GEOSPHERE)])])

    # ---- resources (simulated)
    with open(os.path.join(ROOT, "serving", "resources.json"), encoding="utf-8") as f:
        res = json.load(f)
    units = []
    for b in res["bases"]:
        for k in range(b["units"]):
            uid = "P-%s-%d" % ("".join(ch for ch in b["base"] if ch.isalpha())[:4].upper(), k + 1)
            units.append({"_id": uid, "type": "patrol", "region": b["region"], "base_name": b["base"],
                          "base": point(b["lon"], b["lat"]), "position": point(b["lon"], b["lat"]),
                          "status": "available", "simulated": True})
    n_units = rebuild(db, "resources", units, [IndexModel([("region", ASCENDING)]), IndexModel([("position", GEOSPHERE)])])

    # ---- models
    with open(os.path.join(DATA, "models", "lightgbm_%s.json" % a.split), encoding="utf-8") as f:
        meta = json.load(f)
    meta.update(_id="lightgbm_%s" % a.split, active=True, loaded_at=datetime.now(timezone.utc))
    db.models.update_many({}, {"$set": {"active": False}})
    db.models.replace_one({"_id": meta["_id"]}, meta, upsert=True)

    ensure_agent_collections(db, a.reset_agents)

    print("cells %d | risk_daily %d | fire_events %d | fire_days %d (no event: %d) | resources %d | models %d"
          % (n_cells, n_risk, n_ev, n_days, unmatched, n_units, db.models.count_documents({})))
    print("risk_daily period %s -> %s" % (p.target_date.min().date(), p.target_date.max().date()))
    assert unmatched == 0, "every fire cell-day must belong to an event"
    assert n_risk == len(p) and n_days == len(fd)


if __name__ == "__main__":
    main()
