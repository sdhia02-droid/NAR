#!/usr/bin/env python3
"""J4 reducer / combiner - fire frequency per (cell, month) = baseline 1.  Python 3.5.

  --combine : cell month days,fire_days
  final     : cell_id month days fire_days p_fire   (p_fire = fire_days / days)
"""
import sys

COMBINE = "--combine" in sys.argv
cur, d, fd = None, 0, 0


def emit():
    if COMBINE:
        print("%s\t%d,%d" % (cur, d, fd))
    else:
        print("%s\t%d\t%d\t%.5f" % (cur, d, fd, fd / float(d)))


for line in sys.stdin:
    cell, month, val = line.rstrip("\n").split("\t")
    key = cell + "\t" + month
    a, b = val.split(",")
    if key != cur and cur is not None:
        emit()
        d, fd = 0, 0
    cur = key
    d += int(a)
    fd += int(b)
if cur is not None:
    emit()
