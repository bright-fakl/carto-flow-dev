"""Velocity on the outline of a dense circular region: rasterization, solve and interpolation together.

A cap of uniform density has an exact velocity field. The outline is a polygon of 720 vertices; the error is that of the
velocity at those vertices, which is what moves them.

Usage: python caps.py OUT.json
"""

import json
import sys

import numpy as np

from carto_flow.flow_cartogram.density import _coverage_kernel
from carto_flow.flow_cartogram.sphere_rings import SphereRings, _interpolate
from carto_flow.geo_utils.plane import RADIUS

import grids
import shapely
from solver import Current


def circle(center, radius, m=720):
    """Points around *center*, counterclockwise seen from outside."""
    e1 = grids.unit(np.cross([0.0, 0.0, 1.0] if abs(center[2]) < 0.9 else [1.0, 0.0, 0.0], center))
    e2 = np.cross(center, e1)
    t = np.linspace(0, 2 * np.pi, m, endpoint=False) + 0.0013
    return np.cos(radius) * center + np.sin(radius) * (np.cos(t)[:, None] * e1 + np.sin(t)[:, None] * e2)


def flat(ring, center, radius):
    """The ring as a polygon of the sphere plane, closed along a pole line if it goes around the pole."""
    lon = np.unwrap(np.arctan2(ring[:, 1], ring[:, 0]))
    y = RADIUS * ring[:, 2]
    turn = np.round((lon[-1] + np.angle(np.exp(1j * (lon[0] - lon[-1]))) - lon[0]) / (2 * np.pi))
    if turn == 0:
        return shapely.Polygon(np.column_stack([RADIUS * lon, y]))
    order = np.argsort(np.angle(np.exp(1j * lon)))
    x, y = np.angle(np.exp(1j * lon))[order] * RADIUS, y[order]
    pole = RADIUS * np.sign(center[2])
    half = np.pi * RADIUS
    xs = np.concatenate([[-half], x, [half, half, -half]])
    ys = np.concatenate([[y[0]], y, [y[0], pole, pole]])
    return shapely.Polygon(np.column_stack([xs, ys]))


def exact_velocity(points, center, radius):
    theta = grids.arc(points, center)
    mean = (1 - np.cos(radius)) / 2
    flux = 2 * np.pi * (1 - np.cos(np.minimum(theta, radius))) - mean * 2 * np.pi * (1 - np.cos(theta))
    speed = flux / (2 * np.pi * np.sin(theta))
    away = grids.unit((points @ center)[:, None] * points - center)
    return speed[:, None] * away


def lonlat_velocity(solver, ring, center, radius):
    rings = SphereRings([flat(ring, center, radius)])
    area = rings.compute_areas()
    rho = rings.density(area, 0.0, sphere_grid((solver.shape[1], solver.shape[0])))[0]
    east, north = solver.c.compute(rho)
    lon = np.arctan2(ring[:, 1], ring[:, 0])
    lat = np.arcsin(ring[:, 2])
    trig = solver.c.trig
    return np.array([_interpolate(a, b, east, north, trig) for a, b in zip(lon, lat)]) / RADIUS


def cubed_velocity(made, ghost, ring, radius):
    solver, g = made
    n = g["n"]
    area = 2 * np.pi * (1 - np.cos(radius))
    cover = grids.cubed_coverage([ring], [True], [area], n, _coverage_kernel)
    v = solver.velocity(cover.ravel())
    full = (ghost @ v).reshape(6, n + 2, n + 2, 3)
    out = grids.cubed_interpolate(ring, full, grids.FACES)
    return out - (out * ring).sum(1)[:, None] * ring, cover


from carto_flow.flow_cartogram._sphere import sphere_grid  # noqa: E402

if __name__ == "__main__":
    lonlat = Current(256, 128)
    g = grids.cubed(64)
    cubed = (grids.MeshSolver(g["centers"], g["area"]), g)
    ghost = grids.ghost_matrix(64)
    rng = np.random.default_rng(2)
    at = lambda lat, lon: np.array([np.cos(np.radians(lat)) * np.cos(np.radians(lon)),
                                    np.cos(np.radians(lat)) * np.sin(np.radians(lon)), np.sin(np.radians(lat))])  # fmt: skip
    places = {
        "equator": [at(0.3, 0.4)],
        "latitude 60": [at(60.2, 10.3)],
        "0.5 degrees from a pole": [at(89.5, 33.0)],
        "cube corner": [grids.unit(np.array([1.0, 1.0, 1.0]) + 0.001)],
        "8 random places": list(grids.unit(rng.normal(size=(8, 3)))),
    }
    rows = []
    for degrees in (3, 10, 30):
        r = np.radians(degrees)
        for place, group in places.items():
            record = {"radius_deg": degrees, "center": place}
            for name in ("lon-lat 256x128", "cubed N=64"):
                errors, areas = [], []
                for c in group:
                    ring = circle(c, r)
                    truth = exact_velocity(ring, c, r)
                    scale = np.linalg.norm(truth, axis=1).mean()
                    if name.startswith("lon"):
                        v = lonlat_velocity(lonlat, ring, c, r)
                    else:
                        v, cover = cubed_velocity(cubed, ghost, ring, r)
                        areas.append(abs((cover.ravel() * g["area"]).sum() / (2 * np.pi * (1 - np.cos(r))) - 1))
                    errors.append(np.linalg.norm(v - truth, axis=1) / scale)
                errors = np.concatenate(errors)
                record[name] = {"mean": float(errors.mean()), "max": float(errors.max())}
                if areas:
                    record[name]["coverage_area_error"] = float(max(areas))
            rows.append(record)
            print(json.dumps(record), flush=True)
    json.dump(rows, open(sys.argv[1], "w"), indent=1)
