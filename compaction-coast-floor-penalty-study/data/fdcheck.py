"""Finite-difference check of the floor penalty gradient (and of the total energy with it) on the SA mesh."""

import os
import pickle

os.environ.setdefault("NUMBA_NUM_THREADS", "2")
import numpy as np  # noqa: E402
import shapely  # noqa: E402

import proto  # noqa: E402
from carto_flow.compaction import engine  # noqa: E402
from carto_flow.compaction.mesh import build_mesh  # noqa: E402

DATA = "/home/fakl/carto-flow/.claude/worktrees/agent-a78b8d8a48017a7dd/study3/data/data.pkl"
g = list(shapely.force_2d(np.asarray(pickle.load(open(DATA, "rb"))["sa"].geometry.values, dtype=object)))
mesh = build_mesh(g)
targets = shapely.area(np.asarray(g, dtype=object))
rng = np.random.default_rng(0)
for mode in ("quad", "lin"):
    proto.MODE.update(mode=mode, w=3.0)
    floor = 0.8 * engine.coast_share(g) * 2 * np.sqrt(np.pi * targets)
    pr = proto.FloorProblem(mesh, targets, mesh.X.copy(), mesh.outline.copy(), engine._outline_segments(mesh), 1.0, 3.0,
                            1.0, coast_floor=floor)
    X = mesh.X + 0.05 * pr.h * rng.standard_normal(mesh.X.shape)
    _, _, C = pr.floor_terms(X)
    pr.F = np.where(np.arange(len(C)) % 2 == 0, 1.3 * C, 0.7 * C)  # half the regions below their floor
    E, G = pr.floor_terms(X)[:2]
    Et, Gt = pr.energy(X)
    eps = 1e-4 * pr.h
    idx = rng.choice(len(X), 300, replace=False)
    num, numt, ana, anat = [], [], [], []
    for v in idx:
        for c in range(2):
            Xp, Xm = X.copy(), X.copy()
            Xp[v, c] += eps
            Xm[v, c] -= eps
            num.append((pr.floor_terms(Xp)[0] - pr.floor_terms(Xm)[0]) / (2 * eps))
            numt.append((pr.energy(Xp)[0] - pr.energy(Xm)[0]) / (2 * eps))
            ana.append(G[v, c])
            anat.append(Gt[v, c])
    num, ana, numt, anat = map(np.asarray, (num, ana, numt, anat))
    nz = np.abs(ana) > 0
    print(f"{mode}: penalty E {E:.4e}; {nz.sum()} of {len(ana)} nonzero components; "
          f"max |fd - grad| / max |grad| = {np.max(np.abs(num - ana)) / np.max(np.abs(ana)):.2e}; "
          f"total energy: {np.max(np.abs(numt - anat)) / np.max(np.abs(anat)):.2e}")
    # directional derivative along a random direction
    d = rng.standard_normal(X.shape)
    for e in (1e-3, 1e-4, 1e-5):
        h = e * pr.h
        fd = (pr.floor_terms(X + h * d)[0] - pr.floor_terms(X - h * d)[0]) / (2 * h)
        print(f"   directional, eps {e:.0e} h: fd {fd:.6e} grad {np.sum(G * d):.6e} rel {abs(fd / np.sum(G * d) - 1):.1e}")
