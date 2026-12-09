"""Q2: compare the rasterized area with the polygon area per region at the end of a floor=1e-5 run on the districts."""
import sys

sys.path.insert(0, "/home/fakl/carto-flow-dev/flow-plateau-study/data")
from harness import *
from carto_flow.flow_cartogram.density import compute_density_field_from_geometries

gdf = load("districts")
run(gdf, 3)
r, res = run(gdf, 1200, ctl=make(Floor, floor=1e-5), save_internals=True)
out = res.to_geodataframe(include_errors=False, include_density=False).geometry
print([a for a in dir(res) if "grid" in a.lower() or "option" in a.lower()])
grid = res.grid if hasattr(res, "grid") else None
tgt = gdf["value"].to_numpy() / gdf["value"].sum() * out.area.sum()
err = out.area.to_numpy() / tgt - 1
vals = gdf["value"].to_numpy().astype(float)
mean_density = vals.sum() / gdf.geometry.area.sum()
rho, mask = compute_density_field_from_geometries(list(out), vals, grid, mean_density, return_geometry_mask=True)
cell = grid.dx * grid.dy
# mass per region implied by the raster: sum of rho over cells mostly covered ... use the exact sum: total mass
print("total raster mass / total value", rho.sum() * cell / vals.sum())
for i in (88, 294, 92, 10, 200):
    g = out.iloc[i]
    print(i, g.geom_type, "valid", g.is_valid, "area err", f"{err[i]:+.2e}", "n parts", len(getattr(g, "geoms", [g])),
          "n interiors", sum(len(p.interiors) for p in getattr(g, "geoms", [g])), "verts", shapely.get_num_coordinates(g)
          if (shapely := __import__("shapely")) else 0)
# density seen inside each region: mean of rho over cells whose mask == i, vs target density
tdens = vals / tgt
for i in (88, 294, 92, 10, 200):
    m = mask == i
    print(i, "cells", int(m.sum()), "mean rho / target density - 1", f"{rho[m].mean() / tdens[i] - 1:+.2e}")
print("mean rel. mismatch over all regions", np.mean([abs(rho[mask == i].mean() / tdens[i] - 1) for i in range(len(vals)) if (mask == i).any()]))
