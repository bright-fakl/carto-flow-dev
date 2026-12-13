"""World map, 1024 cells: scaling strength and the push apart, with the sea gaps between groups.
Arguments: variant (full: morph plus strength x scaling; within: scaling gets `strength` of each group's size change) strength push(0/1)."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import bench as b, gfield, matched, make_figures as M
from run_comb_lib import shapes


def group_gaps(C, geoms):
    G = [shapely.union_all(shapely.make_valid(np.array(geoms, dtype=object)[list(idx)])) for idx in C["comps"]]
    return {(i, j): G[i].distance(G[j]) / 1000 for i in range(len(G)) for j in range(i + 1, len(G))}


def report(label, C, out, info):
    N = C["names"]
    before, after = group_gaps(C, C["geoms"]), group_gaps(C, out)
    near = [p for p, d in before.items() if 0 < d < 500]  # neighbors across water
    big = max(range(len(C["comps"])), key=lambda k: len(C["comps"][k]))
    def gap(name):
        k = next(k for k, idx in enumerate(C["comps"]) if N.index(name) in idx)
        return after[min(k, big), max(k, big)]
    sh = {k[:6]: s for k, s in shapes(C, out).items() if k[:5] in ("Antar", "Green", "Russi", "Canad", "Japan", "Taiwa")}
    print(f"{label:22s} it {info.get('iterations', 0):4d} conv {info.get('converged')} max {info.get('max_err', 0):.3g} overlap {100 * M.overlap(out)[0]:.2g}% "
          f"invalid {sum(not x.is_valid for x in out)} touching {sum(after[p] < 1 for p in near)}/{len(near)} median gap ratio {np.median([after[p] / before[p] for p in near]):.2f} "
          f"japan {gap('Japan'):.0f} km taiwan {gap('Taiwan'):.0f} km {sh}", flush=True)


if __name__ == "__main__":
    variant, strength, push = sys.argv[1], float(sys.argv[2]), bool(int(sys.argv[3]))
    C = next(iter(b.load("world")))
    g, v, comps = list(C["geoms"]), C["values"], C["comps"]
    if variant == "within":
        gfield.GRID, gfield.FIXED, gfield.WIDTH, gfield.REFRESH = 1024, 1 - strength, 1, 0
        out, info = gfield.combined_morph(g, v, comps, ell=0.02, every=3, n_iter=2000, push=push)
    else:
        matched.GRID, matched.WIDTH, matched.SCALE, matched.SUM = 1024, 1, strength, False
        out, info = matched.combined_morph(g, v, comps, ell=0.02, every=3, n_iter=2000, push=push)
    report(f"{variant} {strength:g}{' push' if push else ''}", C, out, info)
    pickle.dump((out, info), open(f"strength_{variant}_{strength:g}_{int(push)}.pkl", "wb"))
