"""The component flow inside the library's own morph loop: the density input is replaced and the blended scaling and
push are added to the solver's field, on the grid. Step size, recompute schedule and stall detection are the library's.

``source``: "ratio" feeds the solver target/area - 1 (the library's density over the mean density), "log" feeds it
log(target/area); in both the group's share is removed."""

import math
import time

import numpy as np
import shapely
from scipy.spatial import cKDTree

import gfast
from carto_flow.flow_cartogram import MorphOptions, algorithm
from carto_flow.flow_cartogram.density import compute_density_field_from_geometries as raster
from carto_flow.flow_cartogram.velocity import VelocityComputerFFTW
from carto_flow.geo_utils.prescale import compute_connected_components

ELL, CUT, SPACING = 0.02, 30, 0.0025
METHOD, CHECK = "cut", False


def morph(geometries, values, groups, source="log", by_polygon=False, follow=None, strength=1.0, **options):
    values = np.asarray(values, float)
    geoms = np.array(geometries, dtype=object)
    L = math.sqrt(shapely.area(geoms).sum())
    geoms = shapely.segmentize(geoms, SPACING * L)
    opts = MorphOptions(show_progress=False, **options)
    n = len(geoms)
    ell, cut, width = ELL * L, CUT * ELL * L, 0.773 * ELL * L

    def split(cur):  # the units that are grouped and scaled, and the region of each
        if by_polygon:
            return shapely.get_parts(cur, return_index=True)
        return cur, np.arange(n)

    units, unit_region = split(geoms)
    if by_polygon:  # groups of polygons; one smaller than the blend width squared stays with its region's largest
        _, groups = compute_connected_components(list(units))
        parent = np.arange(len(units))

        def find(i):
            while parent[i] != i:
                i = parent[i]
            return i

        for idx in groups:
            for i in idx[1:]:
                parent[find(i)] = find(idx[0])
        size = shapely.area(units)
        for r in range(n):
            mine = np.flatnonzero(unit_region == r)
            for i in mine[size[mine] < width**2]:
                parent[find(i)] = find(mine[np.argmax(size[mine])])
        roots = np.array([find(i) for i in range(len(units))])
        groups = [list(np.flatnonzero(roots == k)) for k in np.unique(roots)]
    G = len(groups)
    group_of = np.empty(len(units), int)
    for k, idx in enumerate(groups):
        group_of[list(idx)] = k
    td = values.sum() / shapely.area(geoms).sum()
    target = values / td
    state = {}
    seconds = [0.0]

    def density(current, _values, grid, *args, **kwargs):
        cur = np.array(current, dtype=object)
        areas = shapely.area(cur)
        part = shapely.area(split(cur)[0])
        fraction = part / np.maximum(areas, 1e-12)[unit_region]
        A = np.bincount(group_of, weights=part, minlength=G)
        At = np.bincount(group_of, weights=fraction * target[unit_region], minlength=G)
        ratio = target / np.maximum(areas, 1e-12)
        group_ratio = np.maximum(At, 1e-12 * L**2) / A
        if source == "full":  # the input unchanged: the library's density over the mean density
            src = ratio - 1
            rate = 0.5 * (group_ratio - 1)
        elif source == "ratio":
            src = ratio / np.bincount(unit_region, weights=fraction * group_ratio[group_of], minlength=n) - 1
            rate = 0.5 * (group_ratio - 1)
        else:
            share = np.bincount(unit_region, weights=fraction * np.log(group_ratio)[group_of], minlength=n)
            src = np.where(values > 0, np.log(np.maximum(ratio, 1e-12)) - strength * share, 0.0)
            rate = 0.5 * strength * np.log(group_ratio)
        rho, mask = raster(cur, src * areas, grid, 0.0, return_geometry_mask=True)
        state.update(cur=cur, areas=areas, A=A, rate=rate, grid=grid)
        return rho, mask

    def scaling_field():
        cur, A, rate, grid = (state[k] for k in ("cur", "A", "rate", "grid"))
        cur = split(cur)[0]
        areas = shapely.area(cur)
        t0 = time.perf_counter()
        X = [shapely.get_coordinates(cur[list(idx)]) for idx in groups]
        cen = shapely.get_coordinates(shapely.centroid(cur))
        c = np.column_stack([np.bincount(group_of, weights=areas * cen[:, j], minlength=G) for j in (0, 1)]) / A[:, None]
        gfast.TIMES['coordinates and centers'] += time.perf_counter() - t0
        t0 = time.perf_counter()
        # follow: a smaller group is also shifted by what a larger group does at its facing coast, weighted by the mean
        # over the group's own coast of exp(-(distance / follow)^2)
        lead = np.zeros((G, 2))
        if follow:
            S = [x[::4] for x in X]
            trees = [cKDTree(x) for x in S]
            low, high = np.array([x.min(0) for x in S]), np.array([x.max(0) for x in S])
            order = np.argsort(-A)
            for pos, k in enumerate(order):  # larger groups first, so that a follower of a follower is shifted too
                total_w, shift = 0.0, np.zeros(2)
                for j in order[:pos]:
                    if np.linalg.norm(np.maximum(0, np.maximum(low[j] - high[k], low[k] - high[j]))) > 3 * follow:
                        continue
                    d, at = trees[j].query(S[k])
                    w = np.exp(-((d / follow) ** 2))
                    weight = w.mean()
                    if weight < 1e-3:
                        continue
                    v = rate[j] * (S[j][at] - c[j]) + lead[j]
                    shift += weight * (w[:, None] * v).sum(0) / w.sum()
                    total_w += weight
                lead[k] = shift / max(total_w, 1.0)

        # push: rigid drift for groups whose scalings would close the water between them
        drift = np.zeros((G, 2))
        S = [x[::4] for x in X]
        P = np.concatenate(S)
        po = np.concatenate([np.full(len(q), k) for k, q in enumerate(S)])
        rows = {}
        for b in range(G):
            near = ((P >= S[b].min(0) - 0.04 * L) & (P <= S[b].max(0) + 0.04 * L)).all(1)  # no other point can be in reach
            other = np.flatnonzero((po != b) & near)
            d, j = cKDTree(S[b]).query(P[other], distance_upper_bound=0.04 * L)
            hit = np.isfinite(d)
            for a in np.unique(po[other][hit]):
                sel = hit & (po[other] == a)
                q, gap = P[other[sel]], np.maximum(d[sel], 1e-12)
                r = S[b][j[sel]]
                nrm = (r - q) / gap[:, None]
                closing = ((rate[a] * (q - c[a]) + lead[a]) * nrm).sum(1) - ((rate[b] * (r - c[b]) + lead[b]) * nrm).sum(1)
                rows[a, b] = (nrm, closing - 3.0 * np.maximum(gap - ell, 0))
        for _ in range(10):
            for (a, b), (nrm, ex) in rows.items():
                v = ex + nrm @ (drift[a] - drift[b])
                i = int(np.argmax(v))
                if v[i] > 0:
                    wa = A[b] / (A[a] + A[b])
                    drift[a] -= v[i] * wa * nrm[i]
                    drift[b] += v[i] * (1 - wa) * nrm[i]
        gfast.TIMES['push'] += time.perf_counter() - t0
        args = (cur, areas, groups, X, rate, c, drift + lead, grid, cut, width)
        out = gfast.field(METHOD, *args)
        if METHOD != "ref" and CHECK and "diff" not in state:  # against the reference, on the first field
            ref = gfast.field("ref", *args)
            size = max(np.abs(ref[0]).max(), np.abs(ref[1]).max())
            state["diff"] = max(np.abs(out[0] - ref[0]).max(), np.abs(out[1] - ref[1]).max()) / size
            print(f"{METHOD}: largest difference from ref {state['diff']:.2e} of the largest velocity", flush=True)
        return out

    solve, library_density = VelocityComputerFFTW.compute, algorithm.compute_density_field_from_geometries

    def compute(self, rho):
        vx, vy = solve(self, rho)
        t = time.perf_counter()
        sx, sy = scaling_field()
        seconds[0] += time.perf_counter() - t
        vx += sx
        vy += sy
        return vx, vy

    if source != "off":
        algorithm.compute_density_field_from_geometries, VelocityComputerFFTW.compute = density, compute
    try:
        t = time.perf_counter()
        cart = algorithm.morph_geometries(list(geoms), values, options=opts)
        total = time.perf_counter() - t
    finally:
        algorithm.compute_density_field_from_geometries, VelocityComputerFFTW.compute = library_density, solve
    return cart, dict(seconds=total, field_seconds=seconds[0], groups=len(groups))
