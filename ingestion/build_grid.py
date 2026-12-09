"""S01 - Build the NAR analysis grid: 0.25 deg cells over north Tunisia, land cells only.

Cell centres sit on multiples of 0.25 deg, i.e. exactly on the ERA5 grid nodes that
Open-Meteo serves, so each cell gets "its own" reanalysis time series.

A cell is kept when at least MIN_LAND_FRAC of it lies inside Tunisia (estimated with a
10 x 10 sub-sample). Its governorate is the one covering most of those sub-points.

Input : data/ref/tun_adm1.geojson   (geoBoundaries gbOpen TUN ADM1, ODbL 1.0)
Output: data/ref/grid.tsv           cell_id, lat, lon, governorate, land_frac
Run   : python -I ingestion/build_grid.py
"""
import json
import os
import sys
from collections import Counter

import numpy as np
from matplotlib.path import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingestion.config import load_env  # noqa: E402

env = load_env()
WEST, SOUTH = float(env["BBOX_WEST"]), float(env["BBOX_SOUTH"])
EAST, NORTH = float(env["BBOX_EAST"]), float(env["BBOX_NORTH"])
STEP = float(env["GRID_STEP"])
MIN_LAND_FRAC = 0.15
SUB = 10  # sub-samples per side

REF = os.path.join(ROOT, "data", "ref")


def load_polygons(path):
    """Return [(governorate, [matplotlib Path, ...])] from a GeoJSON of (Multi)Polygons."""
    with open(path, encoding="utf-8") as f:
        gj = json.load(f)
    out = []
    for feat in gj["features"]:
        name = feat["properties"]["shapeName"]
        geom = feat["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        # outer ring only: Tunisian governorates have no holes that matter at 0.25 deg
        out.append((name, [Path(np.asarray(p[0])) for p in polys]))
    return out


def main():
    govs = load_polygons(os.path.join(REF, "tun_adm1.geojson"))
    lons = np.round(np.arange(WEST, EAST + 1e-9, STEP), 4)
    lats = np.round(np.arange(SOUTH, NORTH + 1e-9, STEP), 4)
    offs = (np.arange(SUB) + 0.5) / SUB * STEP - STEP / 2

    rows = []
    for lat in lats:
        for lon in lons:
            pts = np.array([(lon + dx, lat + dy) for dy in offs for dx in offs])
            hits = Counter()
            for name, paths in govs:
                inside = np.zeros(len(pts), dtype=bool)
                for p in paths:
                    inside |= p.contains_points(pts)
                if inside.any():
                    hits[name] = int(inside.sum())
            land_frac = sum(hits.values()) / float(len(pts))
            if land_frac >= MIN_LAND_FRAC:
                gov = hits.most_common(1)[0][0]
                cell_id = "c_%04d_%04d" % (round(lat * 100), round(lon * 100))
                rows.append((cell_id, lat, lon, gov, round(land_frac, 2)))

    out = os.path.join(REF, "grid.tsv")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("cell_id\tlat\tlon\tgovernorate\tland_frac\n")
        for r in rows:
            f.write("%s\t%.2f\t%.2f\t%s\t%.2f\n" % r)

    print("candidate nodes:", len(lats) * len(lons), "| land cells kept:", len(rows))
    for gov, n in Counter(r[3] for r in rows).most_common():
        print("  %-12s %d" % (gov, n))
    print("written:", out)


if __name__ == "__main__":
    main()
