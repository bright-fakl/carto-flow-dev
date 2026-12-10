"""US states with the population of Texas set to 0: before this change a ValueError, after it a point for Texas."""
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from carto_flow import data
from carto_flow.voronoi_cartogram import create_voronoi_cartogram

warnings.filterwarnings("ignore")
HERE = Path(__file__).parent
s = data.load_us_census(population=True).reset_index(drop=True)
name = next(c for c in s.columns if "State" in c and "Abbr" not in c)
z = int(np.flatnonzero(s[name] == "Texas")[0])
s.loc[z, "Population"] = 0
colors = np.arange(len(s)) % 20
fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))
s.plot(column=colors, cmap="tab20", ax=axes[0], edgecolor="white", linewidth=0.5)
s.iloc[[z]].plot(ax=axes[0], color="none", edgecolor="black", linewidth=2)
axes[0].set_title("input (outlined: Texas, value 0)")
for ax, premorph in zip(axes[1:], (False, True)):
    r = create_voronoi_cartogram(s, weights="Population", premorph=premorph)
    out = r.to_geodataframe()
    out.plot(column=colors, cmap="tab20", ax=ax, edgecolor="white", linewidth=0.5)
    ax.plot(*r.cells[z].exterior.coords[0], "kx", ms=10, mew=2)
    err = np.abs(np.delete(r.area_errors, z))
    ax.set_title(f"premorph={premorph}: Texas area {r.cells[z].area:.0f} (x), others' mean error {err.mean():.3f} %")
    print(premorph, r.cells[z].area, err.mean(), err.max())
for ax in axes:
    ax.set_aspect("equal"); ax.axis("off")
fig.tight_layout()
fig.savefig(HERE / "fig_texas.png", dpi=130)
