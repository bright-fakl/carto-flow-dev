"""Figures and numbers of the report. Run with carto-flow on PYTHONPATH."""

import warnings

import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.data import load_us_census, load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.symbol_cartogram import TileLayout, create_symbol_cartogram

warnings.simplefilter("ignore")


def draw(ax, gdf, title, crs=None, **kwargs):
    (gdf.to_crs(crs) if crs else gdf).plot(ax=ax, **kwargs)
    ax.set_title(title, fontsize=10)
    ax.set_axis_off()


def outline(ax, gdf, title, crs=None):
    draw(ax, gdf, title, crs, color="#e8e8e8", edgecolor="#555555", linewidth=0.3)


def symbols(ax, cartogram, under, title, crs=None):
    outline(ax, under, title, crs)
    draw(ax, cartogram.to_geodataframe() if crs else cartogram.symbols, title, crs, color="#3b76af", edgecolor="white", linewidth=0.3)


def difference(a, b):
    xy = ["_symbol_x", "_symbol_y"]
    return float(np.abs(a.symbols[xy].to_numpy() - b.symbols[xy].to_numpy()).max())


options = MorphOptions(show_progress=False)


def chain(name, gdf, column, flow_projection, view, **kwargs):
    flow = create_flow_cartogram(gdf, column, projection=flow_projection, options=options)
    table = flow.to_geodataframe()
    kwargs["show_progress"] = False
    direct = create_symbol_cartogram(flow, column, **kwargs)
    from_table = create_symbol_cartogram(table, column, **kwargs)
    areas = shapely.area(shapely.symmetric_difference(direct.to_geodataframe().geometry.values, from_table.to_geodataframe().geometry.values))
    shares = areas / shapely.area(from_table.to_geodataframe().geometry.values)
    print(name, flow.status.name, "symbols that differ, median and largest share:", np.median(shares), shares.max())
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    outline(axes[0, 0], gdf, "input", view)
    outline(axes[0, 1], table, "flow cartogram", view)
    symbols(axes[1, 0], direct, table, "symbols of the flow result", view)
    symbols(axes[1, 1], from_table, table, "symbols of its polygons", view)
    fig.tight_layout()
    fig.savefig(name + ".png", dpi=110)
    plt.close(fig)


us = load_us_census(population=True)
lower = us[~us["State Name"].isin(["Alaska", "Hawaii"])]
chain("chain_plane", lower, "Population", "auto", None)
chain("chain_sphere", load_world(), "pop_est", "sphere", "EPSG:8857")

chain("chain_auto", lower.to_crs(4326), "Population", "auto", "EPSG:5070")

# a flow result computed in the plane, passed into a computation on the sphere
flow = create_flow_cartogram(lower, "Population", options=options)
on_sphere = create_symbol_cartogram(flow, "Population", projection="sphere", show_progress=False)
print("plane result into the sphere:", on_sphere.projection, len(on_sphere.symbols))

# tile pre-morph on the sphere
table = us.assign(n=np.maximum(1, (us["Population"] / 3e6).round().astype(int)))
result = create_symbol_cartogram(
    table, tile_count="n", layout=TileLayout(pre_morph=True, tile_scale=2.0), projection="sphere", show_progress=False
)
view = "+proj=laea +lat_0=45 +lon_0=-110 +datum=WGS84"
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
outline(axes[0], us, "input", view)
tiles = result.symbols.copy()
colors = plt.get_cmap("tab20")
tiles.to_crs(view).plot(ax=axes[1], color=[colors(i % 20) for i in tiles["original_index"]], edgecolor="white")
axes[0].clear()
us.to_crs(view).plot(ax=axes[0], color=[colors(i % 20) for i in range(len(us))], edgecolor="white", linewidth=0.3)
axes[0].set_title("input", fontsize=10)
axes[0].set_axis_off()
axes[1].set_title("tiles with pre_morph, on the sphere", fontsize=10)
axes[1].set_axis_off()
fig.tight_layout()
fig.savefig("tiles_premorph.png", dpi=110)
