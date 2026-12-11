"""Figure of the report. Run from a carto-flow checkout of the fix: uv run python make_figures.py."""

import importlib.util
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from carto_flow import create_symbol_cartogram, plot_globe
from carto_flow.data import load_world
from carto_flow.geo_utils import equal_area_crs

warnings.filterwarnings("ignore")


def plot_globe_before():
    """plot_globe of the base commit, loaded next to the one of the checkout."""
    source = subprocess.check_output(["git", "show", "6906edc:src/carto_flow/globe.py"])
    path = Path(tempfile.mkdtemp()) / "globe_before.py"
    path.write_bytes(source)
    spec = importlib.util.spec_from_file_location("carto_flow._globe_before", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.plot_globe


world = load_world()
africa = world[world.continent == "Africa"].reset_index(drop=True)
symbols = create_symbol_cartogram(africa.to_crs(equal_area_crs("laea", data=africa)), "pop_est")

fig, axes = plt.subplots(2, 2, figsize=(12, 12))
for column, (title, draw) in enumerate([("before", plot_globe_before()), ("after", plot_globe)]):
    for row, zoom in enumerate([None, 0.3]):
        ax = axes[row, column]
        base = draw(world, "#dddddd", view=(18, 3), ax=ax)
        draw(symbols, "pop_est", ax=base.ax, legend=False)
        if zoom:
            ax.set_xlim(-zoom, zoom)
            ax.set_ylim(-zoom, zoom)
        ax.set_title(title if not zoom else f"{title}, center enlarged")
fig.tight_layout()
fig.savefig(Path(__file__).parent / "fig_layers.png", dpi=110)
