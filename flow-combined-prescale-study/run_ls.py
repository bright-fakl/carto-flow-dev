"""Least-squares translations (and scalings) on two squares and on the combs, against the blended loops."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
from shapely.geometry import box
import make_figures as M, bench as b, gfield, matched, ls
from carto_flow.geo_utils.prescale import compute_connected_components


def combs(gap):
    lower = shapely.union_all([box(0, 0, 10, 1)] + [box(2*k, 1, 2*k + 1 - gap, 6) for k in range(5)])
    upper = shapely.union_all([box(0, 7, 10, 8)] + [box(2*k + 1, 1 + gap, 2*k + 2 - gap, 7) for k in range(5)])
    return lower, upper


# the hand-calculated case: two squares of width 2, 0.5 apart, both growing 1.5 times in width
two = [np.array([(x, y) for x in np.arange(x0, x0 + 2.001, 0.05) for y in (0, 2)] + [(x, y) for y in np.arange(0, 2.001, 0.05) for x in (x0, x0 + 2)]) for x0 in (0, 2.5)]
L = np.sqrt(8)
ls.MU, ls.G0 = 1e-6, 0.01
for grow in (False, True):
    ls.GROW, ls.REACH = grow, 0.19  # only the facing sides
    s, t = ls.solve(two, np.array([(1, 1), (3.5, 1)]), np.array([4.0, 4.0]), np.array([0.5, 0.5]), [np.zeros_like(p) for p in two], L, False)
    print(f"two squares, gaps {'grow' if grow else 'held'}: translations x {t[:, 0].round(3)}", flush=True)
ls.MU, ls.REACH, ls.G0, ls.GROW = 0.01, 0.15, 0.01, False

cases = [c for c in b.load("syn3,syn2")]
base = next(c for c in cases if c["case"] == "syn2")
g = combs(0.02)
# the same two far squares and values as the combs case
g2 = list(g) + list(base["geoms"][2:])
cases.append(dict(case="comb0.02", geoms=g2, values=base["values"], comps=compute_connected_components(g2)[1], shapes=[]))

gfield.GRID = matched.GRID = ls.GRID
gfield.FIXED, gfield.WIDTH, gfield.REFRESH, matched.SCALE, matched.SUM = 0.0, 1, 0, 1, False
res = {}
for C in cases:
    for name in ("ls full", "ls within", "ls within, free scaling"):
        geoms, values, comps = list(C["geoms"]), C["values"], C["comps"]
        if name == "blend full":
            matched.WIDTH = 6 if C["case"] != "syn3" else 1
            out, info = matched.combined_morph(geoms, values, comps, ell=0.02, every=3, n_iter=2000)
        elif name == "blend within":
            out, info = gfield.combined_morph(geoms, values, comps, ell=0.02, every=3, n_iter=2000)
        else:
            out, info = ls.morph(geoms, values, comps, mode="full" if "full" in name else "within", free_s="free" in name)
        sim = [round(float(M.iou_similarity(M.normalize(a), M.normalize(shapely.make_valid(x)))), 2) for a, x in zip(geoms, out)]
        print(f"{C['case']:8s} {name:24s} it {info['iterations']:4d} conv {info['converged']} max {info['max_err']:.3g} overlap {100 * M.overlap(out)[0]:.2g}% "
              f"invalid {sum(not x.is_valid for x in out)} gap {out[0].distance(out[1]):.3f} (input {geoms[0].distance(geoms[1]):.3f}) shapes {sim}"
              + (f" share {info['share'].tolist()} solve {info['solve_seconds']:.1f} s" if name.startswith("ls") else ""), flush=True)
        res[C["case"], name] = out
    res[C["case"], "input"] = list(C["geoms"])
    pickle.dump(res, open("ls_small3.pkl", "wb"))
