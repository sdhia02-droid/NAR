"""S07 - The NAR agents. Each one runs in its own process (see run.py) and only talks through the bus.

Clock         replays the days: asks Data Quality to check day T, waits for the Verifier's report, moves on.
DataQuality   checks the risk forecasts for T exist and are valid; tells the Forecaster.
Forecaster    sends each region the risk of its cells (falls back to climatology if the data is bad).
Region (x4)   places its patrols on its riskiest cells; if it has more high-risk cells than patrols,
              it runs a Contract-Net with the other regions to borrow units (cfp -> propose/reject ->
              accept/reject -> inform done); answers the other regions' calls for proposals.
Verifier      checks the 4 plans are consistent and scores them against the fires that day.
"""
import os
import time
from datetime import timedelta

import pandas as pd

from protocol import DATA, REGIONS, Bus, haversine_km, to_date  # noqa: F401

MIN_RISK = 0.05     # a "high" cell is patrolled only if its risk is also >= 5 % (base rate ~3.6 % in summer)
MAX_KM = 80         # a unit is never sent further than this from its base
CFP_DEADLINE_S = 3  # a manager waits at most this long for proposals / confirmations
COVER_KM = 20       # a fire counts as covered if a patrolled cell centre is within 20 km


class Agent:
    def __init__(self, name):
        self.name = name
        self.bus = Bus(name)
        self.running = True

    def run(self):
        self.bus.ready()
        while self.running:
            for entry_id, msg in self.bus.receive():
                if msg["performative"] == "inform" and msg["content"].get("type") == "stop":
                    self.running = False
                else:
                    self.handle(msg)
                self.bus.ack(entry_id)
            self.on_idle()

    def handle(self, msg):
        raise NotImplementedError

    def on_idle(self):
        pass

    def log(self, text):
        print("[%s] %s" % (self.name, text), flush=True)


# --------------------------------------------------------------------------------------- Clock
class Clock(Agent):
    def __init__(self, start, days, timeout_s=60):
        super().__init__("clock")
        self.days = [(pd.Timestamp(start) + timedelta(days=k)).strftime("%Y-%m-%d") for k in range(days)]
        self.k, self.timeout_s, self.sent_at = 0, timeout_s, None

    def tick(self):
        day = self.days[self.k]
        self.log("day %d/%d: %s" % (self.k + 1, len(self.days), day))
        self.bus.send("data_quality", "request", {"type": "check", "target_date": day}, sim_date=day,
                      conversation_id="day-" + day)
        self.sent_at = time.time()

    def run(self):
        self.tick()
        super().run()

    def handle(self, msg):
        if msg["content"].get("type") == "day_done" and msg["sim_date"] == self.days[self.k]:
            self.next()

    def on_idle(self):
        if self.running and time.time() - self.sent_at > self.timeout_s:
            self.log("day %s not finished after %ds: recorded as failure, moving on" % (self.days[self.k], self.timeout_s))
            self.bus.send("verifier", "failure", {"type": "timeout"}, sim_date=self.days[self.k],
                          conversation_id="day-" + self.days[self.k])
            self.next()

    def next(self):
        self.k += 1
        if self.k < len(self.days):
            self.tick()
        else:
            self.log("all %d days done: stopping the agents" % len(self.days))
            for a in ["data_quality", "forecaster", "verifier"] + ["region:" + r for r in REGIONS]:
                self.bus.send(a, "inform", {"type": "stop"})
            self.running = False


# --------------------------------------------------------------------------------- DataQuality
class DataQuality(Agent):
    def __init__(self):
        super().__init__("data_quality")
        self.n_cells = self.bus.db.cells.count_documents({})

    def handle(self, msg):
        if msg["content"].get("type") != "check":
            return
        day = msg["content"]["target_date"]
        docs = list(self.bus.db.risk_daily.find({"target_date": to_date(day)}, {"risk": 1}))
        bad = [d for d in docs if not isinstance(d.get("risk"), float) or not 0 <= d["risk"] <= 1]
        issues = []
        if len(docs) != self.n_cells:
            issues.append("%d of %d cells have a forecast" % (len(docs), self.n_cells))
        if bad:
            issues.append("%d risks outside [0, 1]" % len(bad))
        content = {"type": "data_issue" if issues else "data_ok", "target_date": day, "issues": issues,
                   "n_forecasts": len(docs)}
        if issues:
            self.log("%s: %s" % (day, "; ".join(issues)))
        self.bus.send("forecaster", "inform", content, sim_date=day, conversation_id=msg["conversation_id"])


