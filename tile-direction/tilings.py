"""Neighbor directions of every supported tiling, and layouts on a selection of them.

uv run python tilings.py geometry
uv run python tilings.py layouts
"""
import math
import sys
import time
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tile-quality"))
import direction as D  # noqa: E402
import harness as H  # noqa: E402

import carto_flow.symbol_cartogram.layouts.tiles._single as S  # noqa: E402
from carto_flow.symbol_cartogram import TileLayout  # noqa: E402
from carto_flow.symbol_cartogram.layouts.tiles._assignment import neighbor_lists  # noqa: E402
from carto_flow.symbol_cartogram.tiling import IsohedralTiling, resolve_tiling  # noqa: E402

warnings.filterwarnings("ignore")


def geometry(spec):
    t = resolve_tiling(spec).generate(bounds=(0, 0, 14, 14), tile_size=1.0)
    c = np.asarray(t.centers)
    nbrs = neighbor_lists(t.adjacency)
    degree = max(map(len, nbrs))
    inner = [i for i in range(len(c)) if len(nbrs[i]) == degree and np.abs(c[i] - c.mean(0)).max() < 4]
    counts = {len(nbrs[i]) for i in range(len(c)) if np.abs(c[i] - c.mean(0)).max() < 4}
    half_gap, lengths = [], []
    for i in inner:
        off = c[nbrs[i]] - c[i]
        a = np.sort(np.degrees(np.arctan2(off[:, 1], off[:, 0])))
        half_gap.append(np.diff(np.r_[a, a[0] + 360]).max() / 2)
        lengths += list(np.linalg.norm(off, axis=1))
    return dict(degree=degree, counts=counts, nominal=180 / degree, worst=max(half_gap), spread=max(lengths) / min(lengths))


if sys.argv[1] == "geometry":
    rows = {}
    for spec in ["square", "hexagon", "triangle", "quadrilateral", *(f"ih{n}" for n in IsohedralTiling.available_types())]:
        try:
            rows[spec] = geometry(spec)
        except Exception as e:  # list the types that fail
            print(spec, "FAILED", type(e).__name__, str(e)[:80])
    for k in ["square", "hexagon", "triangle", "quadrilateral"]:
        print(k, {a: (round(v, 2) if isinstance(v, float) else v) for a, v in rows[k].items()})
    iso = {k: v for k, v in rows.items() if k.startswith("ih")}
    print("isohedral types", len(iso))
    for d in sorted({v["degree"] for v in iso.values()}):
        x = [v for v in iso.values() if v["degree"] == d]
        w = np.array([v["worst"] for v in x])
        s = np.array([v["spread"] for v in x])
        print(f"  {d} neighbors: {len(x)} types, tolerance used {180 / d:.0f} deg, worst half gap {w.min():.0f}-{w.max():.0f} "
              f"(median {np.median(w):.0f}), types with gap over tolerance+5: {(w > 180 / d + 5).sum()}, neighbor distance max/min median {np.median(s):.2f} max {s.max():.2f}")
    print("  types with unequal neighbor counts:", [k for k, v in iso.items() if len(v["counts"]) > 1])
    pent = [f"ih{n}" for n in IsohedralTiling.find_types(num_vertices=5)]
    print("pentagon types", {p: (iso[p]["degree"], round(iso[p]["worst"])) for p in pent})
else:
    original = S._Problem.terms

    def step90(self):
        return original(self)._replace(right=1e-9, wrong=0.0)

    cases = ["states", "europe", "co:South Carolina"]
    for spec in sys.argv[2:]:
        for label, terms in (("215", step90), ("graded", original)):
            S._Problem.terms = terms
            total = dict(pairs=0, kept=0, false=0, lone=0, stray=0, land_holes=0, unplaced=0)
            angle, t0 = [], time.perf_counter()
            for name in cases:
                data, pos, p = D.inputs(name)
                got, tr, _, _ = H.run(data, TileLayout(tiling=spec))
                m = H.measure(data, got, tr)
                for k in total:
                    total[k] += m[k]
                c = np.asarray(tr.centers)
                tile = np.empty(len(pos), int)
                tile[got[got >= 0]] = np.flatnonzero(got >= 0)
                a, b = tile[p[:, 0]], tile[p[:, 1]]
                touch = np.asarray(tr.adjacency.tocsr()[a, b]).ravel().astype(bool)
                true, off = pos[p[:, 1]] - pos[p[:, 0]], c[b] - c[a]
                cos = (true * off).sum(1) / np.linalg.norm(true, axis=1) / np.linalg.norm(off, axis=1)
                angle += list(np.degrees(np.arccos(np.clip(cos, -1, 1)))[touch])
            angle = np.array(angle)
            print(f"{spec:14s} {label:7s} touching {total['kept'] / total['pairs']:.3f} false {total['false']} lone {total['lone']} cut off {total['stray']} "
                  f"holes {total['land_holes']} | angle mean {angle.mean():.1f} over 60 {(angle > 60).mean():.3f} over 90 {(angle > 90).mean():.3f} | {time.perf_counter() - t0:.0f}s", flush=True)
