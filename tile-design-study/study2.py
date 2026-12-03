"""Round 2 of the design study: targets from the original map, coast requirement, combinations.

Variants (all: shape-aware assignment, then 1-hop MILP with a deterministic node limit):
  raw        targets and land coverage from the original map
  raw+coast  raw, plus: a region with coast share >= COAST_MIN keeps the neighbor tile on its coast side
             empty, slack weight KAPPA * coast share
  smooth     targets and coverage from the original map moved by a smoothed equal-area displacement
             (Gaussian kernel, SIGMA tile steps), plus the coast requirement
  partial    targets and coverage from a flow cartogram with area ratio exponent 0.5, plus the coast requirement
Coast share, coast direction, borders, tips: always from the original map.

    uv run python study2.py [maps...]
"""
from __future__ import annotations

import pickle
import sys
import time

import numpy as np
import shapely
from scipy.optimize import Bounds, LinearConstraint, linear_sum_assignment, milp
from scipy.sparse import coo_array

import common as K

LAM, BETA, BRIDGE, GAMMA, GAMMA_LAND = 1.5, 1.0, 10.0, 2.0, 4.0
COAST_MIN, KAPPA = 0.2, 4.0
SIGMA = 2.0
NODE_LIMIT = 1
TIME_SAFETY = 120.0


# ------------------------------------------------------------------ input information (original map)
class Input:
    def __init__(self, data, mp):
        self.geoms = R_geoms = K.R.C.unit_geometries(data)
        n = self.n = len(R_geoms)
        self.p = np.array([g.centroid.coords[0] for g in R_geoms])
        pairs = K.R.C.find_bordering_pairs(R_geoms)
        self.pairs = np.array([(a, b) for a, b, _ in pairs]).reshape(-1, 2)
        perim = np.array([g.length for g in R_geoms])
        shared = np.array([w for _, _, w in pairs])
        self.sal = shared / np.minimum(perim[self.pairs[:, 0]], perim[self.pairs[:, 1]])
        self.W = np.zeros((n, n), bool)
        self.W[self.pairs[:, 0], self.pairs[:, 1]] = self.W[self.pairs[:, 1], self.pairs[:, 0]] = True
        _, self.part = K.R.land_parts(R_geoms)
        step = mp.step
        near = self.W.copy()
        i, j = shapely.STRtree(R_geoms).query(R_geoms, predicate="dwithin", distance=0.5 * step)
        near[i, j] = True
        np.fill_diagonal(near, False)
        self.hop = K.shortest_path(K.csr_array(near), unweighted=True, directed=False)
        # coast: share of the outline not shared with another region, and its mean outward direction
        tree = shapely.STRtree(R_geoms)
        self.share = np.zeros(n); self.cdir = np.zeros((n, 2))
        for r, g in enumerate(R_geoms):
            line = g.boundary
            pts = shapely.line_interpolate_point(line, (np.arange(400) + 0.5) / 400 * line.length)
            hit = tree.query(pts, predicate="dwithin", distance=0.05 * step)
            sh = np.zeros(400, bool); sh[hit[0][hit[1] != r]] = True
            self.share[r] = 1 - sh.mean()
            xy = shapely.get_coordinates(pts) - self.p[r]
            u = xy / np.maximum(np.linalg.norm(xy, axis=1)[:, None], 1e-12)
            v = u[~sh].sum(0) if (~sh).any() else np.zeros(2)
            self.cdir[r] = v / max(np.linalg.norm(v), 1e-12)
        # tips: all neighbors within less than 160 degrees, i.e. the widest gap between neighbor directions >= 200
        self.tip = np.zeros(n, bool); self.tipdir = np.zeros((n, 2))
        for r in range(n):
            nb = np.flatnonzero(self.W[r])
            if len(nb) == 0:
                continue
            gap, bis = max_gap(self.p[nb] - self.p[r])
            if gap >= np.radians(200):
                self.tip[r] = True; self.tipdir[r] = bis
        d = np.linalg.norm(self.p[:, None] - self.p[None], axis=2)
        np.fill_diagonal(d, np.inf)
        self.knn = np.argsort(d, axis=1)[:, :6]