# ---------------------------------------------------------------------------------- Forecaster
class Forecaster(Agent):
    def __init__(self):
        super().__init__("forecaster")
        self.cells = {c["_id"]: c for c in self.bus.db.cells.find()}
        clim = os.path.join(DATA, "clean", "climatology.tsv")
        self.clim = pd.read_csv(clim, sep="\t", header=None, names=["cell_id", "month", "days", "fire_days", "p_fire"])

    def handle(self, msg):
        c = msg["content"]
        if c.get("type") not in ("data_ok", "data_issue"):
            return
        day = c["target_date"]
        if c["type"] == "data_ok" and self.bus.run != "CLIMATOLOGY":
            source = "model"
            rows = [{"cell_id": d["cell_id"], "risk": d["risk"], "risk_class": d["risk_class"]}
                    for d in self.bus.db.risk_daily.find({"target_date": to_date(day)})]
        else:  # degraded mode: the cell's historical fire rate for that month (baseline 1)
            source = "climatology" if self.bus.run == "CLIMATOLOGY" else "climatology_fallback"
            m = self.clim[self.clim.month == pd.Timestamp(day).month].copy()
            m["rank"] = m.p_fire.rank(ascending=False, method="first")
            n = len(m)
            m["risk_class"] = ["high" if k <= round(0.1 * n) else "elevated" if k <= round(0.3 * n) else "low"
                               for k in m["rank"]]
            rows = [{"cell_id": r.cell_id, "risk": float(r.p_fire), "risk_class": r.risk_class} for r in m.itertuples()]
            if source == "climatology_fallback":
                self.log("%s: data issue, using the climatology fallback" % day)
        if self.bus.run.startswith("PREVENT"):
            rows = self.prevention(rows, day, int(self.bus.run[len("PREVENT"):]))
            source += "+prevention"
        for region in REGIONS:
            mine = [dict(r, lat=self.cells[r["cell_id"]]["lat"], lon=self.cells[r["cell_id"]]["lon"])
                    for r in rows if self.cells[r["cell_id"]]["governorate"] == region]
            self.bus.send("region:" + region, "inform", {"type": "risk", "target_date": day, "source": source,
                                                         "cells": mine}, sim_date=day,
                          conversation_id=msg["conversation_id"])


    def prevention(self, rows, day, k):
        """Prevention rule (S08): cells that burned in the k days before the target day are left to the
        fire-fighters; the 'high' class (10 % of all cells) goes to the riskiest cells NOT burning."""
        t = to_date(day)
        burning = {f["cell_id"] for f in self.bus.db.fire_days.find(
            {"date": {"$gte": t - timedelta(days=k), "$lt": t}}, {"cell_id": 1})}  # known on the evening of T-1
        n_total = len(rows)
        keep = sorted([r for r in rows if r["cell_id"] not in burning], key=lambda r: -r["risk"])
        out = []
        for rank, r in enumerate(keep, 1):
            cls = "high" if rank <= round(0.1 * n_total) else "elevated" if rank <= round(0.3 * n_total) else "low"
            out.append(dict(r, risk_class=cls))
        return out


