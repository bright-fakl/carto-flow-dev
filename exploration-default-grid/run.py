"""Flow cartogram runs for the default-grid study: ``python run.py CASE CONFIG [--save DIR]`` prints one JSON line."""
import argparse, json, pickle, resource, time, warnings

import geopandas as gpd
import numpy as np
import shapely

import carto_flow.data as data
import carto_flow.flow_cartogram as flow

EQEARTH = "EPSG:8857"


def census(level, **kw):
    return data.load_us_census(level=level, population=True, poverty=True, race=True, **kw)


def squares(n, values):
    boxes = [shapely.box(i % n * 100e3, i // n * 100e3, (i % n + 1) * 100e3, (i // n + 1) * 100e3) for i in range(len(values))]
    boxes = [shapely.segmentize(b, 5e3) for b in boxes]
    return gpd.GeoDataFrame({"v": values}, geometry=boxes, crs="ESRI:102008")


def load(case):
    name, _, var = case.partition(":")
    col = {"pop": "Population", "poverty": "Below Poverty Level", "black": "Black or African American",
           "asian": "Asian", "hispanic": "Hispanic or Latino"}.get(var, var)
    if name == "states":
        return census("state"), col
    if name == "districts":
        return census("congressional_district"), col
    if name == "counties":
        return census("county").to_crs("EPSG:5070"), col
    if name == "counties1km":
        return census("county", max_segment_length=1000).to_crs("EPSG:5070"), col
    if name == "texas":
        g = census("county")
        return g[g["State Abbreviation"] == "TX"].reset_index(drop=True), col
    if name == "northeast":
        g = census("county")
        return g[g["Region"] == "Northeast"].reset_index(drop=True), col
    if name == "world":
        g = data.load_world()
        g = g[g.name != "Antarctica"].reset_index(drop=True)
        return g.to_crs(EQEARTH), {"pop": "pop_est", "gdp": "gdp_md_est"}[var]
    if name == "sphere":
        return data.load_world(), {"pop": "pop_est", "gdp": "gdp_md_est"}[var]
    if name == "one":
        return squares(1, [1.0]), "v"
    if name == "two":
        return squares(2, [1.0, 3.0]), "v"
    if name == "nine":
        return squares(3, [1, 2, 3, 4, 9, 4, 3, 2, 1]), "v"
    if name == "nine_skew":
        return squares(3, [1, 1, 1, 1, 1000, 1, 1, 1, 1]), "v"
    if name == "nine_zero":
        return squares(3, [1, 2, 3, 4, 0, 4, 3, 2, 1]), "v"
    raise SystemExit(f"unknown case {case}")


def options(config, **extra):
    grid, _, n = config.partition("/")
    grid = "auto" if grid == "auto" else int(grid)
    return flow.MorphOptions(grid=grid, n_iter=int(n or 500), show_progress=False, **extra)


def metrics(geoms, values):
    areas = shapely.area(geoms)
    pos = values > 0
    target = values / values.sum() * areas.sum()
    err = np.abs(areas[pos] - target[pos]) / target[pos] * 100
    return {"n": len(values), "off5": int((err > 5).sum()), "off10": int((err > 10).sum()),
            "off20": int((err > 20).sum()), "mean": float(err.mean()), "median": float(np.median(err)),
            "p95": float(np.percentile(err, 95)), "max": float(err.max()),
            "invalid": int((~shapely.is_valid(geoms)).sum())}


def overlap(geoms):
    g = shapely.make_valid(geoms)
    total = shapely.area(g).sum()
    try:
        return float((total - shapely.union_all(g).area) / total * 100)
    except shapely.GEOSException:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("case"); ap.add_argument("config"); ap.add_argument("--save")
    ap.add_argument("--scaling"); ap.add_argument("--tag", default="")
    a = ap.parse_args()
    warnings.simplefilter("ignore")
    gdf, col = load(a.case)
    values = np.asarray(gdf[col], dtype=float)
    sphere = a.case.startswith("sphere")
    w = squares(2, [1.0, 2.0])
    flow.create_flow_cartogram(w, "v", options=flow.MorphOptions(grid=64, n_iter=30, show_progress=False))
    base = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    rec = {"case": a.case, "config": a.config, "tag": a.tag, "scaling": a.scaling}
    extra = {"component_scaling": a.scaling} if a.scaling else {}
    try:
        t = time.perf_counter()
        wf = flow.CartogramWorkflow(gdf, col, projection="sphere" if sphere else None)
        res = wf.morph(options(a.config, **extra))
        rec["time"] = time.perf_counter() - t
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {e}"[:300]
        print(json.dumps(rec)); return
    rec["peak_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    rec["run_mb"] = rec["peak_mb"] - base / 1024
    levels = wf.results[1:]
    rec["levels"] = [[r.grid.sx, r.grid.sy, r.niterations, r.status.value] for r in levels]
    rec["status"] = res.status.value
    rec["niter"] = sum(r.niterations for r in levels)
    errors = res.get_errors()
    rec["lib_mean"], rec["lib_max"] = errors.mean_error_pct, errors.max_error_pct
    out = res.to_geodataframe().geometry.values
    out = np.asarray(out, dtype=object)
    if not sphere:
        rec.update(metrics(out, values))
        rec["overlap_pct"] = overlap(out)
    else:
        rec["invalid"] = int((~shapely.is_valid(out)).sum())
    if a.save:
        with open(f"{a.save}/{a.case.replace(':', '_')}_{a.config.replace('/', '_')}{a.tag}.pkl", "wb") as f:
            pickle.dump({"in": np.asarray(gdf.geometry.values, dtype=object), "out": out, "values": values}, f)
    print(json.dumps(rec))


if __name__ == "__main__":
    main()
