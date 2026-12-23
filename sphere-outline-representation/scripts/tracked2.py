"""As tracked.py, keeping the number of whole spheres of each ring, and reporting how impossible the states get."""
import numpy as np, shapely
from common import world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.flow_cartogram import sphere_rings as sr

stats = {}
def fset(self, value):
    area = sr._ring_areas(value[:, 0], value[:, 1], self.ring_off, self.exterior)[0]
    previous = self._ring_area + self.whole * sr._SPHERE
    new = previous + (area - previous + sr._SPHERE / 2) % sr._SPHERE - sr._SPHERE / 2
    whole = np.round((new - area) / sr._SPHERE).astype(np.int64)
    stats["n"] += 1
    signed = np.where(self.exterior, new, -new) / sr._SPHERE
    bad = (signed > 1.0 + 1e-9) | (signed < -0.01)
    if bad.any() and stats["first"] is None:
        stats["first"] = stats["n"]
    stats["max"] = max(stats["max"], int(bad.sum()))
    stats["whole"] = max(stats["whole"], int(np.abs(whole).max()))
    self._coords, self._ring_area, self.whole = value, area, whole

original = sr.SphereRings.coords.fset
w = world(); w = w[w.gdp_md_est > 0].reset_index(drop=True)
def go(options, setter):
    sr.SphereRings.coords = property(sr.SphereRings.coords.fget, setter)
    stats.update(n=0, first=None, max=0, whole=0)
    r = create_flow_cartogram(w, "gdp_md_est", projection="sphere", options=options)
    g = r.to_geodataframe()
    target = (w.gdp_md_est / w.gdp_md_est.sum()).to_numpy()
    a = g.to_crs(8857).area.to_numpy()
    err = np.abs((a / a.sum()) / target - 1)
    return r, g, err

opts = MorphOptions(grid=64, show_progress=False)
_, g0, _ = go(opts, original); _, g1, _ = go(opts, fset)
print("default run, grid 64: identical output:", bool(np.all(shapely.equals_exact(g0.geometry.values, g1.geometry.values, 0))))
for mode in ("flow", None):
    options = MorphOptions(grid=64, component_scaling=mode, stall_patience=None, n_iter=3500, show_progress=False)
    r, g, err = go(options, fset)
    print(f"{mode}: status {r.status}; first iteration with a ring area outside [0, sphere] {stats['first']}, most such rings {stats['max']}, "
          f"largest |whole| {stats['whole']}; returned: median error {np.median(err)*100:.1f}%, mean {err.mean()*100:.1f}%, iteration {r.snapshots.last().iteration}, invalid {(~g.is_valid).sum()}")
