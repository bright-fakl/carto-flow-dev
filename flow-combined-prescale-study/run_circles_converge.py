"""World map without the stall rule: the library against circle outlines with a tight reach. Writes circles_converge.png."""
import sys, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely, geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from run_circles import paint
import bench as b
from carto_flow.flow_cartogram import MorphOptions, algorithm, create_flow_cartogram
from run_circles_limits import clusters, outline_field, original
from run_comb_lib import shapes
warnings.simplefilter("ignore")
C = next(iter(b.load("world")))
geoms = list(C["geoms"])
near = clusters(geoms, 0.04 * np.sqrt(shapely.area(np.asarray(geoms, dtype=object)).sum()))
frame = gpd.GeoDataFrame({"v": C["values"]}, geometry=geoms)
colors = [plt.cm.tab20(i % 20) for i in range(len(geoms))]
fig, axes = plt.subplots(2, 3, figsize=(24, 12), constrained_layout=True)
for row, grid in enumerate((512, 1024)):
    for col, reach in enumerate((None, 0.25, 0.1)):   # None: the library
        algorithm.compute_density_field_from_geometries = original if reach is None else outline_field(near, reach)
        cart = create_flow_cartogram(frame, "v", options=MorphOptions(grid=grid, n_iter=3000, stall_patience=None, show_progress=False))
        out, e = list(cart.get_geometry()), cart.get_errors()
        sh = shapes(C, out)
        print(f"grid {grid} {'library' if reach is None else f'reach {reach}':10s} {str(cart.status).split('.')[-1]:10s} it {cart.last.iteration} mean {e.mean_error_pct:.3g} max {e.max_error_pct:.3g} "
              f"invalid {sum(not g.is_valid for g in out)} Canada {sh.get('Canada')} Japan {sh.get('Japan')}", flush=True)
        paint(axes[row, col], out, colors)
        name = "today" if reach is None else f"circles per cluster, reach {reach}"
        axes[row, col].set_title(f"grid {grid}, {name}\n{str(cart.status).split('.')[-1].lower()} after {cart.last.iteration}, mean {e.mean_error_pct:.2f}%, max {e.max_error_pct:.0f}%")
fig.savefig("circles_converge.png", dpi=75)
