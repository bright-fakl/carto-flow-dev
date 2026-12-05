"""Direction errors of neighbor pairs: angle between the tile offset and the centroid offset of two neighbors.

uv run python direction.py            # current checkout on all single-tile maps, and the hand-drawn references
"""
import json
import pickle
import sys
import warnings
from pathlib import Path

import numpy as np
import shapely

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402

from carto_flow.geo_utils.adjacency import find_bordering_pairs  # noqa: E402

USED = H.USED_PLAIN
UNSEEN = [c for c in H.PLAIN if c not in USED]
_pairs = {}


def inputs(name):
    if name not in _pairs:
        data = H.load(name)
        geoms = list(shapely.make_valid(np.asarray(list(data["gdf"].geometry), dtype=object)))
        pos = np.array([g.centroid.coords[0] for g in geoms])
        p = np.array([(a, b) for a, b, _ in find_bordering_pairs(geoms)])
        _pairs[name] = data, pos, p
    return _pairs[name]


def angles(name, tile_pos):
    """Angle in degrees and whether the tiles touch, for every pair of neighbors; tile_pos is (n, 2) in tile steps."""
    _, pos, p = inputs(name)
    true = pos[p[:, 1]] - pos[p[:, 0]]
    got = tile_pos[p[:, 1]] - tile_pos[p[:, 0]]
    length = np.linalg.norm(got, axis=1)
    cos = (true * got).sum(1) / (np.linalg.norm(true, axis=1) * length)
    return np.degrees(np.arccos(np.clip(cos, -1, 1))), length < 1.1


def summary(items):
    """items: list of (angles, touching)."""
    a = np.concatenate([x[0] for x in items])
    t = np.concatenate([x[1] for x in items])
    return (f"pairs {len(a)} touching {t.mean():.3f} | of touching: mean angle {a[t].mean():.1f} within 30 {(a[t] <= 30.5).mean():.3f} "
            f"over 60 {(a[t] > 60).mean():.3f} over 90 {(a[t] > 90).mean():.3f} | of all pairs: over 60 {(a > 60).mean():.3f} over 90 {(a > 90).mean():.3f}")


def positions(got, tr):
    c = np.asarray(tr.centers)
    d = np.linalg.norm(c[0] - c, axis=1)
    step = np.sort(d)[1]
    t = np.flatnonzero(got >= 0)
    out = np.empty((len(t), 2))
    out[got[t]] = c[t] / step
    return out


def of_runs(file, names):
    runs = pickle.loads(Path(file).read_bytes())
    items = []
    for n in names:
        data = H.load(n)
        if n not in _lattices:
            _lattices[n] = H.run(data)[1]
        items.append(angles(n, positions(runs[n], _lattices[n])))
    return items


_lattices = {}


def references():
    refs = HERE.parent / "tile-references" / "refs"
    out = {}
    for f in sorted(refs.glob("*.json")):
        d = json.loads(f.read_text())
        d = d.get("data", d)
        cells = d["cells"]
        cells = np.array(json.loads(cells) if isinstance(cells, str) else cells, float)
        labels = json.loads(d["labels"].replace("'", '"')) if isinstance(d["labels"], str) else d["labels"]
        import common as K

        own = [str(x) for x in K.load(d["scenario"])["labels"]]
        cells = cells[[[str(x) for x in labels].index(x) for x in own]]
        xy = np.c_[cells[:, 0] + cells[:, 1] / 2, -cells[:, 1] * np.sqrt(3) / 2]
        out.setdefault(d["scenario"], []).append(xy)
    return out


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    refs = references()
    print("references          ", summary([angles(n, xy) for n, v in refs.items() for xy in v]))
    for tag in ("base210", "base215", "anneal"):
        print(f"{tag:8s} reference maps", summary(of_runs(HERE / f"{tag}.pkl", list(refs))))
        print(f"{tag:8s} unseen maps   ", summary(of_runs(HERE / f"{tag}.pkl", UNSEEN)))
