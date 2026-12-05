"""Inputs, supplied matrices and runs shared by measure.py and figs.py."""
import time
import warnings

import numpy as np
import shapely
from scipy.sparse import csr_array
from scipy.sparse.csgraph import shortest_path
from scipy.spatial import cKDTree

import harness as H
from carto_flow.geo_utils.adjacency import find_bordering_pairs
from carto_flow.symbol_cartogram import TileLayout, create_symbol_cartogram
from carto_flow.symbol_cartogram.adjacency import compute_adjacency

PLAIN = ["states", "co:Washington", "co:South Carolina", "europe"]
GROUPED = ["divisions", "regions", "group:newengland", "group:midatlantic", "group:southwest"]
LINK_COUNT = {"states": 10, "co:Washington": 8, "co:South Carolina": 8}
HAND = {  # states: links added and removed by name
    "add": [("New York", "Rhode Island"), ("New Jersey", "Connecticut"), ("Michigan", "Illinois"),
            ("Michigan", "Minnesota"), ("Virginia", "Delaware"), ("Kansas", "Texas")],
    "remove": [("California", "Arizona"), ("Idaho", "Montana"), ("Missouri", "Tennessee"), ("Pennsylvania", "Ohio"),
               ("Georgia", "Florida")],
}
FAR = [("California", "New York"), ("Washington", "Florida"), ("Texas", "Maine")]
SEA = {"uk-france": [("United Kingdom", "France")], "denmark-sweden": [("Denmark", "Sweden")],
       "iceland-norway": [("Iceland", "Norway")],
       "all three": [("United Kingdom", "France"), ("Denmark", "Sweden"), ("Iceland", "Norway")]}


def key(a, b):
    return (min(int(a), int(b)), max(int(a), int(b)))


def matrix_of(n, pairs):
    out = np.zeros((n, n))
    for a, b in pairs:
        out[a, b] = out[b, a] = 1.0
    return out


def pairs_of(matrix):
    s = np.maximum(matrix, matrix.T)
    return {key(a, b) for a, b in zip(*np.nonzero(np.triu(s, 1)))}


def borders(gdf):
    geoms = list(shapely.make_valid(np.asarray(list(gdf.geometry), dtype=object)))
    return {key(a, b) for a, b, _ in find_bordering_pairs(geoms)}


def run(data, matrix=None):
    kw = {} if data["mode"] == "plain" else {data["mode"]: data["col"]}
    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        t0 = time.perf_counter()
        lr = create_symbol_cartogram(data["gdf"], layout=TileLayout(), adjacency=matrix, show_progress=False,
                                     **kw).layout_result
        seconds = time.perf_counter() - t0
    tr = lr.tiling_result
    pos = np.array([t.position for t in lr.transforms])
    tile = cKDTree(np.asarray(tr.centers)).query(pos)[1]
    src = np.arange(len(tile)) if lr.source_indices is None else np.asarray(lr.source_indices)
    got = np.full(len(tr.centers), -1)
    got[tile] = src
    where = np.empty(len(data["gdf"]), dtype=int)
    where[src] = tile
    return dict(got=got, where=where, tr=tr, seconds=seconds)


def touching(r, pairs):
    adj = r["tr"].adjacency.tocsr()
    return {p for p in pairs if adj[r["where"][p[0]], r["where"][p[1]]]}


def random_edit(n, original, k, seed):
    """k added pairs of regions two borders apart and k removed bordering pairs."""
    hops = shortest_path(csr_array(matrix_of(n, original)), unweighted=True, directed=False)
    near = [(a, b) for a in range(n) for b in range(a + 1, n) if hops[a, b] == 2]
    rng = np.random.default_rng(seed)
    add = [near[i] for i in rng.choice(len(near), k, replace=False)]
    ordered = sorted(original)
    drop = [ordered[i] for i in rng.choice(len(ordered), k, replace=False)]
    return add, drop
