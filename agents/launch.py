"""S07 - Start the 8 agents as separate processes, replay N days, collect their logs.

  python -X utf8 agents/launch.py --start 2022-08-05 --days 10 --reset

--reset empties the agent inboxes, the stored messages and the NAR decisions first.
Logs: data/outputs/agents/<agent>.log
"""
import argparse
import os
import subprocess
import sys
import time

from protocol import AGENTS, DATA, connect, inbox

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", required=True)
    ap.add_argument("--days", type=int, default=10)
    ap.add_argument("--reset", action="store_true")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--run", default="NAR", choices=["NAR", "CLIMATOLOGY", "PREVENT1", "PREVENT3", "TEST"],
                    help="NAR = model forecasts; CLIMATOLOGY = same agents fed with the J4 climatology; "
                         "PREVENTk = model, cells burning in the last k days left to fire-fighters (S08)")
    a = ap.parse_args()
    r, db = connect()
    if a.reset:
        for name in AGENTS:
            r.delete(inbox(name))
        db.agent_messages.delete_many({"run": a.run} if a.run != "NAR" else {"run": {"$in": ["NAR", None]}})
        db.decisions.delete_many({"strategy": a.run})
    for name in AGENTS:
        r.delete("nar:ready:" + name)

    logdir = os.path.join(DATA, "outputs", "agents")
    os.makedirs(logdir, exist_ok=True)
    procs = {}
    t0 = time.time()

    def start(name, *extra):
        log = open(os.path.join(logdir, name.replace(":", "_") + ".log"), "w", encoding="utf-8")
        procs[name] = (subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(HERE, "run.py"), name, *extra],
                                        stdout=log, stderr=subprocess.STDOUT, cwd=HERE,
                                        env=dict(os.environ, NAR_RUN=a.run)), log)

    workers = [n for n in AGENTS if n != "clock"]
    for name in workers:
        start(name)
    while not all(r.exists("nar:ready:" + n) for n in workers):  # wait until every agent listens
        dead = [n for n, (p, _) in procs.items() if p.poll() is not None]
        if dead:
            sys.exit("agent(s) died at start: %s (see %s)" % (dead, logdir))
        time.sleep(0.2)
    print("%d agents ready in %.1fs (pids %s)" % (len(workers), time.time() - t0,
                                                  ", ".join(str(p.pid) for p, _ in procs.values())))
    start("clock", "--start", a.start, "--days", str(a.days))

    while any(p.poll() is None for p, _ in procs.values()):
        crashed = [n for n, (p, _) in procs.items() if p.poll() not in (None, 0)]
        if crashed or time.time() - t0 > a.timeout:
            for p, _ in procs.values():
                p.kill()
            sys.exit("agents killed: %s (logs in %s)" % ("crashed " + str(crashed) if crashed else "timeout", logdir))
        time.sleep(0.5)
    codes = {n: p.returncode for n, (p, _) in procs.items()}
    for _, log in procs.values():
        log.close()
    print("all agents stopped in %.1fs, exit codes: %s" % (time.time() - t0,
                                                           "all 0" if not any(codes.values()) else codes))
    with open(os.path.join(logdir, "verifier.log"), encoding="utf-8") as f:
        print("".join(line for line in f if "|" in line))
    print("messages stored in MongoDB for run %s:" % a.run, db.agent_messages.count_documents({"run": a.run}))
    sys.exit(1 if any(codes.values()) else 0)


if __name__ == "__main__":
    main()