def max_gap(vecs):
    """Widest angular gap between directions and its bisector (unit vector)."""
    a = np.sort(np.arctan2(vecs[:, 1], vecs[:, 0]))
    if len(a) == 1:
        return 2 * np.pi, -vecs[0] / max(np.linalg.norm(vecs[0]), 1e-12)
    gaps = np.diff(np.concatenate([a, [a[0] + 2 * np.pi]]))
    k = int(np.argmax(gaps))
    mid = a[k] + gaps[k] / 2
    return gaps[k], np.array([np.cos(mid), np.sin(mid)])


# ------------------------------------------------------------------ targets
def smooth_field(p, D, sigma):
    def f(xy):
        d2 = ((xy[:, None, :] - p[None]) ** 2).sum(2)
        w = np.exp(-d2 / (2 * sigma**2))
        w /= np.maximum(w.sum(1, keepdims=True), 1e-300)
        return xy + w @ D
    return f


def targets(variant, case, data, inp, mp):
    if variant in ("raw", "raw+coast"):
        return inp.p, inp.geoms
    if variant == "smooth":
        mg = K.morphed(case, data)
        q = np.array([g.centroid.coords[0] for g in mg])
        f = smooth_field(inp.p, q - inp.p, SIGMA * mp.step)
        return f(inp.p), [shapely.transform(g, f) for g in inp.geoms]
    if variant == "partial":
        mg = partial_morph(case, data, 0.5)
        return np.array([g.centroid.coords[0] for g in mg]), mg
    raise ValueError(variant)


def partial_morph(case, data, expo):
    f = K.HERE / "cache" / f"{case}_morph{expo}.pkl"
    if f.exists():
        return [shapely.from_wkb(b) for b in pickle.loads(f.read_bytes())]
    import geopandas as gpd
    from carto_flow.flow_cartogram import create_flow_cartogram
    from carto_flow.flow_cartogram.options import MorphOptions
    geoms = K.R.C.unit_geometries(data)
    area = np.array([g.area for g in geoms])
    gdf = gpd.GeoDataFrame({"v": area**expo}, geometry=geoms, crs=data["gdf"].crs)
    best = create_flow_cartogram(gdf, "v", options=MorphOptions(n_iter=200, show_progress=False), validate=False).best
    out = list(shapely.make_valid(np.asarray(best.geometry, dtype=object)))
    f.write_bytes(pickle.dumps([shapely.to_wkb(g) for g in out]))
    return out


# ------------------------------------------------------------------ assignment and MILP
def costs(mp, tr, inp, q, cgeoms):
    covp = np.array([K.coverage(tr.polygons, [cgeoms[i] for i in np.flatnonzero(inp.part == j)]) for j in np.unique(inp.part)])
    covp = np.minimum(covp, 1.0)
    own = covp[inp.part]
    other = covp.sum(0)[None] - own
    d2 = ((q[:, None] - mp.cen[None]) ** 2).sum(2) / mp.step**2
    return d2 + LAM * (1 - 2 * own + 2 * other)


def solve(mp, tr, inp, q, cgeoms, coast, hops=1, cut_rounds=0):
    """Solve; with cut_rounds > 0, add a connectivity cut for every extra landmass piece and solve again."""
    t0 = time.perf_counter()
    cuts, widen = [], set()
    for _ in range(cut_rounds + 1):
        T, info = _solve(mp, tr, inp, q, cgeoms, coast, hops, cuts, widen)
        new = []
        for j in range(len(mp.members)):
            pcs = mp.pieces(T, j)
            for pc in pcs[1:]:
                inside = np.zeros(inp.n, bool); inside[pc] = True
                same = inp.part == j
                cross = [k for k, (a, b) in enumerate(inp.pairs) if inside[a] != inside[b] and same[a] and same[b]]
                if cross:
                    new.append(cross)
                    widen |= {int(x) for k in cross for x in inp.pairs[k]}
        if not new:
            break
        cuts += new
    info["cuts"] = len(cuts)
    return T, time.perf_counter() - t0, info


