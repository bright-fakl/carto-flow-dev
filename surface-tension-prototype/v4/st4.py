"""Surface tension post-pass, second iteration (prototype).

Energy (per polygon part p of region r, N regions):

    E_c = (1/N) sum_p Q_p^2 / (4 pi T_r),   Q_p = (outline length of p) + (lam / 2) (shared length of p)

lam = 2 is the first version (P^2 / 4 pi T, every shared border counted in both regions). The line tension of an
edge is dE/dL: sigma_p = Q_p / (2 pi T_r) on an outline edge and lam (sigma_p + sigma_q) / 2 on a shared edge, so
lam is the tension of a shared border relative to an outline border (lam = 1: soap-like contact, lam = 2: zero
contact angle). Stickiness is k = 2 - lam.

Topology: a border (arc) that shrinks below a small length is removed by a neighbor exchange (T1) on the vertex
mesh: the two regions part and the two regions at its ends become neighbors (or open water reaches the third
region at a coastal border). The water side must be the open outline. A border whose both ends are on the coast
(a land connection) is protected unless ``allow_split``. A thinness gate (``gate``) can additionally release a
border where one of the two regions is thin.
"""

import importlib.util
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla
import shapely
import shapely.affinity

import kernels as K

_spec = importlib.util.spec_from_file_location("surface_tension_v1", Path(__file__).parent.parent / "surface_tension.py")
ST = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ST)
Mesh = ST.Mesh
WATER = -1


# ----------------------------------------------------------------------------- mesh from rings
def mesh_from_rings(X, rings, n_regions, spacing, passengers=()):
    """Mesh structures (arcs, outline) for given rings, without resampling. Unused vertices are dropped.
    Returns (mesh, old_ids) with old_ids[new] = old vertex id."""
    used = np.unique(np.concatenate([ids for *_, ids in rings]))
    new = -np.ones(len(X), int)
    new[used] = np.arange(len(used))
    X = X[used]
    parts = sorted({p for _, p, _ in rings})
    pmap = {p: i for i, p in enumerate(parts)}
    rings = [(r, pmap[p], new[ids]) for r, p, ids in rings]
    use = defaultdict(int)
    adj = defaultdict(set)
    for _, _, ids in rings:
        for a, b in zip(ids, np.roll(ids, -1)):
            use[(min(a, b), max(a, b))] += 1
            adj[a].add(b)
            adj[b].add(a)
    junction = {v for v, s in adj.items() if len(s) != 2}
    seen = set()
    arcs = []

    def walk(a, b):
        path = [a, b]
        seen.add((min(a, b), max(a, b)))
        while path[-1] not in junction and path[-1] != path[0]:
            u, v = path[-2], path[-1]
            w = next(x for x in adj[v] if x != u)
            seen.add((min(v, w), max(v, w)))
            path.append(w)
        return path

    for j in sorted(junction):
        for b in sorted(adj[j]):
            if (min(j, b), max(j, b)) not in seen:
                arcs.append(np.array(walk(j, b)))
    for _, _, ids in rings:
        for a, b in zip(ids, np.roll(ids, -1)):
            if (min(a, b), max(a, b)) not in seen:
                s = min(ids)
                arcs.append(np.array(ST.walk_loop(s, sorted(adj[s])[0], adj, seen)))
                break
    outline = np.zeros(len(X), bool)
    for (a, b), c in use.items():
        if c == 1:
            outline[a] = outline[b] = True
    part_region = np.zeros(len(parts), int)
    for r, p, _ in rings:
        part_region[p] = r
    info = dict(n_vertices=len(X), n_arcs=len(arcs), n_junctions=len(junction), spacing=spacing,
                edges_used_3plus=sum(1 for v in use.values() if v > 2))
    return Mesh(X, rings, n_regions, len(parts), part_region, arcs, outline, info, list(passengers)), used


def topology(mesh):
    """Owner part of each directed ring edge, the two sides of each arc, the phases at each vertex and the
    open-water flag of outline vertices (outline loops with positive signed area bound the open sea)."""
    owner = {}
    for _, p, ids in mesh.rings:
        for a, b in zip(ids, np.roll(ids, -1)):
            owner[(a, b)] = p
    sides = []
    for ids in mesh.arcs:
        a, b = ids[0], ids[1]
        sides.append((owner.get((a, b), WATER), owner.get((b, a), WATER)))
    phases = defaultdict(set)
    for _, p, ids in mesh.rings:
        for v in ids:
            phases[v].add(p)
    # outline loops follow the ring direction of their single owner
    nxt = {}
    for (a, b), p in owner.items():
        if (b, a) not in owner:
            nxt[a] = b  # an outline vertex can have two outgoing outline edges at a pinch; rare, ignored
    open_v = np.zeros(len(mesh.X), bool)
    done = set()
    for s in list(nxt):
        if s in done:
            continue
        loop = [s]
        done.add(s)
        v = nxt[s]
        while v != s and v not in done and v in nxt:
            loop.append(v)
            done.add(v)
            v = nxt[v]
        if ST._signed_area(mesh.X[loop]) > 0:
            open_v[loop] = True
    for v in np.where(mesh.outline)[0]:
        phases[v].add(WATER)
    return owner, sides, phases, open_v


def _scatter(g, plus, minus, w):
    for c in (0, 1):
        g[:, c] += np.bincount(plus, w[:, c], minlength=len(g)) - np.bincount(minus, w[:, c], minlength=len(g))


class _LU:
    """SuperLU factors with triangular solves in numba (SuperLU's own solve is several times slower here). With q,
    the factors are those of A[q][:, q]."""

    def __init__(self, lu, q=None):
        L, U = lu.L.tocsc(), lu.U.tocsc()
        self.args = (L.indptr, L.indices, L.data, U.indptr, U.indices, U.data, lu.perm_r, lu.perm_c)
        self.q = q

    def solve(self, b):
        if self.q is None:
            return K.lu_solve(*self.args, b)
        x = np.empty_like(b)
        x[self.q] = K.lu_solve(*self.args, b[self.q])
        return x


def _factor(A, fast):
    if fast:  # small supernodes are faster on these nearly one-dimensional meshes
        return _LU(spla.splu(A, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.01, relax=1, panel_size=1))
    return spla.splu(A, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.01)


