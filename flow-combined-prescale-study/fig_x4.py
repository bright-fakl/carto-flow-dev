"""US and world: B with push at blend width x1 and x4."""
import sys, pickle, os
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import bench as b, make_figures as M
COLORS = {"Canada": "#e34a9b", "Russia": "#756bb1", "United States of America": "#fdd49e", "China": "#fdae6b", "Japan": "#de2d26",
          "Taiwan": "#000000", "Greenland": "#31a354", "Antarctica": "#d95f0e"}
W, U = next(iter(b.load("world"))), next(iter(b.load("us")))
pk = lambda f: pickle.load(open(f, "rb"))
panels = [("Input", U["geoms"], W["geoms"]), ("Blend width x1", pk("gridfield_us_1_0.pkl")[1], pk("strength_within_1_1.pkl")[0])]
w4 = pk("gridfield_world_4_0.pkl")[1] if os.path.exists("gridfield_world_4_0.pkl") else []
panels.append(("Blend width x4", pk("gridfield_us_4_0.pkl")[1], w4))
fig, axs = plt.subplots(3, 2, figsize=(19, 15), gridspec_kw={"width_ratios": [1, 1.6]})
for (title, u, w), (left, right) in zip(panels, axs, strict=True):
    M.draw(left, u, ["#9ecae1"] * len(u), lw=0.3)
    if len(w):
        M.draw(right, w, [COLORS.get(n, "#9ecae1") for n in W["names"]], lw=0.25)
    for ax in (left, right):
        ax.autoscale_view(); ax.set_title(title, fontsize=11)
plt.tight_layout(); plt.savefig("x4.png", dpi=80)
