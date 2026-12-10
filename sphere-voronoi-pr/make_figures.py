"""Figures of the report. Run from a carto-flow checkout: uv run python make_figures.py."""

import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from carto_flow import plot_globe
from carto_flow.data import load_world
from carto_flow.geo_utils import equal_area_crs
from carto_flow.voronoi_cartogram import SphereBackend, create_voronoi_cartogram

warnings.filterwarnings("ignore")
OUT = Path(__file__).parent
world = load_world()
views = [(20, 10), (90, 25), (180, 60), (-90, 20), (0, 80), (0, -80)]
planar = world.to_crs(equal_area_crs())
for name, weights in [("population", "pop_est"), ("uniform", None)]:
    result = create_voronoi_cartogram(world, weights=weights, backend=SphereBackend())
    fig, axes = plt.subplots(2, 3, figsize=(16, 11))
    for ax, view in zip(axes.flat, views, strict=True):
        plot_globe(result, "pop_est", view=view, ax=ax, legend=False, edgecolor="white", linewidth=0.5)
        ax.set_title(f"view={view}")
    fig.tight_layout()
    fig.savefig(OUT / f"fig_{name}.png", dpi=75)

    # before: the planar backend in a cylindrical equal-area projection
    flat = create_voronoi_cartogram(planar, weights=weights)
    fig, axes = plt.subplots(1, 2, figsize=(16, 7))
    for ax, (title, cartogram) in zip(axes, [("before: planar", flat), ("after: SphereBackend", result)], strict=True):
        plot_globe(cartogram, "pop_est", view=(170, 30), ax=ax, legend=False, edgecolor="white", linewidth=0.5)
        ax.set_title(f"{title}, view=(170, 30)")
    fig.tight_layout()
    fig.savefig(OUT / f"fig_before_after_{name}.png", dpi=80)
