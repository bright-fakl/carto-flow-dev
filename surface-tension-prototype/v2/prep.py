"""Collect the test cases (input, flow cartogram, v1 anchored result, labels, colors) into data/cases.pkl.

Run from the tiles worktree with PYTHONPATH=<tile-rules-prototype>:<tile-design-study>.
"""
import importlib.util
import pickle
import sys
from pathlib import Path

import numpy as np
import shapely

V2 = Path(__file__).parent
V1 = V2.parent
sys.path = [str(V1.parent / "tile-design-study")] + [p for p in sys.path if Path(p or ".").resolve() not in (V1.resolve(), V2.resolve())]
import common as K  # noqa: E402  (tile-design-study)

spec = importlib.util.spec_from_file_location("v1common", V1 / "common.py")
C1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C1)


def wkb(gs):
    return [shapely.to_wkb(g) for g in gs]


def colors_of(geoms):
    return [tuple(map(float, c)) if not isinstance(c, str) else c
            for c in K.R.C.colors(np.array([g.centroid.coords[0] for g in geoms]))]


cases = {}
for case in ["s-america", "asia", "europe", "africa"]:
    panels = dict(pickle.loads((V1 / "data" / f"equal_{case}.pkl").read_bytes()))
    data = K.load(case)
    flow = panels["equal-area flow cartogram"]
    cases[f"eq-{case}"] = dict(input=wkb(panels["input"]), flow=wkb(flow), v1=wkb(panels["outline anchored (weight 30), s=0.1"]),
                               labels=list(data["labels"]), colors=colors_of(flow), values=np.ones(len(flow)),
                               title=f"{case}, equal area")
for name in ["us", "europe"]:
    gdf, col, lab = C1.load(name)
    flow = pickle.loads((V1 / "data" / f"flow_{name}.pkl").read_bytes())["geoms"]
    v1 = pickle.loads((V1 / "data" / f"extra_{name}_30.pkl").read_bytes())[0.1]
    labels = [str(x)[:4] for x in gdf[lab]]
    if name == "us":
        labels = list(gdf[lab].astype(str))
    cases[f"pop-{name}"] = dict(input=wkb(gdf.geometry.values), flow=wkb(flow), v1=wkb(v1), labels=labels,
                                colors=colors_of(flow), values=gdf[col].values.astype(float), title=f"{name}, population")
for k, c in cases.items():
    print(k, len(c["flow"]), len(c["labels"]), c["labels"][:8])
(V2 / "data" / "cases.pkl").write_bytes(pickle.dumps(cases))
