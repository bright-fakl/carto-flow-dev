"""Prototype for issue 542: a second coast term measured from the input coast to the result coast.

``install(mode, back, closing)`` patches carto_flow.compaction in this process:

- mode "none": the library as it is;
- mode "both": every point of the input coast is pulled toward the nearest result coast;
- mode "cover": only points of the input coast that lie outside the result land are;
- closing > 0 (in mesh spacings): the input points are taken from the input land with inlets narrower than
  twice that filled;
- width > 0 (in mesh spacings): no second term; the library's own coast pull is multiplied by width / local land width
  (at least 1, at most 16) where the input land is narrow.

``back`` is the weight of the second term relative to ``coast_weight``.
"""
import numpy as np
import shapely
from numba import njit

import carto_flow.compaction.engine as E
from carto_flow.compaction import _kernels as K
from carto_flow.compaction.problem import Problem

STATE = {"mode": "none", "back": 1.0, "closing": 0.0, "width": 0.0}


@njit(cache=False)
def back_term(X, a, b, P, W, cover):
    """Sum of W[k] * d^2 and its gradient, d the distance of the fixed point P[k] from the nearest edge (a, b).
    With cover, points inside the land bounded by the edges (even-odd rule) count nothing."""
    m = len(a)
    g = np.zeros_like(X)
    E = 0.0
    x0 = y0 = np.inf
    x1 = y1 = -np.inf
    total = 0.0
    for k in range(m):
        i, j = a[k], b[k]
        for v in (i, j):
            x0, x1 = min(x0, X[v, 0]), max(x1, X[v, 0])
            y0, y1 = min(y0, X[v, 1]), max(y1, X[v, 1])
        total += np.sqrt((X[j, 0] - X[i, 0]) ** 2 + (X[j, 1] - X[i, 1]) ** 2)
    size = max(2 * total / m, max(x1 - x0, y1 - y0) / 400)
    nx, ny = int((x1 - x0) / size) + 1, int((y1 - y0) / size) + 1
    # edges by grid cell (every cell that the box of the edge meets) and by row for the ray test
    cell = np.zeros(nx * ny + 1, np.int64)
    row = np.zeros(ny + 1, np.int64)
    box = np.empty((m, 4), np.int64)
    for k in range(m):
        i, j = a[k], b[k]
        box[k, 0] = int((min(X[i, 0], X[j, 0]) - x0) / size)
        box[k, 1] = int((max(X[i, 0], X[j, 0]) - x0) / size)
        box[k, 2] = int((min(X[i, 1], X[j, 1]) - y0) / size)
        box[k, 3] = int((max(X[i, 1], X[j, 1]) - y0) / size)
        for cy in range(box[k, 2], box[k, 3] + 1):
            row[cy + 1] += 1
            for cx in range(box[k, 0], box[k, 1] + 1):
                cell[cy * nx + cx + 1] += 1
    cell = np.cumsum(cell)
    row = np.cumsum(row)
    items = np.empty(cell[-1], np.int64)
    rows = np.empty(row[-1], np.int64)
    fill = cell[:-1].copy()
    rfill = row[:-1].copy()
    for k in range(m):
        for cy in range(box[k, 2], box[k, 3] + 1):
            rows[rfill[cy]] = k
            rfill[cy] += 1
            for cx in range(box[k, 0], box[k, 1] + 1):
                items[fill[cy * nx + cx]] = k
                fill[cy * nx + cx] += 1
    for s in range(len(P)):
        px, py = P[s, 0], P[s, 1]
        if cover:
            inside = False
            r = int(np.floor((py - y0) / size))
            if 0 <= r < ny:
                for q in range(row[r], row[r + 1]):
                    k = rows[q]
                    ax, ay, bx, by = X[a[k], 0], X[a[k], 1], X[b[k], 0], X[b[k], 1]
                    if (ay > py) != (by > py) and px < ax + (py - ay) / (by - ay) * (bx - ax):
                        inside = not inside
            if inside:
                continue
        cx = min(max(int(np.floor((px - x0) / size)), 0), nx - 1)
        cy = min(max(int(np.floor((py - y0) / size)), 0), ny - 1)
        best, bk, bt = np.inf, -1, 0.0
        ring = 0
        while True:
            for yy in range(cy - ring, cy + ring + 1):
                if yy < 0 or yy >= ny:
                    continue
                step = 1 if abs(yy - cy) == ring else max(2 * ring, 1)
                for xx in range(cx - ring, cx + ring + 1, step):
                    if xx < 0 or xx >= nx:
                        continue
                    for q in range(cell[yy * nx + xx], cell[yy * nx + xx + 1]):
                        k = items[q]
                        i, j = a[k], b[k]
                        ux, uy = X[j, 0] - X[i, 0], X[j, 1] - X[i, 1]
                        vx, vy = px - X[i, 0], py - X[i, 1]
                        t = min(max((vx * ux + vy * uy) / max(ux * ux + uy * uy, 1e-300), 0.0), 1.0)
                        d = (vx - t * ux) ** 2 + (vy - t * uy) ** 2
                        if d < best:
                            best, bk, bt = d, k, t
            if bk >= 0 and best <= (ring * size) ** 2:
                break
            if ring > nx + ny:
                break
            ring += 1
        i, j = a[bk], b[bk]
        ox = px - (1 - bt) * X[i, 0] - bt * X[j, 0]
        oy = py - (1 - bt) * X[i, 1] - bt * X[j, 1]
        E += W[s] * best
        g[i, 0] -= 2 * W[s] * (1 - bt) * ox
        g[i, 1] -= 2 * W[s] * (1 - bt) * oy
        g[j, 0] -= 2 * W[s] * bt * ox
        g[j, 1] -= 2 * W[s] * bt * oy
    return E, g


