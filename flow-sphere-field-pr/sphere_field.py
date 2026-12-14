"""The sphere component field (pull request branch feat/sphere-component-flow) hooked into the sphere morph as step 15 will.

``python sphere_field.py us:256:none:1,us:256:flow:1 [previous.pkl out.pkl]``: input, grid, plain ("none") or with the
field ("flow"), and the factor the field is multiplied by (2 is the prototype's growth rate)."""

import sys, time, pickle, math, warnings
import numpy as np, shapely
warnings.filterwarnings("ignore")
from carto_flow.data import load_world, load_us_census
from carto_flow.flow_cartogram import MorphOptions, algorithm
from carto_flow.flow_cartogram.sphere import RADIUS, SphereVelocityComputer, to_plane
from carto_flow.flow_cartogram.sphere_rings import SphereRings
from carto_flow.flow_cartogram import sphere_component_flow as scf

def run(geoms, values, mode, grid, factor=1.0):
    geoms = shapely.segmentize(np.array(geoms, dtype=object), 0.0025 * math.sqrt(SphereRings(list(geoms)).compute_areas().sum()))
    solve, density0 = SphereVelocityComputer.compute, SphereRings.density
    state = dict(field=0.0)
    def density(self, vals, mean_density, grid_):
        if "flow" not in state:
            target = vals / mean_density
            state["flow"] = scf.sphere_component_flow(self, target, grid_)
        state.update(rings=self, grid=grid_)
        return density0(self, state["flow"].solver_input(self) * self.compute_areas(), 0.0, grid_)
    def compute(self, rho):
        east, north = solve(self, rho)
        t = time.perf_counter()
        se, sn = state["flow"].velocity(state["rings"], state["grid"])
        state["field"] += time.perf_counter() - t
        return east + factor * se, north + factor * sn
    if mode == "flow":
        SphereRings.density, SphereVelocityComputer.compute = density, compute
    try:
        t = time.perf_counter()
        cart = algorithm.morph_geometries(list(geoms), values, options=MorphOptions(domain="sphere", grid=grid, show_progress=False, n_iter=2000))
    finally:
        SphereRings.density, SphereVelocityComputer.compute = density0, solve
    return cart, list(geoms), time.perf_counter() - t, state

def data(name):
    gdf = load_world() if name == "world" else load_us_census()
    col = next(c for c in gdf.columns if "pop" in c.lower())
    return list(to_plane(gdf).geometry), np.asarray(gdf[col], float), gdf

if __name__ == "__main__":
    out = pickle.load(open(sys.argv[2], "rb")) if len(sys.argv) > 2 else {}
    for spec in sys.argv[1].split(","):
        name, grid, mode, factor = spec.split(":")
        geoms, values, gdf = data(name)
        cart, inputs, seconds, state = run(geoms, values, mode, int(grid), float(factor))
        e = cart.get_errors()
        result = list(cart.get_geometry())
        invalid = int((~shapely.is_valid(np.array(result, dtype=object))).sum())
        out[spec] = dict(result=result, inputs=inputs, max=float(e.max_log_error), mean=float(e.mean_log_error), pct=float(e.max_error_pct),
                         status=str(cart.status), iterations=getattr(cart, "niterations", -1), invalid=invalid, seconds=seconds, field=state["field"],
                         components=None if "flow" not in state else int(state["flow"].labels.max()) + 1)
        r = out[spec]
        print(f"R {spec:22s} {r['status']:22s} it {r['iterations']:4d} max {r['pct']:6.2f}% mean_log {r['mean']:.4f} invalid {invalid} {seconds:6.1f}s field {state['field']:6.1f}s comps {r['components']}", flush=True)
        pickle.dump(out, open(sys.argv[3] if len(sys.argv) > 3 else "sphere_field.pkl", "wb"))
