"""Change of a flow cartogram result when the points that the library added are dropped."""
import warnings, time
import numpy as np, shapely, geopandas as gpd
warnings.filterwarnings("ignore")
from carto_flow.data import load_world, load_us_census
from carto_flow.flow_cartogram import create_flow_cartogram, MorphOptions
from carto_flow.geo_utils.plane import lonlat_to_plane, plane_to_lonlat, to_plane
from carto_flow.geo_utils.sphere import _convert
from carto_flow.geo_utils.densify import segmentize_exact_array
from carto_flow.geo_utils import simplify_coverage, densify_coverage

OPT = MorphOptions(show_progress=False)
FINE = 0.05  # degrees: an edge straight in longitude and latitude, drawn finely for measuring

def rings(g):
    return [np.asarray(r.coords)[:-1] for p in shapely.get_parts(g) for r in [p.exterior, *p.interiors]]

def rebuild(g, keep):
    """*g* with only the vertices keep[ring] of every ring."""
    out, k = [], 0
    for p in shapely.get_parts(g):
        rs = []
        for r in [p.exterior, *p.interiors]:
            rs.append(np.asarray(r.coords)[:-1][keep[k]]); k += 1
        out.append(shapely.Polygon(rs[0], rs[1:]))
    return out[0] if len(out) == 1 else shapely.MultiPolygon(out)

def index_of_originals(dense, orig):
    """Positions in the densified rings of the original vertices (same ring order)."""
    keep = []
    for d, o in zip(rings(dense), rings(orig), strict=True):
        idx, i = [], 0
        for q in o:
            while np.abs(d[i] - q).max() > 1e-6: i += 1
            idx.append(i); i += 1
        keep.append(np.array(idx))
    return keep

def on_earth(lonlat_geoms):
    """Longitude/latitude polygons (edges straight there) in the equal-area plane of the sphere."""
    out = []
    for g in lonlat_geoms:
        g = shapely.segmentize(g, FINE)
        out.append(shapely.make_valid(shapely.transform(g, lonlat_to_plane)))
    return np.array(out, dtype=object)

def report(name, full, red, extra=""):
    a_full = shapely.area(full); a_red = shapely.area(red)
    da = np.abs(a_red / a_full - 1) * 100
    sd = shapely.area(shapely.symmetric_difference(full, red)) / a_full * 100
    def overlap(x):
        return (shapely.area(x).sum() - shapely.area(shapely.union_all(x))) / shapely.area(x).sum() * 100
    print(f"{name}: area diff median {np.median(da):.4f} p95 {np.percentile(da,95):.3f} max {da.max():.2f} % | "
          f"shape diff median {np.median(sd):.3f} p95 {np.percentile(sd,95):.2f} max {sd.max():.1f} % | "
          f"overlap full {overlap(full):.4f} dropped {overlap(red):.4f} % {extra}", flush=True)

def flat(name, gdf, column):
    """projection='auto' or an equal-area projection for a part of the earth."""
    m = create_flow_cartogram(gdf, column, options=OPT)
    res = m._resolution
    if res.sphere: raise SystemExit("sphere")
    dense = res.forward(gdf).geometry.values
    from carto_flow.geo_utils.projection import _to_crs_joined
    orig = _to_crs_joined(gdf, res.crs).geometry.values
    computed = m._computed_geometry()
    keep = [index_of_originals(d, o) for d, o in zip(dense, orig, strict=True)]
    red_c = [rebuild(g, k) for g, k in zip(computed, keep, strict=True)]
    full_ll = np.asarray(m.get_geometry(), dtype=object)
    red_ll = np.asarray(res.backward(gpd.GeoSeries(red_c, crs=res.crs)).values, dtype=object)
    n0, n1, n2 = (shapely.get_num_coordinates(np.asarray(x, dtype=object)).sum() for x in (gdf.geometry.values, full_ll, red_ll))
    report(name, on_earth(full_ll), on_earth(red_ll), f"| vertices input {n0} now {n1} dropped {n2}")

def sphere(name, gdf, column):
    m = create_flow_cartogram(gdf, column, options=OPT, projection="sphere")
    computed = m._computed_geometry()
    full_ll = np.asarray(m.get_geometry(), dtype=object)
    red_ll = np.array([_convert(g, plane_to_lonlat, split=True) for g in computed], dtype=object)
    n0, n1, n2, nc = (shapely.get_num_coordinates(np.asarray(x, dtype=object)).sum() for x in (gdf.geometry.values, full_ll, red_ll, computed))
    report(name, on_earth(full_ll), on_earth(red_ll), f"| vertices input {n0} computed {nc} now {n1} dropped {n2}")

world = load_world()
africa = world[world.continent == "Africa"]
europe = world[world.continent == "Europe"]
import sys
which = sys.argv[1]
if which == "flat":
    flat("Africa auto", africa, "pop_est")
    coarse = simplify_coverage(africa, 1.0)
    flat("Africa simplified 1 deg, auto", coarse, "pop_est")
    coarse = simplify_coverage(africa, 3.0)
    flat("Africa simplified 3 deg, auto", coarse, "pop_est")
else:
    sphere("world sphere", world, "pop_est")
    sphere("world sphere, simplified 1 deg", simplify_coverage(world, 1.0), "pop_est")
    sphere("world sphere, simplified 3 deg", simplify_coverage(world, 3.0), "pop_est")
