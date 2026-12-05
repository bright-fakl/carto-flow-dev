"""Error rates and run time of the tiles layout over a broad set of inputs.

Run from a carto-flow checkout with the tiles layout::

    uv run python harness.py out.json [case ...]
"""
import json
import os
import pickle
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
for p in ("tile-layout-pr", "tile-grouped", "tile-design-study", "tile-rules-prototype"):
    sys.path.insert(0, str(HERE.parent / p))

from carto_flow.data import load_us_census, load_world  # noqa: E402
from carto_flow.geo_utils.adjacency import find_bordering_pairs  # noqa: E402
from carto_flow.symbol_cartogram import MosaicLayout, TileLayout, create_symbol_cartogram  # noqa: E402
from carto_flow.symbol_cartogram.layouts.tiles._allocation import land_parts  # noqa: E402

# ---------------------------------------------------------------- inputs
USED_PLAIN = ["states", "europe", "africa", "s-america", "asia", "n-america", "ny", "ca", "tx", "fl", "pa"]
NEW_DISTRICTS = ["Illinois", "Ohio", "Georgia", "Michigan", "North Carolina", "New Jersey", "Virginia", "Washington",
                 "Arizona", "Massachusetts", "Indiana", "Tennessee"]
NEW_COUNTIES = ["Massachusetts", "New Hampshire", "Vermont", "Maine", "New Jersey", "Maryland", "Arizona", "Oregon",
                "Washington", "South Carolina"]
GROUP_SETS = {"newengland": ["Connecticut", "Maine", "Massachusetts", "New Hampshire", "Rhode Island", "Vermont"],
              "midatlantic": ["New York", "New Jersey", "Pennsylvania"],
              "southwest": ["Arizona", "New Mexico", "Utah", "Colorado"],
              "greatlakes": ["Michigan", "Wisconsin", "Illinois"]}
COUNTY_POP = ["Washington", "Arizona", "Massachusetts", "Maryland"]

PLAIN = USED_PLAIN + [f"cd:{s}" for s in NEW_DISTRICTS] + [f"co:{s}" for s in NEW_COUNTIES]
GROUPED = ["districts", "divisions", "regions", "world"] + [f"group:{k}" for k in GROUP_SETS]
COUNTED = ["seats", "europe-pop", "samerica-pop", "africa-pop"] + [f"pop:{s}" for s in COUNTY_POP]


def _counties(states):
    g = load_us_census(level="county", population=True, contiguous_only=True, simplify=1000)
    return g[g["State Name"].isin(states)].to_crs("ESRI:102003").reset_index(drop=True)


def load(case):
    """gdf, mode (plain, group_by, tile_count), column, unit index of each row."""
    import cases as G
    import common as K

    if case in USED_PLAIN:
        d = K.load(case)
        u = np.asarray(d["unit_of_geom"])
        assert (u == np.arange(len(u))).all()
        return dict(gdf=d["gdf"], mode="plain")
    if case.startswith("cd:"):
        d = load_us_census(level="congressional_district", population=True, contiguous_only=True, simplify=1000)
        return dict(gdf=d[d["State Name"] == case[3:]].to_crs("ESRI:102003").reset_index(drop=True), mode="plain")
    if case.startswith("co:"):
        return dict(gdf=_counties([case[3:]]), mode="plain")
    if case in ("seats", "europe-pop", "samerica-pop", "districts", "divisions"):
        d = G.load(case)
        out = dict(gdf=d["gdf"], mode=d["mode"], col=d["col"])
        if d["mode"] == "group_by":
            out["unit"] = d["group"]
        return out
    if case == "africa-pop":
        d = G.C.load_case("africa")
        g = d["gdf"].copy()
        g["n"] = G.shares(g.pop_est, 150)
        return dict(gdf=g, mode="tile_count", col="n")
    if case.startswith("pop:"):
        g = _counties([case[4:]])
        g["n"] = G.shares(g["Population"], 4 * len(g))
        return dict(gdf=g, mode="tile_count", col="n")
    if case == "regions":
        g = load_us_census(population=True, contiguous_only=True).reset_index(drop=True)
        col = "Region"
    elif case == "world":
        g = load_world()
        g = g[~g.continent.isin(["Antarctica", "Seven seas (open ocean)"])].to_crs("ESRI:54030").reset_index(drop=True)
        col = "continent"
    else:
        g = _counties(GROUP_SETS[case[6:]])
        col = "State Name"
    names = list(dict.fromkeys(g[col]))
    return dict(gdf=g, mode="group_by", col=col, unit=np.array([names.index(v) for v in g[col]]))


