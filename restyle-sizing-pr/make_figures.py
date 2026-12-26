"""Figure for the page: a computed cartogram, loaded from its tilegram, and loaded with size settings."""

import matplotlib.pyplot as plt

from carto_flow.data import load_us_census
from carto_flow.symbol_cartogram import SymbolCartogram, TileLayout, create_symbol_cartogram

states = load_us_census(population=True)
states = states[~states["State Name"].isin(["Alaska", "Hawaii", "Puerto Rico"])].set_index("State Name")

computed = create_symbol_cartogram(states, "Population", layout=TileLayout(spacing=0.05), show_progress=False)
document = computed.to_tilegram(properties=["Population"])
today = SymbolCartogram.from_tilegram(document)
sized = SymbolCartogram.from_tilegram(document, size="Population", spacing=0.05)
restyled = sized.restyle(size_scale="linear", spacing=0.2)

panels = {
    "computed": computed,
    "loaded without settings": today,
    'loaded with size="Population", spacing=0.05': sized,
    'then restyle(size_scale="linear", spacing=0.2)': restyled,
}
fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
for ax, (title, cartogram) in zip(axes.flat, panels.items(), strict=True):
    cartogram.plot(ax=ax, facecolor="steelblue")
    ax.set_title(title)
    ax.set_axis_off()
fig.savefig("restyle_sizing.png", dpi=110)
