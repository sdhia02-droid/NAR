"""S08 - Backtest figures.

Outputs: presentation/fig_s08_coverage_<label>.png (fires within 20 km, 95 % interval)
         presentation/fig_s08_distance_<label>.png (share of fires with a patrol within x km)
Run: python -X utf8 backtest/s08_figures.py --label summer2022
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "presentation")
COL = {"FIXED": "#95a5a6", "CLIMATOLOGY": "#2c3e50", "NAR": "#c0392b", "PREVENT1": "#e59866", "PREVENT3": "#d35400"}
NAME = {"FIXED": "A Fixed\n(bases)", "CLIMATOLOGY": "B Agents +\nclimatology", "NAR": "C NAR\n(follows fires)",
        "PREVENT1": "NAR prevention\n(1 day)", "PREVENT3": "NAR prevention\n(3 days)"}


def style(ax, title, xl, yl):
    ax.set_title(title, loc="left", fontsize=11)
    ax.set_xlabel(xl), ax.set_ylabel(yl)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    a = ap.parse_args()
    d = os.path.join(ROOT, "data", "outputs")
    res = pd.read_csv(os.path.join(d, "s08_results_%s.csv" % a.label))
    r = pd.read_csv(os.path.join(d, "s08_fire_distances_%s.csv" % a.label))
    order = [s for s in NAME if s in set(res.strategy)]

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), dpi=150, sharey=True)
    for ax, subset, title in zip(axes, ("all", "new_ignitions"), ("All fires (response)", "New ignitions (prevention)")):
        t = res[res.fires == subset].set_index("strategy").loc[order]
        v = t.covered_20km_pct
        bars = ax.bar(range(len(order)), v, color=[COL[s] for s in order],
                      yerr=[v - t.ci95_low, t.ci95_high - v], capsize=3, error_kw={"lw": 1, "ecolor": "#555"})
        for b, x in zip(bars, v):
            ax.text(b.get_x() + b.get_width() / 2, 1.5, "%.0f" % x, ha="center", color="white", fontsize=10,
                    fontweight="bold")
        ax.set_xticks(range(len(order)), [NAME[s] for s in order], fontsize=7)
        style(ax, "%s: %d fire cell-days" % (title, t.n.iloc[0]), "", "% with a patrol within 20 km" if subset == "all" else "")
    fig.suptitle("Backtest %s: same 13 patrols, 95 %% intervals" % a.label.replace("_variants", ""), x=0.01, ha="left", fontsize=11)
    fig.tight_layout(), fig.savefig(os.path.join(OUT, "fig_s08_coverage_%s.png" % a.label))

    fig, ax = plt.subplots(figsize=(6.5, 3.8), dpi=150)
    xs = np.arange(0, 81)
    for s in order:
        km = r[r.strategy == s].km.to_numpy()
        ax.plot(xs, [100 * (km <= x).mean() for x in xs], color=COL[s], lw=2 if s == "NAR" else 1.4, label=NAME[s].replace("\n", " "))
    ax.axvline(20, color="#ddd", lw=1)
    ax.legend(frameon=False, fontsize=8)
    style(ax, "Share of fires with a patrol within x km", "distance to the nearest patrol (km)", "% of fires")
    fig.tight_layout(), fig.savefig(os.path.join(OUT, "fig_s08_distance_%s.png" % a.label))
    print("figures written to", OUT)


if __name__ == "__main__":
    main()
