"""The weighting field from three Gaussian filters of the groups' required size change (water excluded)."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import bench as b, gfield, make_figures as M
from run_comb_lib import shapes
res = {}
for C in b.load("syn2,syn0,syn1,syn3,us"):
    comb = C["case"] == "syn2"
    for width in ((1, 6) if comb else (1,)):
        for sigma in ((0.25, 0.5, 1, 2) if comb else ((200e3, 600e3) if C["case"] == "us" else (0.5, 2))):
            gfield.WIDTH, gfield.SIGMA, gfield.TAU, gfield.FIXED = width, sigma, 0.5, None
            out, info = gfield.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=2000)
            s = info["share"]
            print(f"{C['case']:5s} blend x{width} sigma {sigma:<8g} it {info['iterations']:4d} conv {info['converged']} overlap {100 * M.overlap(out)[0]:.2g}% "
                  f"invalid {sum(not x.is_valid for x in out)} share first two {s[:2].round(2)} mean {s.mean():.2f} field {1000 * info['field_seconds']:.0f} ms total {info['seconds']:.1f} s {shapes(C, out).get('Alaska', '') if C['shapes'] else ''}", flush=True)
            res[C["case"], width, sigma] = out
pickle.dump(res, open("gfield_small.pkl", "wb"))
fig, axs = plt.subplots(2, 4, figsize=(19, 8.5))
for i, width in enumerate((1, 6)):
    for ax, sigma in zip(axs[i], (0.25, 0.5, 1, 2), strict=True):
        M.draw(ax, res["syn2", width, sigma][:2], ["#9ecae1", "#fdae6b"], lw=0.5); ax.autoscale_view()
        ax.set_title(f"blend width x{width}, field sigma {sigma}")
plt.tight_layout(); plt.savefig("gfield_combs.png", dpi=85)