# ----------------------------------------------------------------------------- problem
class Problem:
    def __init__(self, mesh, values, anchor, coast, lam=1.0, s=0.3, mu=30.0, eps_rel=0.05, allow_split=False,
                 gate=None, protected=frozenset(), form="foam", curve=None):
        self.mesh, self.lam, self.s, self.mu, self.form = mesh, lam, s, mu, form
        X0 = mesh.X
        self.n = n = len(X0)
        self.anchor = anchor  # (n, 2) anchor positions (original cartogram)
        ei, ej, ep = [], [], []
        for r, p, ids in mesh.rings:
            ei.append(ids)
            ej.append(np.roll(ids, -1))
            ep.append(np.full(len(ids), p))
        self.ei, self.ej, self.ep = map(np.concatenate, (ei, ej, ep))
        self.eprev = np.concatenate([np.roll(ids, 1) for _, _, ids in mesh.rings])
        a, b = np.minimum(self.ei, self.ej), np.maximum(self.ei, self.ej)
        und, inv, cnt = np.unique(np.column_stack([a, b]), axis=0, return_inverse=True, return_counts=True)
        self.ua, self.ub = und[:, 0], und[:, 1]
        self.shared = cnt[inv.ravel()] == 2  # per directed ring edge
        self.fe = np.where(self.shared, lam / 2, 1.0)
        # targets
        v = np.asarray(values, float)
        A0p = self.part_area(X0)
        A0r = np.bincount(mesh.part_region, A0p, minlength=mesh.n_regions)
        pa = np.zeros(mesh.n_regions)
        for r, poly, _ in mesh.passengers:
            pa[r] += poly.area
        self.Tr = v / v.sum() * (A0r.sum() + pa.sum())
        self.norm = np.sum(2 * np.sqrt(np.pi * self.Tr))  # foam form: total perimeter of separate disks
        Tm = np.maximum(self.Tr - pa, 0.05 * self.Tr)
        self.Tp = Tm[mesh.part_region] * A0p / A0r[mesh.part_region]
        acc, c = np.zeros(n), np.zeros(n)
        np.add.at(acc, self.ei, self.Tr[mesh.part_region[self.ep]])
        np.add.at(c, self.ei, 1)
        self.Av = acc / c
        self.w_out = coast.astype(float)
        self.curve = curve  # (tree, A, B): original outline segments; coast vertices are pulled onto it (can slide)
        self.coast_ids, self.cand = np.where(self.w_out > 0)[0], None
        self.mask = np.ones(n)
        # arcs: releasable or protected
        self.owner, self.sides, self.phases, self.open_v = topology(mesh)
        L0 = np.array([np.sum(np.linalg.norm(np.diff(X0[ids], axis=0), axis=1)) for ids in mesh.arcs])
        scale = np.array([np.sqrt(self.Av[ids].mean()) for ids in mesh.arcs])
        self.L0 = L0
        self.kind = [self.arc_kind(i, allow_split) for i in range(len(mesh.arcs))]
        for i in range(len(mesh.arcs)):
            if self.kind[i] is not None and self.arc_key(i) in protected:
                self.kind[i] = None
        self.releasable = np.array([k is not None for k in self.kind])
        side_scale = np.array([np.sqrt(min(self.Tr[mesh.part_region[p]] for p in sd if p != WATER)) if any(p != WATER for p in sd)
                               else 1.0 for sd in self.sides])
        self.eps = eps_rel * side_scale  # release length
        self.arc_min = np.where(self.releasable, 0.0, 0.5 * np.minimum(L0, 0.1 * scale))
        self.arc_row = np.concatenate([np.full(len(ids) - 1, i) for i, ids in enumerate(mesh.arcs)])
        self.arc_a = np.concatenate([ids[:-1] for ids in mesh.arcs])
        self.arc_b = np.concatenate([ids[1:] for ids in mesh.arcs])
        self.gate = gate
        self.fmin = 1.0
        self.h = mesh.info["spacing"]
        self.fast = set()  # engine options: "solve", "assemble", "energy"
        self.extra = np.zeros(n)  # extra diagonal metric weight per vertex
        self.kc = 0.0  # metric weight near contacts (vertices slow down as their clearance shrinks)
        self.wv = np.ones(n)  # vertex weights (see thin_shared_arcs)
        self.robust = False

    def arc_key(self, i):
        sd = self.sides[i]
        return tuple(sorted(self.mesh.part_region[p] if p != WATER else WATER for p in sd))

    def arc_kind(self, i, allow_split):
        """None (protected) or (pL, pR, k, l): the parts left and right of the arc and the third phase at its
        start and end. Only shared borders between two different regions can be released."""
        ids = self.mesh.arcs[i]
        pL, pR = self.sides[i]
        if pL == WATER or pR == WATER or ids[0] == ids[-1]:
            return None
        pr = self.mesh.part_region
        if pr[pL] == pr[pR]:
            return None
        ends = []
        for v in (ids[0], ids[-1]):
            ph = self.phases[v] - {pL, pR}
            if len(ph) != 1 or len(self.phases[v]) != 3:
                return None
            (k,) = ph
            if k == WATER and not self.open_v[v]:
                return None  # water that is not open sea: never open an enclosed gap
            ends.append(k)
        k, l = ends
        if k == WATER and l == WATER and not allow_split:
            return None  # a land connection
        if k == l:
            return None
        if k != WATER and l != WATER and pr[k] == pr[l]:
            return None
        return (pL, pR, k, l)

    # geometry
    def part_area(self, X):
        return K.part_area(X, self.ei, self.ej, self.ep, self.mesh.n_parts)

    def arc_lengths(self, X):
        if "energy" in self.fast:
            return K.arc_lengths(X, self.arc_a, self.arc_b, self.arc_row, len(self.mesh.arcs))
        al = np.linalg.norm(X[self.arc_b] - X[self.arc_a], axis=1)
        return np.bincount(self.arc_row, al, minlength=len(self.mesh.arcs))

    def compactness(self, X):
        L = np.linalg.norm(X[self.ej] - X[self.ei], axis=1)
        P = np.bincount(self.ep, L, minlength=self.mesh.n_parts)
        return 4 * np.pi * self.part_area(X) / P**2

    def area_jac(self, X):
        K = self.mesh.n_parts
        xi, yi = X[self.ei, 0], X[self.ei, 1]
        xj, yj = X[self.ej, 0], X[self.ej, 1]
        rows = np.concatenate([self.ep] * 4)
        cols = np.concatenate([2 * self.ei, 2 * self.ei + 1, 2 * self.ej, 2 * self.ej + 1])
        vals = 0.5 * np.concatenate([yj, -xj, -yi, xi])
        return sp.csr_matrix((vals, (rows, cols)), shape=(K, 2 * self.n))

    def energy(self, X, grad=False):
        if not np.all(np.isfinite(X)):
            return (np.inf, np.zeros_like(X)) if grad else np.inf
        m, s, mu = self.mesh, self.s, self.mu
        N = m.n_regions
        if "energy" in self.fast and self.form != "q2":
            Dc = self.coast_offset(X) if self.curve is not None else (X - self.anchor) * (self.w_out > 0)[:, None]
            E, g = K.energy_foam(X, self.anchor, Dc, self.Av, self.ei, self.ej, self.fe, s, mu, self.norm,
                                 self.arc_a, self.arc_b, self.arc_row, ~self.releasable, self.arc_min, N, grad,
                                 self.wv)
            return (E, g) if grad else E
        d = X[self.ej] - X[self.ei]
        L = np.linalg.norm(d, axis=1)
        Q = np.bincount(self.ep, self.fe * L, minlength=m.n_parts)
        Tr_p = self.Tr[m.part_region]
        if self.form == "q2":
            Ec = np.sum(Q**2 / (4 * np.pi * Tr_p)) / N
        else:  # uniform tension: 1 on outline edges, lam on shared edges
            Ec = np.sum(Q) / self.norm
        D = X - self.anchor
        sq = np.sum(D**2, axis=1) / self.Av
        Ea = np.mean(sq)
        if self.curve is None:
            Dc = D * (self.w_out > 0)[:, None]
        else:
            Dc = self.coast_offset(X)
        Eo = np.sum(np.sum(Dc**2, axis=1) / self.Av) / self.n
        AL = self.arc_lengths(X)
        prot = ~self.releasable
        viol = np.zeros(len(AL))
        viol[prot] = np.maximum(0, 1 - AL[prot] / (2 * self.arc_min[prot]))
        Eb = 10.0 * np.sum(viol**2) / N
        E = (1 - s) * Ea + s * Ec + mu * Eo + Eb
        if not grad:
            return E
        g = np.zeros_like(X)
        u = d / np.maximum(L, 1e-300)[:, None]
        coef = s * 2 * Q / (4 * np.pi * Tr_p) / N if self.form == "q2" else np.full(m.n_parts, s / self.norm)
        w = (coef[self.ep] * self.fe)[:, None] * u
        _scatter(g, self.ej, self.ei, w)
        g += ((1 - s) / self.n) * 2 * D / self.Av[:, None]
        g += (mu / self.n) * 2 * Dc / self.Av[:, None]
        cb = np.zeros(len(AL))
        cb[prot] = -10.0 * 2 * viol[prot] / (2 * self.arc_min[prot]) / N
        al = np.linalg.norm(X[self.arc_b] - X[self.arc_a], axis=1)
        ua = (X[self.arc_b] - X[self.arc_a]) / np.maximum(al, 1e-300)[:, None]
        wb = cb[self.arc_row][:, None] * ua
        _scatter(g, self.arc_b, self.arc_a, wb)
        return E, g

    def coast_offset(self, X):
        """Offset of each coast vertex from the nearest point of the original outline. The candidate segments of
        each vertex are cached and remain sufficient until it has moved by the margin m."""
        tree, A, B = self.curve
        cv = self.coast_ids
        out = np.zeros_like(X)
        if len(cv) == 0:
            return out
        P = X[cv]
        m = 0.5 * self.h
        if self.cand is None or K.max_norm(P - self.cand[0]) > m:
            pts = shapely.points(P)
            (qi, _), d = tree.query_nearest(pts, all_matches=False, return_distance=True)
            dn = np.empty(len(P))
            dn[qi] = d
            i, j = tree.query(pts, predicate="dwithin", distance=dn + 2.001 * m)
            order = np.argsort(i, kind="stable")
            start = np.concatenate([[0], np.cumsum(np.bincount(i, minlength=len(P)))])
            self.cand = (P.copy(), start, j[order])
        out[cv] = K.nearest_offset(P, self.cand[1], self.cand[2], A, B)
        return out

    def arcs_ok(self, X):
        if np.any(self.part_area(X) <= 0):
            return False
        AL = self.arc_lengths(X)
        return not np.any(AL[~self.releasable] < self.arc_min[~self.releasable])

    # ---- safety: point-segment pairs within a search radius
    def near_pairs(self, X, R):
        a, b = self.ua, self.ub
        P, Q = X[a], X[b]
        lo, hi = np.minimum(P, Q) - R / 2, np.maximum(P, Q) + R / 2
        boxes = shapely.box(lo[:, 0], lo[:, 1], hi[:, 0], hi[:, 1])
        i, j = shapely.STRtree(boxes).query(boxes)
        k = i < j
        i, j = i[k], j[k]
        ai, bi, aj, bj = a[i], b[i], a[j], b[j]
        p = np.concatenate([ai, bi, aj, bj])
        sa = np.concatenate([aj, aj, ai, ai])
        sb = np.concatenate([bj, bj, bi, bi])
        edge = np.concatenate([j, j, i, i])
        k = (p != sa) & (p != sb)
        p, sa, sb, edge = p[k], sa[k], sb[k], edge[k]
        # each (vertex, edge) pair once (a vertex has two edges), and only pairs closer than R: farther ones cannot
        # reduce a clearance or become unsafe before the next search
        _, first = np.unique(p.astype(np.int64) * len(a) + edge, return_index=True)
        p, sa, sb = p[first], sa[first], sb[first]
        k = K.pair_dist(X, p, sa, sb) < R
        return p[k], sa[k], sb[k]

    def pair_dist(self, X, pairs):
        return K.pair_dist(X, *pairs)

    def metric(self, X, cv):
        h = self.h
        el = np.linalg.norm(X[self.ua] - X[self.ub], axis=1)
        lv = np.full(self.n, np.inf)
        np.minimum.at(lv, self.ua, el)
        np.minimum.at(lv, self.ub, el)
        free = np.where((self.mask > 0) & (cv > 0.01 * np.minimum(lv, h)))[0]
        idx = -np.ones(self.n, int)
        idx[free] = np.arange(len(free))
        a, b = self.ua, self.ub
        w = 1.0 / np.maximum(np.sum((X[a] - X[b]) ** 2, axis=1), 1e-300)
        k = (idx[a] >= 0) & (idx[b] >= 0)
        ia, ib, wk = idx[a[k]], idx[b[k]], w[k]
        f = np.maximum(np.minimum(1.0, cv / h), self.fmin)  # optional slow-down near contacts
        diag = 1.0 / (self.Av[free] * f[free])
        dw = np.zeros(len(free))
        np.add.at(dw, idx[a][idx[a] >= 0], w[idx[a] >= 0])
        np.add.at(dw, idx[b][idx[b] >= 0], w[idx[b] >= 0])
        H = sp.coo_matrix((np.concatenate([diag + dw, -wk, -wk]),
                           (np.concatenate([np.arange(len(free)), ia, ib]), np.concatenate([np.arange(len(free)), ib, ia]))),
                          shape=(len(free), len(free))).tocsc()
        return H, free

    # Descent direction and area projection solve the same sparse saddle-point system
    #     [H  J^T] [dx]   [rhs]
    #     [J   0 ] [mu] = [c  ]
    # (x and y of the free vertices interleaved, J the area Jacobian), factorized once per metric.
    def newton_metric(self, X, cv, lm):
        """Gauss-Newton model of the energy over the free vertices (x, y interleaved) plus lm times the metric
        above, scaled to the energy: anchor and outline terms per vertex (the outline term only across the coast),
        line tension (I - u u^T) / L per edge. Returns (K, free) with K of size 2 nf."""
        H, free = self.metric(X, cv)
        n, s, m = self.n, self.s, self.mesh
        idx = -np.ones(n, int)
        idx[free] = np.arange(len(free))
        nf = len(free)
        rows, cols, vals = [], [], []

        def add(r, c, v):
            rows.append(r)
            cols.append(c)
            vals.append(v)

        # anchor
        da = (1 - s) * 2 / (n * self.Av[free])
        for c in (0, 1):
            add(2 * np.arange(nf) + c, 2 * np.arange(nf) + c, da)
        # outline: normal of the outline at coast vertices
        if self.mu > 0 and len(self.coast_ids):
            cvx = self.coast_ids[idx[self.coast_ids] >= 0]
            T = self.coast_tangent(X)[cvx]
            w = self.mu * 2 / (n * self.Av[cvx])
            P = np.eye(2)[None] - T[:, :, None] * T[:, None, :]
            ii = idx[cvx]
            for a in (0, 1):
                for b in (0, 1):
                    add(2 * ii + a, 2 * ii + b, w * P[:, a, b])
        # line tension
        d = X[self.ej] - X[self.ei]
        L = np.maximum(np.linalg.norm(d, axis=1), 1e-300)
        u = d / L[:, None]
        w = s / self.norm * self.fe / L
        B = w[:, None, None] * (np.eye(2)[None] - u[:, :, None] * u[:, None, :])
        fi, fj = idx[self.ei], idx[self.ej]
        for (p, q, sg) in ((fi, fi, 1), (fj, fj, 1), (fi, fj, -1), (fj, fi, -1)):
            k = (p >= 0) & (q >= 0)
            for a in (0, 1):
                for b in (0, 1):
                    add(2 * p[k] + a, 2 * q[k] + b, sg * B[k, a, b])
        Kh = sp.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(2 * nf, 2 * nf))
        return (Kh + (lm / n) * sp.kron(H, sp.eye(2))).tocsc(), free

    def coast_tangent(self, X):
        """Unit tangent of the outline at each vertex (zero off the outline). Outline edges belong to one ring each,
        so their ring direction is consistent along the outline."""
        o = ~self.shared
        a, b = self.ei[o], self.ej[o]
        d = X[b] - X[a]
        d = d / np.maximum(np.linalg.norm(d, axis=1), 1e-300)[:, None]
        t = np.zeros_like(X)
        for c in (0, 1):
            t[:, c] = np.bincount(a, d[:, c], minlength=self.n) + np.bincount(b, d[:, c], minlength=self.n)
        return t / np.maximum(np.linalg.norm(t, axis=1), 1e-300)[:, None]

    def prepare(self, X, metric):
        if len(metric) == 3:
            return self.prepare_full(X, metric)
        H, free = metric
        cols = (2 * free[:, None] + np.arange(2)).ravel()
        Jf = (sp.diags(1 / self.Tp) @ self.area_jac(X)).tocsc()[:, cols].tocsr()
        norm = np.sqrt(np.asarray(Jf.multiply(Jf).sum(axis=1)).ravel())
        act = np.where(norm > 1e-6 * np.median(norm))[0]  # parts without a free vertex have no say
        row = 1 / norm[act]
        J = sp.diags(row) @ Jf[act]
        sig = self.h**2  # scales H to order one
        A = sp.bmat([[sig * sp.kron(H, sp.eye(2)), J.T], [J, -1e-12 * sp.eye(len(act))]], format="csc")
        lu = _factor(A, "solve" in self.fast)
        return lu, free, cols, act, row, sig

    def prepare_fast(self, X, cv):
        """Same system as prepare(X, metric(X, cv)), assembled in one compiled pass."""
        sig = self.h**2
        r, c, v, size, free, act, row = K.kkt_coo(X, cv, self.mask, self.h, self.fmin, self.ua, self.ub, self.Av,
                                                    self.ei, self.eprev, self.ej, self.ep, self.Tp,
                                                    self.mesh.n_parts, sig, self.extra, self.kc, self.wv)
        cols = (2 * free[:, None] + np.arange(2)).ravel()
        oc = getattr(self, "_order", None)
        if "order" in self.fast and oc is not None and np.array_equal(oc[0], free) and np.array_equal(oc[1], act):
            # same unknowns as at the last ordering: reuse it (the fill-reducing ordering is half the cost)
            q, qinv = oc[2], oc[3]
            B = sp.csc_matrix((v, (qinv[r], qinv[c])), shape=(size, size))
            lu = _LU(spla.splu(B, permc_spec="NATURAL", diag_pivot_thresh=0.01, relax=1, panel_size=1), q)
        else:
            A = sp.csc_matrix((v, (r, c)), shape=(size, size))
            lu = _factor(A, "solve" in self.fast)
            if "order" in self.fast:
                q = np.argsort(lu.args[7])
                qinv = np.empty_like(q)
                qinv[q] = np.arange(len(q))
                self._order = (free.copy(), act.copy(), q, qinv)
        return lu, free, cols, act, row, sig

    def prepare_full(self, X, metric):
        Kf, free, _ = metric
        cols = (2 * free[:, None] + np.arange(2)).ravel()
        Jf = (sp.diags(1 / self.Tp) @ self.area_jac(X)).tocsc()[:, cols].tocsr()
        norm = np.sqrt(np.asarray(Jf.multiply(Jf).sum(axis=1)).ravel())
        act = np.where(norm > 1e-6 * np.median(norm))[0]
        row = 1 / norm[act]
        J = sp.diags(row) @ Jf[act]
        sig = 1.0 / np.median(Kf.diagonal())
        A = sp.bmat([[sig * Kf, J.T], [J, -1e-12 * sp.eye(len(act))]], format="csc")
        lu = _factor(A, "solve" in self.fast)
        return lu, free, cols, act, row, sig

    def project(self, X, T, prep, iters=12, tol=1e-7):
        lu, free, cols, act, row, _ = prep
        nf = len(cols)
        rhs = np.zeros(nf + len(act))
        for _ in range(iters):
            c = self.part_area(X) - T
            if np.max(np.abs(c) / T) < tol:
                break
            rhs[nf:] = -row * c[act] / self.Tp[act]
            X = X.copy()
            X[free] += lu.solve(rhs)[:nf].reshape(-1, 2)
        return X

    def tangent(self, g, prep):
        lu, free, cols, act, _, sig = prep
        nf = len(cols)
        rhs = np.zeros(nf + len(act))
        rhs[:nf] = sig * g[free].ravel()
        out = np.zeros_like(g)
        out[free] = lu.solve(rhs)[:nf].reshape(-1, 2)
        return out

    def crossings(self, X):
        segs = shapely.linestrings(np.stack([X[self.ua], X[self.ub]], axis=1))
        return shapely.STRtree(segs).query(segs, predicate="crosses").shape[1] // 2


