"""Flow in a conformal projection with area weights, the result read back in an equal-area projection.

In Mercator the area of a map cell on the globe is w = cos(lat)^2 = sech(y/R)^2. A region's area is the integral of w
over its polygon, and flow on the globe is exactly: solve the flat Poisson problem with source w * (rho - rho0), then
divide the velocity by w. Both runs are the library's loop; the weighted one is patched at three points.

    uv run python run_conformal.py [grid]
"""
import sys, time, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pyproj import Transformer
import geopandas as gpd
from carto_flow.flow_cartogram import MorphOptions, algorithm, create_flow_cartogram
from carto_flow.flow_cartogram.velocity import VelocityComputerFFTW
from carto_flow.geo_utils.geometry import GeometryCoordinateInfo
import bench as b
from run_comb_lib import shapes
from run_circles import paint

warnings.simplefilter("ignore")
R = 6371008.8
LAT_MAX = 85.0  # Mercator has no pole
A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796


def equal_earth(lonlat):  # written out so that longitudes beyond 180 keep going instead of wrapping
    lam, phi = np.radians(lonlat[:, 0]), np.radians(np.clip(lonlat[:, 1], -90, 90))
    t = np.arcsin(np.sqrt(3) / 2 * np.sin(phi))
    x = 2 * np.sqrt(3) * lam * np.cos(t) / (3 * (A1 + 3 * A2 * t**2 + t**6 * (7 * A3 + 9 * A4 * t**2)))
    y = t * (A1 + A2 * t**2 + t**6 * (A3 + A4 * t**2))
    return R * np.column_stack([x, y])


def mercator(lonlat):
    return R * np.column_stack([np.radians(lonlat[:, 0]), np.arctanh(np.sin(np.radians(lonlat[:, 1])))])


def mercator_inverse(xy):
    return np.column_stack([np.degrees(xy[:, 0] / R), np.degrees(np.arcsin(np.tanh(xy[:, 1] / R)))])


def cylindrical_equal_area(xy):  # from Mercator; its areas are areas on the globe
    return np.column_stack([xy[:, 0], R * np.tanh(xy[:, 1] / R)])


def flow(geoms, values, size, weighted, n_iter=3000):
    """The library's flat morph; with ``weighted``, patched to measure areas on the globe.

    Three hooks: the areas the loop converges on, the rasterized density (source = w * (rho - rho0)) and the velocity
    (divided by w). ``k`` keeps the weighted areas in the units of the map areas the library derives its targets from.
    """
    geoms = np.asarray(geoms, dtype=object)
    map_areas = shapely.area(geoms)
    globe_areas = shapely.area(shapely.transform(geoms, cylindrical_equal_area)) if weighted else map_areas
    k = map_areas.sum() / globe_areas.sum()
    top = max(abs(shapely.total_bounds(geoms)[[1, 3]]))  # no stronger weighting in the margin than on the land

    def weight(grid):
        return 1 / np.cosh(np.minimum(np.abs(grid.Y), top) / R) ** 2

    areas0, density0, velocity0 = (GeometryCoordinateInfo.compute_areas, algorithm.compute_density_field_from_geometries,
                                   VelocityComputerFFTW.compute)

    def areas(self, use_parallel=True, use_cache=True):
        coords = self.coords
        self.coords = cylindrical_equal_area(coords)
        try:
            return areas0(self, use_parallel=False, use_cache=False) * k
        finally:
            self.coords = coords

    def density(current, v, grid, rho0, **kwargs):
        current = np.asarray(current, dtype=object)
        globe = shapely.area(shapely.transform(current, cylindrical_equal_area)) * k
        v = np.asarray(v, float) * shapely.area(current) / np.maximum(globe, 1e-9 * globe.mean())
        rho, mask = density0(list(current), v, grid, rho0, **kwargs)
        return rho0 + (rho - rho0) * weight(grid), mask

    def velocity(self, rho):
        vx, vy = velocity0(self, rho)
        w = weight(self.grid)
        return np.ascontiguousarray(vx / w), np.ascontiguousarray(vy / w)

    if weighted:
        GeometryCoordinateInfo.compute_areas = areas
        algorithm.compute_density_field_from_geometries = density
        VelocityComputerFFTW.compute = velocity
    start = time.time()
    try:
        cart = create_flow_cartogram(gpd.GeoDataFrame({"v": values}, geometry=list(geoms)), "v",
                                     options=MorphOptions(grid=size, n_iter=n_iter, stall_patience=None, show_progress=False))
    finally:
        (GeometryCoordinateInfo.compute_areas, algorithm.compute_density_field_from_geometries,
         VelocityComputerFFTW.compute) = areas0, density0, velocity0
    out = np.asarray(list(cart.get_geometry()), dtype=object)
    e = cart.get_errors()
    return out, dict(it=cart.niterations, mean=e.mean_error_pct, max=e.max_error_pct,
                     converged=str(cart.status).endswith("converged"), status=str(cart.status),
                     invalid=int((~shapely.is_valid(out)).sum()), seconds=time.time() - start)


