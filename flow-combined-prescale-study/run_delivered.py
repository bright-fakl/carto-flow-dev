"""Delivered share with the fit and the width floor (plan.md, "Before implementation", check 3).

    uv run python run_delivered.py world|us|shapes grid

"full" takes each component's whole size change out of the solver input; "delivered" takes out only the mean divergence
of the blended field over the component's land (gcomp delivered=True). Blend width from the total land area, at least
1.5 cells. Writes delivered_<case>_<grid>.png and .pkl.
"""

import pickle
import sys
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

import cases
import gcomp
from run_synth import degenerate, overlap, synthetic

warnings.filterwarnings("ignore")
BASE = dict(width="total", floor_cells=1.5)
FIT = dict(BASE, motion="fit")
VARIANTS = {
    "plain": dict(off=True),
    "fit 0.163, full share": FIT,
    "fit 0.163, delivered": dict(FIT, delivered=True),
    "fit 0.65, full share": dict(FIT, fit_reach=0.65),
    "fit 0.65, delivered": dict(FIT, fit_reach=0.65, delivered=True),
    "push, full share": BASE,
    "push, delivered": dict(BASE, delivered=True),
}


def draw(ax, geoms, title):
    for k, g in enumerate(geoms):
        for p in shapely.get_parts(shapely.make_valid(g)):
            if p.geom_type == "Polygon":
                ax.fill(*np.array(p.exterior.coords).T, color=plt.get_cmap("tab20")(k % 20), lw=0.2, ec="black")
    ax.set_title(title, fontsize=9)
    ax.set_aspect("equal")
    ax.axis("off")


def note(r):
    text = f"{r['status']}, max {r['max']:.3g}%, invalid {r['invalid']}"
    return text + (f", mean shape {r['shape']:.3f}" if "shape" in r else "")


def figure(which, grid):
    keep = pickle.load(open(f"delivered_{which}_{grid}.pkl", "rb"))
    if which == "shapes":
        titles = list(dict.fromkeys(t for t, _ in keep))
        labels = [x for x in VARIANTS if "0.65" not in x]
        fig, axes = plt.subplots(len(titles), len(labels) + 1, figsize=(3.2 * (len(labels) + 1), 3.2 * len(titles)),
                                 squeeze=False, constrained_layout=True)
        for row, title in enumerate(titles):
            draw(axes[row, 0], keep[title, "input"]["out"], f"{title}\ninput")
            for col, label in enumerate(labels, 1):
                r = keep.get((title, label))
                draw(axes[row, col], r["out"] if r else [], f"{label}\n{note(r) if r else 'failed'}")
    else:
        rows = [["fit 0.163, full share", "fit 0.163, delivered"], ["fit 0.65, full share", "fit 0.65, delivered"],
                ["push, full share", "push, delivered"], ["plain"]]
        fig, axes = plt.subplots(len(rows), 3, figsize=(20, (3.6 if which == "world" else 4.6) * len(rows)),
                                 constrained_layout=True)
        for row, labels in enumerate(rows):
            draw(axes[row, 0], keep[which, "input"]["out"], "input")
            for col in (1, 2):
                axes[row, col].axis("off")
            for col, label in enumerate(labels, 1):
                r = keep.get((which, label))
                draw(axes[row, col], r["out"] if r else [], f"{label}: {note(r) if r else 'failed'}")
        fig.suptitle(f"{which}, {grid} cells")
    fig.savefig(f"delivered_{which}_{grid}.png", dpi=90)


if __name__ == "__main__":
    which, grid = sys.argv[1], int(sys.argv[2])
    todo = [(t, g, v, None) for t, g, v in synthetic() + degenerate()] if which == "shapes" else [(which, *cases.load(which))]
    keep = {}
    for title, geoms, values, names in todo:
        keep[title, "input"] = dict(out=geoms)
        for label, kw in VARIANTS.items():
            if which == "shapes" and "0.65" in label:
                continue
            try:
                cart, info = gcomp.morph(geoms, values, grid=grid, n_iter=2000, **kw)
            except Exception as ex:
                print(f"{title} {grid} {label:24s} FAILED {type(ex).__name__}: {ex}"[:200], flush=True)
                continue
            out = list(cart.get_geometry())
            errors = cart.get_errors()
            row = dict(status=cart.status.name.lower(), it=cart.niterations, max=float(errors.max_error_pct),
                       mean=float(errors.mean_error_pct), invalid=sum(not g.is_valid for g in out),
                       overlap=float(overlap(out)), seconds=info["seconds"])
            line = (f"{row['status']}, {row['it']} it, max {row['max']:.3g}%, mean {row['mean']:.3g}%, "
                    f"invalid {row['invalid']}, overlap {row['overlap']:.2g}%, {row['seconds']:.0f} s")
            if names is not None:
                scores = np.array([cases.score(a, b) for a, b in zip(geoms, out)])
                row["shape"] = float(scores.mean())
                row["watch"] = {n: cases.score(geoms[names.index(n)], out[names.index(n)]) for n in cases.WATCH[which] if n in names}
                worst = np.argsort(-np.abs(errors.log_errors))[:4]
                row["worst"] = [(names[i], round(float(errors.log_errors[i]), 2)) for i in worst]
                line += f", mean shape {row['shape']:.3f}, {row['watch']}, worst (log2) {row['worst']}"
            if "delivery0" in info:
                part, A, change = info["delivery0"]
                weight = A * np.abs(change)
                row["delivery"] = float((np.clip(part, 0, 1) * weight).sum() / weight.sum())
                row["components"] = len(A)
                line += f", delivered {row['delivery']:.2f} of the size change at the start ({len(A)} components)"
            print(f"{title} {grid} {label:24s} {line}", flush=True)
            keep[title, label] = dict(row, out=out)
        pickle.dump(keep, open(f"delivered_{which}_{grid}.pkl", "wb"))
    figure(which, grid)
