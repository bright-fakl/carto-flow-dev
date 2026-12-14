"""A small piece of a region far from the rest (the island rule, plan.md rule 3).

    uv run python run_islet.py

Two regions that are separate landmasses, 5 x 5 each, value 25 and 100. The first has a second polygon, a small square at
a distance from it. "attach": the piece belongs to the component of its region's largest polygon (area below the blend
width squared); "own": it is a component of its own. Writes islet.png.
"""

import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from shapely.geometry import MultiPolygon, box

import gcomp
from run_delivered import FIT
from run_synth import dense

warnings.filterwarnings("ignore")
VARIANTS = {"plain": dict(off=True), "fit, attach": FIT, "fit, own": dict(FIT, small="own")}


def case(distance, side):
    a, b = box(0, 0, 5, 5), box(7, 0, 12, 5)
    islet = box(-distance - side, 2, -distance, 2 + side)
    return [dense(MultiPolygon([a, islet]), 0.02), dense(b)], np.array([25.0, 100.0])


if __name__ == "__main__":
    cases_ = [(d, s) for s in (0.08, 0.2) for d in (2, 10, 40)]
    fig, axes = plt.subplots(len(cases_), len(VARIANTS) + 1, figsize=(4.2 * 4, 2.6 * len(cases_)), constrained_layout=True)
    for row, (distance, side) in enumerate(cases_):
        geoms, values = case(distance, side)
        shown = [(f"input: piece {side} at {distance}", geoms)]
        for label, kw in VARIANTS.items():
            cart, info = gcomp.morph(geoms, values, grid=512, n_iter=2000, **kw)
            out = list(cart.get_geometry())
            moved = shapely.get_parts(out[0])[1].centroid.distance(shapely.get_parts(geoms[0])[1].centroid)
            text = f"{cart.status.name.lower()}, max {cart.get_errors().max_error_pct:.3g}%"
            comps = "" if label == "plain" else f", {info['groups']} components"
            print(f"distance {distance:3d} side {side} {label:12s} {text}, {cart.niterations} it, piece moved {moved:.2f}{comps}", flush=True)
            shown.append((f"{label}: {text}", out))
        for ax, (title, gs) in zip(axes[row], shown):
            for k, g in enumerate(gs):
                for p in shapely.get_parts(shapely.make_valid(g)):
                    if p.geom_type == "Polygon":
                        ax.fill(*np.array(p.exterior.coords).T, color=f"C{k}", alpha=0.7, lw=0.6, ec="k")
                        if p.area < 1:  # mark the small piece
                            ax.plot(*np.array(p.centroid.coords).T, "o", ms=9, mfc="none", mec="red", mew=0.8)
            ax.set_title(title, fontsize=9)
            ax.set_aspect("equal")
            ax.axis("off")
    fig.savefig("islet.png", dpi=100)