# -------------------------------------------------------------------------------------- Region
class Region(Agent):
    def __init__(self, region):
        super().__init__("region:" + region)
        self.region = region
        self.others = ["region:" + r for r in REGIONS if r != region]
        self.units = {u["_id"]: u for u in self.bus.db.resources.find({"region": region})}
        self.day = None
        self.planned_day = None  # day for which our own patrols are placed (cfps wait until then)
        self.cn = None           # our own Contract-Net of the current day, if any
        self.buffer = []

    # -- state of one day
    def new_day(self, day):
        self.day = day
        self.assign = {}        # unit_id -> {"cell_id", "km", "for": region}
        self.reserved = {}      # unit_id -> conversation_id (promised in a proposal, not yet accepted)
        self.cn = None          # our own Contract-Net, if any
        db = self.bus.db
        db.resources.update_many({"region": self.region},
                                 [{"$set": {"position": "$base", "status": "available", "assigned_cell": None,
                                            "lent_to": None}}])

    def free_units(self):
        return [u for u in self.units if u not in self.assign and u not in self.reserved]

    def dist(self, unit_id, cell):
        lon, lat = self.units[unit_id]["base"]["coordinates"]
        return haversine_km(lat, lon, cell["lat"], cell["lon"])

    def place(self, unit_id, cell, for_region, km):
        self.assign[unit_id] = {"cell_id": cell["cell_id"], "km": round(km, 1), "for": for_region}
        lent = for_region != self.region
        self.bus.db.resources.update_one({"_id": unit_id}, {"$set": {
            "position": {"type": "Point", "coordinates": [cell["lon"], cell["lat"]]},
            "status": "lent" if lent else "patrolling", "assigned_cell": cell["cell_id"],
            "lent_to": for_region if lent else None}})

    # -- messages
    def handle(self, msg):
        c, p = msg["content"], msg["performative"]
        kind = c.get("type")
        if p == "inform" and kind == "risk":
            self.on_risk(msg)
        elif p == "cfp":
            if self.planned_day != msg["sim_date"]:
                self.buffer.append(msg)  # our own risk for that day has not arrived yet: answer later
            else:
                self.on_cfp(msg)
        elif p in ("propose", "reject") and self.cn and msg["conversation_id"] == self.cn["id"]:
            self.cn["answers"][msg["sender"]] = msg
            self.maybe_award()
        elif p == "accept":
            if msg["sim_date"] == self.day:
                self.on_accept(msg)
            else:
                self.bus.reply(msg, "failure", {"type": "too_late", "reason": "day already closed"})
        elif p == "reject":
            self.release(msg["conversation_id"])
        elif p == "inform" and kind == "done" and self.cn and msg["conversation_id"] == self.cn["id"]:
            self.cn["done"].add(msg["sender"])
            self.maybe_finish()

    def on_risk(self, msg):
        day = msg["content"]["target_date"]
        self.new_day(day)
        self.source = msg["content"]["source"]
        cells = sorted([x for x in msg["content"]["cells"] if x["risk_class"] == "high" and x["risk"] >= MIN_RISK],
                       key=lambda x: -x["risk"])
        self.demand = cells
        uncovered = []
        for cell in cells:  # riskiest cell first, nearest free unit of our own
            cand = [(self.dist(u, cell), u) for u in self.free_units()]
            cand = [x for x in cand if x[0] <= MAX_KM]
            if cand:
                km, u = min(cand)
                self.place(u, cell, self.region, km)
            else:
                uncovered.append(cell)
        self.planned_day = day
        if uncovered:
            cid = "cn-%s-%s" % (day, self.region.replace(" ", "").replace("é", "e"))
            self.cn = {"id": cid, "cells": uncovered, "answers": {}, "accepted": {}, "done": set(),
                       "t0": time.time(), "phase": "proposals"}
            self.log("%s: %d high-risk cells, %d units -> call for proposals for %d cells"
                     % (day, len(cells), len(self.units), len(uncovered)))
            for o in self.others:
                self.bus.send(o, "cfp", {"type": "patrol_request", "region": self.region, "cells": uncovered,
                                         "deadline_s": CFP_DEADLINE_S}, sim_date=day, conversation_id=cid)
        else:
            self.finish()
        pending = [m for m in self.buffer if m["sim_date"] == day]
        self.buffer = [m for m in self.buffer if m["sim_date"] > day]  # older days are closed
        for m in pending:
            self.on_cfp(m)

    def on_cfp(self, msg):
        offers, used = [], set()
        for cell in msg["content"]["cells"]:
            cand = [(self.dist(u, cell), u) for u in self.free_units() if u not in used]
            cand = [x for x in cand if x[0] <= MAX_KM]
            if cand:
                km, u = min(cand)
                used.add(u)
                offers.append({"unit_id": u, "cell_id": cell["cell_id"], "km": round(km, 1)})
        if offers:
            for o in offers:
                self.reserved[o["unit_id"]] = msg["conversation_id"]
            self.bus.reply(msg, "propose", {"type": "offer", "offers": offers})
        else:
            busy = len(self.units) - len(self.free_units())
            self.bus.reply(msg, "reject", {"type": "refuse", "reason": "no spare unit within %d km (%d/%d busy)"
                                                                      % (MAX_KM, busy, len(self.units))})

    def maybe_award(self, force=False):
        cn = self.cn
        if cn["phase"] != "proposals" or (len(cn["answers"]) < len(self.others) and not force):
            return
        offers = [dict(o, contractor=s) for s, m in cn["answers"].items() if m["performative"] == "propose"
                  for o in m["content"]["offers"]]
        cells = {c["cell_id"]: c for c in cn["cells"]}
        taken_cells, taken_units = set(), set()
        for o in sorted(offers, key=lambda o: o["km"]):  # nearest offers win
            if o["cell_id"] in taken_cells or o["unit_id"] in taken_units:
                continue
            taken_cells.add(o["cell_id"]), taken_units.add(o["unit_id"])
            cn["accepted"].setdefault(o["contractor"], []).append(dict(o, cell=cells[o["cell_id"]]))
        for s, m in cn["answers"].items():
            if m["performative"] != "propose":
                continue
            if s in cn["accepted"]:
                self.bus.reply(m, "accept", {"type": "award", "units": [
                    {k: v for k, v in o.items() if k != "contractor"} for o in cn["accepted"][s]]})
            else:
                self.bus.reply(m, "reject", {"type": "not_selected"})
        cn["uncovered"] = [c for c in cn["cells"] if c["cell_id"] not in taken_cells]
        cn["phase"] = "confirm"
        cn["t0"] = time.time()
        self.maybe_finish()

    def on_accept(self, msg):
        conv = msg["conversation_id"]
        manager = msg["sender"].split(":", 1)[1]
        for o in msg["content"]["units"]:
            self.place(o["unit_id"], o["cell"], manager, o["km"])
            self.reserved.pop(o["unit_id"], None)
        self.release(conv)
        self.bus.reply(msg, "inform", {"type": "done", "units": [o["unit_id"] for o in msg["content"]["units"]]})

    def release(self, conv):
        for u in [u for u, c in self.reserved.items() if c == conv]:
            del self.reserved[u]

    def maybe_finish(self, force=False):
        cn = self.cn
        if cn["phase"] == "confirm" and (cn["done"] >= set(cn["accepted"]) or force):
            for s in set(cn["accepted"]) - cn["done"]:  # a contractor never confirmed: its cells stay uncovered
                cn["uncovered"] += [o["cell"] for o in cn["accepted"].pop(s)]
            cn["phase"] = "closed"
            self.finish()

    def on_idle(self):
        cn = self.cn
        if cn and cn["phase"] != "closed" and time.time() - cn["t0"] > CFP_DEADLINE_S:
            self.log("%s: deadline reached in phase %s" % (self.day, cn["phase"]))
            if cn["phase"] == "proposals":
                self.maybe_award(force=True)
            else:
                self.maybe_finish(force=True)

    def finish(self):
        own = [{"unit_id": u, "cell_id": a["cell_id"], "km": a["km"], "owner": self.region}
               for u, a in self.assign.items() if a["for"] == self.region]
        borrowed = [{"unit_id": o["unit_id"], "cell_id": o["cell_id"], "km": o["km"],
                     "owner": s.split(":", 1)[1]} for s, lst in (self.cn or {}).get("accepted", {}).items() for o in lst]
        uncovered = [c["cell_id"] for c in (self.cn or {}).get("uncovered", [])]
        plan = {"date": to_date(self.day), "region": self.region, "strategy": self.bus.run, "source": self.source,
                "demand": [c["cell_id"] for c in self.demand], "assignments": own + borrowed,
                "uncovered": uncovered, "contract_net": (self.cn or {}).get("id")}
        self.bus.db.decisions.replace_one({"date": plan["date"], "region": self.region, "strategy": self.bus.run}, plan,
                                          upsert=True)
        self.bus.send("verifier", "inform", {"type": "plan", "region": self.region, "target_date": self.day,
                                             "assignments": own + borrowed, "demand": plan["demand"],
                                             "uncovered": uncovered, "source": self.source},
                      sim_date=self.day, conversation_id="day-" + self.day)


