"""Landmarks and a displacement grid with validity="repair-quadtree" on a 64 cell grid, for pull request 293.

Run once on main and once on the branch: ``python make_figures.py before``, then ``python make_figures.py after``."""

import importlib.util
import sys
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.flow_cartogram import MorphOptions, morph_geometries

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("run", HERE.parent / "component-flow-enable-pr" / "run.py")
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)

geometries, values = run.load("seasia")
parts = shapely.get_parts(np.array(geometries, dtype=object))
# twelve points just inside the outline of every region's largest part
marks = []
for g in geometries:
    largest = max(shapely.get_parts(g), key=lambda p: p.area)
    ring = shapely.buffer(largest, -0.02 * np.sqrt(largest.area)).boundary
    marks += [ring.interpolate(t, normalized=True) for t in np.arange(12) / 12]
owner = np.repeat(np.arange(len(geometries)), 12)


def draw(ax, shapes, points, title):
    gpd.GeoSeries(list(shapes)).plot(ax=ax, color="#cfd8e3", edgecolor="#333", linewidth=0.3)
    inside = shapely.contains(np.array(shapes, dtype=object)[owner], np.array(points, dtype=object))
    xy = shapely.get_coordinates(np.array(points, dtype=object))
    ax.scatter(*xy[inside].T, s=5, color="#1a7f37", zorder=3)
    ax.scatter(*xy[~inside].T, s=9, color="#cf222e", zorder=4)
    ax.set_title(f"{title}: {inside.sum()} of {len(inside)} landmarks inside their region", fontsize=10)
    ax.set_axis_off()


when = sys.argv[1]
options = MorphOptions(grid=64, validity="repair-quadtree", show_progress=False)
result = morph_geometries(geometries, values, landmarks=marks, options=options)
fig, axes = plt.subplots(1, 2, figsize=(12, 6.5))
draw(axes[0], geometries, marks, "input")
draw(axes[1], list(result.best.geometry), list(result.best.landmarks), when)
fig.tight_layout()
fig.savefig(HERE / f"{when}.png", dpi=130)
