#!/usr/bin/env python3
"""J1 reducer / combiner - merge partial aggregates per (cell, date).  Python 3.5.

  python3 j1_reducer.py            -> final daily row
  python3 j1_reducer.py --combine  -> merged partial, same format as the mapper output

Input is sorted by the 2-field key (cell_id, date): -D stream.num.map.output.key.fields=2
Final output (TSV, no header):
  cell_id date n_hours t_max t_min t_mean rh_min rh_mean wind_max wind_mean gust_max
  precip_sum sm_mean vpd_max et0_sum hdw_hours
"""
import sys

# how each partial field merges
FIELDS = ["sum", "max", "min", "sum",   # n_t t_max t_min t_sum
          "sum", "min", "sum",          # n_rh rh_min rh_sum
          "sum", "max", "sum",          # n_w w_max w_sum
          "max", "sum",                 # g_max p_sum
          "sum", "sum",                 # n_sm sm_sum
          "max", "sum",                 # vpd_max et0_sum
          "sum", "sum"]                 # hdw_hours n_hours
COMBINE = "--combine" in sys.argv


def parse(v):
    out = []
    for kind, s in zip(FIELDS, v.split(",")):
        out.append(None if s == "" else float(s))
    return out


def merge(a, b):
    out = []
    for kind, x, y in zip(FIELDS, a, b):
        if x is None:
            out.append(y)
        elif y is None:
            out.append(x)
        elif kind == "sum":
            out.append(x + y)
        elif kind == "max":
            out.append(max(x, y))
        else:
            out.append(min(x, y))
    return out


def r(x, nd=3):
    return "" if x is None else ("%.*f" % (nd, x))


def mean(s, n):
    return None if not n else s / n


def emit(key, a):
    if COMBINE:
        print("%s\t%s" % (key, ",".join("" if x is None else repr(x) for x in a)))
        return
    n_t, t_max, t_min, t_sum, n_rh, rh_min, rh_sum, n_w, w_max, w_sum, g_max, p_sum, \
        n_sm, sm_sum, vpd_max, et0_sum, hdw, n_h = a
    print("\t".join([key, "%d" % n_h, r(t_max), r(t_min), r(mean(t_sum, n_t)), r(rh_min),
                     r(mean(rh_sum, n_rh)), r(w_max), r(mean(w_sum, n_w)), r(g_max), r(p_sum),
                     r(mean(sm_sum, n_sm), 4), r(vpd_max), r(et0_sum), "%d" % hdw]))
    if n_h != 24:
        sys.stderr.write("reporter:counter:NAR_J1,days_not_24h,1\n")


cur_key, acc = None, None
for line in sys.stdin:
    cell, date, val = line.rstrip("\n").split("\t")
    key = cell + "\t" + date
    part = parse(val)
    if key == cur_key:
        acc = merge(acc, part)
    else:
        if cur_key is not None:
            emit(cur_key, acc)
        cur_key, acc = key, part
if cur_key is not None:
    emit(cur_key, acc)
