"""Tile layouts before and after limiting the lattice to the area that the projection covers.

"Before" switches the limit off in the same checkout. Writes figures and table.md next to this file.

Run from a carto-flow checkout of the branch feat/tiles-inside-outline (bundled data only):
    uv run python make_figures.py
"""

from __future__ import annotations

import time
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyproj
import shapely

from carto_flow import data
from carto_flow.geo_utils.sphere import _Inverse
from carto_flow.symbol_cartogram import create_layout
from carto_flow.symbol_cartogram.layouts import tiles as tiles_module

HERE = Path(__file__).resolve().parent
_limit = tiles_module._on_the_map


def inputs():
    """Name, GeoDataFrame in the computation projection, projection, arguments of create_layout."""
    world = data.load_world()
    world = world[world["pop_est"] > 0].reset_index(drop=True)
    counts = np.maximum(np.round(world["pop_est"] / world["pop_est"].sum() * 600), 1).astype(int)
    for crs, label in (("EPSG:8857", "Equal Earth"), ("ESRI:54009", "Mollweide"), ("ESRI:54034", "cylindrical equal-area")):
        yield f"{label}: one hexagon per country", world, crs, {}
        yield f"{label}: about 600 tiles", world.assign(tiles=counts), crs, {"tile_count": "tiles"}
    states = data.load_us_states()
    states = states[~states["postal"].isin(["AK", "HI"])].reset_index(drop=True)
    yield "US states (unchanged expected)", states, "EPSG:5070", {}


def outline(crs):
    lat = np.linspace(-89.999, 89.999, 721)
    ring = np.vstack([np.column_stack([np.full_like(lat, 180.0), lat]), np.column_stack([np.full_like(lat, -180.0), lat[::-1]])])
    lon_lat = shapely.segmentize(shapely.Polygon(ring), 1.0)
    return shapely.boundary(gpd.GeoSeries([lon_lat], crs="EPSG:4326").to_crs(crs).iloc[0])


def run(gdf, crs, limited, **kwargs):
    tiles_module._on_the_map = _limit if limited else (lambda tiling, crs: tiling)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            start = time.perf_counter()
            layout = create_layout(gdf, layout="tiles", projection=crs, show_progress=False, **kwargs)
            seconds = time.perf_counter() - start
    finally:
        tiles_module._on_the_map = _limit
    return layout, layout.style(), seconds


def main():
    rows = []
    cases = list(inputs())
    fig, axes = plt.subplots(len(cases), 3, figsize=(18, 3.4 * len(cases)), layout="constrained")
    for (name, gdf, crs, kwargs), (first, second, third) in zip(cases, axes, strict=True):
        frame = gdf.geometry.to_crs(crs)
        palette = np.array([plt.get_cmap("tab20")(i % 20) for i in range(len(gdf))])
        edge = None if "US" in name else outline(crs)
        inverse = _Inverse(pyproj.CRS(crs))
        first.set_title(f"{name}: input", fontsize=10)
        frame.plot(ax=first, color=palette, edgecolor="white", linewidth=0.2)
        results = []
        for ax, limited, label in ((second, False, "before"), (third, True, "after")):
            layout, cartogram, seconds = run(gdf, crs, limited, **kwargs)
            symbols = cartogram.symbols
            geometries = np.asarray(symbols.geometry.values, dtype=object)
            coordinates, tile = shapely.get_coordinates(geometries, return_index=True)
            outside = np.zeros(len(geometries), dtype=bool)
            outside[tile[~inverse.covers(coordinates)]] = True
            source = shapely.make_valid(np.asarray(frame.values, dtype=object))
            distance = shapely.distance(source[symbols["original_index"].to_numpy()], shapely.centroid(geometries))
            step = np.sqrt(np.median(shapely.area(geometries)))
            colors = palette[symbols["original_index"].to_numpy()]
            colors[outside] = (1.0, 0.0, 0.0, 1.0)
            symbols.plot(ax=ax, color=colors, edgecolor="white", linewidth=0.2)
            ax.set_title(f"{label}: {int(outside.sum())} tiles off the map (red)", fontsize=10)
            metrics = layout.metrics.algorithm
            results.append(geometries)
            rows.append(
                f"| {name} | {label} | {int(outside.sum())} | {metrics.regions_correct}/{metrics.regions_total} | "
                f"{metrics.n_split_groups} | {distance.mean() / step:.2f} | {distance.max() / step:.1f} | {seconds:.1f} |"
            )
            print(rows[-1], flush=True)
        same = len(results[0]) == len(results[1]) and bool(shapely.equals_exact(results[0], results[1], 0.0).all())
        word = "identical" if same else "differs"
        rows[-1] += f" {word} |"
        rows[-2] += " - |"
        for ax in (first, second, third):
            if edge is not None:
                gpd.GeoSeries([edge]).plot(ax=ax, color="0.4", linewidth=0.8)
            ax.set_axis_off()
            ax.set_aspect("equal")
    fig.savefig(HERE / "tiles.png", dpi=80)
    plt.close(fig)
    head = (
        "| input | state | tiles off the map | regions with their count | split groups | mean distance | "
        "largest distance | seconds | after against before |\n|---|---|---|---|---|---|---|---|---|\n"
    )
    (HERE / "table.md").write_text(head + "\n".join(rows) + "\n")


if __name__ == "__main__":
    main()
