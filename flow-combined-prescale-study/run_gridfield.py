"""Blended scaling with push, per vertex against on the grid. Arguments: case width gridfield(0/1)."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import bench as b, gfield, make_figures as M
from run_ls_cases import cases
from run_comb_lib import shapes
from run_strength import report

case, width, on_grid = sys.argv[1], float(sys.argv[2]), bool(int(sys.argv[3]))
C = next(iter(b.load(case))) if case in ("us", "world") else next(c for c in cases() if c["case"] == case)
gfield.GRID, gfield.FIXED, gfield.REFRESH, gfield.WIDTH, gfield.GRIDFIELD = 1024, 0.0, 0, width, on_grid
geoms = list(C["geoms"])
out, info = gfield.combined_morph(geoms, C["values"], C["comps"], ell=0.02, every=3, n_iter=2000, push=True)
label = f"{case:8s} x{width:g} {'grid  ' if on_grid else 'vertex'}"
if case == "world":
    report(label, C, out, info)
else:
    sim = shapes(C, out).get("Alaska") if case == "us" else [round(float(M.iou_similarity(M.normalize(a), M.normalize(shapely.make_valid(x)))), 2) for a, x in zip(geoms, out)][:2]
    print(f"{label} it {info['iterations']:4d} conv {info['converged']} overlap {100 * M.overlap(out)[0]:.2g}% invalid {sum(not x.is_valid for x in out)} "
          f"gap {out[0].distance(out[1]):.3f} shapes {sim} seconds {info['seconds']:.0f}", flush=True)
print(f"{label} total {info['seconds']:.0f} s of which grid field {info['grid_seconds']:.0f} s", flush=True)
pickle.dump((list(C["geoms"]), out), open(f"gridfield_{case}_{width:g}_{int(on_grid)}.pkl", "wb"))
