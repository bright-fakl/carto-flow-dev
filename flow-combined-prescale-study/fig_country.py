"""Input, the single fit, and the fit with a scaling per region (pickles of run_country.py), and the Bering Strait."""
import pickle, sys
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, shapely
import run_sphere_outline as so
from run_conformal import equal_earth

names = so.load("world")[0]
ru, us = names.index("Russia"), names.index("United States of America")
ca = names.index("Canada")


def draw(ax, geometries, marked):
    for i, g in enumerate(geometries):
        for part in shapely.get_parts(shapely.transform(g, equal_earth)):
            if part.geom_type == "Polygon":
                ax.fill(*part.exterior.xy, facecolor=plt.get_cmap("tab20")(i % 20), edgecolor="black", linewidth=0.2)


def pacific(ax, geometries):
    for i, g in enumerate(geometries):
        for p in shapely.get_parts(g):
            q = shapely.transform(p, lambda c: np.column_stack([np.mod(c[:, 0], 360), c[:, 1]]))
            if q.bounds[2] - q.bounds[0] > 180:
                continue
            color = "#17becf" if i == ru else "#2ca02c" if i == us else "#ff7f0e" if i == ca else "#cccccc"
            ax.fill(*q.exterior.xy, facecolor=color, edgecolor="black", linewidth=0.3)
    ax.axvline(180, color="black", lw=0.8, ls=":"); ax.set_xlim(120, 290); ax.set_ylim(30, 85)


rows = [("world", 256), ("world", 512), ("us", 512)]
fig, axes = plt.subplots(4, 3, figsize=(24, 19), constrained_layout=True)
for r, (which, grid) in enumerate(rows):
    res = pickle.load(open(f"country_{which}_{grid}.pkl", "rb"))
    panels = [(f"{which}, {grid} cells: input", res["one fit"][0])]
    for label, (_, after, d) in res.items():
        shown = ", ".join(f"{k.replace('United States of America', 'US')} {v}" for k, v in list(d["shown"].items())[:6])
        panels.append((f"{label}: {d['seconds']:.0f} s, invalid {d['invalid']}\n{shown}", after))
    for ax, (title, geometries) in zip(axes[r], panels):
        draw(ax, geometries, None)
        ax.set_title(title, fontsize=10); ax.set_aspect("equal"); ax.axis("off")
        if which == "us":
            c = equal_earth(np.array([[-180, 10], [-50, 10], [-180, 75], [-50, 75]]))
            ax.set_xlim(c[:, 0].min(), c[:, 0].max()); ax.set_ylim(c[:, 1].min(), c[:, 1].max())
res = pickle.load(open("country_world_512.pkl", "rb"))
for ax, (title, geometries) in zip(axes[3], [("Bering Strait, 512 cells: input", res["one fit"][0])] + [(k, v[1]) for k, v in res.items()]):
    pacific(ax, geometries)
    ax.set_title(title + " (Russia teal, US green, Canada orange; dotted 180 degrees)", fontsize=10); ax.set_aspect("equal")
fig.savefig("country_scaling.png", dpi=75)
