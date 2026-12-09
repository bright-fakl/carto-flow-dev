"""Q2: every public cartogram function with a zero value in one region, measured.

Input: 3 x 3 grid of unit squares, value 4 everywhere except the centre (row 4), which is 0.
Writes q2_survey.json: per case the outcome (ok / warns / raises), the warning or error text and a measure.

Run from a carto-flow checkout:
    PYTHONPATH=src NUMBA_NUM_THREADS=2 python q2_survey.py
"""

import json
import traceback
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely
from shapely.geometry import box

from carto_flow.compaction import compact_coverage
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.geo_utils import densify_coverage
from carto_flow.noncontiguous_cartogram import create_noncontiguous_cartogram
from carto_flow.proportional_cartogram import generate_dot_density, partition_geometries, shrink, split
from carto_flow.symbol_cartogram import (
    centroid_cartogram,
    create_symbol_cartogram,
    demers_cartogram,
    dorling_cartogram,
    dorling_grouped_cartogram,
    geographic_cartogram,
    geographic_grouped_cartogram,
)
from carto_flow.voronoi_cartogram import create_voronoi_cartogram
from carto_flow.voronoi_cartogram.backends import ExactBackend, RasterBackend

HERE = Path(__file__).resolve().parent
ZI = 4
geoms = [box(i, j, i + 1, j + 1) for j in range(3) for i in range(3)]
vals = [4.0] * 9
vals[ZI] = 0.0
G = gpd.GeoDataFrame({"v": vals, "grp": ["a", "a", "b", "a", "b", "b", "c", "c", "c"], "n": [4] * 9}, geometry=geoms)
G.loc[ZI, "n"] = 0
GD = densify_coverage(G, 0.05)
V = np.array(vals)


def area_measure(geom, label="output area"):
    """Zero-region area and the largest relative area error of the other regions against their value share."""
    a = shapely.area(np.asarray(list(geom), dtype=object))
    share = V / V.sum() * a.sum()
    others = np.delete(np.arange(len(V)), ZI)
    err = float(np.max(np.abs(a[others] / share[others] - 1)))
    return dict(zero_area=float(a[ZI]), zero_type=str(shapely.get_type_id(np.asarray(list(geom), dtype=object)[ZI])),
                others_max_rel_err=err, total_area=float(a.sum()))


def run(name, family, fn, measure=None):
    rec = dict(case=name, family=family)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        try:
            res = fn()
            rec["outcome"] = "ok"
            try:
                rec["measure"] = measure(res) if measure else {}
            except Exception as ex:  # noqa: BLE001
                rec["measure_error"] = f"{type(ex).__name__}: {ex}"[:200]
        except Exception as ex:  # noqa: BLE001
            rec["outcome"] = "raises"
            rec["error"] = f"{type(ex).__name__}: {ex}"[:300]
            rec["tb"] = traceback.format_exc().splitlines()[-3][:200]
    msgs = sorted({str(x.message)[:260] for x in w if issubclass(x.category, (UserWarning, RuntimeWarning, DeprecationWarning))
                   and "segmentize" not in str(x.message) and "Vertex density" not in str(x.message)})
    rec["warnings"] = msgs
    if rec["outcome"] == "ok" and msgs:
        rec["outcome"] = "warns"
    print(f"{name:42s} {rec['outcome']:7s} {rec.get('error', '')[:110]} {('| ' + msgs[0][:100]) if msgs else ''} {rec.get('measure', '')}", flush=True)
    return rec


def sym_measure(r):
    gdf = r.to_geodataframe()
    a = gdf.geometry.area.to_numpy()
    nz = np.delete(a, ZI)
    return dict(zero_area=float(a[ZI]), zero_type=str(gdf.geometry.iloc[ZI].geom_type), empty=bool(gdf.geometry.iloc[ZI].is_empty),
                others_area_spread=float(nz.max() / nz.min() - 1))


def tiles_m(r):
    gdf = r.to_geodataframe()
    n = gdf["n"].value_counts().to_dict()
    return dict(n_rows=len(gdf), rows_with_n_zero=int(n.get(0, 0)), rows_with_n_4=int(n.get(4, 0)), tile_area=sorted({round(float(a), 6) for a in gdf.geometry.area}))


