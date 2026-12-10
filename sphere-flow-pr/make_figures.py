"""Figures and numbers of the page. Run from a carto-flow checkout: uv run python make_figures.py."""

import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyproj
import shapely

from carto_flow.data import load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.geo_utils import equal_area_crs, geodesic_area, to_lonlat

warnings.filterwarnings("ignore")
OUT = Path(__file__).parent

world = load_world(max_segment_length=2.0)
area = np.array(geodesic_area(world.geometry))
world["syn"] = area * 2 ** np.random.default_rng(0).uniform(-1, 1, len(world))
no_antarctica = world[world.name != "Antarctica"].reset_index(drop=True)


def run(gdf, column, mode, grid):
    if mode == "planar":
        frame = gdf.to_crs(equal_area_crs())
        options = MorphOptions(grid=grid, show_progress=False)
    else:
        frame = gdf
        options = MorphOptions(domain="sphere", grid=grid, show_progress=False)
    return create_flow_cartogram(frame, column, options=options)


def lonlat(gdf, result, mode):
    """Longitude/latitude output and the error on the earth of every region (None if it has no inverse)."""
    try:
        out = result.to_geodataframe()
        if mode == "planar":
            out = to_lonlat(out)
    except ValueError:
        return None, None
    a = np.array(geodesic_area(out.geometry))
    target = a.sum() * gdf[result._value_column].to_numpy() / gdf[result._value_column].sum()
    floor = 1e-3 * target.mean()  # the floor of the library for targets that are too small to resolve
    return out, np.maximum(a, floor) / np.maximum(target, floor)


print("| input | variable | domain | grid | status | iterations | seconds | mean % | median % | max % | "
      "mean on the earth % |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
results = {}
create_flow_cartogram(no_antarctica.to_crs(equal_area_crs()), "syn", options=MorphOptions(show_progress=False))
for label, gdf in [("world", world), ("without Antarctica", no_antarctica)]:
    for column in ["pop_est", "syn"]:
        for grid in [256, 512]:
            for mode in ["planar", "sphere"]:
                r = run(gdf, column, mode, grid)
                e = r.get_errors()
                out, ratio = lonlat(gdf, r, mode)
                earth = "no inverse" if ratio is None else f"{(2 ** np.mean(np.abs(np.log2(ratio))) - 1) * 100:.3g}"
                print(f"| {label} | {column} | {mode} | {grid} | {r.status.value} | {r.niterations} | {r.duration:.1f} | "
                      f"{e.mean_error_pct:.3g} | {np.median(np.abs(e.errors_pct)):.3g} | {e.max_error_pct:.3g} | {earth} |",
                      flush=True)
                results[label, column, grid, mode] = r

# --- before / after in the equal-area plane
for column, name in [("pop_est", "population"), ("syn", "synthetic variable")]:
    for label, file in [("without Antarctica", column), ("world", f"{column}_antarctica")]:
        fig, axes = plt.subplots(1, 3, figsize=(18, 3.6))
        axes[0].set_title("input (equal-area cylindrical)")
        gdf = world if label == "world" else no_antarctica
        gdf.to_crs(equal_area_crs()).plot(ax=axes[0], color="#bbb", edgecolor="k", linewidth=0.2)
        for ax, mode in zip(axes[1:], ["planar", "sphere"], strict=True):
            r = results[label, column, 512, mode]
            frame = r._computed_geodataframe()
            frame["e"] = np.clip(np.log2(1 + r.get_errors().errors_pct / 100), -0.5, 0.5)
            frame.plot(column="e", cmap="RdBu_r", vmin=-0.5, vmax=0.5, ax=ax, edgecolor="k", linewidth=0.2)
            ax.set_title(f"{mode}, mean error {r.get_errors().mean_error_pct:.3g} %")
        for ax in axes:
            ax.set_aspect("equal")
            ax.set_axis_off()
        fig.suptitle(f"World, {name}, grid 512; color = log2(area / target) of the signed error")
        fig.tight_layout()
        fig.savefig(OUT / f"fig_{file}.png", dpi=110)
        plt.close(fig)

# --- globes and Equal Earth
def visible_disk(lon, lat):
    angle = np.linspace(0, 2 * np.pi, 721)
    radius = 0.995 * 6371000 * np.pi / 2
    aeqd = pyproj.CRS(f"+proj=aeqd +lon_0={lon} +lat_0={lat} +ellps=WGS84")
    disk = shapely.Polygon(np.column_stack([radius * np.cos(angle), radius * np.sin(angle)]))
    return to_lonlat(disk, aeqd, densify=100_000)


centers = [(20, 15), (180, 0), (-100, 30), (0, -75)]
for column in ["pop_est", "syn"]:
    r = results["world", column, 512, "sphere"]
    morphed = r.to_geodataframe()
    morphed.geometry = shapely.make_valid(morphed.geometry.values)
    fig, axes = plt.subplots(2, 4, figsize=(16, 8.4))
    for row, (frame, title) in enumerate([(world, "input"), (morphed, "sphere cartogram")]):
        for ax, (lon, lat) in zip(axes[row], centers, strict=True):
            part = frame.geometry.intersection(visible_disk(lon, lat))
            part = part[~part.is_empty]
            part.to_crs(f"+proj=ortho +lon_0={lon} +lat_0={lat} +ellps=WGS84").plot(
                ax=ax, color=[f"C{i % 10}" for i in part.index], edgecolor="k", linewidth=0.15
            )
            ax.set_title(f"{title}, center {lon}, {lat}")
            ax.set_aspect("equal")
            ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(OUT / f"fig_globes_{column}.png", dpi=100)
    plt.close(fig)

fig, axes = plt.subplots(2, 2, figsize=(16, 8.4))
for row, column in enumerate(["pop_est", "syn"]):
    morphed = results["world", column, 512, "sphere"].to_geodataframe()
    for ax, frame, title in [(axes[row, 0], world, "input"), (axes[row, 1], morphed, f"sphere, {column}")]:
        frame.to_crs("EPSG:8857").plot(ax=ax, color=[f"C{i % 10}" for i in frame.index], edgecolor="k", linewidth=0.15)
        ax.set_title(title)
        ax.set_aspect("equal")
        ax.set_axis_off()
fig.tight_layout()
fig.savefig(OUT / "fig_equal_earth.png", dpi=100)
