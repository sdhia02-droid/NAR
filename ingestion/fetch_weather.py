"""S01 - Download hourly ERA5 weather from the Open-Meteo archive API for every grid cell.

One request = one cell x one calendar year (10 variables), saved as
data/raw/weather/<year>/<cell_id>.tsv. Files are written atomically, so the script can be
stopped and restarted at any time: finished cell-years are skipped.

Open-Meteo free tier: 600 calls/min, 5 000/hour, 10 000/day, where a request longer than
2 weeks counts as several calls (1 cell-year ~ 26 calls). We therefore pace one request
every PACE_S seconds and, on HTTP 429, wait for the limit that was hit to reset
(minute, hour, or next UTC midnight for the daily limit).

Years are fetched in YEAR_ORDER so the roadmap fallback (2021-2024) is complete first.

Run   : python ingestion/fetch_weather.py            (all years)
        python ingestion/fetch_weather.py --years 2023 --limit 2   (quick test)
Output: data/raw/weather/<year>/<cell_id>.tsv  +  data/raw/weather/_progress.log
"""
import argparse
import datetime as dt
import os
import sys
import time

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingestion.config import load_env  # noqa: E402

API = "https://archive-api.open-meteo.com/v1/archive"
VARS = [
    "temperature_2m",            # degC
    "relative_humidity_2m",      # %
    "dew_point_2m",              # degC
    "precipitation",             # mm
    "wind_speed_10m",            # km/h
    "wind_gusts_10m",            # km/h
    "wind_direction_10m",        # deg
    "soil_moisture_0_to_7cm",    # m3/m3
    "vapour_pressure_deficit",   # kPa
    "et0_fao_evapotranspiration",  # mm
]
YEAR_ORDER = [2021, 2022, 2023, 2024, 2020]
PACE_S = 20  # 3 cell-years/min ~ 4 700 weighted calls/hour, under the 5 000/hour cap
OUT = os.path.join(ROOT, "data", "raw", "weather")
LOG = os.path.join(OUT, "_progress.log")


def log(msg):
    line = "%s  %s" % (dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg)
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def read_grid():
    with open(os.path.join(ROOT, "data", "ref", "grid.tsv"), encoding="utf-8") as f:
        next(f)
        return [(c, float(la), float(lo)) for c, la, lo, *_ in (l.rstrip("\n").split("\t") for l in f)]


def wait_for_limit(text):
    """Sleep until the rate limit named in Open-Meteo's 429 message resets."""
    t = text.lower()
    now = dt.datetime.now(dt.timezone.utc)
    if "daily" in t:
        reset = (now + dt.timedelta(days=1)).replace(hour=0, minute=3, second=0, microsecond=0)
    elif "hourly" in t:
        reset = (now + dt.timedelta(hours=1)).replace(minute=2, second=0, microsecond=0)
    else:
        reset = now + dt.timedelta(seconds=65)
    secs = (reset - now).total_seconds()
    log("rate limit (%s) -> sleeping %.0f min until %s UTC" % (text.strip()[:80], secs / 60, reset.strftime("%H:%M")))
    time.sleep(secs)


def fetch(cell, lat, lon, year, start, end, session):
    params = {
        "latitude": lat, "longitude": lon,
        "start_date": max(start, "%d-01-01" % year), "end_date": min(end, "%d-12-31" % year),
        "hourly": ",".join(VARS), "models": "era5", "timezone": "GMT",
    }
    for attempt in range(8):
        try:
            r = session.get(API, params=params, timeout=120)
        except requests.RequestException as e:
            log("network error %s %d: %s (retry)" % (cell, year, e))
            time.sleep(30 * (attempt + 1))
            continue
        if r.status_code == 429:
            wait_for_limit(r.json().get("reason", r.text) if r.headers.get("content-type", "").startswith("application/json") else r.text)
            continue
        if r.status_code != 200:
            log("HTTP %d %s %d: %s (retry)" % (r.status_code, cell, year, r.text[:200]))
            time.sleep(30 * (attempt + 1))
            continue
        return r.json()["hourly"]
    raise RuntimeError("giving up on %s %d" % (cell, year))


def write_tsv(path, cell, hourly):
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("cell_id\ttime\t" + "\t".join(VARS) + "\n")
        cols = [hourly[v] for v in VARS]
        for i, t in enumerate(hourly["time"]):
            vals = ["" if c[i] is None else repr(c[i]) for c in cols]
            f.write("%s\t%s\t%s\n" % (cell, t, "\t".join(vals)))
    os.replace(tmp, path)
    return len(hourly["time"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", type=int, nargs="*", default=YEAR_ORDER)
    ap.add_argument("--limit", type=int, default=0, help="max cells per year (testing)")
    args = ap.parse_args()

    env = load_env()
    start, end = env["START_DATE"], env["END_DATE"]
    grid = read_grid()
    if args.limit:
        grid = grid[: args.limit]
    os.makedirs(OUT, exist_ok=True)
    session = requests.Session()
    session.headers["User-Agent"] = "nar-student-project/0.1"

    todo = [(y, c) for y in args.years for c in grid
            if not os.path.exists(os.path.join(OUT, str(y), c[0] + ".tsv"))]
    log("start: %d cell-years to fetch (%d already on disk)" % (len(todo), len(args.years) * len(grid) - len(todo)))
    for k, (year, (cell, lat, lon)) in enumerate(todo, 1):
        t0 = time.time()
        os.makedirs(os.path.join(OUT, str(year)), exist_ok=True)
        hourly = fetch(cell, lat, lon, year, start, end, session)
        n = write_tsv(os.path.join(OUT, str(year), cell + ".tsv"), cell, hourly)
        log("[%d/%d] %d %s rows=%d" % (k, len(todo), year, cell, n))
        if k < len(todo):
            time.sleep(max(0, PACE_S - (time.time() - t0)))
    log("done")


if __name__ == "__main__":
    main()
