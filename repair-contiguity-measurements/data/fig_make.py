"""fig_make.py VERSION: run two cases and pickle final cells + group labels + remaining satellites."""

import pickle
import sys
import warnings

import numpy as np
from scipy.cluster.vq import kmeans2

warnings.simplefilter("ignore")
from carto_flow.data import load_us_census, load_world
from carto_flow.voronoi_cartogram import TopologyRepair, VoronoiOptions, create_voronoi_cartogram

version = sys.argv[1]
out = {}


def groups(gdf, k, seed):
    xy = np.array([[p.x, p.y] for p in gdf.geometry.centroid])
    xyn = (xy - xy.mean(0)) / xy.std()
    return kmeans2(xyn, k, minit="++", seed=seed)[1]


def pack(cells, g, a):
    return ([c.wkb for c in cells], [int(x) for x in g["_grp"]], len(a.discontiguous_groups),
            [lab for _, ls in a.discontiguous_groups for lab in ls])


w = load_world()
g = w[w.continent == "Europe"].copy().reset_index(drop=True)
g["_grp"] = groups(g, 6, 2)
opts = VoronoiOptions(fix_topology=TopologyRepair(every=5, group_contiguity=True, adjacency=False, orientation=False))
r = create_voronoi_cartogram(g, options=opts, group_by="_grp")
out["europe"] = pack(r.cells, g, r.analyze_topology("_grp"))

s = load_us_census(level="state").reset_index(drop=True)
s["_grp"] = groups(s, 12, 0)
r = create_voronoi_cartogram(s, weights="Population", group_by="_grp")
rep = r.repair_topology("_grp")
out["us_states"] = pack(rep.cartogram.cells, s, rep.cartogram.analyze_topology("_grp"))
pickle.dump(out, open(f"measurements/c7/data/fig_{version}.pkl", "wb"))
