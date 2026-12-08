"""Prototype M2: the threshold dynamics of M (mbo.py) with optional speed-ups and an option for separate components.

The scheme is that of ``mbo.compact_m`` (read its docstring); each change below can be switched on alone, so that its
effect on run time and on the result can be measured.

Speed-ups:

- ``fft32``: the convolutions use ``scipy.fft`` in single precision with ``workers`` threads instead of numpy's double
  precision FFT.
- ``water_free``: the convolved water indicator is 1 minus the sum of the convolved region indicators, so water needs
  no FFT. The cost of a region is ``c * (S - Psi_i) + (1 - S)`` and that of water ``S``, with S the sum of the
  convolved region indicators; the matrix product with the tension matrix is not formed.
- ``band``: only pixels where no phase has a convolved indicator above ``1 - eps`` (pixels within about 3.7 sigma of
  an interface) can change. Their candidate phases are those with a convolved indicator above ``eps`` and the current
  phase; the others get an infinite cost. The partition loop runs on band pixels only, with the counts of the fixed
  pixels subtracted from the targets, and the two smallest costs per pixel come from a compiled loop.
- ``coarse``: the scheme runs each smoothing width on the coarsest grid on which the width is still ``sigma_px``
  pixels (the last width on the full grid), and carries the labels to the next grid by nearest pixel.
- ``stop``: the number of changed pixels below which an iteration counts as stable (the baseline uses 2e-4 of the
  pixels, three stable iterations in a row).

Separate components (``components=True``): the input parts are grouped into components (parts linked by shared
borders); every part is its own phase with its own target (its share of the region's target, in proportion to its
input area). Each component may only occupy its own domain, the pixels nearer to it than to any other component in the
input, minus a one-pixel moat along the domain borders, so islands never attach to the mainland. The tension between
parts of different components is 2 (two stretches of coast), so a component gains nothing by moving next to another
(with tension 1 it would be drawn to it, since one interface would replace two). Small parts keep their own count, so they cannot be absorbed by the
larger part of their region. Parts that are islands by the rule of the mesh (alone in their component, not the
largest part of their region, smaller than ``island_rel`` of the region's area) are not phases; they are added back
unchanged at their input position.
"""

from __future__ import annotations

import time

import numba
import numpy as np
import scipy.fft as sfft
import shapely
from scipy import ndimage

from mbo import rasterize, vectorize

BIG = 1e9


@numba.njit(cache=True)
def best2(tot):
    """Index of the smallest entry of every column, the smallest and the second smallest entry."""
    nph, P = tot.shape
    best = np.empty(P, np.int64)
    v1 = np.empty(P)
    v2 = np.empty(P)
    for p in range(P):
        a, b, k = np.inf, np.inf, 0
        for i in range(nph):
            t = tot[i, p]
            if t < a:
                b = a
                a = t
                k = i
            elif t < b:
                b = t
        best[p] = k
        v1[p] = a
        v2[p] = b
    return best, v1, v2


def assign(cost, targets, lam, sweeps=40, use_numba=True):
    """Labels minimizing cost + lam with the phase counts equal to targets (the last phase, water, is free).

    The update is that of ``mbo.assign``; ``use_numba`` replaces the partition over the phases by a compiled loop."""
    nph, P = cost.shape
    nreg = nph - 1
    used = 0
    for it in range(sweeps):
        used += 1
        tot = cost + lam[:, None]
        if use_numba:
            best, v1, v2 = best2(tot)
        else:
            part = np.partition(tot, 1, axis=0)
            v1, v2 = part[0], part[1]
            best = np.argmin(tot, axis=0)
        counts = np.bincount(best, minlength=nph)[:nreg]
        if np.all(np.abs(counts - targets) <= np.maximum(1, 1e-3 * targets)):
            break
        new = lam.copy()
        for i in range(nreg):
            k = int(targets[i])
            if k <= 0:
                new[i] = lam[i] + 1.0
                continue
            other = np.where(best == i, v2, v1)
            d = cost[i] - other
            if use_numba:  # only pixels where i is a candidate can take it
                d = d[cost[i] < BIG / 2]
                if len(d) == 0:
                    continue
                if k >= len(d):  # every candidate pixel is needed
                    new[i] = -d.max() - 1e-9
                    continue
            dd = np.partition(d, [k - 1, k])[k - 1 : k + 1]
            new[i] = -0.5 * (dd[0] + dd[1])
        lam = lam + 0.6 * (new - lam) if it > 3 else new
    return best, lam, used


