#!/usr/bin/env python3
"""J4 mapper - fire climatology per (cell, month) over the TRAINING years only.  Python 3.5.

Input : J1 output (/nar/clean/weather_daily), one line per cell-day: gives the denominator.
Side  : J2 output shipped with `-files ...#fires.tsv` (cell, date of fire days): map-side join.
Env   : TRAIN_YEARS="2020,2021,2022" (via -cmdenv). Using test years here would leak the
        answer into the baseline.
Output: cell_id <TAB> month <TAB> days,fire_days
"""
import os
import sys

years = set(os.environ.get("TRAIN_YEARS", "2020,2021,2022").split(","))
fires = set()
with open("fires.tsv") as f:
    for line in f:
        c = line.split("\t")
        fires.add((c[0], c[1]))

for line in sys.stdin:
    f = line.split("\t", 2)
    cell, date = f[0], f[1]
    if date[:4] not in years:
        continue
    print("%s\t%s\t1,%d" % (cell, date[5:7], 1 if (cell, date) in fires else 0))
