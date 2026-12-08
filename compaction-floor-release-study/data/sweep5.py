"""Study 5: release x q grid for the floor penalties (prototype of study 4 on PR 236). One pickle per run in
data/runs/ (existing runs are skipped).

usage: python sweep5.py JOBSET [N]   (sa, us, eu, check)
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
VARIANTS_SA = [("lin", 1.0), ("lin", 2.0), ("quad", 8.0), ("quad", 32.0)]
VARIANTS_SMALL = [("lin", 1.0), ("quad", 32.0)]
SA_SETTINGS = [(1.0, 0.0), (1.0, 3.0), (0.6, 30.0)]


def key(job):
    case, s, cw, mode, w, q, rel = job
    return f"{case}_{s:g}_{cw:g}_{mode}_{w:g}_{q:g}_{rel:g}"


def jobs(name):
    out = []
    if name == "sa":
        for s, cw in SA_SETTINGS:
            for rel in (0.02, 0.05, 0.08, 0.12, 0.2):
                out.append(("sa", s, cw, "none", 0.0, 0.0, rel))
                out += [("sa", s, cw, m, w, q, rel) for m, w in VARIANTS_SA for q in (0.25, 0.5, 0.75, 1.0)]
    elif name in ("us", "eu"):
        for rel in (0.05, 0.12, 0.2):
            out.append((name, 1.0, 0.0, "none", 0.0, 0.0, rel))
            out += [(name, 1.0, 0.0, m, w, q, rel) for m, w in VARIANTS_SMALL for q in (0.5, 1.0)]
    elif name == "check":  # q = 0 with a penalty must equal the none run
        out = [("sa", 1.0, 0.0, "lin", 1.0, 0.0, 0.05), ("sa", 1.0, 0.0, "quad", 32.0, 0.0, 0.05)]
    return out


def work(job):
    import numpy as np
    import shapely

    import proto

    case, s, cw, mode, w, q, rel = job
    g = pickle.load(open(DATA, "rb"))[case].geometry.values
    try:
        geoms, dt, st = proto.run(g, mode, q, w, strength=s, coast_weight=cw, release=rel)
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
