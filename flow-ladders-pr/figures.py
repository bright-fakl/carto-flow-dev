"""Figures for the reports of pull requests 10 to 12 of the component scaling plan."""

import importlib.util
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.flow_cartogram import CartogramWorkflow, LadderSpec, MorphOptions, morph_geometries
from carto_flow.flow_cartogram.anisotropy import BoundaryDecay
from carto_flow.flow_cartogram.density import DensityBorderExtension
from carto_flow.geo_utils.components import compute_polygon_components

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("run", ROOT / "component-flow-enable-pr" / "run.py")
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)
NAMES = {"us": "US states", "world": "world", "seasia": "South-East Asia"}


def draw(ax, geometries, title, colors=None):
    gpd.GeoSeries(list(geometries)).plot(ax=ax, color=colors if colors is not None else "#cfd8e3",
                                         edgecolor="#333", linewidth=0.3)
    ax.set_title(title, fontsize=9)
    ax.set_axis_off()


def label(result):
    errors = result.get_errors()
    invalid = sum(not g.is_valid for g in result.get_geometry())
    return (f"{result.status.name.lower()}, max {errors.max_error_pct:.3g}%, mean {errors.mean_error_pct:.2g}%, "
            f"invalid {invalid}")


def save(fig, folder, name):
    fig.tight_layout()
    (ROOT / folder / "figures").mkdir(exist_ok=True)
    fig.savefig(ROOT / folder / "figures" / name, dpi=130)
    plt.close(fig)


# components of every polygon
fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
for ax, case in zip(axes, NAMES):
    geometries, _ = run.load(case)
    parts = shapely.get_parts(np.array(geometries, dtype=object))
    labels, _ = compute_polygon_components(geometries)
    draw(ax, parts, f"{NAMES[case]}: {labels.max() + 1} landmasses", plt.get_cmap("tab20")(labels % 20))
save(fig, "flow-components-result-pr", "components.png")

# one grid against a ladder
fig, axes = plt.subplots(3, 3, figsize=(15, 11))
for row, case in zip(axes, NAMES):
    geometries, values = run.load(case)
    gdf = gpd.GeoDataFrame({"v": values}, geometry=list(geometries))
    draw(row[0], geometries, f"{NAMES[case]}: input")
    for ax, ladder in zip(row[1:], (False, True)):
        workflow = CartogramWorkflow(gdf, "v", projection=None)
        options = MorphOptions(component_scaling="flow", show_progress=False, n_iter=2000)
        if ladder:
            result = workflow.morph_multiresolution(min_resolution=128, levels=3, options=options)
        else:
            options.grid = 512
            result = workflow.morph(options)
        draw(ax, result.get_geometry(), f"{'ladder 128 to 512' if ladder else 'grid 512'}: {label(result)}")
save(fig, "flow-ladders-pr", "ladders.png")

# modifiers
CASES = [("world", "Dx=2", lambda size: {"Dx": 2.0}),
         ("world", "DensityBorderExtension", lambda size: {"density_mod": DensityBorderExtension()}),
         ("seasia", "BoundaryDecay", lambda size: {"anisotropy": BoundaryDecay(decay_length=0.05 * size)})]
fig, axes = plt.subplots(3, 3, figsize=(15, 11))
for row, (case, name, modifier) in zip(axes, CASES):
    geometries, values = run.load(case)
    size = float(np.sqrt(shapely.area(np.array(geometries, dtype=object)).sum()))
    draw(row[0], geometries, f"{NAMES[case]}: input")
    for ax, scaling in zip(row[1:], ("none", "flow")):
        options = MorphOptions(grid=512, component_scaling=scaling, show_progress=False, n_iter=2000, **modifier(size))
        result = morph_geometries(geometries, values, options=options)
        draw(ax, result.get_geometry(), f"{name}, {scaling}: {label(result)}")
save(fig, "flow-modifiers-pr", "modifiers.png")
