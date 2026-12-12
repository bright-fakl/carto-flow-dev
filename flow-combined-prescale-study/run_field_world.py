"""World map: the dissimilarity field with blending at about 200 km."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import bench as b, field, make_figures as M
from run_comb_lib import shapes
C = next(iter(b.load("world")))
res = {}
for label, tau, fwidth in (("field 200 km, tau 0.5", 0.5, 1), ("field 200 km, tau 2", 2, 1), ("field 200 km, tau 5", 5, 1), ("field 600 km, tau 2", 2, 3)):
    field.TAU, field.FIXED, field.WIDTH, field.FWIDTH = tau, None, 1, fwidth
    out, info = field.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=2000)
    sh = {k[:6]: s for k, s in shapes(C, out).items() if k[:5] in ("Antar", "Green", "Alask", "Russi", "Canad", "Japan", "Taiwa")}
    s = info["share"]
    over = sum(1 for h in [0] for _ in [0])
    print(f"{label:24s} it {info['iterations']:4d} conv {info['converged']} max {info['max_err']:.3g} mean {info['mean_err']:.3g} overlap {100 * M.overlap(out)[0]:.2g}% "
          f"invalid {sum(not x.is_valid for x in out)} share mean {s.mean():.2f} greenland share {s[C['names'].index('Greenland')]:.2f} {info['seconds']:.0f} s {sh}", flush=True)
    res[label] = out
    pickle.dump(res, open("field_world.pkl", "wb"))
