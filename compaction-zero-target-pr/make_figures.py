"""US states: one state with target value 0 (before: ValueError), and point rows carried along."""
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from shapely.geometry import Polygon

from carto_flow import compact_coverage, data

HERE = Path(__file__).parent
s = data.load_us_census(population=True).reset_index(drop=True)
name = next(c for c in s.columns if "State" in c and "Abbr" not in c)
s["v"] = s.geometry.area
fig, axes = plt.subplots(3, 2, figsize=(14, 13))


def draw(ax, g, mark, title):
    solid = g[g.area > 0]
    solid.plot(ax=ax, color="#d9d9d9", edgecolor="black", linewidth=0.4)
    for i in mark:
        geom = g.geometry.iloc[i]
        if geom.area > 0:
            g.iloc[[i]].plot(ax=ax, color="red", edgecolor="red")
        else:
            ax.plot(*geom.exterior.coords[0], "o", color="red", ms=6)
    ax.set_title(title)
    ax.set_aspect("equal")
    ax.axis("off")


for row, state in enumerate(["Wyoming", "Texas"]):
    z = int(np.flatnonzero(s[name] == state)[0])
    t = s.copy()
    t.loc[z, "v"] = 0.0
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        out = compact_coverage(t, target_areas="v").geometries
    want = t.v / t.v.sum() * s.area.sum()
    miss = np.abs(np.delete(out.area.to_numpy() / want.to_numpy(), z) - 1) * 100
    share = out.area.iloc[z] / s.area.mean()
    print(state, share, miss.max(), [str(w.message) for w in caught])
    draw(axes[row, 0], s, [z], f"input; {state} gets the value 0")
    draw(axes[row, 1], out, [z], f"{state}: {share:.1%} of the mean state; others off by at most {miss.max():.1f} %")

# points: the representative point of five states, added as extra rows
chosen = ["Washington", "Florida", "Maine", "Kansas", "Michigan"]
pts = [s.geometry.iloc[int(np.flatnonzero(s[name] == c)[0])].representative_point() for c in chosen]
extra = gpd.GeoDataFrame({"v": [0.0] * len(pts)}, geometry=[Polygon([(p.x, p.y)] * 4) for p in pts], crs=s.crs)
t = gpd.GeoDataFrame(pd.concat([s[["v", "geometry"]], extra], ignore_index=True), crs=s.crs)
out = compact_coverage(t, strength=0.8, coast_weight=0.0).geometries
mark = range(len(s), len(t))
draw(axes[2, 0], t, mark, "input with 5 point rows")
draw(axes[2, 1], out, mark, "strength 0.8, coast_weight 0: the points follow")
fig.tight_layout()
fig.savefig(HERE / "fig_compaction.png", dpi=110)
