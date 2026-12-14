"""Every polygon colored by its landmass, for pull request 289."""

import importlib.util
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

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


def save(fig, name):
    fig.tight_layout()
    fig.savefig(Path(__file__).resolve().parent / name, dpi=130)
    plt.close(fig)


# components of every polygon
fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
for ax, case in zip(axes, NAMES):
    geometries, _ = run.load(case)
    parts = shapely.get_parts(np.array(geometries, dtype=object))
    labels, _ = compute_polygon_components(geometries)
    draw(ax, parts, f"{NAMES[case]}: {labels.max() + 1} landmasses", plt.get_cmap("tab20")(labels % 20))
save(fig, "components.png")