# ----------------------------------------------------------------------------- solver
def solve(prob, max_iter=600, ramp=20, stop_frac=2e-3, stop_window=30, refresh=5, timers=None, newton=False, lm0=1.0,
          lm_min=1e-3, trust=False, cmax=0.45, momentum=0.0, move_stop=None):
    """Area correction ramp, then projected descent. Steps are limited by a pairwise relative-displacement test
    (two features at distance d may move by less than d relative to each other), which lets thin parts slide.
    Returns when converged, or as soon as a releasable border is shorter than its release length."""
    T = timers if timers is not None else defaultdict(float)
    X = prob.X0 = prob.mesh.X.copy()
    h = prob.h
    R = 2.0 * h  # pair search radius; pairs are re-searched after a cumulative displacement of h / 2
    cap_glob = 0.45 * h
    A_start = prob.part_area(X)
    state = dict(Xref=None, pairs=None)

    def pairs_at(X):
        if state["Xref"] is None or K.max_norm(X - state["Xref"]) > 0.5 * (R - h):
            t = time.perf_counter()
            state["pairs"] = prob.near_pairs(X, R)
            state["Xref"] = X.copy()
            T["pairs"] += time.perf_counter() - t
        return state["pairs"]

    def clearance(X):
        pr = pairs_at(X)
        cv, d = K.clearance(X, *pr, h)
        return cv, pr, d

    def unsafe(Xa, Xb, pr, d):
        D = Xb - Xa
        if not K.max_norm(D) < cap_glob:
            return None
        return K.unsafe(D, *pr, d, prob.robust)

    def safe(Xa, Xb, pr, d):
        u = unsafe(Xa, Xb, pr, d)
        return u is not None and u[0] == 0 and prob.arcs_ok(Xb)

    def prep_at(X, cv):
        t = time.perf_counter()
        out = prob.prepare_fast(X, cv) if "assemble" in prob.fast else prob.prepare(X, prob.metric(X, cv))
        T["prepare"] += time.perf_counter() - t
        return out

    def areas_ok(Xb, Tt, Xa):
        eb = np.abs(prob.part_area(Xb) / Tt - 1)
        ea = np.abs(prob.part_area(Xa) / Tt - 1)
        return np.all(eb < np.maximum(1e-6, ea + 1e-6))

    # 1) move the areas to their targets in steps; where a step is unsafe, only the vertices involved are damped, so
    #    one tight spot does not hold back the rest of the map. Stops when the areas are reached or stop improving.
    beta = 1.0 / ramp
    errs = [np.max(np.abs(A_start / prob.Tp - 1))]
    while errs[-1] > 1e-6 and len(errs) < 50 * ramp:
        cv, pr, d = clearance(X)
        prep = prep_at(X, cv)
        A = prob.part_area(X)
        step = prob.project(X, A + beta * (prob.Tp - A), prep) - X
        ok = False
        if np.all(np.isfinite(step)):
            step = step * np.minimum(1.0, 0.4 * h / np.maximum(np.linalg.norm(step, axis=1), 1e-300))[:, None]
            for _ in range(8):
                u = unsafe(X, X + step, pr, d)
                if u is None:
                    step = 0.5 * step
                elif u[0]:
                    step = step * K.damping(prob.n, *pr, d, u[1], u[2])[:, None]
                else:
                    ok = prob.arcs_ok(X + step)
                    break
        if ok:
            X = X + step
            beta = min(1.5 * beta, 1.0)
        else:
            beta *= 0.5
        errs.append(np.max(np.abs(prob.part_area(X) / prob.Tp - 1)))
        if beta < 1e-4 or (len(errs) > 40 and errs[-1] > 0.98 * errs[-40]):
            break
    Ar = prob.part_area(X)
    unreached = np.abs(Ar / prob.Tp - 1) > 1e-5
    prob.Tp = np.where(unreached, Ar, prob.Tp)
    # 2) descent
    c = 0.1
    lm = lm0
    E, g = prob.energy(X, grad=True)
    hist = [E]
    it = n_rej = 0
    prep = None
    reasons = defaultdict(int)
    events = []
    mom = None
    Xs = None
    path = np.zeros(len(X))
    Xd0 = X.copy()
    while it < max_iter and c > 1e-4 and lm < 1e6:
        it += 1
        t0 = time.perf_counter()
        cv, pr, d = clearance(X)
        T["clearance"] += time.perf_counter() - t0
        if newton and (prep is None or (it - 1) % refresh == 0):
            t0 = time.perf_counter()
            Kf, free = prob.newton_metric(X, cv, lm)
            prep = prob.prepare(X, (Kf, free, None))
            T["prepare"] += time.perf_counter() - t0
        elif not newton and (it % refresh == 1 or prep is None):
            prep = prep_at(X, cv)
        t0 = time.perf_counter()
        dv = -prob.tangent(g, prep)
        dn = np.linalg.norm(dv, axis=1)
        # most vertices move about c * h; the few with much larger directions are clamped
        alpha = c * h / max(np.percentile(dn, 95), 1e-300)
        if newton:
            alpha = min(1.0, alpha) if trust else 1.0
        if momentum and mom is not None:
            raw = alpha * dv + momentum * mom
            step = raw * np.minimum(1.0, 0.4 * h / np.maximum(np.linalg.norm(raw, axis=1), 1e-300))[:, None]
        else:
            step = alpha * dv * np.minimum(1.0, 0.4 * h / np.maximum(alpha * dn, 1e-300))[:, None]
        why = None
        for _ in range(6):
            u = unsafe(X, X + step, pr, d)  # cheap test first: project only a step that passes it
            if u is not None and u[0] == 0:
                Xn = prob.project(X + step, prob.Tp, prep)
                u = unsafe(X, Xn, pr, d)
            if u is None:
                why = "cap"
                break
            n_bad, bad, rel = u
            if n_bad == 0:
                why = None
                break
            # local damping of the vertices in unsafe pairs
            step = step * K.damping(prob.n, *pr, d, bad, rel)[:, None]
            why = "pairs"
        T["step"] += time.perf_counter() - t0
        if why is None:
            En, gn = prob.energy(Xn, grad=True)
            why = ("energy" if not (np.isfinite(En) and En < E) else "arc" if not prob.arcs_ok(Xn)
                   else "area" if not areas_ok(Xn, prob.Tp, X) else None)
        if why is None:
            mom = Xn - X
            path += np.linalg.norm(mom, axis=1)
            X = Xn
            E, g = En, gn
            c = min(c * 1.2, cmax)
            if not trust:
                lm = max(lm / 3, lm_min)
            hist.append(E)
            AL = prob.arc_lengths(X)
            hit = np.where(prob.releasable & (AL < prob.eps) & (AL < 0.5 * prob.L0))[0]
            if prob.gate is not None:
                hit = np.union1d(hit, prob.gate(prob, X))
            if len(hit):
                events = list(hit)
                break
            k = len(hist)
            if move_stop is not None and (k - 1) % move_stop[0] == 0:
                # displacement rule: stop when the last W accepted steps moved (nearly) every vertex by less than tol h
                ALn = prob.arc_lengths(X)
                if Xs is not None and np.percentile(np.linalg.norm(X - Xs, axis=1), move_stop[2]) < move_stop[1] * h:
                    # unless a releasable border is still shrinking toward its release length
                    near = prob.releasable & (ALn < 4 * prob.eps) & (ALs - ALn > 0.05 * prob.eps)
                    if len(move_stop) < 4 or not move_stop[3] or not near.any():
                        break
                Xs, ALs = X.copy(), ALn
            if k > stop_window and (hist[-stop_window] - E) < stop_frac * (hist[0] - E):
                break
        else:
            n_rej += 1
            reasons[why] += 1
            mom = None
            if newton and not trust:
                lm *= 4
                prep = None
            else:
                c *= 0.5  # X is unchanged, so the metric and Jacobian stay valid
    net = np.linalg.norm(X - Xd0, axis=1)
    return X, dict(path_v=path / h, net_v=net / h, path=float(np.mean(path) / h), net=float(np.mean(net) / h), path95=float(np.percentile(path, 95) / h),
                   net95=float(np.percentile(net, 95) / h), iterations=it, rejected=n_rej, reasons=dict(reasons), unreached_parts=int(unreached.sum()),
                   energy=hist, events=events)


