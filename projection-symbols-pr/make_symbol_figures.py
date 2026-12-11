"""Figures: symbol cartograms of longitude/latitude input, as given (projection=None) and with the default."""

import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from carto_flow import create_symbol_cartogram
from carto_flow.data import load_world

warnings.filterwarnings("ignore")
HERE = Path(__file__).parent
world = load_world()
europe = world[(world.continent == "Europe") & (world.name != "Russia") & (world.name != "France")]
rows = [("Europe, packing", europe, {}), ("Europe, tiles", europe, {"layout": "tiles"}), ("World, packing", world, {})]
fig, axes = plt.subplots(len(rows), 2, figsize=(13, 15))
for row, (name, gdf, kwargs) in enumerate(rows):
    for column, (label, extra) in enumerate([("before (projection=None)", {"projection": None}), ("default", {})]):
        result = create_symbol_cartogram(gdf, "pop_est", show_progress=False, **kwargs, **extra)
        ax = axes[row, column]
        result.plot(ax=ax, legend=False, **extra)
        used = result.projection
        used = used if used is None or isinstance(used, str) else used.name.split(" centered")[0]
        ax.set_title(f"{name}: {label}\ncomputed in: {used}", fontsize=11)
        ax.set_axis_off()
fig.tight_layout()
fig.savefig(HERE / "fig_symbols.png", dpi=80)
