"""Figures of the page. Run from a carto-flow checkout: uv run python make_figures.py."""

import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from carto_flow import (
    MorphOptions,
    compact_coverage,
    create_flow_cartogram,
    create_symbol_cartogram,
    partition_geometries,
    plot_globe,
)
from carto_flow.data import load_world
from carto_flow.geo_utils import equal_area_crs
from carto_flow.noncontiguous_cartogram import create_noncontiguous_cartogram
from carto_flow.proportional_cartogram import generate_dot_density
from carto_flow.voronoi_cartogram import create_voronoi_cartogram

warnings.filterwarnings("ignore")
OUT = Path(__file__).parent
world = load_world(max_segment_length=2.0)
africa = world[world.continent == "Africa"].reset_index(drop=True)
africa_laea = africa.to_crs(equal_area_crs("laea", lon_0=20))
sphere = create_flow_cartogram(world, "pop_est", options=MorphOptions(domain="sphere", grid=512, show_progress=False))


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=100)
    plt.close(fig)


fig, axes = plt.subplots(2, 4, figsize=(16, 8.4))
for column, view, ax in zip(range(4), [(20, 10), (180, 0), (-90, 30), (0, -80)], axes.T, strict=True):
    plot_globe(world, "continent", view=view, ax=ax[0], legend=False)
    plot_globe(sphere, "continent", view=view, ax=ax[1], legend=False)
    ax[0].set_title(f"input, view {view}")
    ax[1].set_title("flow cartogram on the sphere")
save(fig, "fig_flow.png")

fig, axes = plt.subplots(1, 4, figsize=(18, 4.6))
noncontiguous = create_noncontiguous_cartogram(world, "pop_est", local_equal_area=True)
plot_globe(world, "#dddddd", view=(100, 30), ax=axes[0])
plot_globe(noncontiguous, "continent", ax=axes[0], legend=False)
axes[0].set_title("noncontiguous over the input")
parts = partition_geometries(world.assign(share=0.4), "share", local_equal_area=True)
plot_globe(world, "#dddddd", view=(-100, 40), ax=axes[1])
plot_globe(parts.set_geometry("geometry_share"), "#44709d", ax=axes[1])
axes[1].set_title("partitions, share 0.4")
dots = generate_dot_density(world, "pop_est", n_dots=2000, local_equal_area=True, seed=0)
plot_globe(world, "#dddddd", view=(100, 30), ax=axes[2])
plot_globe(dots, "crimson", ax=axes[2], markersize=1)
axes[2].set_title("dot density")
no_antarctica = world[world.name != "Antarctica"]
voronoi = create_voronoi_cartogram(no_antarctica.to_crs(equal_area_crs()), weights="pop_est")
plot_globe(voronoi, "continent", view=(100, 30), ax=axes[3], legend=False)
axes[3].set_title("Voronoi, whole earth")
save(fig, "fig_world_types.png")

fig, axes = plt.subplots(1, 4, figsize=(18, 4.6))
plot_globe(create_voronoi_cartogram(africa_laea, weights="pop_est"), "pop_est", ax=axes[0], legend=False)
axes[0].set_title("Voronoi")
plot_globe(create_symbol_cartogram(africa_laea, "pop_est"), "pop_est", ax=axes[1], legend=False)
axes[1].set_title("symbols")
plot_globe(create_symbol_cartogram(africa_laea, "pop_est", layout="tiles"), "pop_est", ax=axes[2], legend=False)
axes[2].set_title("tiles")
plot_globe(compact_coverage(africa_laea), "continent", ax=axes[3], legend=False)
axes[3].set_title("compaction")
save(fig, "fig_continent_types.png")

fig, axes = plt.subplots(1, 3, figsize=(17, 5.5))
plot_globe(sphere, "pop_est", view=(60, 25), norm="log", ax=axes[0])
axes[0].set_title("data fill, log scale")
plot_globe(world, "continent", view=(20, 60), ax=axes[1])
axes[1].set_title("categories with a legend")
plot_globe(world, "continent", view=(20, 10), ax=axes[2], style="dark", legend=False)
axes[2].set_title('style="dark"')
save(fig, "fig_styles.png")
