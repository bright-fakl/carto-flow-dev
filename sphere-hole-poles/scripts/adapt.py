"""Experiment only: split ring edges longer than *max_deg* every *every* iterations of a sphere run."""
import numpy as np
from carto_flow.flow_cartogram import sphere_rings as sr


def densify(rings, max_rad):
    xy, off = rings.coords, rings.ring_off
    pieces, new_off = [], [0]
    for r in range(len(off) - 1):
        a, b = off[r], off[r + 1]
        ring = xy[a:b]
        end = np.array([sr._closing_x(xy[:, 0], xy[:, 1], a, b), ring[0, 1]])
        nxt = np.vstack([ring[1:], end])
        u, v = sr._unit(ring), sr._unit(nxt)
        n = np.maximum(np.ceil(np.arccos(np.clip((u * v).sum(1), -1, 1)) / max_rad), 1).astype(int)
        t = np.concatenate([np.arange(k) / k for k in n])[:, None]
        start, stop = np.repeat(ring, n, axis=0), np.repeat(nxt, n, axis=0)
        pieces.append(start + (stop - start) * t)
        new_off.append(new_off[-1] + int(n.sum()))
    new = np.vstack(pieces)
    rings.ring_off = np.asarray(new_off, np.int64)
    rings._coords = new
    rings._ring_area = sr._ring_areas(new[:, 0], new[:, 1], rings.ring_off, rings.exterior)[0]


class Adapt:
    def __init__(self, max_deg, every=10):
        self.max_rad, self.every, self.it = np.radians(max_deg), every, 0
        self.layouts = {}

    def install(self):
        orig = sr.SphereRings.coords
        adapt = self

        def setter(rings, value):
            if len(value) != len(rings.coords):  # restore of an earlier iterate (end of the run)
                rings.ring_off, rings._ring_area, rings.whole = adapt.layouts[len(value)]
                rings._coords = value
                return
            orig.fset(rings, value)
            adapt.it += 1
            if adapt.it % adapt.every == 0 and len(rings.coords) < 400_000:
                densify(rings, adapt.max_rad)
            adapt.layouts[len(rings.coords)] = (rings.ring_off, rings._ring_area, rings.whole)

        sr.SphereRings.coords = property(orig.fget, setter)
