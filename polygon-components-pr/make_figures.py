"""The polygon components of the bundled US states and world countries, one color per component.

    uv run python make_figures.py    (in an environment with the pull request's branch)
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.data import load_us_census, load_world
from carto_flow.geo_utils.components import compute_polygon_components

for name, gdf in (
    ("us", load_us_census(contiguous_only=False).to_crs("EPSG:9311")),
    ("world", load_world().to_crs("ESRI:54009")),
):
    geometries = list(gdf.geometry)
    parts = shapely.get_parts(np.asarray(geometries, dtype=object))
    labels, components = compute_polygon_components(geometries)
    order = np.argsort([-shapely.area(parts[list(c)]).sum() for c in components])
    color = np.empty(len(components), int)
    color[order] = np.arange(len(components))
    fig, ax = plt.subplots(figsize=(14, 8), constrained_layout=True)
    for part, label in zip(parts, labels, strict=True):
        ax.fill(*part.exterior.xy, facecolor=plt.get_cmap("tab20")(color[label] % 20), edgecolor="black", linewidth=0.2)
    ax.set_title(f"{name}: {len(components)} components")
    ax.set_aspect("equal")
    ax.axis("off")
    fig.savefig(f"components_{name}.png", dpi=100)
    print(name, len(components))
