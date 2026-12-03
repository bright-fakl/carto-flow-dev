"""Reference: the library's Voronoi (power diagram) cartogram inside the flow cartogram's outline.

uv run python voronoi_ref.py   writes data/voronoi_<dataset>.pkl and data/metrics_<dataset>_voronoi.jsonl
"""

import json
import pickle
import time
import warnings

import geopandas as gpd

from carto_flow.voronoi_cartogram import create_voronoi_cartogram
from common import DATA, DATASETS, flow_cartogram, load
from run import adjacency, metrics

warnings.filterwarnings("ignore")
for name in DATASETS:
    gdf, col, lab = load(name)
    flow = flow_cartogram(name)["geoms"]
    g = gpd.GeoDataFrame({col: gdf[col].values}, geometry=flow, crs=gdf.crs)
    t0 = time.perf_counter()
    vc = create_voronoi_cartogram(g, weights=col)
    dt = time.perf_counter() - t0
    cells = list(vc.to_geodataframe().geometry.values)
    m = metrics(cells, gdf[col].values, ref=flow, ref_adj=adjacency(flow))
    rec = dict(dataset=name, run="voronoi", seconds=dt, **m)
    (DATA / f"metrics_{name}_voronoi.jsonl").write_text(json.dumps(rec) + "\n")
    (DATA / f"voronoi_{name}.pkl").write_bytes(pickle.dumps(cells))
    print(name, f"{dt:.1f}s", {k: round(v, 4) if isinstance(v, float) else v for k, v in m.items()}, flush=True)
