#!/usr/bin/env python3
"""J3 mapper - find persistent non-wildfire hot spots.  Python 3.5.

FIRMS flags many industrial sources as type 2, but not all: a power plant or a landfill can
show up as "vegetation fire" (type 0) on 100+ days a year. A wildfire moves; it does not burn
the same ~1 km pixel for weeks.  Key = (spot, year) where spot = lat,lon rounded to 0.01 deg.

Output: spot <TAB> year <TAB> date
"""
import sys

for line in sys.stdin:
    f = line.rstrip("\n").split("\t")
    if len(f) != 16 or f[14] != "0" or f[9] == "l":   # same filters as J2
        continue
    spot = "%.2f,%.2f" % (float(f[0]), float(f[1]))
    print("%s\t%s\t%s" % (spot, f[5][:4], f[5]))
