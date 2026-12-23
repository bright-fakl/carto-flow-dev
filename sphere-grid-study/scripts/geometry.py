"""Cell counts and the spread of cell area and shape of the candidate grids, at the same largest spacing.

Usage: python geometry.py OUT.json
"""

import json
import sys

import numpy as np

import grids

TARGET = np.radians(360 / 256)  # the spacing at the equator of the default grid
DEG = 180 / np.pi


def stats(name, g):
    a = g["area"]
    return {
        "grid": name,
        "cells": len(a),
        "area_max_over_min": float(a.max() / a.min()),
        "area_rel_std": float(a.std() / a.mean()),
        "max_spacing_deg": float(g["spacing"].max() * DEG),
        "min_spacing_deg": float(g["short"].min() * DEG),
        "aspect_max": float(g["aspect"].max()),
        "aspect_median": float(np.median(g["aspect"])),
        "skew_max_deg": float(g["skew"].max()),
        "max_cell_side_deg": float(np.sqrt(a.max()) * DEG),
    }


rows = [
    stats("lon-lat 256x128 (current)", grids.lonlat(256, 128)),
    stats("lon-lat 256x96", grids.lonlat(256, 96)),
    stats("lon-lat 256x128, equal-area rows", grids.lonlat(256, 128, True)),
    stats("cubed sphere N=64", grids.cubed(64)),
]
# smallest icosahedral subdivision with no spacing above the target
n = next(n for n in range(40, 80) if grids.icosahedral(n)["spacing"].max() <= TARGET * 1.001)
rows.append(stats(f"icosahedral hex n={n}", grids.icosahedral(n)))
for r in rows:
    print(json.dumps(r))
json.dump(rows, open(sys.argv[1], "w"), indent=1)

# share of the cells of the current grid beyond a latitude, and the share of the earth there
g = grids.lonlat(256, 128)
lat = np.abs(np.arcsin(g["centers"][:, 2])) * DEG
for limit in (60, 75):
    m = lat > limit
    print(limit, "cells", m.mean(), "area", g["area"][m].sum() / (4 * np.pi))
