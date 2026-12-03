"""Compare objective values of lap, milp (cached) and annealing on one map."""
import pickle, sys, time
import common as K, newlayout as NL
case = sys.argv[1]
data = K.load(case)
ex = K.run_existing(data)
ref = K.Reference(data, K.morphed(case, data))
mp, tr, _, _ = ex["tiles"]
f = NL.Objective(mp, tr, ref)
res = pickle.loads((K.HERE / "cache" / f"{case}_res.pkl").read_bytes())
for k, T in res.items():
    if k in ("lap", "milp", "tiles", "round2"):
        print(k, round(f(T), 2))
t0 = time.perf_counter(); f(res["lap"]); print("eval ms", (time.perf_counter() - t0) * 1e3)
for it in (20000, 60000):
    T, dt, info = NL.anneal(mp, tr, ref, res["lap"], iters=it)
    print("anneal", it, round(info["E"], 2), f"{dt:.1f}s", K.short(K.measures(mp, tr, T, ref)))
