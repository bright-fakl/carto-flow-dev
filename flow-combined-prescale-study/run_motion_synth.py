"""The interlocking, nested and island shapes on the globe: plain sphere mode, push and riding along, and the fit.

The flat shapes of run_synth.py, one unit = 2 degrees, centered on the equator. "shape" is the lowest and mean overlap of
a region with its own input shape after moving, scaling and rotating (1 = unchanged).

    uv run python run_motion_synth.py grid
"""
import sys, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import geopandas as gpd
import gsphere, make_figures as M
from carto_flow.flow_cartogram.sphere import from_plane, lonlat_to_plane
from run_fields import scaling_run
from run_sphere_outline import local
from run_synth import synthetic

warnings.simplefilter("ignore")
VARIANTS = {"plain": dict(source="off"), "push and riding along": {}, "fit": dict(motion="fit"),
            "fit + country scaling": dict(motion="fit", country=500e3)}
grid = int(sys.argv[1])
EXTRA = dict(a.split("=") for a in sys.argv[2:])  # e.g. width_rule=region
cases = synthetic()
fig, axes = plt.subplots(len(cases), 1 + len(VARIANTS), figsize=(5 * (1 + len(VARIANTS)), 4.6 * len(cases)), constrained_layout=True, squeeze=False)
for row, (title, flat, values) in enumerate(cases):
    x0, y0, x1, y1 = shapely.total_bounds(np.array(flat, dtype=object))
    middle = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
    geometries = [shapely.transform(g, lambda c: lonlat_to_plane((c - middle) * 2)) for g in flat]
    before = list(from_plane(geometries))

    def draw(ax, geoms, text):
        gpd.GeoSeries(list(geoms)).plot(ax=ax, color=[plt.get_cmap("tab20")(i) for i in range(len(geoms))], edgecolor="black", linewidth=0.3)
        ax.set_title(text, fontsize=10); ax.set_aspect("equal"); ax.axis("off")

    draw(axes[row, 0], before, f"{title}: input")
    for col, (name, kw) in enumerate(VARIANTS.items(), start=1):
        try:
            cart, _, info = scaling_run(geometries, np.asarray(values, float), grid, **kw, **(EXTRA if kw.get("source") != "off" else {}))
        except Exception as e:
            print(f"{title:22s} {name:22s} failed: {str(e)[:90]}", flush=True)
            axes[row, col].set_title(f"{name}: failed", fontsize=10); axes[row, col].axis("off")
            continue
        out = list(cart.get_geometry())
        after = list(from_plane(out))
        scores = []
        for a, b in zip(before, after):
            a, b = local(a), local(b)
            scores.append(float(M.iou_similarity(M.normalize(a), M.normalize(b))) if b.area > 0 else 0.0)
        err = cart.get_errors()
        status = str(cart.status).split(".")[-1].lower()
        overlap = float(100 * M.overlap(list(shapely.make_valid(np.array(out, dtype=object))))[0])
        invalid = sum(not g.is_valid for g in out)
        line = f"shape {min(scores):.2f} / {np.mean(scores):.2f}, overlap {overlap:.2f}%, invalid {invalid}"
        if invalid or title == "interlocking combs":
            for i, g in enumerate(out):
                for part in shapely.get_parts(g):
                    if not part.is_valid or len(part.interiors):
                        print(f"      region {i}: valid {part.is_valid} holes {len(part.interiors)} area {part.area:.3g} {shapely.is_valid_reason(part)[:60]}")
        print(f"{title:22s} {name:22s} {status:10s} max {err.max_error_pct:.3g}% {line} {info['seconds']:.0f} s", flush=True)
        draw(axes[row, col], after, f"{name}: {status}\n{line}")
    fig.savefig(f"motion_synth_{grid}{'_country' if 'fit + country scaling' in VARIANTS else ''}.png", dpi=65)