# ----------------------------------------------------------------------------- surgery
# Operations edit a list of rings [(region, part, vertex id list)] and append new vertices to Xl / anchors.
def _find_run(ring, first, ids):
    """Index of ``first`` in ring, if the ring continues with the whole id sequence ``ids`` from there."""
    if first not in ring:
        return None
    st = ring.index(first)
    rot = ring[st:] + ring[:st]
    return st if rot[: len(ids)] == list(ids) else None


def op_t1(rings, Xl, anl, prob, X, ai, delta):
    """Neighbor exchange on arc ai (see module docstring). Returns the touched vertex ids or None."""
    pL, pR, k, l = prob.kind[ai]
    ids = [int(v) for v in prob.mesh.arcs[ai]]
    v0, vm = ids[0], ids[-1]
    P = X[ids]
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    sc = np.concatenate([[0], np.cumsum(seg)])
    mid = np.array([np.interp(sc[-1] / 2, sc, P[:, 0]), np.interp(sc[-1] / 2, sc, P[:, 1])])
    t = X[vm] - X[v0]
    t = t / max(np.linalg.norm(t), 1e-300)
    nrm = np.array([-t[1], t[0]])  # left of v0 -> vm, i.e. into pL
    m1, m2 = len(Xl), len(Xl) + 1
    new = []
    for r, p, ring in rings:
        ring = list(ring)
        if p == pL or p == pR:
            run = ids if p == pL else ids[::-1]
            st = _find_run(ring, run[0], run)
            if st is None:
                return None
            rot = ring[st:] + ring[:st]
            ring = [m1 if p == pL else m2] + rot[len(run):]
        if p == k and v0 in ring:
            i = ring.index(v0)
            ring[i:i + 1] = [m2, m1]
        if p == l and vm in ring:
            i = ring.index(vm)
            ring[i:i + 1] = [m1, m2]
        new.append((r, p, ring))
    rings[:] = new
    Xl.extend([mid + delta * nrm, mid - delta * nrm])
    anl.extend([mid + delta * nrm, mid - delta * nrm])  # new vertices are anchored where they are created
    return set(ids)


