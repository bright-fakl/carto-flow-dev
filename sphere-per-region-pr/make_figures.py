"""Figures of the page: noncontiguous cartogram, partition and dot density of the world with and without
local_equal_area, with areas measured on the ellipsoid. Run from a carto-flow checkout: uv run python make_figures.py."""

import json
import time
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from carto_flow.data import load_us_census, load_world
from carto_flow.geo_utils import equal_area_crs, geodesic_area
from carto_flow.noncontiguous_cartogram import create_noncontiguous_cartogram
from carto_flow.proportional_cartogram import generate_dot_density, partition_geometries

warnings.filterwarnings("ignore")
OUT = Path(__file__).parent
BASE = {"color": "#e4e4e4", "edgecolor": "#999999", "linewidth": 0.2}
FILL = {"color": "#4a78b5", "edgecolor": "k", "linewidth": 0.15}
numbers = {}

world = load_world()
true_area = geodesic_area(world)
values = world["pop_est"].to_numpy(float)
projected = world.to_crs(equal_area_crs())
lonlat = world.to_crs(4326)


def summary(actual, target):
    error = np.abs(actual / target - 1)[target > 0] * 100
    return [round(float(error.mean()), 3), round(float(error.max()), 3)]


# 1. noncontiguous: planar in the projection against one local projection per region
fig, axes = plt.subplots(3, 1, figsize=(13, 19))
for ax, (name, frame, kwargs) in zip(
    axes,
    [
        ("planar, longitude and latitude as x and y", lonlat, {}),
        ("planar, equal-area cylindrical (result converted for display)", projected, {}),
        ("local_equal_area=True", world, {"local_equal_area": True}),
    ],
    strict=True,
):
    start = time.perf_counter()
    result = create_noncontiguous_cartogram(frame, "pop_est", **kwargs)
    seconds = time.perf_counter() - start
    out = result.geometries
    if out.crs.is_projected:
        from carto_flow.geo_utils import to_lonlat

        out = to_lonlat(out)
    # target: value share times the area on the earth of the region that keeps its size
    densest = np.nanargmax(values / true_area)
    target = values * true_area[densest] / values[densest]
    numbers[name] = {"mean_max_pct": summary(geodesic_area(out), target), "seconds": round(seconds, 2)}
    lonlat.plot(ax=ax, **BASE)
    out.plot(ax=ax, **FILL)
    mean, worst = numbers[name]["mean_max_pct"]
    ax.set_title(f"{name}: area error on the earth mean {mean} %, max {worst} %")
    ax.set_xlim(-180, 180)
    ax.set_ylim(-90, 90)
fig.tight_layout()
fig.savefig(OUT / "fig_noncontiguous.png", dpi=100)

# 2. the regions at the antimeridian, each seen from its center
names = ["Russia", "Fiji", "Antarctica"]
fig, axes = plt.subplots(2, 3, figsize=(13, 9))
planar = create_noncontiguous_cartogram(projected, "pop_est", reference=None or "densest").geometries
for column, name in enumerate(names):
    row = world[world["name"] == name]
    share = row.assign(v=1.0)
    local = create_noncontiguous_cartogram(share, "v", reference=4 / geodesic_area(row)[0], local_equal_area=True)
    old = create_noncontiguous_cartogram(projected[projected["name"] == name].assign(v=1.0), "v",
                                         reference=4 / geodesic_area(row)[0])
    point = row.geometry.iloc[0].representative_point()
    center = {"Russia": (100, 65), "Fiji": (180, -17), "Antarctica": (0, -90)}[name]
    view = equal_area_crs("laea", lon_0=center[0], lat_0=center[1])
    from carto_flow.geo_utils import to_lonlat

    for ax, result, title in [(axes[0, column], to_lonlat(old.geometries), "planar (cylindrical)"),
                              (axes[1, column], local.geometries, "local_equal_area=True")]:
        row.to_crs(view).plot(ax=ax, **BASE)
        result.to_crs(view).plot(ax=ax, **FILL)
        ax.set_title(f"{name}, 1/4 of the area: {title}", fontsize=9)
        # keep the view on the input region; a result placed elsewhere on the earth falls outside it
        west, south, east, north = row.to_crs(view).total_bounds
        margin = 0.15 * max(east - west, north - south)
        ax.set_xlim(west - margin, east + margin)
        ax.set_ylim(south - margin, north + margin)
        ax.set_axis_off()
fig.tight_layout()
fig.savefig(OUT / "fig_seam.png", dpi=110)

# 3. partition: share of the area on the earth
region = world[world["name"].isin(["Russia", "Canada", "United States of America", "Brazil", "Australia",
                                   "Greenland"])].assign(share=0.3)
fig, axes = plt.subplots(2, 1, figsize=(13, 13))
for ax, method in zip(axes, ["shrink", "split"], strict=True):
    for name, frame, kwargs in [("lonlat", region, {}), ("local", region, {"local_equal_area": True})]:
        part = partition_geometries(frame, "share", method=method, **kwargs)
        actual = geodesic_area(part["geometry_share"]) / geodesic_area(frame)
        numbers[f"{method} {name}"] = {n: round(float(a), 4) for n, a in zip(frame["name"], actual, strict=True)}
    world.plot(ax=ax, **BASE)
    part.set_geometry("geometry_complement").plot(ax=ax, color="#c9d6ea", edgecolor="k", linewidth=0.15)
    part.set_geometry("geometry_share").plot(ax=ax, **FILL)
    ax.set_title(f"partition_geometries, method='{method}', share 0.3, local_equal_area=True")
    ax.set_xlim(-180, 180)
    ax.set_ylim(-60, 85)
fig.tight_layout()
fig.savefig(OUT / "fig_partition.png", dpi=100)

# 4. dot density
box_region = world[world["name"].isin(["Russia", "Canada", "Brazil"])].assign(v=1.0)
fig, axes = plt.subplots(2, 1, figsize=(13, 13))
north = equal_area_crs("laea", lat_0=90)
for ax, local in zip(axes, [False, True], strict=True):
    russia = world[world["name"] == "Russia"].assign(v=1.0)
    dots = generate_dot_density(russia, "v", n_dots=4000, seed=0, local_equal_area=local)
    view = equal_area_crs("laea", lon_0=100, lat_0=65)
    russia.to_crs(view).plot(ax=ax, **BASE)
    dots.to_crs(view).plot(ax=ax, markersize=1.5, color="k")
    ax.set_title(f"Russia, 4000 dots, local_equal_area={local} (shown in an equal-area projection)")
    ax.set_axis_off()
fig.tight_layout()
fig.savefig(OUT / "fig_dots.png", dpi=100)

# 5. regional data keeps its look: US states in Albers, planar against local_equal_area
states = load_us_census(population=True)
albers = states.to_crs(5070)
column = "Population" if "Population" in albers.columns else "population"
fig, axes = plt.subplots(1, 2, figsize=(15, 5))
for ax, kwargs, title in [(axes[0], {}, "planar"), (axes[1], {"local_equal_area": True}, "local_equal_area=True")]:
    out = create_noncontiguous_cartogram(albers, column, **kwargs).geometries.to_crs(5070)
    albers.plot(ax=ax, **BASE)
    out.plot(ax=ax, **FILL)
    ax.set_title(f"US states, {title}")
    ax.set_xlim(-2.5e6, 2.4e6)
    ax.set_ylim(2e5, 3.3e6)
    ax.set_axis_off()
fig.tight_layout()
fig.savefig(OUT / "fig_states.png", dpi=110)
print(json.dumps(numbers, indent=1))
