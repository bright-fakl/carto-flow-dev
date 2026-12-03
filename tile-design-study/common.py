"""Shared code of the tile design study: maps, existing layouts, reference morph, measures.

Prototype only; carto-flow is not modified. Run from the tiles worktree with
PYTHONPATH=/home/fakl/carto-flow-dev/tile-rules-prototype.
"""
from __future__ import annotations

import pickle
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import shapely
from shapely import affinity

HERE = Path(__file__).parent
sys.path.insert(0, "/home/fakl/carto-flow-dev/tile-rules-prototype")
warnings.filterwarnings("ignore")
import rules2 as R  # noqa: E402
from scipy.sparse import csr_array  # noqa: E402
from scipy.sparse.csgraph import shortest_path  # noqa: E402

from carto_flow.symbol_cartogram import GridBasedLayout, TileLayout, create_symbol_cartogram  # noqa: E402

DEV = ["states", "europe", "africa", "s-america", "asia", "n-america", "ny", "ca"]
HOLDOUT = ["tx", "fl", "pa"]
DISTRICT_STATES = {"ny": "New York", "ca": "California", "tx": "Texas", "fl": "Florida", "pa": "Pennsylvania"}


def load(case):
    if case in DISTRICT_STATES:
        from carto_flow.data import load_us_census

        d = load_us_census(level="congressional_district", population=True, contiguous_only=True, simplify=1000)
        d = d[d["State Name"] == DISTRICT_STATES[case]].to_crs("ESRI:102003").reset_index(drop=True)
        return dict(gdf=d, unit_of_geom=np.arange(len(d)), labels=[str(i) for i in range(len(d))], plain=True)
    return R.load(case)


# ------------------------------------------------------------------ existing layouts
def run_existing(data):
    """tiles default, round-2 search (no descent + rules2 repair) and grid. Returns name -> (Map, tr, T, seconds)."""
    from carto_flow.symbol_cartogram.layouts.tiles import _descent as D
    import carto_flow.symbol_cartogram.layouts.tiles as T_

    original = D.contact_descent

    def use(f):
        D.contact_descent = f
        if hasattr(T_, "contact_descent"):
            T_.contact_descent = f

    out = {}
    for name, lay, f in (
        ("tiles", TileLayout(), original),
        ("nodescent", TileLayout(), lambda tile_of, *a, **k: tile_of.copy()),
        ("grid", GridBasedLayout(tiling="hexagon"), original),
    ):
        use(f)
        t0 = time.perf_counter()
        lr = create_symbol_cartogram(data["gdf"], layout=lay, show_progress=False).layout_result
        dt = time.perf_counter() - t0
        mp = R.Map(data, lr.tiling_result)
        out[name] = (mp, lr.tiling_result, R.tiles_of(lr, mp.n), dt)
    use(original)
    mp, tr, T, dt = out.pop("nodescent")
    t0 = time.perf_counter()
    T2 = mp.repair(T)
    out["round2"] = (mp, tr, T2, dt + time.perf_counter() - t0)
    return {k: out[k] for k in ("tiles", "round2", "grid")}


# ------------------------------------------------------------------ reference: equal area per region
def morphed(case, data):
    """Flow cartogram of the input with equal area per region (cached)."""
    f = HERE / "cache" / f"{case}_morph.pkl"
    if f.exists():
        return [shapely.from_wkb(b) for b in pickle.loads(f.read_bytes())]
    import geopandas as gpd

    from carto_flow.flow_cartogram import create_flow_cartogram
    from carto_flow.flow_cartogram.options import MorphOptions

    geoms = R.C.unit_geometries(data)
    gdf = gpd.GeoDataFrame({"one": np.ones(len(geoms))}, geometry=geoms, crs=data["gdf"].crs)
    best = create_flow_cartogram(gdf, "one", options=MorphOptions(n_iter=200, show_progress=False), validate=False).best
    out = list(shapely.make_valid(np.asarray(best.geometry, dtype=object)))
    f.parent.mkdir(exist_ok=True)
    f.write_bytes(pickle.dumps([shapely.to_wkb(g) for g in out]))
    return out


