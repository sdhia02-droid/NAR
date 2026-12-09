#!/usr/bin/env python3
"""J3 reducer - spots active on >= MIN_DAYS distinct days in one year.  Python 3.5.

  --combine : spot year date   (distinct dates only; merging sets is order-independent)
  final     : spot year active_days   (only spot-years with active_days >= MIN_DAYS)
MIN_DAYS comes from -cmdenv (default 10).
"""
import os
import sys

COMBINE = "--combine" in sys.argv
MIN_DAYS = int(os.environ.get("MIN_DAYS", "10"))
cur, dates = None, set()


def emit():
    if COMBINE:
        for d in sorted(dates):
            print("%s\t%s" % (cur, d))
    elif len(dates) >= MIN_DAYS:
        print("%s\t%d" % (cur, len(dates)))


for line in sys.stdin:
    spot, year, date = line.rstrip("\n").split("\t")
    key = spot + "\t" + year
    if key != cur and cur is not None:
        emit()
        dates = set()
    cur = key
    dates.add(date)
if cur is not None:
    emit()
