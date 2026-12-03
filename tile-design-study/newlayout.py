"""New layouts of the design study, one tile per region, on a given lattice.

lap   one linear assignment over all lattice tiles. Cost of region r on tile c:
      |q_r - c|^2 / step^2 + LAM * (1 - 2 cov_own(c) + 2 cov_other(c))
      q_r: centroid of r in the equal-area morph; cov_own / cov_other: share of tile c covered by the
      morphed landmass of r / by other landmasses. The tile set and the assignment are chosen together:
      a tile on reference land lowers the cost, a tile on reference water raises it.
milp  the same linear cost plus contact terms, solved exactly (HiGHS via scipy.optimize.milp):
      - every bordering pair (a, b) should touch, with b on a side within 90 degrees of its true direction;
        missing costs BETA * (1 + 3 * min(salience / 0.25, 1)), essential borders (bridges) BRIDGE;
      - pairs that are far apart in the reference (>= 3 hops in the near graph) should not touch: GAMMA;
      - regions of different landmasses should not touch: GAMMA_LAND.
      Candidate tiles: within RADIUS tile steps of q_r, plus the lap tile.
"""
from __future__ import annotations

import time

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linear_sum_assignment, milp
from scipy.sparse import coo_array

from common import coverage

LAM = 1.5
BETA = 1.0
BRIDGE = 10.0
GAMMA = 2.0
GAMMA_LAND = 4.0
RADIUS = 3.0
POSITION = "centroid"  # or "region"
JOIN = False


def tile_costs(mp, tr, ref):
    parts = np.unique(ref.part)
    covp = np.array([coverage(tr.polygons, [ref.mgeoms[i] for i in np.flatnonzero(ref.part == j)]) for j in parts])
    total = covp.sum(0)
    own = covp[ref.part]  # (n, m)
    other = total[None] - own
    d2 = ((ref.q[:, None] - mp.cen[None]) ** 2).sum(2) / mp.step**2
    if POSITION == "region":  # distance to the morphed region itself, plus a weak pull to its centroid
        import shapely
        pts = shapely.points(mp.cen)
        dg = np.array([shapely.distance(pts, g) for g in ref.mgeoms]) / mp.step
        d2 = dg**2 + 0.25 * d2
    return d2 + LAM * (1 - 2 * own + 2 * other), total


def lap(mp, tr, ref):
    t0 = time.perf_counter()
    cost, _ = tile_costs(mp, tr, ref)
    r, c = linear_sum_assignment(cost)
    T = np.empty(ref.n, int)
    T[r] = c
    return T, time.perf_counter() - t0, dict(cost=cost)


def milp_layout(mp, tr, ref, time_limit=60.0, start=None, hops=None):
    t0 = time.perf_counter()
    if start is None:
        T0, _, info = lap(mp, tr, ref)
        cost = info["cost"]
    else:
        T0 = start
        cost, _ = tile_costs(mp, tr, ref)
    n, m = ref.n, len(mp.cen)
    d = np.linalg.norm(ref.q[:, None] - mp.cen[None], axis=2) / mp.step
    if hops is None:
        cand = [np.union1d(np.flatnonzero(d[r] <= RADIUS), [T0[r]]) for r in range(n)]
    else:  # local: tiles within `hops` lattice steps of the lap tile (and, with join, of its true neighbors' tiles)
        cand = [np.flatnonzero(mp.H[T0[r]] <= hops) for r in range(n)]
        if JOIN:
            cand = [np.union1d(cand[r], np.flatnonzero((mp.H[T0[ref.W[r]]] <= 1).any(0))) if ref.W[r].any() else cand[r]
                    for r in range(n)]
    var = {}
    for r in range(n):
        for c in cand[r]:
            var[(r, int(c))] = len(var)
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
        by_tile.setdefault(c, []).append(j)
    for c, js in by_tile.items():
        if len(js) > 1:
            add([(j, 1.0) for j in js], 0, 1)
    extra = []  # (weight) per slack variable
    candset = [set(x.tolist()) for x in cand]
    bridges = {tuple(sorted(p)) for p in mp.bridges}
    # contacts of bordering pairs, direction-restricted
    for (a, b), s in zip(ref.pairs, ref.sal):
        w = BRIDGE if (min(a, b), max(a, b)) in bridges else BETA * (1 + 3 * min(s / 0.25, 1))
        true = ref.q[b] - ref.q[a]
        sj = nx + len(extra)
        extra.append(w)
        for c in cand[a]:
            ok = [int(u) for u in mp.nb[c] if int(u) in candset[b] and np.dot(mp.cen[u] - mp.cen[c], true) > 0]
            add([(var[(a, int(c))], 1.0), *[(var[(b, u)], -1.0) for u in ok], (sj, -1.0)], -np.inf, 0)
    # false contacts: far pairs and different landmasses
    iu, ju = np.triu_indices(n, 1)
    for a, b in zip(iu, ju):
        if ref.W[a, b]:
            continue
        land = ref.part[a] != ref.part[b]
        if not land and ref.hop[a, b] < 3:
            continue
        rowsets = []
        for c in cand[a]:
            ok = [int(u) for u in mp.nb[c] if int(u) in candset[b]]
            if ok:
                rowsets.append((int(c), ok))
        if not rowsets:
            continue
        sj = nx + len(extra)
        extra.append(GAMMA_LAND if land else GAMMA)
        for c, ok in rowsets:
            add([(var[(a, c)], 1.0), *[(var[(b, u)], 1.0) for u in ok], (sj, -1.0)], -np.inf, 1)
    nv = nx + len(extra)
    A = coo_array((vals, (rows, cols)), shape=(nrow, nv)).tocsr()
    c_obj = np.concatenate([obj, extra])
    integrality = np.concatenate([np.ones(nx), np.zeros(len(extra))])
    x0 = None
    res = milp(c_obj, constraints=LinearConstraint(A, lo, hi), integrality=integrality,
               bounds=Bounds(0, 1), options=dict(time_limit=time_limit, disp=False, mip_rel_gap=1e-3))
    if res.x is None:
        return T0, time.perf_counter() - t0, dict(status=res.status, msg=res.message, vars=nv, rows=nrow)
    x = res.x[:nx] > 0.5
    T = np.empty(n, int)
    for (r, c), j in var.items():
        if x[j]:
            T[r] = c
    gap = getattr(res, "mip_gap", np.nan)
    return T, time.perf_counter() - t0, dict(status=res.status, gap=gap, vars=nv, rows=nrow, obj=res.fun)


