"""Panels of the tile and symbol size rule, before and after the change that makes the tile independent of
size_normalization (tile_scale 1.5 after; the same tile area as tile_size of sqrt(1.5) times the default before; run in each checkout: uv run python fig_sizerule.py before|after; then 'combine').
"""
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import figures as F  # noqa: E402

from carto_flow.symbol_cartogram import TileLayout  # noqa: E402

warnings.filterwarnings("ignore")
ROWS = [
    ("states, size = Population, size_normalization=total", "states", dict(size="Population", size_normalization="total"), None),
    ("states, size = Population, max, tile_scale 1.5", "states", dict(size="Population", size_normalization="max"), 1.5),
    ("states, size = Population, total, tile_scale 1.5", "states", dict(size="Population", size_normalization="total"), 1.5),
]


def panels(tag):
    for k, (name, case, kw, factor) in enumerate(ROWS):
        data = F.H.load(case)
        base = F.run(data, TileLayout(), size="Population").layout_result.metrics.algorithm.tile_size
        if factor is None:
            layout = TileLayout()
        elif "tile_scale" in TileLayout.__init__.__globals__["TileLayoutOptions"].__dataclass_fields__:
            layout = TileLayout(tile_scale=factor)
        else:  # before the change: the option was a length; the same area is a length of sqrt(factor)
            layout = TileLayout(tile_size=base * factor**0.5)
        r = F.run(data, layout, **kw)
        fig, ax = plt.subplots(figsize=(5.5, 4.2))
        F.draw(ax, data, r, f"{name}\n{tag}: tile size {r.layout_result.metrics.algorithm.tile_size:.0f}")
        F.frame([ax], data, [r], pad=0.05)
        # limits shared by before and after: fixed from the largest tile size case
        fig.tight_layout()
        fig.savefig(HERE / f"_panel_{tag}_{k}.png", dpi=80)
        plt.close(fig)


def combine():
    fig, axes = plt.subplots(len(ROWS), 2, figsize=(11, 4.4 * len(ROWS)))
    for k in range(len(ROWS)):
        for j, tag in enumerate(["before", "after"]):
            axes[k, j].imshow(plt.imread(HERE / f"_panel_{tag}_{k}.png"))
            axes[k, j].axis("off")
    fig.tight_layout()
    fig.savefig(HERE / "fig_sizerule.png", dpi=80)
    for f in HERE.glob("_panel_*.png"):
        f.unlink()


if __name__ == "__main__":
    for a in sys.argv[1:]:
        combine() if a == "combine" else panels(a)
