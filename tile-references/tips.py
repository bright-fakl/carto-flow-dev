"""Variant (b) plus a peninsula term: the tiles in front of a tip region stay empty.

A tip is a region whose neighbors all lie within less than 160 degrees (study2). For a tip region on tile c,
each of the up to three neighbor tiles of c pointing along the tip direction costs W if occupied.
"""
import inspect, pickle, sys
import numpy as np
import common as K
import study2 as S
import common_ref as C
from score import terms_b, descriptive

src = inspect.getsource(S._solve).replace(
    "    for cross in cuts:",
    """    for r in np.flatnonzero(inp.tip) if TIP_W else []:
        fronts = {}
        for c in cand[r]:
            nbc = np.asarray(mp.nb[c]); d = mp.cen[nbc] - mp.cen[c]
            cos = d @ inp.tipdir[r] / np.linalg.norm(d, axis=1)
            for slot, k in enumerate(np.argsort(-cos)[:3]):
                if cos[k] > 0.2:
                    fronts.setdefault(slot, []).append((int(c), int(nbc[k])))
        for rowsets in fronts.values():
            sj = nx + len(extra); extra.append(TIP_W)
            for c, u in rowsets:
                occ = [(j, 1.0) for rr, j in by_tile.get(u, []) if rr != r]
                if occ:
                    add([(var[(r, c)], 1.0), *occ, (sj, -1.0)], -np.inf, 1)
    for cross in cuts:""")
S.TIP_W = 0.0
exec(src, S.__dict__)

if __name__ == "__main__":
    rs = C.refs()
    names = sys.argv[1:] or K.DEV + K.HOLDOUT
    store = {}
    for name in names:
        data = K.load(name)
        ex = K.run_existing(data)
        mp0, tr0, _, _ = ex["tiles"]
        inp0 = S.Input(data, mp0)
        c = C.Case(name, [r for r in rs if r["scenario"] == name])
        org, step = np.asarray(mp0.cen)[0], mp0.step
        for w in (0.0, 1.5, 3.0):
            S.TIP_W = w
            T0, dt, info = S.solve(mp0, tr0, inp0, inp0.p, inp0.geoms, True, cut_rounds=2)
            rel = (mp0.cen[T0] - org) / step
            r = -rel[:, 1] / C.R3
            T = np.array([c.index[tuple(a)] for a in np.round(np.c_[rel[:, 0] - r / 2, r]).astype(int).tolist()])
            d = descriptive(c, T)
            key = f"w{w}"
            c.L[key] = T
            c.cells[key] = c.grid[T]
            close = []
            for k in [k for k in c.L if k.startswith("ref")]:
                best = (0.0, 0.0)
                for i in range(-6, 7):
                    for j in range(-6, 7):
                        U = c.shifted(key, i, j)
                        if U is not None:
                            h = c.mp.H[U, c.L[k]]
                            best = max(best, (float((h <= 1).mean()), float((h == 0).mean())))
                x, y = np.triu(c.mp.A[np.ix_(T, T)], 1), np.triu(c.mp.A[np.ix_(c.L[k], c.L[k])], 1)
                close.append(f"{k}: within1 {best[0]:.2f} contacts {(x & y).sum() / (x | y).sum():.2f}")
            print(f"{name:10s} w {w:3.1f} {dt:5.1f}s tips-lost {d['tip_lost']}/{d['n_tips']} boxed {d['boxed']} side {d['side_lost']} holes {d['enclosed']} touch {d['touch']:.2f} false {d['false']} far {d['far']} rules {d['rules']} | {'; '.join(close)}", flush=True)
            store.setdefault(name, {})[key] = c.cells[key]
    pickle.dump(store, open(C.HERE / f"tips_{names[0]}.pkl", "wb"))
