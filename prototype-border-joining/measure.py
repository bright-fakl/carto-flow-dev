"""Topology of the joined borders on real, inexact and generated maps, and the time of joining.

Run with the source tree to measure on PYTHONPATH:

    PYTHONPATH=SRC python measure.py result.json old_states.parquet

old_states.parquet is ``git show fa0b5c7^:src/carto_flow/data/us_states.parquet``. The county level needs the bundled
county data.
"""

import json
import sys
import time
import warnings

import geopandas as gpd
import numpy as np
import shapely
from carto_flow._map import read_polygons
from carto_flow.compaction.mesh import join_borders
from carto_flow.data import load_us_census, load_us_states, load_world
from shapely.geometry import Polygon, box


def us(crs=None):
    g = load_us_states()
    g = g[~g["name"].isin(["Alaska", "Hawaii"])].reset_index(drop=True)
    return g if crs is None else g.to_crs(crs)


def census():
    return load_us_census().reset_index(drop=True)


def world():
    return load_world().to_crs("EPSG:6933")


def per_region(g, seed=0):
    rng = np.random.default_rng(seed)
    out = g.copy()
    out["geometry"] = [
        shapely.transform(p, lambda c: c + rng.uniform(-0.007, 0.007, 2))
        for p in g.geometry
    ]
    return out


def valid_polygons(geometry):
    """The geometry made valid, without the lines that a repair can leave."""
    parts = shapely.get_parts(shapely.get_parts(shapely.make_valid(geometry)))
    return shapely.union_all([p for p in parts if p.geom_type == "Polygon"])


def per_vertex(g, seed=0):
    """every vertex of every region moved on its own by up to 1 cm; a ring stays closed"""
    rng = np.random.default_rng(seed)
    out = g.copy()

    def ring(r):
        c = np.asarray(r.coords)[:-1]
        return c + rng.uniform(-0.007, 0.007, c.shape)

    def poly(p):
        return Polygon(ring(p.exterior), [ring(i) for i in p.interiors])

    out["geometry"] = [
        poly(p)
        if p.geom_type == "Polygon"
        else shapely.MultiPolygon([poly(q) for q in p.geoms])
        for p in g.geometry
    ]
    out["geometry"] = [valid_polygons(p) for p in out.geometry]
    return out


def schematic(seed):
    """two junctions a few tolerances apart, as in the report of PR 463; no gaps or overlaps"""
    rng = np.random.default_rng(seed)
    snap = 1e-6
    X, J, Y, U = (0, 0), (7, 0), (10, 0), (5.8, 4)
    K = (7 - rng.uniform(1, 8) * snap, rng.uniform(0.1, 1.5) * snap)
    rings = [[X, J, K, U, (0, 4)], [(0, -3), (10, -3), Y, J, X], [J, Y, (10, 4), U, K]]
    a = rng.uniform(0, 2 * np.pi)
    R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    return [Polygon(np.array(r) @ R.T) for r in rings]


def jittered(seed):
    """Voronoi cells of a jittered square grid: at each inner corner two junctions a few tolerances apart"""
    rng = np.random.default_rng(seed)
    n = 6
    snap = 1e-7 * n
    p = np.array([(i + 0.5, j + 0.5) for i in range(n) for j in range(n)], float)
    p += rng.normal(0, 3 * snap, p.shape)
    cells = shapely.get_parts(
        shapely.voronoi_polygons(shapely.multipoints(p), extend_to=box(0, 0, n, n))
    )
    return [shapely.intersection(c, box(0, 0, n, n)) for c in cells]


def shifted_map(polys, seed, amount):
    rng = np.random.default_rng(seed)
    return [
        Polygon(
            np.asarray(p.exterior.coords)[:-1]
            + rng.uniform(-amount, amount, (len(p.exterior.coords) - 1, 2))
        )
        for p in polys
    ]


def tolerance(map_):
    used = map_.points[map_.ring_vertices]
    return 1e-7 * float(np.ptp(used, axis=0).max())


def segments(pos, rings):
    a = np.concatenate([ids for *_, ids in rings])
    b = np.concatenate([np.roll(ids, -1) for *_, ids in rings])
    reg = np.concatenate([np.full(len(ids), r) for r, _, ids in rings])
    return a, b, reg


