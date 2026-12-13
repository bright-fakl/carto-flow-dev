"""Each group gets its own scaling and a rigid translation, v(x) = s (x - c) + t, chosen together by least squares so that
the sea between the groups changes as little as possible. No blending of the scaling fields."""

import math
import time

import numpy as np
import shapely
from scipy.optimize import lsq_linear
from scipy.spatial import cKDTree

from carto_flow.flow_cartogram import MorphOptions
from carto_flow.flow_cartogram.density import compute_density_field_from_geometries
from carto_flow.flow_cartogram.displacement import displace_coords_numba
from carto_flow.flow_cartogram.velocity import VelocityComputerFFTW
from prescale_flow import _boundary_points

GRID = 1024  # cells along the long side of the grid
G0 = 0.01  # gaps much narrower than this (as a fraction of sqrt(land area)) all count as narrow
REACH = 0.15  # pairs farther apart than this do not count
MU = 0.01  # cost of translating a group, per unit of its area
LAM = 1.0  # cost of scaling a group differently from its target, per unit of its area
GROW = False  # True: gaps grow with the two groups beside them; False: gaps are held
ONE_SIDED = True  # only a gap that closes more than wanted counts; False: any change does
OUT = 0.1  # part of an overlap to remove in one iteration
FLOOR = 0.0  # part of the shortfall below the input gap won back per iteration (0: no memory of the input gap)
FLOOR_MAX = 0.02  # input gaps wider than this (as a fraction of sqrt(land area)) need not be kept in full


def _neighbors(points):
    """For each boundary point the next and previous point along its outline (rings are closed: first point repeated)."""
    nxt, prv = np.arange(len(points)) + 1, np.arange(len(points)) - 1
    nxt[-1], prv[0] = len(points) - 1, 0
    step = np.hypot(*(points[nxt] - points).T)
    jump = step > 3 * np.median(step)  # from one ring to the next
    nxt[jump] = np.flatnonzero(jump)
    prv[np.flatnonzero(jump[:-1]) + 1] = np.flatnonzero(jump[:-1]) + 1
    return nxt, prv


def _on_outline(p, points, j, nxt, prv):
    """Nearest point to each of ``p`` on the two segments at the nearest outline point ``j``."""
    best, best_d = points[j].copy(), np.hypot(*(p - points[j]).T)
    for other in (nxt[j], prv[j]):
        a, ab = points[j], points[other] - points[j]
        u = np.clip(((p - a) * ab).sum(1) / np.maximum((ab**2).sum(1), 1e-30), 0, 1)
        q = a + u[:, None] * ab
        d = np.hypot(*(p - q).T)
        closer = d < best_d
        best[closer], best_d[closer] = q[closer], d[closer]
    return best, best_d


