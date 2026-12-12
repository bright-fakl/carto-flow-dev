"""Area error per iteration on the world map, matched units, over 2000 iterations."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import bench as b, matched
C = next(iter(b.load("world")))
runs = {}
for label, scale, width in (("morph alone", 0, 1), ("averaged scaling, width x1", 1, 1), ("averaged scaling, width x6", 1, 6)):
    matched.WIDTH, matched.SCALE = width, scale
    out, info = matched.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=2000)
    h = np.array(info["hist"]); runs[label] = h
    print(f"{label:28s} it {info['iterations']} conv {info['converged']} best it {info['best_iteration']} best max {info['max_err']:.3g} {info['seconds']:.0f} s", flush=True)
    for it in (100, 300, 700, 1000, 1500, len(h) - 1):
        if it < len(h):
            w = int(h[it, 2])
            print(f"    it {it:5d} max {h[it,0]:9.3g}% mean {h[it,1]:6.3g}% worst region {w} area/target {h[it,3]:.3g}")
    pickle.dump(runs, open("history.pkl", "wb"))
fig, axs = plt.subplots(1, 2, figsize=(14, 4.5))
for ax, j, name in zip(axs, (0, 1), ("max", "mean"), strict=True):
    for label, h in runs.items():
        ax.semilogy(h[:, j], label=label, lw=1)
    ax.axhline((10, 5)[j], color="black", lw=0.8, ls=":")
    ax.set_title(f"World: {name} area error (%), dotted: the stopping tolerance"); ax.set_xlabel("iteration")
axs[0].legend()
plt.tight_layout(); plt.savefig("history_world.png", dpi=90)
