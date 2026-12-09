"""S05 - Group fire cell-days into fire events (one event = one fire spreading in space and time).

Two fire cell-days belong to the same event when their cells touch (8-neighbourhood, 0.25 deg)
and their dates are at most GAP_DAYS apart. Connected components are found with union-find.

Input : /nar/clean/fires_daily (J2), /nar/ref/grid
Output: data/outputs/fire_events.csv and /nar/outputs/fire_events/fire_events.csv

Run: python -X utf8 ml/fire_events.py
"""
import os

import pandas as pd

from common import DATA, hdfs_get, hdfs_put

GAP_DAYS = 0  # days allowed WITHOUT detection inside one event (0 = consecutive days only; 1 chained whole seasons, D29)


def find(parent, i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


def main():
    f = pd.read_csv(hdfs_get("/nar/clean/fires_daily/part-00000", "clean/fires_daily.tsv"), sep="\t", header=None,
                    names=["cell_id", "date", "n_det", "frp_sum", "frp_max", "n_snpp", "n_noaa20", "n_night"])
    g = pd.read_csv(hdfs_get("/nar/ref/grid/grid.tsv", "staging/grid_hdfs.tsv"), sep="\t", header=None,
                    names=["cell_id", "lat", "lon", "governorate", "land_frac"])
    f = f.merge(g, on="cell_id").assign(date=lambda d: pd.to_datetime(d.date)).sort_values("date").reset_index(drop=True)
    f["dayn"] = (f.date - pd.Timestamp("2020-01-01")).dt.days
    f["i"] = (f.lat / 0.25).round().astype(int)
    f["j"] = (f.lon / 0.25).round().astype(int)

    parent = list(range(len(f)))
    index = {(r.i, r.j, r.dayn): k for k, r in enumerate(f.itertuples())}
    for k, r in enumerate(f.itertuples()):
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for dd in range(0, GAP_DAYS + 2):  # look back only: each pair is seen once
                    if dd == 0 and (di, dj) <= (0, 0):
                        continue
                    o = index.get((r.i + di, r.j + dj, r.dayn - dd))
                    if o is not None:
                        a, b = find(parent, k), find(parent, o)
                        if a != b:
                            parent[a] = b
    f["root"] = [find(parent, k) for k in range(len(f))]

    ev = (f.groupby("root")
            .agg(start=("date", "min"), end=("date", "max"), n_cell_days=("cell_id", "size"),
                 n_cells=("cell_id", "nunique"), n_det=("n_det", "sum"), frp_sum=("frp_sum", "sum"),
                 frp_max=("frp_max", "max"), lat=("lat", "mean"), lon=("lon", "mean"),
                 governorate=("governorate", lambda s: s.mode().iloc[0]),
                 cells=("cell_id", lambda s: ",".join(sorted(set(s)))))
            .sort_values(["start", "frp_sum"], ascending=[True, False]).reset_index(drop=True))
    ev["duration_days"] = (ev.end - ev.start).dt.days + 1
    ev.insert(0, "event_id", ["ev_%s_%03d" % (d.strftime("%Y%m%d"), n) for n, d in
                              zip(ev.groupby("start").cumcount(), ev.start)])
    for c in ("start", "end"):
        ev[c] = ev[c].dt.strftime("%Y-%m-%d")
    path = os.path.join(DATA, "outputs", "fire_events.csv")
    ev.to_csv(path, index=False)
    hdfs_put(path, "/nar/outputs/fire_events/")

    assert ev.n_cell_days.sum() == len(f), "every fire cell-day must belong to exactly one event"
    print("fire cell-days %d -> events %d" % (len(f), len(ev)))
    print("events per year:", ev.start.str[:4].value_counts().sort_index().to_dict())
    print("size: %d single-cell-day events, %d events of >= 5 cell-days, largest %d cell-days"
          % ((ev.n_cell_days == 1).sum(), (ev.n_cell_days >= 5).sum(), ev.n_cell_days.max()))
    print(ev.sort_values("frp_sum", ascending=False).head(5)[
        ["event_id", "start", "end", "duration_days", "n_cells", "n_det", "frp_sum", "governorate"]].to_string(index=False))


if __name__ == "__main__":
    main()
