"""The weighted sum of the groups' scalings on the grid, three ways: "ref" (as in test 31), "cut" (the same, with the
drop-off cut at five widths and one rasterization for all groups' land) and "edt" (distances from a grid distance
transform instead of a k-d tree). Times of the parts are added to ``TIMES``."""

import time
from collections import defaultdict

import numpy as np
import shapely
from scipy.ndimage import distance_transform_edt, maximum_filter
from scipy.spatial import cKDTree

from carto_flow.flow_cartogram.density import compute_density_field_from_geometries as raster

TIMES = defaultdict(float)


class clock:
    def __init__(self, key):
        self.key = key

    def __enter__(self):
        self.t = time.perf_counter()

    def __exit__(self, *exc):
        TIMES[self.key] += time.perf_counter() - self.t


def field(method, cur, areas, groups, X, rate, c, drift, grid, cut, width):
    shape = grid.X.shape
    if method == "ref":
        nodes = np.column_stack([grid.X.ravel(), grid.Y.ravel()])
        total, weight = np.zeros_like(nodes), np.zeros(len(nodes))
        for k, idx in enumerate(groups):
            lo, hi = X[k].min(0) - cut, X[k].max(0) + cut
            i = np.flatnonzero(((nodes >= lo) & (nodes <= hi)).all(1))
            with clock("distance"):
                d = cKDTree(X[k]).query(nodes[i], distance_upper_bound=cut, workers=4)[0]
            w = np.exp(-((d / width) ** 2))
            with clock("land"):
                land = raster(cur[list(idx)], areas[list(idx)], grid, 0.0).ravel()
            w[land[i] > 0.5] = 1
            total[i] += w[:, None] * (rate[k] * (nodes[i] - c[k]) + drift[k])
            weight[i] += w
        out = total / np.maximum(weight, 0.5)[:, None]
        return out[:, 0].reshape(shape), out[:, 1].reshape(shape)

    reach = 5 * width  # weight exp(-25) beyond
    x, y = grid.x_coords, grid.y_coords
    dx, dy = x[1] - x[0], y[1] - y[0]
    group_of = np.empty(len(cur), int)
    for k, idx in enumerate(groups):
        group_of[list(idx)] = k
    with clock("land"):  # groups do not touch, so two rasterizations give every land cell its group
        cover = raster(cur, areas, grid, 0.0)
        number = raster(cur, (group_of + 1) * areas, grid, 0.0)
        label = np.where(cover > 0.5, np.rint(number / np.maximum(cover, 1e-9)), 0).astype(int)
    tx, ty, weight = np.zeros(shape), np.zeros(shape), np.zeros(shape)
    for k in range(len(groups)):
        lo, hi = X[k].min(0) - reach, X[k].max(0) + reach
        i0, i1 = np.searchsorted(x, [lo[0], hi[0]])
        j0, j1 = np.searchsorted(y, [lo[1], hi[1]])
        if i1 <= i0 or j1 <= j0:
            continue
        win = (slice(j0, j1), slice(i0, i1))
        own = label[win] == k + 1
        w = own.astype(float)
        query = ~own
        if method == "cut":  # skip the water that is farther than the reach from every vertex
            with clock("prefilter"):
                seen = np.zeros(own.shape, bool)
                seen[np.clip(np.rint((X[k][:, 1] - y[j0]) / dy).astype(int), 0, j1 - j0 - 1), np.clip(np.rint((X[k][:, 0] - x[i0]) / dx).astype(int), 0, i1 - i0 - 1)] = True
                query &= maximum_filter(seen, size=(2 * int(reach / dy) + 5, 2 * int(reach / dx) + 5))
        jj, ii = np.nonzero(query)
        nodes = np.column_stack([x[i0 + ii], y[j0 + jj]])
        with clock("distance"):
            if method == "cut":
                d = cKDTree(X[k]).query(nodes, distance_upper_bound=reach, workers=4)[0]
            else:  # nearest cell that holds a vertex, then the distance to the vertex in it
                col = np.clip(np.rint((X[k][:, 0] - x[i0]) / dx).astype(int), 0, i1 - i0 - 1)
                row = np.clip(np.rint((X[k][:, 1] - y[j0]) / dy).astype(int), 0, j1 - j0 - 1)
                vertex = np.full(own.shape, -1)
                vertex[row, col] = np.arange(len(col))
                nr, nc = distance_transform_edt(vertex < 0, sampling=(dy, dx), return_distances=False, return_indices=True)
                v = X[k][vertex[nr[jj, ii], nc[jj, ii]]]
                d = np.hypot(*(nodes - v).T)
        w[jj, ii] = np.where(d < reach, np.exp(-((d / width) ** 2)), 0.0)
        with clock("sum"):
            tx[win] += w * (rate[k] * (x[i0:i1][None, :] - c[k, 0]) + drift[k, 0])
            ty[win] += w * (rate[k] * (y[j0:j1][:, None] - c[k, 1]) + drift[k, 1])
            weight[win] += w
    den = np.maximum(weight, 0.5)
    return tx / den, ty / den
