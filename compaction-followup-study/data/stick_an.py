"""Analysis of the stickiness sweeps of ZC2 (question 2), including the default setting of the previous study.

usage: python stick_an.py   prints one line per map and setting; writes data/stick_table.pkl
"""

import pickle

import lib2
import numpy as np
import shapely
from scipy.stats import spearmanr

PREV = "/home/fakl/carto-flow/.claude/worktrees/agent-a4f4882d5ed6f9db1/study2/data/sweep_ZC2_{}.pkl"
K = [0.0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0]
CONFIGS = ["s03c30", "s04c30", "s08c30", "s1c30", "s1c3", "s1c0"]


def series(case):
    d = pickle.load(open(f"{lib2.H}/data/stick_{case}.pkl", "rb"))
    prev = pickle.load(open(PREV.format(case), "rb"))
    out = {}
    for cfg in CONFIGS:
        if cfg == "s03c30":
            out[cfg] = [prev.get(("sweep", "stickiness", k)) for k in K]
        else:
            out[cfg] = [d.get((cfg, k)) for k in K]
    return out


def young(k):
    return 2 * np.degrees(np.arccos(min((2 - k) / 2, 1)))


def analyze(case):
    rows = {}
    for cfg, runs in series(case).items():
        if any(r is None or r[1] is None for r in runs):
            print(case, cfg, "missing runs")
            continue
        M = [r[0] for r in runs]
        G = [shapely.from_wkb(r[1]) for r in runs]
        B = np.array([m["borders"] for m in M])
        Cst = np.array([m["coast"] for m in M])
        rho = spearmanr(K, B)[0]
        steps_up = np.diff(B) / B[-1]  # change of border length per step of k (k increasing)
        iou = lib2.compare(case, G[0], G[-1])
        _, tol, _ = lib2.start_info(case)
        p0, p1 = set(lib2.pair_lengths(G[0], tol)), set(lib2.pair_lengths(G[-1], tol))
        # neighboring k: flips of pairs between consecutive runs
        flips = []
        for a, b in zip(G[:-1], G[1:]):
            flips.append(len(set(lib2.pair_lengths(a, tol)) ^ set(lib2.pair_lengths(b, tol))))
        cw = [m.get("coast_water", np.nan) for m in M]
        rows[cfg] = dict(
            dB=B[0] / B[-1] - 1, dC=Cst[0] / Cst[-1] - 1, rho=rho, mono=float(np.mean(steps_up >= -0.002)),
            iou=iou[0], iou_min=iou[1], hd=iou[3], pairdiff=len(p0 ^ p1), flips=flips,
            comp=(M[0]["comp"], M[-1]["comp"]), water=(cw[-1], cw[3], cw[0]), young=(young(1), young(0.45), young(0)),
            time=np.median([m["time"] for m in M]),
        )
        r = rows[cfg]
        print(f"{case} {cfg:7s} borders k0/k1 {r['dB']:+.1%} coast {r['dC']:+.1%} rho(B,k) {rho:+.2f} "
              f"mono {r['mono']:.2f} IoU(k0,k1) {r['iou']:.3f}/{r['iou_min']:.2f} Hausdorff max {r['hd']:.2f} "
              f"pairs k0 vs k1 {r['pairdiff']} flips {flips} comp {r['comp'][0]:.3f}/{r['comp'][1]:.3f} "
              f"water angle k1/.45/0 {cw[-1]:.0f}/{cw[3]:.0f}/{cw[0]:.0f} (Young 120/{young(0.45):.0f}/0) "
              f"t {r['time']:.1f}", flush=True)
    return rows


if __name__ == "__main__":
    table = {c: analyze(c) for c in ["sa", "us", "eu", "af"]}
    pickle.dump(table, open(f"{lib2.H}/data/stick_table.pkl", "wb"))