class Reference:
    """Everything the measures need from the input: morphed shapes, salience, near-graph distances."""

    def __init__(self, data, mgeoms):
        self.geoms = R.C.unit_geometries(data)
        self.mgeoms = mgeoms
        n = self.n = len(self.geoms)
        self.q = np.array([g.centroid.coords[0] for g in mgeoms])
        perim = np.array([g.length for g in self.geoms])
        pairs = R.C.find_bordering_pairs(self.geoms)
        self.pairs = np.array([(a, b) for a, b, _ in pairs]).reshape(-1, 2)
        # salience: shared border relative to the shorter of the two outlines
        shared = np.array([w for _, _, w in pairs])
        self.sal = shared / np.minimum(perim[self.pairs[:, 0]], perim[self.pairs[:, 1]])
        self.W = np.zeros((n, n), bool)
        self.W[self.pairs[:, 0], self.pairs[:, 1]] = self.W[self.pairs[:, 1], self.pairs[:, 0]] = True
        # near graph: true neighbors, plus regions within half a tile of each other in the morphed map
        step = np.sqrt(sum(g.area for g in mgeoms) / n)
        self.step_in = step
        near = self.W.copy()
        tree = shapely.STRtree(mgeoms)
        i, j = tree.query(mgeoms, predicate="dwithin", distance=0.5 * step)
        near[i, j] = True
        np.fill_diagonal(near, False)
        self.hop = shortest_path(csr_array(near), unweighted=True, directed=False)
        _, self.part = R.land_parts(self.geoms)
        # k nearest regions in the reference, for local order
        d = np.linalg.norm(self.q[:, None] - self.q[None], axis=2)
        np.fill_diagonal(d, np.inf)
        self.knn = np.argsort(d, axis=1)[:, :6]
        # gap from each landmass to the nearest other landmass, in tile steps of the morph
        parts = np.unique(self.part)
        self.landgap = np.zeros(len(parts))
        for j in parts:
            A_ = shapely.union_all([mgeoms[i] for i in np.flatnonzero(self.part == j)])
            B_ = shapely.union_all([mgeoms[i] for i in np.flatnonzero(self.part != j)]) if len(parts) > 1 else None
            self.landgap[j] = A_.distance(B_) / step if B_ is not None else 0.0
        # raw outline scaled to the morph's total area about the morph's center, for the raw-shape measure
        self.raw_scale = np.sqrt(sum(g.area for g in mgeoms) / sum(g.area for g in self.geoms))
        self.raw_c = self.q.mean(0)


_EDGE = {}


def mp_edge(mp, tr, T, ref):
    """Edge-and-side error of rules3 (coastal regions on the outside, facing their true side)."""
    import rules3 as H

    key = (id(tr), ref.n)
    if key not in _EDGE:
        m3 = H.Map3.__new__(H.Map3)
        m3.__dict__.update(mp.__dict__)
        full = max(map(len, m3.nb))
        m3.edge = np.array([len(x) < full for x in m3.nb])
        m3.S = csr_array(m3.A.astype(np.int8))
        union = shapely.union_all(shapely.make_valid(np.asarray(m3.geoms, dtype=object)))
        m3._outward(union)
        _EDGE[key] = m3
    return _EDGE[key].edge_score(T)


def coverage(polys, geoms, s=1.0, t=(0.0, 0.0)):
    """Share of each lattice polygon covered by the union of geoms after x -> s*x + t."""
    u = shapely.union_all([affinity.affine_transform(g, [s, 0, 0, s, t[0], t[1]]) for g in geoms])
    polys = np.asarray(polys, dtype=object)
    return shapely.area(shapely.intersection(polys, u)) / shapely.area(polys)


