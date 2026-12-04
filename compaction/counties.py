"""Texas counties (254 regions, population flow cartogram), compacted.

uv run --project <carto-flow checkout with carto_flow.compaction> python counties.py
Needs ../surface-tension-prototype/v4/data/large_tx.pkl.
"""

import pickle
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.compaction import engine

HERE = Path(__file__).resolve().parent
d = pickle.loads((HERE.parent / "surface-tension-prototype" / "v4" / "data" / "large_tx.pkl").read_bytes())
flow = [shapely.from_wkb(b) for b in d["flow"]]
values = np.asarray(d["values"], float)
targets = values / values.sum() * shapely.area(np.asarray(flow, dtype=object)).sum()
t = time.perf_counter()
result = engine.compact(flow, targets, 0.3, 30.0, 1.0, False)
seconds = time.perf_counter() - t
out = np.asarray(result.geometries, dtype=object)
error = np.abs(shapely.area(out) / targets - 1)


def ipq(g):
    g = np.asarray(g, dtype=object)
    return float((4 * np.pi * shapely.area(g) / shapely.length(g) ** 2).mean())


summary = (f"{seconds:.0f} s, {result.rounds} rounds, finished {result.finished}, compactness {ipq(flow):.2f} to "
           f"{ipq(out):.2f}, largest area error {error.max():.2%}, regions over 1 %: {(error > 0.01).sum()}")
print(summary)
fig, axs = plt.subplots(1, 2, figsize=(16, 8))
for ax, geoms, title in ((axs[0], flow, "Texas counties: flow cartogram"), (axs[1], out, "compact_coverage")):
    for i, g in enumerate(geoms):
        for p in shapely.get_parts(g):
            ax.fill(*p.exterior.xy, fc=plt.cm.tab20(i % 20), ec="k", lw=0.3)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title)
fig.tight_layout()
fig.savefig(HERE / "counties_tx.png", dpi=80)
