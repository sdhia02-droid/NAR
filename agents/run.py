"""Start ONE agent in this process.

  python -X utf8 agents/run.py region:Bizerte
  python -X utf8 agents/run.py clock --start 2022-08-05 --days 10
"""
import argparse

from agents import Clock, DataQuality, Forecaster, Region, Verifier


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("agent")
    ap.add_argument("--start")
    ap.add_argument("--days", type=int, default=10)
    a = ap.parse_args()
    if a.agent == "clock":
        agent = Clock(a.start, a.days)
    elif a.agent.startswith("region:"):
        agent = Region(a.agent.split(":", 1)[1])
    else:
        agent = {"data_quality": DataQuality, "forecaster": Forecaster, "verifier": Verifier}[a.agent]()
    agent.log("started")
    agent.run()
    agent.log("stopped")


if __name__ == "__main__":
    main()
