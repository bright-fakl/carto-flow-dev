"""Final round-2 variants: raw+coast and smooth, with connectivity cuts (2 rounds), node limit 1. Adds to the _s2 cache."""
import pickle, sys
import common as K, study2 as S
cases = sys.argv[1:] or K.DEV + K.HOLDOUT
for case in cases:
    data = K.load(case)
    ex = K.run_existing(data)
    mp, tr, _, _ = ex["tiles"]
    inp = S.Input(data, mp)
    res = pickle.loads((K.HERE / "cache" / f"{case}_s2.pkl").read_bytes())
    for v, base in (("raw+coast+cuts", "raw+coast"), ("smooth+cuts", "smooth")):
        q, cg = S.targets(base, case, data, inp, mp)
        T, dt, info = S.solve(mp, tr, inp, q, cg, coast=True, cut_rounds=2)
        m = S.measures2(mp, T, inp)
        res[v] = (T, dt, m)
        print(f"{case:9s} {v:15s} {dt:5.1f}s cuts {info['cuts']} {S.fmt(m)}  {S.named(case, data['labels'], mp, T, inp)}", flush=True)
    (K.HERE / "cache" / f"{case}_s2.pkl").write_bytes(pickle.dumps(res))
