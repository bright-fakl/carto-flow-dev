"""One velocity field per iteration from a stiffness-weighted least-squares fit of the strain:

    minimize  sum k(x) |strain(v) - wanted(x)|^2

Land wants uniform growth (the region's size change for this step) and is stiff, water wants nothing and is soft, and
water between two groups that are close to each other can be made stiff again, so that channels keep their width.
"""

import math
import time

import numpy as np
import scipy.sparse as sp
import shapely
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from scipy.sparse.linalg import splu

from carto_flow.flow_cartogram import MorphOptions
from carto_flow.flow_cartogram.density import compute_density_field_from_geometries
from prescale_flow import _boundary_points

try:
    import pyamg
except ImportError:
    pyamg = None


def operators(nx, ny, dx, dy):
    """Strains on a staggered grid: vx on the vertical cell edges, vy on the horizontal ones; normal strains at the cell
    centers, shear at the inner cell corners."""
    d = lambda n, h: sp.diags([-np.ones(n), np.ones(n)], [0, 1], shape=(n, n + 1)) / h
    exx = sp.kron(sp.eye(ny), d(nx, dx))  # vx: ny x (nx + 1)
    eyy = sp.kron(d(ny, dy), sp.eye(nx))  # vy: (ny + 1) x nx
    dvx_dy = sp.kron(d(ny - 1, dy), sp.eye(nx + 1, format="csr")[1:-1])
    dvy_dx = sp.kron(sp.eye(ny + 1, format="csr")[1:-1], d(nx - 1, dx))
    nu, nv = ny * (nx + 1), (ny + 1) * nx
    E = sp.vstack(
        [
            sp.hstack([exx, sp.csr_matrix((ny * nx, nv))]),
            sp.hstack([sp.csr_matrix((ny * nx, nu)), eyy]),
            sp.hstack([dvx_dy, dvy_dx]),
        ]
    ).tocsr()
    return E, nu


def blended(cur, groups, areas, target, at_u, at_v, L, width):
    """The groups' scaling fields, averaged with Gaussian weights of the distance to each group, at the velocity nodes."""
    sigma = 0.773 * 0.02 * width * L
    outlines = [shapely.union_all(shapely.make_valid(cur[list(idx)])) for idx in groups]
    centers = shapely.get_coordinates(shapely.centroid(outlines))
    rates = [0.5 * math.log(target[list(idx)].sum() / areas[list(idx)].sum()) for idx in groups]
    trees = [cKDTree(_boundary_points([g], 0.0025 * L)) for g in outlines]
    out = []
    for axis, points in enumerate((at_u, at_v)):
        d2 = np.empty((len(groups), len(points)))
        for i, (g, tree) in enumerate(zip(outlines, trees, strict=True)):
            shapely.prepare(g)
            d2[i] = tree.query(points)[0] ** 2
            d2[i, shapely.contains_xy(g, points[:, 0], points[:, 1])] = 0
        w = np.exp(-(d2 - d2.min(0)) / sigma**2)
        v = np.array([r * (points[:, axis] - c[axis]) for r, c in zip(rates, centers, strict=True)])
        out.append((w * v).sum(0) / w.sum(0))
    return np.concatenate(out)


