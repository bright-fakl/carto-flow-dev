"""Debug prototype Z: run one setting, then show the final mesh with pinched vertices and short borders."""
import sys

import matplotlib
import numpy as np
import shapely

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import lib2
import zengine
import carto_flow.compaction.solver as S

kw = eval("dict(" + sys.argv[1] + ")")
case = kw.pop("case", "sa")
state = {}
orig_solve = zengine.solve


def spy(problem, it):
    sol = orig_solve(problem, it)
    state["p"], state["X"] = problem, sol.X
    return sol


zengine.solve = spy
log = []
g, dt, st = zengine.run_z(case, log=log, **kw)
print(st)
for e in log:
    print(e)
p, X = state["p"], state["X"]
sf = S._Safety(p)
cl = sf.clearance(X)
arms = zengine.find_thin_arms(p, X, 0.5 * kw.get("release", 0.05))
print("arms pending", [(a[0], a[1], len(a[2]), len(a[3]), a[4]) for a in arms])
L = p.arc_lengths(X)
for i in np.where(p.can_release & (L < 2 * p.release_length))[0]:
    print("short arc", i, L[i] / p.release_length[i], p.arc_key(i))
f, ax = plt.subplots(figsize=(8, 10))
for i, ids in enumerate(p.mesh.arcs):
    c = "r" if p.can_release[i] else ("b" if -1 in p.sides[i] else "k")
    ax.plot(X[ids, 0], X[ids, 1], "-", color=c, lw=0.7)
pin = cl < 0.01 * p.h
ax.plot(X[pin, 0], X[pin, 1], "o", ms=3, color="orange")
for a in arms:
    ax.plot(*X[a[1]], "x", ms=10, color="g")
ax.set_aspect("equal")
f.savefig(lib2.H + "/figs/t_zdbg.png", dpi=100)

# why does a pending zip fail?
from carto_flow.compaction.surgery import rings_valid  # noqa: E402

for ri, tip, fw, bw, w in arms:
    rings = [(r, q, [int(v) for v in ids]) for r, q, ids in p.mesh.rings]
    pos, anc = list(X), list(X)
    owner = p.owner
    print("ring", ri, "region", p.mesh.rings[ri][0], "tip", tip, "deg", len(p.phases[tip]), "fw", fw, "bw", bw)
    print(" ahead", owner.get((fw[1], fw[0]), -1), "behind", owner.get((bw[0], bw[1]), -1))
    ch = zengine.retract_any(rings, pos, anc, p, X, ri, tip, fw, bw)
    print(" changed", ch)
    if ch:
        sides = {owner.get((fw[1], fw[0]), -1), owner.get((bw[0], bw[1]), -1)}
        parts = {p.mesh.rings[ri][1]} | {q for q in sides if q != -1}
        for q in parts:
            print("  part", q, rings_valid(rings, np.asarray(pos), {q}))
        print("  all", rings_valid(rings, np.asarray(pos), parts))
