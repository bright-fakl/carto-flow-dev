"""Velocity error and solve time of the current sphere solver and of the prototype mesh solver.

The density is a Legendre polynomial P_l of the cosine of the angle from a center, an exact eigenfunction of the
Laplacian wherever the center is, so the velocity is known exactly.

Usage: python solver.py OUT.json
"""

import json
import sys
import time

import numpy as np
from numpy.polynomial import legendre

from carto_flow.flow_cartogram._sphere import SphereVelocityComputer, sphere_grid
from carto_flow.geo_utils.plane import RADIUS

import grids

DEG = 180 / np.pi


def exact(p, center, l):
    x = p @ center
    coef = np.zeros(l + 1)
    coef[l] = 1
    rho = legendre.legval(x, coef)
    d = legendre.legval(x, legendre.legder(coef))
    velocity = -(d / (l * (l + 1)))[:, None] * (center - x[:, None] * p)
    return rho, velocity


class Current:
    def __init__(self, nx, ny):
        self.c = SphereVelocityComputer(sphere_grid((nx, ny)), threads=1)
        self.g = grids.lonlat(nx, ny)
        self.shape = (ny, nx)

    def velocity(self, rho):
        east, north = self.c.compute(rho.reshape(self.shape))
        lon = -np.pi + (np.arange(self.shape[1]) + 0.5) * 2 * np.pi / self.shape[1]
        lat = -np.pi / 2 + (np.arange(self.shape[0]) + 0.5) * np.pi / self.shape[0]
        lo, la = np.meshgrid(lon, lat)
        e = np.stack([-np.sin(lo), np.cos(lo), 0 * lo], -1)
        n = np.stack([-np.sin(la) * np.cos(lo), -np.sin(la) * np.sin(lo), np.cos(la)], -1)
        return ((east[..., None] * e + north[..., None] * n) / RADIUS).reshape(-1, 3)


def cubed_solver(n):
    g = grids.cubed(n)
    return grids.MeshSolver(g["centers"], g["area"]), g


def ico_solver(n):
    g = grids.icosahedral(n)
    return grids.MeshSolver(g["centers"], g["area"]), g


def main():
    rng = np.random.default_rng(1)
    centers = {"pole": [np.array([0.0, 0.0, 1.0])], "elsewhere": list(grids.unit(rng.normal(size=(8, 3))))}
    # the face centers, edge middles and corners of the cube
    centers["cube edge and corner"] = [grids.unit(np.array(c, float)) for c in ([1, 1, 0], [1, 1, 1], [1, 0, 1])]

    cases = []
    for nx, n, ni in ((128, 32, 27), (256, 64, 54), (512, 128, 108)):
        cases += [("lon-lat", f"{nx}x{nx // 2}", Current(nx, nx // 2)), ("cubed", f"N={n}", cubed_solver(n)),
                  ("icosahedral", f"n={ni}", ico_solver(ni))]  # fmt: skip

    rows = []
    for kind, size, made in cases:
        solver, g = made if isinstance(made, tuple) else (made, made.g)
        p, area = g["centers"], g["area"]
        near_pole = np.abs(p[:, 2]) > np.cos(np.radians(10))
        for l in (4, 16, 32):
            for place, group in centers.items():
                rms, worst, polar = [], [], []
                for c in group:
                    rho, v = exact(p, c, l)
                    error = np.linalg.norm(solver.velocity(rho) - v, axis=1)
                    scale = np.sqrt((area * (v**2).sum(1)).sum() / area.sum())
                    rms.append(np.sqrt((area * error**2).sum() / area.sum()) / scale)
                    worst.append(error.max() / scale)
                    polar.append(error[near_pole].max() / scale)
                rows.append({"grid": kind, "size": size, "cells": len(p), "l": l, "center": place,
                             "rms": float(np.mean(rms)), "max": float(np.max(worst)), "max_near_pole": float(np.max(polar))})
                print(json.dumps(rows[-1]), flush=True)
    json.dump(rows, open(sys.argv[1], "w"), indent=1)


if __name__ == "__main__":
    main()
