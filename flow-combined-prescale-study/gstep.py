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

ELL, CUT, SPACING = 0.02, 30, 0.0025
METHOD, CHECK = "cut", False


def morph(geometries, values, groups, source="log", **options):
    values = np.asarray(values, float)
    geoms = np.array(geometries, dtype=object)
    L = math.sqrt(shapely.area(geoms).sum())
    geoms = shapely.segmentize(geoms, SPACING * L)
    opts = MorphOptions(show_progress=False, **options)
    n, G = len(geoms), len(groups)
    group_of = np.empty(n, int)
    for k, idx in enumerate(groups):
        group_of[list(idx)] = k
    td = values.sum() / shapely.area(geoms).sum()
    target = values / td
    At = np.bincount(group_of, weights=target, minlength=G)
    ell, cut, width = ELL * L, CUT * ELL * L, 0.773 * ELL * L
    state = {}
    seconds = [0.0]

    def density(current, _values, grid, *args, **kwargs):
        cur = np.array(current, dtype=object)
        areas = shapely.area(cur)
        A = np.bincount(group_of, weights=areas, minlength=G)
        ratio = target / np.maximum(areas, 1e-12)
        group_ratio = np.maximum(At, 1e-12 * L**2) / A
        if source == "full":  # the input unchanged: the library's density over the mean density
            src = ratio - 1
            rate = 0.5 * (group_ratio - 1)
        elif source == "ratio":
            src = ratio / group_ratio[group_of] - 1
            rate = 0.5 * (group_ratio - 1)
        else:
            src = np.where(values > 0, np.log(np.maximum(ratio, 1e-12)) - np.log(group_ratio)[group_of], 0.0)
            rate = 0.5 * np.log(group_ratio)
        rho, mask = raster(cur, src * areas, grid, 0.0, return_geometry_mask=True)
        state.update(cur=cur, areas=areas, A=A, rate=rate, grid=grid)
        return rho, mask

    def scaling_field():
        cur, areas, A, rate, grid = (state[k] for k in ("cur", "areas", "A", "rate", "grid"))
        t0 = time.perf_counter()
        X = [shapely.get_coordinates(cur[list(idx)]) for idx in groups]
        cen = shapely.get_coordinates(shapely.centroid(cur))
        c = np.column_stack([np.bincount(group_of, weights=areas * cen[:, j], minlength=G) for j in (0, 1)]) / A[:, None]
        gfast.TIMES['coordinates and centers'] += time.perf_counter() - t0
        t0 = time.perf_counter()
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
                closing = rate[a] * ((q - c[a]) * nrm).sum(1) - rate[b] * ((r - c[b]) * nrm).sum(1)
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
        args = (cur, areas, groups, X, rate, c, drift, grid, cut, width)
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
    return cart, dict(seconds=total, field_seconds=seconds[0])
