"""Reference layouts drawn by hand in the tile editor, put on one lattice with the algorithm layouts.

Run from the tiles worktree with PYTHONPATH=<tile-rules-prototype>:<tile-design-study>.
"""
import json, pickle
from pathlib import Path
import numpy as np
from scipy.sparse import csr_array
from scipy.sparse.csgraph import shortest_path
from scipy.spatial import cKDTree
import common as K
import study2 as S

HERE = Path(__file__).parent
R3 = np.sqrt(3) / 2
PAD = 5


def listify(v):
    return json.loads(v.replace("'", '"')) if isinstance(v, str) else v


def refs():
    out = []
    for f in sorted((HERE / "refs").glob("*.json")):
        d = json.loads(f.read_text()); d = d.get("data", d)
        d["cells"] = np.array(listify(d["cells"]), int); d["labels"] = [str(x) for x in listify(d["labels"])]
        out.append(d)
    return sorted(out, key=lambda d: (d["scenario"], d["name"]))


class Case:
    """One map: a padded hexagon lattice, the hand layouts and the algorithm layouts as tile indices on it."""

    def __init__(self, name, rs):
        data = self.data = K.load(name); self.name = name
        ex = K.run_existing(data)
        mp0, tr0, _, _ = ex["tiles"]
        step, org = mp0.step, np.asarray(mp0.cen)[0].copy()

        def axial(c):
            rel = (c - org) / step
            r = -rel[:, 1] / R3
            return np.round(np.c_[rel[:, 0] - r / 2, r]).astype(int)

        s2 = pickle.loads((K.HERE / "cache" / f"{name}_s2.pkl").read_bytes())
        res = pickle.loads((K.HERE / "cache" / f"{name}_res.pkl").read_bytes())
        algo = {"tiles": res["tiles"], "round2": ex["round2"][2], "b": s2["raw+coast+cuts"][0],
                "c": s2["smooth+cuts"][0], "local1": s2["local1"][0]}
        cells = {k: axial(np.asarray(mp0.cen)[v]) for k, v in algo.items()}
        for d in rs:
            lab = [str(x) for x in data["labels"]]
            order = [d["labels"].index(l) for l in lab]
            cells[d["name"].replace("Reference ", "ref")] = d["cells"][order]
        lat0 = axial(np.asarray(mp0.cen))
        allc = np.vstack([lat0, *cells.values()])
        xy = lambda a: org + step * np.c_[a[:, 0] + a[:, 1] / 2, -a[:, 1] * R3]
        P = xy(allc)
        lo, hi = P.min(0) - PAD * step, P.max(0) + PAD * step
        rr = np.arange(np.floor((org[1] - hi[1]) / step / R3), np.ceil((org[1] - lo[1]) / step / R3) + 1)
        g = []
        for r in rr:
            x0 = org[0] + step * r / 2
            for q in np.arange(np.floor((lo[0] - x0) / step), np.ceil((hi[0] - x0) / step) + 1):
                g.append((int(q), int(r)))
        g = np.array(g)
        cen = xy(g)
        index = {tuple(a): i for i, a in enumerate(g.tolist())}
        self.cells = cells
        self.L = {k: np.array([index[tuple(a)] for a in v.tolist()]) for k, v in cells.items()}
        for k, v in self.L.items():
            assert len(set(v.tolist())) == len(v), (name, k)
        ang = np.radians(30 + 60 * np.arange(6))
        import shapely
        hexa = step / np.sqrt(3) * np.c_[np.cos(ang), np.sin(ang)]
        polys = list(shapely.polygons(cen[:, None] + hexa[None]))
        A = np.zeros((len(cen), len(cen)), bool)
        tree = cKDTree(cen)
        for a, b in tree.query_pairs(1.1 * step):
            A[a, b] = A[b, a] = True
        mp = self.mp = K.R.Map.__new__(K.R.Map)
        mp.__dict__.update(mp0.__dict__)
        mp.cen, mp.A, mp.step = cen, A, step
        mp.nb = [np.flatnonzero(A[t]) for t in range(len(cen))]
        mp.H = shortest_path(csr_array(A), unweighted=True, directed=False)
        mp.k_pocket = 4
        self.tr = type("Tr", (), dict(polygons=polys, centers=cen))()
        self.inp = S.Input(data, mp)
        self.grid, self.index = g, index

    def shifted(self, k, dq, dr):
        out = []
        for a in (self.cells[k] + [dq, dr]).tolist():
            t = self.index.get(tuple(a))
            if t is None:
                return None
            out.append(t)
        return np.array(out)
