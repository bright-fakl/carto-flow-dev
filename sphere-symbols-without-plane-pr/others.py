"""What flow, Voronoi and compaction on the sphere make of boxes given by their corners. Run after pole.py."""

import warnings

import geopandas as gpd
import numpy as np
import shapely

from carto_flow._map import SPHERE, read
from carto_flow.compaction import compact_coverage
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.voronoi_cartogram import create_voronoi_cartogram
from pole import frame, rows


def describe(label, gdf):
    m = read(gdf, SPHERE)
    union = shapely.union_all(m and __import__("carto_flow._map", fromlist=["view"]).view(m))
    holes = shapely.get_parts(union)
    inner = [shapely.Polygon(r) for p in holes for r in p.interiors]
    lat = lambda g: np.cos(np.radians(g.centroid.y))
    area = sum(g.area * lat(g) for g in inner) * 111.2**2
    print(f"{label}: regions {len(gdf)}; holes in the union {len(inner)}, about {area / 1e6:.1f} million km2")


for lat, width in ((60, 45), (60, 10)):
    boxes, _ = rows(lat, width, "twice as wide", 10)
    for label, shapes in (("corners only", boxes), ("points every 1 deg", list(shapely.segmentize(boxes, 1.0)))):
        gdf = frame(shapes).assign(v=1.0)
        print(f"--- {width} degree boxes at {lat}, {label}")
        describe("  map as every sphere method reads it", gdf)
        for name, run in (
            ("flow", lambda g: create_flow_cartogram(g, "v", projection="sphere", options=MorphOptions(n_iter=2, show_progress=False))),
            ("voronoi", lambda g: create_voronoi_cartogram(g, projection="sphere")),
            ("compaction", lambda g: compact_coverage(g, projection="sphere")),
        ):
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                try:
                    run(gdf)
                    outcome = "runs"
                except Exception as error:
                    outcome = f"{type(error).__name__}: {str(error)[:150]}"
            print(f"   {name}: {outcome}; warnings: {[str(w.message)[:140] for w in caught][:3]}")
