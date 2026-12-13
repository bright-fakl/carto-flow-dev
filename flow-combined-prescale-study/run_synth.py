"""Synthetic cases and degenerate inputs with gcomp. Arguments: set (synthetic, degenerate) grid. Draws a figure."""

import json
import pickle
import sys
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from shapely.geometry import MultiPolygon, box

import cases
import gcomp
import synthetic as Sy

warnings.filterwarnings("ignore")


def overlap(geoms):
    g = shapely.make_valid(np.array(geoms, dtype=object))
    union = shapely.union_all(g).area
    return 100 * (shapely.area(g).sum() - union) / max(union, 1e-12)


def dense(g, step=0.05):
    return shapely.segmentize(g, step)


def synthetic():
    out = [(t.split(" (")[0].split(":")[0].split(",")[0], g, v) for t, g, v in Sy.cases()]
    # an island string of one region off a mainland of two regions, and a far region that takes up the difference
    islands = [box(11 + 1.5 * k, 1, 12 + 1.5 * k, 2) for k in range(5)]
    main, east = box(0, 0, 5, 6), box(5, 0, 10, 6)
    far = box(-20, -20, -12, -12)
    geoms = [dense(main), dense(MultiPolygon([east, *islands])), dense(far)]
    vals = np.array([0.4 * main.area, 2.5 * (east.area + 5), 0.0])
    vals[2] = sum(g.area for g in geoms) - vals[:2].sum()
    out.append(("island string", geoms, vals))
    return out


def degenerate():
    a, b = box(0, 0, 5, 5), box(5, 0, 10, 5)
    far, other = box(20, 0, 25, 5), box(0, 20, 8, 28)
    mk = lambda *g: [dense(x) for x in g]
    return [
        ("one region with value 0", mk(a, b, far, other), np.array([0.0, 50.0, 25.0, 64.0])),
        ("a component with all values 0", mk(a, b, far, other), np.array([25.0, 25.0, 0.0, 64.0])),
        ("a component with value 1e-6 of its area", mk(a, b, far, other), np.array([25.0, 25.0, 2.5e-5, 64.0])),
        ("a tiny separate region", mk(a, b, box(12, 2, 12.02, 2.02), other), np.array([25.0, 25.0, 1.0, 64.0])),
    ]


VARIANTS = {
    "library": dict(off=True),
    "flow, width from total area": dict(width="total"),
    "flow, width from region size": dict(width="region"),
}
PARTS = {
    "library": dict(off=True),
    "total width, no riding": dict(width="total", reach=0),
    "total width, no riding, no push": dict(width="total", reach=0, push=False),
    "region width, no riding": dict(width="region", reach=0),
    "region width, no riding, no push": dict(width="region", reach=0, push=False),
}
SHARE = {
    "library": dict(off=True),
    "total width, strength 1": dict(width="total"),
    "total width, strength 0.5": dict(width="total", strength=0.5),
    "region width, strength 1": dict(width="region"),
    "region width, strength 0.5": dict(width="region", strength=0.5),
}
DELIVERED = {
    "library": dict(off=True),
    "total width, full share": dict(width="total"),
    "total width, delivered share": dict(width="total", delivered=True),
    "region width, full share": dict(width="region"),
    "region width, delivered share": dict(width="region", delivered=True),
}
DEGENERATE = {
    "library": dict(off=True),
    "flow, no floor (test 31)": dict(width="total", floor=False),
    "flow, floored": dict(width="total"),
}

if __name__ == "__main__":
    which, grid = sys.argv[1], int(sys.argv[2])
    todo = degenerate() if which == "degenerate" else synthetic()
    if which == "share":
        todo = [t for t in todo if t[0] in ("interlocking combs", "island in a bay", "two squares 0.01 apart")]
    variants = {"synthetic": VARIANTS, "degenerate": DEGENERATE, "parts": PARTS, "share": SHARE, "delivered": DELIVERED}[which]
    fig, axs = plt.subplots(len(todo), len(variants) + 1, figsize=(3.4 * (len(variants) + 1), 3.2 * len(todo)))
    keep = {}
    for row, (title, geoms, vals) in enumerate(todo):
        shown = [("input", geoms, "")]
        for label, kw in variants.items():
            try:
                cart, info = gcomp.morph(geoms, vals, grid=grid, n_iter=2000, **kw)
            except Exception as ex:  # record the failure and go on
                print(f"{title} | {label} | FAILED {type(ex).__name__}: {ex}", flush=True)
                shown.append((label, geoms, "failed"))
                continue
            out = list(cart.get_geometry())
            err = cart.get_errors().max_error_pct
            stats = dict(
                status=cart.status.name.lower(), it=cart.niterations, max_err=float(f"{err:.3g}"),
                invalid=sum(not g.is_valid for g in out), overlap_pct=float(f"{overlap(out):.2g}"),
            )
            if not kw.get("off"):
                stats.update(width=float(f"{info['width']:.3g}"), groups=int(info["groups"]))
            print(f"{title} | {label} | {json.dumps(stats)}", flush=True)
            shown.append((label, out, f"{stats['status']}, {stats['max_err']:g}%, overlap {stats['overlap_pct']:g}%"))
        keep[title] = [s[1] for s in shown]
        small = shapely.total_bounds(np.array(geoms, dtype=object)[: len(geoms) - (2 if len(geoms) == 4 else 0)])
        for col, (label, gs, note) in enumerate(shown):
            ax = axs[row, col]
            for k, g in enumerate(gs):
                for p in shapely.get_parts(shapely.make_valid(g)):
                    if p.geom_type == "Polygon":
                        ax.fill(*np.array(p.exterior.coords).T, color=f"C{k}", alpha=0.7, lw=0.4, ec="k")
            ax.set_title(f"{title if col == 0 else label}\n{note}", fontsize=8)
            ax.set_aspect("equal")
            ax.axis("off")
    fig.tight_layout()
    fig.savefig(f"comp_{which}_{grid}.png", dpi=120)
    pickle.dump(keep, open(f"comp_{which}_{grid}.pkl", "wb"))
