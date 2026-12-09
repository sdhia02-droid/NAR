#!/usr/bin/env python3
"""J1 mapper - hourly weather -> (cell, date) partial aggregate.  Python 3.5: no f-strings.

Input  (headerless TSV, /nar/raw/weather/year=*/):
  cell_id time temperature_2m relative_humidity_2m dew_point_2m precipitation wind_speed_10m
  wind_gusts_10m wind_direction_10m soil_moisture_0_to_7cm vapour_pressure_deficit et0_fao_evapotranspiration
Output: cell_id <TAB> date <TAB> p0,p1,...,p17   (partial aggregate, see FIELDS in j1_reducer.py)

The value is a *mergeable* partial aggregate (counts, sums, max, min), so the reducer code
can also run as a combiner: merging partials in any order gives the same final result.
"""
import sys

HDW_T, HDW_RH, HDW_WIND = 30.0, 30.0, 20.0  # "hot-dry-windy" hour: T>=30 C, RH<=30 %, wind>=20 km/h


def num(s):
    return float(s) if s != "" else None


def fmt(x):
    return "" if x is None else repr(x)


def counter(name):
    sys.stderr.write("reporter:counter:NAR_J1,%s,1\n" % name)


for line in sys.stdin:
    f = line.rstrip("\n").split("\t")
    if len(f) != 12:
        counter("bad_lines")
        continue
    cell, time = f[0], f[1]
    t, rh, p, w, g, sm, vpd, et0 = (num(f[i]) for i in (2, 3, 5, 6, 7, 9, 10, 11))
    hdw = 1 if (t is not None and rh is not None and w is not None
                and t >= HDW_T and rh <= HDW_RH and w >= HDW_WIND) else 0
    part = [
        1 if t is not None else 0, t, t, t if t is not None else 0.0,      # n_t t_max t_min t_sum
        1 if rh is not None else 0, rh, rh if rh is not None else 0.0,     # n_rh rh_min rh_sum
        1 if w is not None else 0, w, w if w is not None else 0.0,         # n_w w_max w_sum
        g,                                                                 # g_max
        p if p is not None else 0.0,                                       # p_sum
        1 if sm is not None else 0, sm if sm is not None else 0.0,         # n_sm sm_sum
        vpd,                                                               # vpd_max
        et0 if et0 is not None else 0.0,                                   # et0_sum
        hdw, 1,                                                            # hdw_hours n_hours
    ]
    print("%s\t%s\t%s" % (cell, time[:10], ",".join(fmt(x) for x in part)))
