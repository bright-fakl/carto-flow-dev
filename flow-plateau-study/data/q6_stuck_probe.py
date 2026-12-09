import os, sys
sys.path.insert(0, "/home/fakl/carto-flow-dev/flow-plateau-study/data"); sys.path.insert(0, os.path.dirname(__file__))
from harness import load, MorphOptions, create_flow_cartogram
import carto_flow.flow_cartogram.stepsize as ss
from carto_flow.flow_cartogram.density import compute_density_field_from_geometries as dens
from carto_flow.flow_cartogram.velocity import VelocityComputerFFTW
from carto_flow.flow_cartogram.displacement import displace_coords_numba as disp
import numpy as np, shapely

g = load("districts")
val = g["value"].to_numpy(float)
rho_t = val.sum() / g.geometry.area.sum()
def run(n, alpha=1.0, R=10, floor=0.125, gdf=g):
    ss.FLOOR = floor
    if alpha is None: os.environ.pop("CF_ALPHA", None)
    else: os.environ["CF_ALPHA"] = str(alpha)
    return create_flow_cartogram(gdf, "value", options=MorphOptions(n_iter=n, mean_tol=1e-6, max_tol=1e-6, stall_patience=None, show_progress=False, recompute_every=R))

print("R, alpha, iterations -> max%, signed log2 err of 88 and 294, worst region")
for R, a, n in [(10,1,1280),(10,1,2560),(10,1,10240),(1,0.1,2560),(1,1,1280),(10,None,2560)]:
    r = run(n, a, R)
    e = r.best.errors.log_errors
    print(R, a, n, f"{r.best.errors.max_error_pct:.2e}", f"{e[88]:+.2e} {e[294]:+.2e}", int(np.abs(e).argmax()), r.status.value, r.niterations, flush=True)

# operator probe at the stuck state
r = run(2560, 1.0, 10)
geoms = np.asarray(r.best.geometry, dtype=object)
grid = r.grid if hasattr(r, "grid") else None
print("grid attr", type(grid), [a for a in vars(r)])
exec(open(os.path.join(S, "ca.py")).read().split("print(\"R, alpha")[0])
r = run(2560, 1.0, 10)
grid = r.grid; vc = VelocityComputerFFTW(grid, threads=2)
G = np.asarray(r.best.geometry, dtype=object)
T, C, off = shapely.to_ragged_array(G)
tgt = lambda A: val / val.sum() * A.sum()
build = lambda c: shapely.from_ragged_array(T, c, off)
def err(c):
    A = shapely.area(build(c)); return np.log2(A / tgt(A))
def field(c):
    rho, mask = dens(list(build(c)), val, grid, r.target_density, return_geometry_mask=True)
    vx, vy = vc.compute(rho); return rho, vx.copy(), vy.copy()
def move(c, vx, vy, tau):
    return disp(c.copy(), grid.x_coords, grid.y_coords, vx, vy, tau, grid.dx, grid.dy, use_parallel=False)
e0 = err(C); rho, vx, vy = field(C); tau = 1 / r.target_density
for i in (88, 294):
    A = shapely.area(G[i]); per = shapely.length(G[i]); nv = shapely.get_num_coordinates(G[i])
    print("region", i, "cells", round(A / (grid.dx*grid.dy), 1), "vertices", nv, "parts", shapely.get_num_geometries(G[i]), "error", f"{e0[i]:+.2e}", "mean vertex spacing in cells", round(per / nv / grid.dx, 2))
# response of one step of size eps*tau, per unit rho: ideal d(error)/d(tau*rho) = -error
for eps in (1.0, 0.1, 0.01):
    e1 = err(move(C, vx, vy, eps * tau))
    print("eps", eps, "response/ideal:", {i: round(float((e1[i]-e0[i])/(-e0[i]*eps)), 3) for i in (88, 294, 44, 107, 10)})
def cycles(n, substeps, c=C):
    for _ in range(n):
        _, vx, vy = field(c)
        for _ in range(substeps):
            c = move(c, vx, vy, tau / substeps)
    return c
for n in (1, 10, 100):
    for sub in (1, 10):
        e = err(cycles(n, sub)); print("cycles", n, "substeps", sub, f"e88 {e[88]:+.3e} e294 {e[294]:+.3e} max {np.abs(e).max():.3e} argmax {int(np.abs(e).argmax())}", flush=True)

