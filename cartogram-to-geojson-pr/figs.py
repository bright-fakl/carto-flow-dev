import io, warnings
import geopandas as gpd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from carto_flow import data
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.noncontiguous_cartogram import create_noncontiguous_cartogram
from carto_flow.symbol_cartogram import create_symbol_cartogram, GridBasedLayout
from carto_flow.voronoi_cartogram import create_voronoi_cartogram, VoronoiOptions, ExactBackend
warnings.simplefilter("ignore")
g = data.load_us_census(population=True).reset_index(drop=True)
g = g[~g["State Name"].isin(["Alaska","Hawaii"])].reset_index(drop=True) if "State Name" in g else g
res = {
 "flow": create_flow_cartogram(g, "Population", options=MorphOptions(grid=128, n_iter=60, show_progress=False)),
 "noncontiguous": create_noncontiguous_cartogram(g, "Population"),
 "voronoi": create_voronoi_cartogram(g, weights="Population", backend=ExactBackend(), options=VoronoiOptions(n_iter=60)),
 "symbol (hexagon grid)": create_symbol_cartogram(g, "Population", layout=GridBasedLayout(tiling="hexagon"), show_progress=False),
}
fig, axs = plt.subplots(1, 4, figsize=(16, 4.2))
for ax, (k, r) in zip(axs, res.items()):
    back = gpd.read_file(io.StringIO(r.to_geojson()))
    back.plot(ax=ax, column="Population", cmap="viridis", edgecolor="white", linewidth=0.3)
    ax.set_title(f"{k} ({len(back)} features)"); ax.axis("off")
fig.tight_layout(); fig.savefig("fig_geojson.png", dpi=110)
