"""``python make_figures.py before.npz after.npz``, with runs saved by the script of sphere-voronoi-authalic-pr on the
base and on the branch."""

import sys
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shapely
import numpy as np

from carto_flow.data import load_world

fig, axes = plt.subplots(1, 3, figsize=(18, 3.4), layout="constrained")
world = load_world()
world[world.pop_est > 0].plot(ax=axes[0], color="#9ecae1", edgecolor="k", linewidth=0.3)
axes[0].set_title("input: the world, weighted by population")
for ax, path, label in zip(axes[1:], sys.argv[1:3], ("before", "after"), strict=True):
    data = np.load(path)
    gpd.GeoDataFrame(geometry=shapely.from_wkb(data["wkb"])).plot(ax=ax, color="#fdd0a2", edgecolor="k", linewidth=0.3)
    ax.set_title(f"{label}: {float(data['seconds']):.0f} s")
for ax in axes:
    ax.set_xlim(-180, 180)
    ax.set_ylim(-90, 90)
    ax.set_axis_off()
fig.savefig(Path(__file__).resolve().parent / "cells.png", dpi=100)