# ---------------------------------------------------------------- run and measure
def default_layout():
    """LAYOUT environment variable: tiles (default), tiles-c1, mosaic."""
    name = os.environ.get("LAYOUT", "tiles")
    if name == "mosaic":
        return MosaicLayout(tiling="hexagon")
    return TileLayout(compactness=1.0) if name == "tiles-c1" else TileLayout()


def run(data, layout=None):
    kw = {} if data["mode"] == "plain" else {data["mode"]: data["col"]}
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        t0 = time.perf_counter()
        lr = create_symbol_cartogram(data["gdf"], layout=layout or default_layout(), show_progress=False, **kw).layout_result
        dt = time.perf_counter() - t0
    tr = lr.tiling_result
    pos = np.array([t.position for t in lr.transforms])
    tile = cKDTree(np.asarray(tr.centers)).query(pos)[1]
    src = np.arange(len(tile)) if lr.source_indices is None else np.asarray(lr.source_indices)
    geom_of_tile = np.full(len(tr.centers), -1)
    geom_of_tile[tile] = src
    msgs = sorted({str(w.message)[:120] for w in caught if issubclass(w.category, UserWarning)})
    return geom_of_tile, tr, dt, msgs


def pieces_of(tiles, nbrs):
    members, seen, out = set(tiles), set(), []
    for t in tiles:
        if t in seen:
            continue
        seen.add(t)
        stack, got = [t], [t]
        while stack:
            for y in nbrs[stack.pop()]:
                if y in members and y not in seen:
                    seen.add(y)
                    stack.append(y)
                    got.append(y)
        out.append(got)
    return sorted(out, key=len, reverse=True)


def measure(data, got, tr):
    geoms = list(shapely.make_valid(np.asarray(list(data["gdf"].geometry), dtype=object)))
    n = len(geoms)
    adj = tr.adjacency.tocsr()
    nbrs = [adj.indices[adj.indptr[t] : adj.indptr[t + 1]].tolist() for t in range(adj.shape[0])]
    count = np.bincount(got[got >= 0], minlength=n)
    want = data["gdf"][data["col"]].to_numpy() if data["mode"] == "tile_count" else np.ones(n, int)
    out = dict(n=n, tiles=int(want.sum()), unplaced=int((count == 0).sum()), wrong_count=int((count != want).sum()))

    if data["mode"] == "plain":
        unit = land_parts(geoms)[1]  # a "unit" is a land mass
        ugeoms = [shapely.union_all([geoms[i] for i in np.flatnonzero(unit == u)]) for u in range(unit.max() + 1)]
    else:
        unit = np.asarray(data["unit"]) if data["mode"] == "group_by" else np.arange(n)
        ugeoms = [shapely.union_all([geoms[i] for i in np.flatnonzero(unit == u)]) for u in range(unit.max() + 1)]
    # separate land areas of each unit: that many pieces are correct
    allowed = [1 if data["mode"] == "plain" else len(land_parts(list(shapely.get_parts(g)))[0]) for g in ugeoms]
    tile_unit = np.where(got >= 0, unit[np.maximum(got, 0)], -1)
    split = stray = 0
    for u in range(len(ugeoms)):
        tiles = np.flatnonzero(tile_unit == u).tolist()
        p = pieces_of(tiles, nbrs)
        if len(p) > allowed[u]:
            split += 1
        stray += sum(len(x) for x in p[allowed[u] :])
    out.update(units=len(ugeoms), split=split, stray=stray)

    # contacts between regions
    pairs = {(int(a), int(b)): w for a, b, w in find_bordering_pairs(geoms)}
    touch = set()
    for t in np.flatnonzero(got >= 0):
        for u in nbrs[t]:
            if got[u] >= 0 and got[u] != got[t]:
                touch.add((int(min(got[t], got[u])), int(max(got[t], got[u]))))
    kept = [p for p in pairs if p in touch]
    has = {i for p in pairs for i in p}
    out.update(pairs=len(pairs), kept=len(kept), lone=len(has - {i for p in kept for i in p}), with_neighbors=len(has),
               false=len(touch - set(pairs)))
    # enclosed empty tiles
    used = got >= 0
    deg = np.diff(adj.indptr)
    reach = ~used & (deg < deg.max())
    while True:
        new = ~used & ~reach & (adj @ reach.astype(int) > 0)
        if not new.any():
            break
        reach |= new
    inner = np.flatnonzero(~used & ~reach)
    land = shapely.union_all(geoms)
    shapely.prepare(land)
    cover = [shapely.area(shapely.intersection(tr.polygons[t], land)) / shapely.area(tr.polygons[t]) for t in inner]
    out.update(holes=len(inner), land_holes=int(sum(c > 0.5 for c in cover)))
    return out


