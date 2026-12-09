"""Figures for the zero-value handling study.  Reads data/q1_flow_trace.json and reruns the Wyoming and 3 x 3 maps.

Run from a carto-flow checkout:
    PYTHONPATH=src NUMBA_NUM_THREADS=2 python make_figures.py
"""

import json
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from shapely.geometry import Polygon, box

from carto_flow import data
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.geo_utils import densify_coverage

warnings.simplefilter("ignore")
HERE = Path(__file__).resolve().parent
D = json.loads((HERE / "data" / "q1_flow_trace.json").read_text())
C = ["#1b6ca8", "#d95f02", "#2a9d5c", "#7b3294"]

# ---- figure 1: 3 x 3, zero region area against iteration, by grid
fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
floor = 1e-3 * 9 / 8 * 1.0  # error_floor * mean target area (target area 9/8 for each of 8 regions)
for k, grid in enumerate((64, 128, 256, 512)):
    r = D[f"3x3_grid{grid}"]["rows"]
    it = [x["it"] for x in r]
    ax[0].plot(it, [x["area"] / (9 / 8) for x in r], color=C[k], label=f"grid {grid} ({D[f'3x3_grid{grid}']['iterations']} iterations)")
    ax[1].plot(it, [x["log_err"] for x in r], color=C[k])
ax[0].axhline(1e-3, color="k", ls=":", lw=1)
ax[0].set_yscale("log")
ax[0].set_xlabel("iteration")
ax[0].set_ylabel("area of the zero region / mean target area")
ax[0].legend(fontsize=8, frameon=False)
ax[0].set_title("Area (dotted: error floor)", fontsize=10)
ax[1].axhline(np.log2(1.1), color="k", ls=":", lw=1)
ax[1].set_xlabel("iteration")
ax[1].set_ylabel("log2 error of the zero region")
ax[1].set_title("Reported error (dotted: max_tol)", fontsize=10)
for k, key in enumerate(("3x3_grid256", "3x3_grid256_dt0.5", "3x3_grid256_n_iter100")):
    r = D[key]["rows"]
    ax[2].plot([x["it"] for x in r], [x["speed_boundary_over_max"] if "speed_boundary_over_max" in x else np.nan for x in r], color=C[k], label=key.replace("3x3_", ""))
ax[2].set_ylim(0, 1.05)
ax[2].set_xlabel("iteration")
ax[2].set_ylabel("speed at its boundary / maximum speed")
ax[2].set_title("Boundary speed, grid 256", fontsize=10)
ax[2].legend(fontsize=8, frameon=False, loc="lower left")
fig.tight_layout()
fig.savefig(HERE / "zero_3x3_trace.png", dpi=130)

# ---- figure 2: US states
fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
for k, (key, lab) in enumerate((("n_iter500", "default dt 0.2"), ("dt0.5", "dt 0.5"))):
    for j, (st, ls) in enumerate((("Wyoming", "-"), ("Texas", "--"))):
        r = D[f"{st}_{key}"]["rows"]
        ax[0].plot([x["it"] for x in r], [x["log_err"] for x in r], color=C[k], ls=ls, label=f"{st}, {lab}")
        ax[1].plot([x["it"] for x in r], [x["max_log"] for x in r], color=C[k], ls=ls, label=f"{st}, {lab}")
for a, t in zip(ax, ("log2 error of the zero-valued state", "max log2 error of the map (the zero state is the max until it is small)")):
    a.axhline(np.log2(1.1), color="k", ls=":", lw=1)
    a.set_xlabel("iteration")
    a.set_title(t, fontsize=9)
    a.set_yscale("symlog", linthresh=1)
ax[0].legend(fontsize=8, frameon=False)
fig.tight_layout()
fig.savefig(HERE / "zero_states_trace.png", dpi=130)

# ---- figure 3: maps of the three treatments
geoms = [box(i, j, i + 1, j + 1) for j in range(3) for i in range(3)]
vals = [4.0] * 9
vals[4] = 0.0
g33 = densify_coverage(gpd.GeoDataFrame({"v": vals}, geometry=geoms), 0.05)
S = data.load_us_census(population=True).reset_index(drop=True)
zi = int(np.where(S["State Name"] == "Wyoming")[0][0])
S["Population"] = S["Population"].astype(float)
S.loc[zi, "Population"] = 0.0
fig, axes = plt.subplots(2, 4, figsize=(14, 6.4))
for row, (gdf, col, z, name) in enumerate(((g33, "v", 4, "3 x 3"), (S, "Population", zi, "Wyoming = 0"))):
    b = gdf.copy()
    c0 = b.geometry.iloc[z].centroid
    b.iloc[z, b.columns.get_loc("geometry")] = Polygon([c0, c0, c0, c0])
    sets = [("input", gdf), ("a: flow shrinks it", gdf), ("b: collapsed to a point", b), ("c: dropped", gdf.drop(index=gdf.index[z]))]
    for k, (title, g) in enumerate(sets):
        ax = axes[row, k]
        if k == 0:
            geom = list(g.geometry)
        else:
            res = create_flow_cartogram(g, col, options=MorphOptions(show_progress=False, grid=256))
            geom = list(res.last.geometry)
        gs = gpd.GeoSeries(geom)
        gs.plot(ax=ax, facecolor="#cfe3f3", edgecolor="#1b6ca8", linewidth=0.4)
        if k in (1,) or k == 0:
            idx = z if k == 0 else list(g.index).index(g.index[z])
            gpd.GeoSeries([geom[idx]]).plot(ax=ax, facecolor="#d95f02", edgecolor="#d95f02", linewidth=1.2)
        ax.set_title(f"{name}: {title}", fontsize=9)
        ax.set_axis_off()
fig.tight_layout()
fig.savefig(HERE / "zero_treatments.png", dpi=130)
print("done")
