"""Sphere mode with outlines in the density field, against plain sphere mode and the scaling velocity field.

    uv run python run_sphere_outline.py world|us 256|512 [variant ...]

Every cluster of land of at least 100 000 km2 gets extra density in the water around it, from its region's S = rho - rho0:
  caps        S inside the smallest cap around it
  caps+ring   the same, taken out again in the water of an equal-area ring
  blend       the divergence of the blended scaling field w v, w = exp(-(d / W)^2), d the distance to the cluster's land:
              S w + v . grad w. The first term is the outline, the second the compensating rim.
Variants "blend-narrow" (W of the scaling field), "blend-wide" (W = half the square root of the cluster area) and
"blend-wide-log" (the same with rho0 log(rho / rho0) instead of rho - rho0, on land too).
"blend-wide-all" adds the blend on other regions' land as well, not only on water, as the scaling field does.
"equivalent" is the closest density form of the scaling field: its width, its log input, on all cells but the own land.
"""
import math, pickle, sys, time, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely, pyproj
from scipy.spatial import cKDTree
import gsphere, make_figures as M
from carto_flow.data import load_us_census, load_world
from carto_flow.flow_cartogram import MorphOptions, algorithm
from carto_flow.flow_cartogram.sphere import RADIUS as R, from_plane, to_plane
from carto_flow.flow_cartogram.sphere_rings import SphereRings, _ring_areas, _unit

warnings.simplefilter("ignore")
MIN_AREA = 1e11  # m2
VARIANTS = ["plain", "scaling field", "caps", "caps+ring", "blend-narrow", "blend-wide", "blend-wide-log",
            "blend-wide-all", "equivalent"]


def chord(angle):
    return 2 * math.sin(min(angle, math.pi) / 2)


