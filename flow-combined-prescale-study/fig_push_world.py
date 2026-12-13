"""World map, 1024 cells: A and B with and without the push apart, against the morph alone. Right column: East Asia."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import bench as b, make_figures as M
C = next(iter(b.load("world")))
load = lambda f: pickle.load(open(f, "rb"))[0]
COLORS = {"China": "#fdd49e", "Japan": "#de2d26", "Taiwan": "#000000", "South Korea": "#31a354", "Philippines": "#756bb1",
          "Greenland": "#31a354", "Antarctica": "#d95f0e", "Canada": "#e34a9b"}
fc = [COLORS.get(n, "#9ecae1") for n in C["names"]]
panels = [("Input", C["geoms"]), ("Morph alone (not converged)", load("grid_base_morph_1024.pkl")),
          ("A: full morph + full scaling", load("strength_full_1_0.pkl")), ("A with push apart", load("strength_full_1_1.pkl")),
          ("B: morph within groups", load("strength_within_1_0.pkl")), ("B with push apart", load("strength_within_1_1.pkl"))]
fig, axs = plt.subplots(len(panels), 2, figsize=(19, 30), gridspec_kw={"width_ratios": [2, 1]})
japan = C["names"].index("Japan")
for (title, G), (world, asia) in zip(panels, axs, strict=True):
    for ax in (world, asia):
        M.draw(ax, G, fc, lw=0.25); ax.autoscale_view()
    c = G[japan].centroid
    half = 2.6e6
    asia.set_xlim(c.x - half, c.x + half * 0.6); asia.set_ylim(c.y - half, c.y + half * 0.8)
    world.set_title(title); asia.set_title("around Japan")
plt.tight_layout(); plt.savefig("push_world.png", dpi=80)
