"""Shared helpers for the sphere study: sphere constants, spherical polygon area, world data."""

import geopandas as gpd
import numpy as np
import pyproj
import shapely

R = 6371007.181  # authalic radius of WGS84 (m)
SPHERE_LL = pyproj.CRS.from_proj4(f"+proj=longlat +R={R} +no_defs")
GEOD = pyproj.Geod(a=R, b=R)

PROJECTIONS = {
    # name: (proj string, equal-area?)
    "lambert_cea": (f"+proj=cea +R={R} +lon_0=0", True),
    "mollweide": (f"+proj=moll +R={R} +lon_0=0", True),
    "eckert4": (f"+proj=eck4 +R={R} +lon_0=0", True),
    "robinson": (f"+proj=robin +R={R} +lon_0=0", False),
    "plate_carree_deg": (None, False),  # lon/lat degrees used as a plane
}


def load_world(drop_antarctic=True):
    g = gpd.read_parquet("src/carto_flow/data/world.parquet")
    if drop_antarctic:
        g = g[~g.name.isin(["Antarctica", "Fr. S. Antarctic Lands"])].copy()
    g = g.set_crs(SPHERE_LL, allow_override=True)  # read lon/lat as spherical lon/lat
    return g.reset_index(drop=True)


def sph_area(geom):
    """Spherical area (m^2) with geodesic (great-circle) edges between consecutive vertices."""
    a, _ = GEOD.geometry_area_perimeter(shapely.geometry.polygon.orient(geom) if geom.geom_type == "Polygon" else geom)
    return abs(a)


def sph_area_any(geom):
    if geom.geom_type == "MultiPolygon":
        return sum(sph_area(p) for p in geom.geoms)
    return sph_area(geom)


def log2_err(actual, target):
    return np.log2(np.asarray(actual) / np.asarray(target))


def pct(e):
    """log2 error to symmetric percentage magnitude."""
    return (2 ** np.abs(e) - 1) * 100


def seam_pairs(geoms_ll):
    """Indices (into the flat vertex array) of vertex pairs that are the same point on the antimeridian:
    one at lon = -180 and one at lon = +180 with the same latitude."""
    xy = shapely.get_coordinates(np.asarray(geoms_ll))
    w = np.where(np.isclose(xy[:, 0], -180.0))[0]
    e = np.where(np.isclose(xy[:, 0], 180.0))[0]
    lat_e = {round(xy[i, 1], 7): i for i in e}
    pairs = [(i, lat_e[round(xy[i, 1], 7)]) for i in w if round(xy[i, 1], 7) in lat_e and abs(xy[i, 1]) < 89.9]
    return np.array(pairs, dtype=int).reshape(-1, 2)


def gc_distance_km(lon1, lat1, lon2, lat2):
    _, _, d = GEOD.inv(lon1, lat1, lon2, lat2)
    return np.asarray(d) / 1000.0
