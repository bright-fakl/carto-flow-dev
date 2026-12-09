"""Experiment 2: flow cartogram on Lambert cylindrical equal-area with a periodic east-west boundary and
reflecting poles, against the padded fully periodic FFT that the library uses.

A minimal re-implementation of the library's flow step (density by exact rasterization from
carto_flow, Poisson potential grad^2 phi = rho - mean, v = grad phi normalized, explicit Euler steps):
  - "padded": grid = domain + 50 % margin on each side, FFT periodic in x and y (as the library).
  - "periodic": grid = exactly the CEA domain [-pi R, pi R] x [-R, R]; FFT in x (east and west edge are
    neighbors), DCT-II in y (Neumann: no flow through the pole lines y = +-R). Polygons are rasterized
    with copies shifted by +-2 pi R, so a region that crosses the antimeridian counts on both sides.
Vertices are free to leave [-pi R, pi R] in x (they wrap on the sphere); in y they are clamped to [-R, R].

Run from the repository root: PYTHONPATH=src NUMBA_NUM_THREADS=2 python study_sphere/exp2_cea_periodic.py
"""

import json
import sys
import time
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyproj
import scipy.fft as sfft
import shapely

sys.path.insert(0, "study_sphere")
from common import SPHERE_LL, R, load_world, log2_err, pct, sph_area_any

from carto_flow.flow_cartogram.density import compute_density_field_from_geometries
from carto_flow.flow_cartogram.grid import Grid

warnings.filterwarnings("ignore")
CEA = f"+proj=cea +R={R} +lon_0=0"
W, H = 2 * np.pi * R, 2 * R
NX = 512
N_STEPS = int(sys.argv[1]) if len(sys.argv) > 1 else 400

world = load_world(drop_antarctic=True)
gp = world.to_crs(CEA)
vals = world.pop_est.to_numpy(float)
geoms0 = list(gp.geometry)
total_area = sum(g.area for g in geoms0)
target = vals / vals.sum() * total_area
mean_density = vals.sum() / total_area
floor = 1e-3 * target.mean()


def bilinear(xc, yc, field, x, y, periodic_x):
    """Bilinear interpolation of a cell-centered field at points (x, y)."""
    dx, dy = xc[1] - xc[0], yc[1] - yc[0]
    fx = (x - xc[0]) / dx
    fy = np.clip((y - yc[0]) / dy, 0, len(yc) - 1 - 1e-9)
    i0 = np.floor(fx).astype(int)
    tx = fx - i0
    if periodic_x:
        i0m, i1m = np.mod(i0, len(xc)), np.mod(i0 + 1, len(xc))
    else:
        i0m, i1m = np.clip(i0, 0, len(xc) - 1), np.clip(i0 + 1, 0, len(xc) - 1)
    j0 = np.floor(fy).astype(int)
    j1 = np.minimum(j0 + 1, len(yc) - 1)
    ty = fy - j0
    return (
        field[j0, i0m] * (1 - tx) * (1 - ty)
        + field[j0, i1m] * tx * (1 - ty)
        + field[j1, i0m] * (1 - tx) * ty
        + field[j1, i1m] * tx * ty
    )


def velocity_padded(rho, grid):
    ny, nx = rho.shape
    kx = 2 * np.pi * np.fft.rfftfreq(nx, grid.dx)
    ky = 2 * np.pi * np.fft.fftfreq(ny, grid.dy)
    KX, KY = np.meshgrid(kx, ky)
    den = KX**2 + KY**2
    den[0, 0] = 1
    ph = -np.fft.rfft2(rho - rho.mean()) / den
    ph[0, 0] = 0
    vx = np.fft.irfft2(1j * KX * ph, s=rho.shape)
    vy = np.fft.irfft2(1j * KY * ph, s=rho.shape)
    return vx, vy


