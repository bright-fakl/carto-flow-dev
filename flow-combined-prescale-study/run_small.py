"""Small pieces with the component of their region's largest polygon ("attach") against components of their own ("own").

    uv run python run_small.py

World (Mollweide) at 256 and 512 cells, fit with reach 0.163 and 0.65 and push and riding along. Lists the pieces that
"attach" moves to a distant component. Writes small_world.png.
"""

import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

import cases
import gcomp
from run_delivered import BASE, FIT, draw, note
from run_synth import overlap

warnings.filterwarnings("ignore")

if __name__ == "__main__":
    geoms, values, names = cases.load("world")
    width = gcomp.block_width(geoms, "total")
    parts, region = shapely.get_parts(np.array(geoms, dtype=object), return_index=True)
    attach = gcomp.components(geoms, width, 2.66 * width)[0]
    own = gcomp.components(geoms, width, 2.66 * width, "own")[0]
    area = shapely.area(parts)
    for k in np.unique(own):
        members = np.flatnonzero(own == k)
        host = np.flatnonzero(attach == attach[members[0]])
        if len(np.unique(own[host])) > 1 and area[members].sum() < width**2:
            r = region[members[0]]
            largest = max(np.flatnonzero(region == r), key=lambda i: area[i])
            if largest not in members:
                gap = shapely.distance(shapely.union_all(parts[members]), parts[largest])
                print(f"piece of {names[r]}: {area[members].sum() / 1e6:.0f} km2, {gap / 1000:.0f} km from the largest polygon")
    rows = []
    for grid in (256, 512):
        for label, kw in (("fit 0.163", FIT), ("fit 0.65", dict(FIT, fit_reach=0.65)), ("push", BASE)):
            if grid == 512 and label != "fit 0.163":
                continue
            shown = [("input", geoms)]
            for small in ("attach", "own"):
                cart, info = gcomp.morph(geoms, values, grid=grid, n_iter=2000, small=small, **kw)
                out = list(cart.get_geometry())
                errors = cart.get_errors()
                r = dict(status=cart.status.name.lower(), max=float(errors.max_error_pct),
                         invalid=sum(not g.is_valid for g in out),
                         shape=float(np.mean([cases.score(a, b) for a, b in zip(geoms, out)])))
                print(f"world {grid} {label:9s} {small:6s} {note(r)}, {cart.niterations} it, overlap {overlap(out):.2g}%, "
                      f"{info['groups']} components, {info['seconds']:.0f} s", flush=True)
                shown.append((f"{grid} cells, {label}, {small}: {note(r)}", out))
            rows.append(shown)
    fig, axes = plt.subplots(len(rows), 3, figsize=(20, 3.6 * len(rows)), constrained_layout=True)
    for axs, shown in zip(axes, rows):
        for ax, (title, gs) in zip(axs, shown):
            draw(ax, gs, title)
    fig.savefig("small_world.png", dpi=90)
