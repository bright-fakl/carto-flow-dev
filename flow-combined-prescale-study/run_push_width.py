"""Squares and combs: blended scaling with and without the push apart, at wide blends."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M, gfield
from run_ls_cases import cases

gfield.GRID, gfield.FIXED, gfield.REFRESH = 1024, 0.0, 0
res, rows = {}, (("syn3", "close squares"), ("syn2", "combs, gap 0.1"), ("comb0.02", "combs, gap 0.02"))
for C in cases():
    for width in (1, 4, 8):
        for push in (False, True):
            gfield.WIDTH = width
            geoms = list(C["geoms"])
            out, info = gfield.combined_morph(geoms, C["values"], C["comps"], ell=0.02, every=3, n_iter=2000, push=push)
            sim = [round(float(M.iou_similarity(M.normalize(a), M.normalize(shapely.make_valid(x)))), 2) for a, x in zip(geoms, out)][:2]
            print(f"{C['case']:8s} width x{width} push {int(push)} it {info['iterations']:4d} conv {info['converged']} overlap {100 * M.overlap(out)[0]:.2g}% "
                  f"gap {out[0].distance(out[1]):.3f} (input {geoms[0].distance(geoms[1]):.3f}) shapes {sim}", flush=True)
            res[C["case"], width, push] = out
    res[C["case"]] = list(C["geoms"])
cols = [("input", None)] + [(f"x{w}{', push' if p else ''}", (w, p)) for w in (1, 4, 8) for p in (False, True)]
fig, axs = plt.subplots(3, len(cols), figsize=(28, 13))
for row, (case, label) in zip(axs, rows, strict=True):
    for ax, (title, key) in zip(row, cols, strict=True):
        G = res[case] if key is None else res[(case, *key)]
        for g, color in zip(G[:2], ["#3182bd", "#fdae6b"], strict=True):
            M.draw(ax, [g], [color], lw=0.5)
        ax.autoscale_view(); ax.set_title(f"{label}: {title}", fontsize=11)
plt.tight_layout(); plt.savefig("push_width.png", dpi=70)
