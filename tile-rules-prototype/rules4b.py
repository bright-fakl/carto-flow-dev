"""Variant of round 4: the old cost 0.5 is the minimum, and distant pairs cost more (0.5 * clip(gap, 1, 4)).

    uv run python rules4b.py     # all eight maps, writes fig4b_1.png, fig4b_2.png, results4b.csv
"""
import csv
import numpy as np, shapely, matplotlib.pyplot as plt
import rules2 as R
import rules3 as H
import rules4 as F


class Map5(F.Map4):
    def __init__(self, data, tr):
        super().__init__(data, tr)
        self.cost = np.where(self.W, 0.0, 0.5 * np.clip(self.gap, 1.0, 4.0))
        np.fill_diagonal(self.cost, 0.0)


F.Map4 = Map5
if __name__ == "__main__":
    allrows = []
    for fname, cases in (("fig4b_1.png", ["asia", "europe", "states", "africa"]), ("fig4b_2.png", ["ny", "ca", "s-america", "n-america"])):
        fig, axes = plt.subplots(len(cases), 2, figsize=(16, 8 * len(cases)))
        for axr, case in zip(axes, cases):
            data, mp, tr, shown, rows = F.run(case)
            shown[1] = ("distant contacts cost more", *shown[1][1:]); rows[1]["layout"] = shown[1][0]; allrows += rows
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
    with open(R.HERE / "results4b.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(allrows[0])); w.writeheader(); w.writerows(allrows)
