"""component_flow.py, hooked into the morph loop, against the prototype gcomp.py with the same components.

    python check_module.py world|us|shapes grid
"""

import sys

import numpy as np
import shapely

from common import flat_run, synthetic, degenerate, cases
import gcomp

if __name__ == "__main__":
    case, grid = sys.argv[1], int(sys.argv[2])
    if case == "shapes":
        todo = synthetic() + degenerate()
    else:
        g, v, _ = cases.load(case)
        todo = [(case, g, v)]
    for title, geoms, values in todo:
        for form in ("log", "ratio"):
            a, _ = gcomp.morph(geoms, values, grid=grid, n_iter=2000, width="total", floor_cells=1.5, motion="fit", inputs=form)
            width = gcomp.block_width(geoms, "total")
            b = flat_run(geoms, values, grid, form, gcomp.components(geoms, width, 2.66 * width)[0], current_reach=True)
            x, y = (shapely.get_coordinates(np.array(list(c.get_geometry()), dtype=object)) for c in (a, b))
            diff = np.abs(x - y).max() if x.shape == y.shape else np.nan
            print(f"{title} {grid} {form}: prototype {a.status.name.lower()} {a.niterations} it max {a.get_errors().max_error_pct:.3g}% | "
                  f"module {b.status.name.lower()} {b.niterations} it max {b.get_errors().max_error_pct:.3g}% | "
                  f"largest vertex difference {diff:.3g} (map extent {np.ptp(x, axis=0).max():.3g})", flush=True)
