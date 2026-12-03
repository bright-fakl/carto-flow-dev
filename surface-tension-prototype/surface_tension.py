"""Surface tension post-pass for a contiguous cartogram (prototype).

The finished cartogram is turned into a planar mesh whose vertices are shared by all
regions that meet there (arcs between junctions, resampled to a uniform spacing). The
vertex positions then minimize

    E = (1 - s) * E_anchor + s * E_compact + outline_weight * E_outline + barriers

subject to one exact area constraint per polygon part (target area = data share of the
total area). E_compact is the mean over regions of P^2 / (4 pi T): 1 for a disk.
E_anchor is the mean squared vertex displacement from the starting cartogram, measured
in units of the local region area. Both are scale and resolution independent, so one
strength ``s`` in [0, 1] means the same on every map. Topology is kept because the mesh
connectivity never changes and every step that would let two edges cross, or let a
border (arc) shrink below a minimum length, is rejected.
"""

import time
from dataclasses import dataclass, field

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla
import shapely
import shapely.affinity


# ----------------------------------------------------------------------------- mesh
@dataclass
class Mesh:
    X: np.ndarray  # (n, 2) vertex positions
    rings: list  # list of (region, part, vertex id array); exterior CCW, holes CW
    n_regions: int
    n_parts: int
    part_region: np.ndarray  # (n_parts,) region of each part; -1 for an empty-space hole
    arcs: list  # list of vertex id arrays (junction to junction, closed loops repeat start)
    outline: np.ndarray  # bool (n,) vertex lies on an edge used by one ring only
    info: dict = field(default_factory=dict)
    passengers: list = field(default_factory=list)  # (region, polygon, nearest vertex)


def _parts(g):
    return list(getattr(g, "geoms", [g]))


