"""S09 - NAR API: the one door between the serving store (MongoDB, Redis) and the dashboard.

  GET  /health                        store status, active model, available dates
  GET  /risk?date=YYYY-MM-DD          risk map of a target day (GeoJSON: cell squares + risk, rank, class)
  GET  /risk/dates                    first and last day with a forecast
  GET  /season?start=&end=            per day: observed fire cell-days and how many the model ranked high
  GET  /cells/{cell_id}/history       risk of one cell over a period (+ observed fires)
  GET  /fires?date=&lat=&lon=&km=     burning cells of a day (GeoJSON points), optionally near a point; active events
  GET  /decisions?date=&strategy=     patrol plan of a day: unit positions (GeoJSON) + per-region decisions
  GET  /resources                     the patrol units (simulated)
  GET  /messages?date=&conversation_id=&run=   stored agent messages
  GET  /backtest?label=               S08 results table
  WS   /stream                        live agent messages (Redis stream nar:all)

Run:  python -X utf8 -m uvicorn main:app --app-dir api --port 8000
Docs: http://localhost:8000/docs
"""
import asyncio
import json
import os
import sys
from datetime import date as Date
from datetime import datetime, timedelta, timezone
from typing import Optional

import redis.asyncio as aioredis
from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pymongo import MongoClient

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "ingestion"))
from config import load_env  # noqa: E402

ENV = load_env()
db = MongoClient(ENV["MONGO_URI"], serverSelectionTimeoutMS=3000, tz_aware=True)[ENV["MONGO_DB"]]
ALL_STREAM = "nar:all"
STRATEGIES = {"FIXED", "CLIMATOLOGY", "NAR", "PREVENT1", "PREVENT3"}

app = FastAPI(title="NAR API", version="1.0",
              description="North Africa wildfire Risk & response: forecasts, fires, patrol decisions, agent messages.")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["GET"], allow_headers=["*"])  # the React dev server (S10)

_cells = {}


def cells():
    """Grid cells, read once (98 static documents)."""
    if not _cells:
        _cells.update({c["_id"]: c for c in db.cells.find()})
    return _cells


def utc(d: Date):
    return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)


def day(d: datetime):
    return d.date().isoformat() if d else None


def latest_risk_day():
    doc = db.risk_daily.find_one({}, {"target_date": 1}, sort=[("target_date", -1)])
    if not doc:
        raise HTTPException(503, "no forecast loaded")
    return doc["target_date"].date()


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")


@app.get("/health")
def health():
    first = db.risk_daily.find_one({}, {"target_date": 1}, sort=[("target_date", 1)])
    last = db.risk_daily.find_one({}, {"target_date": 1}, sort=[("target_date", -1)])
    model = db.models.find_one({"active": True}, {"_id": 1, "split_name": 1, "test_metrics": 1, "trained_at": 1})
    return {"status": "ok", "mongo": db.command("ping")["ok"] == 1, "cells": len(cells()),
            "risk_days": {"first": day(first and first["target_date"]), "last": day(last and last["target_date"])},
            "model": model}


@app.get("/risk/dates")
def risk_dates():
    h = health()
    return h["risk_days"]


@app.get("/risk")
def risk_map(date: Optional[Date] = Query(None, description="target day (default: last available)")):
    d = date or latest_risk_day()
    docs = list(db.risk_daily.find({"target_date": utc(d)}, {"_id": 0, "location": 0, "date": 0}).sort("risk", -1))
    if not docs:
        raise HTTPException(404, "no forecast for %s" % d)
    feats = []
    for r in docs:
        c = cells()[r["cell_id"]]
        feats.append({"type": "Feature", "id": r["cell_id"], "geometry": c["geometry"], "properties": {
            "cell_id": r["cell_id"], "governorate": r["governorate"], "risk": r["risk"], "rank": r["rank"],
            "risk_class": r["risk_class"], "observed_fire": r["observed_fire"],
            "climatology": r["scores"].get("B1_climatology"), "lat": c["lat"], "lon": c["lon"],
            "drivers": r.get("drivers", {})}})
    return {"type": "FeatureCollection", "date": d.isoformat(), "n": len(feats), "features": feats}


@app.get("/season")
def season(start: Date, end: Date):
    """One row per day for the time bar: fire cell-days observed, and how many were in cells the model
    ranked high (top 10 %) the day before."""
    if (end - start).days > 400:
        raise HTTPException(422, "period longer than 400 days")
    rows = db.risk_daily.aggregate([
        {"$match": {"target_date": {"$gte": utc(start), "$lte": utc(end)}}},
        {"$group": {"_id": "$target_date", "cells": {"$sum": 1}, "fires": {"$sum": "$observed_fire"},
                    "fires_in_high": {"$sum": {"$cond": [{"$and": [{"$eq": ["$risk_class", "high"]},
                                                                   {"$eq": ["$observed_fire", 1]}]}, 1, 0]}}}},
        {"$sort": {"_id": 1}}])
    days = [{"date": day(r["_id"]), "fires": r["fires"], "fires_in_high": r["fires_in_high"]} for r in rows]
    return {"start": start.isoformat(), "end": end.isoformat(), "days": days}


@app.get("/cells/{cell_id}/history")
def cell_history(cell_id: str, start: Optional[Date] = None, end: Optional[Date] = None):
    if cell_id not in cells():
        raise HTTPException(404, "unknown cell " + cell_id)
    end = end or latest_risk_day()
    start = start or end - timedelta(days=30)
    q = {"cell_id": cell_id, "target_date": {"$gte": utc(start), "$lte": utc(end)}}
    rows = [{"date": day(r["target_date"]), "risk": r["risk"], "risk_class": r["risk_class"],
             "observed_fire": r["observed_fire"]}
            for r in db.risk_daily.find(q, {"target_date": 1, "risk": 1, "risk_class": 1, "observed_fire": 1})
            .sort("target_date", 1)]
    c = cells()[cell_id]
    return {"cell_id": cell_id, "governorate": c["governorate"], "lat": c["lat"], "lon": c["lon"], "history": rows}


