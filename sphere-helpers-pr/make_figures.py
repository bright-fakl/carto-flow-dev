"""Figures of the page: conversion to longitude and latitude at the antimeridian, area error of the conversion,
and a flow cartogram of Africa checked on the earth. Run from a carto-flow checkout: uv run python make_figures.py."""

import json
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from shapely.geometry import box

from carto_flow.data import load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.geo_utils import check_geodesic_areas, equal_area_crs, geodesic_area, to_lonlat

warnings.filterwarnings("ignore")
OUT = Path(__file__).parent
STYLE = {"color": "#b8cbe0", "edgecolor": "k", "linewidth": 0.25}

# 1. antimeridian: a map centered on 150 E converted back vertex by vertex and with to_lonlat
world = load_world(max_segment_length=0.5)
pacific = world.to_crs(equal_area_crs(lon_0=150))
pacific = pacific.explode(index_parts=False)
pacific = pacific[pacific.geometry.bounds.pipe(lambda b: b.maxx - b.minx) < 2e7]
fig, axes = plt.subplots(1, 2, figsize=(15, 4.2))
pacific.to_crs(4326).plot(ax=axes[0], **STYLE)
axes[0].set_title("pacific.to_crs(4326)")
to_lonlat(pacific).plot(ax=axes[1], **STYLE)
axes[1].set_title("to_lonlat(pacific)")
fig.tight_layout()
fig.savefig(OUT / "fig_antimeridian.png", dpi=110)

# 2. edges: large rectangles in a polar azimuthal projection, converted with and without added vertices
crs = equal_area_crs("laea", lat_0=90)
cells = [box(x, y, x + 2e6, y + 2e6) for x in (-5e6, -3e6, 1e6, 3e6) for y in (-5e6, -3e6, 1e6, 3e6)]
planar = np.array([c.area for c in cells])
fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))
for ax, densify, title in zip(axes, [None, 25_000.0], ["densify=None", "densify=25000 (default)"], strict=True):
    converted = to_lonlat(cells, crs, densify=densify)
    error = (geodesic_area(converted) / planar - 1) * 100
    for polygon, value in zip(to_lonlat(cells, crs), error, strict=True):
        for part in getattr(polygon, "geoms", [polygon]):
            ax.fill(*part.exterior.xy, color=plt.cm.RdBu_r((value + 3) / 6), ec="k", lw=0.3)
    ax.set_title(f"{title}: largest area error {np.abs(error).max():.2f} %")
    ax.set_xlim(-180, 180)
    ax.set_ylim(0, 90)
fig.colorbar(plt.cm.ScalarMappable(plt.Normalize(-3, 3), "RdBu_r"), ax=axes, label="area error, %", shrink=0.8)
fig.savefig(OUT / "fig_edges.png", dpi=110)

# 3. flow cartogram of Africa: planar projection, then back to the earth and checked
africa = load_world().query("continent == 'Africa'")
projected = africa.to_crs(equal_area_crs("laea", lon_0=20))
cartogram = create_flow_cartogram(projected, "pop_est", options=MorphOptions(show_progress=False))
result = to_lonlat(cartogram.to_geodataframe())
share = africa["pop_est"] / africa["pop_est"].sum()
target = share * geodesic_area(africa).sum()
check = check_geodesic_areas(result, target)
fig, axes = plt.subplots(1, 3, figsize=(15, 5))
africa.plot(ax=axes[0], **STYLE)
axes[0].set_title("input, longitude and latitude")
result.plot(ax=axes[1], **STYLE)
axes[1].set_title("result of to_lonlat")
result.assign(e=check.log2_error).plot(ax=axes[2], column="e", cmap="RdBu_r", vmin=-0.1, vmax=0.1, legend=True,
                                        edgecolor="k", linewidth=0.25)
axes[2].set_title(f"log2(area / target): mean {check.mean_error_pct:.2f} %, max {check.max_error_pct:.2f} %")
fig.tight_layout()
fig.savefig(OUT / "fig_africa.png", dpi=110)
errors = cartogram.get_errors()
print(json.dumps({"planar": [errors.mean_error_pct, errors.max_error_pct],
                  "geodesic": [check.mean_error_pct, check.max_error_pct]}))
