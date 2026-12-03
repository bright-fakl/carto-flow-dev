"""Objective and time of the raw+coast and smooth MILPs at node limits 1, 50, 500."""
import sys
import common as K, study2 as S
for case in sys.argv[1:]:
    data = K.load(case)
    ex = K.run_existing(data)
    mp, tr, _, _ = ex["tiles"]
    inp = S.Input(data, mp)
    for v in ("raw+coast", "smooth"):
        q, cg = S.targets(v, case, data, inp, mp)
        out = []
        for nl in (1, 50, 500):
            S.NODE_LIMIT = nl
            T, dt, info = S.solve(mp, tr, inp, q, cg, coast=True)
            out.append(f"nodes {nl}: obj {info.get("obj", float("nan")):.1f} bound {info.get("bound") or float("nan"):.1f} {dt:.1f}s")
        print(case, v, " | ".join(out), flush=True)
