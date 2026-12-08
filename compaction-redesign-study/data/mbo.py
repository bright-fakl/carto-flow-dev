"""Prototype M: implicit (raster) compaction by volume-constrained multiphase threshold dynamics.

Phases: the regions and water. Each iteration convolves the indicator of every phase with a Gaussian of width sigma
and assigns every pixel to the phase of least cost

    cost_i(x) = a * sum_j gamma_ij * (G_sigma * u_j)(x) + b * (1 - s) * d_i(x) + b * mu * c_i(x) + lambda_i,

with gamma = border cost between two regions, 1 between a region and water; d_i the distance to region i in the input
(position pull), c_i the distance to land (for regions) or to water (for water) in the input (coast pull). The
multipliers lambda_i are chosen so that every region has its target number of pixels (water has none). This is the
Esedoglu-Otto scheme for networks with arbitrary surface tensions with the volume constraints of auction dynamics;
topology changes need no rule: a border or an arm disappears when the assignment no longer gives it pixels.

The weights a and b are chosen so that the energy approximates that of the mesh method:
a = s * sqrt(2 pi) / (2 sigma norm) (a straight interface of length l between i and j gives
2 * gamma_ij * sigma / sqrt(2 pi) * l in the convolution energy), b = 2 / (h n A) with h the mesh spacing, n the number
of mesh vertices and A the mean target area (a uniform normal shift delta of a boundary of length l moves l / h vertices
by delta, and sweeps an area whose integrated distance is l delta^2 / 2).
"""

from __future__ import annotations

import time

import numpy as np
import shapely
from scipy import ndimage

from carto_flow.compaction.problem import border_cost


def rasterize(geoms, bounds, p):
    x0, y0, x1, y1 = bounds
    nx = int(np.ceil((x1 - x0) / p))
    ny = int(np.ceil((y1 - y0) / p))
    xs = x0 + (np.arange(nx) + 0.5) * p
    ys = y0 + (np.arange(ny) + 0.5) * p
    lab = np.full((ny, nx), len(geoms), np.int32)  # water = n
    for i, g in enumerate(geoms):
        bx0, by0, bx1, by1 = g.bounds
        ia, ib = max(int((bx0 - x0) / p) - 1, 0), min(int((bx1 - x0) / p) + 2, nx)
        ja, jb = max(int((by0 - y0) / p) - 1, 0), min(int((by1 - y0) / p) + 2, ny)
        X, Y = np.meshgrid(xs[ia:ib], ys[ja:jb])
        shapely.prepare(g)
        m = shapely.contains_xy(g, X, Y)
        sub = lab[ja:jb, ia:ib]
        sub[m] = i
    return lab, xs, ys


def assign(cost, targets, lam, sweeps=40):
    """Labels minimizing cost + lam with region counts equal to targets (water, the last phase, is free)."""
    nph, P = cost.shape
    nreg = nph - 1
    for it in range(sweeps):
        tot = cost + lam[:, None]
        part = np.partition(tot, 1, axis=0)
        v1, v2 = part[0], part[1]
        best = np.argmin(tot, axis=0)
        counts = np.bincount(best, minlength=nph)[:nreg]
        if np.all(np.abs(counts - targets) <= np.maximum(1, 1e-3 * targets)):
            break
        new = lam.copy()
        for i in range(nreg):
            other = np.where(best == i, v2, v1)
            d = cost[i] - other
            k = int(targets[i])
            dd = np.partition(d, [k - 1, k])[k - 1 : k + 1]
            new[i] = -0.5 * (dd[0] + dd[1])
        lam = lam + 0.6 * (new - lam) if it > 3 else new
    return best, lam


def vectorize(lab, n, bounds, p, tol_px=0.75):
    x0, y0 = bounds[0], bounds[1]
    out = []
    for i in range(n):
        boxes = []
        rows = np.where((lab == i).any(axis=1))[0]
        for r in rows:
            m = np.concatenate([[0], (lab[r] == i).astype(np.int8), [0]])
            dm = np.diff(m)
            a = np.where(dm == 1)[0]
            b = np.where(dm == -1)[0]
            for s, e in zip(a, b):
                boxes.append(shapely.box(x0 + s * p, y0 + r * p, x0 + e * p, y0 + (r + 1) * p))
        out.append(shapely.union_all(boxes) if boxes else shapely.Polygon())
    out = np.asarray(out, dtype=object)
    if tol_px > 0:
        out = shapely.coverage_simplify(out, tol_px * p)
    return out


