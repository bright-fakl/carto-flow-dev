"""Annealing on the milp objective with a hotter schedule; objective values against milp."""
import pickle, sys
import numpy as np
import common as K, newlayout as NL
for case in sys.argv[1:]:
    data = K.load(case)
    ex = K.run_existing(data)
    ref = K.Reference(data, K.morphed(case, data))
    mp, tr, _, _ = ex["tiles"]
    f = NL.Objective(mp, tr, ref)
    res = pickle.loads((K.HERE / "cache" / f"{case}_res.pkl").read_bytes())
    print(case, {k: round(f(T), 2) for k, T in res.items() if k in ("lap", "milp", "local1", "local2")})
    for seed in (0, 1):
        T, dt, info = NL.anneal(mp, tr, ref, res["lap"], iters=200000, seed=seed, t_hi=4.0, t_lo=0.05)
        print(f"  anneal seed {seed}: E {info['E']:.2f} {dt:.1f}s  {K.short(K.measures(mp, tr, T, ref))}", flush=True)
        res[f"sa{seed}"] = T
    (K.HERE / "cache" / f"{case}_res.pkl").write_bytes(pickle.dumps(res))
