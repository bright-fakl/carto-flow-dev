"""The strait without St. Lawrence Island, and with plain sphere mode (sphere world, 512, ratio input)."""
import pickle

import numpy as np
import shapely

from common import RADIUS, RESULTS, from_plane, rules, so, sphere_run

names, geoms, values = so.load("world")
us = names.index("United States of America")
parts = shapely.get_parts(geoms[us])
at = np.array([from_plane([p])[0].representative_point().coords[0] for p in parts])
island = (np.mod(at[:, 0], 360) > 187) & (np.mod(at[:, 0], 360) < 193) & (at[:, 1] > 62) & (at[:, 1] < 64.5)
without = list(geoms)
without[us] = shapely.multipolygons(list(parts[~island]))
cart = sphere_run(without, values, 512, "ratio", rules.labels(without, "own", RADIUS))
out = list(cart.get_geometry())
pickle.dump(dict(out=list(from_plane(out))), open(RESULTS / "bering_without_island.pkl", "wb"))
print(island.sum(), "island removed:", cart.status.name, cart.get_errors().max_error_pct)
