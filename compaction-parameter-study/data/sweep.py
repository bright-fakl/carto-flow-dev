import os, sys, pickle, time
os.environ["NUMBA_NUM_THREADS"] = "2"
from multiprocessing import Pool
import lib

K = [0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0]
S = [0.05, 0.1, 0.2, 0.3, 0.45, 0.6, 0.8, 1.0]
C = [0, 3, 10, 30, 100, 300, 1000]
T = [0, 0.025, 0.05, 0.1, 0.15, 0.2, 0.3]

def nk(k): return k + 0.02 if k < 1 else 0.98
def ns(s): return s + 0.02 if s < 1 else 0.98
def nc(c): return c * 1.05 if c > 0 else 1.0
def nt(a): return a + 0.01

def jobs(case):
    J = []
    def add(tag, **kw): J.append((case, tag, tuple(sorted(kw.items()))))
    for old in (False, True):
        for cut in (True, False):
            for k in K:
                add("stk", stickiness=k, old=old, cut=cut)
                add("stk_n", stickiness=nk(k), old=old, cut=cut)
    for s in S:
        add("str", strength=s); add("str_n", strength=ns(s))
        add("str_nocut", strength=s, cut=False)
    for c in C:
        add("cw", coast_weight=c); add("cw_n", coast_weight=nc(c))
        add("cw_nocut", coast_weight=c, cut=False)
    for k in (1.0, 0.5, 0.0):
        for sp in (False, True):
            add("split", stickiness=k, allow_split=sp)
        for cut in (False, True):
            add("cutarm", stickiness=k, cut=cut)
    for a in T:
        add("tgt", tgt=a); add("tgt_n", tgt=nt(a)); add("tgt_nocut", tgt=a, cut=False)
    add("det", ); add("det2", ); add("det", stickiness=0.5); add("det2", stickiness=0.5)
    return J

def work(job):
    case, tag, kw = job
    kw = dict(kw)
    tgt = kw.get("tgt", 0.0)
    try:
        g, dt, w = lib.run(case, **kw)
        m = lib.metrics(case, g, dt, tgt)
        m["warn"] = w
        import shapely
        return job, m, shapely.to_wkb(g)
    except Exception as e:
        return job, {"error": repr(e)}, None

if __name__ == "__main__":
    cases = sys.argv[1:] or ["sa", "us", "eu"]
    allj = []
    for c in cases:
        seen = set()
        for j in jobs(c):
            allj.append(j)
    t = time.time()
    res = {}
    with Pool(6) as p:
        for n, (job, m, w) in enumerate(p.imap_unordered(work, allj, chunksize=1)):
            res.setdefault(job, []).append((m, w))
            if n % 20 == 0: print(n, len(allj), time.time() - t, flush=True)
    pickle.dump(res, open(lib.H + "/res_" + "_".join(cases) + ".pkl", "wb"))
    print("done", time.time() - t)
