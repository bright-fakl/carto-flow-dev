"""The library's morph with circles as the outline of the density field.

Each region (or each landmass) gets the smallest circle around its current geometry. Water inside a circle gets the
density of that region (or of the nearest region of that landmass); land is never changed, and where circles share water
the smaller one wins. The input's vertices are moved. Arguments: set (maps, synthetic).
"""
import sys, time, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import geopandas as gpd
from scipy.spatial import cKDTree
from carto_flow.flow_cartogram import MorphOptions, algorithm, create_flow_cartogram
from carto_flow.geo_utils.prescale import compute_connected_components
import bench as b, make_figures as M
from run_comb_lib import shapes
from run_outline import original


def circle_field(members, record=None):
    """members: list of region index arrays; each gets one circle."""

    def field(geoms, values, grid, target, **kwargs):
        rho, mask = original(geoms, values, grid, target, **kwargs)
        land = mask >= 0
        current = np.asarray(geoms, dtype=object)
        density = np.asarray(values, float) / shapely.area(current)
        circles = [shapely.minimum_bounding_circle(shapely.geometrycollections(current[m])) for m in members]
        x, y = grid.X[0], grid.Y[:, 0]
        fill = np.full(land.shape, -1)
        for k in np.argsort([-c.area for c in circles]):
            x0, y0, x1, y1 = circles[k].bounds
            c0, c1 = np.searchsorted(x, [x0, x1]); r0, r1 = np.searchsorted(y, [y0, y1])
            water = shapely.contains_xy(circles[k], grid.X[r0:r1, c0:c1], grid.Y[r0:r1, c0:c1]) & ~land[r0:r1, c0:c1]
            if not water.any():
                continue
            owners = members[k]
            if len(owners) == 1:
                fill[r0:r1, c0:c1][water] = owners[0]
            else:
                own = np.isin(mask, owners)
                if not own.any():
                    continue
                tree = cKDTree(np.column_stack([grid.X[own], grid.Y[own]]))
                _, at = tree.query(np.column_stack([grid.X[r0:r1, c0:c1][water], grid.Y[r0:r1, c0:c1][water]]))
                fill[r0:r1, c0:c1][water] = mask[own][at]
        filled = fill >= 0
        rho[filled] = density[fill[filled]]
        if record is not None and not record:
            record.append((current, mask.copy(), fill.copy(), grid))
        return rho, mask

    return field


def landmasses(geoms):
    """Regions grouped by the landmass of their largest polygon."""
    parts, region = shapely.get_parts(np.asarray(geoms, dtype=object), return_index=True)
    labels, _ = compute_connected_components(list(parts))
    main = {}
    for p, r in enumerate(region):
        if r not in main or parts[p].area > parts[main[r]].area:
            main[r] = p
    groups = {}
    for r, p in main.items():
        groups.setdefault(labels[p], []).append(r)
    return [np.array(sorted(m)) for m in groups.values()]


def variants(geoms, record):
    return [("library", original),
            ("circle per region", circle_field([np.array([i]) for i in range(len(geoms))], record)),
            ("circle per landmass", circle_field(landmasses(geoms)))]


def morph(geoms, values, field, grid):
    algorithm.compute_density_field_from_geometries = field
    frame = gpd.GeoDataFrame({"v": values}, geometry=list(geoms))
    start = time.perf_counter()
    cart = create_flow_cartogram(frame, "v", options=MorphOptions(grid=grid, n_iter=2000, show_progress=False))
    seconds = time.perf_counter() - start
    algorithm.compute_density_field_from_geometries = original
    out, err = list(cart.get_geometry()), cart.get_errors()
    over = shapely.make_valid(np.array(out, dtype=object))
    union = shapely.union_all(over).area
    info = dict(status=str(cart.status).split(".")[-1].lower(), mean=err.mean_error_pct, max=err.max_error_pct,
                invalid=sum(not g.is_valid for g in out), overlap=100 * (shapely.area(over).sum() - union) / union, seconds=seconds)
    return out, info


def paint(ax, geoms, colors):
    gpd.GeoSeries(geoms).plot(ax=ax, color=colors, edgecolor="black", linewidth=0.3)
    ax.set_aspect("equal"); ax.axis("off")


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    which = sys.argv[1]
    if which == "maps":
        rows = [(case, next(iter(b.load(case))), grid) for case, grid in (("us", 512), ("world", 1024))]
    else:
        from run_synth import synthetic
        rows = [(name, dict(geoms=g, values=v, shapes=[]), 512) for name, g, v in synthetic()]
    fig, axes = plt.subplots(len(rows), 4, figsize=(22, 5 * len(rows)), constrained_layout=True)
    for row, (name, C, grid) in enumerate(rows):
        geoms = list(C["geoms"])
        colors = [plt.cm.tab20(i % 20) for i in range(len(geoms))]
        record = []
        chosen = variants(geoms, record)
        results = [(label, *morph(geoms, C["values"], field, grid)) for label, field in chosen]
        current, mask, fill, g = record[0]
        cells = np.ma.masked_less(np.where(mask >= 0, mask, fill), 0)
        extent = (g.X[0, 0] - g.dx / 2, g.X[0, -1] + g.dx / 2, g.Y[0, 0] - g.dy / 2, g.Y[-1, 0] + g.dy / 2)
        ax = axes[row, 0]
        ax.imshow(np.ma.masked_where(cells.mask, cells % 20), origin="lower", extent=extent, cmap="tab20", vmin=0, vmax=19,
                  interpolation="nearest", alpha=np.where(mask >= 0, 1.0, 0.45))
        x0, y0, x1, y1 = shapely.total_bounds(np.array(geoms, dtype=object))
        pad = 0.1 * max(x1 - x0, y1 - y0)
        ax.set_xlim(x0 - pad, x1 + pad); ax.set_ylim(y0 - pad, y1 + pad); ax.axis("off")
        ax.set_title(f"{name}: density outline, circle per region (pale: filled water)")
        for col, (label, out, info) in enumerate(results, start=1):
            paint(axes[row, col], out, colors)
            sh = shapes(C, out) if C["shapes"] else {}
            keys = {"us": ("Alaska", "Florida", "contiguous U"), "world": ("Canada", "Greenland", "Russia", "Japan", "Australia")}.get(name, ())
            text = ", ".join(f"{k} {sh.get(k)}" for k in keys)
            axes[row, col].set_title(f"{label}\n{info['status']}, mean {info['mean']:.1f}%, max {info['max']:.0f}%" + (f"\n{text}" if text else ""), fontsize=10)
            print(f"{name:20s} {label:20s} {info['status']:10s} mean {info['mean']:.3g} max {info['max']:.3g} invalid {info['invalid']} "
                  f"overlap {info['overlap']:.2g}% {info['seconds']:.0f} s {text}", flush=True)
    fig.savefig(f"circles_{which}.png", dpi=75)
