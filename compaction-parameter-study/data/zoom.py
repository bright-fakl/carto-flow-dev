import numpy as np, shapely
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from figs import draw, get, names, lib, cols, g0
import figs
nm = names["sa"]
ks = [1.0, 0.9, 0.75, 0.6, 0.45, 0.3, 0.0]
f, axs = plt.subplots(2, len(ks) + 1, figsize=(2.6 * (len(ks) + 1), 5.8))
bra, par = nm.index("Brazil"), nm.index("Paraguay")
for row, (cut, old) in enumerate(((True, False), (False, False))):
    for c, k in enumerate([None] + ks):
        ax = axs[row][c]
        if k is None: g = g0; t = "start"
        else:
            m, g = get("sa", "stk", stickiness=k, old=old, cut=cut); t = f"k={k:g} cut={cut}"
            for r in range(len(g)):
                pass
        draw(ax, g, t)
        ax.set_xlim(-0.9e6, 2.3e6); ax.set_ylim(-1.0e6, 1.6e6)
        if k is not None:
            b = g[bra]; w = [50e3, 100e3, 150e3]
            frac = [1 - b.buffer(-x).buffer(x).area / b.area for x in w]
            ax.set_title(t + "\nBra thin " + "/".join(f"{x:.2f}" for x in frac), fontsize=7)
f.tight_layout(); f.savefig(lib.H + "/figs/brazil_paraguay_zoom.png", dpi=150)
print(lib.H + "/figs/brazil_paraguay_zoom.png")
