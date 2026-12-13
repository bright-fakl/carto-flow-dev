"""Is the flow in sphere mode isotropic? A circle on the globe should stay a circle at every latitude.

Two equal circles (geodesic radius r) on opposite sides of the earth, one growing and one shrinking, so that the field
around either is rotationally symmetric in the continuum. Each result is measured in an azimuthal equal-area projection
centered on the circle: the north-south spread over the east-west spread (1 = a circle, above 1 = taller).
"""
import warnings
import numpy as np, shapely
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pyproj import Geod
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

warnings.simplefilter("ignore")
geod = Geod(ellps="WGS84")


def circle(lon, lat, radius_deg, n=720):
    az = np.linspace(0, 360, n, endpoint=False)[::-1]
    x, y, _ = geod.fwd(np.full(n, lon), np.full(n, lat), az, np.full(n, radius_deg * 111_195.0))
    x = lon + (x - lon + 180) % 360 - 180  # keep the ring in one piece across the antimeridian
    return shapely.Polygon(np.column_stack([x, y]))


def local(geometry, lon, lat):
    out = gpd.GeoSeries([geometry], crs=4326).to_crs(f"+proj=laea +lon_0={lon} +lat_0={lat} +ellps=WGS84")
    return out.iloc[0]  # all parts: a region over a pole is split in two


def north_over_east(geometry):
    """Over all parts: the second moments of polygon pieces about the common centroid add up."""
    total, first, second = 0.0, np.zeros(2), np.zeros(2)
    for polygon in shapely.get_parts(geometry):
        xy = np.asarray(shapely.geometry.polygon.orient(polygon).exterior.coords)
        x0, y0 = xy[:-1, 0], xy[:-1, 1]
        x1, y1 = xy[1:, 0], xy[1:, 1]
        a = x0 * y1 - x1 * y0
        total += a.sum() / 2
        first += [((x0 + x1) * a).sum() / 6, ((y0 + y1) * a).sum() / 6]
        second += [((x0**2 + x0 * x1 + x1**2) * a).sum() / 12, ((y0**2 + y0 * y1 + y1**2) * a).sum() / 12]
    ixx, iyy = second - first**2 / total
    return float(np.sqrt(iyy / ixx))


def run(lat, radius, grid):
    """The circle at latitude lat grows (to 1.8 times its area) and the one opposite shrinks (to 0.2), then the reverse."""
    out = []
    for values in ((9.0, 1.0), (1.0, 9.0)):
        regions = gpd.GeoDataFrame({"v": values}, geometry=[circle(0, lat, radius), circle(180, -lat, radius)], crs=4326)
        cart = create_flow_cartogram(regions, "v", options=MorphOptions(domain="sphere", grid=grid, show_progress=False))
        frame = cart.to_geodataframe()
        result = frame.geometry.to_crs(4326).iloc[0]
        polygon = local(result, 0, lat)
        out.append((north_over_east(polygon), polygon.area / local(regions.geometry.iloc[0], 0, lat).area,
                    cart.get_errors().max_error_pct, polygon))
    return out


LATS, CASES = (0, 45, 60, 70, 78), ((10, 256), (4, 256), (10, 512), (4, 512))
fig, axes = plt.subplots(len(CASES), len(LATS), figsize=(3.2 * len(LATS), 3.2 * len(CASES)), constrained_layout=True)
for row, (radius, grid) in enumerate(CASES):
    print(f"radius {radius} deg, grid {grid} (cell {360 / grid:.2f} deg)", flush=True)
    for col, lat in enumerate(LATS):
        (grow, g_area, g_err, g_poly), (shrink, s_area, s_err, s_poly) = run(lat, radius, grid)
        print(f"  lat {lat:2d}: grown (x{g_area:.2f}) {grow:.3f}   shrunk (x{s_area:.2f}) {shrink:.3f}   max error {max(g_err, s_err):.1f}%", flush=True)
        ax = axes[row, col]
        start = local(circle(0, lat, radius), 0, lat)
        for polygon, style in ((start, dict(color="0.6", ls="--")), (g_poly, dict(color="C0")), (s_poly, dict(color="C3"))):
            for part in shapely.get_parts(polygon):
                ax.plot(*part.exterior.xy, **style)
        ax.set_aspect("equal"); ax.axis("off")
        ax.set_title(f"lat {lat}, r {radius}, grid {grid}\ngrown {grow:.3f}, shrunk {shrink:.3f}", fontsize=9)
fig.savefig("sphere_iso.png", dpi=90)
