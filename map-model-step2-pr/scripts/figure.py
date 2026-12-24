"""Input beside the overlaid results of main and of the branch: figure.py main.pkl branch.pkl directory"""
import pickle
import sys

import matplotlib.pyplot as plt
import numpy as np
import shapely

with open(sys.argv[1], "rb") as file:
    main = pickle.load(file)
with open(sys.argv[2], "rb") as file:
    branch = pickle.load(file)


def draw(name, rows):
    fig, axes = plt.subplots(len(rows), 2, figsize=(11, 3.3 * len(rows)), squeeze=False)
    for (left, right), (old, new) in zip(axes, rows, strict=True):
        label, outlines, before, mean, worst = old
        after = new[2]
        outlines.boundary.plot(ax=left, color="0.3", linewidth=0.3)
        before.boundary.plot(ax=right, color="tab:red", linewidth=1.1)
        after.boundary.plot(ax=right, color="black", linewidth=0.35)
        a, b = shapely.get_coordinates(before.values), shapely.get_coordinates(after.values)
        if a.shape == b.shape:
            difference = f"largest vertex difference {np.abs(a - b).max() / np.ptp(a, axis=0).max():.1g} of the width"
        else:
            difference = f"{len(a)} and {len(b)} vertices"
        left.set_title(f"{label}: input", fontsize=9)
        right.set_title(
            f"main (red), mean {mean:.3g} % max {worst:.3g} %\nbranch (black), mean {new[3]:.3g} % max {new[4]:.3g} %; "
            f"{difference}",
            fontsize=8,
        )
        for axis in (left, right):
            axis.set_aspect("equal")
            axis.set_axis_off()
    fig.tight_layout()
    fig.savefig(f"{sys.argv[3]}/{name}.png", dpi=130)


rows = list(zip(main, branch, strict=True))
draw("overlay", rows[:-1])
draw("world_ladder", rows[-1:])
