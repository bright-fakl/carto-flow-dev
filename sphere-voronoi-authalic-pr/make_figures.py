"""``python make_figures.py run before.npz`` on the base, ``... run after.npz`` on the branch, then
``python make_figures.py draw before.npz after.npz``. The same runs give the figure of the run-time pull request."""

import sys
import time
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.data import load_world
from carto_flow.geo_utils.sphere import geodesic_area
from carto_flow.voronoi_cartogram import create_voronoi_cartogram

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
world = load_world()
world = world[world.pop_est > 0].reset_index(drop=True)

if sys.argv[1] == "run":
    create_voronoi_cartogram(world.iloc[:4], weights="pop_est", projection="sphere", validate=False)
    start = time.time()
    result = create_voronoi_cartogram(world, weights="pop_est", projection="sphere", boundary="bbox", validate=False)
    seconds = time.time() - start
    cells = np.asarray(result.cells, dtype=object)
    dense = shapely.segmentize(cells, 0.1)
    areas = np.array([geodesic_area(list(shapely.get_parts(c))).sum() for c in dense])
    errors = 100 * (areas / areas.sum() / (world.pop_est / world.pop_est.sum()).to_numpy() - 1)
    np.savez(sys.argv[2], wkb=shapely.to_wkb(cells, hex=True).astype(str), errors=errors, seconds=seconds)
else:
    fig, axes = plt.subplots(1, 3, figsize=(19, 3.6), layout="constrained")
    world.plot(ax=axes[0], color="#9ecae1", edgecolor="k", linewidth=0.3)
    axes[0].set_title("input: the world, weighted by population")
    for ax, path, label in zip(axes[1:], sys.argv[2:4], ("before", "after"), strict=True):
        data = np.load(path)
        cells = gpd.GeoDataFrame(geometry=shapely.from_wkb(data["wkb"]))
        cells.plot(ax=ax, column=data["errors"], cmap="RdBu_r", vmin=-0.6, vmax=0.6, edgecolor="k", linewidth=0.25)
        ax.set_title(f"{label}: mean area error on the ellipsoid {np.abs(data['errors']).mean():.3f} %")
    for ax in axes:
        ax.set_xlim(-180, 180)
        ax.set_ylim(-90, 90)
        ax.set_axis_off()
    mappable = plt.cm.ScalarMappable(cmap="RdBu_r", norm=plt.Normalize(-0.6, 0.6))
    fig.colorbar(mappable, ax=axes, label="area error (%)", shrink=0.7)
    fig.savefig(HERE / "errors.png", dpi=100)
