"""All regions' coast shares: correlation of input and output share, and buried regions (input > 0.05, output < 0.03)."""

import pickle

import numpy as np

import analyze as A

for case in ("sa", "us", "eu"):
    M = pickle.load(open(f"{A.H}/data/metrics_{case}.pkl", "rb"))
    f0, nm = A.start(case)[2], A.start(case)[4]
    for s, cw in sorted({k[1:3] for k in M}):
        for mode, w in [("none", 0.0), ("barrier", 0.0), ("discount", 0.0), ("quad", 8.0), ("quad", 32.0),
                        ("lin", 1.0), ("lin", 2.0)]:
            qs = [0.0] if mode == "none" else [0.6, 1.0]
            out = []
            for q in qs:
                m = M[(case, s, cw, mode, w, q)]
                f = m["f"]
                bur = [nm[i][:6] for i in range(len(f)) if f0[i] > 0.05 and f[i] < 0.03]
                out.append(f"q{q:g}: r {np.corrcoef(f0, f)[0, 1]:.2f} buried {len(bur)} {bur if len(bur) < 4 else ''}")
            print(f"{case} s{s:g} cw{cw:g} {mode} {w:g}: " + " | ".join(out))
