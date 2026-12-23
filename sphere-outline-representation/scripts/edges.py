"""Difference between the three edge definitions on the world data, and areas without pole closures."""
import numpy as np
from common import *
from carto_flow.flow_cartogram.sphere_rings import _ring_areas
from edges_lib import area, edge_points, near, unit

KINDS = ("equal-area", "lon-lat", "great circle")
w, st, morph = states()
t = np.linspace(0, 1, 101)[:-1]
for name, sr in st.items():
    lengths, dev = [], {("equal-area", "lon-lat"): [], ("equal-area", "great circle"): [], ("lon-lat", "great circle"): []}
    n = len(sr.geom_off) - 1
    A = {k: np.zeros(n) for k in KINDS}
    cur = _ring_areas(sr.coords[:, 0], sr.coords[:, 1], sr.ring_off, sr.exterior)[0] / RADIUS**2
    mism = 0.0
    for r, lon, z in rings(sr):
        mism = max(mism, abs(near(area(lon, z) - cur[r])))
        mids = {k: unit(*[a[:, 0] for a in edge_points(lon, z, k, np.array([0.5]))]) for k in KINDS}
        for a, b in dev:
            dev[a, b].append(np.linalg.norm(mids[a] - mids[b], axis=1) * RADIUS / 1000)
        p = unit(lon, z)
        lengths.append(np.arccos(np.clip((p * np.roll(p, -1, 0)).sum(1), -1, 1)) * RADIUS / 1000)
        for k in KINDS:
            l, zz = edge_points(lon, z, k, t)
            A[k][sr.ring_geom[r]] += near(area(l.ravel(), zz.ravel()))
    L = np.concatenate(lengths)
    print(f"\n== {name}: {len(L)} edges, length km median {np.median(L):.0f} p99 {np.percentile(L,99):.0f} max {L.max():.0f}")
    print(f"closure-free area against the current one, largest difference: {mism*RADIUS**2/1e6:.2g} km2")
    for key, v in dev.items():
        v = np.concatenate(v)
        print(f"midpoint distance {key}: median {np.median(v):.3f} p99 {np.percentile(v,99):.2f} max {v.max():.1f} km")
    for k in KINDS[1:]:
        d = A[k] - A["equal-area"]
        rel = np.abs(d) / np.abs(A["equal-area"])
        i = int(np.argmax(rel))
        big = np.argsort(-np.abs(d))[:3]
        print(f"region area {k} vs equal-area: median {np.median(rel)*100:.4f}% p95 {np.percentile(rel,95)*100:.3f}% max {rel.max()*100:.2f}% ({w['name'][i]}), "
              f"sum |diff| {np.abs(d).sum()*RADIUS**2/1e6:.3g} km2 of {np.abs(A['equal-area']).sum()*RADIUS**2/1e6:.3g}; largest "
              + ", ".join(f"{w['name'][j]} {d[j]/A['equal-area'][j]*100:+.3f}%" for j in big))
