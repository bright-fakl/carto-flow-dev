"""``python make_figures.py run before.pkl`` on main, ``python make_figures.py run after.pkl`` on the branch, then
``python make_figures.py draw before.pkl after.pkl``."""

import pickle
import sys
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.data import load_world
from carto_flow.voronoi_cartogram import create_voronoi_cartogram

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent


def to_360(geometries):
    out = []
    for geometry in geometries:
        parts = []
        for part in shapely.get_parts(geometry):
            minx, _, maxx, _ = part.bounds
            if maxx <= 0:
                parts.append(shapely.transform(part, lambda c: c + np.array([360.0, 0.0])))
            elif minx >= 0:
                parts.append(part)
            else:
                for piece in shapely.get_parts(shapely.intersection(part, shapely.box(-180, -90, 0, 90))):
                    parts.append(shapely.transform(piece, lambda c: c + np.array([360.0, 0.0])))
                parts += list(shapely.get_parts(shapely.intersection(part, shapely.box(0, -90, 180, 90))))
        out.append(shapely.union_all(parts))
    return out


world = load_world()
countries = world.sort_values("pop_est", ascending=False).iloc[:10].reset_index(drop=True)
shifted = countries.copy()
shifted["geometry"] = to_360(countries.geometry.values)
continents = world.dissolve("continent", aggfunc={"pop_est": "sum"}).reset_index()
continents = continents[continents.continent.isin(["Africa", "Asia", "Europe"])].reset_index(drop=True)


def attempt(data, boundary):
    try:
        result = create_voronoi_cartogram(data, weights="pop_est", projection="sphere", boundary=boundary, validate=False)
        return {"cells": result.to_geodataframe(), "errors": result.area_errors}
    except Exception as error:  # noqa: BLE001
        return {"error": f"{type(error).__name__}: {error}"}


if sys.argv[1] == "run":
    out = {"360": attempt(shifted, "union"), "continents": attempt(continents, "bbox")}
    pickle.dump(out, open(sys.argv[2], "wb"))
else:
    before, after = (pickle.load(open(p, "rb")) for p in sys.argv[2:4])
    fig, axes = plt.subplots(2, 3, figsize=(17, 8))
    colors = plt.cm.tab10(np.arange(10))
    for row, (key, data, label) in enumerate([("360", shifted, "10 most populous countries, longitudes from 0 to 360"), ("continents", continents, "Africa, Asia and Europe")]):
        data.plot(ax=axes[row, 0], color=colors[: len(data)], edgecolor="black", linewidth=0.3)
        axes[row, 0].set_title(f"input: {label}", fontsize=9)
        for ax, name, res in ((axes[row, 1], "main", before[key]), (axes[row, 2], "this pull request", after[key])):
            if "error" in res:
                ax.text(0.5, 0.5, res["error"].replace(". ", ".\n").replace(", but", ",\nbut"), ha="center", va="center", fontsize=8, wrap=True)
                ax.set_axis_off()
                ax.set_title(name, fontsize=9)
            else:
                res["cells"].plot(ax=ax, color=colors[: len(data)], edgecolor="black", linewidth=0.3)
                err = np.abs(res["errors"])
                ax.set_title(f"{name}: area error, mean {err.mean():.3g} %, max {err.max():.3g} %", fontsize=9)
                ax.set_xlim(-180, 180)
                ax.set_ylim(-90, 90)
    axes[0, 0].set_xlim(0, 360)
    fig.tight_layout()
    fig.savefig(HERE / "input.png", dpi=80)
