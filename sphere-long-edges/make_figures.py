# long_edges.png: two boxes that share one edge along the 49th parallel; the input, and the flow cartogram on the
# sphere of the input as drawn and of the input after densify_coverage(gdf, 0.25).
import geopandas as gpd
import matplotlib.pyplot as plt
from shapely.geometry import box

from carto_flow.flow_cartogram import create_flow_cartogram
from carto_flow.geo_utils import densify_coverage

drawn = gpd.GeoDataFrame({"v": [2.0, 1.0]}, geometry=[box(-123, 37, -95, 49), box(-123, 49, -95, 60)], crs=4326)


def flow(gdf):
    return create_flow_cartogram(gdf, "v", projection="sphere").to_geodataframe()


panels = [
    ("Input", drawn),
    ("Cartogram, input as drawn", flow(drawn)),
    ("Cartogram, after densify_coverage", flow(densify_coverage(drawn, 0.25))),
]
fig, axes = plt.subplots(1, 3, figsize=(15, 5), sharex=True, sharey=True)
for ax, (title, gdf) in zip(axes, panels):
    gdf.plot(ax=ax, color=["#9ecae1", "#fdd0a2"], edgecolor="black", linewidth=1)
    ax.axhline(49, color="crimson", linestyle="--", linewidth=1, label="49th parallel")
    ax.set_title(title)
    ax.set_aspect(1.6)
    ax.set_xlabel("longitude")
axes[0].set_ylabel("latitude")
axes[0].legend(loc="upper right")
fig.tight_layout()
fig.savefig("long_edges.png", dpi=110)
