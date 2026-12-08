"""Question 4: run time of ZC2 and of speed-up variants, measured one run at a time (no other runs in parallel).

usage: python zc2_speed.py CASE [CASE ...]   env NUMBA_NUM_THREADS (default 2), VARIANTS (comma list)
Writes data/zc2_speed_<case>.pkl: {(setting, variant): (metrics, wkb, stats)}.
"""

import os
import pickle
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import lib2  # noqa: E402
import numpy as np  # noqa: E402
import shapely  # noqa: E402
import zc2  # noqa: E402

SETTINGS = {"default": dict(), "s1c30": dict(strength=1.0, coast_weight=30.0),
            "s1c0": dict(strength=1.0, coast_weight=0.0), "k0": dict(stickiness=0.0)}
VARIANTS = {
    "base": dict(),
    "repeat": dict(),
    "cache_order": dict(cache_order=True),
    "early_tol": dict(early_solve=dict(energy_tol=1e-2)),
    "early_iter": dict(early_solve=dict(max_iterations=300)),
    "early_move": dict(early_solve=dict(move_tol=0.3)),
    "steps3": dict(steps=3),
    "steps3+early_move": dict(steps=3, early_solve=dict(move_tol=0.3)),
}


def flips(case, ga, gb):
    """Start pairs present in one result and not in the other, plus pairs gained in one only."""
    _, tol, _ = lib2.start_info(case)
    pa, pb = set(lib2.pair_lengths(ga, tol)), set(lib2.pair_lengths(gb, tol))
    return len(pa ^ pb)


if __name__ == "__main__":
    only = os.environ.get("VARIANTS")
    zc2.run_z("sa", strength=0.1, steps=1)  # compile
    for case in sys.argv[1:]:
        path = f"{lib2.H}/data/zc2_speed_{case}.pkl"
        res = pickle.load(open(path, "rb")) if os.path.exists(path) else {}
        for s, skw in SETTINGS.items():
            for v, vkw in VARIANTS.items():
                if only and v not in only.split(","):
                    continue
                g, dt, st = zc2.run_z(case, **skw, **vkw)
                m = lib2.metrics(case, g, dt, 2.0 - skw.get("stickiness", 1.0), extra={"stats": st})
                res[(s, v)] = (m, shapely.to_wkb(g), st)
                b = res.get((s, "base"))
                gb = shapely.from_wkb(b[1])
                same = bool(np.all(shapely.to_wkb(g) == b[1]))
                iou = lib2.compare(case, g, gb)
                print(f"{case} {s:8s} {v:18s} t={dt:5.1f} it={st['iterations']:5d} comp={m['comp']:.3f} "
                      f"lost={m['lost']} identical={same} IoU mean={iou[0]:.3f} min={iou[1]:.2f} "
                      f"pair diff={flips(case, g, gb)}", flush=True)
                pickle.dump(res, open(path, "wb"))
