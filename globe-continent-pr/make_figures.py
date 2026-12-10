"""Figure of the report. Run from a carto-flow checkout: uv run python make_figures.py."""

import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from carto_flow import create_symbol_cartogram, plot_globe
from carto_flow.data import load_world
from carto_flow.geo_utils import equal_area_crs

warnings.filterwarnings("ignore")
world = load_world()
continents = ["Africa", "Asia", "Europe", "North America", "South America", "Oceania"]
fig, axes = plt.subplots(2, 6, figsize=(24, 8.4))
for column, name in enumerate(continents):
    data = world[world.continent == name].reset_index(drop=True)
    projected = data.to_crs(equal_area_crs("laea", data=data))
    plot_globe(projected, "#44709d", ax=axes[0, column])
    plot_globe(create_symbol_cartogram(projected, "pop_est"), "pop_est", ax=axes[1, column], legend=False)
    axes[0, column].set_title(name)
    axes[1, column].set_title("symbols")
fig.tight_layout()
fig.savefig(Path(__file__).parent / "fig_continents.png", dpi=80)