def op_zip(rings, Xl, anl, prob, X, ri, j, fwd, bwd):
    """Retract an arm of part A at its tip vertex: ring ri of A runs ... bwd[-1] .. bwd[0] = J = fwd[0] .. fwd[-1]
    ...; the tip between the two ends a- = bwd[-1] and a+ = fwd[-1] goes to the neighbors. With one neighbor X on
    both sides (tip inside X) the tip is cut off by the chord a- a+. At a junction (A, F, B) a new vertex J' at
    the middle of the chord becomes the end of a new F|B border J J'."""
    r, pA, ring = rings[ri]
    ring = list(ring)
    owner = prob.owner
    F = owner.get((fwd[1], fwd[0]), WATER)
    B = owner.get((bwd[0], bwd[1]), WATER)
    am, ap = bwd[-1], fwd[-1]
    tip = list(bwd[::-1]) + list(fwd[1:])  # a- .. J .. a+ in ring order
    st = _find_run(ring, tip[0], tip)
    if st is None:
        return None
    rot = ring[st:] + ring[:st]
    if F == B:
        if F == WATER:
            return None
        newA = [am, ap] + rot[len(tip):]
        jn = None
    else:
        jn = len(Xl)
        newA = [am, jn, ap] + rot[len(tip):]
    out = []
    for k, (rr, p, rg) in enumerate(rings):
        rg = list(rg)
        if k == ri:
            rg = newA
        elif F == B and p == F:
            run = tip[::-1]
            s2 = _find_run(rg, run[0], run)
            if s2 is None:
                return None
            rot2 = rg[s2:] + rg[:s2]
            rg = [ap, am] + rot2[len(run):]
        elif F != B and p == F:
            run = list(fwd[::-1])  # a+ .. J
            s2 = _find_run(rg, run[0], run)
            if s2 is None:
                return None
            rot2 = rg[s2:] + rg[:s2]
            rg = [ap, jn, j] + rot2[len(run):]
        elif F != B and p == B:
            run = list(bwd)  # J .. a-
            s2 = _find_run(rg, run[0], run)
            if s2 is None:
                return None
            rot2 = rg[s2:] + rg[:s2]
            rg = [j, jn, am] + rot2[len(run):]
        out.append((rr, p, rg))
    rings[:] = out
    if jn is not None:
        Xl.append(0.5 * (X[am] + X[ap]))
        anl.append(0.5 * (X[am] + X[ap]))
        anl[j] = np.asarray(X[j]).copy()  # the old tip junction no longer pulls back toward the arm
    return set(tip)


