"""1-hop milp whose candidates also include the tiles next to the lap tiles of true neighbors (10 s limit)."""
import pickle, sys
import common as K, newlayout as NL
NL.JOIN = True
import os
NL.BRIDGE = float(os.environ.get("BRIDGE", NL.BRIDGE))
TAG = os.environ.get("TAG", "join")
cases = sys.argv[1:] or K.DEV + K.HOLDOUT
for case in cases:
    data = K.load(case)
    ex = K.run_existing(data)
    ref = K.Reference(data, K.morphed(case, data))
    mp, tr, _, _ = ex["tiles"]
    res = pickle.loads((K.HERE / "cache" / f"{case}_res.pkl").read_bytes())
    f = NL.Objective(mp, tr, ref)
    T1, dt1, info = NL.milp_layout(mp, tr, ref, time_limit=10, start=res["lap"], hops=1)
    res[TAG] = T1
    print(f"{case:9s} {TAG} {dt1:5.1f}s st{info.get('status')} vars {info['vars']} E {f(T1):.1f} (local1 {f(res['local1']):.1f}) {K.short(K.measures(mp, tr, T1, ref))}", flush=True)
    (K.HERE / "cache" / f"{case}_res.pkl").write_bytes(pickle.dumps(res))
