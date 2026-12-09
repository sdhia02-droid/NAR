"""S04 - Recompute some features by hand (pandas, no Spark windows) for random rows.

Checks rain_7d/30d/90d, days_since_rain, t_max_7d, fire_7d, fire_365d, nb_fire_cells,
nb_fire_7d, t_max_anom and label on N random rows of /nar/features/daily.

Run: spark-submit --master local[4] /opt/nar/spark/checks/check_features_manual.py --n 200 --train-years 2021
"""
import argparse
import sys

import pandas as pd

sys.path.insert(0, "/opt/nar/spark")
from pyspark.sql import SparkSession  # noqa: E402

from features import DRY_CAP, RAIN_MM, load_inputs  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--train-years", default="2020,2021,2022")
    a = ap.parse_args()
    spark = SparkSession.builder.appName("NAR S04 manual check").getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    weather, fires, grid = [x.toPandas() for x in load_inputs(spark)]
    feats = spark.read.parquet("hdfs://hadoop-master:9000/nar/features/daily").toPandas()
    rows = feats.sample(a.n, random_state=7)

    for t in (weather, fires):
        t["date"] = pd.to_datetime(t["date"])
    # the feature frame only spans the days that have weather: fires outside it are not "history"
    lo, hi = weather.date.min(), weather.date.max()
    inside = fires[(fires.date >= lo) & (fires.date <= hi)]
    fire_days = set(zip(inside.cell_id, inside.date))
    weather = weather.set_index(["cell_id", "date"]).sort_index()
    train = weather[weather.index.get_level_values("date").year.isin([int(y) for y in a.train_years.split(",")])]
    g = grid.set_index("cell_id")

    def nbs(c):
        la, lo = g.loc[c, "lat"], g.loc[c, "lon"]
        m = (abs(g.lat - la) < 0.26) & (abs(g.lon - lo) < 0.26) & (g.index != c)
        return list(g.index[m])

    errors = {}
    for _, r in rows.iterrows():
        c, d = r.cell_id, pd.Timestamp(r.date)
        w = weather.loc[c]
        past = lambda k: w[(w.index > d - pd.Timedelta(days=k)) & (w.index <= d)]  # noqa: E731
        rainy = w[(w.index <= d) & (w.precip_sum > RAIN_MM)]
        dsr = min((d - rainy.index.max()).days, DRY_CAP) if len(rainy) else DRY_CAP
        fire_k = lambda cell, k: sum((cell, d - pd.Timedelta(days=i)) in fire_days for i in range(k))  # noqa: E731
        tm = train.loc[c]
        expected = {
            "rain_7d": past(7).precip_sum.sum(), "rain_30d": past(30).precip_sum.sum(),
            "rain_90d": past(90).precip_sum.sum(), "days_since_rain": dsr,
            "t_max_7d": past(7).t_max.mean(),
            "fire_7d": fire_k(c, 7), "fire_365d": fire_k(c, 365),
            "nb_fire_cells": sum((n, d) in fire_days for n in nbs(c)),
            "nb_fire_7d": sum(fire_k(n, 7) for n in nbs(c)),
            "t_max_anom": w.loc[d, "t_max"] - tm[tm.index.month == d.month].t_max.mean(),
            "label": int((c, d + pd.Timedelta(days=1)) in fire_days),
        }
        for k, v in expected.items():
            if abs(float(r[k]) - float(v)) > 1e-6:
                errors.setdefault(k, []).append((c, str(d.date()), r[k], v))

    for k in expected:
        print("%-16s %s" % (k, "OK" if k not in errors else "MISMATCH %d e.g. %s" % (len(errors[k]), errors[k][0])))
    print("MANUAL CHECK", "PASS" if not errors else "FAIL", "on %d random rows" % a.n)
    spark.stop()
    sys.exit(0 if not errors else 1)


if __name__ == "__main__":
    main()