def zip_parts(prob, pA, J, fwd, bwd):
    return {pA} | {x for x in (prob.owner.get((fwd[1], fwd[0]), WATER), prob.owner.get((bwd[0], bwd[1]), WATER))
                   if x != WATER}


def find_tips(prob, X, rho_max, ell_rel):
    """Arm tips: vertices where a part's boundary folds back. rho = |p(s + l) - p(s - l)| / l, with p(s) the point
    at boundary arc length s and l = ell_rel * sqrt(region target), is small at the tip of an arm narrower than
    rho * l and about 1.7 at a 120 degree corner. Returns [(ring index, J, fwd ids, bwd ids, rho)]."""
    m = prob.mesh
    deg = defaultdict(int)
    for v, ph in prob.phases.items():
        deg[v] = len(ph)
    out = []
    shared_parts = set(prob.ep[prob.shared])
    for ri, (r, p, ids) in enumerate(m.rings):
        if p not in shared_parts:
            continue
        P = X[ids]
        if ST._signed_area(P) <= 0:
            continue
        seg = np.linalg.norm(np.roll(P, -1, axis=0) - P, axis=1)
        sc = np.concatenate([[0], np.cumsum(seg)])
        per = sc[-1]
        Pc = np.vstack([P, P[:1]])

        def at(q):
            q = np.mod(q, per)
            return np.column_stack([np.interp(q, sc, Pc[:, 0]), np.interp(q, sc, Pc[:, 1])])

        n = len(ids)
        seenJ = set()
        for ell in ell_rel * np.sqrt(prob.Tr[r]) * np.array([1.0, 0.7, 0.5]):
          if per < 4 * ell:
            continue
          rho = np.linalg.norm(at(sc[:-1] + ell) - at(sc[:-1] - ell), axis=1) / ell
          for i in np.where(rho < rho_max)[0]:
              # local minimum within +-l/2
              w = np.abs(((sc[:-1] - sc[i] + per / 2) % per) - per / 2) < ell / 2
              if rho[i] > rho[w].min():
                  continue
              # snap to a junction within l/4
              cand = [k for k in np.where(np.abs(((sc[:-1] - sc[i] + per / 2) % per) - per / 2) < ell / 4)[0]
                      if deg[ids[k]] >= 3]
              if cand:
                  i = min(cand, key=lambda k: abs(((sc[k] - sc[i] + per / 2) % per) - per / 2))
              J = int(ids[i])
              if deg[J] > 3:
                  continue
              # walk l/2 each way, stopping before another junction
              fwd, bwd = [J], [J]
              stops = []
              for lst, stp in ((fwd, 1), (bwd, -1)):
                  k, L = i, 0.0
                  stop = None
                  while True:
                      k2 = (k + stp) % n
                      L += np.linalg.norm(X[ids[k2]] - X[ids[k]])
                      if deg[ids[k2]] >= 3:
                          stop = int(ids[k2])
                          break
                      if L > ell / 2 or len(lst) > n // 3:
                          break
                      lst.append(int(ids[k2]))
                      k = k2
                  stops.append(stop)
              if J not in seenJ:
                  seenJ.add(J)
                  out.append((ri, J, fwd, bwd, float(rho[i]), stops))
    return out


def rings_valid(rings, X, n_regions, parts=None):
    """Validity of the polygons of ``parts`` (all if None) and no overlap among them."""
    polys = {}
    for r, p, ids in rings:
        if parts is not None and p not in parts:
            continue
        if len(ids) < 3:
            return False
        polys.setdefault((r, p), []).append(X[ids])
    geoms = []
    for (r, p), rs in polys.items():
        ext = [c for c in rs if ST._signed_area(c) > 0]
        holes = [c for c in rs if ST._signed_area(c) <= 0]
        if len(ext) != 1:
            return False
        g = shapely.Polygon(ext[0], holes)
        if not g.is_valid:
            return False
        geoms.append(g)
    g = np.asarray(geoms, dtype=object)
    tree = shapely.STRtree(g)
    i, j = tree.query(g, predicate="intersects")
    k = i < j
    if k.any():
        ov = shapely.area(shapely.intersection(g[i[k]], g[j[k]]))
        if np.any(ov > 1e-9 * np.mean(shapely.area(g))):
            return False
    return True


