"""US states with every region's hull filled, and Alaska's hull enlarged by a buffer.

The buffer is a fixed distance, or a share of the square root of the hull's area, so that it shrinks with Alaska.
Writes outline_buffer.png and outline_buffer_ak.png.
"""
import sys, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib.pyplot as plt
import geopandas as gpd
from matplotlib.colors import ListedColormap
import bench as b, make_figures as M
from run_comb_lib import shapes
from run_hull import hull_field, run

warnings.simplefilter("ignore")
C = next(iter(b.load("us")))
geoms = np.asarray(C["geoms"], dtype=object)
ak = int(np.ravel(next(regions for name, regions, part in C["shapes"] if name == "Alaska"))[0])


def buffered(distance=0.0, share=0.0):
    def enlarge(hulls):
        hulls = hulls.copy()
        hulls[ak] = shapely.buffer(hulls[ak], distance + share * np.sqrt(shapely.area(hulls[ak])))
        return hulls

    return enlarge


def length(g):  # diagonal of the bounding box over the square root of the area: long arms give large numbers
    x0, y0, x1, y1 = g.bounds
    return np.hypot(x1 - x0, y1 - y0) / np.sqrt(g.area)


variants = [("hull", buffered()), ("+150 km", buffered(150e3)), ("+300 km", buffered(300e3)), ("+600 km", buffered(600e3)),
            ("+10% of size", buffered(share=0.1)), ("+25% of size", buffered(share=0.25)), ("+50% of size", buffered(share=0.5)),
            ("+100% of size", buffered(share=1.0))]
print(f"Alaska length before: {length(geoms[ak]):.1f}")
results = []
for name, enlarge in variants:
    record = []
    out, cart, err = run(C, hull_field("land", record, enlarge), 512)
    grid = record[0][4]
    start = shapely.buffer(shapely.convex_hull(geoms[ak]), 0)
    clipped = 1 - enlarge(np.array(shapely.convex_hull(geoms), dtype=object))[ak].intersection(
        shapely.box(grid.X[0, 0], grid.Y[0, 0], grid.X[0, -1], grid.Y[-1, 0])).area / enlarge(np.array(shapely.convex_hull(geoms), dtype=object))[ak].area
    status = str(cart.status).split(".")[-1].lower()
    sh = shapes(C, out)
    print(f"{name:14s} {status:10s} it {cart.last.iteration:4d} mean {err.mean_error_pct:.3g} max {err.max_error_pct:.3g} invalid {sum(not x.is_valid for x in out)} "
          f"overlap {100 * M.overlap(out)[0]:.2g}% Alaska shape {sh.get('Alaska')} length {length(out[ak]):.1f} contiguous {sh.get('contiguous U')} "
          f"outline cut by grid edge {clipped:.0%}", flush=True)
    results.append((name, out, record, status, err.mean_error_pct, sh.get("Alaska"), length(out[ak])))

colors = [plt.cm.tab20(i % 20) for i in range(len(geoms))]
fig, axes = plt.subplots(2, 4, figsize=(22, 9), constrained_layout=True)
zoom, zaxes = plt.subplots(3, 8, figsize=(30, 11), constrained_layout=True)
x0, y0, x1, y1 = geoms[ak].bounds
pad = 0.25 * max(x1 - x0, y1 - y0)
for col, (ax, (name, out, record, status, mean, score, size)) in enumerate(zip(axes.flat, results)):
    gpd.GeoSeries(out).plot(ax=ax, color=colors, edgecolor="black", linewidth=0.3)
    ax.set_title(f"{name}\n{status}, mean error {mean:.1f}%, Alaska {score}"); ax.set_aspect("equal"); ax.axis("off")
    for row, k in ((0, 0), (1, int(0.4 * (len(record) - 1)))):
        current, land, fill, mask, grid, _ = record[k]
        cells = np.full(land.shape, np.nan)
        cells[land] = 1
        cells[fill >= 0] = 3
        cells[land & (mask == ak)] = 0
        cells[fill == ak] = 2
        extent = (grid.X[0, 0] - grid.dx / 2, grid.X[0, -1] + grid.dx / 2, grid.Y[0, 0] - grid.dy / 2, grid.Y[-1, 0] + grid.dy / 2)
        z = zaxes[row, col]
        z.imshow(cells, origin="lower", extent=extent, cmap=ListedColormap(["#4878a8", "#bbbbbb", "#f0a030", "#eeddbb"]), vmin=0, vmax=3, interpolation="nearest")
        gpd.GeoSeries(current).boundary.plot(ax=z, color="black", linewidth=0.3)
        z.set_xlim(x0 - pad, x1 + pad); z.set_ylim(y0 - pad, y1 + pad); z.set_aspect("equal"); z.axis("off")
        z.set_title(f"{name}, " + ("outline at start" if row == 0 else "during the morph"))
    z = zaxes[2, col]
    gpd.GeoSeries([out[ak]]).plot(ax=z, color="#4878a8", edgecolor="black", linewidth=0.6)
    z.set_aspect("equal"); z.axis("off"); z.set_title(f"{name}: Alaska at the end\nlength {size:.1f}")
fig.savefig("outline_buffer.png", dpi=80)
zoom.savefig("outline_buffer_ak.png", dpi=55)
