"""Circle outlines whose reach depends on the room around them, against a fixed reach and the scaling prototype.

A water cell inside a cluster's circle is filled if its distance to the cluster's coast is at most q times its distance
to any other landmass, or within 0.1 x sqrt(cluster area) of the coast. Landmasses are the connected land cells of the
grid. Arguments: case (us, world, synthetic), grid. Writes room_{case}_{grid}.png and .pkl. The world is run without the
stall rule.
"""
import pickle, sys, time, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import geopandas as gpd
from scipy.ndimage import distance_transform_edt, label
from scipy.spatial import cKDTree
from carto_flow.flow_cartogram import MorphOptions, algorithm, create_flow_cartogram
import bench as b, gcomp
from run_comb_lib import shapes
from run_circles import paint
from run_circles_limits import clusters, outline_field, original

RIM = 0.1


def room_field(groups, q, record=None):
    def field(geoms, values, grid, target, **kwargs):
        rho, mask = original(geoms, values, grid, target, **kwargs)
        land = mask >= 0
        current = np.asarray(geoms, dtype=object)
        density = np.asarray(values, float) / shapely.area(current)
        parts = shapely.get_parts(current)
        area = shapely.area(parts)
        labels, _ = label(land, structure=np.ones((3, 3)))
        circles = [shapely.minimum_bounding_circle(shapely.geometrycollections(parts[m])) for _, m in groups]
        x, y = grid.X[0], grid.Y[:, 0]
        ny, nx = land.shape
        fill = np.full(land.shape, -1)
        for k in np.argsort([-c.area for c in circles]):
            region, members = groups[k]
            x0, y0, x1, y1 = circles[k].bounds
            c0, c1 = np.searchsorted(x, [x0, x1]); r0, r1 = np.searchsorted(y, [y0, y1])
            water = shapely.contains_xy(circles[k], grid.X[r0:r1, c0:c1], grid.Y[r0:r1, c0:c1]) & ~land[r0:r1, c0:c1]
            if not water.any():
                continue
            rim = RIM * np.sqrt(area[members].sum())
            vertices = shapely.get_coordinates(shapely.segmentize(shapely.boundary(parts[members]), grid.dx))
            cols = np.clip(np.round((vertices[:, 0] - x[0]) / grid.dx).astype(int), 1, nx - 2)
            rows = np.clip(np.round((vertices[:, 1] - y[0]) / grid.dy).astype(int), 1, ny - 2)
            own = np.unique(np.concatenate([labels[rows + i, cols + j] for i in (-1, 0, 1) for j in (-1, 0, 1)]))
            # other land can matter from as far as the circle's diameter divided by q
            pad_c, pad_r = int((x1 - x0) / q / grid.dx) + 1, int((y1 - y0) / q / grid.dy) + 1
            wr0, wr1, wc0, wc1 = max(r0 - pad_r, 0), min(r1 + pad_r, ny), max(c0 - pad_c, 0), min(c1 + pad_c, nx)
            foreign = land[wr0:wr1, wc0:wc1] & ~np.isin(labels[wr0:wr1, wc0:wc1], own)
            if foreign.any():
                d_foreign = distance_transform_edt(~foreign, sampling=(grid.dy, grid.dx))[r0 - wr0 : r1 - wr0, c0 - wc0 : c1 - wc0]
            else:
                d_foreign = np.full(water.shape, np.inf)
            at = np.column_stack([grid.X[r0:r1, c0:c1][water], grid.Y[r0:r1, c0:c1][water]])
            d_own = cKDTree(vertices).query(at)[0]
            keep = np.zeros(water.shape, bool)
            keep[water] = (d_own <= q * d_foreign[water]) | (d_own <= rim)
            fill[r0:r1, c0:c1][keep] = region
        filled = fill >= 0
        rho[filled] = density[fill[filled]]
        if record is not None and not record:
            record.append((mask.copy(), fill.copy(), grid))
        return rho, mask

    return field


