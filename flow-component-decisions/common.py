"""Runs, measures and drawing shared by the two decisions before "flow" (solver input, island rule)."""

import math
import pathlib
import pickle
import sys
import warnings

HERE = pathlib.Path(__file__).resolve().parent
# the prototypes of the sibling study folders; gsphere.py and rules.py of this folder come first
for sub in ("flow-prescale-study", "flow-combined-prescale-study"):
    sys.path.insert(0, str(HERE.parent / sub))
sys.path.insert(0, str(HERE))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyproj
import shapely

import cases
import gsphere
import make_figures as M
import rules
import run_counties
import run_sphere_outline as so
from run_synth import degenerate, synthetic

from carto_flow.data import load_us_census, load_world
from carto_flow.flow_cartogram import MorphOptions, algorithm
from carto_flow.flow_cartogram.component_flow import ComponentFlow, blend_width, component_reach
from carto_flow.flow_cartogram.density import compute_density_field_from_geometries as raster
from carto_flow.flow_cartogram.sphere import RADIUS, from_plane, lonlat_to_plane, to_plane
from carto_flow.flow_cartogram.velocity import VelocityComputerFFTW

warnings.filterwarnings("ignore")
RESULTS = HERE / "results"
RESULTS.mkdir(exist_ok=True)


# --- inputs -----------------------------------------------------------------------------------------------------------


def flat_case(case):
    """geometries, values"""
    if case in ("world", "us"):
        g, v, _ = cases.load(case)
        return g, v
    if case.startswith("islet:"):
        import run_islet
        return run_islet.case(float(case.split(":")[1]), float(case.split(":")[2]))
    if case.startswith("shapes:"):
        return next((g, v) for t, g, v in synthetic() + degenerate() if t == case[7:])
    g, v, _ = run_counties.load(case)
    return g, v


def sphere_case(case):
    """geometries in the sphere's plane, values"""
    if case in ("world", "us"):
        _, g, v = so.load(case)
        return list(g), v
    if case.startswith("shapes:"):  # one unit = 2 degrees, centered on the equator
        flat, values = flat_case(case)
        x0, y0, x1, y1 = shapely.total_bounds(np.array(flat, dtype=object))
        middle = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
        return [shapely.transform(g, lambda c: lonlat_to_plane((c - middle) * 2)) for g in flat], np.asarray(values, float)
    if case in run_counties.COUNTRIES:
        names, _, _ = run_counties.COUNTRIES[case]
        df = load_world().set_index("name").loc[names].reset_index().to_crs(4326)
        values = df["pop_est"].values.astype(float)
    else:
        df = load_us_census(level="county", contiguous_only=False)
        df = df[df["STATE"].isin(run_counties.STATES[case])].to_crs(4326)
        values = df["Population"].values.astype(float)
    plane = np.array(to_plane(df).geometry.values, dtype=object)
    total = shapely.area(plane).sum()
    return list(shapely.segmentize(plane, 0.0025 * math.sqrt(total))), values


RULES = ["attach", "own", 0.08, 0.163, "near"]


# --- runs -------------------------------------------------------------------------------------------------------------


def flat_run(geoms, values, grid, form, labels=None, n_iter=2000, current_reach=False):
    """The library morph with component_flow.py hooked in, as pull request 9 would (form None: plain). The reach is
    taken from the input area; current_reach=True takes it from the current area, as the prototype does."""
    values = np.asarray(values, float)
    geoms = np.array(geoms, dtype=object)
    opts = MorphOptions(show_progress=False, grid=grid, n_iter=n_iter)
    if form is None:
        return algorithm.morph_geometries(list(geoms), values, options=opts)
    total = shapely.area(geoms).sum()
    target = np.maximum(values * total / values.sum(), opts.error_floor * total / len(values))
    state = {}
    solve, library_density = VelocityComputerFFTW.compute, algorithm.compute_density_field_from_geometries

    def density(current, _values, grid, *args, **kwargs):
        areas = shapely.area(np.array(current, dtype=object))
        reach = component_reach(areas.sum() if current_reach else total)
        flow = ComponentFlow(labels, target, blend_width(total, grid), reach, form)
        state.update(flow=flow, cur=current, grid=grid)
        return raster(current, flow.solver_input(current) * areas, grid, 0.0, return_geometry_mask=True)

    def compute(self, rho):
        vx, vy = solve(self, rho)
        sx, sy = state["flow"].velocity(state["cur"], state["grid"])
        vx += sx
        vy += sy
        return vx, vy

    algorithm.compute_density_field_from_geometries, VelocityComputerFFTW.compute = density, compute
    try:
        return algorithm.morph_geometries(list(geoms), values, options=opts)
    finally:
        algorithm.compute_density_field_from_geometries, VelocityComputerFFTW.compute = library_density, solve


def sphere_run(geoms, values, grid, form, labels=None, n_iter=2000):
    """The sphere prototype with the planned settings: fit, coast weighting, growth factor over area, width floor."""
    if form is None:
        cart, _, _ = gsphere.morph(list(geoms), values, source="off", grid=grid, n_iter=n_iter)
        return cart
    total = shapely.area(np.array(geoms, dtype=object)).sum()
    cart, _, _ = gsphere.morph(list(geoms), values, source=form, by_polygon=True, shape_keeping=True, motion="fit",
                               weighting="coast", width_rule="floor", fit_reach=0.163 * math.sqrt(total), comps=labels,
                               grid=grid, n_iter=n_iter)
    return cart


