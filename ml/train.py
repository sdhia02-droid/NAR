"""S05 - Train and compare fire-risk models on a temporal split.

Baselines : B1 climatology p_fire(cell, month of D+1) from J4 (training years only)
            B2 hot-dry-windy index of day D = vpd_max x wind_max (Srock et al. 2018)
Models    : logistic regression, Random Forest, LightGBM
Metrics   : PR-AUC, recall@top 10% of cells per day, Brier score (calibration), ROC-AUC

Validation is used for model choices only (LightGBM early stopping); the test period is
scored once at the end. Outputs go to data/models and data/outputs, then to HDFS.

Run: python -X utf8 ml/train.py --split dev
"""
import argparse
import json
import os
import platform
import time

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from common import DATA, SPLITS, hdfs_put, load_climatology, load_features, split
from metrics import evaluate

FEATURES = [  # same list as spark/features.py (governorate is categorical)
    "t_max", "t_min", "t_mean", "rh_min", "rh_mean", "wind_max", "wind_mean", "gust_max", "precip_sum",
    "sm_mean", "vpd_max", "et0_sum", "hdw_hours", "t_max_anom", "rh_min_anom", "sm_anom", "vpd_max_anom",
    "rain_7d", "rain_30d", "rain_90d", "days_since_rain", "sm_trend_7d", "t_max_7d", "rh_min_7d",
    "vpd_max_7d", "hdw_hours_7d", "fire", "n_det", "frp_sum", "fire_7d", "fire_365d", "nb_fire_cells",
    "nb_frp", "nb_fire_3d", "nb_fire_7d", "doy", "month", "dow", "is_weekend", "lat", "lon", "land_frac",
    "governorate"]
CAT = ["governorate"]
NUM = [f for f in FEATURES if f not in CAT]
SEED = 42


def baseline_climatology(df, clim):
    c = clim.assign(month=clim.month.astype(int))[["cell_id", "month", "p_fire"]]
    m = df[["cell_id"]].assign(month=df.target_date.dt.month).merge(c, on=["cell_id", "month"], how="left")
    return m.p_fire.fillna(0).to_numpy()


def baseline_hdw(df):
    return (df.vpd_max * df.wind_max).to_numpy()


def make_models():
    onehot = OneHotEncoder(handle_unknown="ignore")
    lr = make_pipeline(ColumnTransformer([("num", StandardScaler(), NUM), ("cat", onehot, CAT)]),
                       LogisticRegression(C=0.1, max_iter=2000))
    rf = make_pipeline(ColumnTransformer([("num", "passthrough", NUM), ("cat", onehot, CAT)]),
                       RandomForestClassifier(n_estimators=400, min_samples_leaf=20, max_features="sqrt",
                                              n_jobs=-1, random_state=SEED))
    return {"logreg": lr, "random_forest": rf}


