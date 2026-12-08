"""Question 1b, second part: the fast M (coarse-to-fine, band, components) on all maps, strength and coast weight
sweeps with neighbor runs (strength or coast weight x 1.02, as in the previous study).

usage: python m_maps.py CASE [CASE ...]   env VARIANT (fast | band, default fast), NPROC (default 8),
       SMALL (any value: only default, its neighbor, strength 1, coast weight 0 and 3)
Writes data/m_maps_<variant>_<case>.pkl: {(tag, param, value): (metrics, wkb, stats)}.
"""

import os
import pickle
import sys
import time
from multiprocessing import Pool

import lib2

S = [0.05, 0.1, 0.2, 0.3, 0.45, 0.6, 0.8, 1.0]
C = [0.0, 3.0, 10.0, 30.0, 100.0]
VARIANTS = {
    "fast": dict(fft32=True, water_free=True, band=True, coarse=True, components=True),
    "band": dict(fft32=True, water_free=True, band=True, components=True),
}


def nrel(v, top=None):
    if v == 0:
        return 0.3
    if top is not None and v == top:
        return v / 1.02
    return v * 1.02


SMALL = [("sweep", "strength", 0.3), ("neighbor", "strength", 0.306), ("sweep", "strength", 1.0),
         ("sweep", "coast_weight", 0.0), ("sweep", "coast_weight", 3.0)]


def jobs(case):
    if os.environ.get("SMALL"):
        return [(case, *j) for j in SMALL]
    J = []
    for v in S:
        J += [(case, "sweep", "strength", v), (case, "neighbor", "strength", nrel(v, 1.0))]
    for v in C:
        J += [(case, "sweep", "coast_weight", v), (case, "neighbor", "coast_weight", nrel(v))]
    return J


def work(job):
    import m2
    import shapely

    case, tag, par, v = job
    kw = dict(strength=0.3, coast_weight=30.0)
    kw[par] = v
    if (tag, par, v) in (("sweep", "coast_weight", 0.0), ("sweep", "coast_weight", 3.0)) and os.environ.get("SMALL"):
        kw["strength"] = 1.0  # the soap-bubble settings
    try:
        g, dt, st = m2.run_m2(case, **kw, **VARIANTS[os.environ.get("VARIANT", "fast")])
        return job, lib2.metrics(case, g, dt, extra={"stats": st}), shapely.to_wkb(g)
    except Exception as e:  # noqa: BLE001
        return job, {"error": repr(e)}, None


if __name__ == "__main__":
    var = os.environ.get("VARIANT", "fast")
    t = time.time()
    for case in sys.argv[1:]:
        res = {}
        with Pool(int(os.environ.get("NPROC", "8"))) as p:
            for job, m, w in p.imap_unordered(work, jobs(case), chunksize=1):
                res[job[1:]] = (m, w)
                if "error" in m:
                    print("ERROR", job, m["error"], flush=True)
        pickle.dump(res, open(f"{lib2.H}/data/m_maps_{var}_{case}.pkl", "wb"))
        ts = sorted(m["time"] for m, _ in res.values() if "time" in m)
        print(case, var, "runs", len(res), "median time", round(ts[len(ts) // 2], 1), "max", round(ts[-1], 1),
              round(time.time() - t), flush=True)
