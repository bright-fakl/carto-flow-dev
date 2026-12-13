"""One morph with gcomp. Arguments: case name key=value ... (grid, width, cutoff, reach, floor, clip, off, n_iter).
Writes comp_<case>_<name>.pkl (geometries and measures) and prints the measures."""

import json
import pickle
import sys

import cases
import gcomp

case, label = sys.argv[1], sys.argv[2]
kw = {}
for arg in sys.argv[3:]:
    key, value = arg.split("=")
    kw[key] = value if key == "width" and value in ("region", "total") else json.loads(value)
kw.setdefault("n_iter", 2000)
geoms, values, names = cases.load(case)
cart, info = gcomp.morph(geoms, values, **kw)
info.pop("comps", None)
change = info.pop("change", None)
out, row = cases.measures(case, geoms, names, cart, info, overlap=case != "counties")
print(case, label, json.dumps(row, default=float), flush=True)
pickle.dump((geoms, out, names, row), open(f"comp_{case}_{label}.pkl", "wb"))
