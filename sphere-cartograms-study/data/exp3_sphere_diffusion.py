"""Experiment 3: minimal diffusion cartogram on the sphere (Gastner-Newman 2004, on S^2).

- Density rho on a latitude-longitude grid of cells (finite volumes, exact cell areas).
- Diffusion d rho/dt = Laplace-Beltrami(rho), implicit Euler: FFT in longitude, one tridiagonal solve in
  latitude per zonal wavenumber m (a fast direct solver; the poles need no boundary condition because the
  face length cos(lat) is zero there).
- Velocity v = -grad_S(rho) / rho, as a 3-D tangent vector, interpolated to the points; points are moved in 3-D
  (Heun step) and put back on the unit sphere.
- Regions: spherical caps given as dense polygons; one crosses the antimeridian, one contains the north pole.
  The rest of the sphere (the "ocean") gets the mean land density, so it keeps its total area.
- Check: spherical area of the output polygons (great-circle edges) against the targets.

Run: PYTHONPATH=src python study_sphere/exp3_sphere_diffusion.py [n_lat]
"""

import json
import sys
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.linalg import solve_banded

NLAT = int(sys.argv[1]) if len(sys.argv) > 1 else 90
CFL = float(sys.argv[2]) if len(sys.argv) > 2 else 0.3  # largest step in cells
TAU_MAX = float(sys.argv[3]) if len(sys.argv) > 3 else 0.05
NLON = 2 * NLAT
DPHI = np.pi / NLAT
DLAM = 2 * np.pi / NLON
lat_f = np.linspace(-np.pi / 2, np.pi / 2, NLAT + 1)  # faces
lat_c = 0.5 * (lat_f[1:] + lat_f[:-1])
lon_c = -np.pi + DLAM * (np.arange(NLON) + 0.5)
cell_area = DLAM * (np.sin(lat_f[1:]) - np.sin(lat_f[:-1]))  # per row


def xyz(lon, lat):
    lon, lat = np.broadcast_arrays(lon, lat)
    return np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], axis=-1)


def lonlat(p):
    return np.arctan2(p[..., 1], p[..., 0]), np.arcsin(np.clip(p[..., 2], -1, 1))


# ---- regions: (center lon, center lat, radius, density) in degrees -------------------------------------------
REGIONS = [
    ("A antimeridian", 180.0, 5.0, 25.0, 4.0),
    ("B north pole", 0.0, 90.0, 22.0, 2.5),
    ("C low", 10.0, 25.0, 18.0, 0.4),
    ("D south", -60.0, -35.0, 15.0, 3.0),
    ("E small", 100.0, 20.0, 8.0, 6.0),
    ("F next to A", -150.0, -25.0, 12.0, 0.5),
]


def cap_polygon(lon0, lat0, r, n=720):
    """Unit vectors of a small circle of angular radius r around (lon0, lat0), counterclockwise seen from outside."""
    c = xyz(np.radians(lon0), np.radians(lat0))
    a = np.cross(c, [0, 0, 1.0]) if abs(c[2]) < 0.9 else np.cross(c, [1.0, 0, 0])
    a /= np.linalg.norm(a)
    b = np.cross(c, a)
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rr = np.radians(r)
    return np.cos(rr) * c + np.sin(rr) * (np.outer(np.cos(t), a) + np.outer(np.sin(t), b))


def sph_poly_area(P):
    """Signed solid angle of a closed spherical polygon with great-circle edges (vertices are unit vectors)."""
    c = P.mean(axis=0)
    c /= np.linalg.norm(c)
    a, b = P, np.roll(P, -1, axis=0)
    num = np.einsum("ij,ij->i", c[None, :].repeat(len(P), 0), np.cross(a, b))
    den = 1 + a @ c + np.einsum("ij,ij->i", a, b) + b @ c
    return np.abs(np.sum(2 * np.arctan2(num, den)))


# ---- initial density by sub-sampling the cells ---------------------------------------------------------------
def rasterize(sub=6):
    rho_val = np.zeros((NLAT, NLON))
    frac_land = np.zeros((NLAT, NLON))
    # sub-sample points equally spaced in sin(lat) and lon inside each cell, so each carries equal area
    s = (np.arange(sub) + 0.5) / sub
    lam = (lon_c[None, :, None] - DLAM / 2 + DLAM * s[None, None, :]).repeat(NLAT, 0)  # (NLAT, NLON, sub)
    sinphi = np.sin(lat_f[:-1])[:, None] + (np.sin(lat_f[1:]) - np.sin(lat_f[:-1]))[:, None] * s[None, :]
    phi = np.arcsin(sinphi)  # (NLAT, sub)
    pts = xyz(lam[:, :, :, None], phi[:, None, None, :])  # (NLAT, NLON, sub, sub, 3)
    for _, lo, la, r, d in REGIONS:
        c = xyz(np.radians(lo), np.radians(la))
        inside = (pts @ c) >= np.cos(np.radians(r))
        f = inside.mean(axis=(2, 3))
        rho_val += f * d
        frac_land += f
    return rho_val, frac_land