def shape_stretch(a, b_, keep):
    ratios, weights = [], []
    for i in keep:
        boxes = [max(shapely.get_parts(g[i]), key=shapely.area).bounds for g in (a, b_)]
        r = [(y1 - y0) / max(x1 - x0, 1e-9) for x0, y0, x1, y1 in boxes]
        ratios.append(r[1] / max(r[0], 1e-9)); weights.append(shapely.area(b_[i]))
    order = np.argsort(ratios)
    cum = np.cumsum(np.asarray(weights)[order])
    return np.asarray(ratios)[order][np.searchsorted(cum, cum[-1] / 2)]


C = next(iter(b.load("world")))
values = np.asarray(C["values"], float)
inverse = Transformer.from_crs("ESRI:54009", "EPSG:4326", always_xy=True)


def to_lonlat(xy):
    # vertices on the edge of the Mollweide ellipse round to just outside it, which has no inverse
    shrink = np.ones(len(xy))
    for _ in range(8):
        lon, lat = inverse.transform(xy[:, 0] * shrink, xy[:, 1] * shrink)
        bad = ~(np.isfinite(lon) & np.isfinite(lat))
        if not bad.any():
            return np.column_stack([lon, lat])
        print(f"{bad.sum()} vertices outside the ellipse, moved in; factor {shrink[bad].min():.7f}", file=sys.stderr)
        shrink[bad] *= 1 - 1e-5
    raise ValueError("vertices without longitude and latitude")


lonlat = shapely.transform(np.asarray(C["geoms"], dtype=object), to_lonlat)
lonlat = shapely.make_valid(shapely.intersection(lonlat, shapely.box(-180, -LAT_MAX, 180, LAT_MAX)))
lonlat = shapely.segmentize(lonlat, 1.0)
lonlat = np.array([shapely.union_all([p for p in shapely.get_parts(g) if p.geom_type in ("Polygon", "MultiPolygon")])
                   for g in lonlat], dtype=object)
equal = shapely.transform(lonlat, equal_earth)
merc = shapely.transform(lonlat, mercator)
reference = dict(C, geoms=list(equal))
keep = [i for i, n in enumerate(C["names"]) if n != "Antarctica"]

if __name__ == "__main__":
    size = int(sys.argv[1])
    runs = {}
    for name, geoms, weighted in (("equal-area (Equal Earth)", equal, False), ("conformal (Mercator), weighted", merc, True)):
        out, info = flow(geoms, values, size, weighted)
        final = shapely.transform(shapely.transform(out, mercator_inverse), equal_earth) if weighted else out
        final = np.asarray(final, dtype=object)
        area = shapely.area(final)
        target = values / values.sum() * area.sum()
        floor = 1e-3 * target.mean()
        log = np.abs(np.log2(np.maximum(area, floor) / np.maximum(target, floor)))
        sh = shapes(reference, list(shapely.make_valid(final)))
        info.update(final_mean=100 * (2 ** log.mean() - 1), final_max=100 * (2 ** log.max() - 1),
                    stretch=shape_stretch(equal, final, keep), shapes=sh)
        runs[name] = (geoms, out, final, info)
        print(size, name, {k: (v if isinstance(v, (dict, str)) else round(float(v), 3)) for k, v in info.items()}, flush=True)

    fig, axes = plt.subplots(3, 2, figsize=(20, 17), constrained_layout=True)
    colors = [plt.cm.tab20(i % 20) for i in range(len(values))]
    for col, (name, (geoms, out, final, info)) in enumerate(runs.items()):
        status = "converged" if info["converged"] else "not converged"
        text = ", ".join(f"{k} {v}" for k, v in info["shapes"].items())
        for row, (g, title) in enumerate((
            (geoms, f"{name}: input the solver sees"),
            (out, f"result in the solver's map: {status} after {info['it']} iterations, max error {info['max']:.0f}%"),
            (final, f"result in Equal Earth: mean error {info['final_mean']:.2f}%, max {info['final_max']:.0f}%, "
                    f"height/width change {info['stretch']:.2f}\n{text}"),
        )):
            paint(axes[row, col], g, colors)
            axes[row, col].set_title(title, fontsize=11)
    fig.savefig(f"conformal_{size}.png", dpi=85)
