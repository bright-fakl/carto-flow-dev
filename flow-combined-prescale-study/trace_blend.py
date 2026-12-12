"""Every vertex follows a weighted mix of all groups' scaling fields (no contact check).

Weight of group k at x: (d_k^2 + l^2)^(-p/2), d_k = distance to group k (0 for its own vertices).
"""
import math, time
import numpy as np, shapely
from scipy.spatial import cKDTree
from prescale_flow import _boundary_points


def _moments(rings):
    """Area and centroid of a set of rings (shells counterclockwise, holes clockwise)."""
    A = Cx = Cy = 0.0
    o = rings[0][0]
    for r in rings:
        x, y = (r - o).T
        c = x[:-1] * y[1:] - x[1:] * y[:-1]
        A += c.sum() / 2
        Cx += ((x[:-1] + x[1:]) * c).sum() / 6
        Cy += ((y[:-1] + y[1:]) * c).sum() / 6
    return A, np.array([Cx / A, Cy / A]) + o


def blend_prescale(geometries, values, groups, *, ell=0.02, p=4.0, n_steps=40, spacing=0.0025, push=False, reach=0.04, every=4, kappa=3.0, info=None,
                  cut=np.inf, unique=False, workers=1, tree_every=1):
    t0 = time.perf_counter()
    values = np.asarray(values, float)
    areas = np.array([g.area for g in geometries])
    L = math.sqrt(areas.sum())
    bb = shapely.total_bounds(np.asarray(geometries, dtype=object))
    origin = np.array([bb[0] + bb[2], bb[1] + bb[3]]) / 2
    geoms = [shapely.affinity.affine_transform(g, [1 / L, 0, 0, 1 / L, -origin[0] / L, -origin[1] / L]) for g in geometries]
    td = values.sum() / sum(g.area for g in geoms)
    geoms = [shapely.orient_polygons(shapely.segmentize(g, spacing)) for g in geoms]

    # all vertices in one array; rings of every region as slices into it
    coords = shapely.get_coordinates(np.asarray(geoms, dtype=object))
    counts = shapely.get_num_coordinates(np.asarray(geoms, dtype=object))
    ends = np.cumsum(counts)
    ring_slices, off = [], 0
    for g in geoms:
        slices = []
        for poly in shapely.get_parts(g):
            for ring in [poly.exterior, *poly.interiors]:
                n = len(ring.coords)
                slices.append(slice(off, off + n))
                off += n
        ring_slices.append(slices)
    assert off == len(coords)
    G = len(groups)
    owner = np.empty(len(coords), int)
    start = np.r_[0, ends[:-1]]
    for k, idx in enumerate(groups):
        for i in idx:
            owner[start[i]:ends[i]] = k
    # boundary samples of each group (outline of the union), tracked with the flow
    bpts = [_boundary_points([geoms[i] for i in idx], spacing) for idx in groups]
    bsl, o = [], 0
    for b in bpts:
        bsl.append(slice(o, o + len(b)))
        o += len(b)
    X = np.concatenate([coords, *bpts])
    n_land = len(coords)
    own = np.concatenate([owner, *[np.full(len(b), k) for k, b in enumerate(bpts)]])
    At = np.array([values[idx].sum() / td for idx in groups])
    if info is not None:
        info['frame'] = (L, origin, geoms)
    if unique:  # shared borders appear once per region: move each distinct point once
        _, first, back = np.unique(np.concatenate([X.round(12), own[:, None]], axis=1), axis=0, return_index=True, return_inverse=True)
    else:
        first = back = np.arange(len(X))
    Dc = cut * ell
    wc = (ell**2 / (Dc**2 + ell**2)) ** (p / 2) if np.isfinite(Dc) else 0.0
    gap0 = {}
    t_push = 0.0
    dt = 1.0 / n_steps

    for step in range(n_steps):
        remaining = n_steps - step
        A = np.zeros(G)
        c = np.zeros((G, 2))
        for k, idx in enumerate(groups):
            A[k], c[k] = _moments([X[s] for i in idx for s in ring_slices[i]])
        target = np.maximum(np.sqrt(At / np.maximum(A, 1e-30)), 1e-6)
        e = np.exp(np.log(target) / remaining)
        drift = np.zeros((G, 2))
        if push:
            t1 = time.perf_counter()
            S = [X[n_land:][bsl[k]][::every] for k in range(G)]
            P = np.concatenate(S)
            po = np.concatenate([np.full(len(q), k) for k, q in enumerate(S)])
            rate = np.log(e) / dt
            rows = {}
            for b in range(G):
                other = np.flatnonzero(po != b)
                d, j = cKDTree(S[b]).query(P[other], distance_upper_bound=reach)
                hit = np.isfinite(d)
                for a in np.unique(po[other][hit]):
                    sel = hit & (po[other] == a)
                    q, g = P[other[sel]], np.maximum(d[sel], 1e-12)
                    r = S[b][j[sel]]
                    n = (r - q) / g[:, None]
                    closing = rate[a] * ((q - c[a]) * n).sum(1) - rate[b] * ((r - c[b]) * n).sum(1)
                    key = (min(a, b), max(a, b))
                    gmin = min(ell, gap0.setdefault(key, g.min()))
                    rows[a, b] = (n, closing - kappa * (g - gmin))
            for _ in range(20):
                for (a, b), (n, ex) in rows.items():
                    v = ex + n @ (drift[a] - drift[b])
                    i = int(np.argmax(v))
                    if v[i] > 0:
                        wa = A[b] / (A[a] + A[b])
                        drift[a] -= v[i] * wa * n[i]
                        drift[b] += v[i] * (1 - wa) * n[i]
            t_push += time.perf_counter() - t1
        Xu, ou = X[first], own[first]
        num = np.zeros_like(Xu)
        den = np.zeros(len(Xu))
        for k in range(G):
            coast = X[n_land:][bsl[k]][::tree_every]
            mine = ou == k
            other = np.flatnonzero(~mine)
            if np.isfinite(Dc):
                lo, hi = coast.min(0) - Dc, coast.max(0) + Dc
                other = other[((Xu[other] >= lo) & (Xu[other] <= hi)).all(1)]
            w = mine.astype(float)
            if len(other):
                d = cKDTree(coast).query(Xu[other], distance_upper_bound=Dc, workers=workers)[0]
                w[other] = np.maximum((ell**2 / (d**2 + ell**2)) ** (p / 2) - wc, 0) / (1 - wc)
            i = np.flatnonzero(w)
            num[i] += w[i, None] * (c[k] + e[k] * (Xu[i] - c[k]) + drift[k] * dt)
            den[i] += w[i]
        # every vertex has weight 1 from its own group, so den >= 1
        X = (num / den[:, None])[back]
        if info is not None:
            info.setdefault("log", []).append((step, e.copy(), drift.copy(), A.copy() / At, X[:n_land].copy()))

    out = shapely.set_coordinates(np.asarray(geoms, dtype=object).copy(), X[:n_land])
    out = [shapely.affinity.affine_transform(g, [L, 0, 0, L, *origin]) for g in out]
    A = np.array([sum(out[i].area for i in idx) for idx in groups])
    if info is not None:
        info['push_seconds'] = t_push
    return out, A / (At * L**2), time.perf_counter() - t0