class Outlines:
    """Replaces SphereRings.density: the library's density plus the outlines."""

    def __init__(self, variant, values, original):
        self.variant, self.values, self.original = variant, np.asarray(values, float), original
        self.clusters, self.first = None, None

    def setup(self, rings, grid):
        nx, ny = grid.sx, grid.sy
        lon = -np.pi + (np.arange(nx) + 0.5) * 2 * np.pi / nx
        lat = -np.pi / 2 + (np.arange(ny) + 0.5) * np.pi / ny
        lo, la = np.meshgrid(lon, lat)
        self.nodes = np.column_stack([(np.cos(la) * np.cos(lo)).ravel(), (np.cos(la) * np.sin(lo)).ravel(), np.sin(la).ravel()])
        self.tree = cKDTree(self.nodes)
        self.cell = (np.cos(la) * (2 * np.pi / nx) * (np.pi / ny) * R**2).ravel()
        poly_of_ring = np.repeat(np.arange(len(rings.poly_off) - 1), np.diff(rings.poly_off))
        self.poly_of_vertex = poly_of_ring[np.repeat(np.arange(len(rings.ring_off) - 1), np.diff(rings.ring_off))]
        self.poly_of_ring = poly_of_ring
        region = rings.ring_geom[rings.poly_off[:-1]]
        area = self.polygon_areas(rings)
        points = _unit(rings.coords)
        xyz = [points[self.poly_of_vertex == p] for p in range(len(region))]
        total = area.sum()
        gap = 0.04 * math.sqrt(total)
        self.clusters = []
        for r in np.unique(region):
            groups = [[p] for p in np.flatnonzero(region == r)]
            merged = True
            while merged and len(groups) > 1:  # link near polygons, and small groups near a large one
                merged = False
                size = [area[g].sum() for g in groups]
                trees = [cKDTree(np.concatenate([xyz[p] for p in g])) for g in groups]
                for i in np.argsort(size)[::-1]:
                    near = []
                    for j in range(len(groups)):
                        if j == i or size[j] > size[i]:
                            continue
                        limit = chord(max(gap, 0.25 * math.sqrt(size[i])) / R)
                        if trees[i].query(trees[j].data, distance_upper_bound=limit)[0].min() < limit:
                            near.append(j)
                    if near:
                        groups[i] = groups[i] + [p for j in near for p in groups[j]]
                        groups = [g for j, g in enumerate(groups) if j not in near]
                        merged = True
                        break
            self.clusters += [(int(r), np.array(g)) for g in groups if area[g].sum() >= MIN_AREA]
        self.width = 0.773 * 0.02 * math.sqrt(total)  # the blend width of the scaling field
        self.vertex_sets = [np.flatnonzero(np.isin(self.poly_of_vertex, g)) for _, g in self.clusters]

    def polygon_areas(self, rings):
        a = _ring_areas(rings.coords[:, 0], rings.coords[:, 1], rings.ring_off, rings.exterior)[0]
        return np.maximum(np.bincount(self.poly_of_ring, a, minlength=len(rings.poly_off) - 1), 0)

    def __call__(self, rings, values, mean_density, grid):
        rho, mask = self.original(rings, values, mean_density, grid)
        if self.variant == "plain":
            return rho, mask
        if self.clusters is None:
            self.setup(rings, grid)
        areas = rings.compute_areas()
        ratio = np.maximum(self.values / np.maximum(areas, 1.0) / mean_density, 1e-12)
        if self.variant.endswith("log") or self.variant == "equivalent":
            excess = mean_density * np.log(ratio)
            rho = np.where(mask >= 0, rho + mean_density * (np.log(ratio[np.maximum(mask, 0)]) - (ratio[np.maximum(mask, 0)] - 1)), rho)
        else:
            excess = mean_density * (ratio - 1)
        points = _unit(rings.coords)
        area = self.polygon_areas(rings)
        water = (mask < 0).ravel()
        extra, weight = np.zeros(water.size), np.zeros(water.size)
        shown = np.full(water.size, -1)  # for the figure: the cluster's region, or -2 where the density is taken out
        best = np.zeros(water.size)
        for (region, polygons), vertices in zip(self.clusters, self.vertex_sets):
            p = points[vertices]
            share = area[polygons]
            if share.sum() <= 0:
                continue
            c = sum(a * points[self.poly_of_vertex == k].mean(0) for k, a in zip(polygons, share))
            c /= np.linalg.norm(c)
            radius = float(np.arccos(np.clip(p @ c, -1, 1)).max())
            S = excess[region]
            if self.variant.startswith("caps"):
                outer = math.acos(max(1 - 2 * (1 - math.cos(radius)), -1)) if self.variant == "caps+ring" else radius
                i = np.array(self.tree.query_ball_point(c, chord(outer)), dtype=int)
                i = i[water[i]]
                t = np.arccos(np.clip(self.nodes[i] @ c, -1, 1))
                cap, ring = i[t <= radius], i[t > radius]
                extra[cap] += S
                weight[cap] += 1
                shown[cap] = region
                if self.variant == "caps+ring" and len(ring):
                    extra[ring] -= S * self.cell[cap].sum() / self.cell[ring].sum()
                    shown[ring[shown[ring] < 0]] = -2
                continue
            W = self.width if self.variant in ("blend-narrow", "equivalent") else 0.5 * math.sqrt(share.sum())
            i = np.array(self.tree.query_ball_point(c, chord(radius + 4 * W / R)), dtype=int)
            everywhere = self.variant in ("blend-wide-all", "equivalent")
            i = i[mask.ravel()[i] != region] if everywhere else i[water[i]]
            if not len(i):
                continue
            d, j = cKDTree(p).query(self.nodes[i], distance_upper_bound=chord(4 * W / R))
            hit = np.isfinite(d)
            i, d, q, near = i[hit], d[hit], self.nodes[i[hit]], p[j[hit]]
            arc = 2 * R * np.arcsin(np.clip(d / 2, 0, 1))
            w = np.exp(-((arc / W) ** 2))
            cos = np.clip(q @ c, -1, 1)
            sin = np.maximum(np.sqrt(1 - cos**2), 1e-9)
            away_center = (q * cos[:, None] - c) / sin[:, None]
            away_land = q * np.sum(q * near, 1)[:, None] - near
            away_land /= np.maximum(np.linalg.norm(away_land, axis=1), 1e-12)[:, None]
            speed = R * np.tan(np.arccos(cos) / 2)  # times S: the uniform scaling with divergence S
            term = S * w * (1 - speed * 2 * arc / W**2 * np.sum(away_center * away_land, 1))
            extra[i] += term
            strong = w > np.maximum(best[i], 0.05)
            shown[i[strong]] = np.where(term[strong] * S > 0, region, -2)
            best[i[strong]] = w[strong]
        if self.variant.startswith("caps"):
            extra = np.where(weight > 1, extra / np.maximum(weight, 1), extra)
        rho = rho + extra.reshape(rho.shape)
        if self.first is None:
            self.first = (mask.copy(), shown.reshape(rho.shape).copy(), len(self.clusters))
        return rho, mask


def load(which):
    df = load_world() if which == "world" else load_us_census(population=True, contiguous_only=False, simplify=1000)
    column = "pop_est" if which == "world" else next(c for c in df.columns if "pop" in c.lower())
    plane = to_plane(df.to_crs(4326))
    geometries = np.array(plane.geometry.values, dtype=object)
    total = math.sqrt(SphereRings(list(geometries)).compute_areas().sum())
    return list(df["name" if which == "world" else "State Name"]), shapely.segmentize(geometries, 0.0025 * total), df[column].values.astype(float)


