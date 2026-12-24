import sys

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import shapely

out, dest = sys.argv[1], sys.argv[2]
outline = gpd.read_file(f"{out}/outline.gpkg")
fig, axes = plt.subplots(2, 2, figsize=(12, 7.6))
for row, label in enumerate(["before", "after"]):
    data = np.load(f"{out}/{label}.npy", allow_pickle=True)
    for col, year in enumerate([1900, 2020]):
        ax = axes[row, col]
        outline.boundary.plot(ax=ax, color="0.6", linewidth=0.6)
        gpd.GeoSeries(shapely.from_wkb(list(data[col])), crs=outline.crs).plot(
            ax=ax, color="#3b75af", alpha=0.85, edgecolor="black", linewidth=0.3)
        ax.set_title(f"{label}: population {year}")
        ax.set_aspect("equal")
        ax.axis("off")
fig.suptitle("size_max_value = largest state population of 1900 and 2020, packing layout, default normalization")
fig.tight_layout()
fig.savefig(dest, dpi=110)
