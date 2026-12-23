import pickle, json, numpy as np, shapely, geopandas as gpd, matplotlib.pyplot as plt
from lib import *
from carto_flow.geo_utils.view import _on_visible_side

w = world()
colors = [plt.get_cmap("tab20")(i % 20) for i in range(len(w))]
load = lambda c: pickle.load(open(f"../out/m_gdp_{c}.pkl", "rb"))["lonlat"]
panels = [("128_none_default", "grid 128, none, default stop"), ("128_flow_default", "grid 128, flow, default stop"),
          ("128_flow_long", "grid 128, flow, 5000 iterations"), ("256_none_long", "grid 256, none, 5000 iterations")]
outline = w.geometry.boundary

# flat, equal-area (Equal Earth)
fig, axes = plt.subplots(2, 2, figsize=(15, 8.2))
for ax, (cfg, title) in zip(axes.ravel(), panels):
    g = load(cfg)
    outline.to_crs("EPSG:8857").plot(ax=ax, color="0.65", linewidth=0.4, zorder=3)
    g.geometry.to_crs("EPSG:8857").plot(ax=ax, color=colors, edgecolor="k", linewidth=0.25, alpha=0.85)
    ax.set_title(title, fontsize=11); ax.set_axis_off()
fig.suptitle("GDP, Equal Earth; gray lines: input borders", fontsize=12)
fig.tight_layout(); fig.savefig("../out/flat.png", dpi=110); plt.close(fig)

# globe
views = [(10, 20), (-95, 25), (0, -75)]
fig, axes = plt.subplots(len(views), 3, figsize=(12, 12.4))
cols = [(w[["geometry"]], "input")] + [(load("128_flow_default"), "flow, default stop"), (load("128_flow_long"), "flow, 5000 iterations")]
for i, (lon, lat) in enumerate(views):
    crs = f"+proj=ortho +lon_0={lon} +lat_0={lat} +R=6371007"
    for j, (g, title) in enumerate(cols):
        ax = axes[i, j]
        ax.add_patch(plt.Circle((0, 0), 6371007, color="0.93"))
        _on_visible_side(g.geometry, (lon, lat)).to_crs(crs).plot(ax=ax, color=colors, edgecolor="k", linewidth=0.25)
        if j:
            _on_visible_side(gpd.GeoSeries(outline, crs="EPSG:4326"), (lon, lat)).to_crs(crs).plot(ax=ax, color="0.5", linewidth=0.3)
        ax.set_xlim(-6.6e6, 6.6e6); ax.set_ylim(-6.6e6, 6.6e6); ax.set_aspect("equal"); ax.set_axis_off()
        if i == 0:
            ax.set_title(title, fontsize=11)
fig.suptitle("GDP, grid 128, seen as a globe; gray lines: input borders", fontsize=12)
fig.tight_layout(); fig.savefig("../out/globe.png", dpi=100); plt.close(fig)

# iterations: error, invalid regions, overlap
runs = [("out/why_128_none_base.json", None)]
base = json.load(open("../out/mech_128_floor1.json"))
adapt = json.load(open("../out/mech_128_adapt.json"))
planar = json.load(open("../out/planar_128_flow.json"))
r = create_flow_cartogram(w, "v", projection="sphere", options=MorphOptions(grid=128, stall_patience=None, n_iter=4500, show_progress=False))
h = r.convergence
p = Probe(every=250, overlap=True)
run(w, p, grid=128, stall_patience=None, n_iter=5000)
fig, axes = plt.subplots(1, 3, figsize=(14, 3.9))
axes[0].plot(h.iterations, h.mean_errors_pct, label="sphere, as is")
axes[0].plot(*zip(*adapt["history"]), label="sphere, edges kept below 0.5 degrees")
axes[0].plot([s["it"] for s in planar["series"]], [s["mean_pct"] for s in planar["series"]], label="plane (Equal Earth), flow")
axes[0].set_yscale("log"); axes[0].set_title("mean area error (%)"); axes[0].legend(fontsize=8)
for ax, key, title in ((axes[1], "invalid_regions", "invalid regions (of 176)"), (axes[2], "overlap_pct", "overlap (% of area)")):
    ax.plot([s["it"] for s in p.series], [s[key] for s in p.series], label="sphere, as is")
    ax.plot([s["it"] for s in adapt["series"]], [s[key] for s in adapt["series"]], label="sphere, edges kept below 0.5 degrees")
    ax.set_title(title)
for ax in axes:
    ax.set_xlabel("iteration")
fig.suptitle("GDP, grid 128, no component scaling on the sphere, stall_patience=None", fontsize=11)
fig.tight_layout(); fig.savefig("../out/iterations.png", dpi=110)
