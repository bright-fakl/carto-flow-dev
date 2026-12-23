"""Run time shares of the sphere morph, a great-circle area kernel, and what a round trip through polygons changes."""
import time, math
import numpy as np, shapely, geopandas as gpd
from numba import njit
from common import *
from carto_flow.flow_cartogram import sphere_rings as sr
from carto_flow.flow_cartogram._sphere import SphereVelocityComputer
from carto_flow.geo_utils.plane import from_plane

@njit(cache=False)
def trapezoid(p_lon, z, off):
    out = np.zeros(len(off) - 1)
    for r in range(len(off) - 1):
        a, b = off[r], off[r + 1]
        s = 0.0
        for i in range(a, b):
            j = i + 1 if i + 1 < b else a
            d = (p_lon[j] - p_lon[i] + math.pi) % (2 * math.pi) - math.pi
            s += (1.0 - 0.5 * (z[i] + z[j])) * d
        out[r] = s % (4 * math.pi)
    return out

@njit(cache=False)
def solid(p, off):
    out = np.zeros(len(off) - 1)
    for r in range(len(off) - 1):
        a, b = off[r], off[r + 1]
        cx = cy = cz = 0.0
        for i in range(a, b):
            cx += p[i, 0]; cy += p[i, 1]; cz += p[i, 2]
        n = math.sqrt(cx*cx + cy*cy + cz*cz) + 1e-300
        cx /= n; cy /= n; cz /= n
        s = 0.0
        for i in range(a, b):
            j = i + 1 if i + 1 < b else a
            ux, uy, uz = p[i, 0], p[i, 1], p[i, 2]
            vx, vy, vz = p[j, 0], p[j, 1], p[j, 2]
            t = cx*(uy*vz - uz*vy) + cy*(uz*vx - ux*vz) + cz*(ux*vy - uy*vx)
            d = 1.0 + cx*ux + cy*uy + cz*uz + ux*vx + uy*vy + uz*vz + cx*vx + cy*vy + cz*vz
            s += 2.0 * math.atan2(t, d)
        out[r] = s % (4 * math.pi)
    return out

w = world()
times = {}
def timed(obj, name, label):
    f = getattr(obj, name)
    def g(*a, **k):
        t = time.perf_counter(); out = f(*a, **k); times[label] = times.get(label, 0) + time.perf_counter() - t
        return out
    setattr(obj, name, g)
opts = MorphOptions(n_iter=300, stall_patience=None, show_progress=False)
create_flow_cartogram(w, "pop_est", options=opts, projection="sphere")  # compile
for o, n, label in ((sr.SphereRings, "density", "density (closure, rasterization, areas)"), (sr, "_emit", "of which closure"),
                    (SphereVelocityComputer, "compute", "Poisson solve"), (sr.SphereRings, "displace", "move vertices"),
                    (sr.SphereRings, "compute_areas", "areas")):
    timed(o, n, label)
t = time.perf_counter(); r = create_flow_cartogram(w, "pop_est", options=opts, projection="sphere"); total = time.perf_counter() - t
print(f"morph {total:.2f} s:", {k: f"{v:.2f}" for k, v in times.items()}, "iterations", r.snapshots.last().iteration)

state = sr.SphereRings(r.snapshots.last().geometry)
c = state.coords; lon = c[:, 0] / RADIUS; z = np.clip(c[:, 1] / RADIUS, -1, 1); p = sr._unit(c); off = state.ring_off
a, b = trapezoid(lon, z, off), solid(p, off)
for name, fn, args in (("straight on grid", trapezoid, (lon, z, off)), ("great circle", solid, (p, off))):
    t = time.perf_counter()
    for _ in range(300): fn(*args)
    print(f"area kernel, {name}: {(time.perf_counter()-t)*1000:.0f} ms per 300 iterations, {len(c)} vertices, {len(off)-1} rings")

# round trips through closed polygons
for label, s in (("input", sr.SphereRings(to_plane(w).geometry.values)), ("morphed", state)):
    for how, geometries in (("closed plane polygons", s.geometries()), ("longitude and latitude", to_plane(gpd.GeoDataFrame(geometry=list(from_plane(s.geometries())), crs=4326)).geometry.values)):
        back = sr.SphereRings(geometries)
        same_n = len(back.ring_off) == len(s.ring_off) and np.array_equal(back.ring_off, s.ring_off)
        moved = sum(not np.allclose(s.coords[s.ring_off[i]] , back.coords[back.ring_off[i]], atol=1) for i in range(len(s.ring_off) - 1)) if len(back.ring_off) == len(s.ring_off) else None
        print(f"{label} via {how}: vertices {len(s.coords)} -> {len(back.coords)}, rings {len(s.ring_off)-1} -> {len(back.ring_off)-1}, rings with another first vertex {moved}")

blocks = gpd.GeoDataFrame({"v": [1, 1e5, 1, 1]}, geometry=shapely.segmentize([shapely.box(x, 65, x + 10, 75) for x in (0, 10, 20, 30)], 1.0), crs=4326)
def branch(self, value):
    area = sr._ring_areas(value[:, 0], value[:, 1], self.ring_off, self.exterior)[0]
    previous = self._ring_area + self.whole * sr._SPHERE
    new = previous + (area - previous + sr._SPHERE / 2) % sr._SPHERE - sr._SPHERE / 2
    self._coords, self._ring_area, self.whole = value, area, np.round((new - area) / sr._SPHERE).astype(np.int64)
for name, setter in (("current", sr.SphereRings.coords.fset), ("branch tracked", branch)):
    sr.SphereRings.coords = property(sr.SphereRings.coords.fget, setter)
    try:
        res = create_flow_cartogram(blocks, "v", projection="sphere", options=MorphOptions(grid=32, show_progress=False))
        g = res.to_geodataframe()
        print(f"four blocks, {name}: returns; max area error {res.get_errors().max_error_pct:.0f}%, output areas / earth", np.round(g.to_crs(8857).area.to_numpy() / (4*np.pi*RADIUS**2), 4))
    except ValueError as e:
        print(f"four blocks, {name}: {e}")
