"""Why Brazil is buried (question 3): ZC2 on equal-area South America at strength 1, with a snapshot after every
continuation step and the log of topology changes.

usage: python brazil.py [COAST_WEIGHT ...]   (default 0 3 30)
Writes data/brazil_<cw>.pkl: dict(snaps=[(t, wkb, stats)], log=[...], final=(metrics, wkb)).
"""

import os
import pickle
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "4")

import lib2  # noqa: E402
import numpy as np  # noqa: E402
import shapely  # noqa: E402
import zc2  # noqa: E402

NAMES = lib2.names("sa")


def per_region(geoms, case="sa"):
    """Coast share, coast length, neighbor count and neighbor names of every region."""
    g = np.asarray(geoms, dtype=object)
    u = shapely.union_all(g).boundary
    cl = np.array([shapely.length(shapely.intersection(x.boundary, u)) for x in g])
    per = shapely.length(g)
    pl = lib2.pair_lengths(g, lib2.start_info(case)[1])
    nb = [[] for _ in g]
    for a, b in pl:
        nb[a].append(b)
        nb[b].append(a)
    return cl / per, cl, per, nb


def tension(geoms, cost=1.0):
    """Tension energy of a result: (coast + cost * borders) / sum of disk perimeters of the areas."""
    g = np.asarray(geoms, dtype=object)
    coast = shapely.union_all(g).length
    borders = (shapely.length(g).sum() - coast) / 2
    norm = np.sum(2 * np.sqrt(np.pi * shapely.area(g)))
    return (coast + cost * borders) / norm


if __name__ == "__main__":
    for cw in [float(x) for x in sys.argv[1:]] or [0.0, 3.0, 30.0]:
        snaps, log = [], []
        g, dt, st = zc2.run_z("sa", strength=1.0, coast_weight=cw, snapshots=snaps, log=log)
        m = lib2.metrics("sa", g, dt)
        out = dict(snaps=[(t, shapely.to_wkb(np.asarray(s, dtype=object)), x) for t, s, x in snaps], log=log,
                   final=(m, shapely.to_wkb(g)))
        pickle.dump(out, open(f"{lib2.H}/data/brazil_{int(cw)}.pkl", "wb"))
        print(f"coast_weight {cw}: time {dt:.1f} comp {m['comp']:.3f} tension {tension(g):.4f}")
        for t, s, _ in snaps:
            f, cl, per, nb = per_region(s)
            print(f"  t={t:.1f} Brazil coast share {f[4]:.3f} neighbors {len(nb[4])} "
                  f"({','.join(NAMES[j][:4] for j in sorted(nb[4]))}) tension {tension(s):.4f}")
        for e in log:
            if e[1] == "release" and (4 in e[2] or 4 in e[3] or -1 in e[3]):
                print("   ", e[0], e[1], [NAMES[j][:4] for j in e[2]],
                      [NAMES[j][:4] if j >= 0 else "WATER" for j in e[3]])
        print("   events:", sum(1 for e in log if e[1] == "release"), "releases,",
              sum(1 for e in log if e[1] == "zip"), "zips")
