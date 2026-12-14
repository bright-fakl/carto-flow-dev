"""A single grid against a ladder of grids, for pull request 290."""

import importlib.util
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.flow_cartogram import CartogramWorkflow, MorphOptions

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


def save(fig, name):
    fig.tight_layout()
    fig.savefig(Path(__file__).resolve().parent / name, dpi=130)
    plt.close(fig)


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
save(fig, "ladders.png")
