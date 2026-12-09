"""S02 - Load the raw data into the HDFS data lake (idempotent: safe to re-run).

Layout (Hive-style partitions so jobs can read one year or all of them):
  /nar/ref/grid/grid.tsv
  /nar/raw/firms/firms_viirs.tsv
  /nar/raw/weather/year=<YYYY>/weather_<YYYY>.tsv
Each directory also gets a `_schema.tsv` (column names). HDFS files carry NO header line,
so MapReduce mappers never have to skip one; Hadoop ignores files starting with `_`.

Small-files problem: the download produced 98 files x 5 years of ~650 KB. Uploading them
as is would use 490 blocks of 128 MB that are 99 % empty, 490 NameNode objects and 490 map
tasks. We merge them into one file per year (~65 MB) before the upload.

Only COMPLETE weather years (all grid cells on disk) are loaded; re-run the script after
the download finishes and it adds the missing years and skips what is already in HDFS.

Runs on the host; files go through the ./data bind mount (/root/nar/data in hadoop-master).
Run: python ingestion/load_hdfs.py [--force]
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
STAGE = os.path.join(DATA, "staging")
IN_CONTAINER = "/root/nar/data"
MASTER = "nar-hadoop-master"


def hdfs(cmd, check=True):
    """Run an `hdfs dfs` command inside the master container; return stdout."""
    env = dict(os.environ, MSYS_NO_PATHCONV="1")  # stop Git Bash rewriting /paths
    r = subprocess.run(["docker", "exec", MASTER, "bash", "-c", "hdfs dfs " + cmd],
                       capture_output=True, text=True, env=env)
    if check and r.returncode != 0:
        sys.exit("hdfs dfs %s failed:\n%s" % (cmd, r.stderr.strip()))
    return r


def exists(path):
    return hdfs("-test -e " + path, check=False).returncode == 0


def put(local_path, hdfs_dir, name, header, force):
    """Write `local_path` without its header to hdfs_dir/name, plus hdfs_dir/_schema.tsv."""
    target = hdfs_dir + "/" + name
    if exists(target) and not force:
        print("skip (already in HDFS):", target)
        return
    os.makedirs(STAGE, exist_ok=True)
    body = os.path.join(STAGE, name)
    schema = os.path.join(STAGE, name + ".schema")
    with open(schema, "w", encoding="utf-8", newline="\n") as f:
        f.write(header)
    if body != local_path:
        shutil.copyfile(local_path, body)
    rel = lambda p: IN_CONTAINER + "/" + os.path.relpath(p, DATA).replace(os.sep, "/")  # noqa: E731
    hdfs("-mkdir -p " + hdfs_dir)
    hdfs("-put -f %s %s" % (rel(body), target))
    hdfs("-put -f %s %s/_schema.tsv" % (rel(schema), hdfs_dir))
    os.remove(body), os.remove(schema)
    print("loaded:", target)


def strip_header(src, dst):
    """Copy src to dst without its first line; return that line."""
    with open(src, encoding="utf-8") as fi, open(dst, "w", encoding="utf-8", newline="\n") as fo:
        header = fi.readline()
        shutil.copyfileobj(fi, fo)
    return header


def merge_year(year, cells):
    """Concatenate one year's per-cell files (no headers) into staging; return (path, header)."""
    os.makedirs(STAGE, exist_ok=True)
    out = os.path.join(STAGE, "weather_%d.tsv" % year)
    header = None
    with open(out, "w", encoding="utf-8", newline="\n") as fo:
        for cell in cells:
            with open(os.path.join(DATA, "raw", "weather", str(year), cell + ".tsv"), encoding="utf-8") as fi:
                h = fi.readline()
                header = header or h
                shutil.copyfileobj(fi, fo)
    return out, header


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="overwrite files already in HDFS")
    args = ap.parse_args()

    with open(os.path.join(DATA, "ref", "grid.tsv"), encoding="utf-8") as f:
        next(f)
        cells = [line.split("\t", 1)[0] for line in f]

    # 1. reference grid and fires: small, one file each
    for src, hdir, name in [(os.path.join(DATA, "ref", "grid.tsv"), "/nar/ref/grid", "grid.tsv"),
                            (os.path.join(DATA, "raw", "firms", "firms_viirs.tsv"), "/nar/raw/firms", "firms_viirs.tsv")]:
        if not os.path.exists(src):
            print("missing locally, skipped:", src)
            continue
        tmp = os.path.join(STAGE, name)
        os.makedirs(STAGE, exist_ok=True)
        header = strip_header(src, tmp)
        put(tmp, hdir, name, header, args.force)
        if os.path.exists(tmp):
            os.remove(tmp)

    # 2. weather: one merged file per complete year
    for ydir in sorted(glob.glob(os.path.join(DATA, "raw", "weather", "[0-9]" * 4))):
        year = int(os.path.basename(ydir))
        have = {os.path.basename(p)[:-4] for p in glob.glob(os.path.join(ydir, "c_*.tsv"))}
        missing = [c for c in cells if c not in have]
        hdir = "/nar/raw/weather/year=%d" % year
        if missing:
            print("weather %d incomplete (%d/%d cells), not loaded yet" % (year, len(cells) - len(missing), len(cells)))
            continue
        if exists(hdir + "/weather_%d.tsv" % year) and not args.force:
            print("skip (already in HDFS):", hdir)
            continue
        path, header = merge_year(year, cells)
        put(path, hdir, "weather_%d.tsv" % year, header, args.force)

    print(hdfs("-du -h /nar").stdout)


if __name__ == "__main__":
    main()