def velocity_periodic_neumann(rho, grid):
    """FFT in x (periodic), DCT-II in y (Neumann at the cell faces y = +-R)."""
    ny, nx = rho.shape
    r = rho - rho.mean()
    rh = sfft.dct(np.fft.rfft(r, axis=1), type=2, axis=0)
    kx = 2 * np.pi * np.fft.rfftfreq(nx, grid.dx)
    ky = np.pi * np.arange(ny) / (ny * grid.dy)
    KX, KY = np.meshgrid(kx, ky)
    den = KX**2 + KY**2
    den[0, 0] = 1
    ph = -rh / den
    ph[0, 0] = 0
    phi = np.fft.irfft(sfft.idct(ph, type=2, axis=0), n=nx, axis=1)
    vx = (np.roll(phi, -1, axis=1) - np.roll(phi, 1, axis=1)) / (2 * grid.dx)
    pad = np.vstack([phi[:1], phi, phi[-1:]])  # mirror ghost rows: zero normal derivative at the faces
    vy = (pad[2:] - pad[:-2]) / (2 * grid.dy)
    return vx, vy


def velocity_sphere(rho, grid):
    """Laplace-Beltrami Poisson solve on the CEA grid (x = R lon, y = R sin lat; equal-area cells).

    Finite volumes in (lon, s = sin lat): FFT in lon, one tridiagonal solve in s per wavenumber.
    Returns the planar CEA velocity (u_x, u_y) of v = grad_S phi and the speed of v on the sphere."""
    from scipy.linalg import solve_banded

    ny, nx = rho.shape
    dl, ds = grid.dx / R, grid.dy / R
    s_c = grid.y_coords / R
    s_f = np.linspace(-1, 1, ny + 1)
    cf = 1 - s_f**2  # zero at the poles: no flux, no boundary condition needed
    cc = 1 - s_c**2
    f = rho - rho.mean()
    fh = np.fft.rfft(f, axis=1)
    k_m = (2 - 2 * np.cos(np.arange(nx // 2 + 1) * dl)) / dl**2
    ph = np.empty_like(fh)
    for m in range(fh.shape[1]):
        ab = np.zeros((3, ny), dtype=complex)
        ab[1] = -(cf[1:] + cf[:-1]) / ds**2 - k_m[m] / cc - (1e-9 if m == 0 else 0.0)
        ab[0, 1:] = cf[1:-1] / ds**2
        ab[2, :-1] = cf[1:-1] / ds**2
        ph[:, m] = solve_banded((1, 1), ab, fh[:, m])
    phi = np.fft.irfft(ph, n=nx, axis=1)
    phi_l = (np.roll(phi, -1, axis=1) - np.roll(phi, 1, axis=1)) / (2 * dl)
    pad = np.vstack([phi[:1], phi, phi[-1:]])
    phi_s = (pad[2:] - pad[:-2]) / (2 * ds)
    ux = R * phi_l / cc[:, None]  # d(R lon)/dt
    uy = R * cc[:, None] * phi_s  # d(R sin lat)/dt
    speed = np.hypot(phi_l / np.sqrt(cc)[:, None], np.sqrt(cc)[:, None] * phi_s)  # |v| on the unit sphere
    return ux, uy, speed


def run(mode):
    if mode == "padded":
        # 50 % margin on each side, same cell size as the periodic grid
        grid = Grid((-W, -H, W, H), (2 * NX, 2 * int(NX * H / W)))
    else:
        grid = Grid((-W / 2, -H / 2, W / 2, H / 2), (NX, int(NX * H / W)))
    xc, yc = grid.x_coords, grid.y_coords
    coords = [shapely.get_coordinates(g) for g in geoms0]
    ring_len = [shapely.get_num_coordinates(shapely.get_rings(shapely.get_parts(g))) for g in geoms0]
    n_wind = 0
    hist = []
    vmax0 = None
    t0 = time.perf_counter()
    for step in range(N_STEPS + 1):
        geoms = [shapely.set_coordinates(g, c) for g, c in zip(geoms0, coords)]
        areas = np.array([g.area for g in geoms])
        e = log2_err(np.maximum(areas, floor), np.maximum(target, floor))
        hist.append(float(pct(np.mean(np.abs(e)))))  # mean |log2 error|, as a percentage
        if step == N_STEPS:
            break
        if mode in ("periodic", "sphere"):
            rgeoms = geoms + [shapely.affinity.translate(g, s) for s in (-W, W) for g in geoms]
            rvals = np.concatenate([vals, vals, vals])
            rho = compute_density_field_from_geometries(rgeoms, rvals, grid, mean_density)
            if mode == "periodic":
                vx, vy = velocity_periodic_neumann(rho, grid)
            else:
                vx, vy, speed = velocity_sphere(rho, grid)
        else:
            rho = compute_density_field_from_geometries(geoms, vals, grid, mean_density)
            vx, vy = velocity_padded(rho, grid)
        if mode == "sphere":
            vmax = speed.max()
            if vmax0 is None:
                vmax0 = vmax
            scale = 0.5 * (grid.dy / R) / vmax0  # sphere step: 1/2 cell (at the equator) at the start
        else:
            vmax = np.max(np.hypot(vx, vy))
            if vmax0 is None:
                vmax0 = vmax
            scale = 0.5 * min(grid.dx, grid.dy) / vmax * (vmax / vmax0)  # step: 1/2 cell at the start
        new = []
        for c in coords:
            x, y = c[:, 0], c[:, 1]
            if mode in ("periodic", "sphere"):
                ux = bilinear(xc, yc, vx, x, y, True)
                # v_y goes to zero at the pole lines: interpolate between the outer row and the face
                uy = bilinear(xc, yc, vy, x, y, True)
                edge = np.clip((H / 2 - np.abs(y)) / (grid.dy / 2), 0, 1)
                uy = np.where(np.abs(y) > yc[-1], uy * edge, uy)
                nx_, ny_ = x + scale * ux, np.clip(y + scale * uy, -H / 2, H / 2)
            else:
                ux = bilinear(xc, yc, vx, x, y, False)
                uy = bilinear(xc, yc, vy, x, y, False)
                nx_, ny_ = x + scale * ux, y + scale * uy
            if mode in ("periodic", "sphere"):
                # keep each edge the short way round: consecutive vertices less than half a turn apart in x
                rings = np.split(nx_, np.cumsum(ring_len[len(new)])[:-1])
                for k, xr in enumerate(rings):
                    d = np.diff(xr)
                    xr = xr[0] + np.concatenate([[0.0], np.cumsum(d - W * np.round(d / W))])
                    if abs(xr[-1] - xr[0]) > 1.0:  # the ring winds around a pole: not representable
                        n_wind += 1
                    xr[-1] = xr[0]  # exact closure (the cumulative sum rounds)
                    rings[k] = xr
                nx_ = np.concatenate(rings)
            new.append(np.column_stack([nx_, ny_]))
        coords = new
    secs = time.perf_counter() - t0
    run.n_wind = n_wind
    return geoms, hist, secs, (grid, vx, vy, rho)


inv = pyproj.Transformer.from_crs(CEA, SPHERE_LL, always_xy=True)
sph_in = np.array([sph_area_any(g) for g in world.geometry])
target_sph = vals / vals.sum() * sph_in.sum()
fs = 1e-3 * target_sph.mean()


def to_sphere(g):
    g = shapely.segmentize(g, 25_000.0)

    def f(c):
        x = (c[:, 0] + W / 2) % W - W / 2  # wrap east-west
        lon, lat = inv.transform(x, c[:, 1])
        return np.column_stack([lon, lat])

    return shapely.transform(g, f)


results, outs = {}, {}
for mode in ["padded", "periodic", "sphere"]:
    geoms, hist, secs, fields = run(mode)
    xy = np.vstack([shapely.get_coordinates(g) for g in geoms])
    out_y = int((np.abs(xy[:, 1]) > H / 2).sum())
    out_x = int((np.abs(xy[:, 0]) > W / 2).sum())
    sph = []
    for g in geoms:
        try:
            a = sph_area_any(to_sphere(g))
        except Exception:
            a = np.nan
        sph.append(a)
    sph = np.array(sph)
    areas = np.array([g.area for g in geoms])
    e_sph = log2_err(np.maximum(sph, fs), np.maximum(target_sph, fs))
    e_rt = log2_err(sph, areas / total_area * sph_in.sum())
    f = np.isfinite(e_sph)
    results[mode] = {
        "seconds": round(secs, 1),
        "planar_mean_pct_first_last": [round(hist[0], 2), round(hist[-1], 2)],
        "sphere_mean_pct": float(pct(np.mean(np.abs(e_sph[f])))),
        "sphere_median_pct": float(np.median(pct(e_sph[f]))),
        "roundtrip_max_pct": float(np.nanmax(pct(e_rt))),
        "vertices_beyond_pole_lines": out_y,
        "vertices_on_pole_lines": int((np.abs(xy[:, 1]) >= H / 2 * (1 - 1e-9)).sum()),
        "ring_winding_events": getattr(run, "n_wind", 0) if mode != "padded" else None,
        "vertices_beyond_antimeridian_wrapped": out_x,
        "regions_not_invertible": list(world.name[~f]),
    }
    outs[mode] = (geoms, e_sph, hist, fields)
    print(mode, json.dumps(results[mode]), flush=True)

json.dump(results, open("study_sphere/exp2_results.json", "w"), indent=1)
import geopandas as gpd

for mode in ["padded", "sphere"]:
    ll = []
    for g in outs[mode][0]:
        try:
            ll.append(to_sphere(g))
        except Exception:
            ll.append(None)
    gpd.GeoDataFrame({"name": world.name, "log2_err": outs[mode][1]}, geometry=ll, crs=SPHERE_LL).to_parquet(
        f"study_sphere/exp2_{mode}_lonlat.parquet")

fig, axs = plt.subplots(2, 3, figsize=(20, 8), gridspec_kw={"height_ratios": [1.0, 0.8]})
for ax, mode in zip(axs[0], ["padded", "periodic", "sphere"]):
    geoms, e_sph, hist, _ = outs[mode]
    import geopandas as gpd

    d = gpd.GeoDataFrame({"e": np.clip(e_sph, -1, 1)}, geometry=geoms)
    d.plot(column="e", cmap="RdBu_r", vmin=-1, vmax=1, ax=ax, edgecolor="k", linewidth=0.15,
           missing_kwds={"color": "gold", "edgecolor": "k", "linewidth": 0.15})
    ax.plot([-W / 2, W / 2, W / 2, -W / 2, -W / 2], [-H / 2, -H / 2, H / 2, H / 2, -H / 2], color="0.5", lw=0.8)
    r = results[mode]
    ax.set_title(f"{mode}: planar mean error {r['planar_mean_pct_first_last'][1]:.1f}% after {N_STEPS} steps\n"
                 f"sphere mean {r['sphere_mean_pct']:.1f}%, regions without inverse: {len(r['regions_not_invertible'])}",
                 fontsize=9)
    ax.set_xlim(-0.75 * W, 0.75 * W)
    ax.set_aspect("equal")
    ax.set_axis_off()
# velocity fields of the first step: east-west component near the antimeridian
ax = axs[1, 0]
for mode, ls in [("padded", "-"), ("periodic", "--"), ("sphere", ":")]:
    ax.plot(outs[mode][2], ls, label=mode)
ax.set_yscale("log")
ax.set_xlabel("step")
ax.set_ylabel("mean planar error (%)")
ax.legend()
ax = axs[1, 1]
for mode, c in [("padded", "C0"), ("periodic", "C1"), ("sphere", "C2")]:
    grid, vx, vy, rho = outs[mode][3]
    xc, yc = grid.x_coords, grid.y_coords
    inside = np.abs(yc) <= H / 2
    lat = np.degrees(np.arcsin(np.clip(yc[inside] / R, -1, 1)))
    ie = np.argmin(np.abs(xc - (W / 2 - grid.dx / 2)))  # last column west of the antimeridian
    iw = np.argmin(np.abs(xc - (-W / 2 + grid.dx / 2)))  # first column east of it
    s_ = np.abs(vx[inside]).max()
    ax.plot(lat, vx[inside, ie] / s_, "-", color=c, label=f"{mode}: v_x at 179.6 E")
    ax.plot(lat, vx[inside, iw] / s_, ":", color=c, label=f"{mode}: v_x at 179.6 W")
ax.set_xlabel("latitude (deg)")
ax.set_ylabel("v_x / max|v_x| (last step)")
ax.set_title("east-west velocity on the two sides of the antimeridian (equal values = continuous field)", fontsize=9)
ax.legend(fontsize=8)
axs[1, 2].set_axis_off()
fig.suptitle("Lambert cylindrical equal-area coordinates: padded planar FFT (library), periodic east-west + reflecting poles (planar Laplacian), "
             "and the Laplace-Beltrami operator of the sphere on the same grid; color = log2(spherical area / target)")
fig.tight_layout()
fig.savefig("study_sphere/exp2_cea_periodic.png", dpi=110)
