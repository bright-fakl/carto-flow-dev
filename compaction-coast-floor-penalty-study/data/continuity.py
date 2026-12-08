"""Continuity along the penalty weight (SA, strength 1, coast_weight 0, q 0.6) and along a finer q grid (quad w=8).

usage: python continuity.py
"""

import numpy as np

import analyze as A

info = A.start("sa")
runs = A.load("sa")
nm = info[4]


def q_pos(m):
    return bool(np.any(m["floor"] > 0))


def row(lab, k, prev):
    m = A.metrics("sa", runs[k], info)
    fl = len(set(m["pl"]) ^ set(prev["pl"])) if prev else 0
    io = A.iou(m["g"], prev["g"], info[1]) if prev else (1, 1)
    rel = [r for r in m["stats"]["releases"] if 4 in r[0]]
    ratio = np.min(m["cl"][m["floor"] > 0] / m["floor"][m["floor"] > 0]) if q_pos(m) else np.nan
    print(f"{lab:10s} Brazil {m['f'][4]:.3f} below {len(m['below'])} worst C/F {ratio:.2f} flips {fl} "
          f"IoU {io[0]:.3f}/{io[1]:.2f} comp {m['comp']:.3f} t {m['time']:.1f} Brazil releases "
          f"{['/'.join(nm[x][:4] for x in p) for p, _ in rel]}")
    return m


for mode, ws in [("quad", (1, 2, 4, 8, 16, 32, 64)), ("lin", (0.25, 0.5, 0.75, 1, 1.5, 2, 3))]:
    print(f"--- {mode}, q 0.6, weight sweep (IoU and flips vs previous weight)")
    prev = None
    for w in ws:
        prev = row(f"w {w:g}", ("sa", 1.0, 0.0, mode, float(w), 0.6), prev)
print("--- quad w=8, q step 0.1")
prev = row("q 0", ("sa", 1.0, 0.0, "none", 0.0, 0.0), None)
for q in np.round(np.arange(0.1, 1.01, 0.1), 1):
    prev = row(f"q {q:g}", ("sa", 1.0, 0.0, "quad", 8.0, float(q)), prev)
