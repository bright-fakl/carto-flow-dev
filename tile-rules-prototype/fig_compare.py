"""Readable side-by-side figures: tiles layout today, new search, grid. Run after rules2.py (imports it)."""
import numpy as np, shapely, matplotlib.pyplot as plt
import rules2 as R
from carto_flow.symbol_cartogram.layouts.tiles import _descent as D
import carto_flow.symbol_cartogram.layouts.tiles as T_

original = D.contact_descent
def use(f):
    D.contact_descent = f
    if hasattr(T_, "contact_descent"):
        T_.contact_descent = f

NAMES = {"states": "US states", "europe": "Europe", "asia": "Asia", "africa": "Africa", "s-america": "South America",
         "n-america": "North America", "ny": "New York districts (unseen)", "ca": "California districts (unseen)"}

def panel(ax, mp, data, tr, T, title):
    r = R.report(mp, T)
    R.C.draw(ax, r["u"], tr, mp.geoms, data["labels"], "", 8)
    bad = set()
    for a, b in mp.bridges:
        if mp.H[T[a], T[b]] > 1: bad |= {a, b}
    for j in range(len(mp.members)):
        for p in mp.pieces(T, j)[1:]: bad |= set(p.tolist())
    A = mp.A[np.ix_(T, T)] & (mp.part[:, None] != mp.part[None, :])
    bad |= set(np.flatnonzero(A.any(1)).tolist())
    for a, b in mp.P:
        if np.dot(mp.cen[T[b]] - mp.cen[T[a]], mp.tg[b] - mp.tg[a]) <= 0: bad |= {a, b}
    for g in bad: ax.plot(*tr.polygons[T[g]].exterior.xy, color="red", lw=2.5, zorder=6)
    ax.set_title(f"{title}\n{sum(r['v'])} broken rules\n{r['touch']:.0%} of true neighbors touch, {r['false']} false contacts",
                 fontsize=13, color="black")

for fname, cases in (("compare_1.png", ["europe", "states", "ny", "ca"]), ("compare_2.png", ["asia", "africa", "s-america", "n-america"])):
    fig, axes = plt.subplots(len(cases), 3, figsize=(21, 7.5 * len(cases)))
    for axr, case in zip(axes, cases):
        data = R.load(case); runs = []
        for name, lay, f in (("today", R.TileLayout(), original), ("start", R.TileLayout(), lambda tile_of, *a, **k: tile_of.copy()),
                             ("grid", R.GridBasedLayout(tiling="hexagon"), original)):
            use(f)
            lr = R.create_symbol_cartogram(data["gdf"], layout=lay, show_progress=False).layout_result
            mp = R.Map(data, lr.tiling_result); runs.append((mp, lr.tiling_result, R.tiles_of(lr, mp.n)))
        use(original)
        mp, tr, T = runs[1]
        shown = [("tiles layout today", runs[0]), ("new search", (mp, tr, mp.repair(T))), ("grid layout", runs[2])]
        box = np.array([shapely.union_all([t.polygons[i] for i in x]).bounds for _, (_, t, x) in shown])
        lo, hi = box[:, :2].min(0), box[:, 2:].max(0); pad = 0.04 * (hi - lo).max()
        for ax, (title, (m, t, x)) in zip(axr, shown):
            panel(ax, m, data, t, x, f"{NAMES[case]}: {title}")
            ax.set_xlim(lo[0] - pad, hi[0] + pad); ax.set_ylim(lo[1] - pad, hi[1] + pad); ax.set_aspect("equal"); ax.axis("off")
    plt.tight_layout(h_pad=3); plt.savefig(R.HERE / fname, dpi=75); plt.close()
