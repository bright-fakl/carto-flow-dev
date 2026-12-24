"""The table of the report from the pickles of run.py."""

import pickle

import numpy as np

t, f, n = (pickle.load(open(f"{k}.pkl", "rb")) for k in ("today", "fixed", "new"))


def unit(ll):
    lon, lat = np.radians(ll).T
    return np.column_stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)])


print("| case | symbol positions, median / max km | neighbor pairs today / new (differ) | tiles with the same region: against today / against today with fixes | seconds today / new |")
print("|---|---|---|---|---|")
for key in n:
    if key == "peak_mb":
        continue
    x, y, z = t[key], n[key], f[key]
    d = 2 * np.arcsin(np.clip(np.linalg.norm(unit(x["centers"]) - unit(y["centers"]), axis=1) / 2, 0, 1)) * 6371
    pairs = lambda e: {(i, j) for i, j in zip(*np.nonzero(np.triu(e["adjacency"] + e["adjacency"].T, 1) > 0), strict=True)}
    a, b = pairs(x), pairs(y)
    if "tiles" in x:
        pos = "-"
        same = " / ".join(f"{sum(y['tiles'].get(k) == v for k, v in e['tiles'].items())} of {len(e['tiles'])}" for e in (x, z))
    else:
        pos, same = f"{np.median(d):.1f} / {d.max():.0f}", "-"
    print(f"| {key[0]} {key[1]} | {pos} | {len(a)} / {len(b)} ({len(a ^ b)}) | {same} | {x['seconds']:.1f} / {y['seconds']:.1f} |")
print("peak MB: today", round(t["peak_mb"]), "today with fixes", round(f["peak_mb"]), "new", round(n["peak_mb"]))