def as_lgb(df, cats):
    x = df[FEATURES].copy()
    x["governorate"] = pd.Categorical(x["governorate"], categories=cats)
    return x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="final", choices=SPLITS)
    ap.add_argument("--no-refresh", action="store_true", help="use the local copy, do not re-read HDFS")
    a = ap.parse_args()
    refresh = not a.no_refresh

    df = load_features(refresh)
    clim = load_climatology(refresh)
    parts = split(df, a.split)
    tr, va, te = parts["train"], parts["valid"], parts["test"]
    for k, p in parts.items():
        print("%-5s %s -> %s  rows=%6d  fires=%4d" % (k, p.date.min().date(), p.date.max().date(), len(p), p.label.sum()))
    assert len(tr) and len(va) and len(te), "a split part is empty: is the data loaded for these dates?"

    results, scores = [], {}

    def record(name, part, s, is_proba=True):
        r = evaluate(part.date, part.label, s, is_proba)
        r.update(model=name, set="valid" if part is va else "test")
        results.append(r)

    for part in (va, te):
        record("B1_climatology", part, baseline_climatology(part, clim))
        record("B2_hot_dry_windy", part, baseline_hdw(part), is_proba=False)
    scores["B1_climatology"] = baseline_climatology(te, clim)
    scores["B2_hot_dry_windy"] = baseline_hdw(te)

    fitted = {}
    for name, model in make_models().items():
        t = time.time()
        model.fit(tr[FEATURES], tr.label)
        print("%-14s trained in %.1fs" % (name, time.time() - t))
        fitted[name] = model
        for part in (va, te):
            record(name, part, model.predict_proba(part[FEATURES])[:, 1])
        scores[name] = model.predict_proba(te[FEATURES])[:, 1]

    cats = sorted(df.governorate.unique())
    params = dict(objective="binary", learning_rate=0.03, num_leaves=15, min_child_samples=40,
                  feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0,
                  seed=SEED, verbose=-1, deterministic=True, force_row_wise=True)
    t = time.time()
    dtr = lgb.Dataset(as_lgb(tr, cats), tr.label)
    dva = lgb.Dataset(as_lgb(va, cats), va.label, reference=dtr)
    booster = lgb.train(params, dtr, num_boost_round=2000, valid_sets=[dva],
                        callbacks=[lgb.early_stopping(100, verbose=False)])
    print("%-14s trained in %.1fs, best iteration %d" % ("lightgbm", time.time() - t, booster.best_iteration))
    for part in (va, te):
        record("lightgbm", part, booster.predict(as_lgb(part, cats), num_iteration=booster.best_iteration))
    scores["lightgbm"] = booster.predict(as_lgb(te, cats), num_iteration=booster.best_iteration)

    # ---------------------------------------------------------------- outputs
    res = pd.DataFrame(results)[["set", "model", "pr_auc", "recall_top10", "brier", "roc_auc", "positives", "base_rate"]]
    res = res.sort_values(["set", "pr_auc"], ascending=[False, False])
    out = os.path.join(DATA, "outputs")
    models = os.path.join(DATA, "models")
    os.makedirs(out, exist_ok=True), os.makedirs(models, exist_ok=True)
    res.to_csv(os.path.join(out, "s05_results.csv"), index=False)

    imp = pd.DataFrame({"feature": booster.feature_name(),
                        "gain": booster.feature_importance("gain", iteration=booster.best_iteration)})
    imp["gain_pct"] = 100 * imp.gain / imp.gain.sum()
    imp.sort_values("gain", ascending=False).to_csv(os.path.join(out, "s05_importance.csv"), index=False)

    pred = te[["cell_id", "date", "target_date", "label", "lat", "lon", "governorate"]].copy()
    for k, v in scores.items():
        pred["score_" + k] = v
    pred["risk"] = pred["score_lightgbm"]
    pred_path = os.path.join(out, "predictions_%s.parquet" % a.split)
    pred.to_parquet(pred_path, index=False)

    model_path = os.path.join(models, "lightgbm_%s.txt" % a.split)
    booster.save_model(model_path, num_iteration=booster.best_iteration)
    joblib.dump(fitted, os.path.join(models, "sklearn_%s.joblib" % a.split))
    test_res = res[res.set == "test"].set_index("model")
    meta = {
        "model": "lightgbm", "split_name": a.split, "split": SPLITS[a.split],
        "rows": {k: int(len(p)) for k, p in parts.items()},
        "positives": {k: int(p.label.sum()) for k, p in parts.items()},
        "features": FEATURES, "categorical": CAT, "governorate_categories": cats,
        "params": params, "best_iteration": int(booster.best_iteration),
        "test_metrics": test_res.loc["lightgbm", ["pr_auc", "recall_top10", "brier", "roc_auc"]].to_dict(),
        "versions": {"python": platform.python_version(), "lightgbm": lgb.__version__,
                     "sklearn": sklearn.__version__, "pandas": pd.__version__},
        "trained_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    meta_path = os.path.join(models, "lightgbm_%s.json" % a.split)
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    for p, dst in ((model_path, "/nar/models/"), (meta_path, "/nar/models/"), (pred_path, "/nar/outputs/predictions/")):
        hdfs_put(p, dst)

    pd.set_option("display.width", 140)
    print("\n", res.to_string(index=False, float_format=lambda v: "%.4f" % v))
    print("\nTop features (gain %):")
    print(imp.sort_values("gain", ascending=False).head(10).to_string(index=False, float_format=lambda v: "%.1f" % v))
    t = test_res
    beats = all(t.loc["lightgbm", m] > t.loc[b, m] for b in ("B1_climatology", "B2_hot_dry_windy")
                for m in ("pr_auc", "recall_top10"))
    # New ignitions: fire on D+1 in a cell with no fire in the 7 days up to D (persistence can't help)
    new = (te.fire_7d == 0).to_numpy()
    rows = []
    for k, v in scores.items():
        r = evaluate(te.date[new], te.label[new], v[new], k != "B2_hot_dry_windy")
        rows.append({"model": k, "pr_auc_new": r["pr_auc"], "recall_top10_new": r["recall_top10"]})
    newres = pd.DataFrame(rows).sort_values("pr_auc_new", ascending=False)
    newres.to_csv(os.path.join(out, "s05_new_ignitions.csv"), index=False)
    print("\nNew ignitions only (no fire in the cell in the last 7 days): %d of %d test fires"
          % (te.label[new].sum(), te.label.sum()))
    print(newres.to_string(index=False, float_format=lambda v: "%.4f" % v))
    print("\nDONE-WHEN (LightGBM beats both baselines on PR-AUC and recall@10% on test):", "PASS" if beats else "FAIL")


if __name__ == "__main__":
    np.random.seed(SEED)
    main()
