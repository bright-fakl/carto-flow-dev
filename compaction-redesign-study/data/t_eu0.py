"""Why is Europe not compacted at strength <= 0.1 or coast_weight 0? Trace the first solve."""
import sys

import numpy as np
import shapely

import lib2

import carto_flow.compaction.engine as E
import carto_flow.compaction.solver as S
from carto_flow.compaction.problem import Problem

case = sys.argv[1]
s, cw = float(sys.argv[2]), float(sys.argv[3])
g = lib2.data()[case]
geoms = list(shapely.force_2d(np.asarray(g.geometry.values, dtype=object)))
targets = shapely.area(np.asarray(geoms, dtype=object))
mesh = E.build_mesh(geoms)
outline = E._outline_segments(mesh)
pb = Problem(mesh, targets, mesh.X.copy(), mesh.outline.copy(), outline, s, cw, 1.0, False, set())
sf = S._Safety(pb)
X0 = mesh.X.copy()
X = S._reach_areas(pb, sf, X0.copy())
print("reach areas moved", np.abs(X - X0).max() / pb.h, "area err", np.max(np.abs(pb.part_area(X) / pb.Tp - 1)))
sol = S.solve(pb, 600)
L = pb.arc_lengths(sol.X)
print("iterations", sol.iterations, "releases", sol.releases, "moved 95%", np.percentile(np.linalg.norm(sol.X - X0, axis=1), 95) / pb.h)
e0, _ = pb.energy(X)
e1, _ = pb.energy(sol.X)
print("energy", e0, e1)
r = E.compact(geoms, targets, s, cw, 1.0, False, True)
print("rounds", r.rounds, "iterations", r.iterations, "finished", r.finished)
