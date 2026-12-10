"""Figure and checks for the tilegram format PR.

Run once with each checkout on the path, the base branch first:
    PYTHONPATH=<carto-flow>/src python make_figures.py before
    PYTHONPATH=<carto-flow>/src python make_figures.py after
Writes fig_<name>.png and appends to checks.txt next to this script.
"""
import json
import sys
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
computed = create_symbol_cartogram(gdf, layout=TileLayout(tiling="hexagon"), show_progress=False)
document = json.loads(json.dumps(computed.to_tilegram()))
loaded = SymbolCartogram.from_tilegram(document)
applied = computed.apply_tilegram(document)

fig, axes = plt.subplots(1, 3, figsize=(18, 4.5))
for ax, cartogram, title in zip(axes, [computed, applied, loaded], ["computed", "apply_tilegram", "from_tilegram"]):
    cartogram.plot(ax=ax, label=list(gdf.index[cartogram.symbols["original_index"]]), label_fontsize=6, edgecolor="white")
    ax.set_title(title)
fig.tight_layout()
name = sys.argv[1]
fig.savefig(HERE / f"fig_{name}.png", dpi=90)
region = document["regions"][0]
with (HERE / "checks.txt").open("a") as f:
    f.write(f"# {name}\n")
    f.write(f"document keys: {sorted(document)}\n")
    f.write(f"lattice keys: {sorted(document['lattice'])}\n")
    f.write(f"first region keys: {sorted(region)}\n")
    f.write(f"size: {len(json.dumps(document)) / 1000:.0f} kB\n")
    a, b = computed.symbols.geometry.area.mean(), loaded.symbols.geometry.area.mean()
    f.write(f"mean symbol area, from_tilegram / computed: {b / a:.3f}\n")