def shape_scores(before, after, sphere):
    """Shape of each region's largest polygon after against before (1: unchanged)."""
    out = []
    for a, b in zip(before, after):
        if sphere:
            a, b = so.local(cases.big(a)), so.local(cases.big(b))
        if b.is_empty:
            out.append(0.0)
            continue
        out.append(cases.score(a, b))
    return np.array(out)


def run(domain, case, grid, form, rule="attach"):
    """One run, kept in results/; returns its record."""
    name = f"{domain}_{case.replace('shapes:', '').replace(' ', '-').replace(':', '-')}_{grid}_{form or 'plain'}_{rule if form else 'none'}"
    path = RESULTS / f"{name}.pkl"
    if path.exists():
        return pickle.load(open(path, "rb"))
    sphere = domain == "sphere"
    geoms, values = sphere_case(case) if sphere else flat_case(case)
    radius = RADIUS if sphere else None
    labels = None if form is None else rules.labels(geoms, rule, radius)
    for other in RULES if form and rule != "attach" else []:  # the same components as an earlier rule: the same run
        twin = RESULTS / f"{name[: -len(str(rule))]}{other}.pkl"
        if other != rule and twin.exists():
            record = pickle.load(open(twin, "rb"))
            if record["labels"] is not None and np.array_equal(record["labels"], labels):
                print(f"{name}: same components as {other}", flush=True)
                pickle.dump(record, open(path, "wb"))
                return record
    try:
        cart = (sphere_run if sphere else flat_run)(geoms, values, grid, form, labels)
    except Exception as error:
        record = dict(status="failed", error=f"{type(error).__name__}: {error}"[:200], input=list(geoms), labels=labels, out=None)
        print(name, "failed", record["error"], flush=True)
        pickle.dump(record, open(path, "wb"))
        return record
    out = list(cart.get_geometry())
    errors = cart.get_errors()
    before = list(from_plane(geoms)) if sphere else list(geoms)
    after = list(from_plane(out)) if sphere else out
    scores = shape_scores(before, after, sphere)
    valid = list(shapely.make_valid(np.array(out, dtype=object)))
    record = dict(
        status=cart.status.name.lower(), it=cart.niterations, max=float(errors.max_error_pct),
        invalid=sum(not g.is_valid for g in out), overlap=float(100 * M.overlap(valid)[0]),
        shape=float(scores.mean()), poor=int((scores < 0.4).sum()), scores=scores,
        components=None if labels is None else int(labels.max()) + 1, input=before, out=after, plane=out, labels=labels,
    )
    print(f"{name}: {record['status']}, {record['it']} it, max {record['max']:.3g}%, invalid {record['invalid']}, "
          f"overlap {record['overlap']:.2g}%, shape {record['shape']:.3f}, below 0.4: {record['poor']}", flush=True)
    pickle.dump(record, open(path, "wb"))
    return record


# --- drawing ----------------------------------------------------------------------------------------------------------


def note(r):
    if r["status"] == "failed":
        return "failed"
    return f"{r['status']}, max {r['max']:.3g}%, invalid {r['invalid']}\nmean shape {r['shape']:.3f}"


def projector(geoms, sphere):
    """A projection for drawing lon/lat geometries: Equal Earth for the world, else centered on the input."""
    if not sphere:
        return lambda g: g
    pts = np.concatenate([shapely.get_coordinates(g) for g in geoms])
    lon, lat = np.radians(pts[:, 0]), np.radians(pts[:, 1])
    m = np.array([np.mean(np.cos(lat) * np.cos(lon)), np.mean(np.cos(lat) * np.sin(lon)), np.mean(np.sin(lat))])
    if np.linalg.norm(m) < 0.6:
        crs = "+proj=eqearth"
    else:
        crs = (f"+proj=laea +lon_0={np.degrees(np.arctan2(m[1], m[0]))} "
               f"+lat_0={np.degrees(np.arctan2(m[2], np.hypot(m[0], m[1])))} +R={RADIUS}")
    t = pyproj.Transformer.from_crs("EPSG:4326", crs, always_xy=True)

    def project(g):
        return shapely.transform(g, lambda c: np.column_stack(t.transform(c[:, 0], c[:, 1])))

    return project


def draw(ax, geoms, title, project=lambda g: g, color=None, extent=None):
    world = 0
    for k, g in enumerate(geoms):
        for p in shapely.get_parts(g):
            if p.geom_type != "Polygon" or p.is_empty:
                continue
            q = project(p)
            x, y = np.array(q.exterior.coords).T
            if np.abs(np.diff(x)).max(initial=0) > 1e7:  # an edge across the antimeridian
                world += 1
                continue
            ax.fill(x, y, color=plt.get_cmap("tab20")((k if color is None else color[k]) % 20),
                    lw=0.15 if len(geoms) > 200 else 0.25, ec="black")
    ax.set_title(title, fontsize=9)
    ax.set_aspect("equal")
    ax.axis("off")
    if extent:
        ax.set_xlim(extent[0], extent[1])
        ax.set_ylim(extent[2], extent[3])