def morph(geometries, values, groups, *, cells=256, k_water=1e-3, k_channel=0.0, channel=0.3, solver="direct", land_stiff=1.0, stiff_reach=1.2, room=None, rot=0.0, blend=None,
          n_iter=600, ramp=50, every=3, margin=0.25):
    """``k_water``: stiffness of open water relative to land (1: the same everywhere). ``k_channel``: stiffness of water
    between two groups closer than ``channel`` map units (0: as open water). ``room``: land closer than this to another
    group wants little or no change, and the rest of the region takes its share (None: uniform over the region).
    ``blend``: width factor of the blended scaling fields; land then wants the strain of that blend instead of its
    region's uniform growth. ``land_stiff``: stiffness of land next to another group, falling to 1 at ``stiff_reach``."""
    t0 = time.perf_counter()
    geoms = np.array(geometries, dtype=object)
    L = math.sqrt(shapely.area(geoms).sum())
    geoms = shapely.orient_polygons(shapely.segmentize(geoms, 0.0025 * L))
    geoms = np.array([g if g.geom_type == "MultiPolygon" else shapely.multipolygons([g]) for g in geoms], dtype=object)
    gtype, X, offsets = shapely.to_ragged_array(list(geoms))
    target = values / (values.sum() / shapely.area(geoms).sum())
    opts = MorphOptions()
    b = opts._calculate_bounds_from_geometries(list(geoms))
    from carto_flow.flow_cartogram.grid import Grid

    grid = Grid.from_bounds(b, cells, margin, False)
    ny, nx = grid.X.shape
    dx, dy = grid.dx, grid.dy
    E, nu = operators(nx, ny, dx, dy)
    if rot:  # rotation at the inner corners, from the two parts of the shear
        shear = E[2 * ny * nx :].tocsc()
        sign = np.r_[-np.ones(nu), np.ones(E.shape[1] - nu)]
        E = sp.vstack([E, shear @ sp.diags(sign)]).tocsr()
    corners = np.column_stack([grid.X.ravel(), grid.Y.ravel()])
    x0, y0 = grid.x_coords[0], grid.y_coords[0]  # center of the first cell
    at_u = np.column_stack([np.tile(x0 - dx / 2 + dx * np.arange(nx + 1), ny), np.repeat(grid.y_coords, nx + 1)])
    at_v = np.column_stack([np.tile(grid.x_coords, ny + 1), np.repeat(y0 - dy / 2 + dy * np.arange(ny + 1), nx)])

    best = None
    n_solves, solve_seconds, v = 0, 0.0, None
    for it in range(n_iter):
        cur = shapely.from_ragged_array(gtype, X, offsets)
        areas = shapely.area(cur)
        err = np.abs(np.log2(areas / target))
        score = max(err.mean() / math.log2(1.05), err.max() / math.log2(1.1))
        if best is None or score < best[0]:
            best = (score, it, X.copy(), float(2 ** err.max() - 1) * 100)
        if score < 1:
            break
        if it % every == 0:
            t1 = time.perf_counter()
            src = np.log(target / areas)  # area change each region still needs
            raster = lambda g, per_area: compute_density_field_from_geometries(g, per_area, grid, 0.0)
            cover = np.clip(raster(list(cur), shapely.area(cur)), 0, 1)
            div = raster(list(cur), src * areas)
            if room is not None:
                coasts = [_boundary_points([cur[i] for i in idx], 0.0025 * L) for idx in groups]
                div = np.zeros(grid.X.size)
                for g_i, idx in enumerate(groups):
                    others = cKDTree(np.concatenate([c for j, c in enumerate(coasts) if j != g_i]))
                    for i in idx:
                        m = raster([cur[i]], shapely.area(cur[i : i + 1])).ravel()
                        at = np.flatnonzero(m > 0)
                        w = 0.02 + np.clip(others.query(corners[at])[0] / room, 0, 1) ** 2
                        div[at] += src[i] * m[at] * w * m[at].sum() / (m[at] * w).sum()
                div = div.reshape(grid.X.shape)
            want = np.where(cover > 1e-9, div / np.maximum(cover, 1e-9), 0.0) / 2  # normal strain in each direction
            k_w = np.full(grid.X.shape, float(k_water))
            if k_channel > 0 and len(groups) > 1:
                d = np.stack([cKDTree(_boundary_points([cur[i] for i in idx], 0.0025 * L)).query(corners)[0] for idx in groups])
                two = np.partition(d, 1, axis=0)[:2].sum(0).reshape(grid.X.shape)  # width of the water at this cell
                k_w = k_water + (k_channel - k_water) * np.exp(-((two / channel) ** 2))
            kl = np.ones(grid.X.shape)  # stiffness of the land
            if land_stiff != 1 and len(groups) > 1:
                coasts = [_boundary_points([cur[i] for i in idx], 0.0025 * L) for idx in groups]
                trees = [cKDTree(c) for c in coasts]
                dist = np.stack([t.query(corners)[0] for t in trees])  # to each group's outline
                inside = np.stack([compute_density_field_from_geometries([cur[i] for i in idx], shapely.area(cur[list(idx)]), grid, 0.0).ravel() for idx in groups])
                dist[inside.argmax(0), np.arange(len(corners))] = np.where(inside.max(0) > 0, np.inf, dist[inside.argmax(0), np.arange(len(corners))])
                near = np.clip(dist.min(0) / stiff_reach, 0, 1).reshape(grid.X.shape)  # to the nearest other group
                kl = 1 + (land_stiff - 1) * (1 - near**2)
            k = cover * kl + (1 - cover) * k_w
            k_corner = 0.25 * (k[1:, 1:] + k[:-1, 1:] + k[1:, :-1] + k[:-1, :-1])
            W = np.concatenate([k.ravel(), k.ravel(), 0.5 * k_corner.ravel()])
            wanted = np.concatenate([(want * cover * kl).ravel() / np.maximum(k.ravel(), 1e-12)] * 2 + [np.zeros(k_corner.size)])
            # only land wants to grow: k * wanted = cover * want
            if blend is not None:
                v_b = blended(cur, groups, shapely.area(cur), target, at_u, at_v, L, blend)
                cover_corner = 0.25 * (cover[1:, 1:] + cover[:-1, 1:] + cover[1:, :-1] + cover[:-1, :-1])
                on_land = np.concatenate([(cover / k).ravel(), (cover / k).ravel(), (cover_corner / k_corner).ravel()])
                wanted = on_land * (E[: on_land.size] @ v_b)
            if rot:
                W = np.concatenate([W, 0.5 * rot * k_corner.ravel()])
                turn = np.zeros(k_corner.size) if blend is None else (cover_corner / k_corner).ravel() * (E[on_land.size :] @ v_b)
                wanted = np.concatenate([wanted, turn])
            K = (E.T @ sp.diags(W) @ E + 1e-8 / (dx * dy) * sp.eye(E.shape[1])).tocsc()
            rhs = E.T @ (W * wanted)
            if solver == "direct":
                v = splu(K, permc_spec="MMD_AT_PLUS_A", options=dict(SymmetricMode=True)).solve(rhs)
            else:
                ml = pyamg.smoothed_aggregation_solver(K.tocsr(), B=_rigid_modes(nx, ny, grid))
                v = ml.solve(rhs, x0=v, tol=1e-6, accel="cg", maxiter=200)
            vx = v[:nu].reshape(ny, nx + 1)
            vy = v[nu:].reshape(ny + 1, nx)
            n_solves += 1
            solve_seconds += time.perf_counter() - t1
        f = 1.0 / (ramp - it) if it < ramp - 10 else 0.1
        col, row = (X[:, 0] - x0) / dx, (X[:, 1] - y0) / dy
        step = np.column_stack(
            [
                map_coordinates(vx, [row, col + 0.5], order=1, mode="nearest"),
                map_coordinates(vy, [row + 0.5, col], order=1, mode="nearest"),
            ]
        )
        X = X + f * step

    out = list(shapely.from_ragged_array(gtype, best[2], offsets))
    return out, dict(iterations=it + 1, converged=best[0] < 1, max_err=best[3], solves=n_solves, grid=(ny, nx), cell=dx,
                     per_solve=solve_seconds / max(n_solves, 1), seconds=time.perf_counter() - t0)


def _rigid_modes(nx, ny, grid):
    """Translations and the rotation, which have no strain (near null space for the multigrid)."""
    nu, nv = ny * (nx + 1), (ny + 1) * nx
    B = np.zeros((nu + nv, 3))
    B[:nu, 0] = 1
    B[nu:, 1] = 1
    xu = np.arange(nx + 1) * grid.dx
    yu = (np.arange(ny) + 0.5) * grid.dy
    xv = (np.arange(nx) + 0.5) * grid.dx
    yv = np.arange(ny + 1) * grid.dy
    B[:nu, 2] = -np.repeat(yu - yu.mean(), nx + 1)
    B[nu:, 2] = np.tile(xv - xu.mean(), ny + 1)
    return B
