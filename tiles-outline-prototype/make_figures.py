"""Tile layouts of the world with and without limiting the lattice to the outline of the map.

The limit is a patch in this script, not library code: lattice tiles that are not fully inside the outline of the
Equal Earth map are removed before tiles are assigned. Each row shows the input, the layout as it is (tiles that have
no longitude and latitude in red) and the layout with the limit. Writes figures and table.md next to this file.

Run from a carto-flow checkout of the branch fix/projection-outline-error (bundled data only):
    uv run python make_figures.py
"""

from __future__ import annotations

import dataclasses
import time
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow import data
from carto_flow.symbol_cartogram import create_layout
from carto_flow.symbol_cartogram.layouts import tiles as tiles_module

HERE = Path(__file__).resolve().parent
CRS = "EPSG:8857"


def outline():
    """The outline of the Equal Earth map: the meridians at longitude -180 and 180 and the poles."""
    lat = np.linspace(-90.0, 90.0, 721)
    ring = np.vstack([np.column_stack([np.full_like(lat, 180.0), lat]), np.column_stack([np.full_like(lat, -180.0), lat[::-1]])])
    return shapely.make_valid(gpd.GeoSeries([shapely.Polygon(ring)], crs="EPSG:4326").to_crs(CRS).iloc[0])


OUTLINE = outline()
_orient = tiles_module._orient_tiling


class _Limited:
    """A tiling whose lattice keeps only the tiles inside the outline."""

    def __init__(self, tiling):
        self._tiling = tiling

    def __getattr__(self, name):
        return getattr(self._tiling, name)

    def generate(self, *args, **kwargs):
        result = self._tiling.generate(*args, **kwargs)
        if kwargs.get("tile_size") == 1.0:  # the probe for the area of the unit tile
            return result
        keep = np.flatnonzero(shapely.contains(OUTLINE, np.asarray(result.polygons, dtype=object)))
        vertex = result.vertex_adjacency
        return dataclasses.replace(
            result,
            polygons=[result.polygons[i] for i in keep],
            transforms=[result.transforms[i] for i in keep],
            adjacency=result.adjacency[keep][:, keep],
            vertex_adjacency=None if vertex is None else vertex[keep][:, keep],
        )


def inputs():
    """Name, GeoDataFrame in longitude and latitude, arguments of create_layout."""
    world = data.load_world()
    world = world[world["pop_est"] > 0].reset_index(drop=True)
    yield "one hexagon per country", world, {}
    yield "one square per country", world, {"tiling": "square"}
    for total in (200, 600):
        counts = np.maximum(np.round(world["pop_est"] / world["pop_est"].sum() * total), 1).astype(int)
        yield f"about {total} tiles by population", world.assign(tiles=counts), {"tile_count": "tiles"}
    yield "grouped by continent", world, {"group_by": "continent"}
    yield "without Antarctica", world[world["name"] != "Antarctica"].reset_index(drop=True), {}
    pacific = world[world["continent"].isin(["Asia", "Oceania", "North America"])].reset_index(drop=True)
    yield "Asia, Oceania and North America", pacific, {}


def run(gdf, limited, tiling="hexagon", **kwargs):
    from carto_flow.symbol_cartogram.layouts.tiles import TileLayout

    tiles_module._orient_tiling = (lambda *a: _Limited(_orient(*a))) if limited else _orient
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            start = time.perf_counter()
            layout = create_layout(gdf, layout=TileLayout(tiling=tiling), show_progress=False, **kwargs)
            seconds = time.perf_counter() - start
    finally:
        tiles_module._orient_tiling = _orient
    return layout, layout.style(), seconds, [str(w.message) for w in caught]


def converts(cartogram):
    try:
        cartogram.to_geodataframe()
    except ValueError:
        return "no"
    return "yes"


def measure(layout, symbols, gdf, seconds, messages):
    geometries = np.asarray(symbols.geometry.values, dtype=object)
    outside = ~shapely.contains(OUTLINE, geometries)
    source = np.asarray(gdf.geometry.to_crs(CRS).representative_point().values, dtype=object)
    distance = shapely.distance(source[symbols["original_index"].to_numpy()], shapely.centroid(geometries))
    step = np.sqrt(np.median(shapely.area(geometries)))
    metrics = layout.metrics.algorithm
    split = sum("split into more than one piece" in m for m in messages)
    return outside, {
        "outside": int(outside.sum()),
        "correct": f"{metrics.regions_correct}/{metrics.regions_total}",
        "split": metrics.n_split_groups if split or metrics.n_split_groups else 0,
        "mean": float(distance.mean() / step),
        "max": float(distance.max() / step),
        "seconds": seconds,
    }


def draw(ax, geometries, colors, title):
    gpd.GeoSeries([OUTLINE]).boundary.plot(ax=ax, color="0.4", linewidth=0.8)
    gpd.GeoSeries(geometries).plot(ax=ax, color=colors, edgecolor="white", linewidth=0.2)
    ax.set_title(title, fontsize=10)
    ax.set_axis_off()
    ax.set_aspect("equal")


def main():
    rows = []
    cases = list(inputs())
    fig, axes = plt.subplots(len(cases), 3, figsize=(18, 3.3 * len(cases)), layout="constrained")
    for (name, gdf, kwargs), (first, second, third) in zip(cases, axes, strict=True):
        palette = np.array([plt.get_cmap("tab20")(i % 20) for i in range(len(gdf))])
        draw(first, gdf.geometry.to_crs(CRS).values, palette, f"{name}: input")
        for ax, limited, label in ((second, False, "as it is"), (third, True, "limited to the outline")):
            try:
                layout, cartogram, seconds, messages = run(gdf, limited, **kwargs)
                symbols = cartogram.symbols
            except Exception as error:  # reported in the table
                rows.append(f"| {name} | {label} | failed: {error} | | | | | | |")
                ax.set_axis_off()
                continue
            outside, m = measure(layout, symbols, gdf, seconds, messages)
            colors = palette[symbols["original_index"].to_numpy()]
            colors[outside] = (1.0, 0.0, 0.0, 1.0)
            draw(ax, symbols.geometry.values, colors, f"{label}: {m['outside']} tiles outside (red)")
            rows.append(
                f"| {name} | {label} | {m['outside']} | {converts(cartogram)} | {m['correct']} | {m['split']} | {m['mean']:.2f} | "
                f"{m['max']:.1f} | {m['seconds']:.1f} |"
            )
            print(rows[-1], flush=True)
    fig.savefig(HERE / "world.png", dpi=90)
    plt.close(fig)
    head = (
        "| input | lattice | tiles outside | returns lon/lat | regions with their count | split groups | mean distance | "
        "largest distance | seconds |\n|---|---|---|---|---|---|---|---|---|\n"
    )
    (HERE / "table.md").write_text(head + "\n".join(rows) + "\n")


if __name__ == "__main__":
    main()