def compact_m(geoms, targets, strength=0.3, coast_weight=30.0, stickiness=1.0, px_per_side=70, margin=0.6,
              sigmas=(16.0, 11.0, 8.0, 5.5, 4.0), max_iter=150, tol=2e-4, smooth=0.75):
    geoms = list(geoms)
    n = len(geoms)
    targets = np.asarray(targets, float)
    A = targets.mean()
    p = np.sqrt(A) / px_per_side
    b0 = np.asarray(shapely.total_bounds(np.asarray(geoms, dtype=object)))
    pad = margin * np.sqrt(A)
    bounds = (b0[0] - pad, b0[1] - pad, b0[2] + pad, b0[3] + pad)
    lab, xs, ys = rasterize(geoms, bounds, p)
    shape = lab.shape
    P = lab.size
    nph = n + 1
    # input measures for the weights (see module docstring)
    per = shapely.length(np.asarray(geoms, dtype=object)).sum()
    coast0 = shapely.union_all(geoms).length
    h = np.sqrt(A) / 20
    nvert = (per - coast0) / 2 / h + coast0 / h
    norm = float(np.sum(2 * np.sqrt(np.pi * targets)))
    bw = 2.0 / (h * nvert * A)
    # distances (in map units) to each input region, to input land and to input water
    D = np.empty((nph, P))
    for i in range(n):
        D[i] = ndimage.distance_transform_edt(lab != i).ravel() * p
    land = lab < n
    D[n] = ndimage.distance_transform_edt(land).ravel() * p  # water phase: distance to input water
    to_land = ndimage.distance_transform_edt(~land).ravel() * p
    Cst = np.empty((nph, P))
    Cst[:n] = to_land[None, :]
    Cst[n] = D[n]
    fid = bw * ((1 - strength) * D + coast_weight * Cst)
    c = border_cost(stickiness)
    G = np.full((nph, nph), c)
    G[n, :] = G[:, n] = 1.0
    np.fill_diagonal(G, 0.0)
    tcount = np.round(targets / p**2).astype(int)
    lam = np.zeros(nph)
    labels = lab.ravel().copy()
    it_total = 0
    history = []
    fy = np.fft.fftfreq(shape[0])[:, None]
    fx = np.fft.rfftfreq(shape[1])[None, :]
    for sigma in sigmas:
        # cost and fidelity are both per pixel area, so the factor p^2 cancels; sigma is in pixels
        a = strength * np.sqrt(2 * np.pi) / (2 * sigma * p * norm)
        kern = np.exp(-2 * np.pi**2 * sigma**2 * (fx**2 + fy**2))
        stable = 0
        for _ in range(max_iter):
            it_total += 1
            U = np.zeros((nph, P))
            U[labels, np.arange(P)] = 1.0
            Psi = np.fft.irfft2(np.fft.rfft2(U.reshape(nph, *shape)) * kern, s=shape).reshape(nph, P)
            cost = a * (G @ Psi) + fid
            new, lam = assign(cost, tcount, lam)
            changed = int(np.sum(new != labels))
            history.append(changed)
            labels = new
            if changed <= tol * P:
                stable += 1
                if stable >= 3:
                    break
            else:
                stable = 0
    lab = labels.reshape(shape)
    out = vectorize(lab, n, bounds, p, smooth)
    return out, dict(iterations=it_total, pixels=P, px=p, last_changed=history[-1])


def run_m(case, stickiness=1.0, strength=0.3, coast_weight=30.0, **kw):
    import lib2

    kw.pop("release", None)
    g = lib2.data()[case]
    geoms = list(shapely.force_2d(np.asarray(g.geometry.values, dtype=object)))
    targets = shapely.area(np.asarray(geoms, dtype=object))
    t0 = time.perf_counter()
    out, st = compact_m(geoms, targets, strength, coast_weight, stickiness, **kw)
    return np.asarray(out, dtype=object), time.perf_counter() - t0, st
