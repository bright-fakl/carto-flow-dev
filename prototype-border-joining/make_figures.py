"""Before/after figures of the border joining prototype.

Run with the source trees of carto-flow on main, on main with PR 463, and of the prototype, and with the US states of
before PR 459 (``git show fa0b5c7^:src/carto_flow/data/us_states.parquet > old_states.parquet``):

    python make_figures.py MAIN/src PR463/src PROTOTYPE/src old_states.parquet

Writes joining.png, us_states.png, us_inexact.png, europe.png and needles.png next to itself.
"""

import os
import pickle
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from shapely.geometry import Polygon, box

OUT = Path(__file__).resolve().parent
NAMES = ("main", "main with PR 463", "prototype")
S1 = dict(strength=1.0, coast_weight=0.0)

# toy inputs for the joining step, with a tolerance of 0.2 so that the offsets can be seen
TOL = 0.2
TOYS = {
    "junction next to the end of a border": [
        [(0, 0), (7, 0), (6.1, 0.12), (6.1, 4), (0, 4)],
        [(0, -3), (10, -3), (10, 0), (7, 0), (0, 0)],
        [(7, 0), (10, 0), (10, 4), (6.1, 4), (6.1, 0.12)],
    ],
    "two copies that differ slightly": [
        [(0, -3), (4.96, -3), (5.02, 0.45), (4.97, 4), (0, 4)],
        [(5.06, -3), (10, -3), (10, 4), (5.08, 4), (5.11, 0.55)],
    ],
    "needle in one region (not closed)": [
        [(0, -3), (10, -3), (10, 4), (5.08, 4), (5, -1), (4.92, 4), (0, 4)],
    ],
    "strait narrower than the tolerance (closed)": [
        [(0, -3), (4.95, -3), (4.95, 4), (0, 4)],
        [(5.08, -3), (10, -3), (10, 4), (5.08, 4)],
    ],
    "overlap, borders in the same direction": [
        [(0, -3), (10, -3), (10, 4), (0, 4)],
        [(5, -2.9), (8, -2.9), (8, 0), (5, 0)],
    ],
}


def us():
    from carto_flow.data import load_us_states

    g = load_us_states()
    return g[~g["name"].isin(["Alaska", "Hawaii"])].reset_index(drop=True).to_crs(5070)


def old_states(path):
    g = gpd.read_parquet(path)
    return g[~g["name"].isin(["Alaska", "Hawaii"])].reset_index(drop=True).to_crs(5070)


def valid_polygons(geometry):
    """The geometry made valid, without the lines that a repair can leave."""
    parts = shapely.get_parts(shapely.get_parts(shapely.make_valid(geometry)))
    return shapely.union_all([p for p in parts if p.geom_type == "Polygon"])


def vertex_shift(g):
    """Every vertex of every region moved on its own by up to 1 cm."""
    rng = np.random.default_rng(0)

    def ring(r):
        c = np.asarray(r.coords)[:-1]
        return c + rng.uniform(-0.007, 0.007, c.shape)

    def polygon(p):
        return Polygon(ring(p.exterior), [ring(i) for i in p.interiors])

    out = g.copy()
    out["geometry"] = [
        polygon(p)
        if p.geom_type == "Polygon"
        else shapely.MultiPolygon([polygon(q) for q in p.geoms])
        for p in g.geometry
    ]
    out["geometry"] = [valid_polygons(p) for p in out.geometry]
    return out


def region_shift(g):
    """Each region's copy of its borders moved as a whole by up to 1 cm (the example of issue 460)."""
    rng = np.random.default_rng(0)
    out = g.copy()
    out["geometry"] = [
        shapely.transform(p, lambda c: c + rng.uniform(-0.007, 0.007, 2))
        for p in g.geometry
    ]
    return out


def compute(out, old):
    from carto_flow import compact_coverage
    from carto_flow._map import read_polygons
    from carto_flow.compaction.mesh import join_borders
    from carto_flow.data import load_world

    data = {}
    for name, rings in TOYS.items():
        map_ = read_polygons([Polygon(r) for r in rings])
        extent = np.ptp(map_.points[map_.ring_vertices], axis=0).max()
        pos, joined = join_borders(map_, TOL / 2 / extent)
        data["toy " + name] = [(r, pos[ids]) for r, _, ids in joined]
    world = load_world().to_crs("EPSG:6933")
    cases = {
        "us": (us(), {}),
        "us_s1": (us(), S1),
        "region": (region_shift(us()), S1),
        "inexact": (vertex_shift(us()), S1),
        "world": (world, {}),
        "needles": (old_states(old), {}),
        "needles_s1": (old_states(old), S1),
    }
    for name, (g, options) in cases.items():
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            data[name] = compact_coverage(g, **options).to_geodataframe()
        mesh = read_polygons(g.geometry)
        pos, joined = join_borders(mesh)
        data["join " + name] = [(r, pos[ids]) for r, _, ids in joined]
    with open(out, "wb") as f:
        pickle.dump(data, f)


