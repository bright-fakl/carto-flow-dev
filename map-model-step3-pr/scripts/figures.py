"""Figures from the outputs of runs.py: python figures.py OUT_DIR FIGURE_DIR (with the package of the branch)."""

import pickle
import sys
import warnings

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shapely

from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.flow_cartogram._regions import SphereRegions, SphereSegments

warnings.simplefilter("ignore")
out, dest = sys.argv[1], sys.argv[2]
before = pickle.load(open(f"{out}/before.pkl", "rb"))
after = pickle.load(open(f"{out}/after.pkl", "rb"))
inputs = {n: pd.read_pickle(f"{out}/{n}.pkl") for n in ("world", "turned", "triangle", "states")}


def draw(ax, geometries, crs, title, edge="black"):
    frame = gpd.GeoDataFrame(geometry=geometries).to_crs(crs)
    frame.plot(ax=ax, color="#dce6f2", edgecolor=edge, linewidth=0.3)
    ax.set_title(title, fontsize=10)
    ax.set_axis_off()


def panels(name, source, cases, crs="EPSG:8857", size=(15, 3.2)):
    fig, axes = plt.subplots(len(cases), 3, figsize=(size[0], size[1] * len(cases)), squeeze=False)
    for row, case in zip(axes, cases, strict=True):
        draw(row[0], inputs[source].geometry, crs, f"input ({case})")
        for ax, label, result in ((row[1], "before (main)", before), (row[2], "after (branch)", after)):
            r = result[case]
            draw(ax, r["geometry"], crs, f"{label}: mean {r['mean']:.2f} %, max {r['max']:.0f} %")
    fig.tight_layout()
    fig.savefig(f"{dest}/{name}.png", dpi=110)
    plt.close(fig)


panels("world", "world", ["world population", "world population, flow", "world GDP"])
panels("turned", "turned", ["turned world", "turned world, flow"])
panels("states", "states", ["states", "states, flow"], crs="EPSG:5070")
panels("triangle", "triangle", ["triangle"], crs="+proj=laea +lat_0=90 +datum=WGS84", size=(12, 4.2))

# crossings: the plain run and the repair, around a place where the plain run crosses itself
results = {}
for validity in ("check", "repair-crossings"):
    options = MorphOptions(show_progress=False, grid=64, validity=validity)
    r = create_flow_cartogram(inputs["states"], "Population", projection="sphere", options=options)
    regions = SphereRegions.from_plane(list(r._computed_geometry()))
    segments = SphereSegments(regions.coords, regions.ring_offsets)
    start = segments.starts[segments.crossing_mask()]
    results[validity] = (r.to_geodataframe().geometry, regions.coords[start])
    print(validity, "crossing segments", len(start), flush=True)

marks = results["check"][1]
lonlat = np.column_stack([np.degrees(np.arctan2(marks[:, 1], marks[:, 0])), np.degrees(np.arcsin(marks[:, 2]))])
count = [(np.abs(lonlat - p).max(axis=1) < 1.5).sum() for p in lonlat]
centers = []
for i in np.argsort(count)[::-1]:
    if all(np.abs(lonlat[i] - c).max() > 6 for c in centers):
        centers.append(lonlat[i])
    if len(centers) == 3:
        break
fig, axes = plt.subplots(len(centers), 3, figsize=(13, 4 * len(centers)))
for row, (x, y) in zip(axes, centers, strict=True):
    for ax, title, geometry in (
        (row[0], "input", inputs["states"].geometry),
        (row[1], 'before: validity="check"', results["check"][0]),
        (row[2], 'after: validity="repair-crossings"', results["repair-crossings"][0]),
    ):
        geometry.to_crs(4326).plot(ax=ax, color="#dce6f2", edgecolor="black", linewidth=0.5)
        ax.set_title(title, fontsize=10)
        ax.set_xlim(x - 1.5, x + 1.5)
        ax.set_ylim(y - 1.5, y + 1.5)
    near = lonlat[np.abs(lonlat - (x, y)).max(axis=1) < 1.5]
    row[1].plot(near[:, 0], near[:, 1], "r.", markersize=4)
fig.tight_layout()
fig.savefig(f"{dest}/crossings.png", dpi=100)