def solve(bpts, centers, areas, s_want, moves, L, free_s, polygons=None, floors=None):
    """Scaling rates and translations of the groups. ``moves``: the morph's displacement at the boundary points."""
    G = len(bpts)
    g0 = G0 * L
    trees = [cKDTree(p) for p in bpts]
    reach = REACH * L
    links = [_neighbors(p) for p in bpts]
    rows, rhs = [], []
    for a in range(G):
        ds = 0.0025 * L  # spacing of the boundary points: a long coast counts by its length
        for b in range(G):
            if a == b:
                continue
            d, j = trees[b].query(bpts[a], distance_upper_bound=reach)
            hit = np.flatnonzero(np.isfinite(d))
            if not len(hit):
                continue
            p = bpts[a][hit]
            q, d_line = _on_outline(p, bpts[b], j[hit], *links[b])
            gap = np.maximum(d_line, 1e-9 * L)
            n = (q - p) / gap[:, None]
            if polygons is not None:  # a point inside the other group: the way out is the other way round
                inside = shapely.contains_xy(polygons[b], p[:, 0], p[:, 1])
                n[inside], gap[inside] = -n[inside], -gap[inside]
            w = math.sqrt(ds) / (np.maximum(gap, 0) + g0)
            row = np.zeros((len(hit), 3 * G))  # change of the gap: n . (v_b(q) - v_a(p))
            row[:, 2 * b], row[:, 2 * b + 1] = n[:, 0], n[:, 1]
            row[:, 2 * a], row[:, 2 * a + 1] = -n[:, 0], -n[:, 1]
            row[:, 2 * G + b] = (n * (q - centers[b])).sum(1)
            row[:, 2 * G + a] = -(n * (p - centers[a])).sum(1)
            grow = 0.0
            if GROW:
                ra, rb = math.sqrt(areas[a]), math.sqrt(areas[b])
                grow = (s_want[a] * ra + s_want[b] * rb) / (ra + rb)
            change = np.where(gap < 0, -OUT * gap, grow * gap)
            if floors is not None:  # a gap may close down to the input gap, and one below it has to open again
                change = FLOOR * (floors[a][hit, b] - gap)
            want = change - (n * (moves[b][j[hit]] - moves[a][hit])).sum(1)
            rows.append(row * w[:, None])
            rhs.append(want * w)
    anchor = np.zeros((2 * G, 3 * G))
    k = np.arange(G)
    anchor[2 * k, 2 * k] = anchor[2 * k + 1, 2 * k + 1] = np.sqrt(MU * areas / L**3)
    scale = np.zeros((G, 3 * G))
    scale[k, 2 * G + k] = np.sqrt(LAM * areas / L)
    reg = np.concatenate([anchor, scale])
    reg_y = np.concatenate([np.zeros(2 * G), scale[k, 2 * G + k] * s_want])
    P = np.concatenate(rows) if rows else np.zeros((0, 3 * G))
    y = np.concatenate(rhs) if rhs else np.zeros(0)
    n_var = 3 * G if free_s else 2 * G
    if not free_s:
        y = y - P[:, 2 * G :] @ s_want
        P, reg, reg_y = P[:, : 2 * G], reg[: 2 * G, : 2 * G], reg_y[: 2 * G]
    x = np.zeros(n_var)
    if free_s:
        x[2 * G :] = s_want
    active = P @ x < y if ONE_SIDED else np.ones(len(y), bool)
    for _ in range(20):
        Q, z = np.concatenate([P[active], reg]), np.concatenate([y[active], reg_y])
        normal = Q.T @ Q + 1e-12 * np.eye(n_var)
        if free_s:  # the scaling stays between none and the target
            low, high = np.full(n_var, -np.inf), np.full(n_var, np.inf)
            low[2 * G :], high[2 * G :] = np.minimum(s_want, 0) - 1e-12, np.maximum(s_want, 0) + 1e-12
            R = np.linalg.cholesky(normal).T
            x = lsq_linear(R, np.linalg.solve(R.T, Q.T @ z), bounds=(low, high), method="bvls").x
        else:
            x = np.linalg.solve(normal, Q.T @ z)
        now = P @ x < y if ONE_SIDED else active
        if np.array_equal(now, active):
            break
        active = now
    t = x[: 2 * G].reshape(G, 2)
    if not free_s:
        return s_want, t
    return x[2 * G :], t


