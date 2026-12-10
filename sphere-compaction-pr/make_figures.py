"""Figures of the report. Run from a carto-flow checkout: uv run python make_figures.py."""

import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from carto_flow import compact_coverage, plot_globe
from carto_flow.data import load_world

warnings.filterwarnings("ignore")
OUT = Path(__file__).parent
world = load_world()
result = compact_coverage(world, 0.5, local_equal_area=True)
views = [(20, 10), (90, 40), (180, 60), (-80, 10)]
fig, axes = plt.subplots(2, 4, figsize=(20, 10.5))
for column, view in enumerate(views):
    for row, (title, data) in enumerate([("input", world), ("local_equal_area=True", result)]):
        plot_globe(data, "#44709d", view=view, ax=axes[row, column])
        axes[row, column].set_title(f"{title}, view={view}")
fig.tight_layout()
fig.savefig(OUT / "fig_before_after.png", dpi=80)
