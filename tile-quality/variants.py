"""Variants of the direction term on the cached single-tile inputs.

uv run python variants.py name [name ...]
"""
import math
import pickle
import sys
import time
import warnings
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import direction as D  # noqa: E402
import harness as H  # noqa: E402

import carto_flow.symbol_cartogram.layouts.tiles._single as S  # noqa: E402


def cos(deg):
    return math.cos(math.radians(deg))


STEP = (1e-9, 0.0, 0.0)  # right below 90 degrees, as in the pull request
VARIANTS = {
    "step90": STEP,
    "step75": (cos(75), cos(75) - 1e-9, 0.0),
    "ramp30-90": (cos(30.5), cos(90.5), 0.0),
    "ramp30-120": (cos(30.5), cos(120), 0.0),
    "step90+order.5": (1e-9, 0.0, 0.5),
    "step90+order1": (1e-9, 0.0, 1.0),
    "ramp30-90+order.5": (cos(30.5), cos(90.5), 0.5),
    "ramp30-120+order.5": (cos(30.5), cos(120), 0.5),
}


def within_one(xy, ref):
    """Largest share of regions within one step of the reference, over translations; and shared contacts."""
    best = (0.0, 0.0)
    for i in range(len(xy)):
        moved = xy - xy[i] + ref[i]
        near = float((np.linalg.norm(moved - ref, axis=1) < 1.1).mean())
        same = float((np.linalg.norm(moved - ref, axis=1) < 0.1).mean())
        best = max(best, (near, same))
    a = np.triu(np.linalg.norm(xy[:, None] - xy[None], axis=2) < 1.1, 1)
    b = np.triu(np.linalg.norm(ref[:, None] - ref[None], axis=2) < 1.1, 1)
    return best[0], (a & b).sum() / (a | b).sum()


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    refs = D.references()
    for tag in sys.argv[1:] or VARIANTS:
        S._DIRECTION = VARIANTS[tag]
        runs, rows, angle, close = {}, {}, {}, []
        t0 = time.perf_counter()
        for name in H.PLAIN:
            held = pickle.loads((HERE / "cache" / f"{name.replace(':', '_')}.pkl").read_bytes())
            tile = S.assign_single(*held["args"])
            got = np.full(len(held["args"][3]), -1)
            got[tile] = held["got"][held["milp"]]  # input row of each piece, from the captured run
            data = D.inputs(name)[0]
            runs[name] = got
            rows[name] = H.measure(data, got, held["tr"])
            xy = D.positions(got, held["tr"])
            angle[name] = D.angles(name, xy)
            close += [within_one(xy, r) for r in refs.get(name, [])]
        (HERE / "cache" / f"variant_{tag}.res").write_bytes(pickle.dumps(runs))
        print(f"== {tag}  ({time.perf_counter() - t0:.0f}s) within one tile of references {np.mean([c[0] for c in close]):.3f} shared contacts {np.mean([c[1] for c in close]):.3f}")
        for label, names in (("design", D.USED), ("unseen", D.UNSEEN)):
            t = {k: sum(rows[n][k] for n in names) for k in ("pairs", "kept", "false", "lone", "stray", "land_holes", "n")}
            print(f"  {label} kept {t['kept'] / t['pairs']:.3f} false/region {t['false'] / t['n']:.3f} lone {t['lone']} cut off {t['stray']} holes {t['land_holes']}")
            print(f"  {label} {D.summary([angle[n] for n in names])}")
