"""Why does the descent stop at strength 1, coast_weight 0, without thin-arm cuts? Count the reasons of rejected steps."""
from collections import Counter

import numpy as np
import shapely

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
print("arcs", len(mesh.arcs), "releasable", pb.releasable.sum(), "h", pb.h)

safety = S._Safety(pb)
X = S._reach_areas(pb, safety, mesh.X.copy())
step_size = 0.1
energy, gradient = pb.energy(X)
why = Counter()
E0 = energy
it = 0
prepared = None
while it < 6000 and step_size > 1e-6:
    it += 1
    clearance = safety.clearance(X)
    if prepared is None or it % 5 == 1:
        prepared = pb.prepare(X, clearance)
    direction = -pb.tangent(gradient, prepared)
    alpha = step_size * pb.h / max(np.percentile(np.linalg.norm(direction, axis=1), 95), 1e-300)
    step = S._limit(alpha * direction, 0.4 * pb.h)
    new = None
    reason = "unsafe"
    for _ in range(6):
        result = safety.check(step)
        if result is None:
            reason = "too long"
            break
        if result[0] == 0:
            cand = pb.project(X + step, pb.Tp, prepared)
            result = safety.check(cand - X)
            if result is not None and result[0] == 0:
                new = cand
                break
            reason = "unsafe after projection"
        if result is None:
            break
        step = safety.damp(step, result)
    if new is not None:
        ne, ng = pb.energy(new)
        if not ne < energy:
            reason, new = "energy", None
        elif not pb.arcs_ok(new):
            reason, new = "arcs", None
        elif not S._areas_held(pb, new, X):
            reason, new = "areas", None
    if new is None:
        why[reason] += 1
        step_size *= 0.5
        continue
    why["ok"] += 1
    X, energy, gradient = new, ne, ng
    step_size = min(step_size * 1.2, 0.45)
    L = pb.arc_lengths(X)
    rel = np.where(pb.releasable & (L < pb.release_length) & (L < 0.5 * pb.L0))[0]
    if len(rel):
        print("release at", it, rel)
        break
print("iterations", it, "energy", E0, "->", energy, "step", step_size, dict(why))
pinned = (safety.clearance(X) < 0.01 * pb.h).sum()
print("pinned vertices", pinned, "of", len(X))
# gradient size in the area-preserving metric
d = pb.tangent(gradient, pb.prepare(X, safety.clearance(X)))
nd = np.linalg.norm(d, axis=1)
print("tangent norm pct 50/95/max", np.percentile(nd, [50, 95, 100]))
np.save(lib2.H + "/data/stuck_X.npy", X)
