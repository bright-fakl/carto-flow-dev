"""State at which a long run still raises with pull request 416."""
import numpy as np
from common import world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.flow_cartogram import sphere_rings as sr
from carto_flow.geo_utils.plane import RADIUS

orig = sr.SphereRings.coords.fset
def fset(self, value):
    try:
        orig(self, value)
    except ValueError:
        area = sr._ring_areas(value[:, 0], value[:, 1], self.ring_off, self.exterior)[0]
        jump = np.round((area - self._ring_area) / sr._SPHERE)
        for r in np.flatnonzero(jump != 0):
            a, b = self.ring_off[r], self.ring_off[r + 1]
            x, y = value[a:b, 0] / RADIUS, value[a:b, 1] / RADIUS
            lat = np.degrees(np.arcsin(np.clip(y, -1, 1)))
            dl = (np.diff(np.append(x, x[0])) + np.pi) % (2 * np.pi) - np.pi
            print(f"ring {r}: exterior {bool(self.exterior[r])}, vertices {b-a}, jump {int(jump[r])} spheres, area/sphere before {self._ring_area[r]/sr._SPHERE:.3f} after {area[r]/sr._SPHERE:.3f}, "
                  f"lat {lat.min():.0f} to {lat.max():.0f}, longest dlon step {np.degrees(np.abs(dl).max()):.0f} deg, winding {int(np.round(dl.sum()/2/np.pi))}")
        raise
sr.SphereRings.coords = property(sr.SphereRings.coords.fget, fset)
w = world(); w = w[w.gdp_md_est > 0].reset_index(drop=True)
for grid, mode in ((64, "flow"), (64, None)):
    try:
        create_flow_cartogram(w, "gdp_md_est", projection="sphere", options=MorphOptions(grid=grid, component_scaling=mode, stall_patience=None, n_iter=3500, show_progress=False))
        print("completed")
    except ValueError as e:
        print(grid, mode, e)
