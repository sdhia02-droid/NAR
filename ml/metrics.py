"""Evaluation metrics for daily fire-risk ranking."""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score


def recall_at_top(dates, y, score, frac=0.10):
    """Each day, flag the top `frac` of cells by score (what a dispatcher could patrol).
    Returns the share of all fire cell-days that fell in a flagged cell."""
    d = pd.DataFrame({"date": np.asarray(dates), "y": np.asarray(y), "s": np.asarray(score)})
    # random tie-break so a constant score is not rewarded by row order
    d["tie"] = np.random.default_rng(0).random(len(d))
    d = d.sort_values(["date", "s", "tie"], ascending=[True, False, True])
    d["rank"] = d.groupby("date").cumcount()
    k = d.groupby("date")["y"].transform("size").mul(frac).round().clip(lower=1)
    hit = d.loc[d["rank"] < k, "y"].sum()
    return hit / max(d["y"].sum(), 1)


def evaluate(dates, y, score, is_proba=True):
    return {
        "pr_auc": average_precision_score(y, score),
        "roc_auc": roc_auc_score(y, score),
        "recall_top10": recall_at_top(dates, y, score, 0.10),
        "brier": brier_score_loss(y, score) if is_proba else np.nan,
        "positives": int(np.sum(y)),
        "base_rate": float(np.mean(y)),
    }
