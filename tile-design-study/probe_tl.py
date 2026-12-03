"""local1 milp objective at time limits 3, 10 and 30 s."""
import pickle, sys
import common as K, newlayout as NL
for case in sys.argv[1:]:
    data = K.load(case)
    ex = K.run_existing(data)
    ref = K.Reference(data, K.morphed(case, data))
    mp, tr, _, _ = ex["tiles"]
    f = NL.Objective(mp, tr, ref)
    res = pickle.loads((K.HERE / "cache" / f"{case}_res.pkl").read_bytes())
    out = []
    for tl in (3, 10):
        T, dt, info = NL.milp_layout(mp, tr, ref, time_limit=tl, start=res["lap"], hops=1)
        out.append(f"{tl}s: {f(T):.2f}")
        res[f"local1_{tl}s"] = T
    print(case, "lap", round(f(res["lap"]), 2), *out, "30s:", round(f(res["local1"]), 2), flush=True)
    (K.HERE / "cache" / f"{case}_res.pkl").write_bytes(pickle.dumps(res))