def local(g):
    """The shape in an equal-area projection centered on it, so that it is judged without any map's distortion."""
    g = shapely.make_valid(g)
    pts = shapely.get_coordinates(g)
    if not len(pts):  # a region that collapsed to nothing
        return shapely.Polygon()
    lo, la = np.radians(pts[:, 0]), np.radians(pts[:, 1])
    m = np.array([np.mean(np.cos(la) * np.cos(lo)), np.mean(np.cos(la) * np.sin(lo)), np.mean(np.sin(la))])
    crs = f"+proj=laea +lon_0={np.degrees(np.arctan2(m[1], m[0]))} +lat_0={np.degrees(np.arctan2(m[2], np.hypot(m[0], m[1])))} +R={R} +units=m"
    t = pyproj.Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    x = shapely.make_valid(shapely.transform(g, lambda c: np.column_stack(t.transform(c[:, 0], c[:, 1]))))
    return shapely.union_all([p for p in shapely.get_parts(x) if p.geom_type in ("Polygon", "MultiPolygon")])


def alaska(names, geometry, which):
    if which == "us":
        return geometry[names.index("Alaska")]
    parts = shapely.get_parts(geometry[names.index("United States of America")])
    lon, lat = shapely.get_coordinates(shapely.centroid(parts)).T
    return shapely.union_all(parts[(lat > 50) & (lon < -125) | (lon > 150)])


def score(names, before, after, which):
    wanted = ["Greenland", "Canada", "Australia", "Japan", "Antarctica"] if which == "world" else ["Florida", "Texas", "California", "Michigan", "Hawaii"]
    out = {}
    for n in ["Alaska"] + wanted:
        a = local(alaska(names, before, which) if n == "Alaska" else before[names.index(n)])
        b = local(alaska(names, after, which) if n == "Alaska" else after[names.index(n)])
        out[n] = round(float(M.iou_similarity(M.normalize(a), M.normalize(b))), 2) if a.area > 0 and b.area > 0 else 0.0
    return out


def run(names, geometries, values, variant, grid, **options):
    options = dict(domain="sphere", grid=grid, show_progress=False, **options)
    first = None
    start = time.perf_counter()
    if variant == "scaling field":
        cart, _, _ = gsphere.morph(list(geometries), values, source="log", by_polygon=True, shape_keeping=True, follow=2000e3,
                                   **{k: v for k, v in options.items() if k not in ("domain", "show_progress")})
    else:
        original = SphereRings.density
        outlines = Outlines(variant, values, original)
        SphereRings.density = lambda self, *a: outlines(self, *a)
        try:
            cart = algorithm.morph_geometries(list(geometries), values, options=MorphOptions(**options))
        finally:
            SphereRings.density = original
        first = outlines.first
    seconds = time.perf_counter() - start
    out = list(cart.get_geometry())
    err = cart.get_errors()
    return out, dict(status=str(cart.status).split(".")[-1].lower(), it=int(cart.last.iteration), mean=float(err.mean_error_pct),
                     max=float(err.max_error_pct), seconds=seconds, invalid=sum(not g.is_valid for g in out), first=first,
                     overlap=float(100 * M.overlap(list(shapely.make_valid(np.array(out, dtype=object))))[0]))


if __name__ == "__main__":
    which, grid = sys.argv[1], int(sys.argv[2])
    names, geometries, values = load(which)
    before = list(from_plane(geometries))
    run(names, geometries, values, "plain", 64, n_iter=20)  # compile
    try:
        results = pickle.load(open(f"spheroutline_{which}_{grid}.pkl", "rb"))
    except FileNotFoundError:
        results = {}
    for variant in sys.argv[3:] or VARIANTS:
        try:
            out, info = run(names, geometries, values, variant, grid, n_iter=3000, stall_patience=None)
        except Exception as e:  # report and go on
            print(f"{which} {grid} {variant:15s} failed: {type(e).__name__}: {str(e)[:150]}", flush=True)
            continue
        after = list(from_plane(out))
        info["shapes"] = score(names, before, after, which)
        results[variant] = (before, after, info)
        print(f"{which} {grid} {variant:15s} {info['status']:10s} it {info['it']:4d} mean {info['mean']:.2f}% max {info['max']:.3g}% "
              f"invalid {info['invalid']:2d} overlap {info['overlap']:.2f}% {info['seconds']:5.1f} s {info['shapes']}", flush=True)
        pickle.dump(results, open(f"spheroutline_{which}_{grid}.pkl", "wb"))
