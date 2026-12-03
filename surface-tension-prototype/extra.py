"""Follow-up runs: low strengths (calibration) and a stronger outline pull.

uv run python extra.py <dataset> <outline_weight> <s,s,...>   appends to data/extra_<dataset>.jsonl, data/extra_<dataset>_<mu>.pkl
"""

import json
import pickle
import sys

from common import DATA, flow_cartogram, load
from run import adjacency, metrics
from surface_tension import Problem, build_mesh, mesh_geometries, solve

name, mu = sys.argv[1], float(sys.argv[2])
strengths = [float(x) for x in sys.argv[3].split(",")]
gdf, col, lab = load(name)
flow = flow_cartogram(name)["geoms"]
vals = gdf[col].values
fa = adjacency(flow)
mesh = build_mesh(flow)
out = {}
with open(DATA / f"extra_{name}.jsonl", "a") as log:
    for s in strengths:
        X, st = solve(Problem(mesh, vals, outline="pull"), s, mu=mu)
        g = mesh_geometries(mesh, X)
        out[s] = g
        rec = dict(dataset=name, run="extra", outline="pull", mu=mu, s=s, seconds=st["seconds"],
                   iterations=st["iterations"], **metrics(g, vals, ref=flow, ref_adj=fa))
        log.write(json.dumps(rec) + "\n")
        log.flush()
        print({k: round(v, 4) if isinstance(v, float) else v for k, v in rec.items()}, flush=True)
(DATA / f"extra_{name}_{mu:g}.pkl").write_bytes(pickle.dumps(out))
