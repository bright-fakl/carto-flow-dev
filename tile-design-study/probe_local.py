"""milp restricted to tiles within 1 or 2 hops of the lap solution; measures and figures for all maps."""
import pickle, sys, time
import numpy as np
import common as K, newlayout as NL
import run as RUN
cases = sys.argv[1:] or K.DEV + K.HOLDOUT
for case in cases:
    data = K.load(case)
    ex = K.run_existing(data)
    ref = K.Reference(data, K.morphed(case, data))
    mp, tr, _, _ = ex["tiles"]
    cached = pickle.loads((K.HERE / "cache" / f"{case}_res.pkl").read_bytes())
    T0 = cached["lap"]
    for h in (1, 2):
        T, dt, info = NL.milp_layout(mp, tr, ref, time_limit=30, start=T0, hops=h)
        cached[f"local{h}"] = T
        print(f"{case:9s} local{h} {dt:5.1f}s status {info.get('status')} gap {info.get('gap', np.nan):.3f} vars {info['vars']}  {K.short(K.measures(mp, tr, T, ref))}", flush=True)
    (K.HERE / "cache" / f"{case}_res.pkl").write_bytes(pickle.dumps(cached))
