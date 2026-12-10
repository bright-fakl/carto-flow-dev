"""Figure and checks for the tile save/load PR.

Run with the carto-flow checkout of the branch to check on the path:
    PYTHONPATH=<carto-flow>/src python make_figures.py
Writes fig_<branch>.png and checks.txt next to this script.
"""
import sys
import tempfile
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from carto_flow.data import load_us_states
from carto_flow.symbol_cartogram import SymbolCartogram, TileLayout, create_symbol_cartogram

warnings.simplefilter("ignore")
HERE = Path(__file__).resolve().parent

gdf = load_us_states()
gdf = gdf[~gdf["postal"].isin(["AK", "HI"])].set_index("postal")
gdf["size"] = 1.0

fig, axes = plt.subplots(2, 3, figsize=(15, 7))
lines = []
for row, tiling in zip(axes, ["hexagon", "triangle"]):
    computed = create_symbol_cartogram(gdf, layout=TileLayout(tiling=tiling), show_progress=False)
    computed.plot_tiling(ax=row[0], show_allowed=True)
    row[0].set_title(f"{tiling}: computed")
    path = Path(tempfile.mkdtemp()) / "c.json"
    computed.save(path)
    lines.append(f"{tiling}: file {path.stat().st_size / 1000:.0f} kB")
    for ax, title in zip(row[1:], ["loaded", "loaded, then exported and applied"]):
        ax.set_axis_off()
        try:
            loaded = SymbolCartogram.load(path)
            if title != "loaded":
                loaded = loaded.apply_tilegram(loaded.to_tilegram())
            loaded.plot_tiling(ax=ax, show_allowed=True)
            ax.set_title(f"{tiling}: {title}")
            lines.append(f"{tiling}: {title}: ok, same metrics: {loaded.layout_result.metrics == computed.layout_result.metrics}")
        except Exception as error:
            ax.set_title(f"{tiling}: {title}")
            ax.text(0.5, 0.5, f"{type(error).__name__}:\n{str(error)[:60]}", ha="center", va="center", wrap=True)
            lines.append(f"{tiling}: {title}: {type(error).__name__}: {str(error)[:100]}")
fig.tight_layout()
name = sys.argv[1]
fig.savefig(HERE / f"fig_{name}.png", dpi=110)
with (HERE / "checks.txt").open("a") as f:
    f.write(f"# {name}\n" + "\n".join(lines) + "\n")
