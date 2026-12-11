# Before/after figures of prescale_components on the sphere (MorphOptions(domain="sphere", prescale_components=...),
# grid 256, default options otherwise) on the cases of the pole study: T0 countries with |lat| < 30, T1 world countries
# by population (with Antarctica), T1eq (T1 turned so that Antarctica lies on the equator), T2 and T3 82 Voronoi
# cells covering the sphere. Also writes metrics.json: error, iterations, time (min of 3) and the shape of the regions
# that shrink most (perimeter divided by that of a spherical cap of equal area).
#
# Usage, from a carto-flow checkout on the branch that adds sphere prescaling:
#   uv run python make_figures.py run     (writes results.pkl and metrics.json next to this file)
#   uv run python make_figures.py plot    (writes fig_*.png)
# make_figures.py of sphere-pole-solver-pr must be next to this directory (it provides the test cases and the plots).
# The pickle is not committed.

import json
import os
import pickle
import sys
import time
import warnings

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np

warnings.simplefilter("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "pole_solver_figures", os.path.join(HERE, "..", "sphere-pole-solver-pr", "make_figures.py")
)
_pole = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_pole)
VIEWS, draw, load, ratio = _pole.VIEWS, _pole.draw, _pole.load, _pole.ratio

from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram  # noqa: E402
from carto_flow.flow_cartogram.sphere import RADIUS, to_plane  # noqa: E402
from carto_flow.flow_cartogram.sphere_rings import SphereRings, _unit  # noqa: E402

RUNS = [("T0", 500), ("T1", 500), ("T1", 2000), ("T1eq", 2000), ("T2", 500), ("T3", 500)]


def shape(plane_geometries):
    """Perimeter of every region divided by the perimeter of a spherical cap of the same area."""
    rings = SphereRings(list(plane_geometries))
    p = _unit(rings.coords)
    nxt = np.arange(1, len(p) + 1)
    nxt[rings.ring_off[1:] - 1] = rings.ring_off[:-1]
    edge = RADIUS * np.arccos(np.clip(np.einsum("ij,ij->i", p, p[nxt]), -1, 1))
    ring_of_vertex = np.repeat(np.arange(len(rings.ring_off) - 1), np.diff(rings.ring_off))
    perimeter = np.bincount(rings.ring_geom[ring_of_vertex], edge, minlength=len(rings.geom_off) - 1)
    area = rings.compute_areas()
    cap = np.sqrt(np.maximum(area * (4 * np.pi * RADIUS**2 - area), 1e-300)) / RADIUS
    return perimeter / cap, area


def run():
    out, metrics = {}, {}
    for case, n_iter in RUNS:
        gdf = load(case)
        for prescale in (False, True):
            opts = MorphOptions(
                domain="sphere", grid=256, n_iter=n_iter, show_progress=False, prescale_components=prescale
            )
            create_flow_cartogram(gdf.iloc[:3], "value", options=opts.copy_with(n_iter=2, prescale_components=False))
            secs = []
            for _ in range(3):
                t0 = time.perf_counter()
                res = create_flow_cartogram(gdf, "value", options=opts)
                secs.append(time.perf_counter() - t0)
            r = dict(
                names=list(gdf["name_"]),
                values=gdf["value"].to_numpy(float),
                input=list(gdf.geometry),
                output=list(res.to_geodataframe().geometry),
                sec=min(secs),
                it=res.niterations,
                status=res.status.value,
            )
            ratio_, area = shape(res.get_geometry())
            in_ratio, _ = shape(to_plane(gdf).geometry)
            q = ratio(r)
            err = (2 ** np.abs(np.log2(q)) - 1) * 100
            r["perimeter_ratio"], r["input_perimeter_ratio"] = ratio_, in_ratio
            out[(case, n_iter, prescale)] = r
            metrics[f"{case}_{n_iter}_{'on' if prescale else 'off'}"] = dict(
                status=r["status"], iterations=r["it"], seconds=round(r["sec"], 2),
                error_mean=round(float(err.mean()), 2), error_max=round(float(err.max()), 1),
                worst=[(r["names"][i], round(float(err[i]), 1)) for i in np.argsort(-err)[:3]],
            )  # fmt: skip
            print(case, n_iter, prescale, metrics[f"{case}_{n_iter}_{'on' if prescale else 'off'}"], flush=True)
    with open(os.path.join(HERE, "results.pkl"), "wb") as f:
        pickle.dump(out, f)
    with open(os.path.join(HERE, "metrics.json"), "w") as f:
        json.dump(metrics, f, indent=1)


FIGURES = [
    ("T1", 500, ["world", "south pole"]),
    ("T1", 2000, ["world", "south pole"]),
    ("T1eq", 2000, ["world", "Antarctica (on the equator)"]),
    ("T0", 500, ["world"]),
    ("T2", 500, ["north pole", "south pole"]),
    ("T3", 500, ["north pole", "south pole"]),
]


def shapes(runs):
    """Perimeter ratio of the eight regions that shrink most, input, without and with prescale_components."""
    from carto_flow.geo_utils.sphere import geodesic_area

    table = {}
    for case, n_iter in (("T1", 500), ("T1eq", 2000)):
        off, on = runs[(case, n_iter, False)], runs[(case, n_iter, True)]
        area = geodesic_area(np.asarray(off["input"], dtype=object))
        shrink = off["values"] / off["values"].sum() * area.sum() / area
        table[f"{case}_{n_iter}"] = [
            dict(
                region=off["names"][i], target_over_area=round(float(shrink[i]), 4),
                input=round(float(off["input_perimeter_ratio"][i]), 2),
                off=round(float(off["perimeter_ratio"][i]), 2), on=round(float(on["perimeter_ratio"][i]), 2),
            )
            for i in np.argsort(shrink)[:8]
        ]  # fmt: skip
    with open(os.path.join(HERE, "shapes.json"), "w") as f:
        json.dump(table, f, indent=1)


def plot():
    runs = pickle.load(open(os.path.join(HERE, "results.pkl"), "rb"))
    shapes(runs)
    for case, n_iter, views in FIGURES:
        fig, axes = plt.subplots(len(views), 2, figsize=(12, 4.2 * len(views) + 0.6), squeeze=False)
        for col, (label, prescale) in enumerate((("off", False), ("prescale_components", True))):
            r = runs[(case, n_iter, prescale)]
            q = ratio(r)
            err = (2 ** np.abs(np.log2(q)) - 1) * 100
            for row, view in enumerate(views):
                draw(r, q, axes[row, col], VIEWS[view])
                head = f"{label}: {r['status']} after {r['it']} iterations, {r['sec']:.1f} s\nerror mean {err.mean():.1f} %, max {err.max():.0f} %"
                axes[row, col].set_title(head + f"\n{view}" if row == 0 else view, fontsize=9)
        sm = plt.cm.ScalarMappable(cmap="RdBu_r", norm=plt.Normalize(-2, 2))
        fig.colorbar(sm, ax=axes, shrink=0.5, label="log2(area / target), clipped to +-2")
        fig.savefig(os.path.join(HERE, f"fig_{case}_n{n_iter}.png"), dpi=90, bbox_inches="tight")
        plt.close(fig)


if __name__ == "__main__":
    run() if sys.argv[1] == "run" else plot()
