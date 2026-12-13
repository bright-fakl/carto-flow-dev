"""Circle outlines with limits on their extent and size.

Extent: each region's polygons are clustered (linked when the gap is below 0.04 x sqrt(total land area)) and each
cluster gets its own circle. Size: filled water stays within reach x sqrt(cluster area) of the cluster's coast.
Land is never changed; where outlines share water the smaller circle wins. Writes circles_limits_{us,world}.png.
"""
import sys, time, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial import cKDTree
from carto_flow.flow_cartogram import algorithm
import bench as b
from run_comb_lib import shapes
from run_circles import morph, paint
from run_outline import original


def clusters(geoms, by_gap):
    """(region, polygon indices) for each circle: the whole region, or its polygons linked by gaps below by_gap."""
    parts, region = shapely.get_parts(np.asarray(geoms, dtype=object), return_index=True)
    out = []
    for r in range(len(geoms)):
        mine = np.flatnonzero(region == r)
        if by_gap is None:
            out.append((r, mine))
            continue
        label = np.arange(len(mine))

        def find(i):
            while label[i] != i:
                i = label[i]
            return i

        tree = shapely.STRtree(parts[mine])
        for i, j in zip(*tree.query(parts[mine], predicate="dwithin", distance=by_gap)):
            label[find(i)] = find(j)
        roots = np.array([find(i) for i in range(len(mine))])
        out += [(r, mine[roots == k]) for k in np.unique(roots)]
    return out


def outline_field(groups, reach=None, record=None):
    def field(geoms, values, grid, target, **kwargs):
        rho, mask = original(geoms, values, grid, target, **kwargs)
        land = mask >= 0
        current = np.asarray(geoms, dtype=object)
        density = np.asarray(values, float) / shapely.area(current)
        parts = shapely.get_parts(current)
        area = shapely.area(parts)
        circles = [shapely.minimum_bounding_circle(shapely.geometrycollections(parts[m])) for _, m in groups]
        x, y = grid.X[0], grid.Y[:, 0]
        fill = np.full(land.shape, -1)
        for k in np.argsort([-c.area for c in circles]):
            region, members = groups[k]
            x0, y0, x1, y1 = circles[k].bounds
            c0, c1 = np.searchsorted(x, [x0, x1]); r0, r1 = np.searchsorted(y, [y0, y1])
            water = shapely.contains_xy(circles[k], grid.X[r0:r1, c0:c1], grid.Y[r0:r1, c0:c1]) & ~land[r0:r1, c0:c1]
            if reach is not None and water.any():
                limit = reach * np.sqrt(area[members].sum())
                coast = shapely.segmentize(shapely.boundary(parts[members]), max(limit / 3, grid.dx))
                tree = cKDTree(shapely.get_coordinates(coast))
                at = np.column_stack([grid.X[r0:r1, c0:c1][water], grid.Y[r0:r1, c0:c1][water]])
                near = np.zeros(water.shape, bool)
                near[water] = np.isfinite(tree.query(at, distance_upper_bound=limit)[0])
                water = near
            fill[r0:r1, c0:c1][water] = region
        filled = fill >= 0
        rho[filled] = density[fill[filled]]
        if record is not None and not record:
            record.append((mask.copy(), fill.copy(), grid))
        return rho, mask

    return field


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    for case, grid in (("us", 512), ("world", 1024)):
        C = next(iter(b.load(case)))
        geoms = list(C["geoms"])
        gap = 0.04 * np.sqrt(shapely.area(np.asarray(geoms, dtype=object)).sum())
        near, whole = clusters(geoms, gap), clusters(geoms, None)
        variants = [("library", None, None), ("circle per region", whole, None), ("circle per cluster", near, None),
                    ("cluster, reach 1.0", near, 1.0), ("cluster, reach 0.5", near, 0.5), ("cluster, reach 0.25", near, 0.25)]
        print(f"{case}: link gap {gap / 1e3:.0f} km, {len(whole)} regions, {len(near)} clusters", flush=True)
        results = []
        for name, groups, reach in variants:
            record = []
            field = original if groups is None else outline_field(groups, reach, record)
            out, info = morph(geoms, C["values"], field, grid)
            sh = shapes(C, out)
            keys = ("Alaska", "Florida", "contiguous U") if case == "us" else ("Canada", "Greenland", "Russia", "Japan", "Australia", "Alaska (part")
            text = ", ".join(f"{k.split()[0]} {sh.get(k)}" for k in keys)
            print(f"{case} {name:20s} {info['status']:10s} mean {info['mean']:.3g} max {info['max']:.3g} invalid {info['invalid']} "
                  f"{info['seconds']:.0f} s {text}", flush=True)
            results.append((name, out, info, text, record))
        colors = [plt.cm.tab20(i % 20) for i in range(len(geoms))]
        fig, axes = plt.subplots(2, 6, figsize=(33, 11), constrained_layout=True)
        x0, y0, x1, y1 = shapely.total_bounds(np.array(geoms, dtype=object))
        pad = 0.1 * max(x1 - x0, y1 - y0)
        for col, (name, out, info, text, record) in enumerate(results):
            ax = axes[0, col]
            if record:
                mask, fill, g = record[0]
                cells = np.where(mask >= 0, mask, fill)
                extent = (g.X[0, 0] - g.dx / 2, g.X[0, -1] + g.dx / 2, g.Y[0, 0] - g.dy / 2, g.Y[-1, 0] + g.dy / 2)
                ax.imshow(np.ma.masked_where(cells < 0, cells % 20), origin="lower", extent=extent, cmap="tab20", vmin=0, vmax=19,
                          interpolation="nearest", alpha=np.where(mask >= 0, 1.0, 0.45))
                ax.set_title(f"{name}: outline at start")
            else:
                paint(ax, geoms, colors); ax.set_title("input")
            ax.set_xlim(x0 - pad, x1 + pad); ax.set_ylim(y0 - pad, y1 + pad); ax.set_aspect("equal"); ax.axis("off")
            paint(axes[1, col], out, colors)
            axes[1, col].set_title(f"{name}\n{info['status']}, mean {info['mean']:.1f}%, max {info['max']:.0f}%\n{text}", fontsize=9)
        fig.savefig(f"circles_limits_{case}.png", dpi=65)
