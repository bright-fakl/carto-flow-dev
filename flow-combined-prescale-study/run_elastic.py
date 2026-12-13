"""Stiffness-weighted solve on the squares and combs. Arguments: cells [solver]."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import make_figures as M, elastic
from run_ls_cases import cases

VARIANTS = (("constant stiffness", dict(k_water=1.0)), ("soft water 0.01", dict(k_water=1e-2)), ("soft water 0.0001", dict(k_water=1e-4)),
            ("soft water, stiff channels", dict(k_water=1e-4, k_channel=1.0)),
            ("soft water, boxed-in parts", dict(k_water=1e-4, room=0.6)),
            ("soft water, no rotation", dict(k_water=1e-4, rot=1.0)),
            ("soft water, no rotation, boxed-in", dict(k_water=1e-4, rot=1.0, room=0.6)))
cells, solver = int(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "direct"
res = {}
only = sys.argv[3].split("|") if len(sys.argv) > 3 else None
for C in cases():
    for name, kw in (v for v in VARIANTS if only is None or f"{C['case']}:{v[0]}" in only):
        kw = dict(kw, margin=0.05)
        geoms = list(C["geoms"])
        out, info = elastic.morph(geoms, C["values"], C["comps"], cells=cells, solver=solver, **kw)
        sim = [round(float(M.iou_similarity(M.normalize(a), M.normalize(shapely.make_valid(x)))), 2) for a, x in zip(geoms, out)][:2]
        print(f"{C['case']:8s} {name:27s} grid {info['grid']} cell {info['cell']:.3f} it {info['iterations']:4d} conv {info['converged']} max {info['max_err']:.3g} "
              f"overlap {100 * M.overlap(out)[0]:.2g}% invalid {sum(not x.is_valid for x in out)} gap {out[0].distance(out[1]):.3f} (input {geoms[0].distance(geoms[1]):.3f}) "
              f"shapes {sim} solve {info['per_solve']:.2f} s x{info['solves']} total {info['seconds']:.0f} s", flush=True)
        res[C["case"], name] = out
        res[C["case"], "input"] = geoms
        pickle.dump(res, open(f"elastic_{cells}_{solver}{'_' + str(abs(hash(sys.argv[3])) % 10**6) if only else ''}.pkl", "wb"))
