"""Before and after figures of the step floor change (issue 202). Run with the library of the PR branch."""
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

import carto_flow.flow_cartogram.stepsize as ss
from carto_flow import data
from carto_flow.flow_cartogram import CartogramWorkflow, MorphOptions, create_flow_cartogram

warnings.filterwarnings("ignore")
HERE = Path(__file__).parent
FLOORS = {"before (dt/8)": 0.125, "after (dt*1e-5)": 1e-5}
states = data.load_us_census(population=True).reset_index(drop=True)
districts = data.load_us_census(population=True, level="congressional_district").reset_index(drop=True)

def signed(geoms, gdf):
    a = shapely.area(np.asarray(list(geoms), dtype=object)); w = gdf["Population"].to_numpy(float)
    return (a / (w / w.sum() * a.sum()) - 1) * 100

def options(**kw):
    return MorphOptions(show_progress=False, snapshot_every=1, **kw)

CASES = [("States, grid 256, tolerances 1e-6", states, dict(grid=256, mean_tol=1e-6, max_tol=1e-6, n_iter=300, stall_patience=None)),
         ("Districts, grid 128, 0.2 % / 0.4 %", districts, dict(grid=128, mean_tol=0.002, max_tol=0.004, n_iter=400))]
fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
final = {}
for ax, (title, gdf, kw) in zip(axes, CASES):
    for (name, floor), color in zip(FLOORS.items(), ("C1", "C0")):
        ss.FLOOR = floor
        r = create_flow_cartogram(gdf, "Population", options=options(**kw))
        trace = [np.abs(signed(s.geometry, gdf)).max() for s in r.snapshots.snapshots]
        ax.semilogy(trace, color=color, lw=1, label=f"{name}: {r.status.value}, {r.niterations} it.")
        final[title, name] = r.get_geometry()
        print(title, name, r.status.value, r.niterations, np.abs(signed(r.get_geometry(), gdf)).max(), flush=True)
    ax.set_title(title)

ax = axes[2]
for (name, floor), color in zip(FLOORS.items(), ("C1", "C0")):
    ss.FLOOR = floor
    wf = CartogramWorkflow(districts, "Population", options=options(grid=256, mean_tol=0.002, max_tol=0.004, n_iter=500))
    wf.morph_multiresolution(min_resolution=128, levels=3)
    trace = [np.abs(signed(s.geometry, districts)).max() for r in wf.results[1:] for s in r.snapshots.snapshots]
    its = sum(r.niterations for r in wf.results[1:])
    err = np.abs(signed(wf.last.get_geometry(), districts)).max()
    ax.semilogy(trace, color=color, lw=1, label=f"{name}: {wf.last.status.value}, {its} it.")
    print("multires", name, wf.last.status.value, its, err, flush=True)
ax.set_title("Districts, multiresolution, 0.2 % / 0.4 %\n(the one slower case)")
for ax in axes:
    ax.set_xlabel("iteration"); ax.set_ylabel("maximum area error (%)"); ax.legend(fontsize=8); ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(HERE / "fig_traces.png", dpi=130)

title = CASES[0][0]
values = {name: signed(final[title, name], states) for name in FLOORS}
lim = max(np.abs(v).max() for v in values.values())
fig, axes = plt.subplots(1, 2, figsize=(13, 4), layout="constrained")
for ax, name in zip(axes, FLOORS):
    g = states[["geometry"]].copy(); g["geometry"] = list(final[title, name]); g["e"] = values[name]
    g.plot(column="e", cmap="RdBu_r", vmin=-lim, vmax=lim, ax=ax, edgecolor="0.3", linewidth=0.3)
    ax.set_title(f"{name}: maximum error {np.abs(values[name]).max():.4f} %"); ax.axis("off")
fig.colorbar(matplotlib.cm.ScalarMappable(matplotlib.colors.Normalize(-lim, lim), "RdBu_r"), ax=axes, shrink=0.8, label="area error (%)")
fig.savefig(HERE / "fig_maps.png", dpi=130)
