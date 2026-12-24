"""Run the sphere cases with the carto-flow on PYTHONPATH: python run.py out.pkl"""

import os
import pickle
import resource
import sys
import time
import warnings

import geopandas as gpd
import numpy as np
import shapely

from carto_flow.data import load_world
from carto_flow.symbol_cartogram import TileLayout, create_symbol_cartogram

warnings.simplefilter("ignore")


def frame(boxes):
    return gpd.GeoDataFrame(
        {"name": [f"r{i}" for i in range(len(boxes))], "value": 1.0 + np.arange(len(boxes)) % 4},
        geometry=list(shapely.segmentize(boxes, 1.0)),
        crs="EPSG:4326",
    )


def world():
    w = load_world()
    return w.assign(value=w["pop_est"])


def polar():
    """Sectors around the north pole in two rings, and one region around the south pole."""
    boxes = [shapely.box(x, 62, x + 45, 76) for x in range(-180, 180, 45)]
    boxes += [shapely.box(x, 76, x + 90, 90) for x in range(-180, 180, 90)]
    return frame(boxes + [shapely.segmentize(shapely.box(-180, -90, 180, -65), 10.0)])


def across_180():
    """A block of 4 x 3 regions across longitude 180."""
    west = [150, 165, -180, -165]
    return frame([shapely.box(x, y, x + 15, y + 12) for y in (30, 42, 54) for x in west])


def us():
    from carto_flow.data import load_us_census

    d = load_us_census(population=True).to_crs(4326)
    return d.assign(value=d["Population"], name=d["State Name"])


def points():
    xy = [(-0.1, 51.5), (2.3, 48.9), (13.4, 52.5), (37.6, 55.8), (139.7, 35.7), (116.4, 39.9), (-74.0, 40.7),
          (-118.2, 34.1), (-46.6, -23.5), (31.2, 30.0), (77.2, 28.6), (151.2, -33.9), (174.8, -36.8), (-157.8, 21.3)]
    return gpd.GeoDataFrame(
        {"name": [f"p{i}" for i in range(len(xy))], "value": 1.0 + np.arange(len(xy)) % 3},
        geometry=gpd.points_from_xy(*np.array(xy).T),
        crs="EPSG:4326",
    )


def cases():
    states = us()
    morph = TileLayout(pre_morph=True, tile_scale=2.0)
    yield "us", "tiles_premorph", states, {"layout": morph}
    counted = states.assign(n=np.maximum(1, np.round(states["value"] / 1e6)).astype(int))
    yield "us", "tiles_count_premorph", counted, {"tile_count": "n", "layout": TileLayout(pre_morph=True)}
    earth = shapely.box(-180, -90, 180, 90)
    for layout in ("packing", "tiles"):
        yield "points", layout, points(), {"size": "value", "layout": layout, "boundary": earth}
        if layout == "tiles":
            for kind in ("cell", "disk"):
                yield "points", f"tiles_{kind}", points(), {"size": "value", "layout": layout, "boundary": earth, "point_shapes": kind}
    for name, data in (("world", world()), ("polar", polar()), ("across_180", across_180())):
        scale = 1.0
        yield name, "packing", data, {"size": "value", "layout": "packing"}
        yield name, "centroid", data, {"size": "value", "layout": "centroid"}
        yield name, "tiles", data, {"layout": TileLayout(tile_scale=scale)}
        counted = data.assign(n=np.maximum(1, np.round(data["value"] / data["value"].sum() * 2.0 * len(data))).astype(int))
        yield name, "tiles_count", counted, {"tile_count": "n", "layout": TileLayout(tile_scale=scale)}


def main():
    out = {}
    # compile the numba kernels before anything is timed
    create_symbol_cartogram(across_180(), layout="tiles", projection="sphere", show_progress=False)
    create_symbol_cartogram(across_180(), tile_count=None, projection="sphere", show_progress=False)
    for name, layout, data, kwargs in cases():
        if name != "points" and float(os.environ.get("SHIFT", "1")) != 1:
            factor = float(os.environ["SHIFT"])
            data = data.set_geometry(data.geometry.map(lambda g: shapely.transform(g, lambda c: c * [1.0, factor])), crs=data.crs)
        start = time.perf_counter()
        try:
            result = create_symbol_cartogram(data, projection="sphere", show_progress=False, **kwargs)
        except Exception as error:
            print(name, layout, "ERROR", str(error)[:200])
            continue
        seconds = time.perf_counter() - start
        lr = result.layout_result
        entry = {
            "seconds": seconds,
            "names": list(data["name"]),
            "geometry": shapely.to_wkb(result.symbols.geometry.values),
            "owner": np.asarray(result.symbols["original_index"]),
            "centers": result.symbols[["_symbol_x", "_symbol_y"]].to_numpy(),
            "adjacency": np.asarray(lr.adjacency),
            "positions": np.asarray(lr.positions),
            "sizes": np.asarray(lr.sizes),
            "base_size": lr.base_size,
        }
        if layout.startswith("tiles"):
            a = lr.metrics.algorithm
            entry["tiles"] = dict(zip(np.asarray(lr.assignments).tolist(), entry["owner"].tolist(), strict=True))
            entry["metrics"] = {
                k: getattr(a, k)
                for k in ("n_tiles", "n_parts", "regions_correct", "regions_total", "n_split_groups", "n_stray_tiles", "n_land_holes")
            }
        out[name, layout] = entry
        print(name, layout, round(seconds, 1), "peak", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024), flush=True)
    out["peak_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print("peak MB", out["peak_mb"])
    pickle.dump(out, open(sys.argv[1], "wb"))


if __name__ == "__main__":
    main()
