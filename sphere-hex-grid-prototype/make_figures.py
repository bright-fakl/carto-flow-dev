"""Figures and numbers of the sphere hex grid prototype (branch proto/sphere-hex-grid of carto-flow).

Run from the repository root of that branch: PYTHONPATH=src python make_figures.py OUTPUT_DIRECTORY
"""

from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from carto_flow import plot_globe
from carto_flow.data import load_world
from carto_flow.geo_utils import equal_area_crs
from carto_flow.symbol_cartogram import create_symbol_cartogram
from carto_flow.symbol_cartogram.layouts.tiles import _sphere_grid as sg

out = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
out.mkdir(parents=True, exist_ok=True)
warnings.simplefilter("ignore")
world = load_world()
inputs = {"world": world, "africa": world[world.continent == "Africa"], "europe": world[world.continent == "Europe"]}
numbers: dict = {"grids": {}, "runs": {}}

# 1. Area spread of the grid before and after the Lloyd relaxation
for m, n in [(2, 0), (3, 0), (3, 2), (4, 3), (6, 3), (9, 1), (10, 0)]:
    row = {}
    for label, eq in (("before", False), ("after", True)):
        t = time.perf_counter()
        grid = sg.build_grid(m, n, equalize=eq)
        row[label] = {**sg.area_spread(grid), "seconds": round(time.perf_counter() - t, 2)}
    row["tiles"] = len(grid.centers)
    row["valence"] = {int(k): int(v) for k, v in enumerate(np.bincount([len(x) for x in grid.neighbors])) if v}
    row["area_sum_over_sphere"] = float(grid.areas.sum() / (4 * np.pi))
    numbers["grids"][f"{m},{n}"] = row

fig, axes = plt.subplots(2, 1, figsize=(11, 10))
for ax, eq in zip(axes, (False, True), strict=True):
    grid = sg.build_grid(6, 3, equalize=eq)
    import geopandas as gpd

    tiles = gpd.GeoDataFrame({"area": grid.areas / grid.areas.mean()}, geometry=sg.tile_polygons_lonlat(grid), crs=4326)
    tiles.plot(ax=ax, column="area", cmap="RdBu_r", vmin=0.7, vmax=1.3, edgecolor="k", lw=0.3, legend=True)
    spread = sg.area_spread(grid)
    ax.set_title(
        f"grid (6, 3), {len(grid.centers)} tiles, {'after' if eq else 'before'} Lloyd relaxation: "
        f"area / mean from {spread['min']:.2f} to {spread['max']:.2f}, std {spread['std']:.3f}"
    )
fig.tight_layout()
fig.savefig(out / "grid_areas.png", dpi=80)
plt.close(fig)