CUT_WEIGHT = 20.0


def _solve(mp, tr, inp, q, cgeoms, coast, hops, cuts, widen=()):
    cost = costs(mp, tr, inp, q, cgeoms)
    r_, c_ = linear_sum_assignment(cost)
    T0 = np.empty(inp.n, int); T0[r_] = c_
    n = inp.n
    cand = [np.flatnonzero(mp.H[T0[r]] <= hops) for r in range(n)]
    for r in widen:  # regions at a stray piece: also tiles next to their neighbors' tiles, and 2 hops
        near_nb = (mp.H[T0[inp.W[r]]] <= 1).any(0) if inp.W[r].any() else np.zeros(len(mp.cen), bool)
        cand[r] = np.flatnonzero(near_nb | (mp.H[T0[r]] <= hops + 1))
    var = {(r, int(c)): None for r in range(n) for c in cand[r]}
    for k, key in enumerate(var):
        var[key] = k
    nx = len(var)
    obj = [cost[r, c] for (r, c) in var]
    rows, cols, vals, lo, hi = [], [], [], [], []
    nrow = 0

    def add(entries, l, h):
        nonlocal nrow
        for j, v in entries:
            rows.append(nrow); cols.append(j); vals.append(v)
        lo.append(l); hi.append(h); nrow += 1

    for r in range(n):
        add([(var[(r, int(c))], 1.0) for c in cand[r]], 1, 1)
    by_tile = {}
    for (r, c), j in var.items():
        by_tile.setdefault(c, []).append((r, j))
    for c, rj in by_tile.items():
        if len(rj) > 1:
            add([(j, 1.0) for _, j in rj], 0, 1)
    extra = []
    candset = [set(x.tolist()) for x in cand]
    bridges = {tuple(sorted(map(int, p))) for p in mp.bridges}
    pair_slack = []
    for (a, b), s in zip(inp.pairs, inp.sal):
        w = BRIDGE if (min(a, b), max(a, b)) in bridges else BETA * (1 + 3 * min(s / 0.25, 1))
        true = inp.p[b] - inp.p[a]
        sj = nx + len(extra); extra.append(w); pair_slack.append(sj)
        for c in cand[a]:
            ok = [int(u) for u in mp.nb[c] if int(u) in candset[b] and np.dot(mp.cen[u] - mp.cen[c], true) > 0]
            add([(var[(a, int(c))], 1.0), *[(var[(b, u)], -1.0) for u in ok], (sj, -1.0)], -np.inf, 0)
    iu, ju = np.triu_indices(n, 1)
    for a, b in zip(iu, ju):
        if inp.W[a, b]:
            continue
        land = inp.part[a] != inp.part[b]
        if not land and inp.hop[a, b] < 3:
            continue
        rowsets = [(int(c), [int(u) for u in mp.nb[c] if int(u) in candset[b]]) for c in cand[a]]
        rowsets = [x for x in rowsets if x[1]]
        if not rowsets:
            continue
        sj = nx + len(extra); extra.append(GAMMA_LAND if land else GAMMA)
        for c, ok in rowsets:
            add([(var[(a, c)], 1.0), *[(var[(b, u)], 1.0) for u in ok], (sj, -1.0)], -np.inf, 1)
    if coast:
        for r in np.flatnonzero(inp.share >= COAST_MIN):
            sj = nx + len(extra); extra.append(KAPPA * inp.share[r])
            for c in cand[r]:
                nbc = np.asarray(mp.nb[c])
                dirs = mp.cen[nbc] - mp.cen[c]
                cosv = dirs @ inp.cdir[r] / np.linalg.norm(dirs, axis=1)
                k = int(np.argmax(cosv))
                if cosv[k] < np.cos(np.radians(35)):
                    continue  # lattice edge: no neighbor in that direction
                u = int(nbc[k])
                occ = [(j, 1.0) for rr, j in by_tile.get(u, []) if rr != r]
                if occ:
                    add([(var[(r, int(c))], 1.0), *occ, (sj, -1.0)], -np.inf, 1)
    for cross in cuts:  # at least one border between a stray piece and the rest touches
        sj = nx + len(extra); extra.append(CUT_WEIGHT)
        add([*[(pair_slack[k], 1.0) for k in cross], (sj, -float(len(cross)))], -np.inf, len(cross) - 1)
    nv = nx + len(extra)
    A = coo_array((vals, (rows, cols)), shape=(nrow, nv)).tocsr()
    res = milp(np.concatenate([obj, extra]), constraints=LinearConstraint(A, lo, hi),
               integrality=np.concatenate([np.ones(nx), np.zeros(len(extra))]), bounds=Bounds(0, 1),
               options=dict(node_limit=NODE_LIMIT, time_limit=TIME_SAFETY, mip_rel_gap=1e-3))
    if res.x is None:
        return T0, dict(status=res.status)
    x = res.x[:nx] > 0.5
    T = np.empty(n, int)
    for (r, c), j in var.items():
        if x[j]:
            T[r] = c
    return T, dict(status=res.status, vars=nv, rows=nrow, obj=res.fun, bound=getattr(res, "mip_dual_bound", None))


