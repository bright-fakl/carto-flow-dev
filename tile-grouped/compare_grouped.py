"""tile_count and group_by: tiles layout against mosaic (and grid for tile_count).

Run from a carto-flow checkout that has the tiles layout::

    uv run python compare_grouped.py [case ...]     # writes results_<case>.json, runs_<case>.pkl
"""
import json
import pickle
import sys
import time
import warnings

import numpy as np
import shapely
from scipy.spatial import cKDTree

import cases as K
from cases import C
from carto_flow.geo_utils.adjacency import find_bordering_pairs
from carto_flow.symbol_cartogram import GridBasedLayout, MosaicLayout, TileLayout, create_symbol_cartogram


def variants(mode):
    v = [("grid", GridBasedLayout, dict(tiling="hexagon"))] if mode == "tile_count" else []
    v += [("mosaic", MosaicLayout, dict(tiling="hexagon")),
          ("tiles c=.25", TileLayout, dict(tiling="hexagon", compactness=0.25)),
          ("tiles default", TileLayout, dict(tiling="hexagon")),
          ("tiles c=1", TileLayout, dict(tiling="hexagon", compactness=1.0))]
    if mode == "tile_count":
        v += [("grid square", GridBasedLayout, dict(tiling="square"))]
    v += [("mosaic square", MosaicLayout, dict(tiling="square")),
          ("tiles square", TileLayout, dict(tiling="square"))]
    return v


def run(data, cls, kw):
    arg = {data["mode"]: data["col"]}
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        t0 = time.perf_counter()
        r = create_symbol_cartogram(data["gdf"], layout=cls(**kw), show_progress=False, **arg)
        dt = time.perf_counter() - t0
    lr = r.layout_result
    tr = lr.tiling_result
    pos = np.array([t.position for t in lr.transforms])
    tile = cKDTree(np.asarray(tr.centers)).query(pos)[1]
    src = np.arange(len(tile)) if lr.source_indices is None else np.asarray(lr.source_indices)
    geom_of_tile = np.full(len(tr.centers), -1)
    geom_of_tile[tile] = src
    msgs = sorted({str(w.message)[:160] for w in caught if issubclass(w.category, UserWarning)})
    return geom_of_tile, tr, dt, msgs, len(tile) - len(set(tile.tolist()))


def holes(used, adj):
    """Unused tiles enclosed by used tiles."""
    adj = adj.tocsr()
    deg = np.diff(adj.indptr)
    reach = ~used & (deg < deg.max())
    while True:
        new = ~used & ~reach & (adj @ reach.astype(int) > 0)
        if not new.any():
            return int((~used & ~reach).sum())
        reach |= new


if __name__ == "__main__":
    for case in sys.argv[1:] or K.CASES:
        data = K.load(case)
        gdf = data["gdf"]
        geoms = K.geometries(gdf)
        pairs = find_bordering_pairs(geoms)
        want = gdf[data["col"]].to_numpy() if data["mode"] == "tile_count" else np.ones(len(gdf), int)
        if data["mode"] == "group_by":
            ugeoms = [shapely.union_all([geoms[i] for i in np.flatnonzero(data["group"] == u)]) for u in range(len(data["labels"]))]
            upairs = find_bordering_pairs(ugeoms)
            same = [p for p in pairs if data["group"][p[0]] == data["group"][p[1]]]
        rows, runs = [], {}
        for name, cls, kw in variants(data["mode"]):
            try:
                got, tr, dt, msgs, shared = run(data, cls, kw)
            except Exception as e:  # report the failure and continue with the other layouts
                rows.append(dict(case=case, variant=name, error=f"{type(e).__name__}: {e}"[:300]))
                print(case, name, rows[-1]["error"], flush=True)
                continue
            count = np.bincount(got[got >= 0], minlength=len(gdf))
            row = dict(case=case, variant=name, seconds=dt, warnings=msgs, wrong_count=int((count != want).sum()),
                       unplaced=int((count == 0).sum()), shared_tiles=int(shared), holes=holes(got >= 0, tr.adjacency))
            member = C.metrics(got, tr, geoms, pairs)
            if data["mode"] == "tile_count":
                row["regions"] = member
            else:
                unit = np.where(got >= 0, data["group"][np.maximum(got, 0)], -1)
                row["groups"] = C.metrics(unit, tr, ugeoms, upairs)
                row["members"] = member
                touch = set()
                adj = tr.adjacency.tocoo()
                for a, b in zip(got[adj.row], got[adj.col]):
                    if a >= 0 and b >= 0:
                        touch.add((a, b))
                row["within_touch"] = float(np.mean([(a, b) in touch or (b, a) in touch for a, b, _ in same])) if same else None
            rows.append(row)
            runs[name] = (got, tr)
            m = row.get("regions") or row["groups"]
            line = (f"{case:12s} {name:14s} {dt:5.1f}s wrong {row['wrong_count']} unplaced {row['unplaced']} holes {row['holes']} | "
                    f"split {m['split']}/{m['stray']} disp {m['disp_mean']:.2f}/{m['disp_max']:.1f} touch {m['touch']:.2f} false {m['false']}")
            if data["mode"] == "group_by":
                x = row["members"]
                line += f" || member disp {x['disp_mean']:.2f}/{x['disp_max']:.1f} touch {x['touch']:.2f} within {row['within_touch']:.2f} false {x['false']}"
            print(line, flush=True)
            for w in msgs:
                print("      warning:", w, flush=True)
        json.dump(rows, open(K.HERE / f"results_{case}.json", "w"), indent=1)
        pickle.dump(runs, open(K.HERE / f"runs_{case}.pkl", "wb"))
