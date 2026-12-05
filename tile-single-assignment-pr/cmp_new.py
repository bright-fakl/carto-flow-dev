import sys, pickle
import numpy as np
import common as K, common_ref as C
from score import descriptive
new = pickle.load(open(sys.argv[1], "rb"))
rs = C.refs(); store = {}
for name in new:
    c = C.Case(name, [r for r in rs if r["scenario"] == name])
    pos = new[name]["pos"]; org, step = c.mp.cen[c.index[(0, 0)]], c.mp.step
    rel = (pos - org) / step; r = -rel[:, 1] / C.R3
    f = np.c_[rel[:, 0] - r / 2, r]; ax = np.round(f).astype(int)
    assert np.abs(f - ax).max() < 0.05, name
    T = np.array([c.index[tuple(a)] for a in ax.tolist()]); c.L["new"] = T; c.cells["new"] = ax
    for key in ("tiles", "b", "new"):
        d = descriptive(c, c.L[key]); close = []
        for k in [k for k in c.L if k.startswith("ref")]:
            best = (0.0, 0.0)
            for i in range(-6, 7):
                for j in range(-6, 7):
                    U = c.shifted(key, i, j)
                    if U is not None:
                        h = c.mp.H[U, c.L[k]]; best = max(best, (float((h <= 1).mean()), float((h == 0).mean())))
            x, y = np.triu(c.mp.A[np.ix_(c.L[key], c.L[key])], 1), np.triu(c.mp.A[np.ix_(c.L[k], c.L[k])], 1)
            close.append(f"{best[0]:.2f}/{(x & y).sum() / (x | y).sum():.2f}")
        same = np.mean(c.L[key] == c.L["b"])
        print(f"{name:10s} {key:6s} same-as-b {same:.2f} holes {d['enclosed']} boxed {d['boxed']} side {d['side_lost']} tips {d['tip_lost']} touch {d['touch']:.2f} false {d['false']} far {d['far']} rules {d['rules']} refs {' '.join(close)}", flush=True)
    store[name] = c.cells
pickle.dump(store, open("/home/fakl/carto-flow-dev/tile-single-assignment-pr/new_cells.pkl", "wb"))
