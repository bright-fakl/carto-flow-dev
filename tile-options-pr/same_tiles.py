"""Tiles of the tile-quality harness inputs, saved to a pickle, or compared with a saved one.

    uv run python same_tiles.py save out.pkl [case ...]
    uv run python same_tiles.py compare saved.pkl [case ...]

Default cases: the 33 single-tile maps of the harness, run with default options.
"""
import pickle
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, "/home/fakl/carto-flow-dev/tile-quality")
import harness as H  # noqa: E402

mode, path, *names = sys.argv[1:]
names = names or H.PLAIN
path = Path(path)
saved = pickle.loads(path.read_bytes()) if mode == "compare" else {}
out, bad = {}, 0
for name in names:
    t0 = time.perf_counter()
    got, tr, dt, msgs = H.run(H.load(name))
    out[name] = got
    if mode == "compare":
        same = np.array_equal(got, saved[name])
        bad += not same
        print(f"{name:20s} {'identical' if same else 'DIFFERENT'} {dt:5.1f}s", flush=True)
    else:
        print(f"{name:20s} saved {dt:5.1f}s", flush=True)
if mode == "save":
    path.write_bytes(pickle.dumps(out))
print("different:", bad)
