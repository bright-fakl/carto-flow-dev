import sys
import numpy as np, shapely
import lib
import carto_flow.compaction.engine as E
from carto_flow.compaction.mesh import WATER
nm = list(lib.data()["sa"].name)
orig_plan = E._plan
rnd = [0]
def plan(problem, X, releases, retractions, cut):
    rnd[0] += 1
    ops = orig_plan(problem, X, releases, retractions, cut)
    reg = problem.mesh.part_region
    desc = []
    for kind, t, fb in ops:
        if kind == "exchange":
            l, r, k, m = problem.kind[t]
            L = problem.arc_lengths(X)[t]
            desc.append(f"exchange {nm[reg[l]]}|{nm[reg[r]]} (ends {[nm[reg[x]] if x != WATER else 'water' for x in (k, m)]}) L={L/1e3:.0f}km rel={L/problem.release_length[t]:.2f}xrel fallback_tip={'y' if fb else 'n'}")
        else:
            ri, junction, f, b = t
            desc.append(f"retract region {nm[problem.mesh.rings[ri][0]]} tip at {X[junction].round(-3)} walk {len(f)}/{len(b)}")
    print(f"round {rnd[0]}: releases={len(releases)} ops={len(ops)}", *["\n    " + d for d in desc])
    return ops
E._plan = plan
orig_apply = E._apply
def ap(problem, X, anchor, ops, retractions, history, protected):
    out = orig_apply(problem, X, anchor, ops, retractions, history, protected)
    print("   applied", out[3], "retractions", {nm[r]: v for r, v in retractions.items()})
    return out
E._apply = ap
k = float(sys.argv[1]); cut = sys.argv[2] != "nocut"
g, dt, w = lib.run("sa", stickiness=k, cut=cut)
print("time", dt)