def build_mesh(geoms, spacing_rel=1 / 20, min_ring_vertices=24, snap_rel=1e-7, min_island_frac=0.01):
    """Planar mesh of a polygon coverage with arcs resampled to a uniform spacing."""
    geoms = [shapely.orient_polygons(g) for g in geoms]
    xmin, ymin, xmax, ymax = shapely.total_bounds(geoms)
    snap = snap_rel * max(xmax - xmin, ymax - ymin)
    raw = []  # (region, part, is_hole, coords)
    part = 0
    for r, g in enumerate(geoms):
        for p in _parts(g):
            raw.append((r, part, False, np.asarray(p.exterior.coords)[:-1]))
            for h in p.interiors:
                raw.append((r, part, True, np.asarray(h.coords)[:-1]))
            part += 1
    n_parts = part
    allc = np.concatenate([c for *_, c in raw])
    keys = np.round(allc / snap).astype(np.int64)
    uniq, inv = np.unique(keys, axis=0, return_inverse=True)
    inv = inv.ravel()
    pos = np.zeros((len(uniq), 2))
    np.add.at(pos, inv, allc)
    pos /= np.bincount(inv, minlength=len(uniq))[:, None]
    rings0, k = [], 0
    for r, p, hole, c in raw:
        ids = inv[k : k + len(c)]
        k += len(c)
        ids = _clean_ring(ids)
        if len(ids) >= 3 and abs(_signed_area(pos[ids])) > 0:  # rings that collapse under snapping are dropped
            rings0.append((r, p, ids))

    rings0 = _split_t_junctions(rings0, pos, 2 * snap)

    # undirected edge use counts
    from collections import defaultdict

    def counts(rr):
        u = defaultdict(int)
        for _, _, ids in rr:
            for a, b in zip(ids, np.roll(ids, -1)):
                u[(min(a, b), max(a, b))] += 1
        return u

    # small isolated parts (islands sharing no border) ride along as rigid passengers
    use = counts(rings0)
    part_rings = defaultdict(list)
    for i, (r, p, ids) in enumerate(rings0):
        part_rings[p].append(i)
    region_area = np.array([g.area for g in geoms])
    passengers = []  # (region, polygon)
    drop = set()
    pi = 0
    for r, g in enumerate(geoms):
        for poly in _parts(g):
            isolated = all(
                use[(min(a, b), max(a, b))] == 1
                for i in part_rings[pi]
                for a, b in zip(rings0[i][2], np.roll(rings0[i][2], -1))
            )
            if isolated and poly.area < min_island_frac * region_area[r]:
                passengers.append((r, poly))
                drop.update(part_rings[pi])
            pi += 1
    # renumber remaining parts
    keep_parts = sorted({p for i, (r, p, ids) in enumerate(rings0) if i not in drop})
    pmap = {p: k for k, p in enumerate(keep_parts)}
    rings0 = [(r, pmap[p], ids) for i, (r, p, ids) in enumerate(rings0) if i not in drop]
    n_parts = len(keep_parts)

    use = defaultdict(int)
    adj = defaultdict(set)
    for _, _, ids in rings0:
        for a, b in zip(ids, np.roll(ids, -1)):
            use[(min(a, b), max(a, b))] += 1
            adj[a].add(b)
            adj[b].add(a)
    n_single = sum(1 for v in use.values() if v == 1)
    n_bad = sum(1 for v in use.values() if v > 2)
    deg = {v: len(s) for v, s in adj.items()}
    junction = {v for v, d in deg.items() if d != 2}

    # arcs: walk from junctions, then remaining closed loops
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
                arcs.append(walk(j, b))
    loopstart = set()
    for _, _, ids in rings0:
        for a, b in zip(ids, np.roll(ids, -1)):
            if (min(a, b), max(a, b)) not in seen:
                s = min(ids)  # deterministic start shared by both rings of a loop
                loopstart.add(s)
                nb = sorted(adj[s])[0]
                arcs.append(walk_loop(s, nb, adj, seen))
                break
    nodes = junction | loopstart
    lookup = {}
    for i, a in enumerate(arcs):
        lookup[(a[0], a[1])] = (i, True)
        lookup[(a[-1], a[-2])] = (i, False)

    # per ring spacing; per arc spacing = min over rings that use it
    total_area = sum(shapely.area(geoms))
    h_glob = spacing_rel * np.sqrt(total_area / len(geoms))
    arc_h = np.full(len(arcs), h_glob)
    ring_arcs = []
    for r, p, ids in rings0:
        ids = list(ids)
        start = next(i for i, v in enumerate(ids) if v in nodes)
        ids = ids[start:] + ids[:start]
        ids.append(ids[0])
        seq, i = [], 0
        while i < len(ids) - 1:
            ai, fwd = lookup[(ids[i], ids[i + 1])]
            seq.append((ai, fwd))
            i += len(arcs[ai]) - 1
        perim = np.sum(np.linalg.norm(np.diff(pos[ids], axis=0), axis=1))
        for ai, _ in seq:
            arc_h[ai] = min(arc_h[ai], perim / min_ring_vertices)
        ring_arcs.append((r, p, seq))

    # resample; arcs whose chords cross another chord are refined until none do
    node_ids = sorted(nodes)
    node_new = {v: k for k, v in enumerate(node_ids)}
    n_refine = 0
    for _ in range(12):
        X = [pos[v] for v in node_ids]
        arc_new = []
        seg_arc = []
        for ai, a in enumerate(arcs):
            P = pos[a]
            seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
            s = np.concatenate([[0], np.cumsum(seg)])
            L = s[-1]
            closed = a[0] == a[-1]
            n = max(int(np.ceil(L / max(arc_h[ai], 1e-12 * h_glob))), 8 if closed else 2)
            if n >= len(a) - 1:  # never coarser than needed: keep the source vertices
                mid = P[1:-1]
            else:
                t = np.linspace(0, L, n + 1)[1:-1]
                mid = np.column_stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])])
            ids = [node_new[a[0]]] + list(range(len(X), len(X) + len(mid))) + [node_new[a[-1]]]
            X.extend(mid)
            arc_new.append(np.array(ids))
            seg_arc.extend([ai] * (len(ids) - 1))
        X = np.array(X)
        A = np.concatenate([ids[:-1] for ids in arc_new])
        B = np.concatenate([ids[1:] for ids in arc_new])
        segs = shapely.linestrings(np.stack([X[A], X[B]], axis=1))
        pr = shapely.STRtree(segs).query(segs, predicate="crosses")
        if pr.shape[1] == 0:
            break
        bad = np.unique(np.asarray(seg_arc)[pr.ravel()])
        arc_h[bad] *= 0.5
        n_refine += 1
    rings = []
    for r, p, seq in ring_arcs:
        ids = []
        for ai, fwd in seq:
            a = arc_new[ai] if fwd else arc_new[ai][::-1]
            ids.extend(a[:-1])
        rings.append((r, p, np.array(ids)))

    # outline vertices: on edges used once
    cnt = defaultdict(int)
    for _, _, ids in rings:
        for a, b in zip(ids, np.roll(ids, -1)):
            cnt[(min(a, b), max(a, b))] += 1
    outline = np.zeros(len(X), bool)
    for (a, b), c in cnt.items():
        if c == 1:
            outline[a] = outline[b] = True
    part_region = np.zeros(n_parts, int)
    for r, p, _ in rings:
        part_region[p] = r
    info = dict(
        n_vertices=len(X),
        n_arcs=len(arcs),
        n_junctions=len(junction),
        single_use_edges_in=n_single,
        edges_used_3plus=n_bad,
        spacing=h_glob,
        refinements=n_refine,
        passengers=len(passengers),
    )
    pas = []
    for r, poly in passengers:
        c = np.asarray(poly.representative_point().coords)[0]
        pas.append((r, poly, int(np.argmin(np.sum((X - c) ** 2, axis=1)))))
    return Mesh(X, rings, len(geoms), n_parts, part_region, arc_new, outline, info, pas)