def one(geoms, values, variant, grid, options):
    name, kind, field = variant
    start = time.perf_counter()
    if kind == "flow":
        algorithm.compute_density_field_from_geometries = original
        cart, _ = gcomp.morph(list(geoms), values, delivered=True, width="region", grid=grid, **options)
    else:
        algorithm.compute_density_field_from_geometries = field
        frame = gpd.GeoDataFrame({"v": values}, geometry=list(geoms))
        cart = create_flow_cartogram(frame, "v", options=MorphOptions(grid=grid, show_progress=False, **options))
        algorithm.compute_density_field_from_geometries = original
    seconds = time.perf_counter() - start
    out, e = list(cart.get_geometry()), cart.get_errors()
    return out, dict(status=str(cart.status).split(".")[-1].lower(), it=cart.niterations, mean=e.mean_error_pct, max=e.max_error_pct,
                     invalid=sum(not g.is_valid for g in out), seconds=seconds)


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    case, grid = sys.argv[1], int(sys.argv[2])
    if case == "synthetic":
        from run_synth import synthetic
        rows = [(name, dict(geoms=g, values=v, shapes=[])) for name, g, v in synthetic()]
    else:
        rows = [(case, next(iter(b.load(case))))]
    options = dict(n_iter=3000, stall_patience=None) if case == "world" else dict(n_iter=2000)
    saved, drawn = {}, []
    for name, C in rows:
        geoms = list(C["geoms"])
        gap = 0.04 * np.sqrt(shapely.area(np.asarray(geoms, dtype=object)).sum())
        groups = clusters(geoms, gap)
        record = []
        variants = [("today", "lib", original), ("reach 0.1", "lib", outline_field(groups, 0.1)),
                    ("room q=0.25", "lib", room_field(groups, 0.25)), ("room q=0.5", "lib", room_field(groups, 0.5, record)),
                    ("room q=1", "lib", room_field(groups, 1.0)), ("scaling", "flow", None)]
        if case == "synthetic":
            variants = [variants[i] for i in (0, 3, 4, 5)]
        results = []
        for variant in variants:
            try:
                out, info = one(geoms, C["values"], variant, grid, options)
            except Exception as ex:  # record the failure and go on
                print(f"{name} {variant[0]} FAILED {type(ex).__name__}: {ex}", flush=True)
                out, info = geoms, dict(status="failed", it=0, mean=np.nan, max=np.nan, invalid=0, seconds=0)
            sh = shapes(C, out) if C["shapes"] else {}
            keys = {"us": ("Alaska", "Florida", "contiguous U"),
                    "world": ("Canada", "Greenland", "Russia", "Japan", "Australia", "Alaska (part")}.get(name, ())
            text = ", ".join(f"{k.split()[0]} {sh.get(k)}" for k in keys)
            print(f"{name} {grid} {variant[0]:12s} {info['status']:10s} it {info['it']:4d} mean {info['mean']:.3g} max {info['max']:.3g} "
                  f"invalid {info['invalid']} {info['seconds']:.0f} s {text}", flush=True)
            results.append((variant[0], out, info, sh))
            saved[name, variant[0]] = (out, info, sh)
            pickle.dump(saved, open(f"room_{case}_{grid}.pkl", "wb"))
        drawn.append((name, geoms, results, record))
    ncol = len(drawn[0][2]) + 1
    fig, axes = plt.subplots(len(drawn), ncol, figsize=(5.2 * ncol, (6 if case != "synthetic" else 4.5) * len(drawn)), squeeze=False, constrained_layout=True)
    for row, (name, geoms, results, record) in enumerate(drawn):
        colors = [plt.cm.tab20(i % 20) for i in range(len(geoms))]
        ax = axes[row, 0]
        if record:
            mask, fill, g = record[0]
            cells = np.where(mask >= 0, mask, fill)
            extent = (g.X[0, 0] - g.dx / 2, g.X[0, -1] + g.dx / 2, g.Y[0, 0] - g.dy / 2, g.Y[-1, 0] + g.dy / 2)
            ax.imshow(np.ma.masked_where(cells < 0, cells % 20), origin="lower", extent=extent, cmap="tab20", vmin=0, vmax=19,
                      interpolation="nearest", alpha=np.where(mask >= 0, 1.0, 0.45))
            x0, y0, x1, y1 = shapely.total_bounds(np.array(geoms, dtype=object))
            pad = 0.1 * max(x1 - x0, y1 - y0)
            ax.set_xlim(x0 - pad, x1 + pad); ax.set_ylim(y0 - pad, y1 + pad)
        ax.set_aspect("equal"); ax.axis("off"); ax.set_title(f"{name}: outline at start, room q=0.5", fontsize=10)
        for col, (label_, out, info, sh) in enumerate(results, start=1):
            paint(axes[row, col], out, colors)
            text = ", ".join(f"{k.split()[0]} {sh.get(k)}" for k in ("Alaska", "Canada", "Japan") if k in sh)
            axes[row, col].set_title(f"{label_}\n{info['status']} after {info['it']}, mean {info['mean']:.2f}%, max {info['max']:.0f}%\n{text}", fontsize=9)
    fig.savefig(f"room_{case}_{grid}.png", dpi=75)
