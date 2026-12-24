"""The inputs of the figures and tables. Run on the branch: python inputs.py OUT_DIR"""

import sys
import warnings

import geopandas as gpd
import numpy as np
import shapely
from shapely.geometry import box

from carto_flow.data import load_us_census, load_world
from carto_flow.flow_cartogram._regions import SphereRegions
from carto_flow.geo_utils.plane import from_plane, to_plane

warnings.simplefilter("ignore")
out = sys.argv[1]
world = load_world()
world = world[(world.pop_est > 0) & (world.gdp_md_est > 0)].reset_index(drop=True)
world = world[["name", "continent", "pop_est", "gdp_md_est", "geometry"]]
world.to_pickle(f"{out}/world.pkl")
load_us_census(population=True).to_pickle(f"{out}/states.pkl")

# the world turned by 60 degrees about the axis through longitude 0 on the equator: Europe and Asia cross the pole
angle = np.radians(60)
turn = np.array([[1, 0, 0], [0, np.cos(angle), -np.sin(angle)], [0, np.sin(angle), np.cos(angle)]])
regions = SphereRegions.from_plane(list(to_plane(world).geometry))
regions.coords = regions.coords @ turn.T
turned = world.set_geometry(gpd.GeoSeries(from_plane(regions.geometries(), shortest=True), crs=4326))
turned["geometry"] = shapely.make_valid(turned.geometry.values)
turned.to_pickle(f"{out}/turned.pkl")

# a triangle with corners at 60 degrees north, closed along longitude 180 and the pole, and a block south of it
triangle = shapely.Polygon([(-180, 60), (-120, 60), (0, 60), (120, 60), (180, 60), (180, 90), (-180, 90)])
corners = shapely.Polygon([(0, 60), (120, 60), (180, 73.9), (180, 90), (-180, 90), (-180, 73.9), (-120, 60)])
gpd.GeoDataFrame(
    {"value": [3.0, 1.0]}, geometry=[corners, shapely.segmentize(box(-60, -60, 60, 0), 1.0)], crs=4326
).to_pickle(f"{out}/triangle.pkl")
