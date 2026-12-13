"""World map: blended scaling with the push apart against least-squares translations. Right column: around Japan."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import bench as b, make_figures as M
C = next(iter(b.load("world")))
load = lambda f: pickle.load(open(f, "rb"))[0]
COLORS = {"China": "#fdd49e", "Japan": "#de2d26", "Taiwan": "#000000", "South Korea": "#31a354", "Philippines": "#756bb1",
          "Greenland": "#31a354", "Antarctica": "#d95f0e", "Canada": "#e34a9b", "New Zealand": "#8c510a"}
fc = [COLORS.get(n, "#9ecae1") for n in C["names"]]
panels = [("Input", C["geoms"]), ("B with push apart (blended scaling)", load("strength_within_1_1.pkl")),
          ("Least squares, within groups, no gap floor", load("ls_world_within_0_0.pkl")),
          ("Least squares, within groups, input gap as floor", load("ls_world_within_0_0.2.pkl")),
          ("Least squares, full, input gap as floor", load("ls_world_full_0_0.2.pkl"))]

# how far the small groups move away from where they were, relative to the large group
big = max(C["comps"], key=len)
def positions(G):
    cen = shapely.get_coordinates(shapely.centroid(np.array(G, dtype=object)))
    area = shapely.area(C["geoms"])  # the same weights for every map, so that only the movement differs
    return np.array([(area[list(i), None] * cen[list(i)]).sum(0) / area[list(i)].sum() for i in C["comps"]])
k = next(k for k, i in enumerate(C["comps"]) if len(i) == len(big))
home = positions(C["geoms"]) - positions(C["geoms"])[k]
for title, G in panels[1:]:
    d = np.hypot(*(positions(G) - positions(G)[k] - home).T) / 1000
    d = np.delete(d, k)
    print(f"{title:52s} median move {np.median(d):5.0f} km, largest {d.max():5.0f} km")

fig, axs = plt.subplots(len(panels), 2, figsize=(19, 25), gridspec_kw={"width_ratios": [2, 1]})
japan = C["names"].index("Japan")
for (title, G), (world, asia) in zip(panels, axs, strict=True):
    for ax in (world, asia):
        M.draw(ax, G, fc, lw=0.25); ax.autoscale_view()
    c = G[japan].centroid
    half = 2.6e6
    asia.set_xlim(c.x - half, c.x + half * 0.6); asia.set_ylim(c.y - half, c.y + half * 0.8)
    world.set_title(title); asia.set_title("around Japan")
plt.tight_layout(); plt.savefig("ls_world.png", dpi=80)
