#!/usr/bin/env python3
"""J2 mapper - FIRMS detection -> (cell, date) with the grid joined map-side.  Python 3.5.

The grid (98 rows) ships to every mapper with `-files .../grid.tsv` and is held in memory:
a map-side (replicated) join, no shuffle of the small table.

Input  (headerless TSV, /nar/raw/firms/): latitude longitude bright_ti4 scan track acq_date
  acq_time satellite instrument confidence version bright_ti5 frp daynight type source
Filters: type == 0 (vegetation fire; 2 = static industrial source, 3 = offshore)
         confidence != l (low)
         spot not in persistent.tsv (J3 output: ~1 km spots burning >= 10 days a year,
         i.e. industrial sources FIRMS did not flag; shipped with -files like the grid)
Output: cell_id <TAB> date <TAB> 1,frp,is_snpp,is_noaa20,is_night
"""
import sys

cell_of = {}                         # (lat, lon) of the cell centre -> cell_id
with open("grid.tsv", encoding="utf-8") as f:  # headerless (UTF-8: "Béja"): cell_id lat lon governorate land_frac
    for line in f:
        c = line.split("\t")
        cell_of[(c[1], c[2])] = c[0]
persistent = set()                   # spot "lat,lon" (0.01 deg), any year
with open("persistent.tsv") as f:
    for line in f:
        persistent.add(line.split("\t")[0])


def counter(name):
    sys.stderr.write("reporter:counter:NAR_J2,%s,1\n" % name)


for line in sys.stdin:
    f = line.rstrip("\n").split("\t")
    if len(f) != 16:
        counter("bad_lines")
        continue
    counter("detections_in")
    if f[14] != "0":
        counter("dropped_type_%s" % f[14])
        continue
    if f[9] == "l":
        counter("dropped_low_confidence")
        continue
    if "%.2f,%.2f" % (float(f[0]), float(f[1])) in persistent:
        counter("dropped_persistent_source")
        continue
    # nearest 0.25 deg node = the cell that contains the point
    lat = "%.2f" % (round(float(f[0]) * 4) / 4.0)
    lon = "%.2f" % (round(float(f[1]) * 4) / 4.0)
    cell = cell_of.get((lat, lon))
    if cell is None:
        counter("dropped_outside_grid")   # Algeria, sea, or < 15 % Tunisian land
        continue
    counter("kept")
    sat = f[15]
    print("%s\t%s\t1,%s,%d,%d,%d" % (cell, f[5], f[12], 1 if sat.startswith("VIIRS_SNPP") else 0,
                                     1 if sat.startswith("VIIRS_NOAA20") else 0, 1 if f[13] == "N" else 0))
