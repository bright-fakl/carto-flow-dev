"""Fast M (coarse-to-fine, band, components) on the other maps against ZC2 at the same settings.

usage: python m_maps_an.py CASE [CASE ...]
ZC2 at strength 0.3 comes from the previous study (stickiness sweep, value 1), at strength 1 from data/stick_<case>.pkl.
"""

import pickle
import sys

import lib2
import numpy as np
import shapely

PREV = "/home/fakl/carto-flow/.claude/worktrees/agent-a4f4882d5ed6f9db1/study2/data/sweep_ZC2_{}.pkl"


def line(tag, m):
    return (f"{tag:22s} t {m['time']:6.1f} comp {m['comp']:.3f} dev120 {m['int_dev']:5.1f} lost {m['lost']} "
            f"gained {m['gained']} err {m['err']:.1e} holes {m['holes']} parts {m['nparts']}")


for case in sys.argv[1:]:
    d = pickle.load(open(f"{lib2.H}/data/m_maps_fast_{case}.pkl", "rb"))
    st = pickle.load(open(f"{lib2.H}/data/stick_{case}.pkl", "rb"))
    prev = pickle.load(open(PREV.format(case), "rb"))
    g0 = lib2.start_info(case)[0]
    nin = sum(len(shapely.get_parts(x)) for x in g0)
    print(case, "input parts", nin)
    zc = {("sweep", "strength", 0.3): prev[("sweep", "stickiness", 1.0)][0],
          ("sweep", "strength", 1.0): st[("s1c30", 1.0)][0], ("sweep", "coast_weight", 0.0): st[("s1c0", 1.0)][0],
          ("sweep", "coast_weight", 3.0): st[("s1c3", 1.0)][0]}
    for key, (m, w) in sorted(d.items(), key=lambda x: str(x[0])):
        if "error" in m:
            print(key, m["error"])
            continue
        g = shapely.from_wkb(w)
        missing = [n for n, x in zip(lib2.names(case), g) if x.is_empty or x.area == 0]
        print(line(f"M {key[0][:5]} {key[1][:6]} {key[2]:g}", m), "missing", missing)
        if key in zc:
            print(line("  ZC2 same setting", zc[key]))
    a, b = d[("sweep", "strength", 0.3)], d[("neighbor", "strength", 0.306)]
    print("  M neighbor (strength 0.306) IoU mean/min, Hausdorff mean/max:",
          np.round(lib2.compare(case, shapely.from_wkb(a[1]), shapely.from_wkb(b[1])), 3))