def components_of(parts, region_of_part, tol):
    """Component id of every part: parts linked by a shared border longer than tol are in one component."""
    n = len(parts)
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    arr = np.asarray(parts, dtype=object)
    tree = shapely.STRtree(arr)
    i, j = tree.query(arr, predicate="intersects")
    for a, b in zip(i[i < j], j[i < j]):
        if shapely.length(shapely.intersection(arr[a].boundary, arr[b].boundary)) > tol:
            parent[find(a)] = find(b)
    roots = {}
    return np.array([roots.setdefault(find(a), len(roots)) for a in range(n)])


class Grid:
    """Rasterized input on one grid: labels, fidelity cost of every phase, allowed mask (components)."""

    def __init__(self, phases, comp, ncomp, bounds, p, bw, strength, coast_weight, components):
        self.p = p
        lab, xs, ys = rasterize(phases, bounds, p)
        self.shape = lab.shape
        self.lab = lab
        n = len(phases)
        P = lab.size
        D = np.empty((n + 1, P))
        for i in range(n):
            D[i] = ndimage.distance_transform_edt(lab != i).ravel() * p
        land = lab < n
        D[n] = ndimage.distance_transform_edt(land).ravel() * p
        to_land = ndimage.distance_transform_edt(~land).ravel() * p
        C = np.empty((n + 1, P))
        C[:n] = to_land[None, :]
        C[n] = D[n]
        self.fid = bw * ((1 - strength) * D + coast_weight * C)
        if components and ncomp > 1:
            # domain: the component of the nearest input land pixel; moat: pixels next to another domain
            cl = np.where(land, comp[np.minimum(lab, n - 1)], -1)
            _, (iy, ix) = ndimage.distance_transform_edt(cl < 0, return_indices=True)
            dom = cl[iy, ix]
            moat = np.zeros(self.shape, bool)
            moat[1:, :] |= dom[1:, :] != dom[:-1, :]
            moat[:-1, :] |= dom[1:, :] != dom[:-1, :]
            moat[:, 1:] |= dom[:, 1:] != dom[:, :-1]
            moat[:, :-1] |= dom[:, 1:] != dom[:, :-1]
            dom, moat = dom.ravel(), moat.ravel()
            for i in range(n):
                self.fid[i][(dom != comp[i]) | moat] = BIG
            self.dom = dom
        else:
            self.dom = None
        self.xs, self.ys = xs, ys


