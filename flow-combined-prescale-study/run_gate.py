"""Circles with a compensating ring, used only where they can be compensated and where they help.

A cluster gets a circle with a ring if at least `open` of its ring is water (limit 1) and, optionally, if its region has
to change size by a factor of 2 or more and the cluster fills less than half of its circle (limit 2). Every other cluster
gets a thin rim (reach 0.1). The choice is made once, on the input. Arguments: case (us, world, synthetic), grid.
Writes gate_{case}_{grid}.png with the initial outline above each result. The world is run without the stall rule.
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
import bench as b
from run_comb_lib import shapes
from run_circles import paint
from run_circles_limits import clusters, original

RIM, FACTOR, SPRAWL = 0.1, 2.0, 0.5


def circle_of(parts):
    return shapely.minimum_bounding_circle(shapely.geometrycollections(parts))


def island_clusters(geoms, gap, share=0.25):
    """Like ``clusters``, but two groups of a region also link if their gap is below share x sqrt(the larger one's area)."""
    parts, region = shapely.get_parts(np.asarray(geoms, dtype=object), return_index=True)
    area = shapely.area(parts)
    out = []
    for r in range(len(geoms)):
        groups = [list(m) for q, m in clusters(geoms, gap) if q == r]
        merged = True
        while merged and len(groups) > 1:
            merged = False
            size = [area[g].sum() for g in groups]
            shape = [shapely.geometrycollections(parts[g]) for g in groups]
            for i in np.argsort(size)[::-1]:
                near = [j for j in range(len(groups)) if j != i and size[j] <= size[i]
                        and shapely.distance(shape[i], shape[j]) < max(gap, share * np.sqrt(size[i]))]
                if near:
                    groups[i] = groups[i] + [p for j in near for p in groups[j]]
                    groups = [g for j, g in enumerate(groups) if j not in near]
                    merged = True
                    break
        out += [(r, np.array(sorted(g))) for g in groups]
    return out


def choose(geoms, values, groups, cell, open_share, helps, exclusive=False):
    """Indices of the clusters that get a circle with a ring."""
    current = np.asarray(geoms, dtype=object)
    parts = shapely.get_parts(current)
    land = shapely.union_all(shapely.make_valid(parts))
    shapely.prepare(land)
    ratio = values / shapely.area(current) * shapely.area(current).sum() / values.sum()  # target over area
    chosen, taken = [], []
    bx0, by0, bx1, by1 = shapely.total_bounds(current)
    mx, my = 0.5 * (bx1 - bx0), 0.5 * (by1 - by0)  # the margin of the grid

    def need(k):  # size change times how far the cluster is from filling its circle
        region, members = groups[k]
        fill = shapely.area(parts[members]).sum() / circle_of(parts[members]).area
        return abs(np.log(max(ratio[region], 1e-12))) * (1 - fill)

    order = sorted(range(len(groups)), key=need, reverse=True) if exclusive else range(len(groups))
    for k in order:
        region, members = groups[k]
        circle = circle_of(parts[members])
        area = shapely.area(parts[members]).sum()
        if area < (4 * cell) ** 2:
            continue
        x0, y0, x1, y1 = circle.bounds
        cx, cy, radius = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2
        rng = np.random.default_rng(0)
        r = radius * np.sqrt(rng.uniform(1, 2, 2000)); t = rng.uniform(0, 2 * np.pi, 2000)
        water = 1 - shapely.contains_xy(land, cx + r * np.cos(t), cy + r * np.sin(t)).mean()
        if water < open_share:
            continue
        if helps and not (max(ratio[region], 1 / max(ratio[region], 1e-12)) >= FACTOR and area / circle.area < SPRAWL):
            continue
        if exclusive:
            outer = np.sqrt(2) * radius
            if cx - outer < bx0 - mx or cx + outer > bx1 + mx or cy - outer < by0 - my or cy + outer > by1 + my:
                continue  # the ring would be cut by the edge of the grid
            # the ring must stay clear of accepted circles, and their rings clear of this circle
            if any(np.hypot(cx - x, cy - y) < max(outer + other, radius + np.sqrt(2) * other) for x, y, other in taken):
                continue
            taken.append((cx, cy, radius))
        chosen.append(k)
    return set(chosen)


def gated_field(groups, chosen, record):
    def field(geoms, values, grid, target, **kwargs):
        rho, mask = original(geoms, values, grid, target, **kwargs)
        land = mask >= 0
        current = np.asarray(geoms, dtype=object)
        density = np.asarray(values, float) / shapely.area(current)
        parts = shapely.get_parts(current)
        circles = [circle_of(parts[m]) for _, m in groups]
        x, y = grid.X[0], grid.Y[:, 0]
        fill = np.full(land.shape, -1)
        owner = np.full(land.shape, -1)
        for k in np.argsort([-c.area for c in circles]):
            region, members = groups[k]
            x0, y0, x1, y1 = circles[k].bounds
            c0, c1 = np.searchsorted(x, [x0, x1]); r0, r1 = np.searchsorted(y, [y0, y1])
            water = shapely.contains_xy(circles[k], grid.X[r0:r1, c0:c1], grid.Y[r0:r1, c0:c1]) & ~land[r0:r1, c0:c1]
            if k not in chosen and water.any() and shapely.area(parts[members]).sum() > 0:
                limit = RIM * np.sqrt(shapely.area(parts[members]).sum())
                members = members[shapely.area(parts[members]) > 0]
                coast = shapely.segmentize(shapely.boundary(parts[members]), max(limit / 3, grid.dx))
                at = np.column_stack([grid.X[r0:r1, c0:c1][water], grid.Y[r0:r1, c0:c1][water]])
                near = np.zeros(water.shape, bool)
                near[water] = np.isfinite(cKDTree(shapely.get_coordinates(coast)).query(at, distance_upper_bound=limit)[0])
                water = near
            fill[r0:r1, c0:c1][water] = region
            owner[r0:r1, c0:c1][water] = k
        filled = fill >= 0
        total = np.bincount(owner[filled], weights=density[fill[filled]] - target, minlength=len(groups))
        rho[filled] = density[fill[filled]]
        rings = np.zeros(land.shape, bool)
        for k in chosen:
            if total[k] == 0:
                continue
            x0, y0, x1, y1 = circles[k].bounds
            cx, cy, radius = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2
            outer = np.sqrt(2) * radius
            c0, c1 = np.searchsorted(x, [cx - outer, cx + outer]); r0, r1 = np.searchsorted(y, [cy - outer, cy + outer])
            d = np.hypot(grid.X[r0:r1, c0:c1] - cx, grid.Y[r0:r1, c0:c1] - cy)
            where = (d > radius) & (d <= outer) & ~land[r0:r1, c0:c1]
            if where.any():
                rho[r0:r1, c0:c1][where] -= total[k] / where.sum()
                rings[r0:r1, c0:c1] |= where
        if not record:
            record.append((mask.copy(), fill.copy(), rings, grid))
        return rho, mask

    return field


def draw_outline(ax, geoms, record):
    """Land by region, filled water pale in the region's color, compensating rings red."""
    cmap = plt.get_cmap("tab20")
    if record:
        mask, fill, rings, grid = record[0]
        image = np.ones((*mask.shape, 3))
        image[rings] = (1.0, 0.72, 0.72)
        for cells, fade in ((fill, 0.55), (mask, 0.0)):
            on = cells >= 0
            image[on] = np.asarray(cmap(cells[on] % 20))[:, :3] * (1 - fade) + fade
        extent = (grid.X[0, 0] - grid.dx / 2, grid.X[0, -1] + grid.dx / 2, grid.Y[0, 0] - grid.dy / 2, grid.Y[-1, 0] + grid.dy / 2)
        ax.imshow(image, origin="lower", extent=extent, interpolation="nearest")
        gpd.GeoSeries(geoms).boundary.plot(ax=ax, color="black", linewidth=0.2)
    else:
        paint(ax, geoms, [cmap(i % 20) for i in range(len(geoms))])
    x0, y0, x1, y1 = shapely.total_bounds(np.array(geoms, dtype=object))
    pad = 0.08 * max(x1 - x0, y1 - y0)
    ax.set_xlim(x0 - pad, x1 + pad); ax.set_ylim(y0 - pad, y1 + pad); ax.set_aspect("equal"); ax.axis("off")


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    case, grid = sys.argv[1], int(sys.argv[2])
    if case == "synthetic":
        from run_synth import synthetic
        rows = [(name, dict(geoms=g, values=v, shapes=[])) for name, g, v in synthetic()]
    else:
        rows = [(case, next(iter(b.load(case))))]
    options = dict(n_iter=3000, stall_patience=None) if case == "world" else dict(n_iter=2000)
    drawn = []
    for name, C in rows:
        geoms, values = list(C["geoms"]), np.asarray(C["values"], float)
        total = shapely.area(np.asarray(geoms, dtype=object)).sum()
        groups = clusters(geoms, 0.04 * np.sqrt(total))
        x0, y0, x1, y1 = shapely.total_bounds(np.asarray(geoms, dtype=object))
        cell = 2 * max(x1 - x0, y1 - y0) / grid
        linked = island_clusters(geoms, 0.04 * np.sqrt(total))
        picks = {"today": (None, None), "rim only": (groups, set()),
                 "ring open 80%": (groups, choose(geoms, values, groups, cell, 0.8, False)),
                 "ring 80%, islands linked": (linked, choose(geoms, values, linked, cell, 0.8, False)),
                 "ring 60% + helps, linked": (linked, choose(geoms, values, linked, cell, 0.6, True)),
                 "helps, rings clear": (linked, choose(geoms, values, linked, cell, 0.6, True, exclusive=True))}
        results = []
        for label, (groups, chosen) in picks.items():
            record = []
            algorithm.compute_density_field_from_geometries = original if chosen is None else gated_field(groups, chosen, record)
            frame = gpd.GeoDataFrame({"v": values}, geometry=geoms)
            start = time.perf_counter()
            cart = create_flow_cartogram(frame, "v", options=MorphOptions(grid=grid, show_progress=False, **options))
            seconds = time.perf_counter() - start
            algorithm.compute_density_field_from_geometries = original
            out, e = list(cart.get_geometry()), cart.get_errors()
            sh = shapes(C, list(shapely.make_valid(np.array(out, dtype=object)))) if C["shapes"] else {}
            keys = {"us": ("Alaska", "Florida", "contiguous U"), "world": ("Canada", "Greenland", "Japan", "Australia", "Alaska (part")}.get(name, ())
            text = ", ".join(f"{k.split()[0]} {sh.get(k)}" for k in keys)
            status = str(cart.status).split(".")[-1].lower()
            picked = ""
            if chosen and case != "synthetic":
                picked = ", ".join(sorted({C["names"][groups[k][0]] for k in chosen}))
            print(f"{name} {grid} {label:22s} {status:10s} it {cart.niterations:4d} mean {e.mean_error_pct:.3g} max {e.max_error_pct:.3g} "
                  f"invalid {sum(not g.is_valid for g in out)} {seconds:.0f} s circles {len(chosen or ())} {text}", flush=True)
            if picked:
                print(f"    circles: {picked}", flush=True)
            count = "" if chosen is None else f", {len(chosen)} circles"
            results.append((label + count, out, record, f"{status}, mean {e.mean_error_pct:.2f}%, max {e.max_error_pct:.0f}%\n{text}"))
        drawn.append((name, geoms, results))
    ncol = len(drawn[0][2])
    height = {"us": 4.0, "world": 3.6}.get(case, 4.5)
    fig, axes = plt.subplots(2 * len(drawn), ncol, figsize=(6.5 * ncol, 2 * height * len(drawn) + 1), squeeze=False, constrained_layout=True)
    for row, (name, geoms, results) in enumerate(drawn):
        colors = [plt.cm.tab20(i % 20) for i in range(len(geoms))]
        for col, (label, out, record, text) in enumerate(results):
            draw_outline(axes[2 * row, col], geoms, record)
            axes[2 * row, col].set_title(f"{name}: {label}\noutline at start" if record else f"{name}: input", fontsize=11)
            paint(axes[2 * row + 1, col], out, colors)
            axes[2 * row + 1, col].set_title(f"{label}\n{text}", fontsize=10)
    fig.savefig(f"gate_{case}_{grid}.png", dpi=110)
