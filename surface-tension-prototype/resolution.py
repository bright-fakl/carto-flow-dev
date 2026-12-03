"""Resolution check: the same run at three mesh spacings (US, outline 'pull', s = 0.5 and 1)."""

import json
import sys

import numpy as np
import shapely

from common import DATA, flow_cartogram, load
from run import adjacency, metrics
from surface_tension import Problem, build_mesh, mesh_geometries, solve

name = sys.argv[1] if len(sys.argv) > 1 else "us"
gdf, col, lab = load(name)
flow = flow_cartogram(name)["geoms"]
vals = gdf[col].values
fa = adjacency(flow)
out = open(DATA / f"resolution_{name}.jsonl", "w")
geoms = {}
for rel in [1 / 10, 1 / 20, 1 / 40]:
    mesh = build_mesh(flow, spacing_rel=rel)
    for s in [0.5, 1.0]:
        X, st = solve(Problem(mesh, vals, outline="pull"), s)
        g = mesh_geometries(mesh, X)
        geoms[(rel, s)] = g
        m = metrics(g, vals, ref=flow, ref_adj=fa)
        rec = dict(dataset=name, spacing_rel=rel, s=s, n_vertices=mesh.info["n_vertices"], seconds=st["seconds"],
                   iterations=st["iterations"], **m)
        out.write(json.dumps(rec) + "\n")
        out.flush()
        print({k: round(v, 4) if isinstance(v, float) else v for k, v in rec.items()}, flush=True)
# pairwise shape difference between spacings, per strength
for s in [0.5, 1.0]:
    a, b = geoms[(1 / 20, s)], geoms[(1 / 40, s)]
    inter = shapely.area(shapely.intersection(a, b))
    iou = inter / (shapely.area(a) + shapely.area(b) - inter)
    print(f"s={s}: mean 1-IoU between spacing 1/20 and 1/40: {np.mean(1 - iou):.4f}")
