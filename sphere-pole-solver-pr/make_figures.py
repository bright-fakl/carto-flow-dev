# Before/after figures of the whole-earth flow cartogram (MorphOptions(domain="sphere"), grid 256) on four test cases:
# T0 countries with |lat| < 30, T1 world countries by population (with Antarctica), T2 82 Voronoi cells covering the
# sphere with one cell on each pole, T3 the same cells with the north cap 8 x larger and the south cap 8 x smaller, and
# T1eq, T1 turned so that Antarctica lies on the equator, and L, lunes between meridians -180, 0, 60 and 180 with an
# island in the first, which comes to enclose both poles. Fill: log2 of output area / target area on the earth.
#
# Usage, from a carto-flow checkout (bundled data only):
#   git checkout sphere-pole-solver;  uv run python make_figures.py run after    (writes results_after.pkl, t1eq.pkl)
#   git checkout d04caec;             uv run python make_figures.py run before   (reads t1eq.pkl)
#   (a third argument, e.g. "L" or "T0,L", reruns only those cases into the existing pickle)
#   uv run python make_figures.py plot                                           (writes fig_*.png next to this file)
# The pickles are not committed.

import os
import pickle
import sys
import time
import warnings

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shapely
from scipy.spatial import SphericalVoronoi

warnings.simplefilter("ignore")

from carto_flow.data import load_world  # noqa: E402
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram  # noqa: E402
from carto_flow.geo_utils.sphere import _ring, _wrap, geodesic_area  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def _densify(p, step_deg):
    out = []
    for a, b in zip(p, np.roll(p, -1, axis=0)):
        ang = np.arccos(np.clip(a @ b, -1, 1))
        n = max(int(np.ceil(ang / np.radians(step_deg))), 1)
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append((np.sin((1 - t) * ang) * a + np.sin(t * ang) * b) / np.sin(ang))
    return np.vstack(out)


def voronoi_cells(n=80, seed=1, step_deg=1.5):
    """Spherical Voronoi cells of n random seeds plus one seed on each pole, in longitude and latitude."""
    pts = np.random.default_rng(seed).normal(size=(n, 3))
    pts = np.vstack([[0, 0, 1.0], [0, 0, -1.0], pts / np.linalg.norm(pts, axis=1)[:, None]])
    sv = SphericalVoronoi(pts, 1.0)
    sv.sort_vertices_of_regions()
    geoms = []
    for i, reg in enumerate(sv.regions):
        ring = sv.vertices[reg]
        if np.cross(ring[1] - ring[0], ring[2] - ring[0]) @ pts[i] < 0:
            ring = ring[::-1]
        p = _densify(ring, step_deg)
        ll = np.column_stack([np.degrees(np.arctan2(p[:, 1], p[:, 0])), np.degrees(np.arcsin(np.clip(p[:, 2], -1, 1)))])
        geoms.append(_wrap(_ring(np.vstack([ll, ll[:1]]))))
    return gpd.GeoDataFrame(geometry=geoms, crs="EPSG:4326")


def turned(gdf, rotation):
    """The regions turned on the sphere (needs the sphere_rings module of the branch)."""
    from carto_flow.flow_cartogram.sphere import RADIUS, from_plane, to_plane
    from carto_flow.flow_cartogram.sphere_rings import SphereRings, _chain, _unit

    rings = SphereRings(list(to_plane(gdf).geometry))
    p = _unit(rings.coords) @ rotation.T
    lon = np.arctan2(p[:, 1], p[:, 0])
    pole = (np.sign(p[:, 2]) * (np.hypot(p[:, 0], p[:, 1]) == 0)).astype(np.int8)
    x = np.empty(len(p))
    for a, b in zip(rings.ring_off[:-1], rings.ring_off[1:]):
        _chain(lon, pole, RADIUS * lon[a], a, b, x)
    rings.coords = np.column_stack([x, RADIUS * p[:, 2]])
    out = gdf.copy()
    out["geometry"] = gpd.GeoSeries(from_plane(rings.geometries()), crs="EPSG:4326").make_valid()
    return out


def load(case):
    if case == "T1eq":
        path = os.path.join(HERE, "t1eq.pkl")
        if not os.path.exists(path):
            a = np.radians(90.0)
            turn = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
            turned(load("T1"), turn).to_pickle(path)
        return gpd.GeoDataFrame(pd.read_pickle(path))
    if case == "L":
        island = shapely.box(-100, -10, -80, 10)
        lunes = [
            shapely.box(-180, -90, 0, 90).difference(island),
            shapely.box(0, -90, 60, 90),
            shapely.box(60, -90, 180, 90),
            island,
        ]
        names = ["lune -180..0", "lune 0..60", "lune 60..180", "island"]
        values = [4.0, 1.0, 1.0, 0.05]
        geometry = shapely.segmentize(lunes, 2)
        return gpd.GeoDataFrame({"name_": names, "value": values}, geometry=geometry, crs="EPSG:4326")
    if case in ("T0", "T1"):
        w = load_world(max_segment_length=2.0)
        w["name_"] = w["name"]
        if case == "T1":
            w["value"] = w["pop_est"].astype(float)
            return w
        lat = np.array([g.representative_point().y for g in w.geometry])
        w = w[np.abs(lat) < 30].reset_index(drop=True)
        a = geodesic_area(w.geometry)
        w["value"] = a * 2 ** np.random.default_rng(0).uniform(-1, 1, len(a))
        return w
    v = voronoi_cells()
    a = geodesic_area(v.geometry)
    v["name_"] = ["north cap", "south cap"] + [f"cell {i}" for i in range(2, len(v))]
    if case == "T2":
        v["value"] = a * 2 ** np.random.default_rng(2).uniform(-1, 1, len(a))
    else:
        val = a * 2 ** np.random.default_rng(3).uniform(-0.5, 0.5, len(a))
        val[0], val[1] = 8 * a[0], a[1] / 8
        v["value"] = val
    return v


