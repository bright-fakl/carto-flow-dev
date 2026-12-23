"""Check of the face handling: caps that hold whole faces of the cube, and their complements."""

import numpy as np

from carto_flow.flow_cartogram.density import _coverage_kernel

import grids
from caps import circle

g = grids.cubed(64)
for center in ([0.0, 0.0, -1.0], [1.0, 1.0, 1.0], [0.2, -0.9, 0.3]):
    for degrees in (40, 70, 110, 150):
        c = grids.unit(np.array(center))
        ring = circle(c, np.radians(degrees))
        area = 2 * np.pi * (1 - np.cos(np.radians(degrees)))
        cover = grids.cubed_coverage([ring], [True], [area], 64, _coverage_kernel)
        print(center, degrees, "relative area error", abs((cover.ravel() * g["area"]).sum() / area - 1),
              "cover range", cover.min(), cover.max())  # fmt: skip
