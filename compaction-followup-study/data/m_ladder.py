"""Speed-up ladder of M on equal-area South America: each step adds one change; run time and result difference.

usage: python m_ladder.py [SETTING ...]   settings: d (strength 0.3, coast weight 30), s30, s3, s0 (strength 1)
Writes data/m_ladder_<setting>.pkl: {step: (metrics, wkb, stats)}. Runs are sequential, one process.
"""

import os
import pickle
import sys

import lib2  # noqa: F401
import m2
import shapely

SETTINGS = {"d": dict(strength=0.3, coast_weight=30.0), "s30": dict(strength=1.0, coast_weight=30.0),
            "s3": dict(strength=1.0, coast_weight=3.0), "s0": dict(strength=1.0, coast_weight=0.0)}
STEPS = [
    ("base", dict()),
    ("+fft32", dict(fft32=True)),
    ("+water_free", dict(fft32=True, water_free=True)),
    ("+band", dict(fft32=True, water_free=True, band=True)),
    ("+coarse", dict(fft32=True, water_free=True, band=True, coarse=True)),
    ("+stop1e-3", dict(fft32=True, water_free=True, band=True, coarse=True, tol=1e-3)),
    ("+threads4", dict(fft32=True, water_free=True, band=True, coarse=True, tol=1e-3, workers=4)),
    # gentler coarse-to-fine: the width is 8 or 6 pixels on each grid instead of 4
    ("band+coarse8", dict(fft32=True, water_free=True, band=True, coarse=True, sigma_px=8.0)),
    ("band+coarse6", dict(fft32=True, water_free=True, band=True, coarse=True, sigma_px=6.0)),
    # neighbor run of the baseline (strength x 0.98), for the method's own sensitivity
    ("base-neighbor", dict(neighbor=True)),
    ("coarse-neighbor", dict(fft32=True, water_free=True, band=True, coarse=True, neighbor=True)),
]

if __name__ == "__main__":
    only = os.environ.get("STEPS")
    for s in sys.argv[1:] or ["d"]:
        path = f"{lib2.H}/data/m_ladder_{s}.pkl"
        res = pickle.load(open(path, "rb")) if os.path.exists(path) else {}
        for name, kw in STEPS:
            if only and name not in only.split(","):
                continue
            kw = dict(kw)
            sett = dict(SETTINGS[s])
            if kw.pop("neighbor", False):
                sett["strength"] *= 0.98
            g, dt, st = m2.run_m2("sa", **sett, **kw)
            m = lib2.metrics("sa", g, dt)
            res[name] = (m, shapely.to_wkb(g), st)
            base = res.get("coarse" if name == "coarse-neighbor" else "base")
            if name == "coarse-neighbor":
                base = res.get("+coarse")
            cmp = lib2.compare("sa", g, shapely.from_wkb(base[1])) if base else (1, 1, 0, 0)
            tm = {k: round(v, 1) for k, v in st["timing"].items()}
            print(f"{s} {name:12s} t={dt:6.1f} comp={m['comp']:.3f} dev120={m['int_dev']:.1f} lost={m['lost']} "
                  f"err={m['err']:.1e} parts={m['nparts']} holes={m['holes']} IoU(base) mean={cmp[0]:.3f} "
                  f"min={cmp[1]:.2f} it={st['iterations']} sw={st['sweeps']} {tm}", flush=True)
            pickle.dump(res, open(path, "wb"))
