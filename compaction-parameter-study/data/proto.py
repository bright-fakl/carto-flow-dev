import os, sys, pickle, time
os.environ["NUMBA_NUM_THREADS"] = "2"
from multiprocessing import Pool
import numpy as np, shapely
import lib
from sweep import K, nk
import carto_flow.compaction.engine as E
import carto_flow.compaction.problem as PR

def patch(variant):
    if variant == "R":
        E.MAX_RETRACTIONS = 60
    elif variant in ("A", "B", "C"):
        base = PR.Problem
        f = {"A": lambda c: 0.05 * c, "B": lambda c: 0.05 * c ** 0.5, "C": lambda c: 0.05 * (1 + 2 * (c - 1) / 4)}[variant]
        class P2(base):
            def __init__(self, *a, **kw):
                kw["release_rel"] = f(PR.border_cost(a[7]))
                super().__init__(*a, **kw)
        E.Problem = P2

def work(job):
    variant, case, cut, k = job
    patch(variant)
    g, dt, w = lib.run(case, stickiness=k, cut=cut)
    m = lib.metrics(case, g, dt)
    return job, m, shapely.to_wkb(g)

if __name__ == "__main__":
    variants = sys.argv[1:]
    jobs = [(v, c, cut, k) for v in variants for c in ("sa", "us", "eu") for cut in (True, False) for k in K + [nk(x) for x in K]]
    res = {}
    t = time.time()
    with Pool(6) as p:
        for n, (job, m, w) in enumerate(p.imap_unordered(work, jobs)):
            res[job] = (m, w)
    pickle.dump(res, open(lib.H + "/proto_" + "".join(variants) + ".pkl", "wb"))
    print("done", time.time() - t)
