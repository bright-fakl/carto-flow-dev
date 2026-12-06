"""Neighbor pairs kept, false contacts, regions without a true neighbor, holes and split land masses
of the tiles layout with one tile per region, for several compactness and components values.

    uv run python compactness_measure.py > compactness.txt
"""
import sys
import warnings

sys.path.insert(0, "/home/fakl/carto-flow-dev/tile-quality")
import harness as H  # noqa: E402
from carto_flow.symbol_cartogram import TileLayout  # noqa: E402

CASES = ["states", "europe", "africa", "asia", "s-america", "n-america", "co:Massachusetts", "co:Maryland",
         "cd:Illinois", "cd:Michigan", "cd:Virginia"]
CONFIGS = {
    "default": {},
    "c=0.25": {"compactness": 0.25},
    "c=0.5": {"compactness": 0.5},
    "c=0.75": {"compactness": 0.75},
    "c=1": {"compactness": 1.0},
    "c=0.5 connected": {"compactness": 0.5, "components": "connected"},
    "c=0.5 spaced": {"compactness": 0.5, "components": "spaced"},
}
warnings.simplefilter("ignore")
print("case | config | kept/pairs | false | lone | holes (land) | split | seconds")
for name in CASES:
    data = H.load(name)
    for label, kw in CONFIGS.items():
        got, tr, dt, msgs = H.run(data, TileLayout(**kw))
        m = H.measure(data, got, tr)
        print(f"{name} | {label} | {m['kept']}/{m['pairs']} | {m['false']} | {m['lone']} | {m['holes']} ({m['land_holes']}) | "
              f"{m['split']}/{m['units']} | {dt:.1f}", flush=True)
