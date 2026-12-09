"""Experiment 1: planar flow cartogram on a projection, inverse-projected to the sphere.

For each projection: project the world (lon/lat read on a sphere of authalic radius), run the planar
flow cartogram on population, then
  - planar error: area in the plane vs the planar target (what the library reports),
  - domain check: vertices that left the valid domain of the projection,
  - spherical error A: densify the output in the plane (25 km), inverse-project, spherical area with geodesic edges,
  - spherical error B: inverse-project the vertices only, spherical area with geodesic edges.
Spherical target of a region = value share * total spherical area of all input regions.

Run from the repository root:  PYTHONPATH=src NUMBA_NUM_THREADS=2 python study_sphere/exp1_projection_roundtrip.py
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
import shapely

sys.path.insert(0, "study_sphere")
from common import PROJECTIONS, SPHERE_LL, R, load_world, log2_err, pct, sph_area_any

from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

warnings.filterwarnings("ignore")
COLUMN = sys.argv[1] if len(sys.argv) > 1 else "pop_est"
DROP = COLUMN == "pop_est"
world = load_world(drop_antarctic=DROP)
if COLUMN == "synthetic":
    # area times a factor in [1/2, 2], keeps Antarctica in (pole test)
    rng = np.random.default_rng(0)
    world["synthetic"] = [sph_area_any(g) for g in world.geometry] * 2.0 ** rng.uniform(-1, 1, len(world))

sph_in = np.array([sph_area_any(g) for g in world.geometry])
vals = world[COLUMN].to_numpy(float)
target_sph = vals / vals.sum() * sph_in.sum()


def in_domain(name, x, y):
    if name == "lambert_cea":
        return (np.abs(y) <= R) & (np.abs(x) <= np.pi * R)
    if name == "mollweide":
        return (x / (2 * np.sqrt(2) * R)) ** 2 + (y / (np.sqrt(2) * R)) ** 2 <= 1
    if name == "eckert4":
        # Eckert IV: |y| <= 1.3265 R, x bound depends on latitude; test by a round trip
        return None
    if name == "robinson":
        return None
    return (np.abs(x) <= 180) & (np.abs(y) <= 90)


results = {}
geoms_out = {}
for name, (proj, equal_area) in PROJECTIONS.items():
    gp = world.copy()
    if proj is not None:
        gp = gp.to_crs(proj)
    else:
        gp = gp.set_crs("EPSG:4326", allow_override=True)
    t0 = time.time()
    carto = create_flow_cartogram(gp, COLUMN, options=MorphOptions(grid=512, n_iter=500, show_progress=False), validate=False)
    dt = time.time() - t0
    out = carto.to_geodataframe()
    planar = out.geometry.area.to_numpy()
    target_pl = vals / vals.sum() * gp.geometry.area.sum()
    floor = MorphOptions().error_floor
    e_planar = log2_err(np.maximum(planar, floor * target_pl.mean()), np.maximum(target_pl, floor * target_pl.mean()))
    lib = carto.get_errors()

    # domain check
    xy = shapely.get_coordinates(out.geometry.to_numpy())
    if proj is not None:
        inv = pyproj.Transformer.from_crs(proj, SPHERE_LL, always_xy=True)
        lon, lat = inv.transform(xy[:, 0], xy[:, 1])
        ok = np.isfinite(lon) & np.isfinite(lat)
        dom = in_domain(name, xy[:, 0], xy[:, 1])
        if dom is not None:
            ok &= dom
        # a round trip catches the projections without a closed-form domain test
        fwd = pyproj.Transformer.from_crs(SPHERE_LL, proj, always_xy=True)
        xb, yb = fwd.transform(lon, lat)
        ok &= np.hypot(xb - xy[:, 0], yb - xy[:, 1]) < 1.0
    else:
        ok = in_domain(name, xy[:, 0], xy[:, 1])
    n_out = int((~ok).sum())

    # spherical areas
    def to_sphere(geom, densify):
        g = shapely.segmentize(geom, densify) if densify else geom
        if proj is None:
            return g
        return shapely.transform(g, lambda c: np.column_stack(inv.transform(c[:, 0], c[:, 1])))

    seg = 25_000.0 if proj is not None else 0.25
    sphA, sphB = [], []
    for g in out.geometry:
        try:
            sphA.append(sph_area_any(to_sphere(g, seg)))
            sphB.append(sph_area_any(to_sphere(g, None)))
        except Exception:
            sphA.append(np.nan)
            sphB.append(np.nan)
    sphA, sphB = np.array(sphA), np.array(sphB)
    fs = floor * target_sph.mean()
    eA = log2_err(np.maximum(sphA, fs), np.maximum(target_sph, fs))
    eB = log2_err(np.maximum(sphB, fs), np.maximum(target_sph, fs))
    # error of the spherical areas against the planar areas (the round-trip error itself)
    e_rt = log2_err(sphA, planar / gp.geometry.area.sum() * sph_in.sum())

    def summ(e):
        f = np.isfinite(e)
        return {
            "mean_pct": float(np.mean(pct(e[f]))),
            "max_pct": float(np.max(pct(e[f]))),
            "n_nan": int((~f).sum()),
            "worst": world.name[np.nanargmax(np.where(f, np.abs(e), np.nan))],
        }

    results[name] = {
        "equal_area": equal_area,
        "seconds": round(dt, 1),
        "status": str(carto.status),
        "planar": summ(e_planar),
        "sphere_densified": summ(eA),
        "sphere_vertices_only": summ(eB),
        "roundtrip_vs_planar": summ(e_rt),
        "library_planar_mean_max_pct": [round(lib.mean_error_pct, 2), round(lib.max_error_pct, 1)],
        "vertices_outside_domain": n_out,
        "regions_not_invertible": list(world.name[~np.isfinite(sphA)]),
        "vertices_total": int(len(xy)),
    }
    geoms_out[name] = (out, e_planar, eA)
    print(name, json.dumps(results[name], indent=1), flush=True)

json.dump(results, open(f"study_sphere/exp1_results_{COLUMN}.json", "w"), indent=1)

# figure: cartograms (top) colored by spherical error after the round trip
names = list(PROJECTIONS)
fig, axs = plt.subplots(2, 3, figsize=(16, 7.5))
for ax, name in zip(axs.flat, names):
    out, e_planar, eA = geoms_out[name]
    out = out.assign(sph_err=np.clip(eA, -1, 1))
    out.plot(column="sph_err", cmap="RdBu_r", vmin=-1, vmax=1, ax=ax, edgecolor="k", linewidth=0.15,
             missing_kwds={"color": "gold", "edgecolor": "k", "linewidth": 0.15})
    # outline of the projection domain (the meridians +-180 and the poles)
    t = np.linspace(-90, 90, 181)
    ring_lon = np.concatenate([np.full(181, -180.0), np.linspace(-180, 180, 361), np.full(181, 180.0), np.linspace(180, -180, 361)])
    ring_lat = np.concatenate([t, np.full(361, 90.0), t[::-1], np.full(361, -90.0)])
    proj = PROJECTIONS[name][0]
    if proj is not None:
        ring_lon, ring_lat = pyproj.Transformer.from_crs(SPHERE_LL, proj, always_xy=True).transform(
            np.clip(ring_lon, -179.999999, 179.999999), ring_lat)
    ax.plot(ring_lon, ring_lat, color="0.5", lw=0.8)
    r = results[name]
    ax.set_title(
        f"{name}: planar mean {r['planar']['mean_pct']:.1f}%\n"
        f"sphere mean {r['sphere_densified']['mean_pct']:.1f}% / max {r['sphere_densified']['max_pct']:.0f}%"
        f", out of domain {r['vertices_outside_domain']}",
        fontsize=9,
    )
    ax.set_axis_off()
axs.flat[-1].set_axis_off()
sm = plt.cm.ScalarMappable(cmap="RdBu_r", norm=plt.Normalize(-1, 1))
fig.colorbar(sm, ax=axs.flat[-1], fraction=0.5, label="log2(spherical area / target), clipped to +-1;\ngold: region left the projection domain (no inverse)")
fig.suptitle(f"Planar flow cartogram ({COLUMN}) on five planar coordinate systems, areas measured on the sphere")
fig.tight_layout()
fig.savefig(f"study_sphere/exp1_roundtrip_{COLUMN}.png", dpi=110)
