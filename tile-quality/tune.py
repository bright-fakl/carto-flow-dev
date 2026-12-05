"""Search settings of the annealing: energy relative to the best found, agreement between seeds, time."""
import sys
import time
import warnings

import numpy as np

import study as St
import anneal as A
import carto_flow.symbol_cartogram.layouts.tiles._single as S

warnings.filterwarnings("ignore")
NAMES = ["states", "africa", "asia", "ca", "tx", "fl", "n-america", "co:South Carolina", "co:Washington", "co:Oregon",
         "co:Ohio"]
BASE = dict(sweeps=50000, t_high=3.0, t_low=0.05, hops=3, max_chain=5)
VARIANTS = {"base": {}, "low .15": dict(t_low=0.15), "low .3": dict(t_low=0.3), "high 6 low .15": dict(t_high=6.0, t_low=0.15),
            "restarts 4x": dict(restarts=4, sweeps=12500), "reheat 4x": dict(reheat=4, sweeps=12500), "x4 sweeps": dict(sweeps=200000, t_low=0.15)}

if __name__ == "__main__":
    energies, agree, seconds = {}, {}, {}
    for name in NAMES:
        held, p, a = St.problem(name)
        for v, kw in VARIANTS.items():
            es, Ts, ts = [], [], []
            for seed in (0, 1, 2):
                t = time.perf_counter()
                T = A.search(a, p.nbrs, seed=seed, **{**BASE, **kw})
                ts.append(time.perf_counter() - t)
                es.append(A.energy(T, a, S._CUT))
                Ts.append(T)
            energies[name, v] = es
            agree[name, v] = np.mean([np.mean(Ts[i] == Ts[j]) for i, j in ((0, 1), (0, 2), (1, 2))])
            seconds[name, v] = np.median(ts)
        best = min(min(energies[name, v]) for v in VARIANTS)
        e0 = A.energy(held["milp"], a, S._CUT)
        print(f"{name:18s} n {p.n:3d} best {best:7.1f} milp +{e0 - best:6.1f} ({held['seconds']:.0f}s) | " +
              " | ".join(f"{v} +{np.mean(energies[name, v]) - best:.1f} a{agree[name, v]:.2f} {seconds[name, v]:.1f}s" for v in VARIANTS), flush=True)
    print()
    for v in VARIANTS:
        gap = [np.mean(energies[n, v]) - min(min(energies[n, w]) for w in VARIANTS) for n in NAMES]
        print(f"{v:15s} mean gap {np.mean(gap):6.2f} agree {np.mean([agree[n, v] for n in NAMES]):.2f} time {sum(seconds[n, v] for n in NAMES):.1f}s")
