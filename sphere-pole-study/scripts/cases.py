"""The four test cases as regions on the sphere with values."""
import numpy as np, warnings
from spherelib import region_area, regions_from_gdf, voronoi_case

def load(name):
    warnings.filterwarnings("ignore")
    from carto_flow.data import load_world
    if name in ("T1", "T0"):
        w = load_world(max_segment_length=2.0)
        if name == "T0":
            lat = np.array([g.representative_point().y for g in w.geometry])
            w = w[np.abs(lat) < 30].reset_index(drop=True)
        regs = regions_from_gdf(w)
        if name == "T1":
            return regs, w.pop_est.to_numpy(float), list(w.name)
        a = np.array([region_area(r) for r in regs])
        return regs, a * 2 ** np.random.default_rng(0).uniform(-1, 1, len(a)), list(w.name)
    regs = voronoi_case(80, 1, 1.5)
    a = np.array([region_area(r) for r in regs])
    names = ["north cap", "south cap"] + [f"cell {i}" for i in range(2, len(regs))]
    if name == "T2":
        return regs, a * 2 ** np.random.default_rng(2).uniform(-1, 1, len(a)), names
    v = a * 2 ** np.random.default_rng(3).uniform(-0.5, 0.5, len(a))
    v[0], v[1] = 8 * a[0], a[1] / 8
    return regs, v, names

DESCRIPTION = {
    "T1": "world countries with Antarctica, population",
    "T2": "whole sphere, 82 Voronoi cells, one on each pole, values area x 2^U(-1,1)",
    "T3": "whole sphere; north cap grows x8, south cap shrinks x1/8, others area x 2^U(-0.5,0.5)",
    "T0": "control: countries with |latitude| < 30, area x 2^U(-1,1)",
}
