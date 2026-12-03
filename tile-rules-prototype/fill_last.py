"""Hole filling as a last pass only: previous search unchanged, then the best chain move until no hole is left."""
import numpy as np, shapely, matplotlib.pyplot as plt
import rules2 as R
import rules3 as H

def fill(m3, m2, start):
    T = m2.repair(start)
    m3.limit = m2.limit
    for _ in range(30):
        n = sum(map(len, m3.holes(T)))
        if not n:
            break
        cands = [T2 for T2 in m3.chains(T) if sum(map(len, m3.holes(T2))) < n]
        if not cands:
            break
        best = min(cands, key=m3.score)
        if not np.isfinite(m3.score(best)):
            break
        T = best
    return T

cases = ["states", "africa", "s-america", "asia"]
fig, axes = plt.subplots(len(cases), 2, figsize=(14, 7.5 * len(cases)))
for axr, case in zip(axes, cases):
    data = R.load(case)
    H.use(lambda tile_of, *a, **k: tile_of.copy())
    lr = R.create_symbol_cartogram(data["gdf"], layout=R.TileLayout(), show_progress=False).layout_result
    H.use(H.original)
    tr = lr.tiling_result
    m3, m2 = H.Map3(data, tr), R.Map(data, tr)
    start = R.tiles_of(lr, m2.n)
    shown = [("new search, last round", m2.repair(start)), ("holes filled afterwards", fill(m3, m2, start))]
    box = np.array([shapely.union_all([tr.polygons[i] for i in x]).bounds for _, x in shown])
    lo, hi = box[:, :2].min(0), box[:, 2:].max(0); pad = 0.04 * (hi - lo).max()
    for ax, (name, T) in zip(axr, shown):
        r = R.report(m3, T); v = m3.violations(T)[0]
        R.C.draw(ax, r["u"], tr, m3.geoms, data["labels"], "", 8)
        for comp in m3.holes(T):
            for h in comp:
                ax.plot(*tr.polygons[h].exterior.xy, color="red", lw=2.5, ls="--", zorder=6)
        line = f"{sum(v[:4])} broken rules, {v[4]} hole tiles, {r['touch']:.0%} touching, {r['false']} false, edge and side error {m3.edge_score(T):.2f}"
        print(case, name, line, flush=True)
        ax.set_title(f"{H.NAMES[case]}: {name}\n{line}", fontsize=11)
        ax.set_xlim(lo[0] - pad, hi[0] + pad); ax.set_ylim(lo[1] - pad, hi[1] + pad); ax.set_aspect("equal"); ax.axis("off")
plt.tight_layout(h_pad=3); plt.savefig(R.HERE / "fig3_fill_last.png", dpi=70)
