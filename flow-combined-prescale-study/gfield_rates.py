"""One loop: blended group scaling fields plus the morph's velocity field, normalized per group. No contact check."""
import math, time
import numpy as np, shapely
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates
from carto_flow.flow_cartogram import MorphOptions
from carto_flow.flow_cartogram.density import compute_density_field_from_geometries
from carto_flow.flow_cartogram.velocity import VelocityComputerFFTW
from carto_flow.flow_cartogram.displacement import displace_coords_numba, max_velocity_magnitude
from prescale_flow import _boundary_points


WIDTH = 1.0
OF_LAND = True  # divide by the land within reach; False: by the whole neighborhood
REFRESH = 0  # recompute the field every so many iterations (0: once, on the input)
SIGMA = 1.0  # standard deviation of the field's Gaussian, in map units
FWIDTH = None  # width of the dissimilarity field, if not that of the blending
TAU = 1.0  # difference in log size change at which the morph takes over
CAP = None  # bound c on the log size change that enters the field: c * tanh(change / c)
GRID = 256  # cells along the long side of the grid
REGION_RATES = True  # each region scales by its own factor, about its group's center
GRIDFIELD = False  # evaluate the blended scaling (and push) on the grid, to be added to the morph's field
FIXED = None  # one share everywhere, instead of the field
SCALE = 1.0  # 0: morph field only
SUM = False  # add the localized scaling fields instead of averaging them


