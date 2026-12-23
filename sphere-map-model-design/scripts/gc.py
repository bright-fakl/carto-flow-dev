"""One flow morph on the sphere with great-circle edges, by subdividing edges before areas and rasterization."""
import warnings, time
import numpy as np, shapely
from numba import njit
warnings.filterwarnings("ignore")
from carto_flow.data import load_world
from carto_flow.flow_cartogram import create_flow_cartogram, MorphOptions, sphere_rings as sr
from carto_flow.geo_utils.plane import RADIUS

STEP = np.radians(0.5)

@njit
def subdivide(x, y, off):
    """Plane coordinates of rings whose edges follow great circles (longitude kept continuous along each ring)."""
    n = len(off) - 1
    cap = len(x) * 4 + 1000
    for attempt in range(2):
        ox, oy = np.empty(cap), np.empty(cap)
        out = np.zeros(n + 1, np.int64)
        k = 0
        for r in range(n):
            for i in range(off[r], off[r + 1]):
                j = i + 1 if i + 1 < off[r + 1] else off[r]
                la, lb = x[i] / RADIUS, x[j] / RADIUS
                za, zb = y[i] / RADIUS, y[j] / RADIUS
                ca, cb = np.sqrt(max(1 - za * za, 0.0)), np.sqrt(max(1 - zb * zb, 0.0))
                a = np.array([ca * np.cos(la), ca * np.sin(la), za])
                b = np.array([cb * np.cos(lb), cb * np.sin(lb), zb])
                c = np.cross(a, b)
                angle = np.arctan2(np.sqrt((c * c).sum()), (a * b).sum())
                m = max(int(np.ceil(angle / STEP)), 1)
                if k + m < cap:
                    ox[k], oy[k] = x[i], y[i]
                    lon = la
                    for s in range(1, m):
                        t = s / m
                        p = (np.sin((1 - t) * angle) * a + np.sin(t * angle) * b) / np.sin(angle)
                        d = np.arctan2(p[1], p[0]) - lon
                        lon += d - 2 * np.pi * np.round(d / (2 * np.pi))
                        ox[k + s], oy[k + s] = RADIUS * lon, RADIUS * p[2]
                k += m
            out[r + 1] = k
        if k < cap:
            return ox[:k], oy[:k], out
        cap = k + 10
    return ox[:k], oy[:k], out

areas0, emit0 = sr._ring_areas, sr._emit
def areas_gc(x, y, off, ext):
    a, b, o = subdivide(np.ascontiguousarray(x), np.ascontiguousarray(y), off)
    return areas0(a, b, o, ext)
def emit_gc(x, y, off, ext):
    a, b, o = subdivide(np.ascontiguousarray(x), np.ascontiguousarray(y), off)
    return emit0(a, b, o, ext)

world = load_world()
opt = MorphOptions(show_progress=False)
results = {}
def run(label, gc, **kw):
    sr._ring_areas, sr._emit = (areas_gc, emit_gc) if gc else (areas0, emit0)
    t = time.time()
    o = opt.copy_with(**kw)
    m = create_flow_cartogram(world, "pop_est", options=o, projection="sphere")
    e = m.get_errors()
    g = m._computed_geometry()
    if gc:  # shapes as they are with great-circle edges
        rings = sr.SphereRings(np.asarray(g, dtype=object))
        g = rings.geometries()
    g = np.asarray(g, dtype=object)
    invalid = int((~shapely.is_valid(g)).sum())
    print(f"{label}: status {m.status.value} iterations {m.niterations} mean err {e.mean_error_pct:.2f} % max {e.max_error_pct:.0f} % invalid {invalid} time {time.time()-t:.1f} s", flush=True)
    results[label] = g

run("straight (current)", False)
run("great circle", True)
a = shapely.area(results["straight (current)"]); b = shapely.area(results["great circle"])
sd = shapely.area(shapely.symmetric_difference(shapely.make_valid(results["straight (current)"]), shapely.make_valid(results["great circle"]))) / a * 100
big = a > np.percentile(a, 25)
print(f"between the two results: shape diff median {np.median(sd):.2f} p95 {np.percentile(sd,95):.1f} max {sd.max():.0f} % (larger three quarters: median {np.median(sd[big]):.2f} max {sd[big].max():.0f} %)")
run("straight, component flow", False, component_scaling="flow")
run("great circle, component flow", True, component_scaling="flow")
