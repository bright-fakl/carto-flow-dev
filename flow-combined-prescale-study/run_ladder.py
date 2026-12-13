"""Ladder of grids for the flow mode, with the components of the input on every level. Arguments: case level..."""

import json
import pickle
import sys

import numpy as np

import cases
import gcomp

case, levels = sys.argv[1], [int(a) for a in sys.argv[2:] if a != "delivered"]
delivered = "delivered" in sys.argv
geoms, values, names = cases.load(case)
current, comps, seconds, used = geoms, None, 0.0, []
for grid in levels:
    arr = np.array(geoms, dtype=object)
    width = gcomp.block_width(arr, "region")
    if comps is None:
        comps = gcomp.components(arr, width, 2.66 * width)
    cart, info = gcomp.morph(current, values, width=width, comps=comps, grid=grid, delivered=delivered, n_iter=2000 - sum(used))
    current = list(cart.get_geometry())
    seconds += info["seconds"]
    used.append(cart.niterations)
    print(f"  level {grid}: {cart.status.name.lower()} it {cart.niterations} max {cart.get_errors().max_error_pct:.3g}", flush=True)
    if cart.status.name == "CONVERGED":
        break
info["seconds"] = seconds
out, row = cases.measures(case, geoms, names, cart, info)
row["it"] = used
print(case, "ladder", levels, json.dumps(row, default=float), flush=True)
pickle.dump((geoms, out, names, row), open(f"comp_{case}_ladder_{'_'.join(map(str, levels))}{'_deliv' if delivered else ''}.pkl", "wb"))
