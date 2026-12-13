"""US and world: each region scaled by its own factor about its group's center."""
import sys, pickle, os
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import bench as b, make_figures as M
load = lambda f: pickle.load(open(f, "rb"))[0]
COLORS = {"Canada": "#e34a9b", "Russia": "#756bb1", "United States of America": "#fdd49e", "China": "#fdae6b", "Japan": "#de2d26", "Greenland": "#31a354"}
W, U = next(iter(b.load("world"))), next(iter(b.load("us")))
panels = [("Input", U["geoms"], W["geoms"]), ("Group factor (B with push)", load("gridfield_us_1_0.pkl") if False else pickle.load(open("gridfield_us_1_0.pkl", "rb"))[1], load("strength_within_1_1.pkl"))]
for m, title in ((1, "Region factors about the group center, with the morph"), (0, "Region factors about the group center, scaling only")):
    w_ = f"rates_world_{m}.pkl"
    panels.append((title + ("" if os.path.exists(w_) else " (world run not finished)"), load(f"rates_us_{m}.pkl"), load(w_) if os.path.exists(w_) else []))
fig, axs = plt.subplots(len(panels), 2, figsize=(19, 4.8 * len(panels)), gridspec_kw={"width_ratios": [1, 1.6]})
for (title, u, w), (left, right) in zip(panels, axs, strict=True):
    M.draw(left, u, ["#9ecae1"] * len(u), lw=0.3); (M.draw(right, w, [COLORS.get(n, "#9ecae1") for n in W["names"]], lw=0.25) if len(w) else None)
    for ax in (left, right):
        ax.autoscale_view(); ax.set_title(title, fontsize=11)
plt.tight_layout(); plt.savefig("rates.png", dpi=75)
