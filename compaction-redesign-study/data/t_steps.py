"""Path dependence of the continuation: the same parameters reached in 3, 5 and 10 steps (border cost 2 - k)."""
import pickle

import shapely

import lib2
import zengine2
import carto_flow.compaction.problem as P

P.MAX_BORDER_COST = 2.0
out = {}
for case in ("sa", "eu"):
    for kw in (dict(stickiness=1.0, strength=0.3), dict(stickiness=0.5, strength=0.3), dict(stickiness=1.0, strength=1.0)):
        res = {}
        for steps in (3, 5, 10):
            g, dt, st = zengine2.run_z(case, coast_weight=30.0, release=0.05, steps=steps, **kw)
            res[steps] = (g, lib2.metrics(case, g, dt))
        base = res[5]
        for steps in (3, 10):
            iou, iou_min, hd, hd_max = lib2.compare(case, base[0], res[steps][0])
            flips = len(set(base[1]["pl"]) ^ set(res[steps][1]["pl"]))
            line = (f"{case} {kw} steps {steps} vs 5: flips {flips} IoU {iou:.3f}/{iou_min:.2f} "
                    f"comp {res[steps][1]['comp']:.3f} vs {base[1]['comp']:.3f} time {res[steps][1]['time']:.1f}")
            print(line, flush=True)
            out[(case, tuple(kw.items()), steps)] = (flips, iou, iou_min)
pickle.dump(out, open(lib2.H + "/data/steps.pkl", "wb"))
