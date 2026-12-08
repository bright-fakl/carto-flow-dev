"""Runs of the floor variants. One pickle per run in data/runs/ (existing runs are skipped).

usage: python sweep.py JOBSET   (sa, us, eu, wsa: weight continuity on SA)
"""

import os
import pickle
import sys
import time

os.environ["NUMBA_NUM_THREADS"] = "2"
from multiprocessing import Pool  # noqa: E402

H = os.path.dirname(os.path.abspath(__file__))
OUT = H + "/data/runs"
DATA = "/home/fakl/carto-flow/.claude/worktrees/agent-a78b8d8a48017a7dd/study3/data/data.pkl"
QS = [0.2, 0.4, 0.6, 0.8, 1.0]
VARIANTS = [("barrier", 0.0), ("quad", 2.0), ("quad", 8.0), ("quad", 32.0), ("lin", 0.5), ("lin", 1.0), ("lin", 2.0),
            ("combo", 8.0), ("discount", 0.0)]
SETTINGS = {"sa": [(1.0, 0.0), (1.0, 3.0), (1.0, 30.0)], "us": [(1.0, 0.0), (0.3, 30.0)], "eu": [(1.0, 0.0), (0.3, 30.0)]}


def key(job):
    case, s, cw, mode, w, q = job
    return f"{case}_{s:g}_{cw:g}_{mode}_{w:g}_{q:g}"


def jobs(name):
    if name == "wsa":
        out = [("sa", 1.0, 0.0, "quad", w, 0.6) for w in (1, 2, 4, 8, 16, 32, 64)]
        out += [("sa", 1.0, 0.0, "lin", w, 0.6) for w in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)]
        out += [("sa", 1.0, 0.0, "quad", 8.0, q) for q in (0.1, 0.3, 0.5, 0.7, 0.9)]
        return [(c, s, cw, m, float(w), q) for c, s, cw, m, w, q in out]
    out = []
    for s, cw in SETTINGS[name]:
        out.append((name, s, cw, "none", 0.0, 0.0))
        out += [(name, s, cw, m, w, q) for m, w in VARIANTS for q in QS]
    return out


def work(job):
    import numpy as np
    import shapely

    import proto

    case, s, cw, mode, w, q = job
    g = pickle.load(open(DATA, "rb"))[case].geometry.values
    try:
        geoms, dt, st = proto.run(g, mode, q, w, strength=s, coast_weight=cw)
        res = dict(job=job, wkb=shapely.to_wkb(np.asarray(geoms, dtype=object)), time=dt, stats=st)
    except Exception as e:  # noqa: BLE001
        res = dict(job=job, error=repr(e))
    pickle.dump(res, open(f"{OUT}/{key(job)}.pkl", "wb"))
    return job, res.get("time", -1), res.get("error", "")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    todo = [j for j in jobs(sys.argv[1]) if not os.path.exists(f"{OUT}/{key(j)}.pkl")]
    if len(sys.argv) > 2:
        todo = todo[: int(sys.argv[2])]
    t = time.time()
    with Pool(3, maxtasksperchild=8) as p:
        for n, (job, dt, err) in enumerate(p.imap_unordered(work, todo, chunksize=1)):
            print(n, len(todo), key(job), round(dt, 1), err, flush=True)
    print("done", round(time.time() - t))
