"""S07 - Print a conversation from the audit trail (MongoDB agent_messages), message by message.

  python -X utf8 agents/trace.py                 # list the Contract-Nets that lent units
  python -X utf8 agents/trace.py cn-2022-08-06-Bizerte
  python -X utf8 agents/trace.py day-2022-08-06  # the whole day: check -> forecasts -> plans -> report
"""
import json
import sys

from protocol import connect


def short(c):
    c = dict(c)
    if "cells" in c:
        c["cells"] = ["%s (risk %.2f)" % (x["cell_id"], x["risk"]) for x in c["cells"]] if len(c["cells"]) <= 4 \
            else "%d cells" % len(c["cells"])
    if "units" in c:
        c["units"] = ["%s -> %s (%.0f km)" % (u["unit_id"], u["cell_id"], u["km"]) if isinstance(u, dict) else u
                      for u in c["units"]]
    if "offers" in c:
        c["offers"] = ["%s -> %s (%.0f km)" % (o["unit_id"], o["cell_id"], o["km"]) for o in c["offers"]]
    if "assignments" in c:
        c["assignments"] = ["%s@%s%s" % (a["unit_id"], a["cell_id"], "" if a["owner"] == c.get("region") else
                                         " (from %s)" % a["owner"]) for a in c["assignments"]]
    return json.dumps(c, ensure_ascii=False)


def main():
    _, db = connect()
    if len(sys.argv) < 2:
        print("Contract-Nets with at least one unit lent:")
        for m in db.agent_messages.find({"performative": "accept", "run": "NAR"}).sort("ts", 1):
            print("  %s  %s -> %s  %d unit(s)" % (m["conversation_id"], m["sender"], m["receiver"],
                                                 len(m["content"]["units"])))
        return
    conv = sys.argv[1]
    run = sys.argv[2] if len(sys.argv) > 2 else "NAR"
    msgs = list(db.agent_messages.find({"conversation_id": conv, "run": run}).sort("ts", 1))
    if not msgs:
        sys.exit("no message in conversation " + conv)
    t0 = msgs[0]["ts"]
    print("conversation %s: %d messages\n" % (conv, len(msgs)))
    for k, m in enumerate(msgs, 1):
        print("%2d  +%5.0f ms  %-17s -> %-17s %-8s %s" % (k, (m["ts"] - t0).total_seconds() * 1000, m["sender"],
                                                          m["receiver"], m["performative"].upper(), short(m["content"])))
    if conv.startswith("cn-"):
        d = db.decisions.find_one({"contract_net": conv, "strategy": run})
        print("\nstored decision (decisions collection): region %s, %d assignments, uncovered %s"
              % (d["region"], len(d["assignments"]), d["uncovered"] or "none"))
        for a in d["assignments"]:
            print("   %s -> %s  %.0f km  %s" % (a["unit_id"], a["cell_id"], a["km"],
                                              "own unit" if a["owner"] == d["region"] else "LENT by " + a["owner"]))


if __name__ == "__main__":
    main()
