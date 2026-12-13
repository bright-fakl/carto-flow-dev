"""Is Antarctica's circle what stretches the world north to south? The same outlines with and without that one circle.

World at 512 cells without the stall rule, circle per cluster with and without the compensating ring. The stretch is the
spread of the land north-south over its spread east-west, Antarctica left out. Writes antarctica.png with the outlines.
"""
import sys, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import geopandas as gpd
from carto_flow.flow_cartogram import MorphOptions, algorithm, create_flow_cartogram
import bench as b
from run_comb_lib import shapes
from run_circles import paint
from run_circles_limits import clusters, original, outline_field
from run_screen import ring_field
from run_gate import draw_outline

warnings.simplefilter("ignore")
C = next(iter(b.load("world")))
geoms, values = list(C["geoms"]), np.asarray(C["values"], float)
ant = C["names"].index("Antarctica")
groups = clusters(geoms, 0.04 * np.sqrt(shapely.area(np.asarray(geoms, dtype=object)).sum()))
without = [(r, m) for r, m in groups if r != ant]
others = [i for i in range(len(geoms)) if i != ant]


def stretch(out):  # area-weighted spread north-south over east-west of the regions other than Antarctica
    parts = shapely.get_parts(np.asarray(out, dtype=object)[others])
    xy = shapely.get_coordinates(shapely.centroid(parts))
    w = shapely.area(parts)
    mean = (w[:, None] * xy).sum(0) / w.sum()
    sx, sy = np.sqrt((w[:, None] * (xy - mean) ** 2).sum(0) / w.sum())
    return sy / sx


def recorded(field, record):
    def wrapped(g, v, grid, target, **kwargs):
        rho, mask = field(g, v, grid, target, **kwargs)
        if not record:
            _, raw = original(g, v, grid, target, **kwargs)
            plain = np.where(raw >= 0, raw, -1)
            fill = np.where((raw < 0) & (np.abs(rho - target) > 1e-9 * target) & (rho > 0), 0, -1)
            record.append((plain, fill, np.zeros(raw.shape, bool), grid))
        return rho, mask

    return wrapped


def with_record(groups_, ring, record):
    """The field of test 56 (ring) or test 54 (no ring), keeping the first filled cells for the figure."""
    if ring:
        from run_gate import gated_field
        return gated_field(groups_, set(range(len(groups_))), record)
    inner = []
    field = outline_field(groups_, None, inner)

    def wrapped(*args, **kwargs):
        out = field(*args, **kwargs)
        if inner and not record:
            mask, fill, grid = inner[0]
            record.append((mask, fill, np.zeros(mask.shape, bool), grid))
        return out

    return wrapped


if __name__ == "__main__":
    VARIANTS = [("today", None, False), ("circles", groups, False), ("circles, none for Antarctica", without, False),
                ("circles + ring", groups, True), ("circles + ring, none for Antarctica", without, True)]
    print(f"input stretch {stretch(geoms):.2f}", flush=True)
    fig, axes = plt.subplots(2, len(VARIANTS), figsize=(7 * len(VARIANTS), 11), constrained_layout=True)
    frame = gpd.GeoDataFrame({"v": values}, geometry=geoms)
    for col, (name, chosen_groups, ring) in enumerate(VARIANTS):
        record = []
        algorithm.compute_density_field_from_geometries = original if chosen_groups is None else with_record(chosen_groups, ring, record)
        cart = create_flow_cartogram(frame, "v", options=MorphOptions(grid=512, n_iter=3000, stall_patience=None, show_progress=False))
        algorithm.compute_density_field_from_geometries = original
        out, e = list(cart.get_geometry()), cart.get_errors()
        sh = shapes(C, out)
        status = str(cart.status).split(".")[-1].lower()
        text = ", ".join(f"{k} {sh.get(k)}" for k in ("Canada", "Greenland", "Japan", "Australia"))
        print(f"{name:38s} {status:10s} mean {e.mean_error_pct:.3g} max {e.max_error_pct:.3g} stretch {stretch(out):.2f} {text}", flush=True)
        draw_outline(axes[0, col], geoms, record)
        axes[0, col].set_title(f"{name}: outline at start" if record else "input")
        paint(axes[1, col], out, [plt.cm.tab20(i % 20) for i in range(len(out))])
        axes[1, col].set_title(f"{name}\n{status}, max {e.max_error_pct:.0f}%, north-south stretch {stretch(out):.2f} (input {stretch(geoms):.2f})\n{text}", fontsize=10)
    fig.savefig("antarctica.png", dpi=75)
