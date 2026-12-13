"""Side-by-side figures of tests 40 on, from the pickled runs."""

import pickle

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.flow_cartogram.sphere import from_plane  # noqa: F401  (sphere outputs are stored in the plane)


def draw(ax, geoms, title, width=0.2):
    cmap = plt.get_cmap("tab20")
    for k, g in enumerate(geoms):
        for p in shapely.get_parts(shapely.make_valid(g)):
            if p.geom_type == "Polygon":
                ax.fill(*np.array(p.exterior.coords).T, color=cmap(k % 20), lw=width, ec="k")
    ax.set_title(title, fontsize=9)
    ax.set_aspect("equal")
    ax.axis("off")


def load(name):
    return pickle.load(open(name, "rb"))


def note(row):
    return f"{row['status']}, max error {row['max_err']:g}%, invalid {row['invalid']}"


def grids(case, fname, size):
    """Rows: grid. Columns: library, flow with the full share, flow with the delivered share."""
    fig, axs = plt.subplots(3, 3, figsize=size)
    for row, grid in enumerate((256, 512, 1024)):
        columns = [("library", f"off_{grid}"), ("flow, full share removed", f"flow_{grid}"), ("flow, delivered share removed", f"flow_{grid}_deliv")]
        for col, (label, key) in enumerate(columns):
            try:
                geoms, out, names, r = load(f"comp_{case}_{key}.pkl")
            except FileNotFoundError:
                axs[row, col].axis("off")
                continue
            draw(axs[row, col], out, f"grid {grid}, {label}\n{note(r)}")
    fig.tight_layout()
    fig.savefig(fname, dpi=130)


grids("world", "p1_world.png", (18, 11))
grids("us", "p1_us.png", (15, 11))

fig, axs = plt.subplots(1, 3, figsize=(18, 6))
geoms = load("comp_counties_off_1024_long.pkl")[0]
draw(axs[0], geoms, "counties, input", 0.05)
for ax, label, key in ((axs[1], "library, grid 1024", "off_1024_long"), (axs[2], "flow (delivered share), grid 1024", "flow_1024_long")):
    _, out, _, r = load(f"comp_counties_{key}.pkl")
    draw(ax, out, f"{label}\n{note(r)}", 0.05)
fig.tight_layout()
fig.savefig("p1_counties.png", dpi=150)

fig, axs = plt.subplots(2, 2, figsize=(14, 8))
for row, grid in enumerate((256, 512)):
    for col, (label, name) in enumerate((("library", f"sphere_off_grid{grid}.pkl"), ("flow", f"sphere_log_poly_keep_follow2000_grid{grid}.pkl"))):
        before, after = load(name)
        draw(axs[row, col], after, f"sphere, grid {grid}, {label}")
fig.tight_layout()
fig.savefig("p1_sphere.png", dpi=130)

fig, axs = plt.subplots(2, 3, figsize=(18, 7.5))
geoms, keep, names = load("prescale_world_512.pkl")
draw(axs[0, 0], geoms, "input")
axs[1, 0].axis("off")
for col, label in enumerate(("whole regions", "polygons"), start=1):
    pre, out, r = keep[label]
    draw(axs[0, col], pre, f"pre-scaled, components from {label}\noverlap {r['overlap_after_prescale_pct']}%")
    draw(axs[1, col], out, f"after the morph (grid 512)\n{note(r)}")
fig.tight_layout()
fig.savefig("p1_prescale.png", dpi=130)