RUNS = [("T0", 500), ("T1", 500), ("T1", 2000), ("T1eq", 2000), ("T2", 500), ("T3", 500), ("L", 500)]


def run(label, only=None):
    path = os.path.join(HERE, f"results_{label}.pkl")
    out = pickle.load(open(path, "rb")) if only and os.path.exists(path) else {}
    for case, n_iter in RUNS:
        if only and case not in only:
            continue
        gdf = load(case)
        opts = MorphOptions(domain="sphere", grid=256, n_iter=n_iter, show_progress=False)
        create_flow_cartogram(gdf.iloc[:3], "value", options=opts.copy_with(n_iter=2))  # compile
        t0 = time.perf_counter()
        res = create_flow_cartogram(gdf, "value", options=opts)
        sec = time.perf_counter() - t0
        out[(case, n_iter)] = dict(
            names=list(gdf["name_"]),
            values=gdf["value"].to_numpy(float),
            input=list(gdf.geometry),
            output=list(res.to_geodataframe().geometry),
            sec=sec,
            it=res.niterations,
            status=res.status.value,
        )
        print(label, case, n_iter, res.status.value, res.niterations, f"{sec:.2f}s", flush=True)
    with open(path, "wb") as f:
        pickle.dump(out, f)


def ratio(r, plane=False):
    """Output area / target area; with *plane*, areas in the equal-area plane of the sphere (for regions around both
    poles, which geodesic_area does not measure)."""
    if plane:
        from carto_flow.flow_cartogram.sphere import to_plane

        def area(g):
            return to_plane(gpd.GeoDataFrame(geometry=g, crs="EPSG:4326")).area.to_numpy()
    else:

        def area(g):
            return geodesic_area(np.asarray(g, dtype=object))

    a_in, a_out = area(r["input"]), area(r["output"])
    target = a_in.sum() * r["values"] / r["values"].sum()
    floor = 1e-3 * target.mean()
    return np.maximum(a_out, floor) / np.maximum(target, floor)


def title(label, r, q):
    err = (2 ** np.abs(np.log2(q)) - 1) * 100
    return f"{label}: {r['status']} after {r['it']} iterations, {r['sec']:.1f} s\nerror mean {err.mean():.1f} %, max {err.max():.0f} %"


def draw(r, q, ax, view):
    from carto_flow import plot_globe

    gdf = gpd.GeoDataFrame({"log2": np.clip(np.log2(q), -2, 2)}, geometry=r["output"], crs="EPSG:4326")
    if view is None:
        gdf.plot("log2", cmap="RdBu_r", vmin=-2, vmax=2, ax=ax, edgecolor="k", linewidth=0.2)
        ax.set_xlim(-180, 180)
        ax.set_ylim(-90, 90)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
    else:
        plot_globe(gdf, "log2", view=view, cmap="RdBu_r", norm=plt.Normalize(-2, 2), legend=False, linewidth=0.2, ax=ax)


VIEWS = {"world": None, "north pole": (0, 90), "south pole": (0, -90), "Antarctica (on the equator)": (180, 0)}
FIGURES = [
    ("T0", 500, ["world"]),
    ("T1", 500, ["world", "south pole", "north pole"]),
    ("T1", 2000, ["world", "south pole", "north pole"]),
    ("T1eq", 2000, ["world", "Antarctica (on the equator)"]),
    ("T2", 500, ["north pole", "south pole"]),
    ("T3", 500, ["north pole", "south pole"]),
    ("L", 500, ["world", "north pole", "south pole"]),
]


def plot():
    runs = {label: pickle.load(open(os.path.join(HERE, f"results_{label}.pkl"), "rb")) for label in ("before", "after")}
    for case, n_iter, views in FIGURES:
        fig, axes = plt.subplots(len(views), 2, figsize=(12, 4.2 * len(views) + 0.6), squeeze=False)
        for col, label in enumerate(("before", "after")):
            r = runs[label][(case, n_iter)]
            q = ratio(r, plane=case == "L")
            for row, view in enumerate(views):
                draw(r, q, axes[row, col], VIEWS[view])
                axes[row, col].set_title(title(label, r, q) + f"\n{view}" if row == 0 else view, fontsize=9)
        sm = plt.cm.ScalarMappable(cmap="RdBu_r", norm=plt.Normalize(-2, 2))
        fig.colorbar(sm, ax=axes, shrink=0.5, label="log2(area / target), clipped to +-2")
        fig.savefig(os.path.join(HERE, f"fig_{case}_n{n_iter}.png"), dpi=90, bbox_inches="tight")
        plt.close(fig)


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(sys.argv[2], sys.argv[3].split(",") if len(sys.argv) > 3 else None)
    else:
        plot()
