"""Run time of the variants in one warm process (the sweep times include JIT compilation in the first job of each
worker and contention between workers)."""

import os
import pickle

os.environ["NUMBA_NUM_THREADS"] = "2"
import proto  # noqa: E402

D = pickle.load(open("/home/fakl/carto-flow/.claude/worktrees/agent-a78b8d8a48017a7dd/study3/data/data.pkl", "rb"))
proto.run(D["sa"].geometry.values, "quad", 0.6, 8.0)  # warm up
for case, s, cw in [("sa", 1.0, 0.0), ("us", 1.0, 0.0)]:
    for mode, w, q in [("none", 0, 0), ("barrier", 0, 0.6), ("quad", 8, 0.6), ("quad", 32, 0.6), ("lin", 1, 0.6),
                       ("discount", 0, 0.6), ("barrier", 0, 1.0), ("quad", 32, 1.0), ("lin", 1, 1.0)]:
        _, dt, st = proto.run(D[case].geometry.values, mode, q, w, strength=s, coast_weight=cw)
        print(f"{case} {mode} w={w} q={q}: {dt:.1f} s, rounds {st['rounds']}, iterations {st['iterations']}",
              flush=True)