rho_land, frac = rasterize()
true_area = np.array([2 * np.pi * (1 - np.cos(np.radians(r))) for *_, r, _ in REGIONS])
values = np.array([d for *_, d in REGIONS]) * true_area
rho_ocean = values.sum() / true_area.sum()  # mean land density -> the ocean keeps its total area
rho0 = rho_land + (1 - frac) * rho_ocean
mean_rho = np.sum(rho0 * cell_area[:, None]) / (4 * np.pi)
target = values / mean_rho


# ---- implicit diffusion step: FFT in lon, tridiagonal in lat per wavenumber ----------------------------------
cf = np.cos(lat_f)
cf[0] = cf[-1] = 0.0  # no flux through the poles
k_m = (2 - 2 * np.cos(np.arange(NLON // 2 + 1) * DLAM)) / DLAM**2  # discrete -d2/dlam2 eigenvalues
A_row = cell_area / DLAM  # area per unit longitude


def diffuse(rho, tau):
    rh = np.fft.rfft(rho, axis=1)
    out = np.empty_like(rh)
    up = cf[1:-1] / DPHI / A_row[:-1]  # coupling of row j to j+1, scaled by row j area
    lo = cf[1:-1] / DPHI / A_row[1:]  # coupling of row j+1 to j
    diag_ns = (cf[1:] + cf[:-1]) / DPHI / A_row
    ew = DPHI / np.cos(lat_c) / A_row
    for m in range(rh.shape[1]):
        ab = np.zeros((3, NLAT), dtype=complex)
        ab[1] = 1 + tau * (diag_ns + ew * k_m[m])
        ab[0, 1:] = -tau * up
        ab[2, :-1] = -tau * lo
        out[:, m] = solve_banded((1, 1), ab, rh[:, m])
    return np.fft.irfft(out, n=NLON, axis=1)


def velocity3d(rho):
    """Cell-centered 3-D velocity -grad(rho)/rho."""
    # north-south neighbors; across the pole the neighbor is the polar row shifted by 180 deg of longitude
    half = NLON // 2
    up = np.vstack([rho[1:], np.roll(rho[-1:], half, axis=1)])
    dn = np.vstack([np.roll(rho[:1], half, axis=1), rho[:-1]])
    g_n = (up - dn) / (2 * DPHI)
    g_e = (np.roll(rho, -1, axis=1) - np.roll(rho, 1, axis=1)) / (2 * DLAM * np.cos(lat_c)[:, None])
    LON, LAT = np.meshgrid(lon_c, lat_c)
    e = np.stack([-np.sin(LON), np.cos(LON), np.zeros_like(LON)], -1)
    n = np.stack([-np.sin(LAT) * np.cos(LON), -np.sin(LAT) * np.sin(LON), np.cos(LAT)], -1)
    return -(g_e[..., None] * e + g_n[..., None] * n) / rho[..., None]


def interp(V, P):
    lon, lat = lonlat(P)
    fx = (lon - lon_c[0]) / DLAM
    i0 = np.floor(fx).astype(int)
    tx = (fx - i0)[:, None]
    fy = np.clip((lat - lat_c[0]) / DPHI, 0, NLAT - 1 - 1e-9)
    j0 = np.floor(fy).astype(int)
    ty = (fy - j0)[:, None]
    i0m, i1m = i0 % NLON, (i0 + 1) % NLON
    j1 = np.minimum(j0 + 1, NLAT - 1)
    v = V[j0, i0m] * (1 - tx) * (1 - ty) + V[j0, i1m] * tx * (1 - ty) + V[j1, i0m] * (1 - tx) * ty + V[j1, i1m] * tx * ty
    return v - np.sum(v * P, axis=1, keepdims=True) * P  # tangent part


polys = [cap_polygon(lo, la, r) for _, lo, la, r, _ in REGIONS]
# a graticule of points as "landmarks" to show the deformation of the ocean
glon, glat = np.meshgrid(np.radians(np.arange(-180, 180, 10.0)), np.radians(np.arange(-80, 81, 10.0)))
P = np.vstack(polys + [xyz(glon.ravel(), glat.ravel())])
splits = np.cumsum([len(p) for p in polys])

t0 = time.perf_counter()
rho = rho0.copy()
t, T_END = 0.0, 6.0
V = velocity3d(rho)
n_steps = 0
hist = []
while t < T_END:
    vmax = np.max(np.linalg.norm(V, axis=-1))
    tau = min(CFL * DPHI / vmax, TAU_MAX, T_END - t)
    rho_new = diffuse(rho, tau)
    V_new = velocity3d(rho_new)
    k1 = interp(V, P)
    P1 = P + tau * k1
    P1 /= np.linalg.norm(P1, axis=1, keepdims=True)
    k2 = interp(V_new, P1)
    P = P + 0.5 * tau * (k1 + k2)
    P /= np.linalg.norm(P, axis=1, keepdims=True)
    rho, V, t = rho_new, V_new, t + tau
    n_steps += 1
    if n_steps % 20 == 0:
        areas = np.array([sph_poly_area(p) for p in np.split(P, splits)[: len(polys)]])
        hist.append((t, float(np.mean(np.abs(np.log2(areas / target))))))
secs = time.perf_counter() - t0

out_polys = np.split(P, splits)[: len(polys)]
areas = np.array([sph_poly_area(p) for p in out_polys])
err = np.log2(areas / target)
mass_drift = abs(np.sum(rho * cell_area[:, None]) / np.sum(rho0 * cell_area[:, None]) - 1)
res = {
    "n_lat": NLAT,
    "steps": n_steps,
    "seconds": round(secs, 1),
    "final_density_contrast": float(rho.max() / rho.min()),
    "mass_drift": mass_drift,
    "regions": {REGIONS[i][0]: {"target_sr": float(target[i]), "area_sr": float(areas[i]), "err_pct": float((2 ** err[i] - 1) * 100)} for i in range(len(REGIONS))},
    "land_total_err_pct": float((areas.sum() / target.sum() - 1) * 100),
}
print(json.dumps(res, indent=1))
json.dump(res, open(f"study_sphere/exp3_results_{NLAT}.json", "w"), indent=1)

# ---- figure: two orthographic views and a lon/lat view, before and after ------------------------------------
def ortho(Q, lon0, lat0):
    c = xyz(np.radians(lon0), np.radians(lat0))
    e = np.array([-np.sin(np.radians(lon0)), np.cos(np.radians(lon0)), 0])
    n = np.cross(c, e)
    vis = Q @ c > 0
    return Q @ e, Q @ n, vis


fig, axs = plt.subplots(2, 3, figsize=(14, 9))
grat = P[splits[-1]:].reshape(glat.shape + (3,))
grat0 = xyz(glon, glat)
for row, (polys_, G, label) in enumerate([(polys, grat0, "input"), (out_polys, grat, "output")]):
    for col, (lo, la) in enumerate([(180, 20), (0, 60)]):
        ax = axs[row, col]
        ax.add_patch(plt.Circle((0, 0), 1, fill=False, color="0.4"))
        for k in range(G.shape[0]):
            x, y, v = ortho(G[k], lo, la)
            ax.plot(np.where(v, x, np.nan), np.where(v, y, np.nan), color="0.8", lw=0.5)
        for k in range(G.shape[1]):
            x, y, v = ortho(G[:, k], lo, la)
            ax.plot(np.where(v, x, np.nan), np.where(v, y, np.nan), color="0.8", lw=0.5)
        for i, p in enumerate(polys_):
            x, y, v = ortho(np.vstack([p, p[:1]]), lo, la)
            ax.plot(np.where(v, x, np.nan), np.where(v, y, np.nan), color=f"C{i}", lw=1.5)
        ax.set_aspect("equal")
        ax.set_xlim(-1.05, 1.05)
        ax.set_ylim(-1.05, 1.05)
        ax.set_axis_off()
        ax.set_title(f"{label}, orthographic view centered on lon {lo}, lat {la}", fontsize=9)
    ax = axs[row, 2]
    for i, p in enumerate(polys_):
        lon, lat = lonlat(p)
        lon = np.degrees(lon)
        jump = np.abs(np.diff(lon)) > 180
        lon = np.insert(lon, np.where(jump)[0] + 1, np.nan)
        lat = np.insert(np.degrees(lat), np.where(jump)[0] + 1, np.nan)
        ax.plot(lon, lat, ".", ms=1.0, color=f"C{i}",
                label=f"{REGIONS[i][0]}: d={REGIONS[i][4]}" + ("" if row == 0 else f", err {res['regions'][REGIONS[i][0]]['err_pct']:+.2f}%"))
    ax.set_xlim(-180, 180)
    ax.set_ylim(-90, 90)
    ax.set_title(f"{label}, lon/lat", fontsize=9)
    ax.legend(fontsize=7, loc="lower left", markerscale=6)
fig.suptitle(f"Diffusion cartogram on the sphere, {NLAT}x{NLON} lat-lon cells, {n_steps} steps, {secs:.0f} s; "
             f"area errors on the sphere: mean |err| {np.mean(np.abs((2 ** err - 1) * 100)):.2f}%")
fig.tight_layout()
fig.savefig(f"study_sphere/exp3_sphere_diffusion_{NLAT}.png", dpi=110)
