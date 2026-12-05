"""Weight-independent comparison: term dominance, closeness to the references, contacts across water."""
import pickle
import numpy as np, shapely
import common_ref as C

S = pickle.load(open(C.HERE / "scores.pkl", "rb"))
rs = C.refs()
ALG = ["round2", "b", "c", "local1"]
for name, out in S.items():
    c = C.Case(name, [r for r in rs if r["scenario"] == name])
    inp, mp = c.inp, c.mp
    refk = [k for k in out if k.startswith("ref")]
    for key, label in (("b", "objective b"), ("r", "rule search")):
        for k in refk:
            t = out[k][key][1]
            dom = [a for a in ALG + ["tiles"] if all(out[a][key][1][x] <= t[x] + 0.5 for x in t)]
            worse = {a: [x for x in t if out[a][key][1][x] > t[x] + 0.5] for a in ALG}
            fewest = min(worse, key=lambda a: len(worse[a]))
            print(f"{name:10s} {k} {label}: beaten on every term by {dom or 'none'}; ref beats {fewest} only on {worse[fewest]}")
    # closeness to the references: share within one tile (best shift) and overlap of the tile contacts
    def close(a, b):
        best = (0, 0)
        for i in range(-6, 7):
            for j in range(-6, 7):
                T = c.shifted(a, i, j)
                if T is not None:
                    h = mp.H[T, c.L[b]]
                    best = max(best, (float((h <= 1).mean()), float((h == 0).mean())))
        x, y = np.triu(mp.A[np.ix_(c.L[a], c.L[a])], 1), np.triu(mp.A[np.ix_(c.L[b], c.L[b])], 1)
        return best[0], best[1], float((x & y).sum() / (x | y).sum())
    for k in refk:
        for a in ALG + ["tiles"] + [r for r in refk if r > k]:
            w1, same, ov = close(a, k)
            print(f"{name:10s} close {a:7s} to {k}: within1 {w1:.2f} same {same:.2f} contacts {ov:.2f}")
    # contacts of non-neighbors whose connecting line in the original runs over water
    land = shapely.union_all(shapely.make_valid(np.asarray(inp.geoms, dtype=object)))
    pts = np.array([g.representative_point().coords[0] for g in inp.geoms])
    i, j = np.triu_indices(inp.n, 1)
    seg = shapely.linestrings(np.stack([pts[i], pts[j]], 1))
    water = 1 - shapely.length(shapely.intersection(seg, land)) / shapely.length(seg)
    W = np.zeros((inp.n, inp.n)); W[i, j] = W[j, i] = water
    size = np.bincount(inp.part); main = size[inp.part] > max(2, 0.15 * inp.n)
    for k in list(out):
        T = out[k]["T"]
        A = np.triu(mp.A[np.ix_(T, T)] & ~inp.W, 1) & (W > 0.25)
        x, y = np.nonzero(A)
        same = inp.part[x] == inp.part[y]
        mm = int((~same & (main[x] != main[y])).sum()); ii = int((~same & ~main[x] & ~main[y]).sum())
        mM = int((~same & main[x] & main[y]).sum())
        pairs = " ".join(f"{c.data['labels'][a]}-{c.data['labels'][b]}" for a, b in zip(x[same], y[same]))
        print(f"{name:10s} water {k:7s} same landmass {int(same.sum()):2d} island-mainland {mm} island-island {ii} large-large {mM} | {pairs}")
