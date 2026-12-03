"""Final per-map figures: reference, tiles, round 2, grid, lap, milp-local (cached local1, 30 s limit)."""
import csv, pickle, sys
import common as K
import run as RUN
RUN.SUFFIX = "_final"
RUN.LAYOUTS = ["tiles", "round2", "grid", "lap", "local1"]
cases = sys.argv[1:] or K.DEV + K.HOLDOUT
rows, table = [], []
for case in cases:
    data = K.load(case)
    ex = K.run_existing(data)
    ref = K.Reference(data, K.morphed(case, data))
    mp, tr, _, _ = ex["tiles"]
    cached = pickle.loads((K.HERE / "cache" / f"{case}_res.pkl").read_bytes())
    sec = {"lap": 0.1, "local1": float("nan")}
    for k in ("lap", "local1"):
        ex[k] = (mp, tr, cached[k], sec[k])
    res = {k: dict(T=ex[k][2], sec=ex[k][3], m=K.measures(ex[k][0], ex[k][1], ex[k][2], ref)) for k in RUN.LAYOUTS}
    for k in RUN.LAYOUTS:
        table.append(dict(map=case, layout=k, **{c: round(v, 3) if isinstance(v, float) else v for c, v in res[k]["m"].items()}))
    RUN.figure([(case, data, ref, ex, res)], None)
with open(K.HERE / "measures_final.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(table[0])); w.writeheader(); w.writerows(table)
