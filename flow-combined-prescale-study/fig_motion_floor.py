"""Both maps at 256 and 512 cells with the blend width floored at 1.5 cells: input, push and riding along, the fit.

    uv run python fig_motion_floor.py     (reads the pickles of run_motion.py)
"""
import pickle, sys
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, shapely
from run_conformal import equal_earth

COLUMNS = ["push and riding along", "one fit", "one fit, reach 500 km"]
rows = [("world", 256), ("world", 512), ("us", 256), ("us", 512)]
fig, axes = plt.subplots(len(rows), 4, figsize=(28, 19), constrained_layout=True)
for r, (which, grid) in enumerate(rows):
    results = pickle.load(open(f"motion_{which}_{grid}.pkl", "rb"))
    panels = [(f"{which}, {grid} cells: input", results[f"push and riding along, width floor"][0])]
    for label in COLUMNS:
        _, after, data = results[f"{label}, width floor"]
        shapes = ", ".join(f"{k} {v}" for k, v in list(data["shapes"].items())[:6])
        panels.append((f"{label}: {data['seconds']:.0f} s, invalid {data['invalid']}\n{shapes}", after))
    for ax, (title, geometries) in zip(axes[r], panels):
        for i, g in enumerate(geometries):
            for part in shapely.get_parts(shapely.transform(g, equal_earth)):
                if part.geom_type == "Polygon":
                    ax.fill(*part.exterior.xy, facecolor=plt.get_cmap("tab20")(i % 20), edgecolor="black", linewidth=0.2)
        ax.set_title(title, fontsize=10); ax.set_aspect("equal"); ax.axis("off")
        if which == "us":
            c = equal_earth(np.array([[-180, 10], [-50, 10], [-180, 75], [-50, 75]]))
            ax.set_xlim(c[:, 0].min(), c[:, 0].max()); ax.set_ylim(c[:, 1].min(), c[:, 1].max())
fig.savefig("motion_floor_maps.png", dpi=70)