def edges(rings):
    """The edges of joined rings by the number of rings that use them."""
    uses = {}
    for _, p in rings:
        for a, b in zip(p, np.roll(p, -1, axis=0)):
            key = tuple(sorted([tuple(a.round(6)), tuple(b.round(6))]))
            uses[key] = uses.get(key, 0) + 1
    return uses


def draw_toys(results):
    fig, axes = plt.subplots(
        len(TOYS), 4, figsize=(16, 3.3 * len(TOYS)), constrained_layout=True
    )
    fills = ("#c6dbef", "#fdd0a2", "#c7e9c0")
    for row, (name, rings) in zip(axes, TOYS.items()):
        panels = [[(i, np.array(r, float)) for i, r in enumerate(rings)]]
        panels += [results[n]["toy " + name] for n in NAMES]
        for ax, panel, title in zip(row, panels, ("input", *NAMES)):
            for r, p in panel:
                ax.fill(*p.T, color=fills[r % 3], alpha=0.7, lw=0)
            for key, n in edges(panel).items():
                xy = np.array(key).T
                color = (
                    "k"
                    if title == "input"
                    else {1: "#d6604d", 2: "#1a9850"}.get(n, "#c51b8a")
                )
                ax.plot(*xy, color=color, lw={1: 1.5, 2: 1.5}.get(n, 4))
                ax.plot(*xy, "o", color="k", ms=3)
            ax.set_title(f"{name}\n{title}" if title == "input" else title, fontsize=10)
            ax.set_xlim(-0.5, 10.5)
            ax.set_ylim(-3.4, 4.4)
            ax.set_axis_off()
    fig.savefig(OUT / "joining.png", dpi=85)


def draw(results, cases, filename, inputs, window=None, height=3.2):
    fig, axes = plt.subplots(
        len(cases),
        4,
        figsize=(20, height * len(cases)),
        constrained_layout=True,
        squeeze=False,
    )
    for row, (case, label) in zip(axes, cases):
        source = inputs[case]
        source.plot(ax=row[0], color="#eeeeee", edgecolor="k", lw=0.4)
        row[0].set_title(f"input: {label}", fontsize=11)
        area = source.area.sum()
        for ax, name in zip(row[1:], NAMES):
            result = results[name][case]
            result.plot(ax=ax, color="#9ecae1", edgecolor="#08306b", lw=0.5)
            source.boundary.plot(ax=ax, color="k", lw=0.3, alpha=0.5)
            a = shapely.make_valid(source.geometry.values)
            b = shapely.make_valid(result.geometry.values)
            change = shapely.area(shapely.symmetric_difference(a, b)).sum() / area
            ax.set_title(f"{name}: change {change:.3f}", fontsize=11)
        for ax in row:
            ax.set_axis_off()
            if window is not None:
                ax.set_xlim(window[0], window[2])
                ax.set_ylim(window[1], window[3])
    fig.savefig(OUT / filename, dpi=85)


def main(sources, old):
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        for i, (name, src) in enumerate(zip(NAMES, sources)):
            out = f"{tmp}/{i}.pkl"
            env = {**os.environ, "PYTHONPATH": str(Path(src).resolve())}
            subprocess.run(
                [sys.executable, __file__, "--compute", out, str(Path(old).resolve())],
                env=env,
                check=True,
            )
            with open(out, "rb") as f:
                results[name] = pickle.load(f)

    from carto_flow.data import load_world

    world = load_world().to_crs("EPSG:6933")
    inputs = {
        "us": us(),
        "us_s1": us(),
        "region": region_shift(us()),
        "inexact": vertex_shift(us()),
        "world": world,
        "needles": old_states(old),
        "needles_s1": old_states(old),
    }
    draw_toys(results)
    draw(
        results,
        [
            ("us", "US states, default"),
            ("us_s1", "US states, strength 1, coast weight 0"),
        ],
        "us_states.png",
        inputs,
    )
    draw(
        results,
        [
            ("region", "1 cm per region, strength 1"),
            ("inexact", "1 cm per vertex, strength 1"),
        ],
        "us_inexact.png",
        inputs,
    )
    europe = (
        gpd.GeoSeries([box(-11, 34, 35, 62)], crs=4326).to_crs("EPSG:6933").total_bounds
    )
    draw(
        results,
        [("world", "world, default (Europe shown)")],
        "europe.png",
        inputs,
        window=europe,
        height=3.6,
    )
    draw(
        results,
        [("needles", "two needles, default"), ("needles_s1", "two needles, strength 1")],
        "needles.png",
        inputs,
    )


if __name__ == "__main__":
    if sys.argv[1] == "--compute":
        compute(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1:4], sys.argv[4])
