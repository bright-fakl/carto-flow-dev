"""Compare the energy and time of the integer program with annealing on the same inputs.

uv run python study.py capture     # runs the current library once per case, stores the inputs of assign_single
uv run python study.py compare ...
"""
import pickle
import sys
import time
import warnings
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402

import carto_flow.symbol_cartogram.layouts.tiles._single as S  # noqa: E402
import anneal as A  # noqa: E402

CACHE = HERE / "cache"


def capture(names):
    CACHE.mkdir(exist_ok=True)
    original = S.assign_single
    for name in names:
        f = CACHE / f"{name.replace(':', '_')}.pkl"
        if f.exists():
            continue
        data = H.load(name)
        held = {}

        def spy(*args):
            t = time.perf_counter()
            out = original(*args)
            held.update(args=args, milp=out, seconds=time.perf_counter() - t)
            return out

        S.assign_single = spy
        got, tr, dt, _ = H.run(data)
        S.assign_single = original
        held.update(tr=tr, got=got)
        f.write_bytes(pickle.dumps(held))
        print("captured", name, f"{held['seconds']:.1f}s", flush=True)


def load(name):
    return pickle.loads((CACHE / f"{name.replace(':', '_')}.pkl").read_bytes())


def problem(name, **terms):
    held = load(name)
    p = S._Problem(*held["args"])
    geometries, working, part, centers, nbrs, polygons, step = held["args"]
    return held, p, A.arrays(p, polygons, working, **terms)


if __name__ == "__main__":
    cmd, names = sys.argv[1], sys.argv[2:] or H.PLAIN
    if cmd == "capture":
        capture(names)
    else:
        warnings.filterwarnings("ignore")
        for name in names:
            held, p, a = problem(name)
            e0 = A.energy(held["milp"], a, S._CUT)
            line = f"{name:20s} n {p.n:3d} milp {e0:8.1f} ({held['seconds']:5.1f}s) |"
            for sweeps in (2000, 10000, 50000):
                es, ts, Ts = [], [], []
                for seed in (0, 1, 2):
                    t = time.perf_counter()
                    T = A.solve(a, p.nbrs, sweeps=sweeps, seed=seed)
                    ts.append(time.perf_counter() - t)
                    es.append(A.energy(T, a, S._CUT))
                    Ts.append(T)
                agree = np.mean([np.mean(Ts[i] == Ts[j]) for i, j in ((0, 1), (0, 2), (1, 2))])
                line += f" {sweeps}: {min(es):.1f}-{max(es):.1f} agree {agree:.2f} {np.median(ts):.1f}s |"
            print(line, flush=True)