# 2. The three inputs: planar tiles layout and tiles on the sphere
for name, data in inputs.items():
    t0 = time.perf_counter()
    sphere = create_symbol_cartogram(data, "pop_est", layout="tiles", projection="sphere", show_progress=False)
    first = time.perf_counter() - t0
    t0 = time.perf_counter()
    sphere = create_symbol_cartogram(data, "pop_est", layout="tiles", projection="sphere", show_progress=False)
    second = time.perf_counter() - t0
    lr = sphere.layout_result
    algo = lr.metrics.algorithm
    kept, pairs = lr.metrics.neighbors_kept
    reference = np.maximum(lr.adjacency, lr.adjacency.T) > 0

    crs = "EPSG:8857" if name == "world" else equal_area_crs("laea", data=data)
    flat_data = data.to_crs(crs)
    t0 = time.perf_counter()
    flat = create_symbol_cartogram(flat_data, "pop_est", layout="tiles", projection=None, show_progress=False)
    flat_seconds = time.perf_counter() - t0
    fl = flat.layout_result
    tile_of = np.empty(len(data), dtype=int)
    tile_of[fl.source_indices] = fl.assignments
    touching = fl.tiling_result.adjacency.tocsr()
    flat_kept = sum(int(touching[tile_of[a], tile_of[b]] != 0) for a, b in np.argwhere(np.triu(reference, 1)))
    own = np.maximum(fl.adjacency, fl.adjacency.T) > 0
    own_pairs = int(np.triu(own, 1).sum())
    own_kept = sum(int(touching[tile_of[a], tile_of[b]] != 0) for a, b in np.argwhere(np.triu(own, 1)))
    numbers["runs"][name] = {
        "regions": len(data),
        "grid": algo.tiling,
        "tiles": algo.n_tiles,
        "neighbor_pairs_sphere": pairs,
        "kept_sphere": kept,
        "neighbor_pairs_planar_own": own_pairs,
        "kept_planar_own": own_kept,
        "kept_planar_on_sphere_pairs": flat_kept,
        "planar_tiles": fl.metrics.algorithm.n_tiles,
        "seconds_sphere_first_call": round(first, 2),
        "seconds_sphere_second_call": round(second, 2),
        "seconds_planar": round(flat_seconds, 2),
        "displacement_mean_km": round(sphere.placement_metrics["displacement_mean"] / 1000, 0),
    }

    fig, axes = plt.subplots(1, 2, figsize=(16, 5.2), gridspec_kw={"width_ratios": [1, 1.6]})
    flat_data.plot(ax=axes[0], color="#eee", edgecolor="#ccc", lw=0.3)
    fl.tiles_gdf.plot(ax=axes[0], column="geometry_id", cmap="tab20", edgecolor="k", lw=0.3)
    axes[0].set_title(f"planar tiles layout ({fl.metrics.algorithm.n_tiles} tiles): {own_kept}/{own_pairs} pairs kept")
    data.plot(ax=axes[1], color="#eee", edgecolor="#ccc", lw=0.3)
    lr.tiles_gdf.boundary.plot(ax=axes[1], color="#ddd", lw=0.2)
    used = lr.tiles_gdf[lr.tiles_gdf.geometry_id >= 0]
    used.plot(ax=axes[1], column="geometry_id", cmap="tab20", edgecolor="k", lw=0.3)
    axes[1].set_title(f"tiles on the sphere, {algo.tiling}, {algo.n_tiles} tiles: {kept}/{pairs} pairs kept")
    if name != "world":
        minx, miny, maxx, maxy = used.total_bounds
        axes[1].set_xlim(minx - 8, maxx + 8)
        axes[1].set_ylim(miny - 8, maxy + 8)
    for ax in axes:
        ax.set_aspect("equal" if ax is axes[0] else "auto")
    fig.tight_layout()
    fig.savefig(out / f"{name}_lonlat.png", dpi=80)
    plt.close(fig)

    # sized symbols (value as area) on the sphere
    fig, ax = plt.subplots(figsize=(11, 5.5))
    data.plot(ax=ax, color="#eee", edgecolor="#ccc", lw=0.3)
    sphere.symbols.plot(ax=ax, column="original_index", cmap="tab20", edgecolor="k", lw=0.3)
    ax.set_title(f"{name}: symbols sized by pop_est, one per tile")
    if name != "world":
        minx, miny, maxx, maxy = used.total_bounds
        ax.set_xlim(minx - 8, maxx + 8)
        ax.set_ylim(miny - 8, maxy + 8)
    fig.tight_layout()
    fig.savefig(out / f"{name}_symbols_lonlat.png", dpi=80)
    plt.close(fig)

    # globe view of the used tiles
    view = (20, 10) if name == "world" else None
    try:
        plot_globe(used, "geometry_id", view=view)
        plt.savefig(out / f"{name}_globe.png", dpi=80)
    except Exception as error:  # reported in the summary
        numbers["runs"][name]["globe_error"] = repr(error)
    plt.close("all")

(out / "results.json").write_text(json.dumps(numbers, indent=1))
print(json.dumps(numbers, indent=1))
