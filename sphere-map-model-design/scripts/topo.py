"""How far the bundled inputs and some outputs already are from a shared point table."""
import warnings
import numpy as np, shapely
warnings.filterwarnings("ignore")
from carto_flow.data import load_world, load_us_census
from carto_flow.voronoi_cartogram import create_voronoi_cartogram
from carto_flow.proportional_cartogram import partition_geometries

def stats(name, gdf):
    g = np.asarray(gdf.geometry.values, dtype=object)
    rings = [np.asarray(r.coords)[:-1] for x in g for p in shapely.get_parts(x) for r in [p.exterior, *p.interiors]]
    xy = np.vstack(rings)
    u, c = np.unique(xy, axis=0, return_counts=True)
    ext = max(np.ptp(xy[:, 0]), np.ptp(xy[:, 1]))
    near = len(u) - len(np.unique(np.round(u / (1e-6 * ext)), axis=0))
    near3 = len(u) - len(np.unique(np.round(u / (1e-4 * ext)), axis=0))
    # T-junctions: a point of one region on an edge of another that does not have it
    seg = np.concatenate([np.stack([r, np.roll(r, -1, 0)], 1) for r in rings])
    lines = shapely.linestrings(seg)
    tree = shapely.STRtree(lines)
    pi, li = tree.query(shapely.points(u), predicate="dwithin", distance=1e-7 * ext)
    t = len({p for p, l in zip(pi, li) if not ((seg[l] == u[p]).all(axis=1)).any()})
    bad = shapely.coverage_invalid_edges(g)
    n_bad = int((~shapely.is_empty(bad)).sum())
    print(f"{name}: regions {len(g)}, points stored {len(xy)}, distinct {len(u)} ({len(xy)-len(u)} repeats), "
          f"nearly equal (1e-6 / 1e-4 of extent) {near} / {near3}, T-junctions {t}, regions with a border mismatch {n_bad}")

world = load_world(); stats("world", world)
stats("US states", load_us_census())
try:
    stats("US counties", load_us_census(level="county"))
except Exception as e:
    print("county", type(e).__name__, e)
import geopandas as gpd
us = load_us_census().to_crs(5070)
v = create_voronoi_cartogram(us, show_progress=False) if False else None
from carto_flow.voronoi_cartogram import VoronoiOptions
v = create_voronoi_cartogram(us, options=VoronoiOptions(n_iter=20))
stats("Voronoi output (US states)", v.to_geodataframe())
