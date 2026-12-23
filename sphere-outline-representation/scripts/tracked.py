"""Area of every ring taken as the branch (modulo one sphere) nearest to its last area: no raise, no pole choice."""
import sys
import numpy as np, geopandas as gpd, shapely
from common import world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.flow_cartogram import sphere_rings as sr

def fset(self, value):
    area = sr._ring_areas(value[:, 0], value[:, 1], self.ring_off, self.exterior)[0]
    previous = self._ring_area + self.whole * sr._SPHERE
    new = previous + (area - previous + sr._SPHERE / 2) % sr._SPHERE - sr._SPHERE / 2
    self._coords, self._ring_area, self.whole = value, new, np.zeros_like(self.whole)

original = sr.SphereRings.coords.fset

def run(frame, col, options, label):
    for name, setter in (("current", original), ("branch tracked", fset)):
        sr.SphereRings.coords = property(sr.SphereRings.coords.fget, setter)
        try:
            r = create_flow_cartogram(frame, col, projection="sphere", options=options)
            g = r.to_geodataframe()
            print(f"{label}, {name}: returns, status {r.status}, invalid output regions {(~g.is_valid).sum()}")
        except Exception as e:
            print(f"{label}, {name}: {type(e).__name__}: {str(e)[:110]}")

blocks = gpd.GeoDataFrame({"v": [1, 1e5, 1, 1]}, geometry=[shapely.box(x, 65, x + 10, 75) for x in (0, 10, 20, 30)], crs=4326)
run(blocks, "v", MorphOptions(grid=32, show_progress=False), "four blocks, grid 32")
w = world(); w = w[w.gdp_md_est > 0].reset_index(drop=True)
for mode in ("flow", None):
    run(w, "gdp_md_est", MorphOptions(grid=64, component_scaling=mode, stall_patience=None, n_iter=3500, show_progress=False), f"issue 406 world GDP, grid 64, {mode}")
