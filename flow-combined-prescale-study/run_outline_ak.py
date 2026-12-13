"""US states: the outline used for Alaska, and three ways to set the density inside it."""
import pickle, sys, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib.pyplot as plt
import geopandas as gpd
from matplotlib.colors import ListedColormap
from carto_flow.flow_cartogram import MorphOptions, algorithm, create_flow_cartogram
import bench as b
from run_comb_lib import shapes
from run_outline import closed_field, original

warnings.simplefilter("ignore")
C = next(iter(b.load("us")))
frame = gpd.GeoDataFrame({"v": C["values"]}, geometry=list(C["geoms"]))
ak = next(regions for name, regions, part in C["shapes"] if name == "Alaska")
ak = int(np.ravel(ak)[0])
geoms = np.asarray(C["geoms"], dtype=object)
ratio = C["values"][ak] / C["values"].sum() * shapely.area(geoms).sum() / shapely.area(geoms[ak])
print(f"Alaska target area / area: {ratio:.4f} (shrinks {1 / ratio:.0f} times)")

runs = {}
for r in (50e3, 150e3, 400e3):
    for scale in ("land", "footprint", "excess"):
        record = []
        algorithm.compute_density_field_from_geometries = closed_field(r, scale, record)
        cart = create_flow_cartogram(frame, "v", options=MorphOptions(grid=512, n_iter=2000, show_progress=False))
        out, err = list(cart.get_geometry()), cart.get_errors()
        runs[r, scale] = (record, out)
        area = shapely.area(out[ak]) / (C["values"][ak] / C["values"].sum() * shapely.area(np.asarray(out, dtype=object)).sum())
        print(f"r={r / 1e3:3.0f} km {scale:9s} {str(cart.status).split('.')[-1]:10s} it {cart.last.iteration:4d} mean {err.mean_error_pct:.3g} "
              f"max {err.max_error_pct:.3g} Alaska shape {shapes(C, out).get('Alaska')} area/target {area:.2f} "
              f"footprint/land at start {1 / record[0][5][ak]:.2f}", flush=True)
algorithm.compute_density_field_from_geometries = original

# the outline around Alaska: at the start, and as the morph goes on (r = 150 km)
radii = (50e3, 150e3, 400e3)
x0, y0, x1, y1 = geoms[ak].bounds
pad = 0.06 * max(x1 - x0, y1 - y0)
fig, axes = plt.subplots(2, 3, figsize=(18, 11), constrained_layout=True)


def draw(ax, state, title):
    current, land, fill, owner, grid, _ = state
    cells = np.full(land.shape, np.nan)
    cells[land] = 1
    cells[land & (owner == ak)] = 0
    cells[fill] = 3
    cells[fill & (owner == ak)] = 2
    extent = (grid.X[0, 0] - grid.dx / 2, grid.X[0, -1] + grid.dx / 2, grid.Y[0, 0] - grid.dy / 2, grid.Y[-1, 0] + grid.dy / 2)
    ax.imshow(cells, origin="lower", extent=extent, cmap=ListedColormap(["#4878a8", "#bbbbbb", "#f0a030", "#eeddbb"]),
              vmin=0, vmax=3, interpolation="nearest")
    gpd.GeoSeries(current).boundary.plot(ax=ax, color="black", linewidth=0.4)
    ax.set_xlim(x0 - pad, x1 + pad); ax.set_ylim(y0 - pad, y1 + pad); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title)


for col, r in enumerate(radii):
    record = runs[r, "land"][0]
    draw(axes[0, col], record[0], f"start, r = {r / 1e3:.0f} km (grid cell {record[0][4].dx / 1e3:.0f} km)")
record = runs[150e3, "land"][0]
for col, frac in enumerate((0.1, 0.3, 1.0)):
    k = int(frac * (len(record) - 1))
    draw(axes[1, col], record[k], f"r = 150 km, density recompute {k} of {len(record) - 1}")
fig.savefig("outline_ak.png", dpi=90)

fig, axes = plt.subplots(3, 3, figsize=(18, 12), constrained_layout=True)
names = {"land": "value / land area (test 49)", "footprint": "value / filled area", "excess": "excess kept, spread"}
for row, r in enumerate(radii):
    for col, scale in enumerate(names):
        out = runs[r, scale][1]
        gpd.GeoSeries(out).plot(ax=axes[row, col], color=[plt.cm.tab20(i % 20) for i in range(len(out))], edgecolor="black", linewidth=0.3)
        axes[row, col].set_title(f"r = {r / 1e3:.0f} km, {names[scale]}"); axes[row, col].set_aspect("equal"); axes[row, col].axis("off")
fig.savefig("outline_scale.png", dpi=80)
