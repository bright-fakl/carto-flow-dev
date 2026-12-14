"""The main islands of counties_hawaii_<grid>.pkl (the far islets left outside the frame). uv run python fig_hawaii.py"""

import pickle

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

from run_counties import draw

LABELS = ["plain", "fit 0.163", "fit 0.163, small own"]

fig, axes = plt.subplots(2, len(LABELS) + 1, figsize=(4.5 * (len(LABELS) + 1), 8), constrained_layout=True)
for row, grid in enumerate((256, 512)):
    keep = pickle.load(open(f"counties_hawaii_{grid}.pkl", "rb"))
    parts = shapely.get_parts(np.array(keep["input"]["out"], dtype=object))
    x0, y0, x1, y1 = shapely.total_bounds(parts[shapely.area(parts) > 1e8])
    pad = 0.1 * (x1 - x0)
    for ax, label in zip(axes[row], ["input", *LABELS]):
        r = keep[label]
        title = f"input, {grid} cells" if label == "input" else f"{label}: {r['status']}, max {r['max']:.3g}%"
        draw(ax, r["out"], keep["input"]["color"], title)
        ax.set_xlim(x0 - pad, x1 + pad)
        ax.set_ylim(y0 - pad, y1 + pad)
fig.savefig("counties_hawaii_main.png", dpi=90)
