"""The thread from Russia's eastern cape to Alaska: both methods with and without St. Lawrence Island (grid 512).

    uv run python run_bering.py
"""
import sys, warnings; warnings.simplefilter("ignore")
sys.path.insert(0, "."); sys.path.insert(0, "../flow-prescale-study")
import numpy as np, shapely
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import run_sphere_outline as so
from run_fields import scaling_run
from carto_flow.flow_cartogram.sphere import from_plane

names, g, v = so.load("world")
ru, us = names.index("Russia"), names.index("United States of America")
parts = shapely.get_parts(g[us])
at = np.array([from_plane([p])[0].representative_point().coords[0] for p in parts])
island = np.flatnonzero((np.mod(at[:, 0], 360) > 187) & (np.mod(at[:, 0], 360) < 193) & (at[:, 1] > 62) & (at[:, 1] < 64.5))
without = list(g)
without[us] = shapely.multipolygons([p for i, p in enumerate(parts) if i not in island])
variants = {"push and riding along": (g, {}), "one fit": (g, dict(motion="fit")),
            "push and riding along, no St. Lawrence Island": (without, {}), "one fit, no St. Lawrence Island": (without, dict(motion="fit"))}
fig, axes = plt.subplots(2, 2, figsize=(18, 10), constrained_layout=True)
for ax, (label, (geometries, kw)) in zip(axes.ravel(), variants.items()):
    cart, _, _ = scaling_run(geometries, v, 512, width_rule="floor", **kw)
    for i, geom in enumerate(from_plane(list(cart.get_geometry()))):
        for p in shapely.get_parts(geom):
            q = shapely.transform(p, lambda c: np.column_stack([np.mod(c[:, 0], 360), c[:, 1]]))
            if q.bounds[2] - q.bounds[0] > 180:
                continue
            color = "#17becf" if i == ru else "#2ca02c" if i == us else "#d62728" if names[i] == "Japan" else "#cccccc"
            ax.fill(*q.exterior.xy, facecolor=color, edgecolor="black", linewidth=0.3)
    ax.axvline(180, color="black", lw=0.8, ls=":"); ax.set_xlim(120, 260); ax.set_ylim(30, 85); ax.set_aspect("equal")
    ax.set_title(f"{label} (Russia teal, US green, Japan red)", fontsize=10)
fig.savefig("bering_island.png", dpi=80)