def flow_m(c):
    m = area_measure(c.last.geometry)
    m.update(status=c.status.value, iterations=int(c.niterations), max_log=float(c.last.errors.max_log_error))
    return m


def vor_m(r):
    gdf = r.to_geodataframe()
    return area_measure(gdf.geometry)


def gdf_m(gdf):
    return area_measure(gdf.geometry)


cases = []
R = cases.append
# ---- flow
R(run("flow default (densified input)", "flow", lambda: create_flow_cartogram(GD, "v", options=MorphOptions(show_progress=False)), flow_m))
R(run("flow default (raw input)", "flow", lambda: create_flow_cartogram(G, "v", options=MorphOptions(show_progress=False)), flow_m))
R(run("flow, region collapsed to a point", "flow", lambda: create_flow_cartogram(
    GD.assign(geometry=[g if i != ZI else shapely.Polygon([g.centroid] * 4) for i, g in enumerate(GD.geometry)]), "v",
    options=MorphOptions(show_progress=False)), flow_m))
# ---- voronoi
pw = dict(weights="v")
R(run("voronoi raster (power diagram)", "voronoi", lambda: create_voronoi_cartogram(G, backend=RasterBackend(resolution=120), **pw), vor_m))
R(run("voronoi raster geodesic", "voronoi", lambda: create_voronoi_cartogram(G, backend=RasterBackend(resolution=120, distance_mode="geodesic"), **pw), vor_m))
R(run("voronoi exact", "voronoi", lambda: create_voronoi_cartogram(G, backend=ExactBackend(), **pw), vor_m))
R(run("voronoi raster, premorph flow", "voronoi", lambda: create_voronoi_cartogram(GD, backend=RasterBackend(resolution=120), premorph=True, **pw), vor_m))
R(run("voronoi CVT (weights=None, control)", "voronoi", lambda: create_voronoi_cartogram(G, backend=RasterBackend(resolution=120)), vor_m))
R(run("voronoi raster, value 1e-6 instead of 0", "voronoi", lambda: create_voronoi_cartogram(G.assign(v=[4.0 if i != ZI else 1e-6 for i in range(9)]), backend=RasterBackend(resolution=120), **pw), vor_m))
# ---- noncontiguous
for ref in ("densest", "largest"):
    for mp in ("group", "parts"):
        R(run(f"noncontiguous ref={ref} multipart={mp}", "noncontiguous", lambda ref=ref, mp=mp: create_noncontiguous_cartogram(G, "v", reference=ref, multipart=mp),
              lambda r: area_measure(r.to_geodataframe().geometry)))
R(run("noncontiguous max_scale=None", "noncontiguous", lambda: create_noncontiguous_cartogram(G, "v", max_scale=None), lambda r: area_measure(r.to_geodataframe().geometry)))
# ---- proportional
R(run("split sequential fractions [.5,0,.5]", "proportional", lambda: split(box(0, 0, 1, 1), [0.5, 0.0, 0.5]), lambda p: dict(areas=[float(x.area) for x in p], empty=[x.is_empty for x in p])))
R(run("split treemap fractions [.5,0,.5]", "proportional", lambda: split(box(0, 0, 1, 1), [0.5, 0.0, 0.5], strategy="treemap"), lambda p: dict(areas=[float(x.area) for x in p], empty=[x.is_empty for x in p])))
R(run("shrink area fractions [.25,0,.75]", "proportional", lambda: shrink(box(0, 0, 1, 1), [0.25, 0.0, 0.75]), lambda p: dict(areas=[float(x.area) for x in p], empty=[x.is_empty for x in p])))
R(run("shrink shell fractions [.25,0,.75]", "proportional", lambda: shrink(box(0, 0, 1, 1), [0.25, 0.0, 0.75], mode="shell"), lambda p: dict(areas=[float(x.area) for x in p], empty=[x.is_empty for x in p])))
R(run("shrink isotropic fractions [.25,0,.75]", "proportional", lambda: shrink(box(0, 0, 1, 1), [0.25, 0.0, 0.75], isotropic=True), lambda p: dict(areas=[float(x.area) for x in p], empty=[x.is_empty for x in p])))
pgm = lambda out: dict(zero_area=float(out.geometry.iloc[ZI].area), empty=bool(out.geometry.iloc[ZI].is_empty), types=sorted(set(out.geometry.geom_type)))
for method in ("shrink", "split"):
    for norm in ("maximum", "sum", None):
        R(run(f"partition_geometries {method} norm={norm}", "proportional", lambda method=method, norm=norm: partition_geometries(G, "v", method=method, normalization=norm), pgm))
