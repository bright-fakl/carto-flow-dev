"""Figures of the flow plateau study. Needs /tmp/q1_states.npy (written by q1_trace.py) and the JSON files in this folder."""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

D = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(D)
plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3, "figure.dpi": 130})
pct = lambda e: 100 * (2.0**e - 1)

# ---- Figure 1: trace of the default run
E = np.load("/tmp/q1_states.npy")
A = np.abs(E)
n = len(E)
q1 = json.load(open(f"{D}/q1_states.json"))
c = q1["curve"]
it = np.array(c["it"])
fig = plt.figure(figsize=(11, 8))
gs = fig.add_gridspec(3, 2, height_ratios=[1.3, 1, 1])
ax = fig.add_subplot(gs[0, :])
ax.semilogy(np.arange(1, n + 1), pct(A.max(1)), color="#888", lw=0.6, label="max error of the iterate")
ax.semilogy(np.arange(1, n + 1), pct(np.median(A, 1)), color="#e69f00", lw=0.8, label="median region error")
ax.semilogy(it, pct(np.array(c["run_best_l1_max"])), color="#0072b2", lw=2, label="max error of the best iterate so far (best = lowest sum of |error|)")
ax.set_xscale("log")
ax.set_xlabel("iteration")
ax.set_ylabel("area error (%)")
ax.set_ylim(1e-5, 1e4)
ax2 = ax.twinx()
ax2.grid(False)
ax2.plot(it, c["frac"], color="#009e73", lw=1, label="step fraction")
ax2.plot(it, c["share"], color="#cc79a7", lw=1, ls="--", label="share of inverted regions")
ax2.set_ylabel("step fraction / share")
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="lower left", fontsize=7)
ax.set_title("States, grid 256, defaults, 15000 iterations, stall rule off: the recorded maximum is flat, only the best iterate moves")

ax = fig.add_subplot(gs[1, 0])
t = np.arange(8000, 8024)
ax.plot(t + 1, E[t, 44] * 1e4, "o-", color="#d55e00", label="region 44 (sets the max)")
ax.plot(t + 1, E[t, 10] * 1e4, "s-", color="#0072b2", ms=3, label="a median region (10)")
ax.axhline(E[8000:8100, 44].mean() * 1e4, color="#d55e00", ls=":", lw=1)
ax.set_xlabel("iteration")
ax.set_ylabel("signed log2 error (1e-4)")
ax.set_title("Period-4 cycle at the step floor; dotted: window mean (slow part)")
ax.legend(fontsize=7)

ax = fig.add_subplot(gs[1, 1])
ws = q1["windows"]
x = [w["start"] for w in ws]
ax.semilogy(x, [w["max_abs_slow"] for w in ws], "o-", color="#0072b2", label="largest |window mean| of a region (slow part)")
ax.semilogy(x, [w["rms_fast"] for w in ws], "s-", color="#d55e00", label="rms of the fast part (all regions)")
ax.semilogy(x, [w["rms_slow"] for w in ws], "^-", color="#009e73", label="rms of the slow part (all regions)")
ax.set_xlabel("iteration (100-iteration windows)")
ax.set_ylabel("log2 error")
ax.set_title("Fast part constant, slow part decays")
ax.legend(fontsize=7)

ax = fig.add_subplot(gs[2, :])
Aw = A[8000:8100]
mean_abs = Aw.mean(0)
order = np.argsort(-mean_abs)
ax.bar(range(E.shape[1]), mean_abs[order] * 1e4, color="#56b4e9")
ax.set_xlabel("regions, sorted by mean |log2 error| in iterations 8001-8100")
ax.set_ylabel("mean |error| (1e-4)")
ax.set_title("Distribution of the per-region error: the largest region is 2.8 times the mean, the lagging group is the same 4 regions in every window")
fig.tight_layout()
fig.savefig(f"{OUT}/fig1_trace.png")
plt.close(fig)

# ---- Figure 2: ladder
styles = {
    "default": ("k", "-"),
    "dt=0.05": ("#7f7f7f", "--"),
    "adaptive_dt=False": ("#7f7f7f", ":"),
    "(a) floor 1/64": ("#56b4e9", "-"),
    "(a) floor 1e-4": ("#0072b2", "-"),
    "(a) floor 1e-5": ("#0072b2", "--"),
    "(b) step ~ 30 x error": ("#d55e00", "-"),
    "(b') physical step, s=0.1": ("#e69f00", "-"),
    "(c) grow back 1.15, floor 1e-5": ("#009e73", "-"),
}
fig, axes = plt.subplots(2, 2, figsize=(11, 7.5))
for r, ds in enumerate(["states", "districts"]):
    L = json.load(open(f"{D}/q3_ladder_{ds}.json"))
    for name, rows in L.items():
        col, ls = styles[name]
        its = [x["iterations_run"] for x in rows]
        axes[r, 0].loglog(its, [x["max_pct"] for x in rows], marker="o", ms=3, color=col, ls=ls, label=name)
        axes[r, 1].loglog([x["seconds"] for x in rows], [x["max_pct"] for x in rows], marker="o", ms=3, color=col, ls=ls)
    axes[r, 0].set_title(f"{ds}: max area error of the returned cartogram")
    axes[r, 0].set_xlabel("iterations run (a run that reaches 1e-6 stops)")
    axes[r, 1].set_xlabel("time (s)")
    axes[r, 0].set_ylabel("%")
    axes[r, 1].set_ylabel("%")
    axes[r, 0].set_ylim(1e-5, 1e2)
    axes[r, 1].set_ylim(1e-5, 1e2)
axes[0, 0].legend(fontsize=6.5, loc="lower left")
fig.tight_layout()
fig.savefig(f"{OUT}/fig2_ladder.png")
plt.close(fig)

# ---- Figure 3: plateau against the floor
import glob

pts = []
for key, floor in [("base", 0.125), ("floor1_64", 1 / 64), ("floor2e-3", 2e-3), ("floor1_1024", 1 / 1024), ("floor1e-3", 1e-3), ("floor5e-4", 5e-4), ("floor1e-4", 1e-4), ("floor1e-5", 1e-5)]:
    f = f"{D}/screen_states_{key}.json"
    if os.path.exists(f):
        j = json.load(open(f))
        last = max(map(int, j["per_cap"]))
        pts.append((floor, j["per_cap"][str(last)]["best_max_pct"], last < 2560))
if pts:
    fig, ax = plt.subplots(figsize=(6, 4.2))
    for fl, e, conv in pts:
        ax.loglog(fl, e, "o" if not conv else "*", color="#d55e00" if not conv else "#009e73", ms=7 if not conv else 12)
    xs = np.logspace(-4, -0.9, 20)
    ax.loglog(xs, 0.57 * xs, color="#999", ls=":", label="0.57 x floor (the issue: 0.025 cells -> 0.07 %)")
    ax.axhline(1e-4, color="k", lw=0.8, ls="--")
    ax.text(1.2e-5, 1.3e-4, "tolerance 1e-6", fontsize=7)
    ax.set_xlabel("step floor (fraction of dt)")
    ax.set_ylabel("max error of the returned cartogram (%)")
    ax.set_title("States, 2560 iterations: error against the step floor\n(star: converged to 1e-6 before the cap)")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(f"{OUT}/fig3_floor.png")
    plt.close(fig)
print("done")