def metrics(map_, pos, rings):
    """topology of joined rings, measured on the output alone"""
    s = tolerance(map_)
    a, b, reg = segments(pos, rings)
    ends = np.column_stack([np.minimum(a, b), np.maximum(a, b)])
    _, e, count = np.unique(ends, axis=0, return_inverse=True, return_counts=True)
    e = e.ravel()
    n = count[e]
    over2 = int((count > 2).sum())
    forward = np.bincount(e, (a < b).astype(float))
    same = int(((count == 2) & (forward != 1)).sum())
    length = np.linalg.norm(pos[b] - pos[a], axis=1)
    lines = shapely.linestrings(np.stack([pos[a], pos[b]], axis=1))
    tree = shapely.STRtree(lines)
    open_ = np.flatnonzero((n == 1) & (length > 10 * s))
    mid = shapely.points(0.5 * (pos[a] + pos[b])[open_])
    i, j = tree.query(mid, predicate="dwithin", distance=2 * s)
    bad = np.unique(open_[i][reg[j] != reg[open_][i]])
    # borders that the input stores identically on both sides
    f, g, left, right = map_.borders()
    shared = (left >= 0) & (right >= 0)
    p, q = map_.points[f[shared]], map_.points[g[shared]]
    long = np.linalg.norm(q - p, axis=1) > 10 * s
    mids = shapely.points(0.5 * (p + q)[long])
    found = np.zeros(long.sum(), bool)
    two = np.flatnonzero(n == 2)
    i, j = shapely.STRtree(lines[two]).query(mids, predicate="dwithin", distance=2 * s)
    found[i] = True
    simple = sum(not shapely.LinearRing(pos[ids]).is_simple for *_, ids in rings)
    return dict(
        over2=over2,
        same_dir=same,
        unmatched=len(bad),
        unmatched_len=float(length[bad].sum()),
        lost_shared=int((~found).sum()),
        nonsimple=simple,
    )


def resegmented(geoms, seed, amount):
    """every region gets its own extra vertices on its edges (T-junctions), then each vertex moves by up to amount"""
    rng = np.random.default_rng(seed)
    out = []
    for g in geoms:
        L = np.sqrt(g.area) * rng.uniform(0.15, 0.6)

        def ring(r):
            c = np.asarray(shapely.segmentize(r, L).coords)[:-1]
            return c + rng.uniform(-amount, amount, c.shape)

        parts = [
            Polygon(ring(p.exterior), [ring(i) for i in p.interiors])
            for p in shapely.get_parts(g)
        ]
        out.append(parts[0] if len(parts) == 1 else shapely.MultiPolygon(parts))
    return out


def needles(crs="EPSG:5070"):
    """the US states before PR 459, which have two needles; the file is given as the second argument"""
    g = gpd.read_parquet(sys.argv[2])
    g = g[~g["name"].isin(["Alaska", "Hawaii"])].reset_index(drop=True)
    return g if crs is None else g.to_crs(crs)


warnings.filterwarnings("ignore")
out = {}


def run(name, geoms, repeat=1):
    m = read_polygons(geoms)
    t = min(_time(m) for _ in range(repeat))
    pos, rings = join_borders(m)
    out[name] = metrics(m, pos, rings) | {"ms": round(1000 * t, 1)}


def _time(m):
    t = time.perf_counter()
    join_borders(m)
    return time.perf_counter() - t


run("world", world().geometry, 3)
run("us_lonlat", us().geometry, 3)
run("us_5070", us("EPSG:5070").geometry, 3)
run("census", census().geometry, 3)
run("needles_5070", needles().geometry, 3)
run("us_region_shift", per_region(us("EPSG:5070")).geometry)
run("us_vertex_shift", per_vertex(us("EPSG:5070")).geometry)
run("census_vertex_shift", per_vertex(census()).geometry)
run("county", load_us_census(level="county").geometry, 3)
S = 100.0
run("crossing", [Polygon([(0, 0), (S, 0), (1.2 * S, S), (0, S)]), box(S, 0, 2 * S, S)])


def many(name, maps):
    total = {}
    hit = {}
    for geoms in maps:
        m = read_polygons(geoms)
        pos, rings = join_borders(m)
        for k, v in metrics(m, pos, rings).items():
            total[k] = total.get(k, 0) + v
            hit[k] = hit.get(k, 0) + bool(v)
    out[name] = total | {"maps_with": {k: v for k, v in hit.items() if v}}


many("schematic500", [schematic(i) for i in range(500)])
many("jittered200", [jittered(i) for i in range(200)])
many(
    "jittered200_inexact", [shifted_map(jittered(i), i, 0.3 * 6e-7) for i in range(200)]
)
many("jittered100_tjunctions", [resegmented(jittered(i), i, 1e-7) for i in range(100)])
run("us_tjunctions", resegmented(us("EPSG:5070").geometry, 0, 0.007))
run("census_tjunctions", resegmented(census().geometry, 0, 0.007))
json.dump(out, open(sys.argv[1], "w"), indent=1)
for k, v in out.items():
    print(k, v)
