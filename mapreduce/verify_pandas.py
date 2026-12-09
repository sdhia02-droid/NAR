"""S03 - Check the MapReduce outputs against an independent pandas computation.

J1: daily weather for one month (all 98 cells), recomputed from the local hourly files.
J2: fire cell-days for the whole period, recomputed from the local FIRMS file + grid
    (including the J3 persistent-source mask, recomputed in pandas).
J4: climatology for the training years, recomputed from the J1 and J2 outputs.
Pass = same keys and every value within 0.001 (outputs are printed with 2-4 decimals).

Run (host): python mapreduce/verify_pandas.py [--month 2021-07] [--train 2021]
"""
import argparse
import glob
import io
import os
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
TOL = 1e-3


def hdfs_table(path, names):
    env = dict(os.environ, MSYS_NO_PATHCONV="1")
    out = subprocess.run(["docker", "exec", "nar-hadoop-master", "bash", "-c", "hdfs dfs -cat %s/part-*" % path],
                         capture_output=True, text=True, env=env, check=True).stdout
    return pd.read_csv(io.StringIO(out), sep="\t", names=names, dtype={"month": str})


def compare(name, mr, pd_, keys):
    m = mr.merge(pd_, on=keys, how="outer", suffixes=("_mr", "_pd"), indicator=True)
    only = (m["_merge"] != "both").sum()
    worst, worst_col = 0.0, None
    for c in [c for c in mr.columns if c not in keys]:
        d = (m[c + "_mr"] - m[c + "_pd"]).abs().max()
        if d > worst:
            worst, worst_col = d, c
    ok = only == 0 and worst <= TOL
    print("%-3s %s  rows MR=%d pandas=%d  keys in only one side=%d  max |diff|=%.2g (%s)"
          % (name, "PASS" if ok else "FAIL", len(mr), len(pd_), only, worst, worst_col))
    return ok


def check_j1(month):
    year = month[:4]
    cols = ["cell_id", "time", "t", "rh", "dew", "p", "w", "g", "wdir", "sm", "vpd", "et0"]
    h = pd.concat(pd.read_csv(f, sep="\t", header=0, names=cols)
                  for f in glob.glob(os.path.join(DATA, "raw", "weather", year, "c_*.tsv")))
    h = h[h.time.str.startswith(month)].copy()
    h["date"] = h.time.str[:10]
    h["hdw"] = ((h.t >= 30) & (h.rh <= 30) & (h.w >= 20)).astype(int)
    g = h.groupby(["cell_id", "date"])
    ref = pd.DataFrame({
        "n_hours": g.size(), "t_max": g.t.max(), "t_min": g.t.min(), "t_mean": g.t.mean(),
        "rh_min": g.rh.min(), "rh_mean": g.rh.mean(), "wind_max": g.w.max(), "wind_mean": g.w.mean(),
        "gust_max": g.g.max(), "precip_sum": g.p.sum(), "sm_mean": g.sm.mean(), "vpd_max": g.vpd.max(),
        "et0_sum": g.et0.sum(), "hdw_hours": g.hdw.sum()}).reset_index()
    names = ["cell_id", "date"] + list(ref.columns[2:])
    mr = hdfs_table("/nar/clean/weather_daily", names)
    mr = mr[mr.date.str.startswith(month)]
    return compare("J1", mr, ref, ["cell_id", "date"]), mr


def check_j2():
    grid = pd.read_csv(os.path.join(DATA, "ref", "grid.tsv"), sep="\t")
    f = pd.read_csv(os.path.join(DATA, "raw", "firms", "firms_viirs.tsv"), sep="\t")
    f = f[(f["type"] == 0) & (f.confidence != "l")].copy()
    # J3 recomputed: ~1 km spots active on >= 10 distinct days in one year are not wildfires
    f["spot"] = ["%.2f,%.2f" % (a, b) for a, b in zip(f.latitude, f.longitude)]
    days = f.groupby(["spot", f.acq_date.str[:4]]).acq_date.nunique()
    persistent = set(days[days >= 10].index.get_level_values(0))
    f = f[~f.spot.isin(persistent)].copy()
    print("    pandas: %d persistent spots, %d spot-years" % (len(persistent), int((days >= 10).sum())))
    f["lat"] = (np.round(f.latitude * 4) / 4).round(2)
    f["lon"] = (np.round(f.longitude * 4) / 4).round(2)
    f = f.merge(grid[["cell_id", "lat", "lon"]], on=["lat", "lon"], how="inner")
    f["snpp"] = f.source.str.startswith("VIIRS_SNPP").astype(int)
    f["noaa20"] = f.source.str.startswith("VIIRS_NOAA20").astype(int)
    f["night"] = (f.daynight == "N").astype(int)
    g = f.groupby(["cell_id", "acq_date"])
    ref = pd.DataFrame({"n_det": g.size(), "frp_sum": g.frp.sum(), "frp_max": g.frp.max(),
                        "n_snpp": g.snpp.sum(), "n_noaa20": g.noaa20.sum(), "n_night": g.night.sum()}
                       ).reset_index().rename(columns={"acq_date": "date"})
    mr = hdfs_table("/nar/clean/fires_daily", ["cell_id", "date"] + list(ref.columns[2:]))
    return compare("J2", mr, ref, ["cell_id", "date"]), mr


def check_j4(train, fires):
    names = ["cell_id", "date", "n_hours"]
    daily = hdfs_table("/nar/clean/weather_daily", names + ["c%d" % i for i in range(13)])[["cell_id", "date"]]
    daily = daily[daily.date.str[:4].isin(train)].copy()
    fire_days = set(zip(fires.cell_id, fires.date))
    daily["fire"] = [int(k in fire_days) for k in zip(daily.cell_id, daily.date)]
    daily["month"] = daily.date.str[5:7]
    g = daily.groupby(["cell_id", "month"])
    ref = pd.DataFrame({"days": g.size(), "fire_days": g.fire.sum()}).reset_index()
    ref["p_fire"] = ref.fire_days / ref.days
    mr = hdfs_table("/nar/clean/climatology", ["cell_id", "month", "days", "fire_days", "p_fire"])
    return compare("J4", mr, ref, ["cell_id", "month"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", default="2021-07")
    ap.add_argument("--train", default="2020,2021,2022")
    ap.add_argument("--skip-j4", action="store_true")
    a = ap.parse_args()
    ok1, _ = check_j1(a.month)
    ok2, fires = check_j2()
    ok4 = True if a.skip_j4 else check_j4(a.train.split(","), fires)
    sys.exit(0 if ok1 and ok2 and ok4 else 1)


if __name__ == "__main__":
    main()
