"""Figures of the page: animation frames with landmarks, displacement coordinates and region outlines.

The frames are rendered twice, from a checkout of the base and of the branch, and then put side by side:

    uv run python make_figures.py render /tmp/before     # in a checkout of the base
    uv run python make_figures.py render /tmp/after      # in a checkout of the branch
    uv run python make_figures.py compose /tmp/before /tmp/after
"""

import inspect
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import LineString, Point

from carto_flow import PlotStyle
from carto_flow.data import load_sample_cities, load_us_census, load_world
from carto_flow.flow_cartogram import CartogramWorkflow, MorphOptions
from carto_flow.flow_cartogram.animation import animate_morph_history
from carto_flow.style import Channel
from carto_flow.voronoi_cartogram import VoronoiOptions, create_voronoi_cartogram
from carto_flow.voronoi_cartogram.animation import animate_voronoi_history

warnings.filterwarnings("ignore")
SIZE, DPI = (5.2, 3.6), 110
RED = PlotStyle.default().copy_with(channels={"edge": Channel(value="#c00000"), "linewidth": Channel(value=2.0)})


def _inputs():
    states = load_us_census(population=True)
    states = states[~states["State Name"].isin(["Alaska", "Hawaii", "Puerto Rico"])].to_crs(5070)
    states = states.reset_index(drop=True)
    x0, y0, x1, y1 = states.total_bounds
    cities = load_sample_cities().to_crs(states.crs)
    cities = cities[cities.within(states.union_all())]
    route = LineString([(x0 + (x1 - x0) * f, (y0 + y1) / 2) for f in np.linspace(0.15, 0.85, 60)])
    disc = Point((x0 + x1) / 2, (y0 + y1) / 2).buffer((x1 - x0) * 0.07)
    landmarks = {
        "cities": cities,
        "route": gpd.GeoDataFrame(geometry=[route], crs=states.crs),
        "disc": gpd.GeoDataFrame(geometry=[disc], crs=states.crs),
    }
    grid = np.meshgrid(np.linspace(x0, x1, 30), np.linspace(y0, y1, 18))
    return states, landmarks, grid


def _save(figure, path):
    figure.set_size_inches(*SIZE)
    figure.savefig(path, dpi=DPI, facecolor=figure.get_facecolor())


def _frames(animation, frames, out, name):
    animation._init_draw()
    for i, frame in enumerate(frames):
        animation._func(frame)
        _save(animation._fig, out / f"{name}_{i:02d}.png")
    plt.close(animation._fig)


def _input_panel(regions, landmarks, coords, path, style=None):
    with (style or PlotStyle.default()).rc_context():
        figure, ax = plt.subplots()
        regions.plot(ax=ax, facecolor="none", edgecolor="#555555", linewidth=0.6)
        if coords is not None:
            ax.scatter(*coords, s=4, color="#2c6e9e")
        for frame in (landmarks or {}).values():
            if frame.geom_type.isin(["Point"]).all():
                ax.scatter(frame.geometry.x, frame.geometry.y, s=14, color="#d98200", zorder=3)
            elif frame.geom_type.isin(["LineString"]).all():
                frame.plot(ax=ax, color="#d98200", linewidth=1.2)
            else:
                frame.boundary.plot(ax=ax, color="#d98200", linewidth=1.2)
        ax.set_aspect("equal")
        ax.set_title(path.stem.replace("_", " "))
        _save(figure, path)
    plt.close(figure)


def render(out):
    out.mkdir(parents=True, exist_ok=True)
    states, landmarks, grid = _inputs()
    has_coords = "show_coords" in inspect.signature(animate_morph_history).parameters
    keywords = {"show_coords": True} if has_coords else {}

    # plane, flow
    cartogram = CartogramWorkflow(states, "Population", landmarks=landmarks, coords=grid).morph(
        options=MorphOptions(n_iter=300, snapshot_every=10, show_progress=False)
    )
    n = 20
    animation = animate_morph_history(
        cartogram, duration=1, fps=n, interpolation="linear", facecolor="#dde9d8", **keywords
    )
    _frames(animation, range(n), out, "flow")
    _input_panel(states, landmarks, grid, out / "flow_input.png")
    for name, style in (("default", None), ("custom", RED)):
        _frames(animate_morph_history(cartogram, duration=1, fps=5, style=style), [4], out, f"outline_{name}")
        axes = cartogram.plot(legend=False, style=style).ax
        _save(axes.figure, out / f"static_{name}.png")
        plt.close(axes.figure)

    # sphere, flow
    world = load_world()
    world = world[world["pop_est"] > 0].reset_index(drop=True)
    cities = load_sample_cities()
    route = LineString([(-10, 40), (60, 55), (140, 60), (200, 55)])
    disc = Point(10, 10).buffer(20)
    sets = {
        "cities": cities[cities["pop_max"] > 3e6],
        "route": gpd.GeoDataFrame(geometry=[route], crs=4326),
        "disc": gpd.GeoDataFrame(geometry=[disc], crs=4326),
    }
    lonlat = np.meshgrid(np.linspace(-175, 175, 36), np.linspace(-60, 75, 10))
    sphere = CartogramWorkflow(world, "pop_est", landmarks=sets, coords=lonlat, projection="sphere").morph(
        options=MorphOptions(n_iter=100, snapshot_every=10, show_progress=False)
    )
    for name, projection in (("earth", "auto"), ("globe", "+proj=ortho +lon_0=30 +lat_0=25")):
        animation = animate_morph_history(
            sphere, duration=1, fps=5, projection=projection, facecolor="#dde9d8", **keywords
        )
        _frames(animation, [4], out, f"sphere_{name}")
    plain = gpd.GeoDataFrame(geometry=world.geometry, crs=4326).to_crs(8857)
    moved = {name: frame.to_crs(8857) for name, frame in sets.items() if name == "cities"}
    _input_panel(plain, moved, None, out / "sphere_input.png")

    # Voronoi
    voronoi_sets = {name: landmarks[name] for name in ("cities", "disc")}
    result = create_voronoi_cartogram(
        states,
        weights="Population",
        landmarks=voronoi_sets,
        options=VoronoiOptions(record_history=True, record_cells=True, n_iter=6, show_progress=False),
    )
    last = len(result.history.snapshots) - 1
    for name, style in (("default", None), ("custom", RED)):
        _frames(animate_voronoi_history(result, style=style), [last], out, f"voronoi_{name}")
        axes = result.plot(style=style).ax
        _save(axes.figure, out / f"voronoistatic_{name}.png")
        plt.close(axes.figure)
    _input_panel(states, voronoi_sets, None, out / "voronoi_input.png")
    _placement(states, out)