# ------------------------------------------------------------------ measures from the original map
def measures2(mp, T, inp):
    A = mp.A.astype(float)
    full = A.sum(1).max()
    used = np.zeros(len(mp.cen), bool); used[T] = True
    edge = A.sum(1) < full
    reach = ~used & edge
    while True:
        new = ~used & ~reach & (A @ reach > 0)
        if not new.any():
            break
        reach |= new
    enclosed = int((~used & ~reach).sum())
    c = mp.cen[T]
    coastal = np.flatnonzero(inp.share >= 0.25)
    boxed = side_lost = 0
    for r in coastal:
        out = [u for u in mp.nb[T[r]] if reach[u]] + ([None] if len(mp.nb[T[r]]) < full else [])
        if not out:
            boxed += 1; side_lost += 1; continue
        dirs = np.array([mp.cen[u] - c[r] for u in out if u is not None]).reshape(-1, 2)
        ok = len(dirs) and (dirs @ inp.cdir[r] / np.linalg.norm(dirs, axis=1)).max() >= 0.5
        side_lost += int(not ok)
    tips = np.flatnonzero(inp.tip)
    tip_lost = 0
    for r in tips:
        nb = np.flatnonzero(inp.W[r])
        gap, bis = max_gap(c[nb] - c[r] + 1e-9)
        tip_lost += int(not (gap >= np.radians(180) - 1e-6 and bis @ inp.tipdir[r] >= 0.5))
    d_ref = inp.p[inp.knn] - inp.p[:, None]; d_lay = c[inp.knn] - c[:, None]
    cosang = (d_ref * d_lay).sum(2) / np.maximum(np.linalg.norm(d_ref, axis=2) * np.linalg.norm(d_lay, axis=2), 1e-12)
    touch = mp.A[np.ix_(T, T)]
    tp = touch[inp.pairs[:, 0], inp.pairs[:, 1]]
    far = int((inp.hop[np.triu(touch & ~inp.W, 1)] >= 3).sum())
    v = mp.violations(T)[0]
    return dict(enclosed=enclosed, boxed=boxed, side_lost=side_lost, n_coastal=len(coastal), tip_lost=tip_lost,
                n_tips=len(tips), order=float(np.degrees(np.arccos(np.clip(cosang, -1, 1))).mean()),
                sal=float((inp.sal * tp).sum() / inp.sal.sum()), far=far, rules=f"{v[0]}/{v[1]}/{v[2]}/{v[3]}")


