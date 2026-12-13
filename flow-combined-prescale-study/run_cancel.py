"""Combs: blended scaling fields at several widths, without (B) and with (A) the morph."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M, gfield, matched
from run_ls_cases import cases

widths = (0.5, 1, 2, 4, 8)
gfield.GRID = matched.GRID = 1024
gfield.FIXED, gfield.REFRESH, matched.SCALE, matched.SUM = 0.0, 0, 1, False
res = {}
for C in (c for c in cases() if c["case"] != "syn3"):
    for name, mod in (("scaling only", gfield), ("morph + scaling", matched)):
        for w in widths:
            mod.WIDTH = w
            geoms = list(C["geoms"])
            out, info = mod.combined_morph(geoms, C["values"], C["comps"], ell=0.02, every=3, n_iter=2000)
            L = np.sqrt(sum(g.area for g in geoms))
            sim = [round(float(M.iou_similarity(M.normalize(a), M.normalize(shapely.make_valid(x)))), 2) for a, x in zip(geoms, out)][:2]
            print(f"{C['case']:8s} {name:15s} width x{w:<3g} ({0.773 * 0.02 * w * L:.2f}) it {info['iterations']:4d} conv {info['converged']} overlap {100 * M.overlap(out)[0]:.2g}% "
                  f"gap {out[0].distance(out[1]):.3f} shapes {sim}", flush=True)
            res[C["case"], name, w] = out
fig, axs = plt.subplots(4, len(widths), figsize=(20, 14))
rows = [(c, n) for c in ("syn2", "comb0.02") for n in ("scaling only", "morph + scaling")]
for row, (case, name) in zip(axs, rows, strict=True):
    for ax, w in zip(row, widths, strict=True):
        for g, color in zip(res[case, name, w][:2], ["#3182bd", "#fdae6b"], strict=True):
            M.draw(ax, [g], [color], lw=0.5)
        ax.autoscale_view(); ax.set_title(f"{'gap 0.1' if case == 'syn2' else 'gap 0.02'}, {name}, width x{w:g}", fontsize=10)
plt.tight_layout(); plt.savefig("cancel.png", dpi=80)
