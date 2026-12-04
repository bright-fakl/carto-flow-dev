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
def unsafe(D, p, sa, sb, d, still_ok=False):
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
        if r >= 0.9 * d[k] and not (still_ok and r == 0.0):  # still_ok: a pair that does not move is safe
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


@njit(cache=True)
def lu_solve(Lp, Li, Lx, Up, Ui, Ux, perm_r, perm_c, b):
    """x with A x = b, where Pr A Pc = L U (SuperLU factors in CSC form; L has a unit diagonal, U its diagonal
    stored as the last entry of each column)."""
    n = len(b)
    y = np.empty(n)
    for i in range(n):
        y[perm_r[i]] = b[i]
    # L y = y (forward, column oriented)
    for j in range(n):
        yj = y[j]
        if yj != 0.0:
            for k in range(Lp[j], Lp[j + 1]):
                i = Li[k]
                if i > j:
                    y[i] -= Lx[k] * yj
    # U z = y (backward, column oriented)
    for j in range(n - 1, -1, -1):
        d = 0.0
        for k in range(Up[j], Up[j + 1]):
            if Ui[k] == j:
                d = Ux[k]
                break
        y[j] /= d
        yj = y[j]
        if yj != 0.0:
            for k in range(Up[j], Up[j + 1]):
                i = Ui[k]
                if i < j:
                    y[i] -= Ux[k] * yj
    x = np.empty(n)
    for i in range(n):
        x[i] = y[perm_c[i]]
    return x


@njit(cache=True)
def kkt_coo(X, cv, mask, h, fmin, ua, ub, Av, ei, eprev, ej, ep, Tp, n_parts, sig, extra, kc, wv):
    """Entries of the saddle-point matrix [[sig kron(H, I2), J^T], [J, -1e-12 I]] of Problem.prepare, built in
    one pass. Returns (rows, cols, vals, size, free, act, rowscale)."""
    n = len(X)
    m = len(ua)
    el2 = np.empty(m)
    lv = np.full(n, np.inf)
    for k in range(m):
        a, b = ua[k], ub[k]
        d2 = (X[a, 0] - X[b, 0]) ** 2 + (X[a, 1] - X[b, 1]) ** 2
        el2[k] = d2
        e = np.sqrt(d2)
        if e < lv[a]:
            lv[a] = e
        if e < lv[b]:
            lv[b] = e
    idx = -np.ones(n, np.int64)
    nf = 0
    for v in range(n):
        if mask[v] > 0 and cv[v] > 0.01 * min(lv[v], h):
            idx[v] = nf
            nf += 1
    free = np.empty(nf, np.int64)
    for v in range(n):
        if idx[v] >= 0:
            free[idx[v]] = v
    # J entries per ring occurrence (free vertices only) and row norms
    ne = len(ei)
    jx = np.zeros(ne)
    jy = np.zeros(ne)
    nrm = np.zeros(n_parts)
    for k in range(ne):
        v = ei[k]
        if idx[v] < 0:
            continue
        p = ep[k]
        nx, px = ej[k], eprev[k]
        jx[k] = 0.5 * (X[nx, 1] - X[px, 1]) / Tp[p]
        jy[k] = 0.5 * (X[px, 0] - X[nx, 0]) / Tp[p]
        nrm[p] += jx[k] ** 2 + jy[k] ** 2
    nrm = np.sqrt(nrm)
    med = np.median(nrm)
    arow = -np.ones(n_parts, np.int64)
    na = 0
    for p in range(n_parts):
        if nrm[p] > 1e-6 * med:
            arow[p] = na
            na += 1
    act = np.empty(na, np.int64)
    rowscale = np.empty(na)
    for p in range(n_parts):
        if arow[p] >= 0:
            act[arow[p]] = p
            rowscale[arow[p]] = 1.0 / nrm[p]
    cap = 2 * nf + 4 * m + 4 * ne + na
    rows = np.empty(cap, np.int64)
    cols = np.empty(cap, np.int64)
    vals = np.empty(cap)
    q = 0
    diag = np.zeros(nf)
    for i in range(nf):
        v = free[i]
        f = max(min(1.0, cv[v] / h), fmin)
        diag[i] = wv[v] / (Av[v] * f) + extra[v] + kc * 2.0 / (h * h) * max(0.0, min(h / cv[v], 1e3) - 1.0)
    for k in range(m):
        ia, ib = idx[ua[k]], idx[ub[k]]
        w = 1.0 / max(el2[k], 1e-300)
        if ia >= 0:
            diag[ia] += w
        if ib >= 0:
            diag[ib] += w
        if ia >= 0 and ib >= 0:
            for c in range(2):
                rows[q] = 2 * ia + c
                cols[q] = 2 * ib + c
                vals[q] = -sig * w
                q += 1
                rows[q] = 2 * ib + c
                cols[q] = 2 * ia + c
                vals[q] = -sig * w
                q += 1
    for i in range(nf):
        for c in range(2):
            rows[q] = 2 * i + c
            cols[q] = 2 * i + c
            vals[q] = sig * diag[i]
            q += 1
    o = 2 * nf
    for k in range(ne):
        v = ei[k]
        r = arow[ep[k]]
        if idx[v] < 0 or r < 0:
            continue
        s = rowscale[r]
        for c in range(2):
            val = s * (jx[k] if c == 0 else jy[k])
            rows[q] = o + r
            cols[q] = 2 * idx[v] + c
            vals[q] = val
            q += 1
            rows[q] = 2 * idx[v] + c
            cols[q] = o + r
            vals[q] = val
            q += 1
    for r in range(na):
        rows[q] = o + r
        cols[q] = o + r
        vals[q] = -1e-12
        q += 1
    return rows[:q], cols[:q], vals[:q], o + na, free, act, rowscale


