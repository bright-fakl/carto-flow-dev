"""The plain morph and "flow" with velocity and density modifiers, for pull request 291."""

import importlib.util
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.flow_cartogram import MorphOptions, morph_geometries
from carto_flow.flow_cartogram.anisotropy import BoundaryDecay
from carto_flow.flow_cartogram.density import DensityBorderExtension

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
save(fig, "modifiers.png")
