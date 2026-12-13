"""Stiffer land next to another group, with and without asking that land for no change. Argument: case."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import make_figures as M, elastic
from run_ls_cases import cases

VARIANTS = (("even land", dict()), ("stiff x100", dict(land_stiff=100.0)), ("stiff x10, no change there", dict(land_stiff=10.0, room=1.2)),
            ("stiff x100, no change there", dict(land_stiff=100.0, room=1.2)), ("stiff x100, no change, wider", dict(land_stiff=100.0, room=2.0, stiff_reach=2.0)))
case = sys.argv[1]
C = next(c for c in cases() if c["case"] == case)
res = {}
for name, kw in VARIANTS:
    geoms = list(C["geoms"])
    out, info = elastic.morph(geoms, C["values"], C["comps"], cells=256, margin=0.05, k_water=1e-4, rot=1.0, **kw)
    sim = [round(float(M.iou_similarity(M.normalize(a), M.normalize(shapely.make_valid(x)))), 2) for a, x in zip(geoms, out)][:2]
    print(f"{case:8s} {name:29s} it {info['iterations']:4d} conv {info['converged']} max {info['max_err']:.3g} overlap {100 * M.overlap(out)[0]:.2g}% "
          f"invalid {sum(not x.is_valid for x in out)} gap {out[0].distance(out[1]):.3f} (input {geoms[0].distance(geoms[1]):.3f}) shapes {sim}", flush=True)
    res[case, name] = out
    res[case, "input"] = geoms
    pickle.dump(res, open(f"elastic_land_{case}.pkl", "wb"))
