"""Scaling solved for as well, without and with the input gap as a floor."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import make_figures as M, ls
from run_ls_cases import cases
res = {}
for C in cases():
    for floor in (0.0, 0.2):
        for mode, free in (("within", True), ("full", False)):
            ls.FLOOR = floor
            geoms = list(C["geoms"])
            out, info = ls.morph(geoms, C["values"], C["comps"], mode=mode, free_s=free)
            sim = [round(float(M.iou_similarity(M.normalize(a), M.normalize(shapely.make_valid(x)))), 2) for a, x in zip(geoms, out)][:2]
            print(f"{C['case']:8s} {mode:6s} free {int(free)} floor {floor} it {info['iterations']:4d} conv {info['converged']} overlap {100 * M.overlap(out)[0]:.2g}% "
                  f"gap {out[0].distance(out[1]):.3f} (input {geoms[0].distance(geoms[1]):.3f}) shapes {sim} share {info['share'][:2].tolist()}", flush=True)
            res[C["case"], mode, free, floor] = out
            pickle.dump(res, open("ls_floor.pkl", "wb"))
