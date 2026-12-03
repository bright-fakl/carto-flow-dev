"""Position cost by distance to the morphed region instead of its centroid: lap and 1-hop milp (10 s)."""
import pickle, sys, time
import common as K, newlayout as NL
NL.POSITION = "region"
cases = sys.argv[1:] or K.DEV + K.HOLDOUT
for case in cases:
    data = K.load(case)
    ex = K.run_existing(data)
    ref = K.Reference(data, K.morphed(case, data))
    mp, tr, _, _ = ex["tiles"]
    res = pickle.loads((K.HERE / "cache" / f"{case}_res.pkl").read_bytes())
    T0, dt0, _ = NL.lap(mp, tr, ref)
    T1, dt1, info = NL.milp_layout(mp, tr, ref, time_limit=10, start=T0, hops=1)
    res["lapR"], res["localR"] = T0, T1
    print(f"{case:9s} lapR   {dt0:5.1f}s {K.short(K.measures(mp, tr, T0, ref))}", flush=True)
    print(f"{case:9s} localR {dt1:5.1f}s st{info.get('status')} {K.short(K.measures(mp, tr, T1, ref))}", flush=True)
    (K.HERE / "cache" / f"{case}_res.pkl").write_bytes(pickle.dumps(res))
