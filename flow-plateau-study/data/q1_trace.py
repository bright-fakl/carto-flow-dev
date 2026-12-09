"""Q1: per-region error trace of the default run (states, grid 256, 15000 iterations, stall rule off)."""
import json
import sys

sys.path.insert(0, "/home/fakl/carto-flow-dev/flow-plateau-study/data")
from harness import *

name = sys.argv[1] if len(sys.argv) > 1 else "states"
n = int(sys.argv[2]) if len(sys.argv) > 2 else 15000
gdf = load(name)
run(gdf, 3)
r, res = run(gdf, n)
c = Base.log
E = np.array(c.errs, dtype=np.float64)  # (n, regions), signed log2 errors of the state after each iteration
np.save(f"/tmp/q1_{name}.npy", E)
A = np.abs(E)
lag = A.sum(1)
mx = A.max(1)
best_l1 = int(np.argmin(lag))
best_max = int(np.argmin(mx))
out = dict(dataset=name, n=n, result=r, regions=E.shape[1], best_by_l1=best_l1 + 1, best_by_max=best_max + 1)
rows = []
for it in sorted({50, 100, 150, 200, 300, 500, 1000, 2000, 4000, 8000, 15000} & set(range(1, n + 1))):
    a = A[it - 1]
    rows.append(dict(it=it, frac=c.fracs[it - 1], share=c.shares[it - 1], max=float(a.max()), median=float(np.median(a)),
                     p90=float(np.percentile(a, 90)), mean=float(a.mean()), argmax=int(a.argmax()),
                     n_pos=int((E[it - 1] > 0).sum())))
out["rows"] = rows
# window analysis in the plateau: windows of 100 iterations
W = 100
wins = []
for s in range(200, n - W + 1, 1000):
    seg = A[s : s + W]
    segs = E[s : s + W]
    setter = seg.argmax(1)
    cnt = np.bincount(setter, minlength=E.shape[1])
    # per-region mean |e| in window, and lag of region ordering
    reg_mean = seg.mean(0)
    # sign alternation: fraction of consecutive pairs with sign change
    alt = float((np.sign(segs[1:]) != np.sign(segs[:-1])).mean())
    # slow component: window mean of signed error per region (alternation removed)
    slow = segs.mean(0)
    wins.append(dict(start=s + 1, n_distinct_max_setters=int((cnt > 0).sum()), top_setter_share=float(cnt.max() / W),
                     max_of_window_max=float(seg.max()), min_of_window_max=float(seg.max(1).min()),
                     mean_of_region_means=float(reg_mean.mean()), max_region_mean=float(reg_mean.max()),
                     ratio_maxregion_to_mean=float(reg_mean.max() / reg_mean.mean()), alt_rate=alt,
                     max_abs_slow=float(np.abs(slow).max()), rms_slow=float(np.sqrt((slow**2).mean())),
                     rms_fast=float(np.sqrt(((segs - slow) ** 2).mean()))))
out["windows"] = wins
# best-iterate: which regions set max at best, and how the L1 minimum relates to max
out["at_best_l1"] = dict(max=float(mx[best_l1]), l1=float(lag[best_l1]), argmax=int(A[best_l1].argmax()))
out["min_max_over_run"] = float(mx.min())
out["last_1000_max_range"] = [float(mx[-1000:].min()), float(mx[-1000:].max())]
out["last_1000_l1_range"] = [float(lag[-1000:].min()), float(lag[-1000:].max())]
# running best curves
out["curve"] = dict(it=list(range(1, n + 1, 50)), max=[float(x) for x in mx[::50]], l1=[float(x) for x in lag[::50]],
                    run_best_l1=[float(x) for x in np.minimum.accumulate(lag)[::50]],
                    run_best_l1_max=[float(mx[np.argmin(lag[: i + 1])]) for i in range(0, n, 50)],
                    run_best_max=[float(x) for x in np.minimum.accumulate(mx)[::50]], frac=c.fracs[::50], share=c.shares[::50])
json.dump(out, open(f"/home/fakl/carto-flow-dev/flow-plateau-study/data/q1_{name}.json", "w"))
print(json.dumps({k: v for k, v in out.items() if k != "curve"}, indent=1)[:6000])
