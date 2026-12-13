"""The close squares and the two combs."""
import shapely
from shapely.geometry import box
import bench as b
from carto_flow.geo_utils.prescale import compute_connected_components


def cases():
    out = list(b.load("syn3,syn2"))
    base = next(c for c in out if c["case"] == "syn2")
    lower = shapely.union_all([box(0, 0, 10, 1)] + [box(2 * k, 1, 2 * k + 1 - 0.02, 6) for k in range(5)])
    upper = shapely.union_all([box(0, 7, 10, 8)] + [box(2 * k + 1, 1.02, 2 * k + 2 - 0.02, 7) for k in range(5)])
    g = [lower, upper, *base["geoms"][2:]]
    out.append(dict(case="comb0.02", geoms=g, values=base["values"], comps=compute_connected_components(g)[1], shapes=[]))
    return out
