"""Measures that do not use the border weights: kept shared length, small regions, direction, changed maps."""
import pickle, sys, warnings
from pathlib import Path
import numpy as np
import shapely
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tile-quality"))
import harness as H, direction as Di
from carto_flow.geo_utils.adjacency import find_bordering_pairs
warnings.filterwarnings("ignore")
V = ("shorter", "mean", "geometric", "longer")
runs = {v: pickle.loads((HERE / f"{v}.pkl").read_bytes()) for v in V}
tot = {v: dict(length=0.0, kept=0.0, small=[0, 0], large=[0, 0], small_lone=0, a=[], ref=[[], []]) for v in V}
changed = {v: 0 for v in V}
for name in H.PLAIN:
    data = H.load(name)
    geoms = list(shapely.make_valid(np.asarray(list(data["gdf"].geometry), dtype=object)))
    area = np.array([g.area for g in geoms]); small = area < 0.1 * np.median(area)
    pairs = find_bordering_pairs(geoms)
    tr = H.run(data)[1]
    adj = tr.adjacency.tocsr()
    for v in V:
        got = runs[v][name]
        pos = Di.positions(got, tr)
        t = tot[v]
        ang, touch = Di.angles(name, pos)
        t["a"].append((ang, touch))
        for (a, b, w), k in zip(pairs, touch):
            t["length"] += w / np.sqrt(H.shapely.area(H.shapely.union_all(geoms[:1])) if False else np.median(area))
            t["kept"] += k * w / np.sqrt(np.median(area))
            s = "small" if small[a] or small[b] else "large"
            t[s][0] += int(k); t[s][1] += 1
        has = {i for a, b, _ in pairs for i in (a, b) if small[i]}
        ok = {i for (a, b, _), k in zip(pairs, touch) if k for i in (a, b)}
        t["small_lone"] += len(has - ok)
        changed[v] += int(not np.array_equal(got, runs["shorter"][name]))
    print(name, " ".join(f"{v} {int(Di.angles(name, Di.positions(runs[v][name], tr))[1].sum())}" for v in V), "of", len(pairs), flush=True)
for v in V:
    t = tot[v]
    print(f"{v:10s} shared length kept {t['kept'] / t['length']:.3f} | pairs with a small region {t['small'][0]}/{t['small'][1]} | other pairs {t['large'][0]}/{t['large'][1]} | small regions without neighbor {t['small_lone']} | maps changed {changed[v]}")
    print("           direction", Di.summary(t["a"]))