def _clean_ring(ids):
    """Drop repeated vertices and back-and-forth spikes (a, b, a) left by snapping."""
    ids = list(ids)
    changed = True
    while changed and len(ids) > 3:
        changed = False
        n = len(ids)
        for k in range(n):
            if ids[k] == ids[(k + 1) % n]:
                del ids[(k + 1) % n]
                changed = True
                break
            if ids[k] == ids[(k + 2) % n]:
                for j in sorted({(k + 1) % n, (k + 2) % n}, reverse=True):
                    del ids[j]
                changed = True
                break
    return np.array(ids)


def _split_t_junctions(rings0, pos, tol):
    """Insert a vertex into every segment that has another ring's vertex lying on it."""
    ra, rb, rk = [], [], []
    for i, (_, _, ids) in enumerate(rings0):
        ra.append(ids)
        rb.append(np.roll(ids, -1))
        rk.append(np.column_stack([np.full(len(ids), i), np.arange(len(ids))]))
    ra, rb, rk = np.concatenate(ra), np.concatenate(rb), np.concatenate(rk)
    segs = shapely.linestrings(np.stack([pos[ra], pos[rb]], axis=1))
    pts = shapely.points(pos)
    pi, si = shapely.STRtree(segs).query(pts, predicate="dwithin", distance=tol)
    keep = (ra[si] != pi) & (rb[si] != pi)
    # only vertices of another region count (a ring touching itself is left alone)
    vreg = {}
    for r, _, ids in rings0:
        for v in ids:
            vreg.setdefault(v, set()).add(r)
    seg_reg = np.array([rings0[i][0] for i in rk[:, 0]])
    keep &= np.array([bool(vreg.get(p_, set()) - {seg_reg[s_]}) for p_, s_ in zip(pi, si)], dtype=bool)
    pi, si = pi[keep], si[keep]
    if len(pi) == 0:
        return rings0
    ins = {}
    for p_, s_ in zip(pi, si):
        a, b = pos[ra[s_]], pos[rb[s_]]
        t = np.dot(pos[p_] - a, b - a) / np.dot(b - a, b - a)
        if 0 < t < 1:
            ins.setdefault(tuple(rk[s_]), []).append((t, p_))
    out = []
    for i, (r, p, ids) in enumerate(rings0):
        new = []
        have = set(ids)
        for k, v in enumerate(ids):
            new.append(v)
            for _, q in sorted(ins.get((i, k), [])):
                if q not in have:
                    new.append(q)
                    have.add(q)
        out.append((r, p, np.array(new)))
    return out


