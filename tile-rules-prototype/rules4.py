"""Fourth round: the cost of a false contact grows with the distance of the two regions in the input.

    uv run python rules4.py     # all eight maps, writes fig4_1.png, fig4_2.png, results4.csv

The flat cost of 0.5 per touching pair of non-neighbors becomes 0.5 * min(gap, 4), where gap is the
distance between the two input geometries in tile steps. The search is otherwise that of round 2.
"""
import csv, time
import numpy as np, shapely, matplotlib.pyplot as plt
import rules2 as R
import rules3 as H

FAR = 1.0  # tile steps; false contacts above this are drawn


class Map4(R.Map):
    def __init__(self, data, tr):
        super().__init__(data, tr)
        g = np.asarray(self.geoms, dtype=object)
        self.gap = shapely.distance(g[:, None], g[None, :]) / self.step
        self.cost = np.where(self.W, 0.0, 0.5 * np.minimum(self.gap, 4.0))
        np.fill_diagonal(self.cost, 0.0)

    def energy(self, T):
        A = self.A[np.ix_(T, T)]
        flat = 0.5 * np.triu(A & ~self.W, 1).sum()
        return super().energy(T) - flat + np.triu(A * self.cost, 1).sum()

    def far(self, T):
        a, b = np.nonzero(np.triu(self.A[np.ix_(T, T)] & ~self.W, 1))
        keep = self.gap[a, b] > FAR
        return list(zip(a[keep], b[keep])), float(self.gap[a, b].sum())


def run(case):
    data = R.load(case)
    H.use(lambda tile_of, *a, **k: tile_of.copy())
    lr = R.create_symbol_cartogram(data["gdf"], layout=R.TileLayout(), show_progress=False).layout_result
    H.use(H.original)
    tr = lr.tiling_result
    m3, m2, m4 = H.Map3(data, tr), R.Map(data, tr), Map4(data, tr)
    start = R.tiles_of(lr, m2.n)
    old = m2.repair(start)
    t0 = time.perf_counter(); new = m4.repair(start); dt = time.perf_counter() - t0
    shown, rows = [], []
    for name, T in (("flat cost (round 2)", old), ("cost grows with distance", new)):
        r = R.report(m4, T)
        far, total = m4.far(T)
        m3.at_water[:] = False  # count every enclosed empty set
        holes = m3.holes(T)
        row = dict(case=case, layout=name, broken=sum(r["v"]), hole_tiles=sum(map(len, holes)), touch=round(r["touch"], 3),
                   false=r["false"], far_false=len(far), false_gap_sum=round(total, 1), edge=round(m3.edge_score(T), 3),
                   disp=round(r["disp"], 2), seconds=round(dt, 1) if "grows" in name else "")
        rows.append(row); print(row, flush=True)
        names = [f"{data['labels'][a]}-{data['labels'][b]} {m4.gap[a, b]:.1f}" for a, b in sorted(far, key=lambda p: -m4.gap[p])]
        print("   far:", ", ".join(names[:8]))
        shown.append((name, T, r, far, holes, row))
    print(case, "regions on different tiles", int((old != new).sum()))
    return data, m4, tr, shown, rows


if __name__ == "__main__":
    allrows = []
    for fname, cases in (("fig4_1.png", ["asia", "europe", "states", "africa"]), ("fig4_2.png", ["ny", "ca", "s-america", "n-america"])):
        fig, axes = plt.subplots(len(cases), 2, figsize=(16, 8 * len(cases)))
        for axr, case in zip(axes, cases):
            data, mp, tr, shown, rows = run(case); allrows += rows
            box = np.array([shapely.union_all([tr.polygons[i] for i in x[1]]).bounds for x in shown])
            lo, hi = box[:, :2].min(0), box[:, 2:].max(0); pad = 0.04 * (hi - lo).max()
            for ax, (name, T, r, far, holes, row) in zip(axr, shown):
                R.C.draw(ax, r["u"], tr, mp.geoms, data["labels"], "", 8)
                for comp in holes:
                    for h in comp:
                        ax.plot(*tr.polygons[h].exterior.xy, color="red", lw=2, ls="--", zorder=6)
                for a, b in far:
                    ax.plot(*mp.cen[T[[a, b]]].T, color="black", lw=2.5, marker="o", ms=4, alpha=0.8, zorder=7)
                ax.set_title(f"{H.NAMES[case]}: {name}\n{row['broken']} broken rules, {row['hole_tiles']} hole tiles, {row['touch']:.0%} touching\n"
                             f"{row['false']} false contacts, {row['far_false']} between regions over one tile apart", fontsize=12)
                ax.set_xlim(lo[0] - pad, hi[0] + pad); ax.set_ylim(lo[1] - pad, hi[1] + pad); ax.set_aspect("equal"); ax.axis("off")
        plt.tight_layout(h_pad=3); plt.savefig(R.HERE / fname, dpi=70); plt.close()
    with open(R.HERE / "results4.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(allrows[0])); w.writeheader(); w.writerows(allrows)
