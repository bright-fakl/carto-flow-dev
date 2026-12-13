"""For each variant of run_sphere_outline.py: the outline at the start above the result, both in Equal Earth.

    uv run python fig_sphere_outline.py world|us grid
"""
import pickle, sys, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from run_conformal import equal_earth

warnings.simplefilter("ignore")
which, grid = sys.argv[1], sys.argv[2]
results = pickle.load(open(f"spheroutline_{which}_{grid}.pkl", "rb"))
cmap = plt.get_cmap("tab20")


def draw(ax, geoms, fill=True):
    for i, g in enumerate(geoms):
        for part in shapely.get_parts(shapely.transform(g, equal_earth)):
            if part.geom_type == "Polygon":
                ax.fill(*part.exterior.xy, facecolor=cmap(i % 20) if fill else "none", edgecolor="black", linewidth=0.25)


names = [n for n in ("plain", "scaling field", "caps", "caps+ring", "blend-narrow", "blend-wide", "blend-wide-log",
                     "blend-wide-all", "equivalent") if n in results]
ACROSS = 3
down = -(-len(names) // ACROSS)
fig, axes = plt.subplots(2 * down, ACROSS, figsize=(8 * ACROSS, (9 if which == "world" else 10) * down), constrained_layout=True, squeeze=False)
for ax in axes.ravel():
    ax.axis("off")
for col, name in enumerate(names):
    before, after, info = results[name]
    top, bottom = axes[2 * (col // ACROSS), col % ACROSS], axes[2 * (col // ACROSS) + 1, col % ACROSS]
    if info["first"] is not None:
        mask, shown, count = info["first"]
        ny, nx = mask.shape
        lon, lat = np.meshgrid(np.linspace(-180, 180, nx + 1), np.linspace(-90, 90, ny + 1))
        xy = equal_earth(np.column_stack([lon.ravel(), lat.ravel()]))
        image = np.ones((ny, nx, 3))
        image[shown == -2] = (1.0, 0.70, 0.70)
        on = shown >= 0
        image[on] = np.asarray(cmap(shown[on] % 20))[:, :3] * 0.45 + 0.55
        top.pcolormesh(xy[:, 0].reshape(lon.shape), xy[:, 1].reshape(lat.shape), image, shading="flat", rasterized=True)
        draw(top, before)
        top.set_title(f"{name}: outlines at start", fontsize=11)
    else:
        draw(top, before)
        top.set_title("input", fontsize=11)
    draw(bottom, after)
    shapes = list(info["shapes"].items())
    bottom.set_title(f"{name}: {info['status']}, max {info['max']:.0f}%, {info['seconds']:.1f} s, overlap {info['overlap']:.1f}%\n"
                     + ", ".join(f"{k} {v}" for k, v in shapes[:3]) + "\n" + ", ".join(f"{k} {v}" for k, v in shapes[3:]), fontsize=10)
    for ax in (top, bottom):
        ax.set_aspect("equal")
        ax.axis("off")
        if which == "us":  # the US with Alaska and Hawaii
            (x0, x1), (y0, y1) = [(v.min(), v.max()) for v in equal_earth(np.array([[-180, 15], [-60, 15], [-180, 75], [-60, 75]])).T]
            ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
fig.savefig(f"spheroutline_{which}_{grid}.png", dpi=80)
