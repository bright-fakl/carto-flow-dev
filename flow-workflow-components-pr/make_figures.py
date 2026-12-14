"""A plain morph followed by a "flow" morph, with the landmasses detected on the distorted map (before) and on the
input (after), for pull request 292."""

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
from carto_flow.geo_utils.components import compute_polygon_components

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("run", HERE.parent / "component-flow-enable-pr" / "run.py")
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)


def draw(ax, geometries, labels, title):
    parts = shapely.get_parts(np.array(geometries, dtype=object))
    gpd.GeoSeries(list(parts)).plot(ax=ax, color=plt.get_cmap("tab20")(labels % 20), edgecolor="#333", linewidth=0.3)
    ax.set_title(title, fontsize=9)
    ax.set_axis_off()


fig, axes = plt.subplots(2, 3, figsize=(15, 7.5))
for row, (case, name) in zip(axes, (("us", "US states"), ("world", "world"))):
    geometries, values = run.load(case)
    of_input = compute_polygon_components(geometries)[0]
    draw(row[0], geometries, of_input, f"{name}: input, {of_input.max() + 1} landmasses")
    options = MorphOptions(grid=256, show_progress=False)
    plain = morph_geometries(geometries, values, options=options).get_geometry()
    for ax, when, labels in ((row[1], "before", compute_polygon_components(plain)[0]), (row[2], "after", of_input)):
        # the second run of a workflow: it starts from the plain result and keeps the target density of the input
        density = float(np.sum(values) / sum(g.area for g in geometries))
        result = morph_geometries(
            plain, values, target_density=density, _labels=labels,
            options=MorphOptions(grid=512, component_scaling="flow", show_progress=False, n_iter=2000),
        )
        errors = result.get_errors()
        invalid = sum(not g.is_valid for g in result.get_geometry())
        draw(ax, result.get_geometry(), labels,
             f"{when}: {labels.max() + 1} landmasses, max {errors.max_error_pct:.3g}%, invalid {invalid}")
fig.tight_layout()
fig.savefig(HERE / "landmasses.png", dpi=130)
