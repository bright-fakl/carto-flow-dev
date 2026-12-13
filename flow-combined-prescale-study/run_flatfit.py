"""The single fit on the flat map (gcomp motion="fit") against the plain morph and against push and riding along.

    uv run python run_flatfit.py world|us grid
    uv run python run_flatfit.py shapes grid

All component variants use the blend width from the total land area, at least 1.5 cells. The fit's reach is a fraction of
sqrt(total land area): 0.163 (2000 km on the world) and 0.65 (2000 km on the US). "dense" adds vertices every 10 km west
of x = 0, without changing any shape.
"""
import pickle, sys, warnings
import numpy as np, shapely
import cases
import gcomp
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from run_synth import synthetic, degenerate, overlap
from run_weighting import densify

warnings.filterwarnings("ignore")
BASE = dict(width="total", floor_cells=1.5)
VARIANTS = {"plain": dict(off=True), "push and riding along": BASE, "fit, reach 0.163": dict(BASE, motion="fit"),
            "fit, reach 0.65": dict(BASE, motion="fit", fit_reach=0.65)}


def run(geoms, values, grid, **kw):
    cart, info = gcomp.morph(geoms, values, grid=grid, n_iter=2000, **kw)
    return cart, info, list(cart.get_geometry())


if __name__ == "__main__":
    which, grid = sys.argv[1], int(sys.argv[2])
    if which == "shapes":
        todo = [(t, g, v, None) for t, g, v in synthetic() + degenerate()]
    else:
        todo = [(which, *cases.load(which))]
    fig, axes = plt.subplots(len(todo) if which == "shapes" else 2, len(VARIANTS) + 1 if which == "shapes" else 3,
                             figsize=(3.4 * 5, 3.2 * len(todo)) if which == "shapes" else (21, 11), squeeze=False, constrained_layout=True)
    panels = axes if which == "shapes" else None
    keep = {}
    for row, (title, geoms, values, names) in enumerate(todo):
        shown = [("input", geoms)]
        for label, kw in VARIANTS.items():
            try:
                cart, info, out = run(geoms, values, grid, **kw)
            except Exception as ex:
                print(f"{title} {grid} {label:24s} FAILED {type(ex).__name__}: {ex}"[:200], flush=True)
                shown.append((f"{label}: failed", geoms))
                continue
            line = (f"{cart.status.name.lower()}, max {cart.get_errors().max_error_pct:.3g}%, invalid {sum(not g.is_valid for g in out)}, "
                    f"overlap {overlap(out):.2g}%")
            if names is not None:
                _, row_ = cases.measures(title, geoms, names, cart, info, overlap=False)
                scores = np.array([cases.score(a, b) for a, b in zip(geoms, out)])
                line += f", mean shape {scores.mean():.3f}, {info['seconds']:.0f} s, {row_['shape']}"
                keep[label] = out
            print(f"{title} {grid} {label:24s} {line}", flush=True)
            shown.append((f"{label}: {cart.status.name.lower()}", out))
        if names is not None:  # extra vertices on one side
            dense = [densify(g, 0.0) for g in geoms]
            for label in ("fit, reach 0.163",):
                _, _, out = run(dense, values, grid, **VARIANTS[label])
                a, b = (np.array([cases.big(g).representative_point().coords[0] for g in o]) for o in (keep[label], out))
                km = np.hypot(*(a - b).T) / 1000
                print(f"{title} {grid} {label}: {len(shapely.get_coordinates(np.array(geoms, dtype=object)))} -> "
                      f"{len(shapely.get_coordinates(np.array(dense, dtype=object)))} vertices moves centers median {np.median(km):.0f} km, max {km.max():.0f} km", flush=True)
        for col, (label, gs) in enumerate(shown):
            ax = axes[row, col] if which == "shapes" else axes.ravel()[col]
            for k, g in enumerate(gs):
                for p in shapely.get_parts(shapely.make_valid(g)):
                    if p.geom_type == "Polygon":
                        ax.fill(*np.array(p.exterior.coords).T, color=plt.get_cmap("tab20")(k % 20), lw=0.2, ec="black")
            ax.set_title(f"{title}: {label}" if col == 0 or which != "shapes" else label, fontsize=9)
            ax.set_aspect("equal"); ax.axis("off")
    if which != "shapes":
        for ax in axes.ravel()[len(VARIANTS) + 1:]:
            ax.axis("off")
    fig.savefig(f"flatfit_{which}_{grid}.png", dpi=90)
    pickle.dump(keep, open(f"flatfit_{which}_{grid}.pkl", "wb"))
