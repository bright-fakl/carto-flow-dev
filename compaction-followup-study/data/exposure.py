"""Exposure option of ZC2 (question 3): sweep of the exposure parameter e at strength 1.

usage: python exposure.py CASE CW [CW ...]   env ES (default 0,0.1,0.2,0.3,0.4,0.5,0.6), NPROC (default 7),
       OPT (exposure or coast_floor, default exposure)
Appends to data/<OPT>_<case>.pkl: {(coast_weight, value): (metrics, wkb)}.
"""

import os
import pickle
import sys
import time

os.environ.setdefault("NUMBA_NUM_THREADS", "2")
from multiprocessing import Pool  # noqa: E402

import lib2  # noqa: E402

ES = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]


def work(job):
    case, cw, e = job
    import shapely
    import zc2

    try:
        g, dt, st = zc2.run_z(case, strength=1.0, coast_weight=cw, **{os.environ.get("OPT", "exposure"): e})
        m = lib2.metrics(case, g, dt, 1.0, extra={"stats": st})
        return job, m, shapely.to_wkb(g)
    except Exception as ex:  # noqa: BLE001
        return job, {"error": repr(ex)}, None


if __name__ == "__main__":
    case = sys.argv[1]
    cws = [float(x) for x in sys.argv[2:]]
    es = [float(x) for x in os.environ["ES"].split(",")] if "ES" in os.environ else ES
    jobs = [(case, cw, e) for cw in cws for e in es]
    t = time.time()
    res = {}
    with Pool(int(os.environ.get("NPROC", "7")), maxtasksperchild=10) as p:
        for n, (job, m, w) in enumerate(p.imap_unordered(work, jobs, chunksize=1)):
            res[job[1:]] = (m, w)
            print(n, len(jobs), job, round(m.get("time", -1), 1), m.get("error", ""), flush=True)
    path = f"{lib2.H}/data/{os.environ.get('OPT', 'exposure')}_{case}.pkl"
    old = pickle.load(open(path, "rb")) if os.path.exists(path) else {}
    old.update(res)
    pickle.dump(old, open(path, "wb"))
    print("done", round(time.time() - t))
