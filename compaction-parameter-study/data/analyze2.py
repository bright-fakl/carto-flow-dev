import numpy as np, shapely
from analyze import *

def mono_slack(case, runs, slack=0.05):
    g0, tol, pl0 = lib.start_info(case)
    ok = 0
    for p, L0 in pl0.items():
        L = [r[0]["pl"].get(p, 0.0) for r in runs]
        if all(L[i + 1] <= L[i] + slack * L0 + tol for i in range(len(L) - 1)): ok += 1
    return ok / len(pl0)

if __name__ == "__main__":
    # monotone with slack, all stickiness sweeps
    for case in ("sa", "us", "eu"):
        row = []
        for name, tag, vals, par, extra, ntag, nfun, desc in [
            ("new cut", "stk", K, "stickiness", {"old": False, "cut": True}, "stk_n", nk, True),
            ("new nocut", "stk", K, "stickiness", {"old": False, "cut": False}, "stk_n", nk, True),
            ("old cut", "stk", K, "stickiness", {"old": True, "cut": True}, "stk_n", nk, True),
            ("old nocut", "stk", K, "stickiness", {"old": True, "cut": False}, "stk_n", nk, True),
            ("strength", "str", S, "strength", {}, "str_n", ns, False),
            ("strength nocut", "str_nocut", S, "strength", {"cut": False}, "str_n", ns, False),
            ("coast desc", "cw", C, "coast_weight", {}, "cw_n", nc, True),
            ("coast nocut desc", "cw_nocut", C, "coast_weight", {"cut": False}, "cw_n", nc, True),
            ("tgt", "tgt", T, "tgt", {}, "tgt_n", nt, False)]:
            vs = list(vals)[::-1] if desc else list(vals)
            runs = seq(case, tag, vs, par, extra)
            tb = [r[0]["borders"] for r in runs]
            row.append((name, round(spearmanr(range(len(vs)), tb)[0], 2), round(mono_slack(case, runs, 0.0), 2),
                        round(mono_slack(case, runs, 0.05), 2), round(mono_slack(case, runs, 0.15), 2),
                        len({p for r in runs for p in lib.start_info(case)[2] if p not in r[0]["pl"]}),
                        sum(r[0]["lost"] for r in runs) / len(runs)))
        print(case)
        for r in row: print("  ", r)
