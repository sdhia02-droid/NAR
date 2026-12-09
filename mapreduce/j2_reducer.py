#!/usr/bin/env python3
"""J2 reducer / combiner - fire activity per (cell, date).  Python 3.5.

  --combine : merged partial (n, frp_sum, frp_max, n_snpp, n_noaa20, n_night), mapper format
  final     : cell_id date n_detections frp_sum frp_max n_snpp n_noaa20 n_night
"""
import sys

COMBINE = "--combine" in sys.argv


def parse(v):
    p = v.split(",")
    if len(p) == 5:  # straight from the mapper: 1,frp,snpp,noaa20,night
        frp = float(p[1])
        return [int(p[0]), frp, frp, int(p[2]), int(p[3]), int(p[4])]
    return [int(p[0]), float(p[1]), float(p[2]), int(p[3]), int(p[4]), int(p[5])]


def emit(key, a):
    if COMBINE:
        print("%s\t%d,%r,%r,%d,%d,%d" % (key, a[0], a[1], a[2], a[3], a[4], a[5]))
    else:
        print("%s\t%d\t%.2f\t%.2f\t%d\t%d\t%d" % (key, a[0], a[1], a[2], a[3], a[4], a[5]))


cur, acc = None, None
for line in sys.stdin:
    cell, date, val = line.rstrip("\n").split("\t")
    key = cell + "\t" + date
    p = parse(val)
    if key == cur:
        acc = [acc[0] + p[0], acc[1] + p[1], max(acc[2], p[2]), acc[3] + p[3], acc[4] + p[4], acc[5] + p[5]]
    else:
        if cur is not None:
            emit(cur, acc)
        cur, acc = key, p
if cur is not None:
    emit(cur, acc)
