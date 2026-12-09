"""S07 - Message protocol and bus shared by every agent.

A message is a JSON object (FIPA-ACL style):
  msg_id, ts, sim_date, sender, receiver, performative, conversation_id, in_reply_to, content
performative is one of: inform, request, cfp, propose, accept, reject, failure.

Transport: one Redis Stream per agent inbox (`nar:inbox:<agent>`), read through a consumer group.
Messages sent while an agent is down wait in its stream and are read when it starts again; a message
is acknowledged (XACK) only after it has been handled, so one interrupted by a crash stays in the
pending list (XPENDING) instead of being lost - replaying it is not automated here.
Every message sent is also stored in MongoDB
(`agent_messages`) for the audit trail and the dashboard.
"""
import json
import math
import os
import sys
import time
import uuid
from datetime import datetime, timezone

import redis
from pymongo import MongoClient

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "ingestion"))
from config import load_env  # noqa: E402

DATA = os.path.join(ROOT, "data")
PERFORMATIVES = {"inform", "request", "cfp", "propose", "accept", "reject", "failure"}
GROUP = "agents"
ALL_STREAM = "nar:all"  # every message, read by the API WebSocket (S09); agents never read it
REGIONS = ["Jendouba", "Béja", "Bizerte", "El Kef"]
AGENTS = ["clock", "data_quality", "forecaster", "verifier"] + ["region:" + r for r in REGIONS]


def inbox(agent):
    return "nar:inbox:" + agent


def to_date(s):
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc) if s else None


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(a))


def connect():
    env = load_env()
    r = redis.Redis.from_url(env["REDIS_URL"], decode_responses=True)
    db = MongoClient(env["MONGO_URI"])[env["MONGO_DB"]]
    return r, db


class Bus:
    def __init__(self, name):
        self.name = name
        self.run = os.environ.get("NAR_RUN", "NAR")  # strategy being simulated (S08 backtest), set by launch.py
        self.r, self.db = connect()
        try:
            self.r.xgroup_create(inbox(name), GROUP, id="0", mkstream=True)
        except redis.ResponseError as e:  # group already exists: keep its position
            if "BUSYGROUP" not in str(e):
                raise

    def send(self, receiver, performative, content, sim_date=None, conversation_id=None, in_reply_to=None):
        assert performative in PERFORMATIVES, performative
        msg = {"msg_id": uuid.uuid4().hex[:12], "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
               "sim_date": sim_date, "run": self.run, "sender": self.name, "receiver": receiver, "performative": performative,
               "conversation_id": conversation_id or uuid.uuid4().hex[:8], "in_reply_to": in_reply_to,
               "content": content}
        payload = {"msg": json.dumps(msg, ensure_ascii=False)}
        self.r.xadd(inbox(receiver), payload, maxlen=100000, approximate=True)
        self.r.xadd(ALL_STREAM, payload, maxlen=10000, approximate=True)  # copy for observers (API /stream)
        doc = dict(msg, _id=msg["msg_id"], ts=datetime.fromisoformat(msg["ts"]), sim_date=to_date(sim_date))
        self.db.agent_messages.insert_one(doc)
        return msg

    def reply(self, to, performative, content):
        return self.send(to["sender"], performative, content, to["sim_date"], to["conversation_id"], to["msg_id"])

    def receive(self, block_ms=200):
        """Messages waiting in this agent's inbox (empty list after block_ms)."""
        res = self.r.xreadgroup(GROUP, self.name, {inbox(self.name): ">"}, count=50, block=block_ms)
        out = []
        for _, entries in res or []:
            for entry_id, fields in entries:
                out.append((entry_id, json.loads(fields["msg"])))
        return out

    def ack(self, entry_id):
        self.r.xack(inbox(self.name), GROUP, entry_id)

    def ready(self):
        self.r.set("nar:ready:" + self.name, str(time.time()), ex=600)