@njit(cache=True)
def arc_lengths(X, a, b, row, n_arcs):
    out = np.zeros(n_arcs)
    for k in range(len(a)):
        out[row[k]] += np.sqrt((X[b[k], 0] - X[a[k], 0]) ** 2 + (X[b[k], 1] - X[a[k], 1]) ** 2)
    return out


@njit(cache=True)
def energy_foam(X, anchor, Dc, Av, ei, ej, fe, s, mu, norm, arc_a, arc_b, arc_row, prot, arc_min, n_regions, grad, wv):
    """Energy (and gradient) of Problem.energy for the uniform tension form."""
    n = len(X)
    nw = 0.0  # vertex weights: the number of mesh vertices of uniform spacing each vertex stands for
    for v in range(n):
        nw += wv[v]
    g = np.zeros_like(X)
    Ec = 0.0
    cs = s / norm
    for k in range(len(ei)):
        i, j = ei[k], ej[k]
        dx, dy = X[j, 0] - X[i, 0], X[j, 1] - X[i, 1]
        L = np.sqrt(dx * dx + dy * dy)
        Ec += fe[k] * L
        if grad:
            w = cs * fe[k] / max(L, 1e-300)
            g[j, 0] += w * dx
            g[j, 1] += w * dy
            g[i, 0] -= w * dx
            g[i, 1] -= w * dy
    Ec /= norm
    Ea = 0.0
    Eo = 0.0
    ca = (1 - s) / nw * 2
    co = mu / nw * 2
    for v in range(n):
        dx, dy = X[v, 0] - anchor[v, 0], X[v, 1] - anchor[v, 1]
        Ea += wv[v] * (dx * dx + dy * dy) / Av[v]
        Eo += wv[v] * (Dc[v, 0] ** 2 + Dc[v, 1] ** 2) / Av[v]
        if grad:
            g[v, 0] += wv[v] * (ca * dx / Av[v] + co * Dc[v, 0] / Av[v])
            g[v, 1] += wv[v] * (ca * dy / Av[v] + co * Dc[v, 1] / Av[v])
    Ea /= nw
    Eo /= nw
    AL = arc_lengths(X, arc_a, arc_b, arc_row, len(prot))
    Eb = 0.0
    cb = np.zeros(len(prot))
    for i in range(len(prot)):
        if prot[i]:
            viol = max(0.0, 1 - AL[i] / (2 * arc_min[i]))
            Eb += viol * viol
            cb[i] = -10.0 * 2 * viol / (2 * arc_min[i]) / n_regions
    Eb = 10.0 * Eb / n_regions
    if grad:
        for k in range(len(arc_a)):
            c = cb[arc_row[k]]
            if c != 0.0:
                a, b = arc_a[k], arc_b[k]
                dx, dy = X[b, 0] - X[a, 0], X[b, 1] - X[a, 1]
                L = max(np.sqrt(dx * dx + dy * dy), 1e-300)
                g[b, 0] += c * dx / L
                g[b, 1] += c * dy / L
                g[a, 0] -= c * dx / L
                g[a, 1] -= c * dy / L
    return (1 - s) * Ea + s * Ec + mu * Eo + Eb, g