R(run("partition_geometries shrink 2 columns, one zero row", "proportional", lambda: partition_geometries(G.assign(w=[1.0] * 9), ["v", "w"], method="shrink", normalization="row"), pgm))
R(run("generate_dot_density", "proportional", lambda: generate_dot_density(G, "v", n_dots=100, seed=1), lambda out: dict(n_dots_total=len(out), n_in_zero_region=int(sum(out.geometry.within(G.geometry.iloc[ZI])) ) if len(out) else 0)))
# ---- symbol
for nm, f in (("centroid", centroid_cartogram), ("dorling", dorling_cartogram), ("demers", demers_cartogram), ("geographic", geographic_cartogram)):
    R(run(f"{nm}_cartogram", "symbol", lambda f=f: f(G, "v", show_progress=False), sym_measure))
R(run("dorling_grouped_cartogram", "symbol", lambda: dorling_grouped_cartogram(G, "v", group_by="grp", show_progress=False), sym_measure))
for lay in ("centroid", "packing", "flow_density"):
    R(run(f"create_symbol_cartogram layout={lay}", "symbol", lambda lay=lay: create_symbol_cartogram(G, "v", layout=lay, show_progress=False), sym_measure))
R(run("create_symbol_cartogram layout=packing, size_scale=log", "symbol", lambda: create_symbol_cartogram(G, "v", layout="packing", size_scale="log", show_progress=False), sym_measure))
R(run("create_symbol_cartogram layout=packing, size_scale=linear", "symbol", lambda: create_symbol_cartogram(G, "v", layout="packing", size_scale="linear", show_progress=False), sym_measure))
R(run("create_symbol_cartogram layout=tiles, tile_count=n", "symbol", lambda: create_symbol_cartogram(G, layout="tiles", tile_count="n", show_progress=False), tiles_m))
R(run("create_symbol_cartogram layout=tiles, size=v", "symbol", lambda: create_symbol_cartogram(G, "v", layout="tiles", show_progress=False), sym_measure))
R(run("voronoi workaround: zero row dropped, boundary=full union", "voronoi", lambda: create_voronoi_cartogram(G[G.v > 0].reset_index(drop=True), weights="v", backend=RasterBackend(resolution=120), boundary=G.union_all()), lambda r: dict(rows=len(r.to_geodataframe()), union_area=float(r.to_geodataframe().union_all().area), areas=[round(float(a), 3) for a in r.to_geodataframe().geometry.area])))
# ---- compaction
cg = lambda **k: compact_coverage(GD, **k)
R(run("compact_coverage target_areas=v (array)", "compaction", lambda: cg(target_areas=V), gdf_m))
R(run("compact_coverage target_areas='v'", "compaction", lambda: cg(target_areas="v"), gdf_m))
R(run("compact_coverage target_areas, 1e-3 instead of 0", "compaction", lambda: cg(target_areas=np.where(V == 0, 1e-3, V)), gdf_m))
_fl = create_flow_cartogram(GD, "v", options=MorphOptions(show_progress=False)).to_geodataframe()
R(run("compact_coverage on flow output (target_areas=None)", "compaction", lambda: compact_coverage(_fl), gdf_m))
R(run("compact_coverage target_areas=None (control)", "compaction", lambda: cg(), gdf_m))
json.dump(cases, open(HERE / "q2_survey.json", "w"), indent=1)
