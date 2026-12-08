import os
import numpy as np, shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from analyze import *
from matplotlib.patches import Polygon as MPoly

OUT = lib.H + "/figs"
os.makedirs(OUT, exist_ok=True)
case = "sa"
nm = names[case]
g0, tol, pl0 = lib.start_info(case)
cols = plt.cm.tab20(np.linspace(0, 1, 20))[[0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 1, 3, 5]]
ext = shapely.total_bounds(g0)
pad = 0.04 * (ext[2] - ext[0])
ext = (ext[0] - pad, ext[2] + pad, ext[1] - pad, ext[3] + pad)

def draw(ax, geoms, title):
    for i, g in enumerate(geoms):
        for p in shapely.get_parts(g):
            ax.add_patch(MPoly(np.asarray(p.exterior.coords), closed=True, fc=cols[i], ec="white", lw=0.5))
            for h in p.interiors:
                ax.add_patch(MPoly(np.asarray(h.coords), closed=True, fc="white", ec="k", lw=0.3))
    ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, fontsize=7)

def label(m, k=None):
    return f"B {m['borders']/1e3:.1f}k C {m['coast']/1e3:.1f}k\ncomp {m['comp']:.2f} lost {m['lost']} gain {m['gained']}"

def fig(name, rows):
    """rows: list of (rowlabel, [(title, key)])"""
    ncol = max(len(r[1]) for r in rows)
    f, axs = plt.subplots(len(rows), ncol + 1, figsize=(1.75 * (ncol + 1), 2.7 * len(rows)), squeeze=False)
    for r, (rl, items) in enumerate(rows):
        draw(axs[r][0], g0, "start (equal area)" if r == 0 else rl)
        if r == 0:
            for i, g in enumerate(g0):
                c = g.centroid
                if nm[i] in ("Brazil", "Paraguay", "Bolivia", "Argentina"):
                    axs[r][0].text(c.x, c.y, nm[i][:3], fontsize=6, ha="center")
        else:
            axs[r][0].set_title(rl, fontsize=7)
        for c in range(ncol):
            ax = axs[r][c + 1]
            if c >= len(items): ax.axis("off"); continue
            t, key = items[c]
            m, g = get(*key[:2], **dict(key[2]))
            draw(ax, g, f"{t}\n{label(m)}")
            if rl and r > 0 or True:
                pass
    f.suptitle(name, fontsize=9)
    f.tight_layout()
    path = f"{OUT}/{name}.png"
    f.savefig(path, dpi=150); plt.close(f)
    print(path)

def key(tag, **kw): return (case, tag, tuple(sorted(kw.items())))

# stickiness
rows = []
for lab, old, cut in (("new 5-4k, cut on", False, True), ("new 5-4k, cut off", False, False), ("old 2-k, cut on", True, True), ("old 2-k, cut off", True, False)):
    rows.append((lab, [(f"k={k:g} cost {(2-k if old else 5-4*k):.2g}x", key("stk", stickiness=k, old=old, cut=cut)) for k in K[::-1]]))
fig("stickiness", rows)
fig("strength", [("cut on (default)", [(f"strength={s}", key("str", strength=s)) for s in S]),
                 ("cut off", [(f"strength={s}", key("str_nocut", strength=s, cut=False)) for s in S])])
fig("coast_weight", [("cut on (default)", [(f"coast_weight={c}", key("cw", coast_weight=c)) for c in C]),
                     ("cut off", [(f"coast_weight={c}", key("cw_nocut", coast_weight=c, cut=False)) for c in C])])
fig("target_areas", [("cut on (default)", [(f"areas*(1+{a}z)", key("tgt", tgt=a)) for a in T]),
                     ("cut off", [(f"areas*(1+{a}z)", key("tgt_nocut", tgt=a, cut=False)) for a in T])])
fig("allow_split", [(f"stickiness={k}", [(f"split={sp}", key("split", stickiness=k, allow_split=sp)) for sp in (False, True)]) for k in (1.0, 0.5, 0.0)])
fig("cut_thin_arms", [(f"stickiness={k}", [(f"cut={c}", key("cutarm", stickiness=k, cut=c)) for c in (True, False)]) for k in (1.0, 0.5, 0.0)])

# per-pair border length vs stickiness
vs = K[::-1][::-1]  # ascending 0..1
f, axs = plt.subplots(2, 2, figsize=(11, 8), sharex=True)
for ax, (lab, old, cut) in zip(axs.ravel(), (("new 5-4k, cut on", False, True), ("new 5-4k, cut off", False, False), ("old 2-k, cut on", True, True), ("old 2-k, cut off", True, False))):
    runs = {k: get(case, "stk", stickiness=k, old=old, cut=cut)[0] for k in K}
    allp = set(pl0)
    for r in runs.values(): allp |= set(r["pl"])
    for p in allp:
        L = [runs[k]["pl"].get(p, 0.0) / 1e3 for k in K]
        new = p not in pl0
        nmn = f"{nm[p[0]][:3]}-{nm[p[1]][:3]}"
        big = max(L) > 1500 or (not new and min(L) == 0) or "Par" in nmn and "Bra" in nmn
        c = "tab:red" if "Bra" in nmn and "Par" in nmn else ("0.6" if not new else "tab:green")
        ax.plot(K, L, "-o", ms=2.5, lw=1.5 if "Bra-Par" == nmn else 0.8, color=c, alpha=1 if c != "0.6" else 0.7)
        if "Bra" in nmn and "Par" in nmn: ax.text(1.01, L[-1], nmn, fontsize=7, color=c)
    ax.set_title(f"{lab}: {len(pl0)} start pairs (grey), new pairs (green), Brazil-Paraguay (red)", fontsize=8)
    ax.set_ylabel("shared border length (km)")
    ax.invert_xaxis() if False else None
for ax in axs[1]: ax.set_xlabel("stickiness")
f.tight_layout(); f.savefig(f"{OUT}/stickiness_pairs.png", dpi=150); print(f"{OUT}/stickiness_pairs.png")
