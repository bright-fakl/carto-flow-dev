"""Flat and sphere symbol layouts compared on regions that a flat equal-area projection barely distorts."""
import sys, warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from carto_flow import create_symbol_cartogram
from carto_flow.data import load_us_census, load_world
from carto_flow.symbol_cartogram.layouts.packing import PackingLayout

HERE = Path(sys.argv[1])
warnings.simplefilter("ignore")
world = load_world()
states = load_us_census(population=True, contiguous_only=True)
popcol = [c for c in states.columns if c.lower().startswith("pop")][0]


def continent(name, lon, lat):
    g = world[world["continent"] == name].reset_index(drop=True)
    return g, "pop_est", f"+proj=laea +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m"


DATA = {
    "US states": (states, popcol, "EPSG:9311", "ESRI:102003"),
    "Africa": (*continent("Africa", 20, 2), "ESRI:102022"),
    "South America": (*continent("South America", -60, -20), "ESRI:102033"),
}
LAYOUTS = {
    "packing, compactness=0": lambda: PackingLayout(compactness=0),
    "packing, default": lambda: "packing",
    "dorling()": lambda: PackingLayout.dorling(),
    "centroid": lambda: "centroid",
}


def run(gdf, col, layout, crs, **kw):
    r = create_symbol_cartogram(gdf, col, layout=layout, show_progress=False, **kw)
    f = r.to_geodataframe()
    if f.crs is None:
        raise ValueError("no crs")
    f = f.to_crs(crs)
    xy = np.c_[f.geometry.centroid.x, f.geometry.centroid.y]
    return f, xy, np.sqrt(f.geometry.area.to_numpy() / np.pi), r


def touching(xy, rad):
    d = np.linalg.norm(xy[:, None] - xy[None], axis=2)
    i, j = np.triu_indices(len(xy), 1)
    m = d[i, j] < 1.05 * (rad[i] + rad[j])
    return set(zip(i[m], j[m]))


def shared(a, b):
    return len(a & b) / max(len(a | b), 1)


print("| region | layout | sphere vs flat: median / largest | flat vs flat: median / largest | touching pairs shared: sphere / flat | size ratio |")
print("|---|---|---|---|---|---|")
for k, (name, (gdf, col, crs, other)) in enumerate(DATA.items()):
    fig, axes = plt.subplots(len(LAYOUTS), 3, figsize=(12, 4 * len(LAYOUTS)))
    base = gdf.to_crs(crs)
    for row, (lname, make) in zip(axes, LAYOUTS.items()):
        fa, xa, ra, _ = run(base, col, make(), crs)
        fb, xb, rb, _ = run(gdf.to_crs(other), col, make(), crs)
        fs, xs, rs, _ = run(gdf, col, make(), crs, projection="sphere")
        unit = 2 * np.median(ra[ra > 0])
        ds, db = np.linalg.norm(xs - xa, axis=1) / unit, np.linalg.norm(xb - xa, axis=1) / unit
        t = touching(xa, ra)
        print(f"| {name} | {lname} | {np.median(ds):.2f} / {ds.max():.2f} | {np.median(db):.2f} / {db.max():.2f} | "
              f"{shared(t, touching(xs, rs)):.0%} / {shared(t, touching(xb, rb)):.0%} | {np.median(rs / ra):.3f} |", flush=True)
        for ax, frame, title in ((row[0], fa, "flat"), (row[1], fs, "sphere")):
            base.boundary.plot(ax=ax, color="#bbbbbb", linewidth=0.4)
            frame.plot(ax=ax, column=base[col].to_numpy(), cmap="viridis", alpha=0.85)
            ax.set_title(f"{lname}: {title}", fontsize=10)
        ax = row[2]
        base.boundary.plot(ax=ax, color="#dddddd", linewidth=0.4)
        fa.boundary.plot(ax=ax, color="black", linewidth=0.8)
        fs.boundary.plot(ax=ax, color="#d62728", linewidth=0.8)
        ax.set_title(f"{lname}: flat (black), sphere (red)", fontsize=10)
        for ax in row:
            ax.set_xlim(row[2].get_xlim()); ax.set_ylim(row[2].get_ylim()); ax.set_aspect("equal"); ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(HERE / f"fig_compare_{k}.png", dpi=90)
    plt.close(fig)
