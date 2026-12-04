"""Numba kernels for the hot loops of the surface tension pass (serial: results are deterministic)."""

import numpy as np
from numba import njit


@njit(cache=True)
def _dist(px, py, ax, ay, bx, by):
    ux, uy = bx - ax, by - ay
    vx, vy = px - ax, py - ay
    t = (vx * ux + vy * uy) / max(ux * ux + uy * uy, 1e-300)
    t = min(max(t, 0.0), 1.0)
    dx, dy = vx - t * ux, vy - t * uy
    return np.sqrt(dx * dx + dy * dy)


@njit(cache=True)
def pair_dist(X, p, sa, sb):
    d = np.empty(len(p))
    for k in range(len(p)):
        i, a, b = p[k], sa[k], sb[k]
        d[k] = _dist(X[i, 0], X[i, 1], X[a, 0], X[a, 1], X[b, 0], X[b, 1])
    return d


@njit(cache=True)
def clearance(X, p, sa, sb, h):
    d = pair_dist(X, p, sa, sb)
    cv = np.full(len(X), h)
    for k in range(len(p)):
        for v in (p[k], sa[k], sb[k]):  # the point and both ends of the segment
            if d[k] < cv[v]:
                cv[v] = d[k]
    return cv, d


@njit(cache=True)
def unsafe(D, p, sa, sb, d):
    """Pairs whose relative displacement reaches 0.9 of their distance. Returns (count, bad, rel)."""
    bad = np.zeros(len(p), np.bool_)
    rel = np.empty(len(p))
    n = 0
    for k in range(len(p)):
        i, a, b = p[k], sa[k], sb[k]
        x, y = D[i, 0], D[i, 1]
        r1 = (x - D[a, 0]) ** 2 + (y - D[a, 1]) ** 2
        r2 = (x - D[b, 0]) ** 2 + (y - D[b, 1]) ** 2
        r = np.sqrt(max(r1, r2))
        rel[k] = r
        if r >= 0.9 * d[k]:
            bad[k] = True
            n += 1
    return n, bad, rel


@njit(cache=True)
def damping(n, p, sa, sb, d, bad, rel):
    fac = np.ones(n)
    for k in range(len(p)):
        if bad[k]:
            r = 0.6 * d[k] / rel[k] if rel[k] > 0 else 0.0  # touching and not moving: stays rejected
            for v in (p[k], sa[k], sb[k]):
                if r < fac[v]:
                    fac[v] = r
    return fac


@njit(cache=True)
def max_norm(D):
    m = 0.0
    for i in range(len(D)):
        m = max(m, D[i, 0] ** 2 + D[i, 1] ** 2)
    return np.sqrt(m)


@njit(cache=True)
def nearest_offset(P, start, cand, A, B):
    """Offset of each point from its nearest candidate segment; candidates of point i are cand[start[i]:start[i+1]]."""
    out = np.empty_like(P)
    for i in range(len(P)):
        best = np.inf
        for k in range(start[i], start[i + 1]):
            j = cand[k]
            ux, uy = B[j, 0] - A[j, 0], B[j, 1] - A[j, 1]
            vx, vy = P[i, 0] - A[j, 0], P[i, 1] - A[j, 1]
            t = (vx * ux + vy * uy) / max(ux * ux + uy * uy, 1e-300)
            t = min(max(t, 0.0), 1.0)
            dx, dy = vx - t * ux, vy - t * uy
            s = dx * dx + dy * dy
            if s < best:
                best = s
                out[i, 0], out[i, 1] = dx, dy
    return out


@njit(cache=True)
def part_area(X, ei, ej, ep, K):
    A = np.zeros(K)
    for k in range(len(ei)):
        i, j = ei[k], ej[k]
        A[ep[k]] += X[i, 0] * X[j, 1] - X[j, 0] * X[i, 1]
    return 0.5 * A
