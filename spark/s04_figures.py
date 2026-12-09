"""S04 - Analysis figures from the small aggregates written by features.py (runs on the host).

Inputs : data/outputs/s04_seasonality.csv, s04_cells.csv, s04_drought.csv
Outputs: presentation/fig_s04_seasonality.png, fig_s04_top_cells.png, fig_s04_drought.png

Run: python spark/s04_figures.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN = os.path.join(ROOT, "data", "outputs")
OUT = os.path.join(ROOT, "presentation")
RED, GREY = "#c0392b", "#7f8c8d"


def style(ax, title, xlabel, ylabel):
    ax.set_title(title, loc="left", fontsize=11)
    ax.set_xlabel(xlabel), ax.set_ylabel(ylabel)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def main():
    s = pd.read_csv(os.path.join(IN, "s04_seasonality.csv"))
    fig, ax = plt.subplots(figsize=(7, 3.6), dpi=150)
    ax.bar(s.month, 100 * s.fire_rate, color=[RED if m in (6, 7, 8, 9) else GREY for m in s.month])
    ax.set_xticks(range(1, 13), ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"])
    style(ax, "Chance that a cell burns the next day, by month", "month", "% of cell-days")
    fig.tight_layout(), fig.savefig(os.path.join(OUT, "fig_s04_seasonality.png"))

    c = pd.read_csv(os.path.join(IN, "s04_cells.csv")).head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=150)
    ax.barh(c.governorate + "  (" + c.lat.map("{:.2f}".format) + "N " + c.lon.map("{:.2f}".format) + "E)",
            c.fire_days, color=RED)
    style(ax, "Cells with the most fire days", "fire days", "")
    fig.tight_layout(), fig.savefig(os.path.join(OUT, "fig_s04_top_cells.png"))

    d = pd.read_csv(os.path.join(IN, "s04_drought.csv"))
    d = d[d.rows >= 50]  # avoid bins too small to mean anything
    fig, ax = plt.subplots(figsize=(7, 3.6), dpi=150)
    ax.plot(d.dry_bin, 100 * d.fire_rate, marker="o", color=RED)
    style(ax, "June-September: fire rate vs days since the last rain", "days since the last rain > 1 mm (bins of 10)",
          "% of cell-days with fire on D+1")
    fig.tight_layout(), fig.savefig(os.path.join(OUT, "fig_s04_drought.png"))
    print("figures written to", OUT)


if __name__ == "__main__":
    main()