def compact_m2(
    geoms, targets, strength=0.3, coast_weight=30.0, stickiness=1.0, px_per_side=70, margin=0.6,
    sigmas=(16.0, 11.0, 8.0, 5.5, 4.0), max_iter=150, tol=2e-4, smooth=0.75,
    fft32=False, workers=1, water_free=False, band=False, eps=1e-3, coarse=False, sigma_px=4.0,
    components=False, sweeps=40, cost_rule="2-k", island_rel=0.01,
):
    geoms = list(geoms)
    nreg = len(geoms)
    targets = np.asarray(targets, float)
    A = targets.mean()
    p0 = np.sqrt(A) / px_per_side
    b0 = np.asarray(shapely.total_bounds(np.asarray(geoms, dtype=object)))
    pad = margin * np.sqrt(A)
    bounds = (b0[0] - pad, b0[1] - pad, b0[2] + pad, b0[3] + pad)
    # phases: one per region, or one per part (components)
    if components:
        phases, region_of = [], []
        for r, g in enumerate(geoms):
            for q in shapely.get_parts(g):
                phases.append(q)
                region_of.append(r)
        region_of = np.array(region_of)
        pa = shapely.area(np.asarray(phases, dtype=object))
        ra = np.bincount(region_of, pa, minlength=nreg)
        comp = components_of(phases, region_of, 1e-6 * np.sqrt(A))
        # islands as in the mesh: a part alone in its component, not the largest part of its region and smaller than
        # island_rel of the region area is not a phase; it is added back unchanged at the end
        size = np.bincount(comp)
        largest = np.zeros(len(phases), bool)
        for r in range(nreg):
            k = np.where(region_of == r)[0]
            largest[k[np.argmax(pa[k])]] = True
        island = (size[comp] == 1) & ~largest & (pa < island_rel * ra[region_of])
        islands = [(int(region_of[i]), phases[i]) for i in np.where(island)[0]]
        keep = np.where(~island)[0]
        phases = [phases[i] for i in keep]
        region_of, pa = region_of[keep], pa[keep]
        _, comp = np.unique(comp[keep], return_inverse=True)
        ra = np.bincount(region_of, pa, minlength=nreg)
        isl_area = np.bincount([r for r, _ in islands], [q.area for _, q in islands], minlength=nreg)
        ptargets = (targets - isl_area)[region_of] * pa / ra[region_of]
        ncomp = comp.max() + 1
    else:
        phases, region_of, ptargets = geoms, np.arange(nreg), targets
        comp, ncomp = np.zeros(nreg, int), 1
        islands = []
    n = len(phases)
    nph = n + 1
    # weights as in mbo.compact_m
    per = shapely.length(np.asarray(geoms, dtype=object)).sum()
    coast0 = shapely.union_all(geoms).length
    h = np.sqrt(A) / 20
    nvert = (per - coast0) / 2 / h + coast0 / h
    norm = float(np.sum(2 * np.sqrt(np.pi * targets)))
    bw = 2.0 / (h * nvert * A)
    if cost_rule == "2-k":
        c = 2.0 - stickiness
    else:
        c = 1.0 + 4.0 * (1.0 - stickiness)
    G = np.full((nph, nph), c)
    G[n, :] = G[:, n] = 1.0
    np.fill_diagonal(G, 0.0)
    if components and ncomp > 1:  # contact with another component costs two coasts: no gain from touching
        same = comp[:, None] == comp[None, :]
        G[:n, :n] = np.where(same, G[:n, :n], 2.0)
        np.fill_diagonal(G, 0.0)
    timing = dict(fft=0.0, assign=0.0, grid=0.0, other=0.0)
    lam = np.zeros(nph)
    labels = None
    prev = None
    it_total, sweeps_total = 0, 0
    history = []
    t_all = time.perf_counter()
    for sigma in sigmas:
        t0 = time.perf_counter()
        p = max(p0, sigma * p0 / sigma_px) if coarse else p0
        if prev is None or prev.p != p:
            grid = Grid(phases, comp, ncomp, bounds, p, bw, strength, coast_weight, components)
            if labels is None:
                labels = grid.lab.ravel().copy()
            elif prev.p != p:  # carry the labels to the finer grid by nearest pixel
                jy = np.minimum(((grid.ys - bounds[1]) / prev.p).astype(int), prev.shape[0] - 1)
                jx = np.minimum(((grid.xs - bounds[0]) / prev.p).astype(int), prev.shape[1] - 1)
                labels = labels.reshape(prev.shape)[np.ix_(jy, jx)].ravel()
            prev = grid
        shape = grid.shape
        P = grid.lab.size
        sig_px = sigma * p0 / p
        tcount = np.maximum(np.round(ptargets / p**2).astype(int), 1)
        a = strength * np.sqrt(2 * np.pi) / (2 * sig_px * p * norm)
        fy = sfft.fftfreq(shape[0])[:, None]
        fx = sfft.rfftfreq(shape[1])[None, :]
        kern = np.exp(-2 * np.pi**2 * sig_px**2 * (fx**2 + fy**2))
        if fft32:
            kern = kern.astype(np.float32)
        fid = grid.fid
        timing["grid"] += time.perf_counter() - t0
        stable = 0
        for _ in range(max_iter):
            it_total += 1
            t0 = time.perf_counter()
            m = n if water_free else nph
            U = np.zeros((m, P), np.float32 if fft32 else float)
            sel = labels < m
            U[labels[sel], np.arange(P)[sel]] = 1.0
            U = U.reshape(m, *shape)
            if fft32:
                Psi = sfft.irfft2(sfft.rfft2(U, workers=workers) * kern, s=shape, workers=workers).reshape(m, P)
            else:
                Psi = np.fft.irfft2(np.fft.rfft2(U) * kern, s=shape).reshape(m, P)
            t1 = time.perf_counter()
            timing["fft"] += t1 - t0
            if water_free:
                Psi = Psi.astype(float)
                if components and ncomp > 1:
                    Sc = np.zeros((ncomp, P))
                    for k in range(ncomp):
                        Sc[k] = Psi[comp == k].sum(0)
                    S = Sc.sum(0)
                    cost = np.empty((nph, P))
                    cost[:n] = c * (Sc[comp] - Psi) + 2 * (S[None] - Sc[comp]) + (1 - S[None])
                else:
                    S = Psi.sum(0)
                    cost = np.empty((nph, P))
                    cost[:n] = c * (S[None] - Psi) + (1 - S[None])
                cost[n] = S
                cost *= a
                cost += fid
                PsiW = 1 - S
            else:
                Psi = Psi.astype(float)
                cost = a * (G @ Psi) + fid
                PsiW = Psi[n]
            if band:
                PsiR = Psi[:n]
                top = np.maximum(PsiR.max(0), PsiW)
                bmask = top < 1 - eps
                idx = np.where(bmask)[0]
                fixed = labels[~bmask]
                fcount = np.bincount(fixed, minlength=nph)[:n]
                cb = cost[:, idx]
                cand = np.empty((nph, len(idx)), bool)
                cand[:n] = PsiR[:, idx] > eps
                cand[n] = PsiW[idx] > eps
                cand[labels[idx], np.arange(len(idx))] = True
                cb[~cand] = BIG
                t2 = time.perf_counter()
                timing["other"] += t2 - t1
                newb, lam, used = assign(cb, np.maximum(tcount - fcount, 0), lam, sweeps, use_numba=True)
                new = labels.copy()
                new[idx] = newb
            else:
                t2 = time.perf_counter()
                timing["other"] += t2 - t1
                new, lam, used = assign(cost, tcount, lam, sweeps, use_numba=False)
            timing["assign"] += time.perf_counter() - t2
            sweeps_total += used
            changed = int(np.sum(new != labels))
            history.append(changed)
            labels = new
            if changed <= tol * P:
                stable += 1
                if stable >= 3:
                    break
            else:
                stable = 0
    t0 = time.perf_counter()
    lab = region_of[np.minimum(labels, n - 1)]
    lab = np.where(labels == n, nreg, lab).reshape(grid.shape)
    out = vectorize(lab, nreg, bounds, grid.p, smooth)
    for r, q in islands:  # islands unchanged, at their input position
        out[r] = shapely.union(out[r], q)
    timing["vectorize"] = time.perf_counter() - t0
    timing["total"] = time.perf_counter() - t_all
    return out, dict(iterations=it_total, sweeps=sweeps_total, pixels=grid.lab.size, last_changed=history[-1],
                     timing=timing, ncomp=int(ncomp), nphases=n, nislands=len(islands))


def run_m2(case, stickiness=1.0, strength=0.3, coast_weight=30.0, **kw):
    import lib2

    kw.pop("release", None)
    g = lib2.data()[case]
    geoms = list(shapely.force_2d(np.asarray(g.geometry.values, dtype=object)))
    targets = shapely.area(np.asarray(geoms, dtype=object))
    t0 = time.perf_counter()
    out, st = compact_m2(geoms, targets, strength, coast_weight, stickiness, **kw)
    return np.asarray(out, dtype=object), time.perf_counter() - t0, st
