"""One-at-a-time sweeps of every method, with neighbor runs (+2 %) and repeats.

usage: python sweep2.py METHOD CASE [CASE ...]   (METHOD: cur, Z, Z1, ZB, M)
Writes data/sweep_METHOD_CASE.pkl: {(tag, params): (metrics, wkb)}.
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
S = [0.05, 0.1, 0.2, 0.3, 0.45, 0.6, 0.8, 1.0]
C = [0.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0]
R = [0.01, 0.02, 0.035, 0.05, 0.075, 0.1, 0.15, 0.2]
DEFAULT = dict(stickiness=1.0, strength=0.3, coast_weight=30.0, release=0.05)


def nk(k):
    return k + 0.02 if k < 1 else 0.98


def nrel(v, top=None):
    if v == 0:
        return 0.3
    if top is not None and v == top:
        return v / 1.02
    return v * 1.02


SWEEPS = {
    "stickiness": (K, nk),
    "strength": (S, lambda v: nrel(v, 1.0)),
    "coast_weight": (C, nrel),
    "release": (R, nrel),
}


def method_params(method):
    return ["stickiness", "strength", "coast_weight"] + ([] if method in ("cur", "M") else ["release"])


def jobs(method, case):
    J = []
    only = os.environ.get("PARAMS")
    for par in method_params(method):
        if only and par not in only.split(","):
            continue
        vals, nf = SWEEPS[par]
        for v in vals:
            J.append((method, case, "sweep", par, v))
            J.append((method, case, "neighbor", par, nf(v)))
    J.append((method, case, "repeat", "stickiness", 1.0))
    J.append((method, case, "repeat", "stickiness", 0.5))
    J.append((method, case, "repeat2", "stickiness", 1.0))
    J.append((method, case, "repeat2", "stickiness", 0.5))
    return J


class Timeout(Exception):
    pass


def _alarm(*_):
    raise Timeout()


def run(method, case, kw):
    if method == "cur":
        return lib2.run_current(case, **kw)
    if method in ("Z", "Z1", "ZB", "ZN"):
        import zengine

        extra = {"Z1": dict(max_rounds=1), "ZB": dict(scale_cost=True), "ZN": dict(remesh=False)}.get(method, {})
        return zengine.run_z(case, **kw, **extra)
    if method == "ZC":
        import zengine2

        return zengine2.run_z(case, **kw, steps=5)
    if method in ("Z2", "ZO2", "ZC2"):  # border cost 2 - k: never above the wetting threshold 2
        import carto_flow.compaction.problem as P

        P.MAX_BORDER_COST = 2.0
        if method == "ZC2":
            import zengine2

            return zengine2.run_z(case, **kw, steps=5)
        if method == "Z2":
            import zengine

            return zengine.run_z(case, **kw)
        import zengine_one

        return zengine_one.run_z(case, **kw)
    if method == "ZO":
        import zengine_one

        return zengine_one.run_z(case, **kw)
    if method == "ZS":
        import zstrict

        return zstrict.run_zs(case, **kw)
    if method == "M":
        import mbo

        return mbo.run_m(case, **kw)
    raise ValueError(method)


def work(job):
    method, case, tag, par, v = job
    kw = dict(DEFAULT)
    kw[par] = v
    if method == "cur":
        kw.pop("release")
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(300)
    try:
        g, dt, st = run(method, case, kw)
        signal.alarm(0)
        from carto_flow.compaction.problem import border_cost

        m = lib2.metrics(case, g, dt, border_cost(kw["stickiness"]), extra={"stats": st})
        import shapely

        return job, m, shapely.to_wkb(g)
    except Timeout:
        return job, {"error": "timeout"}, None
    except Exception as e:  # noqa: BLE001
        signal.alarm(0)
        return job, {"error": repr(e)}, None


if __name__ == "__main__":
    method = sys.argv[1]
    cases = sys.argv[2:]
    nproc = int(os.environ.get("NPROC", "6"))
    allj = [j for c in cases for j in jobs(method, c)]
    t = time.time()
    res = {c: {} for c in cases}
    with Pool(nproc, maxtasksperchild=20) as p:
        for n, (job, m, w) in enumerate(p.imap_unordered(work, allj, chunksize=1)):
            res[job[1]][job[2:]] = (m, w)
            if "error" in m:
                print("ERROR", job, m["error"], flush=True)
            if n % 20 == 0:
                print(method, n, len(allj), round(time.time() - t), flush=True)
    for c in cases:
        pickle.dump(res[c], open(f"{lib2.H}/data/sweep_{method}_{c}.pkl", "wb"))
    print("done", method, cases, round(time.time() - t))
