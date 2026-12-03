"""Datasets and cached flow cartograms for the surface tension prototype."""

import pickle
import time
import warnings
from pathlib import Path

import shapely

HERE = Path(__file__).parent
DATA = HERE / "data"
DATA.mkdir(exist_ok=True)

DATASETS = ["us", "europe", "africa", "ny"]
TITLES = {
    "us": "US states, population",
    "europe": "Europe, population",
    "africa": "Africa, population",
    "ny": "New York congressional districts, population",
}


def load(name):
    """Return (gdf, value column, label column) in an equal-area projection."""
    warnings.filterwarnings("ignore")
    from carto_flow.data import load_us_census, load_world

    if name == "us":
        g = load_us_census()
        return g.reset_index(drop=True), "Population", "State Abbreviation"
    if name == "ny":
        g = load_us_census(level="congressional_district")
        g = g[g["STATE"] == "36"].to_crs("EPSG:32618").reset_index(drop=True)
        g["label"] = g["CONGRESSIONAL_DISTRICT"].astype(str).str.lstrip("0")
        return g, "Population", "label"
    w = load_world()
    if name == "europe":
        g = w[(w.continent == "Europe") & (w["name"] != "Russia")].to_crs("EPSG:3035")
        window = shapely.box(0.9e6, 0.5e6, 7.5e6, 8.5e6)
        g["geometry"] = [
            shapely.union_all([p for p in getattr(x, "geoms", [x]) if p.intersects(window)]) for x in g.geometry
        ]
    elif name == "africa":
        g = w[w.continent == "Africa"].to_crs("ESRI:102022").reset_index(drop=True)
        # the source overlaps slightly (Ethiopia with Sudan and S. Sudan); make it a coverage
        i = g.index[g["name"] == "Ethiopia"][0]
        others = shapely.union_all(g.geometry[g["name"].isin(["Sudan", "S. Sudan"])].values)
        g.loc[i, "geometry"] = g.geometry[i].difference(others)
    g = g.reset_index(drop=True)
    g["label"] = g["name"].str.slice(0, 4)
    return g, "pop_est", "label"


def flow_cartogram(name):
    """Ordinary flow cartogram (default options, repair-quadtree validity), cached as a pickle of geometries."""
    path = DATA / f"flow_{name}.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())
    from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

    gdf, col, lab = load(name)
    t0 = time.perf_counter()
    carto = create_flow_cartogram(gdf, col, options=MorphOptions(show_progress=False, validity="repair-quadtree"))
    dt = time.perf_counter() - t0
    out = {
        "geoms": list(carto.get_geometry()),
        "seconds": dt,
        "status": str(carto.status),
        "errors": carto.get_errors(),
    }
    path.write_bytes(pickle.dumps(out))
    return out


if __name__ == "__main__":
    for n in DATASETS:
        r = flow_cartogram(n)
        e = r["errors"]
        print(n, r["status"], f"{r['seconds']:.1f}s", e)
