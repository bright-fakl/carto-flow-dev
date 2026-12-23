import numpy as np
from carto_flow.data import load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.flow_cartogram.sphere_rings import SphereRings
from carto_flow.geo_utils.plane import RADIUS, to_plane

def world():
    w = load_world()
    return w[(w.pop_est > 0) & (w.continent != "Seven seas (open ocean)")].reset_index(drop=True)

def states():
    w = world()
    morph = create_flow_cartogram(w, "pop_est", options=MorphOptions(show_progress=False), projection="sphere")
    return w, {"input": SphereRings(to_plane(w).geometry.values), "morphed": SphereRings(morph.snapshots.last().geometry)}, morph

def rings(sr):
    """(lon, z) per ring of the stored state: no closure along a pole."""
    c = sr.coords
    for r, (a, b) in enumerate(zip(sr.ring_off[:-1], sr.ring_off[1:])):
        yield r, c[a:b, 0] / RADIUS, np.clip(c[a:b, 1] / RADIUS, -1, 1)