# ------------------------------------------------------------------------------------ Verifier
class Verifier(Agent):
    def __init__(self):
        super().__init__("verifier")
        self.plans = {}
        self.cells = {c["_id"]: c for c in self.bus.db.cells.find()}
        self.unit_ids = {u["_id"] for u in self.bus.db.resources.find({}, {"_id": 1})}

    def handle(self, msg):
        c = msg["content"]
        day = msg["sim_date"]
        if msg["performative"] == "failure":
            self.plans.pop(day, None)
            return
        if c.get("type") != "plan":
            return
        self.plans.setdefault(day, {})[c["region"]] = c
        if len(self.plans[day]) == len(REGIONS):
            self.verify(day, self.plans.pop(day))

    def verify(self, day, plans):
        units = [a["unit_id"] for p in plans.values() for a in p["assignments"]]
        problems = []
        if len(units) != len(set(units)):
            problems.append("a unit is assigned twice")
        if set(units) - self.unit_ids:
            problems.append("unknown unit")
        demand = sum(len(p["demand"]) for p in plans.values())
        uncovered = sum(len(p["uncovered"]) for p in plans.values())
        lent = sum(a["owner"] != r for r, p in plans.items() for a in p["assignments"])
        patrolled = [self.cells[a["cell_id"]] for p in plans.values() for a in p["assignments"]]
        fires = list(self.bus.db.fire_days.find({"date": to_date(day), "governorate": {"$in": REGIONS}}))
        covered = sum(any(haversine_km(f["location"]["coordinates"][1], f["location"]["coordinates"][0],
                                       c["lat"], c["lon"]) <= COVER_KM for c in patrolled) for f in fires)
        report = {"type": "day_done", "target_date": day, "consistent": not problems, "problems": problems,
                  "high_risk_cells": demand, "patrolled": len(units), "uncovered": uncovered, "units_lent": lent,
                  "fires": len(fires), "fires_covered_20km": covered,
                  "sources": sorted({p["source"] for p in plans.values()})}
        self.log("%s: %s | %d high-risk cells, %d patrolled (%d lent), %d uncovered | fires %d, covered %d"
                 % (day, "OK" if not problems else "PROBLEM " + "; ".join(problems), demand, len(units), lent,
                    uncovered, len(fires), covered))
        self.bus.send("clock", "inform", report, sim_date=day, conversation_id="day-" + day)
