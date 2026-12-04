"""Time a configuration and compare with the v3 result: uv run python bench4.py <config> <case,...> [tag]

Configurations are in CONFIGS (keyword arguments of st4.run on top of the v2 base at stickiness 1).
Results: data/res_<case>_<config>.pkl, one JSON line per run in data/bench.jsonl.
"""
import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import shapely

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent / "v2")]
import experiment as E  # noqa: E402

V3 = HERE.parent / "v3" / "data"
DATA = HERE / "data"
DATA.mkdir(exist_ok=True)

CONFIGS = {
    "v3": dict(),
    "jit1": dict(jitter=1e-3, seed=1),
    "jit2": dict(jitter=1e-3, seed=2),
    "h10": dict(spacing_rel=1 / 10),
    "h14": dict(spacing_rel=1 / 14),
    "fs": dict(fast=("solve",)),
    "fsa": dict(fast=("solve", "assemble")),
    "fast": dict(fast=("solve", "assemble", "energy")),
    "stall": dict(fast=("solve", "assemble", "energy"), stall_stop=True),
    "z60": dict(fast=("solve", "assemble", "energy"), stall_stop=True, zip_iter=60),
    "r10": dict(fast=("solve", "assemble", "energy"), stall_stop=True, solver=dict(refresh=10)),
    "mo5": dict(fast=("solve", "assemble", "energy"), stall_stop=True, solver=dict(momentum=0.5)),
    "mo8": dict(fast=("solve", "assemble", "energy"), stall_stop=True, solver=dict(momentum=0.8)),
    "ms1": dict(fast=("solve", "assemble", "energy"), stall_stop=True, solver=dict(move_stop=(30, 0.1, 95))),
    "ms2": dict(fast=("solve", "assemble", "energy"), stall_stop=True, solver=dict(move_stop=(30, 0.2, 95))),
    "ms2r": dict(fast=("solve", "assemble", "energy"), stall_stop=True, solver=dict(move_stop=(30, 0.2, 95), refresh=10)),
    "ms1o": dict(fast=("solve", "assemble", "energy", "order"), stall_stop=True, solver=dict(move_stop=(30, 0.1, 95))),
    "t2": dict(fast=("solve", "assemble", "energy", "order"), stall_stop=True, solver=dict(move_stop=(30, 0.1, 95)),
               thin_inner=2),
    "jf1": dict(fast=("solve", "assemble", "energy"), jitter=1e-3, seed=1),
    "jf2": dict(fast=("solve", "assemble", "energy"), jitter=1e-3, seed=2),
    "rec": dict(fast=("solve", "assemble", "energy", "order"), stall_stop=True, solver=dict(move_stop=(30, 0.1, 95))),
    "rec-t2": dict(fast=("solve", "assemble", "energy", "order"), stall_stop=True, solver=dict(move_stop=(30, 0.1, 95)),
                   thin_inner=2),
    "m300": dict(fast=("solve", "assemble", "energy"), stall_stop=True, max_iter=300),
}


def load(path):
    return [shapely.from_wkb(b) for b in pickle.loads(Path(path).read_bytes())["geoms"]]


def shape_diff(a, b):
    """Per region 1 - IoU."""
    a, b = np.asarray(a, dtype=object), np.asarray(b, dtype=object)
    i = shapely.area(shapely.intersection(a, b))
    u = shapely.area(shapely.union(a, b))
    return 1 - i / u


def evaluate(case, geoms, flow):
    m = E.metrics(case, geoms, flow)
    ref = V3 / f"res_{case}_k1_st3.pkl"
    if ref.exists():
        d = shape_diff(load(ref), geoms)
        m["diff_mean"], m["diff_max"] = float(d.mean()), float(d.max())
        m["diff_max_name"] = E.CASES[case]["labels"][int(np.argmax(d))]
        r = load(ref)
        fa = E.adjacency(flow)
        lab = E.CASES[case]["labels"]
        ra, ga = E.adjacency(r), E.adjacency(geoms)
        m["adj_vs_v3"] = dict(only_v3=sorted(f"{lab[a]}-{lab[b]}" for a, b in ra - ga),
                              only_new=sorted(f"{lab[a]}-{lab[b]}" for a, b in ga - ra))
    return m


def main(cfg, cases, mod="st4"):
    import importlib
    if mod == "st3":
        sys.path.insert(0, str(HERE.parent / "v3"))
    st = importlib.import_module(mod)
    for case in cases:
        flow = E.geoms_of(case, "flow")
        kw = dict(E.BASE, **E.VARIANTS["k1"], **CONFIGS[cfg])
        t = time.perf_counter()
        geoms, s = st.run(flow, E.CASES[case]["values"], **kw)
        sec = time.perf_counter() - t
        m = evaluate(case, geoms, flow)
        rec = dict(config=cfg, case=case, seconds=round(sec, 2), rounds=s["rounds"], iterations=s["iterations"],
                   n_vertices=s["n_vertices"], timers={k: round(v, 2) for k, v in s["timers"].items()},
                   extra=s.get("extra"), **m)
        print(f"{case} {cfg}: {sec:.1f} s, {s['rounds']} rounds, {s['iterations']} it, n {s['n_vertices']}, "
              f"{rec['timers']}")
        print(f"  compactness {m['ipq_mean']:.3f}/{m['ipq_min']:.3f} area {m['area_err_max']:.1e} holes {m['holes']} "
              f"overlap {m['overlap_frac']:.1e} valid {m['valid']} lost {m['lost']} gained {m['gained']}")
        if "diff_mean" in m:
            print(f"  vs v3: 1-IoU mean {m['diff_mean']:.4f} max {m['diff_max']:.3f} ({m['diff_max_name']}) "
                  f"{m['adj_vs_v3']}", flush=True)
        with open(DATA / "bench.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
        (DATA / f"res_{case}_{cfg}.pkl").write_bytes(pickle.dumps(dict(geoms=[shapely.to_wkb(x) for x in geoms])))



CONFIGS["st3"] = dict()  # v3 itself: uv run python bench4.py st3 <cases> st3
CONFIGS["rec2"] = dict(CONFIGS["rec"], solver=dict(move_stop=(30, 0.1, 95, True)))
for _sd in range(1, 6):  # small perturbations (vertices moved by 1e-3 of the spacing) of v3 behavior and of rec
    CONFIGS[f"fast-j{_sd}"] = dict(CONFIGS["fast"], jitter=1e-3, seed=_sd)
    CONFIGS[f"rec-j{_sd}"] = dict(CONFIGS["rec"], jitter=1e-3, seed=_sd)
    CONFIGS[f"rec2-j{_sd}"] = dict(CONFIGS["rec2"], jitter=1e-3, seed=_sd)


if __name__ == "__main__":
    for _c in sys.argv[1].split(","):
        main(_c, sys.argv[2].split(","), *(sys.argv[3:4]))
