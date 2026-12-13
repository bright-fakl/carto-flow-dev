"""The library's morph with each region's convex hull filled in the density field.

A water cell inside a region's hull gets that region's density; other regions' land is left alone, and where hulls
share water the smaller hull wins. The hulls follow the current geometry. Arguments: none. Writes outline_hull*.png.
"""
import pickle, sys, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib.pyplot as plt
import geopandas as gpd
from matplotlib.colors import ListedColormap
from carto_flow.flow_cartogram import MorphOptions, algorithm, create_flow_cartogram
import bench as b, make_figures as M
from run_comb_lib import shapes
from run_outline import original


def hull_field(scale="land", record=None, enlarge=None):
    def field(geoms, values, grid, target, **kwargs):
        rho, mask = original(geoms, values, grid, target, **kwargs)
        land = mask >= 0
        current = np.asarray(geoms, dtype=object)
        hulls = shapely.convex_hull(current)
        if enlarge is not None:
            hulls = enlarge(hulls)
        fill = np.full(land.shape, -1)
        x, y = grid.X[0], grid.Y[:, 0]
        for k in np.argsort(-shapely.area(hulls)):  # larger first, so smaller hulls overwrite them
            x0, y0, x1, y1 = hulls[k].bounds
            c0, c1 = np.searchsorted(x, [x0, x1]); r0, r1 = np.searchsorted(y, [y0, y1])
            inside = shapely.contains_xy(hulls[k], grid.X[r0:r1, c0:c1], grid.Y[r0:r1, c0:c1])
            fill[r0:r1, c0:c1][inside & ~land[r0:r1, c0:c1]] = k
        n = len(current)
        filled = fill >= 0
        ratio = np.bincount(mask[land], minlength=n) / np.maximum(np.bincount(mask[land], minlength=n) + np.bincount(fill[filled], minlength=n), 1)
        density = np.asarray(values, float) / shapely.area(current)
        if scale == "footprint":
            density = density * ratio
        elif scale == "excess":
            density = target + (density - target) * ratio
        # the region's land cells on its coast lose the mix with the sea, as the filled water does
        coast = land & (ratio[np.maximum(mask, 0)] < 1)
        rho[coast] = density[mask[coast]]
        rho[filled] = density[fill[filled]]
        if record is not None:
            record.append((list(current), land.copy(), fill.copy(), mask.copy(), grid, ratio))
        return rho, mask

    return field


def run(C, field, grid):
    frame = gpd.GeoDataFrame({"v": C["values"]}, geometry=list(C["geoms"]))
    algorithm.compute_density_field_from_geometries = field
    cart = create_flow_cartogram(frame, "v", options=MorphOptions(grid=grid, n_iter=2000, show_progress=False))
    out = list(cart.get_geometry())
    algorithm.compute_density_field_from_geometries = original
    return out, cart, cart.get_errors()


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    names = {"none": "library", "land": "hull, value / land area", "footprint": "hull, value / hull area", "excess": "hull, excess spread"}
    results, records = {}, {}
    for case, grid in (("us", 512), ("world", 1024)):
        C = next(iter(b.load(case)))
        for scale in names:
            record = []
            out, cart, err = run(C, original if scale == "none" else hull_field(scale, record), grid)
            status = str(cart.status).split(".")[-1].lower()
            sh = shapes(C, out)
            keys = ("Alaska", "Florida", "Texas", "contiguous U") if case == "us" else ("Canada", "Greenland", "Alaska (part", "Russia", "Japan", "Australia")
            print(f"{case} {scale:9s} {status:10s} it {cart.last.iteration:4d} mean {err.mean_error_pct:.3g} max {err.max_error_pct:.3g} "
                  f"invalid {sum(not x.is_valid for x in out)} overlap {100 * M.overlap(out)[0]:.2g}% { {k: sh.get(k) for k in keys} }", flush=True)
            results[case, scale] = (out, status, err.mean_error_pct, sh, C)
            records[case, scale] = record

    fig, axes = plt.subplots(2, 4, figsize=(22, 9), constrained_layout=True)
    for row, case in enumerate(("us", "world")):
        for col, scale in enumerate(names):
            out, status, mean, sh, C = results[case, scale]
            ax = axes[row, col]
            gpd.GeoSeries(out).plot(ax=ax, color=[plt.cm.tab20(i % 20) for i in range(len(out))], edgecolor="black", linewidth=0.3)
            key = "Alaska" if case == "us" else "Canada"
            ax.set_title(f"{names[scale]}\n{status}, mean error {mean:.1f}%, {key} {sh.get(key)}"); ax.set_aspect("equal"); ax.axis("off")
    fig.savefig("outline_hull.png", dpi=80)

    C = results["us", "land"][4]
    ak = int(np.ravel(next(regions for name, regions, part in C["shapes"] if name == "Alaska"))[0])
    x0, y0, x1, y1 = np.asarray(C["geoms"], dtype=object)[ak].bounds
    pad = 0.08 * max(x1 - x0, y1 - y0)
    fig, axes = plt.subplots(2, 4, figsize=(22, 11), constrained_layout=True)
    for row, scale in enumerate(("land", "excess")):
        record = records["us", scale]
        for col, frac in enumerate((0, 0.15, 0.4, 1.0)):
            k = int(frac * (len(record) - 1))
            current, land, fill, mask, grid, ratio = record[k]
            cells = np.full(land.shape, np.nan)
            cells[land] = 1
            cells[fill >= 0] = 3
            cells[land & (mask == ak)] = 0
            cells[fill == ak] = 2
            extent = (grid.X[0, 0] - grid.dx / 2, grid.X[0, -1] + grid.dx / 2, grid.Y[0, 0] - grid.dy / 2, grid.Y[-1, 0] + grid.dy / 2)
            ax = axes[row, col]
            ax.imshow(cells, origin="lower", extent=extent, cmap=ListedColormap(["#4878a8", "#bbbbbb", "#f0a030", "#eeddbb"]), vmin=0, vmax=3, interpolation="nearest")
            gpd.GeoSeries(current).boundary.plot(ax=ax, color="black", linewidth=0.4)
            ax.set_xlim(x0 - pad, x1 + pad); ax.set_ylim(y0 - pad, y1 + pad); ax.set_aspect("equal"); ax.axis("off")
            ax.set_title(f"{names[scale]}\ndensity recompute {k} of {len(record) - 1}")
    fig.savefig("outline_hull_ak.png", dpi=80)
