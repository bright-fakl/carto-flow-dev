"""Where pre-scaling makes components overlap, and whether it warns.

For every input, the pre-scaled state is computed, the overlap it added is measured here independently of the
library's check, and the warnings are collected. Writes overlap.png (input beside pre-scaled state, added overlap in
red) and table.md next to this file. The warning does not change any result, so there is no before state other than
the absence of the warning.

Run from a carto-flow checkout of the PR branch (bundled data only):
    NUMBA_NUM_THREADS=8 uv run python make_figures.py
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
import shapely
from shapely.geometry import box

from carto_flow import data
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.symbol_cartogram import create_symbol_cartogram
from carto_flow.voronoi_cartogram import VoronoiOptions, create_voronoi_cartogram

HERE = Path(__file__).resolve().parent
MESSAGE = "Pre-scaling makes components overlap"


def inputs():
    """Name, GeoDataFrame, column, projection."""
    pop = data.load_us_state_population()
    pop = pop[pop.year == pop.year.max()].set_index("state_abbr")["population"]
    states = data.load_us_states()
    states = states.assign(pop_est=states["postal"].map(pop).astype(float))
    yield "US states", states, "pop_est", "auto"
    yield "US states without Alaska and Hawaii", states[~states["postal"].isin(["AK", "HI"])], "pop_est", "auto"
    counties = data.load_us_census(population=True, level="county", contiguous_only=False)
    yield "US counties", counties, "Population", "auto"

    squares = shapely.segmentize([box(0, 0, 4, 4), box(40, 0, 44, 4), box(80, 0, 84, 4)], 0.5)
    yield "three squares far apart", gpd.GeoDataFrame({"v": [3.0, 2.0, 1.0]}, geometry=squares), "v", None
    squares = shapely.segmentize([box(0, 0, 4, 4), box(5, 0, 9, 4), box(200, 0, 216, 16)], 0.5)
    yield "two squares close together", gpd.GeoDataFrame({"v": [10.0, 10.0, 4.0]}, geometry=squares), "v", None

    world = data.load_world()
    world = world[world["pop_est"] > 0].reset_index(drop=True)
    france = world[(world["continent"] == "South America") | (world["name"] == "France")]
    yield "South America and France", france, "pop_est", "auto"
    names = ["Indonesia", "Malaysia", "Philippines", "Papua New Guinea", "Australia", "New Zealand", "Japan", "Brunei"]
    names += ["Timor-Leste", "Thailand", "Vietnam", "Cambodia", "Laos", "Myanmar", "Solomon Is.", "Fiji", "Vanuatu"]
    yield "Southeast Asia and Oceania", world[world["name"].isin(names)], "pop_est", "auto"
    yield "World on the sphere", world, "pop_est", "sphere"
    mollweide = world[world["name"] != "Antarctica"].to_crs("ESRI:54009")
    yield "World in Mollweide without Antarctica", mollweide, "pop_est", None


def collect(function):
    """Run *function*; return its result, the overlap warnings and the seconds."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        start = time.perf_counter()
        result = function()
    return result, [str(w.message) for w in caught if MESSAGE in str(w.message)], time.perf_counter() - start


def pieces(geometries):
    """The single polygons, repaired."""
    return shapely.make_valid(shapely.get_parts(np.asarray(geometries, dtype=object)))


def added_overlap(before, after):
    """The overlaps that the pre-scaled polygons have and the input polygons have not: the shapes, and the largest
    share of the smaller polygon. Where the output splits a polygon at longitude 180, the polygons no longer
    correspond to the input one to one and nothing is subtracted (these inputs have no overlaps)."""
    old, new = pieces(before), pieces(after)
    i, j = shapely.STRtree(new).query(new, predicate="intersects")
    i, j = i[i < j], j[i < j]
    shared = shapely.intersection(new[i], new[j])
    extra = shapely.area(shared)
    if len(old) == len(new):
        extra = extra - shapely.area(shapely.intersection(old[i], old[j]))
    smaller = np.minimum(shapely.area(new[i]), shapely.area(new[j]))
    share = np.divide(extra, smaller, out=np.zeros_like(extra), where=smaller > 0)
    return list(shared[share > 0.01]), float(share.max(initial=0.0))