def _edges(mesh):
    """(start, end, region) of the ring edges that one ring uses."""
    ei = np.concatenate([ids for *_, ids in mesh.rings])
    ej = np.concatenate([np.roll(ids, -1) for *_, ids in mesh.rings])
    reg = np.concatenate([np.full(len(ids), r) for r, _, ids in mesh.rings])
    und = np.column_stack([np.minimum(ei, ej), np.maximum(ei, ej)])
    _, inv, count = np.unique(und, axis=0, return_inverse=True, return_counts=True)
    m = count[inv.ravel()] == 1
    return ei[m], ej[m], reg[m]


def _sample(A, B, spacing):
    length = np.linalg.norm(B - A, axis=1)
    k = np.maximum(np.ceil(length / spacing).astype(int), 1)
    e = np.repeat(np.arange(len(k)), k)
    t = (np.arange(k.sum()) - np.repeat(np.cumsum(k) - k, k) + 0.5) / k[e]
    return A[e] + t[:, None] * (B - A)[e], (length / k)[e], e


def _land(mesh):
    return shapely.union_all([shapely.make_valid(shapely.Polygon(mesh.X[ids])) for _, _, ids in mesh.rings if len(ids) > 2])


def _width_factor(mesh, A, B, limit):
    """width limit / thickness of the land behind each outline segment, between 1 and 16."""
    h = mesh.spacing
    land = _land(mesh)
    shapely.prepare(land)
    mid = (A + B) / 2
    u = B - A
    n = np.column_stack([-u[:, 1], u[:, 0]]) / np.maximum(np.linalg.norm(u, axis=1), 1e-300)[:, None]
    n[~shapely.contains_xy(land, *(mid + 1e-3 * h * n).T)] *= -1
    lines = shapely.linestrings(np.stack([A, B], axis=1))
    rays = shapely.linestrings(np.stack([mid + 1e-3 * h * n, mid + 16 * limit * h * n], axis=1))
    i, j = shapely.STRtree(lines).query(rays, predicate="intersects")
    d = np.full(len(A), np.inf)
    hit = shapely.intersection(rays[i], lines[j])
    np.minimum.at(d, i, shapely.distance(shapely.points(mid[i]), hit))
    return np.clip(limit * h / d, 1.0, 16.0)


_segments = E._outline_segments
_energy = Problem.energy


def _outline_segments(mesh):
    out = _segments(mesh)
    tree, A, B = out
    h = mesh.spacing
    a, b, region = _edges(mesh)
    P, L, e = _sample(mesh.X[a], mesh.X[b], 0.6 * h)
    R = region[e]
    if STATE["closing"]:
        r = STATE["closing"] * h
        closed = _land(mesh).buffer(r, quad_segs=4).buffer(-r, quad_segs=4)
        lines = [np.asarray(ring.coords) for p in shapely.get_parts(closed) for ring in (p.exterior, *p.interiors)]
        P, L, _ = _sample(np.vstack([c[:-1] for c in lines]), np.vstack([c[1:] for c in lines]), 0.6 * h)
        _, near = shapely.STRtree(shapely.points(mesh.X[a] / 2 + mesh.X[b] / 2)).query_nearest(shapely.points(P), all_matches=False)
        R = region[near]
    STATE["samples"] = (np.ascontiguousarray(P), L, R)
    if STATE["width"]:
        STATE["factor"] = _width_factor(mesh, A, B, STATE["width"])
    return out


def energy(self, X):
    Ev, g = _energy(self, X)
    if not (self.coast_weight and np.isfinite(Ev)):
        return Ev, g
    if STATE["width"] and len(self.coast_a):
        # replace the library's coast term by one with a factor per sample from the nearest outline segment
        a, b, t, weight = self._samples
        tree = self.outline[0]
        offset = self.coast_offset(X)
        P = X[a] + t[:, None] * (X[b] - X[a])
        _, near = tree.query_nearest(shapely.points(P), all_matches=False)
        scale = self.coast_weight / self.boundary_length
        E0, g0 = K.coast_energy(X, a, b, t, scale * weight, offset)
        E1, g1 = K.coast_energy(X, a, b, t, scale * weight * STATE["factor"][near], offset)
        return Ev - E0 + E1, g - g0 + g1
    if STATE["mode"] != "none":
        P, L, R = STATE["samples"]
        W = STATE["back"] * self.coast_weight / self.boundary_length * L / self.Tr[R]
        a, b = self.ei[~self.shared], self.ej[~self.shared]
        E2, g2 = back_term(X, a, b, P, W, STATE["mode"] == "cover")
        return Ev + E2, g + g2
    return Ev, g


def install(mode="none", back=1.0, closing=0.0, width=0.0):
    STATE.update(mode=mode, back=back, closing=closing, width=width)
    E._outline_segments = _outline_segments
    Problem.energy = energy
