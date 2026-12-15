"""``python make_figures.py`` on the branch: the twelve most populous countries, as given and as Voronoi cells."""

import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from carto_flow.data import load_world
from carto_flow.voronoi_cartogram import create_voronoi_cartogram

HERE = Path(__file__).resolve().parent
world = load_world()
twelve = world.sort_values("pop_est", ascending=False).iloc[:12].reset_index(drop=True)
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    result = create_voronoi_cartogram(twelve, weights="pop_est", projection="sphere", boundary="union", validate=False)
print([str(c.message) for c in caught if "deviate" in str(c.message)])

cells = result.to_geodataframe()
errors = result.area_errors
fig, axes = plt.subplots(1, 2, figsize=(14, 4.2))
twelve.plot(ax=axes[0], color="#9ecae1", edgecolor="k", linewidth=0.4)
axes[0].set_title("input: the twelve most populous countries")
cells.plot(ax=axes[1], column=errors, cmap="RdBu_r", vmin=-20, vmax=20, edgecolor="k", linewidth=0.4, legend=True,
           legend_kwds={"label": "area error (%)", "shrink": 0.7})
axes[1].set_title(f"Voronoi cells on the sphere: mean error {errors.__abs__().mean():.1f} %, max {np.abs(errors).max():.1f} %")
for ax in axes:
    ax.set_xlim(-180, 180); ax.set_ylim(-60, 85); ax.set_axis_off()
fig.tight_layout()
fig.savefig(HERE / "groups.png", dpi=110)
