"""Q2: which regions hold the max error on districts once the step no longer limits it (floor 1e-5)."""
import json
import sys

sys.path.insert(0, "/home/fakl/carto-flow-dev/flow-plateau-study/data")
from harness import *

gdf = load("districts")
run(gdf, 3)
r, res = run(gdf, 2000, ctl=make(Floor, floor=1e-5))
E = np.array(Base.log.errs, dtype=float)
A = np.abs(E)
b = int(np.argmin(A.sum(1)))
x0, y0, x1, y1 = gdf.total_bounds
cell = max(x1 - x0, y1 - y0) / 256  # approximately the grid spacing along the long axis
tgt_cells = gdf["value"].to_numpy() / gdf["value"].sum() * gdf.geometry.area.sum() / cell**2
print("cell", cell, "regions", len(gdf), "target cells min/median", tgt_cells.min(), np.median(tgt_cells))
for it in (700, 1000, 1500, 2000, b + 1):
    a = A[it - 1]
    top = np.argsort(-a)[:6]
    print(it, "max", f"{a.max():.2e}", "p99", f"{np.percentile(a, 99):.2e}", "median", f"{np.median(a):.2e}",
          "n>1e-4", int((a > 1e-4).sum()), "top", top.tolist(), [f"{tgt_cells[i]:.1f}" for i in top], [f"{E[it - 1][i]:+.1e}" for i in top])
# error vs size
a = A[1999]
for lo, hi in [(0, 3), (3, 10), (10, 30), (30, 1e9)]:
    m = (tgt_cells >= lo) & (tgt_cells < hi)
    print(f"target cells {lo}-{hi}: n={m.sum()} max {a[m].max() if m.any() else 0:.2e} median {np.median(a[m]) if m.any() else 0:.2e}")
print("share", Base.log.shares[-1], "frac", Base.log.fracs[-1])
out = res.to_geodataframe(include_errors=False, include_density=False).geometry
print("invalid", int((~out.is_valid).sum()))
