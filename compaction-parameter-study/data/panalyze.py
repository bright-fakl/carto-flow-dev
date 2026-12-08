import pickle, sys
import numpy as np, shapely
from scipy.stats import spearmanr
import lib
from sweep import K, nk
from analyze2 import mono_slack
import analyze as A

def row(case, cut, res, variant):
    if variant == "base":
        g = lambda k: A.get(case, "stk", stickiness=k, old=False, cut=cut)
    else:
        g = lambda k: (res[(variant, case, cut, k)][0], shapely.from_wkb(res[(variant, case, cut, k)][1]))
    vs = K[::-1]
    runs = [g(k) for k in vs]
    nr = [A.get(case, "stk_n", stickiness=nk(k), old=False, cut=cut) for k in vs] if variant == "base" else [g(nk(k)) for k in vs]
    b = [r[0]["borders"] for r in runs]
    flips = sum(len(set(r[0]["pl"]) ^ set(n[0]["pl"])) for r, n in zip(runs, nr))
    iou = np.mean([lib.compare(case, r[1], n[1])[0] for r, n in zip(runs, nr)])
    iou_min = np.min([lib.compare(case, r[1], n[1])[1] for r, n in zip(runs, nr)])
    lost = [r[0]["lost"] for r in runs]
    return (f"{variant:5s} {case} cut={cut!s:5s} rho={spearmanr(range(8), b)[0]:+.2f} mono5%={mono_slack(case, runs, .05):.2f} "
            f"flips={flips:2d} IoU={iou:.3f} IoUmin={iou_min:.2f} lost={lost} borders={[round(x/1e3) for x in b]} "
            f"comp={[round(r[0]['comp'],2) for r in runs]} disp={[round(r[0]['disp'],2) for r in runs]} "
            f"err={max(r[0]['err'] for r in runs):.0e} hol={max(r[0]['holes'] for r in runs)} t={np.mean([r[0]['time'] for r in runs]):.1f}")

if __name__ == "__main__":
    A_ = {}
    for v in sys.argv[1:]:
        res = pickle.load(open(lib.H + f"/proto_{v}.pkl", "rb"))
        for case in ("sa", "us", "eu"):
            for cut in (True, False):
                print(row(case, cut, res, v))
    for case in ("sa", "us", "eu"):
        for cut in (True, False):
            print(row(case, cut, None, "base"))
