"""Figures of the report from the JSON results. Usage: python figures.py RESULTS_DIR OUT_DIR"""

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

src, out = Path(sys.argv[1]), Path(sys.argv[2])
load = lambda name: json.loads((src / name).read_text())
INK, MUTED = "#191919", "#666666"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "text.color": INK,
                     "axes.labelcolor": INK, "axes.edgecolor": "#bbbbbb", "xtick.color": MUTED, "ytick.color": INK})

runs = load("profile.json")
phases = ["vertex moving", "rasterization", "Poisson solve", "rotation fit", "coast distances",
          "rest of component scaling", "everything else"]
colors = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#c4c4c4"]
fig, ax = plt.subplots(figsize=(10, 4.4))
labels = []
for i, r in enumerate(runs):
    t = r["times"]
    field = t.get("component scaling: field", 0.0)
    fit, dist = t.get("  component: rotation fit", 0.0), t.get("  component: distances to coasts", 0.0)
    values = [t["vertex moving"], t["rasterization"], t["Poisson solve and gradient"], fit, dist,
              max(field - fit - dist, 0.0) + t.get("component scaling: solver input", 0.0)]
    values.append(r["total"] - sum(values))
    left = 0.0
    y = i + (0.6 if r["scaling"] else 0.0)
    for v, color, name in zip(values, colors, phases):
        ax.barh(y, v, left=left, color=color, edgecolor="white", linewidth=0.8, label=name if i == 0 else None)
        left += v
    ax.text(left + 0.15, y, f"{left:.1f} s", va="center", color=MUTED)
    labels.append((y, f"{r['grid']}x{r['grid'] // 2}, {'component scaling' if r['scaling'] else 'default options'}"))
ax.set_yticks([y for y, _ in labels], [s for _, s in labels])
ax.invert_yaxis()
ax.set_xlabel("seconds")
ax.set_xlim(0, 23)
ax.legend(frameon=False, loc="upper right")
ax.set_title("Run time by phase, world population on the sphere (longitude-latitude grid)", loc="left")
fig.tight_layout()
fig.savefig(out / "run_time.png", dpi=130)

solver, speed = load("solver.json"), load("speed.json")
fig, axes = plt.subplots(1, 2, figsize=(10, 4))
for kind, color, marker in (("lon-lat", "#257de0", "o"), ("cubed", "#f47230", "s"), ("icosahedral", "#008a17", "^")):
    rows = [r for r in solver if r["grid"] == kind and r["l"] == 16 and r["center"] == "elsewhere"]
    axes[0].loglog([r["cells"] for r in rows], [100 * r["rms"] for r in rows], marker=marker, color=color, lw=2,
                   label={"lon-lat": "longitude-latitude (current)", "cubed": "cubed sphere",
                          "icosahedral": "icosahedral hexagons"}[kind])  # fmt: skip
axes[0].set_xlabel("cells")
axes[0].set_ylabel("RMS velocity error, %")
axes[0].set_title("Solver accuracy (degree 16 pattern)", loc="left")
axes[0].legend(frameon=False)
series = [
    ("current: FFT + tridiagonal", "lonlat_cells", lambda r: r["lonlat_ms"], "#257de0", "o"),
    ("cubed: factored sparse matrix", "cubed_cells", lambda r: r["direct_solve_ms"] + r["gradient_ms"], "#f47230", "s"),
    ("cubed: multigrid + CG (PyAMG)", "cubed_cells", lambda r: r["amg_cg_0.0001_ms"] + r["gradient_ms"], "#6a4ce2", "D"),
]
for name, x, f, color, marker in series:
    axes[1].loglog([r[x] for r in speed], [f(r) for r in speed], marker=marker, color=color, lw=2, label=name)
axes[1].set_xlabel("cells")
axes[1].set_ylabel("ms per velocity solve")
axes[1].set_title("Solver time", loc="left")
axes[1].legend(frameon=False)
fig.tight_layout()
fig.savefig(out / "solver.png", dpi=130)
