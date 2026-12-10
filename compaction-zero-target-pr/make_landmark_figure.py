"""A regular grid of landmarks in the US states and in a map with enclaves, before and after compaction."""
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow import compact_coverage, data

HERE = Path(__file__).parent
warnings.filterwarnings("ignore")
us = data.load_us_census(population=True).reset_index(drop=True)
world = data.load_world().to_crs("+proj=eqearth")
south = world[world.name.isin(["South Africa", "Lesotho", "Namibia", "Botswana", "Zimbabwe", "Mozambique", "eSwatini"])]
south = south.reset_index(drop=True)
south["geometry"] = shapely.make_valid(south.geometry.values)


def grid(g, step):
    x0, y0, x1, y1 = g.total_bounds
    d = step * np.sqrt(g.area.mean())
    xx, yy = np.meshgrid(np.arange(x0, x1, d), np.arange(y0, y1, d))
    pts = shapely.points(np.column_stack([xx.ravel(), yy.ravel()]))
    i, region = shapely.STRtree(g.geometry.values).query(pts, predicate="within")
    return gpd.GeoDataFrame(geometry=pts[i], crs=g.crs), region


cases = [("US states", us, 0.18, {}), ("US states, strength 0.8, coast_weight 0", us, 0.18, dict(strength=0.8, coast_weight=0.0)),
         ("southern Africa, strength 0.8, coast_weight 0", south, 0.09, dict(strength=0.8, coast_weight=0.0))]
fig, axes = plt.subplots(len(cases), 2, figsize=(14, 14))
for row, (name, g, step, kw) in enumerate(cases):
    marks, region = grid(g, step)
    out = compact_coverage(g, landmarks=marks, **kw)
    outside = (~shapely.contains(out.geometries.geometry.values[region], out.landmarks.geometry.values)).sum()
    print(name, len(marks), "outside", outside)
    colors = plt.cm.tab20(region % 20)
    for ax, geoms, pts, title in zip(axes[row], (g, out.geometries), (marks, out.landmarks),
                                     ("input", f"compacted: {outside} of {len(marks)} outside their region")):
        geoms.plot(ax=ax, color="white", edgecolor="black", linewidth=0.5)
        ax.scatter(pts.geometry.x, pts.geometry.y, c=colors, s=6)
        ax.set_title(f"{name}, {title}")
        ax.set_aspect("equal")
        ax.axis("off")
fig.tight_layout()
fig.savefig(HERE / "fig_landmarks.png", dpi=110)