def measures(mp, tr, T, ref):
    """Measures of one layout. T: tile of each region on the lattice of tr; mp: rules2.Map on that lattice."""
    cen, step = mp.cen, mp.step
    n = ref.n
    c = cen[T]
    # similarity fit (translation, uniform scale) of the reference centroids to the tiles
    qm, cm = ref.q.mean(0), c.mean(0)
    s = ((ref.q - qm) * (c - cm)).sum() / ((ref.q - qm) ** 2).sum()
    t = cm - s * qm
    fit = s * ref.q + t
    resid = np.sqrt((((fit - c) / step) ** 2).sum(1).mean())
    cov = coverage(tr.polygons, ref.mgeoms, s, t)
    occ = np.zeros(len(cen))
    occ[T] = 1.0
    # silhouette mismatch at tile scale and after two rounds of neighborhood averaging
    A = mp.A.astype(float)
    full = A.sum(1).max()

    def smooth(v):
        return (v + A @ v) / (1 + full)

    fine = np.abs(occ - cov).sum() / (2 * n)
    so, sc = smooth(smooth(occ)), smooth(smooth(cov))
    coarse = np.abs(so - sc).sum() / (2 * n)
    # empty space: enclosed or notched empty tiles, split by whether the reference has land there
    used = occ > 0
    edge = A.sum(1) < full
    reach = ~used & edge
    while True:
        new = ~used & ~reach & (A @ reach > 0)
        if not new.any():
            break
        reach |= new
    k_notch = full // 2 + 1
    gapcell = ~used & (~reach | ((A @ used) >= k_notch))
    wrong_holes = int((gapcell & (cov >= 0.5)).sum())
    water_gaps = int((gapcell & (cov < 0.5)).sum())
    land_in_water = int((used & (cov < 0.2)).sum())
    # local order: k nearest reference regions, angle between reference and layout direction
    d_ref = ref.q[ref.knn] - ref.q[:, None]
    d_lay = c[ref.knn] - c[:, None]
    cosang = (d_ref * d_lay).sum(2) / np.maximum(np.linalg.norm(d_ref, axis=2) * np.linalg.norm(d_lay, axis=2), 1e-12)
    ang = np.degrees(np.arccos(np.clip(cosang, -1, 1)))
    # adjacency
    touch = mp.A[np.ix_(T, T)]
    tp = touch[ref.pairs[:, 0], ref.pairs[:, 1]]
    sal_recall = float((ref.sal * tp).sum() / ref.sal.sum())
    missed_salient = int(((ref.sal >= 0.1) & ~tp).sum())
    iu = np.triu(touch & ~ref.W, 1)
    hops = ref.hop[iu]
    far_contacts = int((hops >= 3).sum())
    near_contacts = int((hops < 3).sum())
    v = mp.violations(T)[0]
    # isolated: regions with true neighbors that touch none of them
    isolated = int((ref.W.any(1) & ~(touch & ref.W).any(1)).sum())
    # sea gaps: for each landmass except the largest, layout gap to the nearest other landmass (empty tiles
    # between, from lattice hops) minus the gap allowed by the reference (at least one tile, more if the
    # reference gap is wider); summed positive excess, in tiles
    excess = 0.0
    parts = np.unique(ref.part)
    if len(parts) > 1:
        H = mp.H
        sizes = np.bincount(ref.part)
        for j in parts:
            if sizes[j] == sizes.max() and j == np.argmax(sizes):
                continue
            a = np.flatnonzero(ref.part == j); b = np.flatnonzero(ref.part != j)
            lay_gap = H[np.ix_(T[a], T[b])].min() - 1
            ref_gap = min(ref.landgap[j], 8.0)
            excess += max(0.0, lay_gap - max(1.0, np.ceil(ref_gap - 0.25)))
    # raw silhouette (input outline, not morphed), coarse scale, same fit
    covr = coverage(tr.polygons, ref.geoms, s * ref.raw_scale, t + s * (1 - ref.raw_scale) * ref.raw_c)
    sr = smooth(smooth(covr * (n / max(covr.sum(), 1e-9))))
    coarse_raw = np.abs(so - sr).sum() / (2 * n)
    coast = mp_edge(mp, tr, T, ref)
    return dict(shape_raw=coarse_raw, coast=coast, isolated=isolated, sea_gap_excess=excess,
        shape_fine=fine, shape_coarse=coarse, wrong_holes=wrong_holes, water_gaps=water_gaps, land_in_water=land_in_water,
        resid=resid, order_bad=float((ang > 90).mean()), order_deg=float(ang.mean()),
        sal_recall=sal_recall, missed_salient=missed_salient, far_contacts=far_contacts, near_contacts=near_contacts,
        bridge=v[0], pieces=v[1], apart=v[2], opposite=v[3],
    )


COLS = ["shape_raw", "coast", "isolated", "sea_gap_excess", "shape_coarse", "shape_fine", "wrong_holes", "water_gaps", "land_in_water", "resid", "order_bad", "order_deg",
        "sal_recall", "missed_salient", "far_contacts", "near_contacts", "bridge", "pieces", "apart", "opposite"]


def short(m):
    return (f"shape {m['shape_coarse']:.2f}/{m['shape_fine']:.2f} holes {m['wrong_holes']}w/{m['water_gaps']}g "
            f"order {m['order_deg']:.0f}d resid {m['resid']:.2f} sal {m['sal_recall']:.2f} miss {m['missed_salient']} "
            f"far {m['far_contacts']} coast {m['coast']:.2f} raw {m['shape_raw']:.2f} iso {m['isolated']} sea {m['sea_gap_excess']:.0f} rules {m['bridge']}/{m['pieces']}/{m['apart']}/{m['opposite']}")