def combined_morph(geometries, values, groups, *, ell=0.01, cut=30, p=4.0, push=False, internal=True,
                   n_iter=500, ramp=50, mean_tol=0.05, max_tol=0.10, spacing=0.0025, every=10, step=None, tau=None):
    t0 = time.perf_counter()
    values = np.asarray(values, float)
    geoms = np.array(geometries, dtype=object)
    L = math.sqrt(shapely.area(geoms).sum())
    geoms = shapely.orient_polygons(shapely.segmentize(geoms, spacing * L))
    geoms = np.array([g if g.geom_type == "MultiPolygon" else shapely.multipolygons([g]) for g in geoms], dtype=object)
    gtype, coords, offsets = shapely.to_ragged_array(list(geoms))
    n_land = len(coords)
    counts = shapely.get_num_coordinates(geoms)
    G, n = len(groups), len(geoms)
    group_of = np.empty(n, int)
    for k, idx in enumerate(groups):
        group_of[list(idx)] = k
    owner = np.repeat(group_of, counts)
    bpts = [_boundary_points([geoms[i] for i in idx], spacing * L) for idx in groups]
    X = np.concatenate([coords, *bpts])
    own = np.concatenate([owner, *[np.full(len(b), k) for k, b in enumerate(bpts)]])
    bsl, o = [], n_land
    for b in bpts:
        bsl.append(slice(o, o + len(b)))
        o += len(b)
    # one entry per distinct point of a group, so that shared borders stay shared
    _, first, back = np.unique(np.column_stack([X.round(6), own]), axis=0, return_index=True, return_inverse=True)

    V = np.bincount(group_of, weights=values, minlength=G)
    td = values.sum() / shapely.area(geoms).sum()
    target = values / td
    At = V / td
    opts = MorphOptions(grid=GRID)
    grid = opts.get_grid(opts._calculate_bounds_from_geometries(list(geoms)))
    vc = VelocityComputerFFTW(grid, Dx=opts.Dx, Dy=opts.Dy)
    ell_, Dc = ell * L, cut * ell * L
    wc = (ell_**2 / (Dc**2 + ell_**2)) ** (p / 2)
    l2m, l2x = math.log2(1 + mean_tol), math.log2(1 + max_tol)

    A0 = np.bincount(group_of, weights=shapely.area(geoms), minlength=G)
    D = np.log(np.maximum(At, 1e-12 * L**2) / A0)
    Xu, ou = X[first], own[first]
    Dfield = D if CAP is None else CAP * np.tanh(D / CAP)
    def field_of(Xu, shapes_now):
        t1 = time.perf_counter()
        raster = lambda per_region: compute_density_field_from_geometries(shapes_now, per_region * shapely.area(shapes_now), grid, 0.0)
        m, mr, mr2 = raster(np.ones(n)), raster(Dfield[group_of]), raster(Dfield[group_of] ** 2)  # coverage, coverage x rho, coverage x rho^2
        sigma = (SIGMA / grid.dy, SIGMA / grid.dx)
        N, A_, B_ = (gaussian_filter(q, sigma, mode="constant") for q in (m, mr, mr2))
        at = np.array([(Xu[:, 1] - grid.y_coords[0]) / grid.dy, (Xu[:, 0] - grid.x_coords[0]) / grid.dx])
        n_, a_, b_ = (map_coordinates(q, at, order=1) for q in (N, A_, B_))
        mine = Dfield[ou]
        V2 = np.where(n_ > 1e-9, b_ / np.maximum(n_, 1e-9) - 2 * mine * a_ / np.maximum(n_, 1e-9) + mine**2, 0.0)
        if not OF_LAND:  # per unit of neighborhood (water included), so that a distant neighbor fades out
            V2 = b_ - 2 * mine * a_ + mine**2 * n_
        share = np.full(len(Xu), float(FIXED)) if FIXED is not None else np.clip(np.sqrt(np.maximum(V2, 0)) / TAU, 0, 1)
        return share, time.perf_counter() - t1

    share, field_seconds = field_of(Xu, list(geoms))
    grid_seconds = 0.0
    nv = np.bincount(back[:n_land], minlength=len(Xu))  # to average the share over each region's vertices
    region = np.repeat(np.arange(n), counts)
    share_r = np.bincount(region, weights=share[back[:n_land]], minlength=n) / counts
    best = None
    hist = []
    vmax0 = None
    n_group = 0
    alpha = np.ones(G)  # how much of its own scaling a group gets (1: all, 0: none, plain morph)
    for it in range(n_iter):
        cur = shapely.from_ragged_array(gtype, X[:n_land], offsets)
        areas = shapely.area(cur)
        err = np.abs(np.log2(np.maximum(areas, 1e-12) / np.maximum(target, 1e-12)))[values > 0]
        score = max(err.mean() / l2m, err.max() / l2x)
        worst = np.flatnonzero(values > 0)[err.argmax()]
        hist.append((float(2 ** err.max() - 1) * 100, float(2 ** err.mean() - 1) * 100, int(worst), float(areas[worst] / target[worst])))
        if best is None or score < best[0]:
            best = (score, it, X[:n_land].copy(), float(2 ** err.max() - 1) * 100, float(2 ** err.mean() - 1) * 100)
        if score < 1:
            break
        A = np.bincount(group_of, weights=areas, minlength=G)
        if REFRESH and it and it % REFRESH == 0:
            share, dt_ = field_of(X[first], list(cur))
            field_seconds += dt_
            share_r = np.bincount(region, weights=share[back[:n_land]], minlength=n) / counts

        # --- morph field: area moves between the regions of a group; the group mean is the reference density
        # both fields in one unit: divergence = log(target area / current area); both take the same fraction f of it
        f = 1.0 / (ramp - it) if it < ramp - 10 else 0.1
        inner = np.zeros_like(X)
        if internal:
            if it % every == 0:
                src = np.where(values > 0, np.log(np.maximum(target, 1e-12 * L**2) / np.maximum(areas, 1e-12)), 0.0)
                src = src - np.where(values > 0, (1 - share_r) * np.log(np.maximum(At, 1e-12 * L**2) / np.maximum(A, 1e-12))[group_of], 0.0)
                rho = compute_density_field_from_geometries(list(cur), src * areas, grid, 0.0)
                vx, vy = vc.compute(rho)
            inner = displace_coords_numba(X, grid.x_coords, grid.y_coords, vx, vy, f, grid.dx, grid.dy) - X

        # --- group field: blend of the groups' scalings
        lf = 0.5 * np.log(np.maximum(At, 1e-12 * L**2) / np.maximum(A, 1e-12))
        lf = lf / (ramp - it) if it < ramp - 10 else 0.1 * lf
        move = np.zeros_like(X)
        if True:
            n_group += 1
            e = np.exp(lf)
            cen = shapely.get_coordinates(shapely.centroid(cur))
            c = np.column_stack([np.bincount(group_of, weights=areas * cen[:, j], minlength=G) for j in (0, 1)]) / A[:, None]
            drift = np.zeros((G, 2))
            if push:
                S = [X[bsl[k]][::4] for k in range(G)]
                P = np.concatenate(S)
                po = np.concatenate([np.full(len(q), k) for k, q in enumerate(S)])
                rows = {}
                for b in range(G):
                    other = np.flatnonzero(po != b)
                    d, j = cKDTree(S[b]).query(P[other], distance_upper_bound=0.04 * L)
                    hit = np.isfinite(d)
                    for a in np.unique(po[other][hit]):
                        sel = hit & (po[other] == a)
                        q, g = P[other[sel]], np.maximum(d[sel], 1e-12)
                        r = S[b][j[sel]]
                        nrm = (r - q) / g[:, None]
                        closing = lf[a] * ((q - c[a]) * nrm).sum(1) - lf[b] * ((r - c[b]) * nrm).sum(1)
                        rows[a, b] = (nrm, closing - (3.0 / ramp) * np.maximum(g - ell_, 0))
                for _ in range(10):
                    for (a, b), (nrm, ex) in rows.items():
                        v = ex + nrm @ (drift[a] - drift[b])
                        i = int(np.argmax(v))
                        if v[i] > 0:
                            wa = A[b] / (A[a] + A[b])
                            drift[a] -= v[i] * wa * nrm[i]
                            drift[b] += v[i] * (1 - wa) * nrm[i]
            Xu, ou = X[first], own[first]
            # growth rate of each region; a point shared by regions takes their mean, an outline point that of the
            # nearest vertex of its group
            lr = 0.5 * np.log(np.maximum(target, 1e-12 * L**2) / np.maximum(areas, 1e-12))
            lr = lr / (ramp - it) if it < ramp - 10 else 0.1 * lr
            at_land = back[:n_land]
            rate_u = np.bincount(at_land, weights=lr[region], minlength=len(Xu)) / np.maximum(np.bincount(at_land, minlength=len(Xu)), 1)
            coast_rate = []
            for k in range(G):
                mine_v = np.flatnonzero(group_of[region] == k)
                coast_rate.append(rate_u[at_land[mine_v]][cKDTree(X[mine_v]).query(X[bsl[k]])[1]])
                rate_u[back[bsl[k]]] = coast_rate[k]
            num = np.zeros_like(Xu)
            den = np.zeros(len(Xu))
            free = np.zeros_like(Xu)  # blend of the fields as if no group were turned down
            own_field = np.zeros_like(Xu)
            for k in range(G):
                coast = X[bsl[k]]
                mine = ou == k
                other = np.flatnonzero(~mine)
                lo, hi = coast.min(0) - Dc, coast.max(0) + Dc
                other = other[((Xu[other] >= lo) & (Xu[other] <= hi)).all(1)]
                w = mine.astype(float)
                rate = np.where(mine, rate_u, 0.0) if REGION_RATES else np.full(len(Xu), math.log(e[k]))
                if len(other):
                    d, j = cKDTree(coast).query(Xu[other], distance_upper_bound=Dc)
                    w[other] = np.exp(-(d / (0.773 * ell_ * WIDTH)) ** 2)
                    if REGION_RATES:
                        rate[other] = coast_rate[k][np.minimum(j, len(coast) - 1)]
                i = np.flatnonzero(w)
                vk = (np.exp(rate[i]) - 1)[:, None] * (Xu[i] - c[k]) + drift[k]
                free[i] += w[i, None] * vk
                num[i] += w[i, None] * alpha[k] * vk
                own_field[mine] = (np.exp(rate[mine]) - 1)[:, None] * (Xu[mine] - c[k]) + drift[k]
                den[i] += w[i]
            move = ((1 - share)[:, None] * num / den[:, None])[back]
            if GRIDFIELD:  # the same weighted average as a function of position, then interpolated at the points
                t1 = time.perf_counter()
                nodes = np.column_stack([grid.X.ravel(), grid.Y.ravel()])
                total, weight = np.zeros_like(nodes), np.zeros(len(nodes))
                for k, idx in enumerate(groups):
                    coast = X[bsl[k]]
                    lo, hi = coast.min(0) - Dc, coast.max(0) + Dc
                    i = np.flatnonzero(((nodes >= lo) & (nodes <= hi)).all(1))
                    d = cKDTree(coast).query(nodes[i], distance_upper_bound=Dc)[0]
                    w = np.exp(-(d / (0.773 * ell_ * WIDTH)) ** 2)
                    land = compute_density_field_from_geometries([cur[j] for j in idx], areas[list(idx)], grid, 0.0).ravel()
                    w[land[i] > 0.5] = 1
                    total[i] += w[:, None] * ((e[k] - 1) * (nodes[i] - c[k]) + drift[k])
                    weight[i] += w
                field = total / np.maximum(weight, 0.5)[:, None]
                at = [(X[:, 1] - grid.y_coords[0]) / grid.dy, (X[:, 0] - grid.x_coords[0]) / grid.dx]
                move = np.column_stack([map_coordinates(field[:, j].reshape(grid.X.shape), at, order=1, mode="nearest") for j in (0, 1)])
                grid_seconds += time.perf_counter() - t1
            if tau is not None:
                diff = ((free / den[:, None] - own_field) ** 2).sum(1)
                mag = (own_field**2).sum(1)
                r = np.sqrt(np.bincount(ou, weights=diff, minlength=G) / np.maximum(np.bincount(ou, weights=mag, minlength=G), 1e-30))
                alpha = 0.8 * alpha + 0.2 * np.clip(1 - r / tau, 0, 1)
        X = X + inner + move

    out = list(shapely.from_ragged_array(gtype, best[2], offsets))
    return out, dict(iterations=it + 1, best_iteration=best[1], converged=best[0] < 1, alpha=alpha.round(2), group_steps=n_group, hist=hist, share=share_r, field_seconds=field_seconds, grid_seconds=grid_seconds, max_err=best[3], mean_err=best[4],
                     seconds=time.perf_counter() - t0)
