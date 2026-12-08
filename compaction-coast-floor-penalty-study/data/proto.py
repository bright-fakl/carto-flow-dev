"""Prototype of a one-sided coast-floor penalty for compact_coverage (study 4), on top of PR 236.

The library (src/ of this worktree, branch origin/feat/compaction-coast-floor) is not modified: ``FloorProblem``
subclasses ``Problem`` and ``engine.Problem`` is replaced at run time.

Modes (``MODE['mode']``):

- ``none``: no floor.
- ``barrier``: PR 236 as is (``Problem._hold_coast``).
- ``quad``: E_floor = strength / norm * w * sum_i F_i * 0.5 * s_i^2, s_i = max(0, (F_i - C_i) / F_i).
- ``lin``: E_floor = strength / norm * w * sum_i F_i * s_i (one-sided linear hinge).
- ``combo``: barrier of PR 236 plus ``quad``.
- ``discount``: the earlier coast discount, coast edges of region i weigh 1 - q * f_i in the tension (no floor).

C_i is the coast length of region i: the unshared ring edges of its meshed parts plus the fixed perimeters of its
unmeshed islands. In units of the tension: the pull per unit coast length of a region below its floor is w (lin) or
w * s_i (quad) times the tension of a coast edge (1), so w = 1 cancels the coast tension.
"""

from __future__ import annotations

import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(H), "src"))

import numpy as np  # noqa: E402
import shapely  # noqa: E402
from numba import njit  # noqa: E402

from carto_flow.compaction import engine  # noqa: E402
from carto_flow.compaction import problem as P  # noqa: E402

MODE = {"mode": "none", "w": 0.0}
LOG: list = []  # releases of the current run: (regions that parted, regions that met), from engine history


@njit(cache=True)
def floor_energy(X, ei, ej, coast_edge, er, n_regions, F, C0, c, quad):
    """Penalty and gradient. coast_edge marks unshared ring edges, er the region of each ring edge, C0 a constant coast
    per region (islands), c = strength / norm * w. Returns (E, g, C)."""
    C = C0.copy()
    for k in range(len(ei)):
        if coast_edge[k]:
            i, j = ei[k], ej[k]
            C[er[k]] += np.sqrt((X[j, 0] - X[i, 0]) ** 2 + (X[j, 1] - X[i, 1]) ** 2)
    E = 0.0
    dEdC = np.zeros(n_regions)
    for r in range(n_regions):
        if F[r] > 0 and C[r] < F[r]:
            s = (F[r] - C[r]) / F[r]
            if quad:
                E += c * F[r] * 0.5 * s * s
                dEdC[r] = -c * s
            else:
                E += c * F[r] * s
                dEdC[r] = -c
    g = np.zeros_like(X)
    for k in range(len(ei)):
        if coast_edge[k] and dEdC[er[k]] != 0.0:
            i, j = ei[k], ej[k]
            dx, dy = X[j, 0] - X[i, 0], X[j, 1] - X[i, 1]
            L = max(np.sqrt(dx * dx + dy * dy), 1e-300)
            w = dEdC[er[k]] / L
            g[j, 0] += w * dx
            g[j, 1] += w * dy
            g[i, 0] -= w * dx
            g[i, 1] -= w * dy
    return E, g, C


class FloorProblem(P.Problem):
    def __init__(self, mesh, targets, anchor, coast, outline, strength, coast_weight, border_cost, allow_split=False,
                 protected=frozenset(), release_rel=0.05, coast_floor=None):
        mode = MODE["mode"]
        barrier = coast_floor if mode in ("barrier", "combo") else None
        super().__init__(mesh, targets, anchor, coast, outline, strength, coast_weight, border_cost, allow_split,
                         protected, release_rel, barrier)
        self.coast_edge = ~self.shared
        self.er = mesh.part_region[self.ep].astype(np.int64)
        self.C0 = np.zeros(mesh.n_regions)
        for r, poly in mesh.islands:
            self.C0[r] += poly.length
        self.pen = mode in ("quad", "lin", "combo") and coast_floor is not None and MODE["w"] > 0
        self.quad = mode in ("quad", "combo")
        self.F = np.zeros(mesh.n_regions) if coast_floor is None else np.asarray(coast_floor, float)
        if mode == "discount" and coast_floor is not None:
            # coast_floor carries q * f_i * 2 sqrt(pi T_i); recover mu_i = q * f_i
            mu = self.F / (2 * np.sqrt(np.pi * self.Tr))
            self.tension = np.where(self.shared, self.tension, 1.0 - mu[self.er])

    def floor_terms(self, X):
        return floor_energy(X, self.ei, self.ej, self.coast_edge, self.er, self.mesh.n_regions, self.F, self.C0,
                            self.strength / self.norm * MODE["w"], self.quad)

    def energy(self, X):
        E, g = super().energy(X)
        if self.pen and np.isfinite(E):
            Ef, gf, _ = self.floor_terms(X)
            return E + Ef, g + gf
        return E, g


_orig_apply = engine._apply


def _apply_logged(problem, X, anchor, releases, arms, history, protected):
    before = set(history)
    out = _orig_apply(problem, X, anchor, releases, arms, history, protected)
    for parted, joined in history - before:
        LOG.append((tuple(sorted(parted)), tuple(sorted(joined))))
    return out


engine.Problem = FloorProblem
engine._apply = _apply_logged


def run(geoms, mode, q, w=0.0, strength=1.0, coast_weight=0.0, release=0.05):
    """Run the engine with a floor variant. Returns (geometries, seconds, stats)."""
    import time

    MODE["mode"], MODE["w"] = mode, float(w)
    LOG.clear()
    geoms = list(shapely.force_2d(np.asarray(geoms, dtype=object)))
    targets = shapely.area(np.asarray(geoms, dtype=object))
    t0 = time.perf_counter()
    res = engine.compact(geoms, targets, strength, coast_weight, 1.0, release, False, q if mode != "none" else 0.0)
    dt = time.perf_counter() - t0
    stats = dict(rounds=res.rounds, iterations=res.iterations, finished=res.finished, releases=list(LOG))
    return np.asarray(res.geometries, dtype=object), dt, stats
