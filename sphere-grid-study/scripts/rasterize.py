"""Coverage of the world's countries on the cubed sphere (prototype) against the current rasterization.

Usage: python rasterize.py OUT.json
"""

import json
import sys
import time
import warnings

import numpy as np
from numba import njit

import carto_flow.data as data
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.flow_cartogram._sphere import sphere_grid
from carto_flow.flow_cartogram.density import _coverage_kernel
from carto_flow.flow_cartogram.sphere_rings import SphereRings
from carto_flow.geo_utils.plane import RADIUS, to_plane

import grids

warnings.filterwarnings("ignore")


@njit(cache=True)
def coverage_all(points, ring_off, exterior, inside, frames, n, cover):
    """grids.cubed_coverage in compiled code. *inside* (rings, 6) says whether a face without boundary is inside."""
    d = np.pi / 2 / n
    for r in range(len(ring_off) - 1):
        ring = points[ring_off[r] : ring_off[r + 1]]
        sign = 1.0 if exterior[r] else -1.0
        for f in range(6):
            clipped = grids.clip_to_face(ring, frames[f])
            m = len(clipped)
            if m < 3:
                if inside[r, f]:
                    cover[f] += sign
                continue
            u = np.empty(m + 1)
            v = np.empty(m + 1)
            u[:m] = (clipped[:, 0] + np.pi / 4) / d
            v[:m] = (clipped[:, 1] + np.pi / 4) / d
            u[m], v[m] = u[0], v[0]
            c0, r0 = max(int(np.floor(u.min())), 0), max(int(np.floor(v.min())), 0)
            c1, r1 = min(int(np.ceil(u.max())), n), min(int(np.ceil(v.max())), n)
            c1, r1 = max(c1, c0 + 1), max(r1, r0 + 1)
            starts = np.array([0, m + 1])
            frac = _coverage_kernel(u, v, starts, r1 - r0, c1 - c0, float(c0), float(r0), np.array([sign]))
            cover[f, r0:r1, c0:c1] += sign * frac


def prepare(rings):
    """Unit vectors, and for every ring and face the answer to "is the face inside the ring" if the ring misses it."""
    lon, z = rings.coords[:, 0] / RADIUS, np.clip(rings.coords[:, 1] / RADIUS, -1, 1)
    c = np.sqrt(1 - z * z)
    points = np.column_stack([c * np.cos(lon), c * np.sin(lon), z])
    area = rings._ring_area / RADIUS**2 + 4 * np.pi * rings.whole
    inside = np.zeros((len(area), 6), bool)
    for r in range(len(area)):
        ring = points[rings.ring_off[r] : rings.ring_off[r + 1]]
        for f in range(6):
            if len(grids.clip_to_face(ring, grids.FACES[f])) < 3:
                inside[r, f] = abs(grids.fan_area(ring, -grids.FACES[f, 0]) - area[r]) > 2 * np.pi
    return points, inside


def region_coverage(rings, points, inside, n, area):
    """Area of every region from its coverage of the cells, in steradians."""
    out = []
    for g in range(len(rings.geom_off) - 1):
        a, b = rings.geom_rings[g], rings.geom_rings[g + 1]
        off = rings.ring_off[a : b + 1] - rings.ring_off[a]
        cover = np.zeros((6, n, n))
        coverage_all(points[rings.ring_off[a] : rings.ring_off[b]], off, rings.exterior[a:b], inside[a:b],
                     grids.FACES, n, cover)  # fmt: skip
        out.append((cover.ravel() * area).sum())
    return np.array(out)


def best_of(f, k=5):
    times = []
    for _ in range(k):
        start = time.perf_counter()
        f()
        times.append(time.perf_counter() - start)
    return min(times)


world = data.load_world()
options = MorphOptions(show_progress=False, component_scaling="flow")
morphed = create_flow_cartogram(world, "pop_est", options=options, projection="sphere").to_geodataframe()
rows = []
for label, frame in (("input", world), ("after the morph", morphed)):
    rings = SphereRings(np.asarray(to_plane(frame).geometry.values, dtype=object))
    points, inside = prepare(rings)
    for n in (32, 64, 128):
        area = grids.cubed(n)["area"]
        cubed_area = region_coverage(rings, points, inside, n, area)
        true = rings.compute_areas() / RADIUS**2
        error = np.abs(cubed_area / true - 1)
        cover = np.zeros((6, n, n))
        coverage_all(points, rings.ring_off, rings.exterior, inside, grids.FACES, n, cover)  # compile
        grid = sphere_grid(4 * n)
        values = np.ones(len(true))
        rows.append({
            "state": label, "N": n, "regions": len(true),
            "area_error_median": float(np.median(error)), "area_error_max": float(error.max()),
            "total_area_error": float(abs(cubed_area.sum() / true.sum() - 1)),
            "faces_inside_without_boundary": int(inside.sum()),
            "cubed_ms": 1e3 * best_of(lambda: coverage_all(points, rings.ring_off, rings.exterior, inside,
                                                           grids.FACES, n, np.zeros((6, n, n)))),
            "lonlat_ms": 1e3 * best_of(lambda: rings.density(values, 0.0, grid)),
        })  # fmt: skip
        print(json.dumps(rows[-1]), flush=True)
json.dump(rows, open(sys.argv[1], "w"), indent=1)
