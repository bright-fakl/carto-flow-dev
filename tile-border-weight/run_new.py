import sys, time, warnings, pickle
import numpy as np
import common as K
from carto_flow.symbol_cartogram import create_symbol_cartogram, TileLayout
out = {}
for name in K.DEV + K.HOLDOUT:
    data = K.load(name)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        t0 = time.perf_counter()
        lr = create_symbol_cartogram(data["gdf"], layout=TileLayout(), show_progress=False).layout_result
        dt = time.perf_counter() - t0
    cen = np.array([t.position for t in lr.transforms])
    src = np.arange(len(cen)) if lr.source_indices is None else np.asarray(lr.source_indices)
    uog = np.asarray(data["unit_of_geom"]); pos = np.empty((uog.max() + 1, 2)); pos[uog[src]] = cen
    msgs = [str(x.message)[:90] for x in w if issubclass(x.category, UserWarning)]
    out[name] = dict(pos=pos, seconds=dt, warnings=msgs)
    print(f"{name:10s} {dt:5.1f}s {msgs}", flush=True)
pickle.dump(out, open(sys.argv[1], "wb"))