@app.get("/fires")
def fires(date: Date, lat: Optional[float] = None, lon: Optional[float] = None,
          km: float = Query(20, gt=0, le=200), days_before: int = Query(0, ge=0, le=30)):
    q = {"date": {"$gte": utc(date - timedelta(days=days_before)), "$lte": utc(date)}}
    proj = {"_id": 0, "cell_id": 1, "date": 1, "n_det": 1, "frp_sum": 1, "event_id": 1, "governorate": 1,
            "location": 1}
    if lat is not None and lon is not None:
        docs = list(db.fire_days.aggregate([
            {"$geoNear": {"near": {"type": "Point", "coordinates": [lon, lat]}, "distanceField": "m",
                          "maxDistance": km * 1000, "spherical": True, "key": "location", "query": q}},
            {"$project": dict(proj, m=1)}]))
    elif lat is not None or lon is not None:
        raise HTTPException(422, "give both lat and lon")
    else:
        docs = list(db.fire_days.find(q, proj))
    feats = [{"type": "Feature", "geometry": f["location"], "properties": {
        "cell_id": f["cell_id"], "date": day(f["date"]), "n_det": f["n_det"], "frp_sum": f["frp_sum"],
        "event_id": f["event_id"], "governorate": f["governorate"],
        **({"km": round(f["m"] / 1000, 1)} if "m" in f else {})}} for f in docs]
    events = [{"event_id": e["_id"], "start": day(e["start"]), "end": day(e["end"]), "n_cells": e["n_cells"],
               "frp_sum": e["frp_sum"], "governorate": e["governorate"],
               "centroid": e["centroid"]["coordinates"]}
              for e in db.fire_events.find({"start": {"$lte": utc(date)}, "end": {"$gte": utc(date)}})
              .sort("frp_sum", -1)]
    return {"type": "FeatureCollection", "date": date.isoformat(), "n": len(feats), "features": feats,
            "active_events": events}


@app.get("/resources")
def resources():
    return [dict(u, unit_id=u.pop("_id")) for u in db.resources.find()]


@app.get("/decisions")
def decisions(date: Date, strategy: str = "NAR"):
    if strategy not in STRATEGIES:
        raise HTTPException(422, "strategy must be one of %s" % sorted(STRATEGIES))
    units = {u["_id"]: u for u in db.resources.find()}
    plans = [] if strategy == "FIXED" else list(db.decisions.find({"date": utc(date), "strategy": strategy},
                                                                   {"_id": 0}))
    if strategy != "FIXED" and not plans:
        raise HTTPException(404, "no %s decision for %s" % (strategy, date))
    placed = {a["unit_id"]: (a, p["region"]) for p in plans for a in p["assignments"]}
    feats = []
    for uid, u in units.items():
        a, for_region = placed.get(uid, (None, None))
        c = cells()[a["cell_id"]] if a else None
        feats.append({"type": "Feature", "geometry": c["centre"] if c else u["base"], "properties": {
            "unit_id": uid, "home_region": u["region"], "base_name": u["base_name"],
            "status": ("lent to " + for_region if for_region != u["region"] else "patrolling") if a else "at base",
            "cell_id": a["cell_id"] if a else None, "km_from_base": a["km"] if a else 0,
            "base": u["base"]["coordinates"]}})
    for p in plans:
        p["date"] = day(p["date"])
    return {"type": "FeatureCollection", "date": date.isoformat(), "strategy": strategy, "features": feats,
            "regions": plans}


@app.get("/messages")
def messages(date: Optional[Date] = None, conversation_id: Optional[str] = None, run: str = "NAR",
             limit: int = Query(200, ge=1, le=2000)):
    q = {"run": run}
    if date:
        q["sim_date"] = utc(date)
    if conversation_id:
        q["conversation_id"] = conversation_id
    docs = list(db.agent_messages.find(q, {"_id": 0}).sort("ts", 1).limit(limit))
    for m in docs:
        m["ts"] = m["ts"].isoformat(timespec="milliseconds")
        m["sim_date"] = day(m["sim_date"])
    return {"n": len(docs), "messages": docs}


@app.get("/backtest")
def backtest(label: Optional[str] = None):
    labels = sorted(db.backtest_results.distinct("label"))
    if not labels:
        raise HTTPException(404, "no backtest stored")
    label = label or labels[-1]
    rows = list(db.backtest_results.find({"label": label}, {"_id": 0}))
    if not rows:
        raise HTTPException(404, "unknown label; available: %s" % labels)
    return {"label": label, "labels": labels, "period": {"start": rows[0]["start"], "end": rows[0]["end"]},
            "rows": rows}


@app.websocket("/stream")
async def stream(ws: WebSocket):
    """Pushes every new agent message as JSON, as soon as an agent sends it."""
    await ws.accept()
    r = aioredis.Redis.from_url(ENV["REDIS_URL"], decode_responses=True)
    newest = await r.xrevrange(ALL_STREAM, count=1)
    last = newest[0][0] if newest else "0-0"  # only messages sent after the connection, none missed between reads
    try:
        while True:
            res = await r.xread({ALL_STREAM: last}, block=1000, count=100)
            for _, entries in res or []:
                for entry_id, fields in entries:
                    last = entry_id
                    await ws.send_text(fields["msg"])
            await asyncio.sleep(0)
    except WebSocketDisconnect:
        pass
    finally:
        await r.aclose()
