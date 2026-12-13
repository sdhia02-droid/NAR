"""Figure for the deck (French): fire cell-days 2020-2024 per 0.25° cell, the 4 patrol regions outlined.
Also prints the monthly share of fire cell-days, used by the deck's native seasonality chart.
python -X utf8 presentation/make_fig_carte_fr.py  ->  presentation/fig_carte_feux_fr.png"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon, Rectangle
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
REGIONS = ["Jendouba", "Béja", "Bizerte", "El Kef"]
GB_NAME = {}  # grid and geoBoundaries use the same names

grid = pd.read_csv(os.path.join(DATA, "ref", "grid.tsv"), sep="\t")
fires = pd.read_csv(os.path.join(DATA, "clean", "fires_daily.tsv"), sep="\t", header=None,
                    usecols=[0, 1], names=["cell_id", "date"])
per_cell = fires.groupby("cell_id").size()
grid["n"] = grid["cell_id"].map(per_cell).fillna(0)
geo = json.load(open(os.path.join(DATA, "ref", "tun_adm1.geojson"), encoding="utf-8"))

cmap = LinearSegmentedColormap.from_list("nar", ["#F3EFE6", "#F2C46D", "#E07A2E", "#C8102E", "#6E0A1A"])
vmax = grid["n"].quantile(0.97)

fig, ax = plt.subplots(figsize=(7.2, 7.6), dpi=200)
fig.patch.set_alpha(0)
ax.set_facecolor("none")

def rings(feat):
    g = feat["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    for p in polys:
        yield p[0]

for f in geo["features"]:  # every governorate, light
    for r in rings(f):
        ax.add_patch(Polygon(r, closed=True, facecolor="#ECEAE4", edgecolor="#FFFFFF", lw=0.8, zorder=1))
for _, c in grid.iterrows():  # cells coloured by fire cell-days
    ax.add_patch(Rectangle((c.lon - 0.125, c.lat - 0.125), 0.25, 0.25,
                           facecolor=cmap(min(c.n / vmax, 1)), edgecolor="white", lw=0.6, zorder=2))
names = {GB_NAME.get(r, r) for r in REGIONS}
for f in geo["features"]:  # the 4 patrol regions
    if f["properties"]["shapeName"] in names:
        for r in rings(f):
            ax.add_patch(Polygon(r, closed=True, facecolor="none", edgecolor="#1F3A5F", lw=1.6, zorder=4))
label_at = {"Bizerte": (9.62, 37.12), "Béja": (9.25, 36.62), "Jendouba": (8.62, 36.62), "Le Kef": (8.72, 36.0)}
for name, (x, y) in label_at.items():
    ax.text(x, y, name, ha="center", va="center", fontsize=11, fontweight="bold", color="#1F3A5F", zorder=5,
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.85))
ax.set_xlim(7.9, 11.3); ax.set_ylim(34.8, 37.42); ax.set_aspect(1 / 0.81)
ax.axis("off")
sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, vmax))
cb = fig.colorbar(sm, ax=ax, orientation="horizontal", fraction=0.035, pad=0.01, aspect=40)
cb.outline.set_visible(False)
cb.set_label("jours de feu par cellule, 2020–2024", fontsize=10, color="#3A4452")
cb.ax.tick_params(labelsize=9, colors="#3A4452")
out = os.path.join(ROOT, "presentation", "fig_carte_feux_fr.png")
fig.savefig(out, bbox_inches="tight", transparent=True)
print("saved", out, "| fire cell-days:", len(fires), "| max per cell:", int(grid.n.max()))

region_cells = set(grid.loc[grid.governorate.isin(REGIONS), "cell_id"])
print("share in the 4 regions: %.0f %%" % (100 * fires.cell_id.isin(region_cells).mean()))
m = pd.to_datetime(fires["date"]).dt.month.value_counts().sort_index()
print("monthly share %:", [round(100 * v / m.sum(), 1) for v in m.reindex(range(1, 13), fill_value=0)])
print("Jun-Sep share: %.0f %%" % (100 * m.reindex([6, 7, 8, 9]).sum() / m.sum()))
