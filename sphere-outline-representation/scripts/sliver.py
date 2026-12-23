"""The tiny part of Antarctica that is read back as the whole globe."""
import numpy as np, shapely, geopandas as gpd
from carto_flow.geo_utils.plane import RADIUS, to_plane, lonlat_to_plane
from carto_flow.flow_cartogram.sphere_rings import _ring_areas

pts = [[38.00465589955672, -84.7644836341624], [38.00464836833983, -84.76448386071255], [38.004657122478726, -84.76448359533208]]
g = gpd.GeoDataFrame(geometry=[shapely.Polygon(pts)], crs="EPSG:4326")
print("to_plane area / earth:", to_plane(g).area.iloc[0] / (4 * np.pi * RADIUS**2))
for label, xy in (("as given", lonlat_to_plane(np.array(pts))), ("oriented", lonlat_to_plane(np.array(shapely.orient_polygons(shapely.Polygon(pts)).exterior.coords)[:-1]))):
    lon, z = xy[:, 0] / RADIUS, xy[:, 1] / RADIUS
    off = _ring_areas(xy[:, 0], xy[:, 1], np.array([0, 3]), np.array([True]))[0][0]
    dl = np.roll(lon, -1) - lon
    local = -np.sum(0.5 * ((z - z[0]) + (np.roll(z, -1) - z[0])) * dl) * RADIUS**2
    p = np.column_stack([np.sqrt(1 - z**2) * np.cos(lon), np.sqrt(1 - z**2) * np.sin(lon), z])
    a, b, c = p
    solid = 2 * np.arctan2(np.dot(a, np.cross(b - a, c - a)), 1 + a @ b + b @ c + c @ a) * RADIUS**2
    print(f"{label}: signed area m2  current formula {off:.4g}  offset-free formula {local:.4g}  unit vectors {solid:.4g}")
