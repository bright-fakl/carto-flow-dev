"""World map, matched units, averaged scaling at width x1, run until converged."""
import sys
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import bench as b, matched, make_figures as M
from run_comb_lib import shapes
C = next(iter(b.load("world")))
matched.WIDTH, matched.SCALE = 1, 1
out, info = matched.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=2000)
print(info["iterations"], info["converged"], info["max_err"], info["mean_err"], round(info["seconds"]), "overlap %", 100 * M.overlap(out)[0], "pairs", M.overlap(out)[1],
      "invalid", sum(not x.is_valid for x in out), shapes(C, out))
fig, axs = plt.subplots(1, 2, figsize=(19, 6))
for ax, G, t in zip(axs, (C["geoms"], out), ("Input", "Result at iteration %d" % info["iterations"]), strict=True):
    M.draw(ax, G, ["#9ecae1"] * len(G), lw=0.3); ax.autoscale_view(); ax.set_title(t)
plt.tight_layout(); plt.savefig("matched_world.png", dpi=90)
