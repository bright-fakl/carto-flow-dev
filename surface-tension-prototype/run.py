"""Run the surface tension post-pass on every dataset and record metrics.

uv run python run.py <dataset> <outline>   writes data/st_<dataset>_<outline>.pkl and data/metrics_<dataset>_<outline>.jsonl
"""

import json
import pickle
import sys
import time

import numpy as np
import shapely
from shapely.validation import explain_validity

from common import DATA, DATASETS, flow_cartogram, load
from surface_tension import Problem, build_mesh, mesh_geometries, solve

STRENGTHS = [0.0, 0.1, 0.25, 0.5, 0.75, 1.0]
OUTLINES = ["fixed", "pull", "free"]
MAX_ITER = 800


def adjacency(geoms):
    g = np.asarray(geoms, dtype=object)
    i, j = shapely.STRtree(g).query(g, predicate="intersects")
    k = i < j
    i, j = i[k], j[k]
    inter = shapely.intersection(g[i], g[j])
    L = shapely.length(inter)
    scale = np.sqrt(np.mean(shapely.area(g)))
    return {(a, b) for a, b, l in zip(i, j, L) if l > 1e-4 * scale}


def metrics(geoms, values, ref=None, ref_adj=None):
    g = np.asarray(geoms, dtype=object)
    A = shapely.area(g)
    P = shapely.length(g)
    v = np.asarray(values, float)
    T = v / v.sum() * A.sum()
    err = np.abs(A / T - 1)
    ipq = 4 * np.pi * A / P**2
    union = shapely.union_all(g)
    out = dict(
        area_err_mean=float(err.mean()),
        area_err_max=float(err.max()),
        ipq_mean=float(ipq.mean()),
        ipq_area_weighted=float(np.sum(ipq * A) / A.sum()),
        ipq_min=float(ipq.min()),
        valid=bool(shapely.is_valid(g).all()),
        overlap_frac=float((A.sum() - union.area) / A.sum()),
    )
    if ref is not None:
        r = np.asarray(ref, dtype=object)
        inter = shapely.area(shapely.intersection(g, r))
        iou = inter / (A + shapely.area(r) - inter)
        c0 = shapely.get_coordinates(shapely.centroid(r))
        c1 = shapely.get_coordinates(shapely.centroid(g))
        out["one_minus_iou_mean"] = float(np.mean(1 - iou))
        out["centroid_shift_mean"] = float(
            np.mean(np.linalg.norm(c1 - c0, axis=1) / np.sqrt(T))
        )
        adj = adjacency(g)
        out["adj_lost"] = len(ref_adj - adj)
        out["adj_gained"] = len(adj - ref_adj)
    return out


def main(names, outlines=OUTLINES):
    for name in names:
        for outline in outlines:
            log = open(DATA / f"metrics_{name}_{outline}.jsonl", "w")
            gdf, col, lab = load(name)
            fc = flow_cartogram(name)
            flow = fc["geoms"]
            vals = gdf[col].values
            flow_adj = adjacency(flow)
            t0 = time.perf_counter()
            mesh = build_mesh(flow)
            t_mesh = time.perf_counter() - t0
            res = {
                "input": list(gdf.geometry.values),
                "flow": flow,
                "mesh_info": mesh.info,
                "runs": {},
            }
            base = dict(
                dataset=name, n_regions=len(gdf), mesh_seconds=t_mesh, **mesh.info
            )
            for kind, geoms in [("input", res["input"]), ("flow", flow)]:
                m = metrics(geoms, vals, ref=flow, ref_adj=flow_adj)
                rec = dict(
                    base, run=kind, seconds=fc["seconds"] if kind == "flow" else 0, **m
                )
                log.write(json.dumps(rec, default=float) + "\n")
                print(
                    name,
                    kind,
                    {
                        k: round(v, 4) if isinstance(v, float) else v
                        for k, v in m.items()
                    },
                    flush=True,
                )
            if True:
                for s in STRENGTHS:
                    prob = Problem(mesh, vals, outline=outline)
                    X, st = solve(prob, s, max_iter=MAX_ITER)
                    geoms = mesh_geometries(mesh, X)
                    m = metrics(geoms, vals, ref=flow, ref_adj=flow_adj)
                    bad = [
                        (gdf[lab][i], explain_validity(x))
                        for i, x in enumerate(geoms)
                        if not x.is_valid
                    ]
                    res["runs"][(outline, s)] = dict(
                        geoms=geoms, stats={k: v for k, v in st.items()}
                    )
                    rec = dict(
                        base,
                        run="st",
                        outline=outline,
                        s=s,
                        seconds=st["seconds"],
                        iterations=st["iterations"],
                        ramp_ok=st["ramp_ok"],
                        crossings=st["crossings"],
                        invalid=bad,
                        **m,
                    )
                    log.write(json.dumps(rec, default=float) + "\n")
                    log.flush()
                    print(
                        name,
                        outline,
                        s,
                        f"{st['seconds']:.1f}s it={st['iterations']} ramp={st['ramp_ok']} x={st['crossings']}",
                        {
                            k: round(v, 4) if isinstance(v, float) else v
                            for k, v in m.items()
                        },
                        bad[:3],
                        flush=True,
                    )
            (DATA / f"st_{name}_{outline}.pkl").write_bytes(pickle.dumps(res))


if __name__ == "__main__":
    main([sys.argv[1]], sys.argv[2:] or OUTLINES)