class Objective:
    """The milp objective evaluated directly, for annealing and for comparing solutions."""

    def __init__(self, mp, tr, ref):
        self.mp, self.ref = mp, ref
        self.cost, _ = tile_costs(mp, tr, ref)
        bridges = {tuple(sorted(p)) for p in mp.bridges}
        self.pa, self.pb = ref.pairs[:, 0], ref.pairs[:, 1]
        self.pw = np.array([BRIDGE if (min(a, b), max(a, b)) in bridges else BETA * (1 + 3 * min(s / 0.25, 1))
                            for (a, b), s in zip(ref.pairs, ref.sal)])
        self.true = ref.q[self.pb] - ref.q[self.pa]
        n = ref.n
        G = np.zeros((n, n))
        iu, ju = np.triu_indices(n, 1)
        land = ref.part[iu] != ref.part[ju]
        far = (~ref.W[iu, ju]) & (land | (ref.hop[iu, ju] >= 3))
        G[iu[far], ju[far]] = np.where(land[far], GAMMA_LAND, GAMMA)
        self.G = G

    def __call__(self, T):
        mp = self.mp
        A = mp.A[np.ix_(T, T)]
        lin = self.cost[np.arange(len(T)), T].sum()
        e = mp.cen[T[self.pb]] - mp.cen[T[self.pa]]
        ok = A[self.pa, self.pb] & ((e * self.true).sum(1) > 0)
        return lin + (self.pw * ~ok).sum() + (self.G * A).sum()


def anneal(mp, tr, ref, start, iters=60000, seed=0, t_hi=1.0, t_lo=0.02):
    """Simulated annealing on Objective: move a region to a free tile within RADIUS of q_r, or swap two regions."""
    t0 = time.perf_counter()
    f = Objective(mp, tr, ref)
    rng = np.random.default_rng(seed)
    n, m = ref.n, len(mp.cen)
    d = np.linalg.norm(ref.q[:, None] - mp.cen[None], axis=2) / mp.step
    cand = [np.flatnonzero(d[r] <= RADIUS) for r in range(n)]
    T = start.copy(); occ = np.full(m, -1); occ[T] = np.arange(n)
    E = f(T); best, bestE = T.copy(), E
    for k in range(iters):
        temp = t_hi * (t_lo / t_hi) ** (k / iters)
        r = rng.integers(n)
        c = cand[r][rng.integers(len(cand[r]))]
        if c == T[r]:
            continue
        o = occ[c]
        T2 = T.copy(); T2[r] = c
        if o >= 0:
            T2[o] = T[r]
        E2 = f(T2)
        if E2 <= E or rng.random() < np.exp((E - E2) / temp):
            occ[T[r]] = -1
            if o >= 0:
                occ[T[r]] = o
            occ[c] = r
            T, E = T2, E2
            if E < bestE:
                best, bestE = T.copy(), E
    return best, time.perf_counter() - t0, dict(E=bestE)