def _pt_seg(p, a, b):
    ab = b - a
    t = np.clip(np.sum((p - a) * ab, axis=1) / np.maximum(np.sum(ab * ab, axis=1), 1e-300), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)


def walk_loop(s, b, adj, seen):
    path = [s, b]
    seen.add((min(s, b), max(s, b)))
    while path[-1] != s:
        u, v = path[-2], path[-1]
        w = next(x for x in adj[v] if x != u)
        seen.add((min(v, w), max(v, w)))
        path.append(w)
    return path


def mesh_geometries(mesh, X=None):
    X = mesh.X if X is None else X
    parts = {}
    for r, p, ids in mesh.rings:
        parts.setdefault((r, p), []).append(X[ids])
    regions = [[] for _ in range(mesh.n_regions)]
    for (r, p), rs in parts.items():
        ext = [c for c in rs if _signed_area(c) > 0]
        holes = [c for c in rs if _signed_area(c) <= 0]
        regions[r].append(shapely.Polygon(ext[0], holes))
    if mesh.passengers:
        body = shapely.union_all([p for g in regions for p in g])
        for r, poly, v in mesh.passengers:
            dx, dy = X[v] - mesh.X[v]
            q = shapely.affinity.translate(poly, dx, dy).difference(body)
            regions[r].extend(p for p in _parts(q) if isinstance(p, shapely.Polygon) and p.area > 0)
        out = []
        for g in regions:
            u = shapely.union_all(g) if len(g) > 1 else g[0]
            out.append(u if u.is_valid else shapely.make_valid(u))
        return out
    return [g[0] if len(g) == 1 else shapely.MultiPolygon(g) for g in regions]


def _signed_area(c):
    x, y = c[:, 0], c[:, 1]
    return 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


