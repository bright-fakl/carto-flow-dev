"""Prototype: flow-based pre-scaling for the flat flow cartogram (not part of the library).

Every group of touching regions moves by a similarity (scale, rotation, translation) over a pre-scaling
time T = 1 in a fixed number of steps. Its target motion is pure scaling toward its target area around its
centroid. Where two groups are closer than ``witness_radius``, a small quadratic program changes the
similarities as little as possible (in kinetic energy) so that no pair of nearest boundary points closes faster
than ``kappa`` times its gap. Close groups therefore move apart (translation, rotation) or grow less; a group is
never deformed.

Points outside every group (water) move with an inverse-distance blend of the groups' similarity fields,
v(x) = sum_g w_g v_g(x) / (1 + sum_g w_g), w_g = (R_g / d_g(x))^p, with R_g the current radius of group g
(sqrt(area / pi)) and d_g the distance to its boundary. On a coast the blend equals the coast velocity; far from
every group the velocity goes to zero. Points inside a group move with its similarity.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

import numpy as np
import shapely
import shapely.affinity
from scipy.spatial import cKDTree


@dataclass
class FlowPrescaleResult:
    geometries: list
    points: np.ndarray | None
    groups: list[list[int]]
    scale: np.ndarray  # final scale factor of every group
    rotation_deg: np.ndarray  # final rotation of every group, degrees
    shift: np.ndarray  # final displacement of the center of every group, in input units
    target_scale: np.ndarray  # sqrt(target area / area)
    seconds: float
    n_substeps: int
    n_constraints_max: int
    min_gap_ratio: float  # smallest (gap at end / gap at start) over the witness pairs seen
    max_violation: float = 0.0  # largest violation of a constraint of the quadratic program, relative
    log: list = field(default_factory=list)


def _similarity_apply(xy, c0, sigma, theta, c):
    ct, st = math.cos(theta), math.sin(theta)
    d = xy - c0
    return np.column_stack([c[0] + sigma * (ct * d[:, 0] - st * d[:, 1]), c[1] + sigma * (st * d[:, 0] + ct * d[:, 1])])


def _similarity_inverse(xy, c0, sigma, theta, c):
    ct, st = math.cos(theta), math.sin(theta)
    d = (xy - c) / sigma
    return np.column_stack([c0[0] + ct * d[:, 0] + st * d[:, 1], c0[1] - st * d[:, 0] + ct * d[:, 1]])


def _least_distance(B, h):
    """Smallest z (Euclidean norm) with B z <= h: least distance programming solved by NNLS (Lawson and Hanson)."""
    from scipy.optimize import nnls

    G_, g_ = -B, -h  # G z >= g
    E = np.vstack([G_.T, g_[None, :]])
    f = np.zeros(E.shape[0])
    f[-1] = 1.0
    u, _ = nnls(E, f, maxiter=50 * E.shape[1])
    r = E @ u - f
    if abs(r[-1]) < 1e-14:
        raise RuntimeError("constraints of the pre-scaling are infeasible")
    return -r[:-1] / r[-1]


def _boundary_points(geoms, spacing):
    """Vertices of the boundaries of ``geoms``, densified to ``spacing``."""
    b = shapely.segmentize(shapely.boundary(np.asarray(geoms, dtype=object)), spacing)
    return shapely.get_coordinates(b)


def _second_moment(geoms, c):
    """Polar second moment of area of the union of ``geoms`` about ``c`` (regions do not overlap)."""
    total = 0.0
    for g in geoms:
        for poly in getattr(g, "geoms", [g]):
            poly = shapely.orient_polygons(poly)
            for k, ring in enumerate([poly.exterior, *poly.interiors]):
                xy = np.asarray(ring.coords) - c
                x0, y0, x1, y1 = xy[:-1, 0], xy[:-1, 1], xy[1:, 0], xy[1:, 1]
                cr = x0 * y1 - x1 * y0
                ixx = np.sum(cr * (y0**2 + y0 * y1 + y1**2)) / 12
                iyy = np.sum(cr * (x0**2 + x0 * x1 + x1**2)) / 12
                total += ixx + iyy  # holes are oriented clockwise and subtract
    return abs(total)


def flow_prescale(
    geometries,
    values,
    groups,
    points=None,
    *,
    n_steps: int = 30,
    kappa: float = 3.0,
    witness_radius: float | None = None,
    p: float = 2.0,
    max_witnesses_per_pair: int = 40,
    scale_weight: float = 100.0,
    rotation_weight: float = 1e4,
    verbose: bool = False,
    reach: float = np.inf,
    static: bool = False,
    workers: int = 1,
    spacing_div: float = 8.0,
):
    """Pre-scale ``groups`` of ``geometries`` by a flow of similarities; carry ``points`` with the flow."""
    t_start = time.perf_counter()
    values = np.asarray(values, dtype=float)
    areas = np.array([g.area for g in geometries])
    target_density = values.sum() / areas.sum()
    # work in units of L = sqrt(total area), around the center of the bounds
    L_units = math.sqrt(areas.sum())
    bx = shapely.total_bounds(np.asarray(geometries, dtype=object))
    origin = np.array([(bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2])
    geometries = [
        shapely.affinity.affine_transform(g, [1 / L_units, 0, 0, 1 / L_units, -origin[0] / L_units, -origin[1] / L_units])
        for g in geometries
    ]
    if points is not None:
        points = (np.array(points, dtype=float).reshape(-1, 2) - origin) / L_units
    witness_radius = 0.02 if witness_radius is None else witness_radius / L_units
    target_density = values.sum() / sum(g.area for g in geometries)
    L = 1.0
    spacing = witness_radius / spacing_div

    G = len(groups)
    c0 = np.zeros((G, 2))
    A0 = np.zeros(G)
    I0 = np.zeros(G)
    At = np.zeros(G)
    for k, idx in enumerate(groups):
        gs = [geometries[i] for i in idx]
        a = np.array([g.area for g in gs])
        cen = np.array([[g.centroid.x, g.centroid.y] for g in gs])
        A0[k] = a.sum()
        c0[k] = (cen * a[:, None]).sum(0) / A0[k]
        I0[k] = _second_moment(gs, c0[k])
        At[k] = values[idx].sum() / target_density
    target_scale = np.maximum(np.sqrt(At / A0), 1e-6)  # a group without data shrinks to 1e-6, not to a point

    # boundary samples of every group in its own (initial) frame, for distances and witnesses
    # boundary samples: every vertex plus points every `spacing / max(target scale, 1)` in the group's own frame, so
    # that the spacing never exceeds `spacing` while the group grows
    h_own = spacing / np.maximum(target_scale, 1.0)
    bpts = [_boundary_points([geometries[i] for i in idx], h_own[k]) for k, idx in enumerate(groups)]
    trees = [cKDTree(b) for b in bpts]
    b_owner = np.concatenate([np.full(len(b), k) for k, b in enumerate(bpts)])

    # current similarity of every group: x = c + sigma R(theta) (x0 - c0)
    sigma = np.ones(G)
    theta = np.zeros(G)
    cen = c0.copy()

    # points: which group contains them (inside a region) or -1 (water)
    pts = None if points is None else np.array(points, dtype=float).reshape(-1, 2)
    pts0 = None if pts is None else pts.copy()
    owner = None
    if pts is not None:
        region_group = np.empty(len(geometries), dtype=int)
        for k, idx in enumerate(groups):
            region_group[idx] = k
        owner = np.full(len(pts), -1)
        tree = shapely.STRtree(np.asarray(geometries, dtype=object))
        pi, ri = tree.query(shapely.points(pts), predicate="intersects")
        owner[pi] = region_group[ri]

    def water_step(xy, s, om, d, dt):
        """Move points in water over one step.

        The field is v = f u: u is an inverse-distance blend of the group fields (the nearest coast dominates), f
        fades it to zero away from the groups over a length tied to their size (f -> 1 on every coast). The step
        blends the exact step maps of the groups (similarities) with the same weights, so a point on or near a coast
        moves exactly as the coast does, even for strong contractions within one step.
        """
        disp = np.zeros_like(xy)
        wsum = np.zeros(len(xy))
        fsum = np.zeros(len(xy))
        R = np.sqrt(A0 * sigma**2 / math.pi)
        for k in range(G):
            x0 = _similarity_inverse(xy, c0[k], sigma[k], theta[k], cen[k])
            dist0, _ = trees[k].query(x0)
            dist = np.maximum(dist0 * sigma[k], 1e-12)
            w = dist ** (-p)
            rel = xy - cen[k]
            e, ca, sa = math.exp(s[k] * dt), math.cos(om[k] * dt), math.sin(om[k] * dt)
            moved = cen[k] + d[k] * dt + e * np.column_stack([ca * rel[:, 0] - sa * rel[:, 1], sa * rel[:, 0] + ca * rel[:, 1]])
            disp += w[:, None] * (moved - xy)
            wsum += w
            fsum += (R[k] / dist) ** p
        f = fsum / (1.0 + fsum)
        return xy + (f / wsum)[:, None] * disp

    log = []
    n_sub_total = 0
    m_max = 0
    min_gap_ratio = 1.0
    max_violation = 0.0
    first_gap: dict[tuple, float] = {}
    T = 1.0
    t = 0.0
    dt_step = T / n_steps
    while t < T - 1e-12:
        # target rates: remaining log-scale over remaining time
        remaining = max(T - t, 1e-9)
        s_star = np.log(target_scale / sigma) / remaining
        s_star = np.clip(s_star, -3 * np.abs(np.log(target_scale)) - 1e-12, 3 * np.abs(np.log(target_scale)) + 1e-12)
        # current boundary samples and their target velocities
        cur = np.concatenate([_similarity_apply(bpts[k], c0[k], sigma[k], theta[k], cen[k]) for k in range(G)])
        rel_all = cur - cen[b_owner]
        # nearest sample of another group for every sample
        near_d = np.full(len(cur), np.inf)
        near_j = np.full(len(cur), -1)
        offs = np.r_[0, np.cumsum([len(q) for q in bpts])]
        boxes = [(cur[offs[k]:offs[k+1]].min(0), cur[offs[k]:offs[k+1]].max(0)) for k in range(G)]
        vt = np.array([np.abs(s_star[k]) * np.linalg.norm(rel_all[offs[k]:offs[k + 1]], axis=1).max() for k in range(G)])
        for k in range(G):
            sel = b_owner == k
            other = np.flatnonzero(~sel)
            far = max(reach, witness_radius + 2 * dt_step * (vt[k] + vt.max())) if np.isfinite(reach) else reach
            if np.isfinite(far):  # only samples inside the bounding box of group k, grown by far
                lo, hi = boxes[k]
                q = cur[other]
                other = other[((q >= lo - far) & (q <= hi + far)).all(1)]
            if not len(other):
                continue
            if static:  # group k moves by a similarity: query its unchanged tree in its own frame
                x0 = _similarity_inverse(cur[other], c0[k], sigma[k], theta[k], cen[k])
                dk, jk = trees[k].query(x0, distance_upper_bound=far / sigma[k], workers=workers)
                dk = dk * sigma[k]
            else:
                dk, jk = cKDTree(cur[sel]).query(cur[other], distance_upper_bound=far, workers=workers)
            better = dk < near_d[other]
            near_d[other[better]] = dk[better]
            near_j[other[better]] = offs[k] + jk[better]
        # witnesses: samples closer than witness_radius to another group; per group pair the closest ones
        cand = np.flatnonzero(near_d < witness_radius)
        rows = []
        if len(cand):
            ga, gb = b_owner[cand], b_owner[near_j[cand]]
            key = np.minimum(ga, gb) * G + np.maximum(ga, gb)
            order = np.lexsort((near_d[cand], key))
            cand, key = cand[order], key[order]
            start = np.r_[0, np.flatnonzero(np.diff(key)) + 1]
            for s0, s1 in zip(start, np.r_[start[1:], len(key)], strict=True):
                pick = cand[s0:s1]
                if len(pick) > max_witnesses_per_pair:
                    pick = pick[np.linspace(0, len(pick) - 1, max_witnesses_per_pair).astype(int)]
                rows.extend((int(a), int(near_j[a]), float(near_d[a])) for a in pick)
        m = len(rows)
        m_max = max(m_max, m)
        # unknowns per group: (ds, domega, ddx, ddy); weights: polar moment (scale, rotation), area (translation)
        A_cur = A0 * sigma**2
        I_cur = I0 * sigma**4
        wts = np.column_stack([scale_weight * I_cur, rotation_weight * I_cur, A_cur, A_cur]).ravel()
        du = np.zeros(4 * G)
        if m:
            involved = sorted({b_owner[a] for a, _, _ in rows} | {b_owner[b] for _, b, _ in rows})
            B = np.zeros((m + 2 * len(involved), 4 * G))
            h = np.zeros(m + 2 * len(involved))
            for r, (a, b, gap) in enumerate(rows):
                n = (cur[b] - cur[a]) / max(gap, 1e-12)
                closing = 0.0
                for sign, q, gidx in ((1.0, a, b_owner[a]), (-1.0, b, b_owner[b])):
                    rel = cur[q] - cen[gidx]
                    closing += sign * s_star[gidx] * (rel @ n)
                    B[r, 4 * gidx + 0] += sign * (rel @ n)
                    B[r, 4 * gidx + 1] += sign * (-rel[1] * n[0] + rel[0] * n[1])
                    B[r, 4 * gidx + 2] += sign * n[0]
                    B[r, 4 * gidx + 3] += sign * n[1]
                # two polylines with vertex spacing <= delta_min cannot cross while every vertex pair is >= delta_min apart
                delta_min = max(h_own[b_owner[a]] * sigma[b_owner[a]], h_own[b_owner[b]] * sigma[b_owner[b]])
                h[r] = kappa * max(gap - delta_min, 0.0) - closing
                k2 = (int(min(b_owner[a], b_owner[b])), int(max(b_owner[a], b_owner[b])))
                first_gap.setdefault(k2, gap)
                if first_gap[k2] > 0:
                    min_gap_ratio = min(min_gap_ratio, gap / first_gap[k2])
            # the scale rate stays between 0 and its target: a group grows or shrinks less, never the other way
            for q, gidx in enumerate(involved):
                B[m + 2 * q, 4 * gidx] = 1.0
                h[m + 2 * q] = max(s_star[gidx], 0.0) - s_star[gidx]
                B[m + 2 * q + 1, 4 * gidx] = -1.0
                h[m + 2 * q + 1] = s_star[gidx] - min(s_star[gidx], 0.0)
            if (h[:m] < 0).any():
                Bs = B / np.sqrt(wts)[None, :]
                z = _least_distance(Bs, h)
                du = z / np.sqrt(wts)
                viol = B @ du - h
                max_violation = max(max_violation, float(viol.max() / max(np.abs(h).max(), 1e-30)))
        du_g = du.reshape(G, 4)
        s_tmp = s_star + du_g[:, 0]
        # sample velocities after the correction; step size: a sample outside the witness band may close at most
        # half its distance to the band, a witness pair at most half its gap (kappa dt <= 1/2)
        vel = (s_tmp[b_owner][:, None] * rel_all + du_g[b_owner, 1][:, None] * np.column_stack([-rel_all[:, 1], rel_all[:, 0]])
               + du_g[b_owner, 2:])
        has = near_j >= 0
        dt = min(dt_step, T - t, 0.5 / kappa)
        if has.any():
            idx = np.flatnonzero(has)
            dvec = cur[near_j[idx]] - cur[idx]
            nrm = dvec / np.maximum(near_d[idx], 1e-12)[:, None]
            closing = np.einsum("ij,ij->i", vel[idx] - vel[near_j[idx]], nrm)
            outside = near_d[idx] >= witness_radius
            lim = np.where(outside, np.maximum(near_d[idx] - 0.5 * witness_radius, 0.25 * witness_radius), 0.5 * np.maximum(near_d[idx] - spacing, 0.05 * spacing))
            ok = closing > 0
            if ok.any():
                dt = min(dt, float(np.min(lim[ok] / closing[ok])))
        dt = max(dt, 1e-6)
        s = s_tmp
        om = du_g[:, 1]
        d = du_g[:, 2:]
        # move the points in water (blended exact maps of the groups) before the groups move
        if pts is not None:
            water = owner < 0
            if water.any():
                pts[water] = water_step(pts[water], s, om, d, dt)
        # move the groups exactly: x -> c + d dt + e^{s dt} R(om dt) (x - c)
        sigma *= np.exp(s * dt)
        theta += om * dt
        cen += d * dt
        if pts is not None:
            for k in range(G):
                sel = owner == k
                if sel.any():
                    pts[sel] = _similarity_apply(pts0[sel], c0[k], sigma[k], theta[k], cen[k])
        t += dt
        n_sub_total += 1
        log.append((t, m, float(np.abs(du_g[:, 0]).max()) if m else 0.0))
        if verbose:
            print(f"t={t:.3f} dt={dt:.4f} witnesses={m}")

    out = list(geometries)
    for k, idx in enumerate(groups):
        ct, st = math.cos(theta[k]), math.sin(theta[k])
        a, b = sigma[k] * ct, sigma[k] * st
        # x' = cen + sigma R (x - c0)
        xoff = cen[k][0] - (a * c0[k][0] - b * c0[k][1])
        yoff = cen[k][1] - (b * c0[k][0] + a * c0[k][1])
        for i in idx:
            out[i] = shapely.affinity.affine_transform(geometries[i], [a, -b, b, a, xoff, yoff])
    out = [shapely.affinity.affine_transform(g, [L_units, 0, 0, L_units, origin[0], origin[1]]) for g in out]
    if pts is not None:
        pts = pts * L_units + origin
    return FlowPrescaleResult(
        geometries=out,
        points=pts,
        max_violation=max_violation,
        groups=groups,
        scale=sigma.copy(),
        rotation_deg=np.degrees(theta),
        shift=np.hypot(*(cen - c0).T) * L_units,
        target_scale=target_scale,
        seconds=time.perf_counter() - t_start,
        n_substeps=n_sub_total,
        n_constraints_max=m_max,
        min_gap_ratio=min_gap_ratio,
        log=log,
    )