def morph(geometries, values, groups, *, mode="within", free_s=False, n_iter=2000, ramp=50, mean_tol=0.05, max_tol=0.10,
          spacing=0.0025, every=3):
    """``mode``: "within" (the morph only delivers what scaling does not) or "full" (the morph delivers everything)."""
    t0 = time.perf_counter()
    values = np.asarray(values, float)
    geoms = np.array(geometries, dtype=object)
    L = math.sqrt(shapely.area(geoms).sum())
    geoms = shapely.orient_polygons(shapely.segmentize(geoms, spacing * L))
    geoms = np.array([g if g.geom_type == "MultiPolygon" else shapely.multipolygons([g]) for g in geoms], dtype=object)
    gtype, coords, offsets = shapely.to_ragged_array(list(geoms))
    n_land = len(coords)
    counts = shapely.get_num_coordinates(geoms)
    G, n = len(groups), len(geoms)
    group_of = np.empty(n, int)
    for k, idx in enumerate(groups):
        group_of[list(idx)] = k
    owner = np.repeat(group_of, counts)
    # the outline of each group as a whole, so that borders inside a group are not coast
    bpts = [_boundary_points([shapely.union_all(geoms[list(idx)])], spacing * L) for idx in groups]
    X = np.concatenate([coords, *bpts])
    own = np.concatenate([owner, *[np.full(len(b), k) for k, b in enumerate(bpts)]])
    bsl, o = [], n_land
    for b in bpts:
        bsl.append(slice(o, o + len(b)))
        o += len(b)

    V = np.bincount(group_of, weights=values, minlength=G)
    td = values.sum() / shapely.area(geoms).sum()
    target = values / td
    At = V / td
    opts = MorphOptions(grid=GRID)
    grid = opts.get_grid(opts._calculate_bounds_from_geometries(list(geoms)))
    vc = VelocityComputerFFTW(grid, Dx=opts.Dx, Dy=opts.Dy)
    l2m, l2x = math.log2(1 + mean_tol), math.log2(1 + max_tol)

    floors = None
    if FLOOR:
        links = [_neighbors(p) for p in bpts]
        floors = [np.full((len(p), G), FLOOR_MAX * L) for p in bpts]
        for b in range(G):
            tree = cKDTree(bpts[b])
            for a in range(G):
                if a != b:
                    d, j = tree.query(bpts[a], distance_upper_bound=REACH * L)
                    hit = np.flatnonzero(np.isfinite(d))
                    if len(hit):
                        floors[a][hit, b] = np.minimum(_on_outline(bpts[a][hit], bpts[b], j[hit], *links[b])[1], FLOOR_MAX * L)

    best = None
    share = np.zeros(G)  # part of each group's size change that the morph delivers instead of the scaling
    solve_seconds = 0.0
    for it in range(n_iter):
        cur = shapely.from_ragged_array(gtype, X[:n_land], offsets)
        areas = shapely.area(cur)
        err = np.abs(np.log2(np.maximum(areas, 1e-12) / np.maximum(target, 1e-12)))[values > 0]
        score = max(err.mean() / l2m, err.max() / l2x)
        if best is None or score < best[0]:
            best = (score, it, X[:n_land].copy(), float(2 ** err.max() - 1) * 100, share.copy())
        if score < 1:
            break
        A = np.bincount(group_of, weights=areas, minlength=G)
        f = 1.0 / (ramp - it) if it < ramp - 10 else 0.1
        lf = 0.5 * np.log(np.maximum(At, 1e-12 * L**2) / np.maximum(A, 1e-12))

        if it % every == 0:
            src = np.where(values > 0, np.log(np.maximum(target, 1e-12 * L**2) / np.maximum(areas, 1e-12)), 0.0)
            if mode == "within":
                src = src - np.where(values > 0, (1 - share[group_of]) * 2 * lf[group_of], 0.0)
            rho = compute_density_field_from_geometries(list(cur), src * areas, grid, 0.0)
            vx, vy = vc.compute(rho)
        inner = displace_coords_numba(X, grid.x_coords, grid.y_coords, vx, vy, f, grid.dx, grid.dy) - X

        s_want = np.exp(f * lf) - 1
        cen = shapely.get_coordinates(shapely.centroid(cur))
        c = np.column_stack([np.bincount(group_of, weights=areas * cen[:, j], minlength=G) for j in (0, 1)]) / A[:, None]
        t1 = time.perf_counter()
        polygons = [shapely.union_all(shapely.make_valid(cur[list(idx)])) for idx in groups]
        for q in polygons:
            shapely.prepare(q)
        s, t = solve([X[sl] for sl in bsl], c, A, s_want, [inner[sl] for sl in bsl], L, free_s, polygons, floors)
        solve_seconds += time.perf_counter() - t1
        if free_s:
            enough = np.abs(s_want) > 1e-6
            share = np.where(enough, 0.8 * share + 0.2 * (1 - s / np.where(enough, s_want, 1)), share)
        X = X + inner + s[own, None] * (X - c[own]) + t[own]

    out = list(shapely.from_ragged_array(gtype, best[2], offsets))
    return out, dict(iterations=it + 1, converged=best[0] < 1, max_err=best[3], share=best[4].round(2),
                     solve_seconds=solve_seconds, seconds=time.perf_counter() - t0)