# ----------------------------------------------------------------------------- solver
class Problem:
    def __init__(self, mesh, values, outline="pull", gamma=1.0):
        self.gamma = gamma
        self.mesh = mesh
        X0 = mesh.X.copy()
        self.X0 = X0
        n = len(X0)
        ei, ej, ep = [], [], []
        for r, p, ids in mesh.rings:
            ei.append(ids)
            ej.append(np.roll(ids, -1))
            ep.append(np.full(len(ids), p))
        self.ei, self.ej, self.ep = map(np.concatenate, (ei, ej, ep))
        a = np.minimum(self.ei, self.ej)
        b = np.maximum(self.ei, self.ej)
        und = np.unique(np.column_stack([a, b]), axis=0)
        self.ua, self.ub = und[:, 0], und[:, 1]
        self.n = n
        # targets
        A0p = self.part_area(X0)
        A0r = np.bincount(mesh.part_region, A0p, minlength=mesh.n_regions)
        v = np.asarray(values, float)
        pa = np.zeros(mesh.n_regions)
        for r, poly, _ in mesh.passengers:
            pa[r] += poly.area
        Tr = v / v.sum() * (A0r.sum() + pa.sum())  # region target, passengers included
        self.Tr = Tr
        Tm = np.maximum(Tr - pa, 0.05 * Tr)  # the passengers keep their own area
        self.Tp = Tm[mesh.part_region] * A0p / A0r[mesh.part_region]
        self.A0p = A0p
        # local area scale per vertex: mean target of incident regions
        acc = np.zeros(n)
        c = np.zeros(n)
        np.add.at(acc, self.ei, Tr[mesh.part_region[self.ep]])
        np.add.at(c, self.ei, 1)
        self.Av = acc / c
        self.mask = np.ones(n)
        if outline == "fixed":
            # the outline of the mainland is held; islands (parts that share no border) stay free
            fixed = mesh.outline.copy()
            interior = np.zeros(mesh.n_parts, bool)
            np.logical_or.at(interior, self.ep, ~mesh.outline[self.ei])
            for r, p, ids in mesh.rings:
                if not interior[p]:
                    fixed[ids] = False
            self.mask[fixed] = 0
            # parts that are almost all outline (e.g. a coastal strip) cannot change area: they keep theirs, and
            # the region's other parts take up the difference
            nfree = np.bincount(self.ep, self.mask[self.ei], minlength=mesh.n_parts)
            nall = np.bincount(self.ep, minlength=mesh.n_parts)
            rigid = nfree < 0.25 * nall
            for r in range(mesh.n_regions):
                parts = np.where(mesh.part_region == r)[0]
                rg, fl = parts[rigid[parts]], parts[~rigid[parts]]
                if len(rg) and len(fl):
                    want = self.Tp[parts].sum() - A0p[rg].sum()
                    self.Tp[fl] *= max(want, 0.05 * self.Tp[fl].sum()) / self.Tp[fl].sum()
                self.Tp[rg] = A0p[rg]
            self.rigid_parts = int(rigid.sum())
            for r, p_, ids in mesh.rings:
                if rigid[p_]:
                    self.mask[ids] = 0
            # a held outline fixes the total area of each connected group of parts it encloses, so the targets of
            # each group are rescaled to that area (the group-level error of the input cartogram remains)
            par = np.arange(mesh.n_parts)

            def find(x):
                while par[x] != x:
                    par[x] = par[par[x]]
                    x = par[x]
                return x

            owner = {}
            for r, p_, ids in mesh.rings:
                for v in ids:
                    q = owner.setdefault(v, p_)
                    a, b = find(q), find(p_)
                    if a != b:
                        par[a] = b
            comp = np.array([find(x) for x in range(mesh.n_parts)])
            held = np.zeros(mesh.n_parts, bool)
            np.logical_or.at(held, self.ep, self.mask[self.ei] == 0)
            for cpt in np.unique(comp):
                sel = comp == cpt
                if held[sel].any():
                    self.Tp[sel] *= A0p[sel].sum() / self.Tp[sel].sum()
        self.w_out = mesh.outline.astype(float) if outline == "pull" else np.zeros(n)
        # arc length floors
        self.arc_edges = []
        L0 = []
        for ids in mesh.arcs:
            L0.append(np.sum(np.linalg.norm(np.diff(X0[ids], axis=0), axis=1)))
        L0 = np.array(L0)
        scale = np.array([np.sqrt(self.Av[ids].mean()) for ids in mesh.arcs])
        self.arc_min = 0.5 * np.minimum(L0, 0.1 * scale)
        rows = np.concatenate([np.full(len(ids) - 1, i) for i, ids in enumerate(mesh.arcs)])
        self.arc_a = np.concatenate([ids[:-1] for ids in mesh.arcs])
        self.arc_b = np.concatenate([ids[1:] for ids in mesh.arcs])
        self.arc_row = rows
        e0 = np.linalg.norm(X0[self.arc_b] - X0[self.arc_a], axis=1)
        self.edge_min = 0.2 * e0

    # geometry
    def part_area(self, X):
        cr = X[self.ei, 0] * X[self.ej, 1] - X[self.ej, 0] * X[self.ei, 1]
        return 0.5 * np.bincount(self.ep, cr, minlength=self.mesh.n_parts)

    def part_perim(self, X):
        L = np.linalg.norm(X[self.ej] - X[self.ei], axis=1)
        return np.bincount(self.ep, L, minlength=self.mesh.n_parts)

    def area_jac(self, X):
        K = self.mesh.n_parts
        xi, yi = X[self.ei, 0], X[self.ei, 1]
        xj, yj = X[self.ej, 0], X[self.ej, 1]
        rows = np.concatenate([self.ep] * 4)
        cols = np.concatenate([2 * self.ei, 2 * self.ei + 1, 2 * self.ej, 2 * self.ej + 1])
        vals = 0.5 * np.concatenate([yj, -xj, -yi, xi])
        return sp.csr_matrix((vals, (rows, cols)), shape=(K, 2 * self.n))

    def energy(self, X, s, mu, grad=False):
        m = self.mesh
        N = m.n_regions
        d = X[self.ej] - X[self.ei]
        L = np.linalg.norm(d, axis=1)
        Pp = np.bincount(self.ep, L, minlength=m.n_parts)
        Tr_p = self.Tr[m.part_region]
        Ec = np.sum(Pp**2 / (4 * np.pi * Tr_p)) / N
        D = X - self.X0
        sq = np.sum(D**2, axis=1) / self.Av
        Ea = np.mean(sq)
        Eo = np.sum(self.w_out * sq) / self.n
        # barriers on arc length
        al = np.linalg.norm(X[self.arc_b] - X[self.arc_a], axis=1)
        AL = np.bincount(self.arc_row, al, minlength=len(m.arcs))
        viol = np.maximum(0, 1 - AL / (2 * self.arc_min))
        Eb = 10.0 * np.sum(viol**2) / N
        E = (1 - s) * Ea + s * Ec + mu * Eo + Eb
        if not grad:
            return E
        g = np.zeros_like(X)
        u = d / L[:, None]
        coef = s * 2 * Pp / (4 * np.pi * Tr_p) / N
        w = coef[self.ep][:, None] * u
        np.add.at(g, self.ej, w)
        np.subtract.at(g, self.ei, w)
        g += (((1 - s) + mu * self.w_out) / self.n)[:, None] * 2 * D / self.Av[:, None]
        cb = -10.0 * 2 * viol / (2 * self.arc_min) / N
        ua = (X[self.arc_b] - X[self.arc_a]) / al[:, None]
        wb = cb[self.arc_row][:, None] * ua
        np.add.at(g, self.arc_b, wb)
        np.subtract.at(g, self.arc_a, wb)
        return E, g

    # clearance: per vertex, the distance from its edges to the nearest edge they do not share a vertex
    # with (for edges that share one vertex: the distance of either far end to the other edge). If every
    # vertex moves less than half its clearance, no two edges can cross.
    def clearance(self, X):
        h = self.mesh.info["spacing"]
        r = h
        a, b = self.ua, self.ub
        P, Q = X[a], X[b]
        lo, hi = np.minimum(P, Q) - r, np.maximum(P, Q) + r
        boxes = shapely.box(lo[:, 0], lo[:, 1], hi[:, 0], hi[:, 1])
        i, j = shapely.STRtree(boxes).query(boxes)
        k = i < j
        i, j = i[k], j[k]
        ai, bi, aj, bj = a[i], b[i], a[j], b[j]
        # point-segment distances of the four endpoints; endpoints shared by both edges are skipped
        inf = np.inf
        d = np.full(len(i), r)
        cand = []
        for p_, sa, sb, own in ((ai, aj, bj, None), (bi, aj, bj, None), (aj, ai, bi, None), (bj, ai, bi, None)):
            dd = _pt_seg(X[p_], X[sa], X[sb])
            dd[(p_ == sa) | (p_ == sb)] = inf
            cand.append(dd)
        d = np.minimum(d, np.min(cand, axis=0))
        seg_c = np.full(len(a), r)
        np.minimum.at(seg_c, i, d)
        np.minimum.at(seg_c, j, d)
        cv = np.full(self.n, r)
        np.minimum.at(cv, a, seg_c)
        np.minimum.at(cv, b, seg_c)
        return cv

    def metric(self, X, cv):
        """Sobolev-type metric: H = diag(1 / (Av * f)) + gamma * L, with L the mesh Laplacian (weights 1 / edge
        length^2) and f = min(1, clearance / h)^2. Descent directions H^-1 g are smooth along the borders over
        about sqrt(gamma * Av), so whole regions move instead of single vertices; f slows vertices near contacts."""
        h = self.mesh.info["spacing"]
        f = np.maximum(np.minimum(1.0, cv / h) ** 2, 1e-6)
        el = np.linalg.norm(X[self.ua] - X[self.ub], axis=1)
        lv = np.full(self.n, np.inf)
        np.minimum.at(lv, self.ua, el)
        np.minimum.at(lv, self.ub, el)
        # vertices at a near contact (relative to their own edge length) are held still
        free = np.where((self.mask > 0) & (cv > 0.01 * np.minimum(lv, h)))[0]
        idx = -np.ones(self.n, int)
        idx[free] = np.arange(len(free))
        a, b = self.ua, self.ub
        w = self.gamma / np.maximum(np.sum((X[a] - X[b]) ** 2, axis=1), 1e-300)
        k = (idx[a] >= 0) & (idx[b] >= 0)
        ia, ib, wk = idx[a[k]], idx[b[k]], w[k]
        diag = 1.0 / (self.Av[free] * f[free])
        dw = np.zeros(len(free))
        np.add.at(dw, idx[a][idx[a] >= 0], w[idx[a] >= 0])
        np.add.at(dw, idx[b][idx[b] >= 0], w[idx[b] >= 0])
        H = sp.coo_matrix(
            (np.concatenate([diag + dw, -wk, -wk]), (np.concatenate([np.arange(len(free)), ia, ib]),
                                                    np.concatenate([np.arange(len(free)), ib, ia]))),
            shape=(len(free), len(free)),
        ).tocsc()
        return _Metric(spla.splu(H, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.0, options=dict(SymmetricMode=True)), free, self.n)

    def prepare(self, X, Mi):
        """Area Jacobian at X mapped through the metric; reused by tangent() and project()."""
        Jd = self.area_jac(X).toarray() / self.Tp[:, None]  # (K, 2n), rows scaled to relative area
        HJ = Mi.apply(Jd.T.reshape(self.n, 2, -1))  # (n, 2, K)
        S = Jd @ HJ.reshape(2 * self.n, -1)
        # parts without a free vertex have no say: their rows are dropped
        act = np.diag(S) > 1e-6 * np.median(np.diag(S))
        Sinv = np.zeros_like(S)
        Sa = S[np.ix_(act, act)]
        # pseudo-inverse: with a held outline, the rows of each enclosed group sum to zero (its total is fixed)
        Sinv[np.ix_(act, act)] = np.linalg.pinv(Sa, rcond=1e-10, hermitian=True)
        return Mi, HJ, Sinv, Jd

    # constraint projection (simplified Newton: Jacobian frozen at the start of the step)
    def project(self, X, T, prep, iters=12, tol=1e-9):
        _, HJ, Sinv, _ = prep
        for _ in range(iters):
            c = self.part_area(X) - T
            if np.max(np.abs(c) / T) < tol:
                break
            X = X - HJ @ (Sinv @ (c / self.Tp))
        return X

    def tangent(self, X, g, prep):
        Mi, HJ, Sinv, Jd = prep
        Hg = Mi.apply(g)
        return Hg - HJ @ (Sinv @ (Jd @ Hg.ravel()))

    def arcs_ok(self, X):
        if np.any(self.part_area(X) <= 0):
            return False
        al = np.linalg.norm(X[self.arc_b] - X[self.arc_a], axis=1)
        AL = np.bincount(self.arc_row, al, minlength=len(self.mesh.arcs))
        return not np.any(AL < self.arc_min)

    def crossings(self, X):
        segs = shapely.linestrings(np.stack([X[self.ua], X[self.ub]], axis=1))
        return shapely.STRtree(segs).query(segs, predicate="crosses").shape[1] // 2