def fmt(m):
    return (f"enclosed {m['enclosed']} boxed {m['boxed']}/{m['n_coastal']} side-lost {m['side_lost']} tips-lost {m['tip_lost']}/{m['n_tips']} "
            f"order {m['order']:.0f} sal {m['sal']:.2f} far {m['far']} rules {m['rules']}")


# named checks, for judging only (not used by any layout)
def named(case, labels, mp, T, inp):
    L = {l: i for i, l in enumerate(labels)}
    A = mp.A[np.ix_(T, T)]
    out = []
    m = mp

    def touches(a, b):
        return bool(A[L[a], L[b]])

    def exposed(a):
        full = max(map(len, m.nb))
        used = np.zeros(len(m.cen), bool); used[T] = True
        return any(not used[u] for u in m.nb[T[L[a]]]) or len(m.nb[T[L[a]]]) < full

    def east(a):
        used = np.zeros(len(m.cen), bool); used[T] = True
        return any((not used[u]) and (m.cen[u] - m.cen[T[L[a]]])[0] > 0 for u in m.nb[T[L[a]]])

    def tip(a):
        r = L[a]; nb = np.flatnonzero(inp.W[r]); c = m.cen[T]
        gap, bis = max_gap(c[nb] - c[r] + 1e-9)
        return bool(gap >= np.radians(180) - 1e-6 and bis @ inp.tipdir[r] >= 0.5)

    if case == "s-america":
        out.append(f"BRA water east {east('BRA')}")
    if case == "asia":
        out += [f"CHI exposed {exposed('CHI')}", f"INI tip {tip('INI')}",
                f"LAO/VIE-SOU touch {touches('LAO', 'SOU') or touches('VIE', 'SOU')}"]
    if case == "states":
        out += [f"FL tip {tip('FL')}"]
    if case == "europe":
        out += [f"ITA tip {tip('ITA')}", f"ESP-FRA {touches('ESP', 'FRA')}",
                f"LUX-BEL {touches('LUX', 'BEL')} LUX-FRA {touches('LUX', 'FRA')}"]
    return "  ".join(out)


VARIANTS = ["raw", "raw+coast", "smooth", "partial"]
FINAL = ["raw+coast+cuts", "smooth+cuts"]

if __name__ == "__main__":
    cases = sys.argv[1:] or K.DEV + K.HOLDOUT
    for case in cases:
        data = K.load(case)
        ex = K.run_existing(data)
        mp, tr, _, _ = ex["tiles"]
        inp = Input(data, mp)
        cached = pickle.loads((K.HERE / "cache" / f"{case}_res.pkl").read_bytes())
        out = {"round2": (ex["round2"][0], ex["round2"][1], ex["round2"][2], ex["round2"][3]),
               "local1": (mp, tr, cached["local1"], np.nan)}
        for v in VARIANTS:
            q, cg = targets(v, case, data, inp, mp)
            T, dt, info = solve(mp, tr, inp, q, cg, coast=(v != "raw"))
            out[v] = (mp, tr, T, dt)
        rows = {}
        for k, (m_, t_, T_, dt) in out.items():
            inp_k = inp if m_ is mp else Input(data, m_)
            mm = measures2(m_, T_, inp_k)
            rows[k] = mm
            print(f"{case:9s} {k:9s} {dt:5.1f}s {fmt(mm)}  {named(case, data['labels'], m_, T_, inp_k)}", flush=True)
        (K.HERE / "cache" / f"{case}_s2.pkl").write_bytes(pickle.dumps(
            {k: (v[2], v[3], rows[k]) for k, v in out.items()}))
