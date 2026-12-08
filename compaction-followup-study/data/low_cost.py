"""ZC2 with border cost below 1 (stickiness above 1; cost = 2 - stickiness)."""
import os, pickle, sys
os.environ.setdefault("NUMBA_NUM_THREADS", "2")
from multiprocessing import Pool
import lib2

KS = [1.0, 1.25, 1.5, 1.75]
CFG = {"default": dict(strength=0.3, coast_weight=30.0), "s1c30": dict(strength=1.0, coast_weight=30.0),
       "s1c0": dict(strength=1.0, coast_weight=0.0)}

def work(job):
    case, cfg, k = job
    import zc2
    g, dt, st = zc2.run_z(case, stickiness=k, **CFG[cfg])
    m = lib2.metrics(case, g, dt, 2.0 - k, extra={"stats": st})
    return job, m, g

if __name__ == "__main__":
    cases = sys.argv[1].split(",")
    jobs = [(c, f, k) for c in cases for f in CFG for k in KS]
    out = {}
    with Pool(4) as p:
        for job, m, g in p.imap_unordered(work, jobs):
            out[job] = (m, g)
            print(job, f"t={m['time']:.1f}" if 'time' in m else '', {x: (round(m[x], 3) if isinstance(m[x], float) else m[x]) for x in ('borders','coast','comp','lost','gained','err','valid','holes') if x in m}, flush=True)
    pickle.dump(out, open(f"data/low_{'_'.join(cases)}.pkl", "wb"))