class _Metric:
    def __init__(self, lu, free, n):
        self.lu, self.free, self.n = lu, free, n

    def apply(self, G):
        """H^-1 G for G of shape (n, 2) or (n, 2, K); fixed vertices get 0."""
        out = np.zeros_like(G)
        sub = G[self.free]
        flat = sub.reshape(len(self.free), -1)
        out[self.free] = self.lu.solve(np.ascontiguousarray(flat)).reshape(sub.shape)
        return out


def solve(prob, s, mu=1.0, max_iter=800, ramp=20, tol=2e-4, refresh=5):
    """Area correction ramp, then projected, clearance-limited gradient descent."""
    t0 = time.perf_counter()
    X = prob.X0.copy()
    h = prob.mesh.info["spacing"]
    A_start = prob.part_area(X)

    def safe(Xa, Xb, cv):
        return np.all(np.linalg.norm(Xb - Xa, axis=1) < 0.5 * cv) and prob.arcs_ok(Xb)

    def areas_ok(Xb, T, Xa):
        # parts whose target cannot be reached (too few free vertices) only must not get worse
        eb = np.abs(prob.part_area(Xb) / T - 1)
        ea = np.abs(prob.part_area(Xa) / T - 1)
        return np.all(eb < np.maximum(1e-6, ea + 1e-6))

    # 1) ramp the areas to their targets
    f, df, tries = 0.0, 1.0 / ramp, 0
    while f < 1.0 and tries < 50 * ramp:
        tries += 1
        cv = prob.clearance(X)
        f1 = min(1.0, f + df)
        Xn = prob.project(X, A_start + f1 * (prob.Tp - A_start), prob.prepare(X, prob.metric(X, cv)))
        if np.all(np.isfinite(Xn)) and safe(X, Xn, cv):
            X, f = Xn, f1
            df = min(df * 1.5, 4.0 / ramp)
        else:
            df *= 0.5
    ramp_ok = f >= 1.0
    for _ in range(5):  # polish with fresh Jacobians
        cv = prob.clearance(X)
        Xn = prob.project(X, prob.Tp, prob.prepare(X, prob.metric(X, cv)))
        if not (np.all(np.isfinite(Xn)) and safe(X, Xn, cv)):
            break
        X = Xn
    # parts whose target was not reached keep the area they have now (the remaining error is reported)
    Ar = prob.part_area(X)
    unreached = np.abs(Ar / prob.Tp - 1) > 1e-6
    prob.Tp = np.where(unreached, Ar, prob.Tp)
    # 2) descent
    c = 0.1
    E, g = prob.energy(X, s, mu, grad=True)
    hist = [E]
    it = n_rej = 0
    prep = None
    reasons = {}
    while it < max_iter and c > 1e-4:
        it += 1
        cv = prob.clearance(X)
        if it % refresh == 1 or prep is None:  # the metric and Jacobian are refreshed every few steps
            prep = prob.prepare(X, prob.metric(X, cv))
        d = -prob.tangent(X, g, prep)
        dn = np.linalg.norm(d, axis=1)
        # step scaled so that most vertices move c * h; each vertex clamped to c * h and to 0.3 x its clearance
        alpha = c * h / max(dn.max(), 1e-300)
        cap = np.minimum(c * h, 0.3 * cv)
        step = alpha * d * np.minimum(1.0, cap / np.maximum(alpha * dn, 1e-300))[:, None]
        Xn = prob.project(X + step, prob.Tp, prep)
        En = prob.energy(Xn, s, mu)
        why = ("energy" if not (np.isfinite(En) and En < E) else "step" if not safe(X, Xn, cv)
               else "area" if not areas_ok(Xn, prob.Tp, X) else None)
        if why == "step":
            why = "arc" if not prob.arcs_ok(Xn) else "disp"
            if why == "disp":
                r_ = np.linalg.norm(Xn - X, axis=1) / (0.5 * cv)
                v_ = int(np.argmax(r_))
                why = f"disp({r_[v_]:.2f}, pre {np.linalg.norm(step[v_]) / (0.5 * cv[v_]):.2f}, cv/h {cv[v_] / h:.3f})"
        if why is None:
            X = Xn
            E, g = prob.energy(X, s, mu, grad=True)
            c = min(c * 1.2, 0.5)
            hist.append(E)
            if len(hist) > 50 and (hist[-50] - E) < tol * abs(E):
                break
        else:
            n_rej += 1
            reasons[why] = reasons.get(why, 0) + 1
            c *= 0.5
            prep = None
    return X, dict(
        seconds=time.perf_counter() - t0,
        iterations=it,
        rejected=n_rej,
        reasons=reasons,
        ramp_ok=ramp_ok,
        unreached_parts=int(unreached.sum()),
        crossings=prob.crossings(X),
        energy=hist,
    )
