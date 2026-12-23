"""Time of the velocity lookup at the world's 14,000 boundary vertices on both grids.

Usage: python interpolation.py OUT.json
"""

import json
import sys
import time

import numpy as np
from numba import njit

import carto_flow.data as data
from carto_flow.flow_cartogram.sphere_rings import SphereRings, _interpolate
from carto_flow.geo_utils.plane import RADIUS, to_plane

import grids


@njit(cache=True)
def lonlat_all(points, east, north, trig):
    out = np.empty_like(points)
    for k in range(len(points)):
        lon, lat = np.arctan2(points[k, 1], points[k, 0]), np.arcsin(points[k, 2])
        out[k] = _interpolate(lon, lat, east, north, trig)
    return out


@njit(cache=True)
def lonlat_vectors(points, v):
    """The current interpolation on velocities stored as 3-D vectors once per solve."""
    ny, nx = v.shape[:2]
    out = np.empty_like(points)
    for k in range(len(points)):
        x = (np.arctan2(points[k, 1], points[k, 0]) + np.pi) * nx / (2 * np.pi) - 0.5
        y = (np.arcsin(points[k, 2]) + np.pi / 2) * ny / np.pi - 0.5
        i0, j0 = int(np.floor(x)), int(np.floor(y))
        tu, tv = x - i0, y - j0
        out[k] = 0.0
        for dj in range(2):
            for di in range(2):
                w = (tv if dj else 1 - tv) * (tu if di else 1 - tu)
                i, j = (i0 + di) % nx, j0 + dj
                if j < 0 or j >= ny:
                    j = 0 if j < 0 else ny - 1
                    i = (i + nx // 2) % nx
                for c in range(3):
                    out[k, c] += w * v[j, i, c]
    return out


def best_of(f, k=30):
    f()
    times = []
    for _ in range(k):
        start = time.perf_counter()
        f()
        times.append(time.perf_counter() - start)
    return 1e3 * min(times)


rings = SphereRings(np.asarray(to_plane(data.load_world()).geometry.values, dtype=object))
lon, z = rings.coords[:, 0] / RADIUS, np.clip(rings.coords[:, 1] / RADIUS, -1, 1)
points = np.column_stack([np.cos(lon) * np.sqrt(1 - z * z), np.sin(lon) * np.sqrt(1 - z * z), z])
rng = np.random.default_rng(0)
east, north, trig = rng.random((128, 256)), rng.random((128, 256)), rng.random((4, 256))
ghost = grids.ghost_matrix(64)
cells = rng.random((6 * 64 * 64, 3))
full = (ghost @ cells).reshape(6, 66, 66, 3)
rng_vectors = rng.random((128, 256, 3))
record = {
    "vertices": len(points),
    "lonlat_ms": best_of(lambda: lonlat_all(points, east, north, trig)),
    "lonlat_stored_vectors_ms": best_of(lambda: lonlat_vectors(points, rng_vectors)),
    "cubed_ms": best_of(lambda: grids.cubed_interpolate(points, full, grids.FACES)),
    "cubed_ghost_cells_ms": best_of(lambda: (ghost @ cells)),
}
print(record)
json.dump(record, open(sys.argv[1], "w"), indent=1)
