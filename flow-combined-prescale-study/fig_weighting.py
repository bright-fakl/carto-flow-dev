"""Input, the fit weighted per vertex, and weighted by coast length, at 512 cells (pickles of run_weighting.py)."""
import pickle, sys
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, shapely
from run_conformal import equal_earth

fig, axes = plt.subplots(2, 3, figsize=(24, 10), constrained_layout=True)
for row, which in zip(axes, ("world", "us")):
    res = pickle.load(open(f"weighting_{which}_512.pkl", "rb"))
    panels = [(f"{which}: input", res["vertex", "as is"][0])]
    for w, label in (("vertex", "weighted per vertex"), ("coast", "weighted by coast length")):
        _, after, d = res[w, "as is"]
        panels.append((f"{label}: invalid {d['invalid']}, mean shape {d['scores'].mean():.3f}", after))
    for ax, (title, geometries) in zip(row, panels):
        for i, g in enumerate(geometries):
            for part in shapely.get_parts(shapely.transform(g, equal_earth)):
                if part.geom_type == "Polygon":
                    ax.fill(*part.exterior.xy, facecolor=plt.get_cmap("tab20")(i % 20), edgecolor="black", linewidth=0.2)
        ax.set_title(title, fontsize=11); ax.set_aspect("equal"); ax.axis("off")
        if which == "us":
            c = equal_earth(np.array([[-180, 10], [-50, 10], [-180, 75], [-50, 75]]))
            ax.set_xlim(c[:, 0].min(), c[:, 0].max()); ax.set_ylim(c[:, 1].min(), c[:, 1].max())
fig.savefig("weighting.png", dpi=80)
