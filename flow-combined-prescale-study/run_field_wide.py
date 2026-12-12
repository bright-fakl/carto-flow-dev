"""The combs with wider drop-offs of the dissimilarity field, drawn."""
import sys
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import bench as b, field, make_figures as M
C = next(iter(b.load("syn2")))
widths, taus = (1, 3, 6, 12), (0.5, 2)
fig, axs = plt.subplots(len(taus), len(widths), figsize=(19, 8.5))
for i, tau in enumerate(taus):
    for j, w in enumerate(widths):
        field.TAU, field.FIXED, field.WIDTH = tau, None, w
        out, info = field.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=2000)
        ov = 100 * M.overlap(out)[0]
        print(f"width x{w:<2d} tau {tau} it {info['iterations']} conv {info['converged']} overlap {ov:.2g}% share {info['share'][:2].round(2)}", flush=True)
        M.draw(axs[i, j], out[:2], ["#9ecae1", "#fdae6b"], lw=0.5); axs[i, j].autoscale_view()
        axs[i, j].set_title(f"width x{w}, tau {tau}: overlap {ov:.2g}%")
plt.tight_layout(); plt.savefig("field_combs.png", dpi=85)
