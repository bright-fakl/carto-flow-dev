"""Stiffness-weighted solve that wants the strain of the blended scaling fields, against the blend alone.
Argument: case."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import make_figures as M, elastic, gfield
from run_ls_cases import cases

case = sys.argv[1]
C = next(c for c in cases() if c["case"] == case)
res = {}
for width in (1, 4, 8):
    for name in ("blend alone", "stiff solve", "stiff solve, rotation kept"):
        geoms = list(C["geoms"])
        if name == "blend alone":
            gfield.GRID, gfield.FIXED, gfield.REFRESH, gfield.WIDTH = 1024, 0.0, 0, width
            out, info = gfield.combined_morph(geoms, C["values"], C["comps"], ell=0.02, every=3, n_iter=2000)
        else:
            out, info = elastic.morph(geoms, C["values"], C["comps"], cells=256, margin=0.05, k_water=1e-4, blend=width,
                                      rot=1.0 if "rotation" in name else 0.0)
        sim = [round(float(M.iou_similarity(M.normalize(a), M.normalize(shapely.make_valid(x)))), 2) for a, x in zip(geoms, out)][:2]
        print(f"{case:8s} {name:27s} width x{width} it {info['iterations']:4d} conv {info['converged']} overlap {100 * M.overlap(out)[0]:.2g}% "
              f"invalid {sum(not x.is_valid for x in out)} gap {out[0].distance(out[1]):.3f} (input {geoms[0].distance(geoms[1]):.3f}) shapes {sim}", flush=True)
        res[case, name, width] = out
        res[case, "input"] = geoms
        pickle.dump(res, open(f"elastic_blend_{case}.pkl", "wb"))