# ----------------------------------------------------------------------------- driver
def run(geoms, values, lam=1.0, s=0.3, mu=30.0, eps_rel=0.05, allow_split=False, spike=None, ell_rel=0.5,
        max_rounds=80, max_iter=600, zip_iter=120, island_gap_rel=0.02, verbose=False, form="foam", slide=True,
        stop_frac=2e-3, max_zips=12, spacing_rel=1 / 20, jitter=0.0, seed=0, solver=None, fast=(), stall_stop=False,
        coast_metric=0.0, fmin=1.0, contact_metric=0.0, thin_inner=1):
    """spike: release threshold rho_max of the thinness gate (None: off)."""
    t_start = time.perf_counter()
    timers = defaultdict(float)
    m0 = ST.build_mesh(list(geoms), spacing_rel=spacing_rel)
    X_orig = m0.X.copy()
    if jitter:  # harmless perturbation for reference: vertices moved by jitter * spacing, anchors unchanged
        m0.X = m0.X + jitter * m0.info["spacing"] * np.random.default_rng(seed).standard_normal(m0.X.shape)
    m0.orig_other = None
    if m0.passengers:  # per region: all other regions, to cap the water gap of its islands at the input distance
        ga = np.asarray(list(geoms), dtype=object)
        allu = shapely.union_all(ga)
        m0.orig_other = {r: allu.difference(ga[r].buffer(0)) for r in {p[0] for p in m0.passengers}}
    timers["mesh"] += time.perf_counter() - t_start
    mesh = m0
    anchor = X_orig.copy()
    coast = m0.outline.copy()
    wv = np.ones(len(m0.X))
    if thin_inner > 1:
        mesh, used, wfull = thin_shared_arcs(m0, thin_inner)
        anchor, coast, wv = X_orig[used], m0.outline[used], wfull[used]
    curve = None
    if slide:
        use = defaultdict(int)
        for _, _, ids in m0.rings:
            for a, b in zip(ids, np.roll(ids, -1)):
                use[(min(a, b), max(a, b))] += 1
        e = np.array([k for k, c in use.items() if c == 1])
        A, B = X_orig[e[:, 0]], X_orig[e[:, 1]]
        curve = (shapely.STRtree(shapely.linestrings(np.stack([A, B], axis=1))), A, B)
    kw = dict(lam=lam, s=s, mu=mu, eps_rel=eps_rel, allow_split=allow_split, form=form, curve=curve)
    log = []
    protected = set()
    total_it = 0
    zipped = False
    rnd = 0
    zips = defaultdict(int)  # zips per region; a region whose arm keeps growing back stops being zipped
    idle = 0
    flips = set()
    for rnd in range(max_rounds):
        prob = Problem(mesh, values, anchor, coast, protected=protected, **kw)
        prob.fast = set(fast)
        prob.wv = wv
        prob.extra = coast_metric * prob.w_out / prob.Av
        prob.fmin = fmin
        prob.kc = contact_metric
        prob.robust = stall_stop
        X, st = solve(prob, max_iter=zip_iter if zipped else max_iter, timers=timers, stop_frac=stop_frac,
                      **(solver or {}))
        total_it += st["iterations"]
        t0 = time.perf_counter()
        pr_ = mesh.part_region
        ops = [("t1", int(a), None) for a in st["events"]]
        tips = []
        if spike is not None and not ops:
            tips = find_tips(prob, X, spike, ell_rel)
            for ri, J, fwd, bwd, rho, stops in tips:
                # a border from the tip to a junction within the zip length is released (if allowed) ...
                rel = None
                for lst, q in zip((fwd, bwd), stops):
                    if q is None:
                        continue
                    ai = next((a for a, ids in enumerate(mesh.arcs) if {int(ids[0]), int(ids[-1])} == {J, q}
                               and len(ids) <= len(lst) + 1), None)
                    if ai is not None and prob.releasable[ai]:
                        rel = ai
                        break
                z = (ri, J, fwd, bwd, rho) if len(fwd) > 1 and len(bwd) > 1 else None
                if rel is not None:
                    ops.append(("t1", rel, z))
                elif z is not None and zips[int(mesh.rings[ri][0])] < max_zips:  # ... otherwise the tip is zipped
                    ops.append(("zip", z))
        if verbose:
            hh = np.array(st["energy"])
            print("   E", np.round((hh[[0, len(hh) // 4, len(hh) // 2, 3 * len(hh) // 4, -1]] - hh[-1]) / max(hh[0] - hh[-1], 1e-300), 4))
            cst = prob.w_out > 0
            jn = np.array([len(prob.phases[v]) >= 3 for v in range(prob.n)])
            for nm, k in (("coast", cst & ~jn), ("junction", jn), ("inner", ~cst & ~jn)):
                print(f"    {nm:8s} n {k.sum():5d} path {st['path_v'][k].mean():.2f} net {st['net_v'][k].mean():.2f} "
                      f"path p95 {np.percentile(st['path_v'][k], 95) if k.any() else 0:.2f}")
            print(f"  round {rnd}: unreached {st['unreached_parts']}, path/h mean {st['path']:.2f} p95 {st['path95']:.2f}, net/h mean {st['net']:.2f} "
                  f"p95 {st['net95']:.2f}; it {st['iterations']} rej {st['rejected']} {st['reasons']} ops "
                  f"{[o[0] for o in ops]}", flush=True)
        if not ops:
            break
        rings = [(r, p, [int(v) for v in ids]) for r, p, ids in mesh.rings]
        Xl, anl = list(X), list(anchor)
        co = list(coast)
        wl = list(wv)
        touched = set()
        done_any = False
        ops2 = []
        for o in ops:
            ops2.append(o)
        while ops2:
            o = ops2.pop(0)
            kind, arg = o[0], o[1]
            trial_r, trial_X, trial_a = list(rings), list(Xl), list(anl)
            if kind == "t1":
                ai = arg
                if prob.kind[ai] is None:
                    continue
                ids = set(int(v) for v in mesh.arcs[ai])
                if ids & touched:
                    continue
                pL, pR, k, l = prob.kind[ai]
                rec = dict(round=rnd, op="t1", parted=(int(pr_[pL]), int(pr_[pR])),
                           joined=tuple(int(pr_[x]) if x != WATER else WATER for x in (k, l)))
                pk, jk = frozenset(rec["parted"]), frozenset(rec["joined"])
                if stall_stop and (jk, pk) in flips:  # would undo an earlier exchange: keep the border instead
                    protected.add(prob.arc_key(ai))
                    continue
                delta = 0.5 * prob.eps[ai]
                res = None
                for _ in range(4):
                    trial_r, trial_X, trial_a = list(rings), list(Xl), list(anl)
                    res = op_t1(trial_r, trial_X, trial_a, prob, X, ai, delta)
                    if res is not None and rings_valid(trial_r, np.asarray(trial_X), mesh.n_regions,
                                                       {x for x in prob.kind[ai] if x != WATER}):
                        break
                    res = None
                    delta *= 0.4
                if res is None:
                    if o[2] is not None and (not stall_stop or zips[int(mesh.rings[o[2][0]][0])] < max_zips):
                        ops2.insert(0, ("zip", o[2]))  # gate release failed: retract the tip instead
                    else:
                        protected.add(prob.arc_key(ai))
            else:
                ri, J, fwd, bwd, rho = arg
                if (set(fwd) | set(bwd)) & touched:
                    continue
                rec = dict(round=rnd, op="zip", region=int(mesh.rings[ri][0]), rho=rho, xy=tuple(np.round(X[J] / 1e5, 1)),
                           n=(len(fwd), len(bwd)))
                res = None
                nf, nb = len(fwd), len(bwd)
                while res is None and min(nf, nb) >= 2:
                    trial_r, trial_X, trial_a = list(rings), list(Xl), list(anl)
                    res = op_zip(trial_r, trial_X, trial_a, prob, X, ri, J, fwd[:nf], bwd[:nb])
                    if res is not None and not rings_valid(trial_r, np.asarray(trial_X), mesh.n_regions,
                                                           zip_parts(prob, mesh.rings[ri][1], J, fwd, bwd)):
                        res = None
                    nf, nb = (nf + 1) // 2 if nf > 2 else 1, (nb + 1) // 2 if nb > 2 else 1
            rec["ok"] = res is not None
            if kind == "t1" and res is not None:
                flips.add((pk, jk))
            log.append(rec)
            if kind == "zip":
                zips[rec["region"]] += 1 if res is not None else 4  # failed attempts use up the budget faster
            if res is None:
                continue
            touched |= res
            # vertices next to the touched ones are also off limits for this round
            rings, Xl, anl = trial_r, trial_X, trial_a
            co.extend([False] * (len(Xl) - len(co)))
            wl.extend([1.0] * (len(Xl) - len(wl)))
            done_any = True
        if done_any:
            mesh, used = mesh_from_rings(np.asarray(Xl), [(r, p, np.array(ids)) for r, p, ids in rings],
                                         mesh.n_regions, mesh.info["spacing"], m0.passengers)
            anchor, coast, wv = np.asarray(anl)[used], np.asarray(co)[used], np.asarray(wl)[used]
            X = mesh.X
        else:
            mesh = ST.Mesh(X, mesh.rings, mesh.n_regions, mesh.n_parts, mesh.part_region, mesh.arcs, mesh.outline,
                           mesh.info, mesh.passengers)
        zipped = any(o[0] == "zip" for o in ops) and done_any
        idle = 0 if done_any else idle + 1
        if stall_stop and idle >= 2:  # two rounds in a row without a successful surgery: nothing changes any more
            break
        timers["surgery"] += time.perf_counter() - t0
    if zipped:  # the last round ended right after a surgery: relax once more
        prob = Problem(mesh, values, anchor, coast, protected=protected, **kw)
        prob.fast = set(fast)
        prob.wv = wv
        prob.extra = coast_metric * prob.w_out / prob.Av
        prob.fmin = fmin
        prob.kc = contact_metric
        prob.robust = stall_stop
        X, st = solve(prob, max_iter=max_iter, timers=timers, stop_frac=stop_frac, **(solver or {}))
        total_it += st["iterations"]
    t0 = time.perf_counter()
    out = geometries(mesh, X, anchor, m0, island_gap_rel)
    timers["islands"] += time.perf_counter() - t0
    eA = np.abs(prob.part_area(X) / prob.Tp - 1)
    tr = prob.Tr[mesh.part_region]
    eT = np.abs(np.bincount(mesh.part_region, prob.part_area(X), minlength=mesh.n_regions) / prob.Tr - 1)
    extra = dict(mesh_err_Tp=float(eA.max()), mesh_err_Tr=float(eT.max()), n_err_Tr=int((eT > 0.01).sum()))
    stats = dict(extra=extra, seconds=time.perf_counter() - t_start, rounds=rnd + 1, iterations=total_it, events=log,
                 timers=dict(timers), crossings=prob.crossings(X), n_vertices=len(X))
    return out, stats


def thin_shared_arcs(m0, k):
    """Keep every k-th inner vertex of the borders between two regions (outline arcs are unchanged). Arcs whose
    thinned chords would cross another chord keep all their vertices. Returns (mesh, old ids of its vertices)."""
    X = m0.X
    drop = set()
    w = np.ones(len(X))
    for ids in m0.arcs:
        inner = ids[1:-1]
        if len(inner) < 2 * k or m0.outline[inner].any():
            continue
        keep = np.zeros(len(inner), bool)
        keep[::k] = True
        keep[-1] = True
        drop.update(int(v) for v in inner[~keep])
        w[inner[keep]] = len(inner) / keep.sum()
    for _ in range(5):
        rings = [(r, p, np.array([v for v in ids if v not in drop])) for r, p, ids in m0.rings]
        a = np.concatenate([ids for _, _, ids in rings])
        b = np.concatenate([np.roll(ids, -1) for _, _, ids in rings])
        segs = shapely.linestrings(np.stack([X[a], X[b]], axis=1))
        pr = shapely.STRtree(segs).query(segs, predicate="crosses")
        if pr.shape[1] == 0:
            break
        bad = set(a[pr.ravel()]) | set(b[pr.ravel()])
        for ids in m0.arcs:  # restore the arcs of crossing chords
            if bad & set(int(v) for v in ids):
                drop -= set(int(v) for v in ids)
                w[ids] = 1.0
    return (*mesh_from_rings(X, rings, m0.n_regions, m0.info["spacing"], m0.passengers), w)


def geometries(mesh, X, anchor, m0, gap_rel):
    """Polygons of the mesh, plus the small islands placed rigidly: each island moves with the displacement of
    the mesh vertex whose anchor is nearest, then is pushed out of the land and other islands until a water gap
    of gap_rel * sqrt(mean region area) remains."""
    parts = {}
    for r, p, ids in mesh.rings:
        parts.setdefault((r, p), []).append(X[ids])
    regions = [[] for _ in range(mesh.n_regions)]
    for (r, p), rs in parts.items():
        ext = [c for c in rs if ST._signed_area(c) > 0]
        holes = [c for c in rs if ST._signed_area(c) <= 0]
        regions[r].append(shapely.Polygon(ext[0], holes))
    if m0.passengers:
        A = sum(p.area for g in regions for p in g)
        gap = gap_rel * np.sqrt(A / mesh.n_regions)
        placed, pb, pr_ = [], [], []
        land_parts = np.asarray([p for g in regions for p in g], dtype=object)
        land_reg = np.asarray([r for r, g in enumerate(regions) for _ in g])
        ltree = shapely.STRtree(land_parts)
        # distance of each island to other regions in the input, to cap the gap
        for r, poly, _ in sorted(m0.passengers, key=lambda t: -t[1].area):
            c = np.asarray(poly.representative_point().coords)[0]
            v = int(np.argmin(np.sum((anchor - c) ** 2, axis=1)))
            dx, dy = X[v] - anchor[v]
            q = shapely.affinity.translate(poly, dx, dy)
            g_r = gap
            if m0.orig_other is not None:
                g_r = min(gap, float(shapely.distance(poly, m0.orig_other[r])))
            for _ in range(60):
                x0, y0, x1, y1 = q.bounds
                box = shapely.box(x0 - 2 * gap, y0 - 2 * gap, x1 + 2 * gap, y1 + 2 * gap)
                k = ltree.query(box)
                other = [land_parts[i] for i in k if land_reg[i] != r]
                same = [land_parts[i] for i in k if land_reg[i] == r]
                if pb:
                    B = np.asarray(pb)
                    k = np.where((B[:, 0] < x1 + 2 * gap) & (B[:, 2] > x0 - 2 * gap) & (B[:, 1] < y1 + 2 * gap)
                                 & (B[:, 3] > y0 - 2 * gap))[0]
                    other += [placed[i] for i in k if pr_[i] != r]
                    same += [placed[i] for i in k if pr_[i] == r]
                bad = None
                if other:  # unions are built only when there is a conflict
                    d = shapely.distance(q, np.asarray(other, dtype=object)).min()
                    if d < g_r or (g_r == 0 and d == 0 and shapely.area(shapely.intersection(q, np.asarray(other, dtype=object))).max() > 0):
                        o = np.asarray(other, dtype=object)
                        bad, dist, need = shapely.union_all(o[shapely.distance(q, o) < g_r + gap]), d, g_r
                if bad is None and same:
                    if shapely.area(shapely.intersection(q, np.asarray(same, dtype=object))).max() > 0:
                        o = np.asarray(same, dtype=object)
                        bad, dist, need = shapely.union_all(o[shapely.intersects(q, o)]), 0.0, 0.0
                if bad is None:
                    break
                if dist > 0:  # move straight away from the nearest obstacle point
                    a_, b_ = shapely.ops.nearest_points(q, bad)
                    vec = np.array([a_.x - b_.x, a_.y - b_.y])
                    step = need - dist + 0.05 * gap
                else:  # overlapping: away from the nearest boundary point of the obstacles, from the centroid
                    a_, b_ = shapely.ops.nearest_points(q.centroid, bad.boundary)
                    vec = np.array([a_.x - b_.x, a_.y - b_.y]) * (-1 if bad.contains(q.centroid) else 1)
                    step = np.linalg.norm(vec) + need + 0.1 * np.sqrt(poly.area)
                nv = np.linalg.norm(vec)
                vec = vec / nv if nv > 0 else np.array([1.0, 0.0])
                q = shapely.affinity.translate(q, *(vec * step))
            placed.append(q)
            pb.append(q.bounds)
            pr_.append(r)
            regions[r].append(q)
    out = []
    for g in regions:
        u = g[0] if len(g) == 1 else shapely.MultiPolygon(g)
        out.append(u if u.is_valid else shapely.make_valid(u))
    return out


import shapely.ops  # noqa: E402
