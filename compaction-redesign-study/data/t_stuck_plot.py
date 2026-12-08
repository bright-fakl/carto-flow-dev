import matplotlib
import numpy as np
import shapely

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import lib2

import carto_flow.compaction.engine as E
import carto_flow.compaction.solver as S
from carto_flow.compaction.problem import Problem

g = lib2.data()["sa"]
geoms = list(shapely.force_2d(np.asarray(g.geometry.values, dtype=object)))
targets = shapely.area(np.asarray(geoms, dtype=object))
mesh = E.build_mesh(geoms)
outline = E._outline_segments(mesh)
pb = Problem(mesh, targets, mesh.X.copy(), mesh.outline.copy(), outline, 1.0, 0.0, 1.0, False, set())
X = np.load(lib2.H + "/data/stuck_X.npy")
sf = S._Safety(pb)
cl = sf.clearance(X)
f, axs = plt.subplots(1, 2, figsize=(12, 8))
for ax, lim in zip(axs, [None, "zoom"]):
    for i, ids in enumerate(mesh.arcs):
        c = "r" if pb.releasable[i] else ("b" if pb.sides[i][0] == -1 or pb.sides[i][1] == -1 else "k")
        ax.plot(X[ids, 0], X[ids, 1], "-", color=c, lw=0.8)
    p = cl < 0.01 * pb.h
    ax.plot(X[p, 0], X[p, 1], "o", ms=3, color="orange")
    ax.set_aspect("equal")
    if lim:
        P = X[p]
        ax.set_xlim(P[:, 0].min() - 3e5, P[:, 0].max() + 3e5)
        ax.set_ylim(P[:, 1].min() - 3e5, P[:, 1].max() + 3e5)
f.savefig(lib2.H + "/figs/t_stuck.png", dpi=110)
print(sorted(set(np.round(X[p] / 1e5).astype(int).tolist().__iter__().__class__.__name__)))
