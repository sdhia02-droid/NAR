"""Shared helpers for the ML step: copy tables out of HDFS, load them, define the time split.

The ML runs on the host (scikit-learn, LightGBM). The data stays in HDFS as the reference copy;
we copy it to data/ through the Hadoop container, whose /root/nar/data is the host's data/ folder.
"""
import os
import shutil
import subprocess

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
MASTER = "nar-hadoop-master"

# Final split (D07). Dates are the day D of the row; the label is D+1.
SPLITS = {
    "final": {"train": ("2020-01-01", "2022-12-31"),
              "valid": ("2023-01-01", "2023-05-31"),
              "test": ("2023-06-01", "2024-12-31")},
    # Same logic, shifted one year back, while 2023-2024 weather is still downloading (D28).
    "dev": {"train": ("2020-01-01", "2021-12-31"),
            "valid": ("2022-01-01", "2022-05-31"),
            "test": ("2022-06-01", "2022-12-31")},
}


def hdfs(*args):
    env = dict(os.environ, MSYS_NO_PATHCONV="1")
    return subprocess.run(["docker", "exec", MASTER, "hdfs", "dfs", *args], check=True,
                          capture_output=True, text=True, env=env).stdout


def hdfs_get(src, dst_rel):
    """Copy an HDFS file or folder to data/<dst_rel> (replaced if present)."""
    local = os.path.join(DATA, dst_rel)
    if os.path.isdir(local):
        shutil.rmtree(local)
    elif os.path.exists(local):
        os.remove(local)
    os.makedirs(os.path.dirname(local), exist_ok=True)
    hdfs("-get", src, "/root/nar/data/" + dst_rel.replace(os.sep, "/"))
    return local


def hdfs_put(local, dst):
    rel = os.path.relpath(local, DATA).replace(os.sep, "/")
    hdfs("-mkdir", "-p", os.path.dirname(dst) if not dst.endswith("/") else dst)
    hdfs("-put", "-f", "/root/nar/data/" + rel, dst)


def load_features(refresh=True):
    path = hdfs_get("/nar/features/daily", "features/daily") if refresh else os.path.join(DATA, "features", "daily")
    df = pd.read_parquet(path)
    df["date"] = pd.to_datetime(df["date"])
    df["target_date"] = pd.to_datetime(df["target_date"])
    df["year"] = df["year"].astype(int)
    return df.sort_values(["date", "cell_id"]).reset_index(drop=True)


def load_climatology(refresh=True):
    path = hdfs_get("/nar/clean/climatology/part-00000", "clean/climatology.tsv") if refresh \
        else os.path.join(DATA, "clean", "climatology.tsv")
    return pd.read_csv(path, sep="\t", header=None, names=["cell_id", "month", "days", "fire_days", "p_fire"])


def split(df, name):
    out = {}
    for part, (a, b) in SPLITS[name].items():
        out[part] = df[(df.date >= a) & (df.date <= b)].reset_index(drop=True)
    return out
