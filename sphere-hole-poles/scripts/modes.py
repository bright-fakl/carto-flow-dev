import sys, json, pickle, time, numpy as np, shapely, geopandas as gpd
from lib import *


def unreadable(lonlat):
    """Parts of the output with almost no area in longitude and latitude that to_plane reads as most of the globe."""
    parts = shapely.get_parts(lonlat)
    tiny = parts[shapely.area(parts) < 1e-9]
    if not len(tiny):
        return 0
    back = to_plane(gpd.GeoDataFrame(geometry=list(tiny), crs="EPSG:4326")).geometry.area.to_numpy()
    return int((back > 0.5 * SPHERE).sum())


def one(weights, grid, mode, stop, out):
    w = world(weights)
    target = w.v / w.v.sum()
    start = sr.SphereRings(list(to_plane(w).geometry))
    now = start.compute_areas() / start.compute_areas().sum()
    ratio = target.to_numpy() / now
    cell = 1.0 / (grid * grid // 2)  # share of the sphere of a mean grid cell
    info = {"grow_max": float(ratio.max()), "shrink_min": float(ratio.min()), "below_cell": int((target < cell).sum()),
            "regions": len(w), "input": state(start, overlap=True)}
    opts = dict(grid=grid, component_scaling=None if mode == "none" else mode)
    if stop == "long":
        opts.update(stall_patience=None, n_iter=5000)
    probe = Probe(every=250, overlap=True)
    r, rec = run(w, probe, **opts)
    rec.update(weights=weights, grid=grid, mode=mode, stop=stop, **info)
    if r is not None:
        g = r.to_geodataframe()
        lonlat = np.asarray(g.geometry, dtype=object)
        plane = np.asarray(r._computed_geometry(), dtype=object)
        xy, idx = shapely.get_coordinates(shapely.get_rings(shapely.get_parts(lonlat)), return_index=True)
        jumps = (np.abs(np.diff(xy[:, 0])) > 180) & (np.diff(idx) == 0) & (np.abs(xy[1:, 1]) < 89.999)
        rings = sr.SphereRings(list(to_plane(w).geometry))
        a = shapely.area(plane) / SPHERE
        a0 = shapely.area(np.asarray(to_plane(w).geometry, dtype=object)).sum() / SPHERE
        parts = shapely.get_parts(plane)
        q = 4 * np.pi * shapely.area(parts) / shapely.length(shapely.get_exterior_ring(parts)) ** 2
        rec["result"] = {"invalid_regions": int((~shapely.is_valid(plane)).sum()), "overlap_pct": overlap_percent(plane),
                         "thin_parts": int((q < THIN).sum()), "parts": len(parts), "edges_across_map": int(jumps.sum()),
                         "land_area_ratio": float(a.sum() / a0), "unreadable_slivers": unreadable(lonlat)}
        pickle.dump({"lonlat": g, "plane": plane}, open(out + ".pkl", "wb"))
    json.dump(rec, open(out + ".json", "w"))
    print(weights, grid, mode, stop, {k: rec.get(k) for k in ("status", "raised_at", "best", "mean_pct", "max_pct")}, rec.get("result"), flush=True)


for cfg in sys.argv[1:]:
    weights, grid, mode, stop = cfg.split(":")
    try:
        one(weights, int(grid), mode, stop, f"../out/m_{weights}_{grid}_{mode}_{stop}")
    except Exception as e:
        print(cfg, type(e).__name__, str(e)[:300], flush=True)