if __name__ == "__main__" and sys.argv[1] == "--summary":
    pass
elif __name__ == "__main__":
    out_file = Path(sys.argv[1])
    names = sys.argv[2:] or PLAIN + GROUPED + COUNTED
    rows = json.loads(out_file.read_text()) if out_file.exists() else {}
    runs_file = out_file.with_suffix(".pkl")
    runs = pickle.loads(runs_file.read_bytes()) if runs_file.exists() else {}
    for name in names:
        data = load(name)
        try:
            got, tr, dt, msgs = run(data)
        except Exception as e:
            print(name, "FAILED", type(e).__name__, str(e)[:200], flush=True)
            rows[name] = dict(error=str(e)[:200], mode=data["mode"])
            continue
        row = dict(mode=data["mode"], seconds=dt, warnings=msgs, **measure(data, got, tr))
        rows[name] = row
        runs[name] = got
        print(f"{name:22s} {row['mode']:10s} n {row['n']:4d} {dt:6.1f}s split {row['split']}/{row['units']} stray {row['stray']} "
              f"unplaced {row['unplaced']} wrong {row['wrong_count']} lone {row['lone']} touch {row['kept']}/{row['pairs']} "
              f"false {row['false']} holes {row['holes']}({row['land_holes']}) {' | '.join(m[:50] for m in msgs)}", flush=True)
        out_file.write_text(json.dumps(rows, indent=1))
        runs_file.write_bytes(pickle.dumps(runs))


def summarize(path):
    rows = json.loads(Path(path).read_text())
    for mode in ("plain", "group_by", "tile_count"):
        r = [v for v in rows.values() if v["mode"] == mode and "error" not in v]
        failed = [k for k, v in rows.items() if v["mode"] == mode and "error" in v]
        if not r and not failed:
            continue
        t = {k: sum(v[k] for v in r) for k in ("n", "tiles", "units", "split", "stray", "unplaced", "wrong_count", "lone", "with_neighbors", "pairs", "kept", "false", "holes", "land_holes", "seconds")}
        print(f"{mode:10s} cases {len(r)} failed {failed} regions {t['n']} tiles {t['tiles']} | units split {t['split']}/{t['units']} "
              f"tiles cut off {t['stray']} ({100 * t['stray'] / t['tiles']:.2f}%) unplaced {t['unplaced']} wrong count {t['wrong_count']} | "
              f"regions touching no true neighbor {t['lone']}/{t['with_neighbors']} ({100 * t['lone'] / t['with_neighbors']:.2f}%) "
              f"neighbor pairs kept {100 * t['kept'] / t['pairs']:.1f}% false per region {t['false'] / t['n']:.2f} | holes {t['holes']} on land {t['land_holes']} | "
              f"time {t['seconds']:.0f}s max {max(v['seconds'] for v in r):.1f}s")


if __name__ == "__main__" and sys.argv[1] == "--summary":
    for f in sys.argv[2:]:
        print("==", f)
        summarize(f)
