"""Compact per-variant summary from data/metrics_<case>.pkl (written by analyze.py).

usage: python summary.py CASE
"""

import os
import pickle
import sys

import numpy as np

H = os.path.dirname(os.path.abspath(__file__))
case = sys.argv[1]
M = pickle.load(open(f"{H}/data/metrics_{case}.pkl", "rb"))
for s, cw in sorted({k[1:3] for k in M}):
    print(f"\n{case} strength {s:g} coast_weight {cw:g}")
    print(f"{'variant':12s} {'#below (q .2..1)':18s} {'C/F min at q 1':>14s} {'flips':>5s} {'IoU mean':>8s} {'IoU min':>7s} "
          f"{'comp q0->q1':>12s} {'max err':>7s} {'valid':>5s} {'holes':>9s} {'t mean':>6s} {'rel':>9s}")
    m0 = M[(case, s, cw, "none", 0.0, 0.0)]
    vs = sorted({k[3:5] for k in M if k[1:3] == (s, cw) and k[3] != "none"},
                key=lambda v: (["barrier", "discount", "quad", "lin", "combo"].index(v[0]), v[1]))
    for mode, w in vs:
        ms = [M[k] for k in sorted((k for k in M if k[1:5] == (s, cw, mode, w)), key=lambda k: k[5])]
        last = ms[-1]
        ratio = np.min(last["cl"][last["floor"] > 0] / last["floor"][last["floor"] > 0])
        print(f"{mode + ' ' + format(w, 'g'):12s} {' '.join(str(len(m['below'])) for m in ms):18s} {ratio:14.2f} "
              f"{sum(m['flips'] for m in ms):5d} {np.mean([m['iou'][0] for m in ms]):8.3f} "
              f"{min(m['iou'][1] for m in ms):7.2f} {m0['comp']:.3f}->{last['comp']:.3f} "
              f"{max(m['err'] for m in ms):7.0e} {str(all(m['valid'] for m in ms)):>5s} "
              f"{','.join(str(m['holes']) for m in ms):>9s} {np.mean([m['time'] for m in ms]):6.1f} "
              f"{','.join(str(len(m['stats']['releases'])) for m in ms):>9s}")
    print(f"(q=0: comp {m0['comp']:.3f}, holes {m0['holes']}, releases {len(m0['stats']['releases'])}, "
          f"t {m0['time']:.1f})")
