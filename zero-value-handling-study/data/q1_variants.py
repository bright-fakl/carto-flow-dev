"""Q1: three ways to treat a zero-valued region in the flow cartogram, on the 3 x 3 grid and on the US states.

a  the region keeps its polygon and the flow shrinks it (current behavior)
b  the region is replaced by a point (collapsed polygon) before the flow
c  the region is dropped before the flow

Writes q1_variants.json.  Run from a carto-flow checkout:
    PYTHONPATH=src NUMBA_NUM_THREADS=2 python q1_variants.py
"""

import json
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely
from shapely.geometry import Polygon, box

from carto_flow import data
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.geo_utils import densify_coverage

warnings.simplefilter("ignore")
HERE = Path(__file__).resolve().parent


def variants(gdf, col, zi, label, grid):
    out = {}
    opts = MorphOptions(show_progress=False, grid=grid)
    orig_union = float(gdf.union_all().area)
    a = gdf.copy()
    b = gdf.copy()
    c0 = b.geometry.iloc[zi].centroid
    b.iloc[zi, b.columns.get_loc("geometry")] = Polygon([c0, c0, c0, c0])
    c = gdf.drop(index=gdf.index[zi])
    for name, g in (("a shrinks", a), ("b collapsed", b), ("c dropped", c)):
        res = create_flow_cartogram(g, col, options=opts)
        geom = np.asarray(res.last.geometry, dtype=object)
        areas = shapely.area(geom)
        vals = g[col].to_numpy(float)
        share = vals / vals.sum() * areas.sum()
        nz = vals > 0
        err = np.abs(areas[nz] / share[nz] - 1)
        out[name] = dict(
            status=res.status.value,
            iterations=int(res.niterations),
            zero_area_over_mean_target=float(areas[list(g.index).index(gdf.index[zi])] / (areas.sum() / nz.sum())) if name != "c dropped" else None,
            max_rel_area_error_nonzero=float(err.max()),
            mean_rel_area_error_nonzero=float(err.mean()),
            union_area_over_input_union=float(shapely.union_all(geom).area / orig_union),
            sum_area_over_union_area=float(areas.sum() / shapely.union_all(geom).area),
            n_invalid=len(res.invalid_regions),
        )
        print(label, name, out[name], flush=True)
        out[name]["_geoms"] = [shapely.to_wkt(x, rounding_precision=4) for x in geom] if label == "3x3" else None
    return out


res = {}
geoms = [box(i, j, i + 1, j + 1) for j in range(3) for i in range(3)]
vals = [4.0] * 9
vals[4] = 0.0
g33 = densify_coverage(gpd.GeoDataFrame({"v": vals}, geometry=geoms), 0.05)
res["3x3"] = variants(g33, "v", 4, "3x3", 256)
S = data.load_us_census(population=True).reset_index(drop=True)
zi = int(np.where(S["State Name"] == "Wyoming")[0][0])
S["Population"] = S["Population"].astype(float)
S.loc[zi, "Population"] = 0.0
res["Wyoming"] = variants(S, "Population", zi, "Wyoming", 256)
(HERE / "q1_variants.json").write_text(json.dumps(res))
