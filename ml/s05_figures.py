"""S05 - Figures for the presentation from the test predictions.

Outputs: presentation/fig_s05_pr.png, fig_s05_recall_k.png, fig_s05_importance.png, fig_s05_calibration.png
Run: python -X utf8 ml/s05_figures.py --split dev
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import precision_recall_curve  # noqa: E402

from common import DATA, ROOT  # noqa: E402
from metrics import recall_at_top  # noqa: E402

OUT = os.path.join(ROOT, "presentation")
COL = {"lightgbm": "#c0392b", "logreg": "#e67e22", "random_forest": "#8e44ad",
       "B1_climatology": "#2c3e50", "B2_hot_dry_windy": "#95a5a6"}
NAME = {"lightgbm": "LightGBM", "logreg": "Logistic regression", "random_forest": "Random Forest",
        "B1_climatology": "Baseline: climatology", "B2_hot_dry_windy": "Baseline: hot-dry-windy index"}


def style(ax, title, xl, yl):
    ax.set_title(title, loc="left", fontsize=11)
    ax.set_xlabel(xl), ax.set_ylabel(yl)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name))
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="final")
    a = ap.parse_args()
    p = pd.read_parquet(os.path.join(DATA, "outputs", "predictions_%s.parquet" % a.split))
    models = [m for m in NAME if "score_" + m in p]
    period = "%s to %s" % (p.date.min().date(), p.date.max().date())

    fig, ax = plt.subplots(figsize=(6.5, 4.2), dpi=150)
    for m in models:
        pr, rc, _ = precision_recall_curve(p.label, p["score_" + m])
        ax.plot(rc, pr, color=COL[m], lw=2 if m == "lightgbm" else 1.3, label=NAME[m])
    ax.axhline(p.label.mean(), color="#bbb", ls=":", lw=1, label="random guess")
    ax.legend(frameon=False, fontsize=8)
    style(ax, "Precision-recall on the test period (%s)" % period, "recall", "precision")
    save(fig, "fig_s05_pr.png")

    fig, ax = plt.subplots(figsize=(6.5, 4.2), dpi=150)
    ks = np.arange(0.02, 0.52, 0.02)
    for m in models:
        ax.plot(100 * ks, [100 * recall_at_top(p.date, p.label, p["score_" + m], k) for k in ks],
                color=COL[m], lw=2 if m == "lightgbm" else 1.3, label=NAME[m])
    ax.plot(100 * ks, 100 * ks, color="#bbb", ls=":", lw=1, label="random choice")
    ax.axvline(10, color="#ddd", lw=1)
    ax.legend(frameon=False, fontsize=8)
    style(ax, "Fires caught if each day we watch the top x% of cells", "% of cells watched each day",
          "% of next-day fires in a watched cell")
    save(fig, "fig_s05_recall_k.png")

    imp = pd.read_csv(os.path.join(DATA, "outputs", "s05_importance.csv")).head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(6.5, 4.6), dpi=150)
    ax.barh(imp.feature, imp.gain_pct, color=COL["lightgbm"])
    style(ax, "LightGBM: what the model relies on (share of gain)", "% of total gain", "")
    save(fig, "fig_s05_importance.png")

    fig, ax = plt.subplots(figsize=(5, 4.2), dpi=150)
    for m in ("lightgbm", "B1_climatology"):
        b = pd.qcut(p["score_" + m].rank(method="first"), 10, labels=False)
        g = p.groupby(b).agg(pred=("score_" + m, "mean"), obs=("label", "mean"))
        ax.plot(100 * g.pred, 100 * g.obs, marker="o", color=COL[m], label=NAME[m])
    lim = 100 * max(p.label.groupby(pd.qcut(p.score_lightgbm.rank(method="first"), 10, labels=False)).mean().max(), 0.05)
    ax.plot([0, lim], [0, lim], color="#bbb", ls=":", lw=1, label="perfect calibration")
    ax.legend(frameon=False, fontsize=8)
    style(ax, "Calibration (deciles of predicted risk)", "predicted risk %", "observed fire rate %")
    save(fig, "fig_s05_calibration.png")
    print("figures written to", OUT)


if __name__ == "__main__":
    main()