def flow(gdf, column, projection, **options):
    options = MorphOptions(show_progress=False, component_scaling="prescale", **options)
    return create_flow_cartogram(gdf, column, projection=projection, options=options)


def main():
    rows, panels = [], []
    for name, gdf, column, projection in inputs():
        gdf = gdf.reset_index(drop=True)
        result, messages, seconds = collect(lambda: flow(gdf, column, projection, n_iter=1, dt=1e-9))
        after = result.to_geodataframe().geometry
        shapes, largest = added_overlap(gdf.geometry.values, after.values)
        note = messages[0].split(": ", 1)[1].split(". A morph")[0] if messages else "none"
        rows.append(f"| {name} | flow | {len(messages)} | {note} | {largest:.0%} | {seconds:.1f} |")
        print(rows[-1], flush=True)
        panels.append((name, gdf.geometry, after, shapes, bool(messages)))

        if name in ("US counties", "World on the sphere", "World in Mollweide without Antarctica"):
            continue
        for label, premorph in (("Voronoi", None), ("Voronoi with pre-morph", True)):
            options = VoronoiOptions(n_iter=2, prescale_components=True)
            _, messages, seconds = collect(
                lambda options=options, premorph=premorph: create_voronoi_cartogram(
                    gdf, weights=column, projection=projection, premorph=premorph, options=options
                )
            )
            note = f"{len(messages)} warning(s)" if messages else "none"
            rows.append(f"| {name} | {label} | {len(messages)} | {note} | | {seconds:.1f} |")
            print(rows[-1], flush=True)
        _, messages, seconds = collect(
            lambda: create_symbol_cartogram(gdf, column, pre_scale=True, projection=projection, show_progress=False)
        )
        rows.append(f"| {name} | symbols | {len(messages)} | {'warning' if messages else 'none'} | | {seconds:.1f} |")
        print(rows[-1], flush=True)

    head = (
        "| input | path | warnings | what the warning says | largest added overlap, measured here | seconds |\n"
        "|---|---|---|---|---|---|\n"
    )
    (HERE / "table.md").write_text(head + "\n".join(rows) + "\n")
    draw(panels)


def draw(panels):
    fig, axes = plt.subplots(len(panels), 2, figsize=(14, 3.6 * len(panels)), layout="constrained")
    for (name, before, after, shapes, warned), (left, right) in zip(panels, axes, strict=True):
        if name.startswith("US"):
            # Alaska's islands east of longitude 0 are drawn next to the rest
            def move(c):
                return np.where(c[:, :1] > 0, c - [360, 0], c)

            if before.crs is not None and before.crs.is_geographic:
                before = gpd.GeoSeries(shapely.transform(before.values, move))
                after = gpd.GeoSeries(shapely.transform(after.values, move))
                shapes = list(shapely.transform(np.asarray(shapes, dtype=object), move))
        both = np.asarray([*before.values, *after.values], dtype=object)
        low, high = shapely.total_bounds(both)[:2], shapely.total_bounds(both)[2:]
        for ax, geometries, title in ((left, before, "input"), (right, after, "pre-scaled")):
            colors = [plt.get_cmap("tab20")(i % 20) for i in range(len(geometries))]
            gpd.GeoSeries(geometries.values).plot(ax=ax, color=colors, edgecolor="black", linewidth=0.2, alpha=0.6)
            ax.set_xlim(low[0], high[0])
            ax.set_ylim(low[1], high[1])
            ax.set_aspect("equal")
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_title(f"{name}: {title}", fontsize=10)
        if shapes:
            gpd.GeoSeries(shapes).plot(ax=right, color="red", edgecolor="red", linewidth=1.0)
        right.set_title(f"{name}: pre-scaled, {'warns' if warned else 'no warning'}", fontsize=10)
    fig.savefig(HERE / "overlap.png", dpi=80)
    plt.close(fig)


if __name__ == "__main__":
    main()
