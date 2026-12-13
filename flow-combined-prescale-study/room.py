"""Morph alone, with each region's area change spread unevenly inside it: a growing region grows where it has room
(far from other groups), a shrinking one shrinks where it has none. Each region's total change is as before."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import math
import numpy as np, shapely
from scipy.spatial import cKDTree
import make_figures as M
from carto_flow.flow_cartogram import MorphOptions
from carto_flow.flow_cartogram.density import compute_density_field_from_geometries
from carto_flow.flow_cartogram.displacement import displace_coords_numba
from carto_flow.flow_cartogram.velocity import VelocityComputerFFTW
from prescale_flow import _boundary_points
from run_ls_cases import cases


def morph(geometries, values, groups, room=None, low=0.05, n_iter=2000, ramp=50, every=3):
    """``room``: distance from other groups at which a point has full room (None: uniform source, the plain morph)."""
    geoms = np.array(geometries, dtype=object)
    L = math.sqrt(shapely.area(geoms).sum())
    geoms = shapely.orient_polygons(shapely.segmentize(geoms, 0.0025 * L))
    geoms = np.array([g if g.geom_type == "MultiPolygon" else shapely.multipolygons([g]) for g in geoms], dtype=object)
    gtype, X, offsets = shapely.to_ragged_array(list(geoms))
    group_of = {i: k for k, idx in enumerate(groups) for i in idx}
    target = values / (values.sum() / shapely.area(geoms).sum())
    opts = MorphOptions(grid=1024)
    grid = opts.get_grid(opts._calculate_bounds_from_geometries(list(geoms)))
    vc = VelocityComputerFFTW(grid, Dx=opts.Dx, Dy=opts.Dy)
    cells = np.column_stack([grid.X.ravel(), grid.Y.ravel()])
    best = None
    for it in range(n_iter):
        cur = shapely.from_ragged_array(gtype, X, offsets)
        areas = shapely.area(cur)
        err = np.abs(np.log2(areas / target))
        score = max(err.mean() / math.log2(1.05), err.max() / math.log2(1.1))
        if best is None or score < best[0]:
            best = (score, it, X.copy())
        if score < 1:
            break
        if it % every == 0:
            src = np.log(target / areas)
            if room is None:
                rho = compute_density_field_from_geometries(list(cur), src * areas, grid, 0.0)
            else:
                coasts = [_boundary_points([cur[i] for i in idx], 0.0025 * L) for idx in groups]
                rho = np.zeros(grid.X.size)
                for i in range(len(cur)):
                    cover = compute_density_field_from_geometries([cur[i]], np.array([areas[i]]), grid, 0.0).ravel()
                    inside = np.flatnonzero(cover > 0)
                    others = np.concatenate([c for k, c in enumerate(coasts) if k != group_of[i]])
                    d = cKDTree(others).query(cells[inside])[0]
                    free = np.clip(d / room, 0, 1) ** 2
                    w = low + (free if src[i] > 0 else 1 - free)
                    rho[inside] += src[i] * cover[inside] * w * cover[inside].sum() / (cover[inside] * w).sum()
                rho = rho.reshape(grid.X.shape)
            vx, vy = vc.compute(rho)
        f = 1.0 / (ramp - it) if it < ramp - 10 else 0.1
        X = displace_coords_numba(X, grid.x_coords, grid.y_coords, vx, vy, f, grid.dx, grid.dy)
    out = list(shapely.from_ragged_array(gtype, best[2], offsets))
    return out, dict(iterations=it + 1, converged=best[0] < 1)


res = {}
for C in cases():
    for room in (None, 0.6, 1.2):
        geoms = list(C["geoms"])
        out, info = morph(geoms, C["values"], C["comps"], room)
        sim = [round(float(M.iou_similarity(M.normalize(a), M.normalize(shapely.make_valid(x)))), 2) for a, x in zip(geoms, out)][:2]
        print(f"{C['case']:8s} room {room} it {info['iterations']:4d} conv {info['converged']} overlap {100 * M.overlap(out)[0]:.2g}% invalid {sum(not x.is_valid for x in out)} "
              f"gap {out[0].distance(out[1]):.3f} (input {geoms[0].distance(geoms[1]):.3f}) shapes {sim}", flush=True)
        res[C["case"], room] = out
        res[C["case"], "input"] = geoms
        pickle.dump(res, open("room.pkl", "wb"))

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
names = (("syn3", "close squares"), ("syn2", "combs, gap 0.1"), ("comb0.02", "combs, gap 0.02"))
cols = (("input", "input"), (None, "morph, uniform inside each region"), (0.6, "uneven, room 0.6"), (1.2, "uneven, room 1.2"))
fig, axs = plt.subplots(3, 4, figsize=(18, 13))
for row, (case, label) in zip(axs, names, strict=True):
    for ax, (key, title) in zip(row, cols, strict=True):
        for g, color in zip(res[case, key], ["#3182bd", "#fdae6b", "#bdbdbd", "#bdbdbd"], strict=True):
            M.draw(ax, [g], [color], lw=0.5)
        ax.autoscale_view(); ax.set_title(f"{label}: {title}", fontsize=10)
plt.tight_layout(); plt.savefig("room.png", dpi=80)
