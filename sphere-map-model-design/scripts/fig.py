"""Figure: input, result with the added points, result without them."""
exec(open(__file__.replace("fig.py", "drop.py")).read().split("import sys\nwhich")[0])
import matplotlib.pyplot as plt
from carto_flow.geo_utils.projection import _to_crs_joined
fig, axes = plt.subplots(2, 3, figsize=(10.5, 7.4))
for row, (label, gdf) in zip(axes, [("bundled outlines", africa), ("outlines simplified to 1 degree", simplify_coverage(africa, 1.0))]):
    m = create_flow_cartogram(gdf, "pop_est", options=OPT)
    res = m._resolution
    orig = _to_crs_joined(gdf, res.crs).geometry.values
    keep = [index_of_originals(d, o) for d, o in zip(res.forward(gdf).geometry.values, orig, strict=True)]
    computed = m._computed_geometry()
    reduced = [rebuild(g, k) for g, k in zip(computed, keep, strict=True)]
    for ax, title, geoms in zip(row, [f"input ({label})", "result, added points kept", "result, added points dropped"], [orig, computed, reduced]):
        gpd.GeoSeries(list(geoms)).plot(ax=ax, facecolor="#d9e6f2", edgecolor="#1a3a5c", linewidth=0.5)
        n = shapely.get_num_coordinates(np.asarray(geoms, dtype=object)).sum()
        ax.set_title(f"{title}\n{n} vertices", fontsize=9); ax.set_axis_off(); ax.set_aspect("equal")
plt.tight_layout()
plt.savefig(__file__.replace("scripts/fig.py", "dropped_points.png"), dpi=120)