print("--- diagnostics")
print("percentiles |e|", [f"{x:.1e}" for x in np.percentile(np.abs(e0), [50, 90, 99])], "n>1e-6", int((np.abs(e0) > 1e-6).sum()), "signed median", f"{np.median(e0):+.1e}")
rho, vx, vy = field(C); _, mask = dens(list(G), val, grid, r.target_density, return_geometry_mask=True)
print("mean(rho)/target-1", f"{rho.mean()/r.target_density-1:+.2e}", " outside cells", f"{(mask<0).mean():.2f}")
for i in (88, 294):
    inside = (shapely.contains_xy(G[i], grid.X.ravel(), grid.Y.ravel())).reshape(grid.X.shape)
    d = rho[inside] / rho.mean() - 1
    print(i, "interior cells", int(inside.sum()), "rho/mean-1 in interior: median", f"{np.median(d):+.2e}", "min", f"{d.min():+.2e}", "max", f"{d.max():+.2e}")
# sanity of the probe far from convergence
r2 = run(60, 1.0, 10); G2 = np.asarray(r2.snapshots[-1].geometry, dtype=object)
T2, C2, off2 = shapely.to_ragged_array(G2)
A0 = shapely.area(G2); E0 = np.log2(A0 / tgt(A0)); _, vx2, vy2 = (lambda: (None,) + tuple(field_of(C2, T2, off2)))() if False else (None, None, None)
rr, mm = dens(list(G2), val, grid, r.target_density, return_geometry_mask=True); ux, uy = [a.copy() for a in vc.compute(rr)]
A1 = shapely.area(shapely.from_ragged_array(T2, move(C2, ux, uy, 0.01 * tau), off2))
resp = np.log2(A1 / A0) / (0.01) / (-E0)
big = np.abs(E0) > np.percentile(np.abs(E0), 50)
print("probe far from target: response/ideal percentiles 10/50/90", np.round(np.percentile(resp[big], [10, 50, 90]), 2), "region 88", np.round(resp[88], 2), "294", np.round(resp[294], 2))

print("--- flux")
frac = lambda poly: __import__("carto_flow.flow_cartogram.density", fromlist=["x"])
from shapely.geometry import box
XE, YE = grid.x_edges, grid.y_edges
def coverage(poly):
    b = poly.bounds
    ix = range(max(np.searchsorted(XE, b[0]) - 2, 0), min(np.searchsorted(XE, b[2]) + 1, grid.sx))
    iy = range(max(np.searchsorted(YE, b[1]) - 2, 0), min(np.searchsorted(YE, b[3]) + 1, grid.sy))
    return [(j, i, shapely.area(shapely.intersection(poly, box(XE[i], YE[j], XE[i+1], YE[j+1]))) / (grid.dx*grid.dy)) for j in iy for i in ix]
dvx = np.fft.irfft2(np.fft.rfft2(vx) * (1j * 2*np.pi*np.fft.rfftfreq(grid.sx, grid.dx))[None, :], s=vx.shape)
dvy = np.fft.irfft2(np.fft.rfft2(vy) * (1j * 2*np.pi*np.fft.fftfreq(grid.sy, grid.dy))[:, None], s=vy.shape)
div = dvx + dvy
for i in (88, 294):
    cov = coverage(G[i]); A = shapely.area(G[i]); cell = grid.dx*grid.dy
    ideal = sum(w * (rho[j, k] - rho.mean()) for j, k, w in cov) * cell / r.target_density / A
    spec = sum(w * div[j, k] for j, k, w in cov) * cell / r.target_density / A
    A1 = shapely.area(shapely.from_ragged_array(T, move(C, vx, vy, tau), off))[i]
    print(i, f"dA/A per unit step: rasterized density deviation {ideal:+.2e}, divergence of the grid field {spec:+.2e}, actual vertex move {(A1-A)/A:+.2e}; expected from error {-(e0[i]*np.log(2)):+.2e}")

print("--- restart from the stuck geometry")
import geopandas as gpd
os.environ["CF_ALPHA"] = "1.0"
g2 = gpd.GeoDataFrame({"value": val}, geometry=list(G), crs=g.crs)
for label, kw in [("grid 256", dict(grid=256)), ("grid 384", dict(grid=384)), ("grid 256 center", dict(grid=256, density_rasterization="center"))]:
    rr = create_flow_cartogram(g2, "value", options=MorphOptions(n_iter=1000, mean_tol=1e-6, max_tol=1e-6, stall_patience=None, show_progress=False, **kw), validate=False)
    e = rr.best.errors.log_errors
    print(label, rr.status.value, rr.niterations, f"e88 {e[88]:+.1e} e294 {e[294]:+.1e} max {rr.best.errors.max_error_pct:.1e}%", flush=True)
print("cells per region at grid 256: percentiles 1/10/50", np.round(np.percentile(shapely.area(G)/(grid.dx*grid.dy), [1, 10, 50]), 1), "grid", grid.sx, grid.sy)
