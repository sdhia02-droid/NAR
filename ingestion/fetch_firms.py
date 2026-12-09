"""S01 - Download NASA FIRMS VIIRS active-fire detections for the study area, 2020-2024.

FIRMS "area" API: /api/area/csv/<MAP_KEY>/<SOURCE>/<west,south,east,north>/<DAYS>/<DATE>
returns every detection inside the box for DAYS days starting at DATE (DAYS <= 5).

Two satellites carry VIIRS (S-NPP since 2012, NOAA-20 since 2018); using both doubles the
overpasses. For each one we prefer the Standard Processing archive (*_SP, science quality)
and fall back to Near Real Time (*_NRT) only for dates the SP archive does not cover yet;
the data_availability endpoint tells us where that boundary is.

The map key is read from .env and never printed or logged (URLs are logged without it).
FIRMS allows 5 000 transactions per 10 minutes; we stay far below with PACE_S.

Run   : python ingestion/fetch_firms.py
Output: data/raw/firms/firms_viirs.tsv  (one row per detection, + column `source`)
        data/raw/firms/_progress.log
"""
import csv
import datetime as dt
import io
import os
import sys
import time

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingestion.config import load_env  # noqa: E402

BASE = "https://firms.modaps.eosdis.nasa.gov/api"
SATELLITES = ["VIIRS_SNPP", "VIIRS_NOAA20"]
DAYS = 5
PACE_S = 1.0
OUT = os.path.join(ROOT, "data", "raw", "firms")
LOG = os.path.join(OUT, "_progress.log")


def log(msg):
    line = "%s  %s" % (dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg)
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def get(session, key, path):
    """GET BASE/path with the key substituted; the key never reaches logs or exceptions."""
    for attempt in range(6):
        try:
            r = session.get(BASE + path.replace("{KEY}", key), timeout=120)
        except requests.RequestException as e:
            log("network error on %s: %s (retry)" % (path, type(e).__name__))
            time.sleep(20 * (attempt + 1))
            continue
        if r.status_code == 200:
            return r.text
        log("HTTP %d on %s: %s (retry)" % (r.status_code, path, r.text[:120].replace(key, "***")))
        time.sleep(60 if r.status_code == 429 else 20 * (attempt + 1))
    raise RuntimeError("giving up on " + path)


def availability(session, key):
    """{source: (min_date, max_date)} from the data_availability endpoint."""
    text = get(session, key, "/data_availability/csv/{KEY}/all")
    out = {}
    for row in csv.DictReader(io.StringIO(text)):
        out[row["data_id"]] = (row["min_date"], row["max_date"])
    return out


def windows(start, end, days):
    d = start
    while d <= end:
        yield d, min(days, (end - d).days + 1)
        d += dt.timedelta(days=days)


def main():
    env = load_env()
    key = env.get("FIRMS_MAP_KEY", "")
    if not key:
        sys.exit("FIRMS_MAP_KEY is empty in .env: get a free key at "
                 "https://firms.modaps.eosdis.nasa.gov/api/map_key/ and paste it there.")
    bbox = "%s,%s,%s,%s" % (env["BBOX_WEST"], env["BBOX_SOUTH"], env["BBOX_EAST"], env["BBOX_NORTH"])
    start = dt.date.fromisoformat(env["START_DATE"])
    end = dt.date.fromisoformat(env["END_DATE"])
    os.makedirs(OUT, exist_ok=True)

    session = requests.Session()
    session.headers["User-Agent"] = "nar-student-project/0.1"
    avail = availability(session, key)
    log("availability: " + ", ".join("%s %s..%s" % (s, *avail[s]) for s in sorted(avail) if s.startswith("VIIRS")))

    header, rows, seen = None, [], set()
    for sat in SATELLITES:
        sp_max = dt.date.fromisoformat(avail.get(sat + "_SP", ("", "1900-01-01"))[1])
        for d, n in windows(start, end, DAYS):
            source = sat + ("_SP" if d + dt.timedelta(days=n - 1) <= sp_max else "_NRT")
            text = get(session, key, "/area/csv/{KEY}/%s/%s/%d/%s" % (source, bbox, n, d.isoformat()))
            reader = csv.reader(io.StringIO(text))
            h = next(reader, None)
            if not h or h[0] != "latitude":
                log("unexpected answer for %s %s: %s" % (source, d, text[:120].replace(key, "***")))
                continue
            header = header or h
            k = 0
            for r in reader:
                rec = dict(zip(h, r))
                uid = (rec["latitude"], rec["longitude"], rec["acq_date"], rec["acq_time"], sat)
                if uid in seen:  # SP/NRT windows can overlap at the boundary
                    continue
                seen.add(uid)
                rows.append([rec.get(c, "") for c in header] + [source])
                k += 1
            log("%s %s +%dd: %d detections (total %d)" % (source, d, n, k, len(rows)))
            time.sleep(PACE_S)

    path = os.path.join(OUT, "firms_viirs.tsv")
    with open(path + ".part", "w", encoding="utf-8", newline="\n") as f:
        f.write("\t".join(header + ["source"]) + "\n")
        for r in rows:
            f.write("\t".join(r) + "\n")
    os.replace(path + ".part", path)
    log("done: %d detections -> %s" % (len(rows), path))


if __name__ == "__main__":
    main()
