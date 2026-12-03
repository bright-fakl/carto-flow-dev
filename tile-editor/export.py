"""Export maps and starting layouts of the study to data.json for the reference-map editor.

Run from the tiles worktree with PYTHONPATH=<tile-rules-prototype>:<tile-design-study>.
Coordinates are in tile steps, y pointing down. Cells are axial (q, r): x = q + r/2, y = r * sqrt(3)/2.
"""
import json
import pickle
from pathlib import Path

import numpy as np
import shapely
from matplotlib.colors import to_hex

import common as K

HERE = Path(__file__).parent
NAMES = {"states": "US states", "europe": "Europe", "africa": "Africa", "s-america": "South America",
         "asia": "Asia", "n-america": "North America", "ny": "New York districts", "ca": "California districts"}
LAYOUTS = [("round2", "Round-2 search"), ("raw+coast+cuts", "(b) original map + coast"),
           ("smooth+cuts", "(c) smoothed morph + coast"), ("local1", "local1 (equal-area targets)"),
           ("tiles", "Tiles layout today")]


def unit_names(data, n):
    g = data["gdf"]
    col = next((c for c in ("State Name", "name") if c in g.columns), None)
    out = list(data["labels"])
    if col and not data["labels"][0].isdigit():
        uog = np.asarray(data["unit_of_geom"])
        for u in range(n):
            vals = sorted({str(v) for v in g[col].to_numpy()[uog == u]})
            if len(vals) == 1:
                out[u] = vals[0]
    return out


out = []
for case, title in NAMES.items():
    data = K.load(case)
    ex = K.run_existing(data)
    mp, tr, _, _ = ex["tiles"]
    step = mp.step
    cen = np.asarray(mp.cen)
    org = cen[0]
    rel = (cen - org) / step * [1, -1]
    r = rel[:, 1] / (np.sqrt(3) / 2)
    q = rel[:, 0] - r / 2
    cells = np.round(np.c_[q, r]).astype(int)
    assert np.abs(np.c_[q, r] - cells).max() < 0.02, f"{case}: lattice is not pointy-top hexagonal"
    s2 = pickle.loads((K.HERE / "cache" / f"{case}_s2.pkl").read_bytes())
    res = pickle.loads((K.HERE / "cache" / f"{case}_res.pkl").read_bytes())
    layouts = []
    for key, name in LAYOUTS:
        if key == "tiles":
            T = res["tiles"]
        elif key == "round2":
            m2 = ex["round2"][0]
            assert np.allclose(m2.cen, cen)
            T = ex["round2"][2]
        else:
            T = s2[key][0]
        assert len(set(map(int, T))) == len(T)
        layouts.append(dict(key=key, name=name, cells=cells[T].tolist()))

    geoms = K.R.C.unit_geometries(data)

    def rings(g):
        g = shapely.transform(g, lambda xy: (xy - org) / step * [1, -1])
        parts = sorted(shapely.get_parts(g), key=lambda p: -p.area)
        keep = [p for i, p in enumerate(parts) if p.geom_type == "Polygon" and (i == 0 or p.area > 0.01)]
        d = []
        for p in keep:
            p = p.simplify(0.025)
            if p.is_empty:
                continue
            for ring in [p.exterior, *p.interiors]:
                xy = np.round(np.asarray(ring.coords)[:-1], 3)
                d.append("M" + "L".join(f"{x:g} {y:g}" for x, y in xy) + "Z")
        return "".join(d)

    col = K.R.C.colors(np.array([g.centroid.coords[0] for g in geoms]))
    pairs = [[int(a), int(b)] for a, b, _ in K.R.C.find_bordering_pairs(geoms)]
    out.append(dict(
        key=case, name=title,
        note="The equal-area morph did not converge for this map." if case == "n-america" else "",
        labels=list(data["labels"]), names=unit_names(data, len(geoms)), colors=[to_hex(c) for c in col],
        original=[rings(g) for g in geoms], equal=[rings(g) for g in K.morphed(case, data)],
        neighbors=pairs, layouts=layouts))
    print(case, len(geoms), flush=True)

(HERE / "data.json").write_text(json.dumps(out, separators=(",", ":")))
print((HERE / "data.json").stat().st_size)
