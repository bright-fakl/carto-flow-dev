"""Question 1a: M with separate components (islands and small fragments) on equal-area South America.

usage: python m_islands.py [SETTING ...]   settings as in m_ladder.py
Writes data/m_islands_<setting>.pkl: {variant: (metrics, wkb, stats)}.
"""

import os
import pickle
import sys

import lib2
import m2
import numpy as np
import shapely
from m_ladder import SETTINGS

FAST = dict(fft32=True, water_free=True, band=True)
VARIANTS = [
    ("band", dict(FAST)),
    ("band+components", dict(FAST, components=True)),
    ("coarse", dict(FAST, coarse=True)),
    ("coarse+components", dict(FAST, coarse=True, components=True)),
]


def island_report(g):
    """Parts per region, whether the Falklands (region 2) touch other land, area of the smallest parts."""
    g = np.asarray(g, dtype=object)
    parts = [len(shapely.get_parts(x)) for x in g]
    others = shapely.union_all(np.delete(g, 2))
    gap = shapely.distance(g[2], others) / np.sqrt(shapely.area(g).mean())
    small = {n: sorted(round(float(p.area / x.area), 4) for p in shapely.get_parts(x))
             for n, x in zip(lib2.names("sa"), g) if len(shapely.get_parts(x)) > 1}
    return parts, gap, small


if __name__ == "__main__":
    only = os.environ.get("VARIANTS")
    for s in sys.argv[1:] or ["s0"]:
        path = f"{lib2.H}/data/m_islands_{s}.pkl"
        res = pickle.load(open(path, "rb")) if os.path.exists(path) else {}
        for name, kw in VARIANTS:
            if only and name not in only.split(","):
                continue
            g, dt, st = m2.run_m2("sa", **SETTINGS[s], **kw)
            m = lib2.metrics("sa", g, dt)
            res[name] = (m, shapely.to_wkb(g), st)
            parts, gap, small = island_report(g)
            print(f"{s} {name:18s} t={dt:5.1f} comp={m['comp']:.3f} dev120={m['int_dev']:.1f} lost={m['lost']} "
                  f"gained={m['gained']} err={m['err']:.1e} holes={m['holes']} parts={parts} "
                  f"Falkland gap={gap:.3f} multipart={small}", flush=True)
            pickle.dump(res, open(path, "wb"))