def _placement(states, out):
    """Landmarks placed into the final cells, for many points spread over the map."""
    x0, y0, x1, y1 = states.total_bounds
    xy = np.random.default_rng(0).uniform((x0, y0), (x1, y1), (900, 2))
    points = gpd.GeoDataFrame(geometry=[Point(p) for p in xy], crs=states.crs)
    points = points[points.within(states.union_all())]
    options = VoronoiOptions(n_iter=15, show_progress=False)
    result = create_voronoi_cartogram(states, weights="Population", landmarks={"points": points}, options=options)
    placed = result.landmarks["points"]
    np.save(out / "placed.npy", np.column_stack([placed.geometry.x, placed.geometry.y]))
    _input_panel(states, {"points": points}, None, out / "placement_input.png")
    cells = gpd.GeoDataFrame(geometry=list(result.cells), crs=states.crs)
    _input_panel(cells, {"points": placed}, None, out / "placement.png")


def _labeled(path, label):
    image = Image.open(path).convert("RGB")
    canvas = Image.new("RGB", (image.width, image.height + 26), "white")
    canvas.paste(image, (0, 26))
    ImageDraw.Draw(canvas).text((8, 5), label, fill="black", font=ImageFont.load_default(size=15))
    return canvas


def _grid(rows):
    """Rows of (path, label) panels as one image."""
    images = [[_labeled(*panel) for panel in row] for row in rows]
    width, height = images[0][0].size
    canvas = Image.new("RGB", (width * len(images[0]), height * len(images)), "white")
    for j, row in enumerate(images):
        for i, image in enumerate(row):
            canvas.paste(image, (i * width, j * height))
    return canvas


def compose(before, after):
    here = Path(__file__).resolve().parent
    frames = [
        _grid(
            [[(after / "flow_input.png", "input"), (before / f"flow_{i:02d}.png", "before"),
              (after / f"flow_{i:02d}.png", "after")]]
        ).convert("P", palette=Image.ADAPTIVE, colors=64)
        for i in range(20)
    ]
    frames[0].save(here / "flow.gif", save_all=True, append_images=frames[1:], duration=[200] * 19 + [2000], loop=0)
    _grid(
        [[(after / "flow_input.png", "input"), (before / "flow_19.png", "before, last frame"),
          (after / "flow_19.png", "after, last frame (show_coords=True)")]]
    ).save(here / "flow.png")
    _grid(
        [
            [(after / f"static_{name}.png", f"{name} style: plot()"),
             (before / f"outline_{name}_00.png", "animation before"),
             (after / f"outline_{name}_00.png", "animation after")]
            for name in ("default", "custom")
        ]
    ).save(here / "outline.png")
    _grid(
        [
            [(after / "sphere_input.png", "input (Equal Earth)"),
             (before / f"sphere_{view}_00.png", f"before, {label}"), (after / f"sphere_{view}_00.png", f"after, {label}")]
            for view, label in (("earth", "Equal Earth"), ("globe", "orthographic"))
        ]
    ).save(here / "sphere.png")
    _grid(
        [
            [(after / "voronoi_input.png", "input"),
             (before / f"voronoi_{name}_00.png", f"before, {name} style"),
             (after / f"voronoi_{name}_00.png", f"after, {name} style"),
             (after / f"voronoistatic_{name}.png", f"plot(), {name} style")]
            for name in ("default", "custom")
        ]
    ).save(here / "voronoi.png")
    moved = np.hypot(*(np.load(after / "placed.npy") - np.load(before / "placed.npy")).T)
    print(f"{len(moved)} points, {(moved > 1).sum()} moved by more than 1 m, largest move {moved.max():.0f} m")
    _grid(
        [[(after / "placement_input.png", "input"), (before / "placement.png", "cells and landmarks, before"),
          (after / "placement.png", "cells and landmarks, after")]]
    ).save(here / "placement.png")


if __name__ == "__main__":
    if sys.argv[1] == "render":
        render(Path(sys.argv[2]))
    else:
        compose(Path(sys.argv[2]), Path(sys.argv[3]))
