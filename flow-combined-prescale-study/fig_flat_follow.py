"""The flat world map grouped by country, by polygon, and by polygon with riding along; southern Africa below."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shapely
import bench as b, make_figures as M

COLORS = {"Canada": "#e34a9b", "Russia": "#756bb1", "United States of America": "#fdd49e", "China": "#fdae6b", "Japan": "#de2d26",
          "Taiwan": "#000000", "Greenland": "#31a354", "Antarctica": "#d95f0e", "Madagascar": "#1b9e77", "South Africa": "#e6ab02"}
W = next(iter(b.load("world")))
names = W["names"]
load = lambda f: pickle.load(open(f, "rb"))[0]
runs = [("Input", W["geoms"]), ("Library as it is", load("gstep_world_off.pkl")), ("Grouped by country", load("flat_0_0.pkl")),
        ("Grouped by polygon", load("flat_1_0.pkl")), ("Grouped by polygon, riding along", load("flat_1_2000.pkl"))]
africa = [n for n in ("South Africa", "Mozambique", "Madagascar")]
fig = plt.figure(figsize=(21, 18.5))
grid = fig.add_gridspec(4, 30, height_ratios=[1, 1, 1, 0.95])
slots = [grid[0, 0:15], grid[0, 15:], grid[1, 0:15], grid[1, 15:], grid[2, 0:15]]
for i, ((title, g), slot) in enumerate(zip(runs, slots, strict=True)):
    col = [COLORS.get(n, "#9ecae1") for n in names]
    ax = fig.add_subplot(slot); M.draw(ax, g, col, lw=0.25); ax.autoscale_view(); ax.set_title(title, fontsize=12)
    c = max(shapely.get_parts(shapely.make_valid(g[names.index("South Africa")])), key=lambda p: p.area).centroid
    ax = fig.add_subplot(grid[3, 6 * i:6 * i + 6]); M.draw(ax, g, col, lw=0.4)
    ax.set_xlim(c.x - 3.5e6, c.x + 5.5e6); ax.set_ylim(c.y - 3e6, c.y + 6e6); ax.set_title(title, fontsize=12); ax.set_xticks([]); ax.set_yticks([])
plt.tight_layout(); plt.savefig("flat_follow.png", dpi=75)
for n in ("Mozambique", "Madagascar"):
    p, q = (max(shapely.get_parts(shapely.make_valid(g[names.index(n)])), key=lambda x: x.area).centroid for g in (W["geoms"], runs[1][1]))
    print("library", n, round((q.x - p.x) / 1e3), round((q.y - p.y) / 1e3))
