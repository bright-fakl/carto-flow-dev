"""Area error against the targets with the added points kept, dropped, or added more sparsely."""
exec(open(__file__.replace("err.py", "drop.py")).read().split("import sys\nwhich")[0])
import carto_flow.geo_utils.projection as projection

def error(ll, values):
    a = shapely.area(on_earth(ll))
    t = values / values.sum() * a.sum()
    e = np.abs(a / t - 1) * 100
    return f"mean {e.mean():.2f} % max {e.max():.1f} %"

for name, gdf in [("Africa", africa), ("Africa 1 deg", simplify_coverage(africa, 1.0)), ("Africa 3 deg", simplify_coverage(africa, 3.0))]:
    v = gdf["pop_est"].to_numpy(float)
    for length in (25_000, 100_000, 400_000, None):
        projection.DEFAULT_DENSIFY = length if length else 1e12
        m = create_flow_cartogram(gdf, "pop_est", options=OPT)
        res = m._resolution
        full = np.asarray(m.get_geometry(), dtype=object)
        line = f"{name}, add every {length}: status {m.status.value} vertices {shapely.get_num_coordinates(full).sum()} kept: {error(full, v)}"
        if length == 25_000:
            from carto_flow.geo_utils.projection import _to_crs_joined
            keep = [index_of_originals(d, o) for d, o in zip(res.forward(gdf).geometry.values, _to_crs_joined(gdf, res.crs).geometry.values, strict=True)]
            red = [rebuild(g, k) for g, k in zip(m._computed_geometry(), keep, strict=True)]
            red = np.asarray(res.backward(gpd.GeoSeries(red, crs=res.crs)).values, dtype=object)
            line += f" | dropped: {error(red, v)}"
            red_ll = on_earth(red)
            line += f" invalid after drop {sum(not shapely.is_valid(shapely.transform(g, lambda c: c)) for g in red)}"
        print(line, flush=True)
