"""Time and compare versions: uv run python bench.py <st2|st3> <case,...> <variant,...>"""
import json
import pickle
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent / "v2")]
import experiment as E  # noqa: E402

mod = __import__(sys.argv[1])
E.VARIANTS["k1-stop"] = dict(lam=1.0, stop_frac=6e-3)
(HERE / "data").mkdir(exist_ok=True)
for case in sys.argv[2].split(","):
    flow = E.geoms_of(case, "flow")
    for vn in sys.argv[3].split(","):
        t = time.perf_counter()
        geoms, st = mod.run(flow, E.CASES[case]["values"], **dict(E.BASE, **E.VARIANTS[vn]))
        sec = time.perf_counter() - t
        m = E.metrics(case, geoms, flow)
        rec = dict(version=sys.argv[1], case=case, variant=vn, seconds=round(sec, 1), rounds=st["rounds"],
                   iterations=st["iterations"], timers={k: round(v, 1) for k, v in st["timers"].items()}, **m)
        print(case, vn, rec["seconds"], "s", st["rounds"], "rounds", st["iterations"], "it", rec["timers"])
        print(f"  compactness {m['ipq_mean']:.3f}/{m['ipq_min']:.3f} area {m['area_err_max']:.1e} holes {m['holes']} "
              f"overlap {m['overlap_frac']:.1e} lost {m['lost']} gained {m['gained']}", flush=True)
        with open(HERE / "data" / "bench.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
        (HERE / "data" / f"res_{case}_{vn}_{sys.argv[1]}.pkl").write_bytes(
            pickle.dumps(dict(geoms=[E.shapely.to_wkb(x) for x in geoms])))
