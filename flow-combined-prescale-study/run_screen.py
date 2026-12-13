"""Two tests of why a large outline stretches the world map.

Domain: the solver is periodic, so a wide, flat domain is compared with a square one.
Ring: each circle's extra density (filled water only) is taken out again from the water in a ring around it, from radius R
to sqrt(2) R, so that the circle acts on its inside and hardly on the rest of the map.
World and US at 512 cells, without the stall rule. Writes screen_{world,us}.png.
"""
import pickle, sys, time, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import geopandas as gpd
from carto_flow.flow_cartogram import MorphOptions, algorithm, create_flow_cartogram
from carto_flow.flow_cartogram.grid import Grid
import bench as b
from run_comb_lib import shapes
from run_circles import paint
from run_circles_limits import clusters, original


def ring_field(groups, ring=True, reach=None):
    def field(geoms, values, grid, target, **kwargs):
        rho, mask = original(geoms, values, grid, target, **kwargs)
        land = mask >= 0
        current = np.asarray(geoms, dtype=object)
        density = np.asarray(values, float) / shapely.area(current)
        parts = shapely.get_parts(current)
        circles = [shapely.minimum_bounding_circle(shapely.geometrycollections(parts[m])) for _, m in groups]
        x, y = grid.X[0], grid.Y[:, 0]
        fill = np.full(land.shape, -1)
        owner_circle = np.full(land.shape, -1)
        order = np.argsort([-c.area for c in circles])
        for k in order:
            x0, y0, x1, y1 = circles[k].bounds
            c0, c1 = np.searchsorted(x, [x0, x1]); r0, r1 = np.searchsorted(y, [y0, y1])
            water = shapely.contains_xy(circles[k], grid.X[r0:r1, c0:c1], grid.Y[r0:r1, c0:c1]) & ~land[r0:r1, c0:c1]
            fill[r0:r1, c0:c1][water] = groups[k][0]
            owner_circle[r0:r1, c0:c1][water] = k
        filled = fill >= 0
        extra = density[fill[filled]] - target
        rho[filled] = density[fill[filled]]
        if ring:
            total = np.bincount(owner_circle[filled], weights=extra, minlength=len(groups))
            for k in np.flatnonzero(total):
                x0, y0, x1, y1 = circles[k].bounds
                cx, cy, radius = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2
                outer = np.sqrt(2) * radius
                c0, c1 = np.searchsorted(x, [cx - outer, cx + outer]); r0, r1 = np.searchsorted(y, [cy - outer, cy + outer])
                d = np.hypot(grid.X[r0:r1, c0:c1] - cx, grid.Y[r0:r1, c0:c1] - cy)
                where = (d > radius) & (d <= outer) & ~land[r0:r1, c0:c1]
                if where.any():
                    rho[r0:r1, c0:c1][where] -= total[k] / where.sum()
        return rho, mask

    return field


def aspect(geoms, rows):  # height over width of a group of regions
    x0, y0, x1, y1 = shapely.total_bounds(np.asarray(geoms, dtype=object)[rows])
    return (y1 - y0) / (x1 - x0)


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    for case in ("world", "us"):
        C = next(iter(b.load(case)))
        geoms = list(C["geoms"])
        all_geoms = np.asarray(geoms, dtype=object)
        groups = clusters(geoms, 0.04 * np.sqrt(shapely.area(all_geoms).sum()))
        bounds = shapely.total_bounds(all_geoms)
        half = max(bounds[2] - bounds[0], bounds[3] - bounds[1]) / 2
        mx, my = (bounds[0] + bounds[2]) / 2, (bounds[1] + bounds[3]) / 2
        square = Grid.from_bounds((mx - half, my - half, mx + half, my + half), 512, margin=0.5, square=True)
        variants = [("today, wide domain", None, 512), ("today, square domain", None, square),
                    ("circles, wide domain", ring_field(groups, ring=False), 512),
                    ("circles, square domain", ring_field(groups, ring=False), square),
                    ("circles + ring, wide", ring_field(groups), 512), ("circles + ring, square", ring_field(groups), square)]
        frame = gpd.GeoDataFrame({"v": C["values"]}, geometry=geoms)
        names = C.get("names")
        results = []
        for name, field, grid in variants:
            algorithm.compute_density_field_from_geometries = field or original
            start = time.perf_counter()
            cart = create_flow_cartogram(frame, "v", options=MorphOptions(grid=grid, n_iter=3000, stall_patience=None, show_progress=False))
            seconds = time.perf_counter() - start
            algorithm.compute_density_field_from_geometries = original
            out, e = list(cart.get_geometry()), cart.get_errors()
            sh = shapes(C, out)
            keys = ("Alaska", "Florida", "contiguous U") if case == "us" else ("Canada", "Greenland", "Japan", "Australia")
            text = ", ".join(f"{k.split()[0]} {sh.get(k)}" for k in keys)
            stretch = ""
            if case == "world" and names is not None:
                rows = [names.index(n) for n in ("Brazil", "Argentina", "Peru", "Colombia", "Chile", "Venezuela", "Bolivia") if n in names]
                stretch = f"South America height/width {aspect(out, rows):.2f} (input {aspect(geoms, rows):.2f})"
            status = str(cart.status).split(".")[-1].lower()
            print(f"{case} {name:24s} {status:10s} it {cart.niterations:4d} mean {e.mean_error_pct:.3g} max {e.max_error_pct:.3g} "
                  f"invalid {sum(not g.is_valid for g in out)} {seconds:.0f} s {text} {stretch}", flush=True)
            results.append((name, out, f"{status}, mean {e.mean_error_pct:.2f}%, max {e.max_error_pct:.0f}%\n{text}"))
        colors = [plt.cm.tab20(i % 20) for i in range(len(geoms))]
        fig, axes = plt.subplots(3, 2, figsize=(18, 21 if case == "world" else 17), constrained_layout=True)
        for ax, (name, out, text) in zip(axes.flat, results):
            paint(ax, out, colors)
            ax.set_title(f"{name}\n{text}", fontsize=12)
        fig.savefig(f"screen_{case}.png", dpi=65)
