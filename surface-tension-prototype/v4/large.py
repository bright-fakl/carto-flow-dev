"""Larger maps (US counties, population) for the scaling measurement.

uv run python large.py prep <name>              flow cartogram, cached in data/large_<name>.pkl
uv run python large.py run <name> <config> [st3]  time one surface tension run (bench4 configuration, or v3)
"""
import json
import pickle
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import shapely

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent / "v2")]
DATA = HERE / "data"
DATA.mkdir(exist_ok=True)

SETS = {
    "tx": ["TX"],
    "south": ["TX", "OK", "LA", "AR", "NM", "KS"],
    "big": ["TX", "OK", "LA", "AR", "NM", "KS", "MO", "CO", "MS"],
}


def prep(name):
    warnings.filterwarnings("ignore")
    from carto_flow.data import load_us_census
    from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

    g = load_us_census(level="county")
    g = g[g["State Abbreviation"].isin(SETS[name])].reset_index(drop=True)
    t = time.perf_counter()
    carto = create_flow_cartogram(g, "Population", options=MorphOptions(show_progress=False, validity="repair-quadtree", grid=1024, n_iter=2000))
    sec = time.perf_counter() - t
    flow = list(carto.get_geometry())
    labels = [str(x).split(" County")[0].split(" Parish")[0][:6] for x in g["County Name"]]
    rec = dict(input=[shapely.to_wkb(x) for x in g.geometry], flow=[shapely.to_wkb(x) for x in flow],
               values=g["Population"].values.astype(float), labels=labels, state=list(g["State Abbreviation"]),
               flow_seconds=sec, status=str(carto.status))
    (DATA / f"large_{name}.pkl").write_bytes(pickle.dumps(rec))
    print(name, len(flow), "regions, flow cartogram", round(sec, 1), "s", carto.status, carto.get_errors())


def run(name, cfg, mod="st4"):
    import bench4 as B
    import experiment as E

    d = pickle.loads((DATA / f"large_{name}.pkl").read_bytes())
    flow = [shapely.from_wkb(b) for b in d["flow"]]
    st = __import__(mod)
    kw = dict(E.BASE, **E.VARIANTS["k1"], **(B.CONFIGS[cfg] if mod == "st4" else {}))
    t = time.perf_counter()
    geoms, s = st.run(flow, d["values"], **kw)
    sec = time.perf_counter() - t
    g = np.asarray(geoms, dtype=object)
    A = shapely.area(g)
    T = d["values"] / d["values"].sum() * A.sum()
    ipq = 4 * np.pi * A / shapely.length(g) ** 2
    fl = np.asarray(flow, dtype=object)
    ipq0 = 4 * np.pi * shapely.area(fl) / shapely.length(fl) ** 2
    fa, ga = E.adjacency(flow), E.adjacency(geoms)
    nh, _ = E.holes(geoms)
    nh0, _ = E.holes(flow)
    rec = dict(name=name, config=cfg if mod == "st4" else "v3", regions=len(flow), seconds=round(sec, 1),
               rounds=s["rounds"], iterations=s["iterations"], n_vertices=s["n_vertices"],
               timers={k: round(v, 1) for k, v in s["timers"].items()}, ipq_flow=float(ipq0.mean()),
               ipq_mean=float(ipq.mean()), ipq_min=float(ipq.min()), area_err_max=float(np.abs(A / T - 1).max()),
               valid=bool(shapely.is_valid(g).all()), overlap_frac=float((A.sum() - shapely.union_all(g).area) / A.sum()),
               holes=nh - nh0, lost=len(fa - ga), gained=len(ga - fa))
    print(json.dumps(rec), flush=True)
    with open(DATA / "large.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")
    (DATA / f"res_large_{name}_{rec['config']}.pkl").write_bytes(pickle.dumps(dict(geoms=[shapely.to_wkb(x) for x in geoms])))


if __name__ == "__main__":
    if sys.argv[1] == "prep":
        prep(sys.argv[2])
    else:
        run(sys.argv[2], sys.argv[3], *(sys.argv[4:5]))
