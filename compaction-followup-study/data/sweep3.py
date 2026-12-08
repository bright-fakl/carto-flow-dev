"""Stickiness sweeps of ZC2 at other settings than the default (question 2).

usage: python sweep3.py CONFIG [CONFIG ...]    configs: s1c30 s1c3 s1c0 s04c30 s08c30 (strength, coast weight)
       env CASES (default sa,us,eu,af), NPROC (default 7), KS (default the eight values below)
Appends to data/stick_<case>.pkl: {(config, stickiness): (metrics, wkb)}.
"""

import os
import pickle
import signal
import sys
import time

os.environ.setdefault("NUMBA_NUM_THREADS", "2")
from multiprocessing import Pool  # noqa: E402

import lib2  # noqa: E402

K = [0.0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0]
CONFIGS = {
    "s1c30": dict(strength=1.0, coast_weight=30.0),
    "s1c3": dict(strength=1.0, coast_weight=3.0),
    "s1c0": dict(strength=1.0, coast_weight=0.0),
    "s04c30": dict(strength=0.4, coast_weight=30.0),
    "s08c30": dict(strength=0.8, coast_weight=30.0),
}


def _alarm(*_):
    raise TimeoutError()


def work(job):
    case, cfg, k = job
    import shapely
    import zc2

    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(400)
    try:
        g, dt, st = zc2.run_z(case, stickiness=k, **CONFIGS[cfg])
        signal.alarm(0)
        m = lib2.metrics(case, g, dt, 2.0 - k, extra={"stats": st})
        return job, m, shapely.to_wkb(g)
    except TimeoutError:
        return job, {"error": "timeout"}, None
    except Exception as e:  # noqa: BLE001
        signal.alarm(0)
        return job, {"error": repr(e)}, None


if __name__ == "__main__":
    cases = os.environ.get("CASES", "sa,us,eu,af").split(",")
    ks = [float(x) for x in os.environ["KS"].split(",")] if "KS" in os.environ else K
    jobs = [(c, cfg, k) for cfg in sys.argv[1:] for c in cases for k in ks]
    t = time.time()
    res = {c: {} for c in cases}
    with Pool(int(os.environ.get("NPROC", "7")), maxtasksperchild=10) as p:
        for n, (job, m, w) in enumerate(p.imap_unordered(work, jobs, chunksize=1)):
            res[job[0]][job[1:]] = (m, w)
            print(n, len(jobs), job, round(m.get("time", -1), 1), m.get("error", ""), round(time.time() - t),
                  flush=True)
    for c in cases:
        path = f"{lib2.H}/data/stick_{c}.pkl"
        old = pickle.load(open(path, "rb")) if os.path.exists(path) else {}
        old.update(res[c])
        pickle.dump(old, open(path, "wb"))
    print("done", round(time.time() - t))
