"""Prototype: flow-based pre-scaling on the sphere (domain="sphere"); not part of the library.

The same construction as prescale_flow.py on the unit sphere. Every group of touching regions moves by a scaling
about its center (the azimuthal equal-area scaling of sphere_prescale.py: sin(t'/2) = f sin(t/2)) followed by a
rotation of the sphere, which covers translation and spin. The velocity of a point p of group g is

    v(p) = s_g (p cos t - c_g) / cos^2(t/2) + omega_g x p,     t = angle between p and the center c_g,

with the scale rate s_g (d ln f / dt) and the angular velocity omega_g. The target motion is pure scaling to the
target area over T = 1; near other groups a least-distance quadratic program changes (s, omega) as little as
possible (weighted kinetic energy) so that no witness pair closes faster than kappa (gap - delta_min). Distances
are chords of the unit sphere. Points in water are not handled here (the sphere morph has no probes).
"""

from __future__ import annotations

import math
import time

import numpy as np
from scipy.spatial import cKDTree

from carto_flow.flow_cartogram.sphere import RADIUS
from carto_flow.flow_cartogram.sphere_prescale import _ring_vectors
from carto_flow.flow_cartogram.sphere_rings import SphereRings, _unit
from prescale_flow import _least_distance


def _rodrigues(w):
    a = np.linalg.norm(w)
    if a < 1e-300:
        return np.eye(3)
    k = w / a
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def _scale_about(p, c, f):
    """Unit vectors p scaled about c by f in length (azimuthal equal-area)."""
    along = np.clip(p @ c, -1, 1)
    across = p - along[:, None] * c
    sine = np.linalg.norm(across, axis=1)
    t = np.arctan2(sine, along)
    t2 = 2 * np.arcsin(np.clip(f * np.sin(t / 2), 0, 1))
    d = np.divide(across, sine[:, None], out=np.zeros_like(across), where=sine[:, None] > 0)
    return np.cos(t2)[:, None] * c + np.sin(t2)[:, None] * d


def _densify3(rings_xyz, h):
    """Points along the rings (closed) with chord spacing at most h."""
    out = []
    for r in rings_xyz:
        a, b = r, np.roll(r, -1, axis=0)
        n = np.maximum(np.ceil(np.linalg.norm(b - a, axis=1) / h).astype(int), 1)
        k = np.repeat(np.arange(len(a)), n)
        frac = np.concatenate([np.arange(m) / m for m in n])
        q = a[k] + frac[:, None] * (b[k] - a[k])
        out.append(q / np.linalg.norm(q, axis=1)[:, None])
    return np.vstack(out)


def sphere_flow_prescale(plane_geoms, values, groups, *, grow=True, n_steps=30, kappa=3.0, witness_radius=None,
                         max_witnesses_per_pair=40, scale_weight=100.0, rotation_weight=1e4):
    t_start = time.perf_counter()
    rings = SphereRings(plane_geoms)
    areas = rings.compute_areas() / RADIUS**2  # steradians
    values = np.asarray(values, float)
    density = values.sum() / areas.sum()
    p_all = _unit(rings.coords)
    centers_v = _ring_vectors(rings)
    G = len(groups)
    region_group = np.empty(len(plane_geoms), int)
    for k, g in enumerate(groups):
        region_group[g] = k
    ring_group = region_group[rings.ring_geom]
    A0 = np.array([areas[g].sum() for g in groups])
    target = np.maximum(np.sqrt(np.array([values[g].sum() for g in groups]) / density / A0), 1e-6)
    if not grow:
        target = np.minimum(target, 1.0)
    c0 = np.array([centers_v[g].sum(0) for g in groups])
    c0 /= np.linalg.norm(c0, axis=1)[:, None]
    I0 = A0**2 / (2 * math.pi)  # polar moment of a disk of the same area (weights only)
    if witness_radius is None:
        witness_radius = 0.02 * math.sqrt(areas.sum())
    spacing = witness_radius / 8
    h_own = spacing / np.maximum(target, 1.0)
    bpts, b_owner = [], []
    for k in range(G):
        rr = [p_all[rings.ring_off[r]:rings.ring_off[r + 1]] for r in range(len(rings.ring_off) - 1) if ring_group[r] == k]
        q = _densify3(rr, h_own[k])
        bpts.append(q)
        b_owner.append(np.full(len(q), k))
    b_owner = np.concatenate(b_owner)
    f = np.ones(G)
    Q = np.repeat(np.eye(3)[None], G, axis=0)
    max_violation = 0.0
    min_gap_ratio = 1.0
    first_gap = {}
    m_max = 0
    t, T, n_sub = 0.0, 1.0, 0
    dt_step = T / n_steps
    while t < T - 1e-12:
        s_star = np.log(target / f) / max(T - t, 1e-9)
        cen = np.einsum("gij,gj->gi", Q, c0)
        cur = np.vstack([_scale_about(bpts[k], c0[k], f[k]) @ Q[k].T for k in range(G)])
        cg = cen[b_owner]
        cos_t = np.clip(np.einsum("ij,ij->i", cur, cg), -1, 1)
        sdir = (cur * cos_t[:, None] - cg) / ((1 + cos_t) / 2)[:, None]  # scale velocity per unit rate
        near_d = np.full(len(cur), np.inf)
        near_j = np.full(len(cur), -1)
        for k in range(G):
            sel = b_owner == k
            other = np.flatnonzero(~sel)
            dk, jk = cKDTree(cur[sel]).query(cur[other])
            better = dk < near_d[other]
            near_d[other[better]] = dk[better]
            near_j[other[better]] = np.flatnonzero(sel)[jk[better]]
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
        du = np.zeros(4 * G)
        if m:
            involved = sorted({b_owner[a] for a, _, _ in rows} | {b_owner[b] for _, b, _ in rows})
            B = np.zeros((m + 2 * len(involved), 4 * G))
            h = np.zeros(len(B))
            for r, (a, b, gap) in enumerate(rows):
                n = (cur[b] - cur[a]) / max(gap, 1e-15)
                closing = 0.0
                for sign, q in ((1.0, a), (-1.0, b)):
                    g = b_owner[q]
                    closing += sign * s_star[g] * (sdir[q] @ n)
                    B[r, 4 * g] += sign * (sdir[q] @ n)
                    B[r, 4 * g + 1:4 * g + 4] += sign * np.cross(cur[q], n)
                gmin = max(h_own[b_owner[a]] * f[b_owner[a]], h_own[b_owner[b]] * f[b_owner[b]])
                h[r] = kappa * (gap - gmin) - closing
                k2 = (min(b_owner[a], b_owner[b]), max(b_owner[a], b_owner[b]))
                first_gap.setdefault(k2, gap)
                min_gap_ratio = min(min_gap_ratio, gap / first_gap[k2]) if first_gap[k2] > 0 else min_gap_ratio
            for q_, g in enumerate(involved):
                B[m + 2 * q_, 4 * g] = 1.0
                h[m + 2 * q_] = max(s_star[g], 0.0) - s_star[g]
                B[m + 2 * q_ + 1, 4 * g] = -1.0
                h[m + 2 * q_ + 1] = s_star[g] - min(s_star[g], 0.0)
            if (h[:m] < 0).any():
                # variable scaling: u = S z with S = W^(-1/2), W = blocks (scale_weight I, W_omega)
                S = np.zeros((4 * G, 4 * G))
                for g in range(G):
                    I_cur = I0[g] * f[g] ** 4
                    A_cur = A0[g] * f[g] ** 2
                    S[4 * g, 4 * g] = 1 / math.sqrt(scale_weight * I_cur)
                    c = cen[g][:, None]
                    S[4 * g + 1:4 * g + 4, 4 * g + 1:4 * g + 4] = (np.eye(3) - c @ c.T) / math.sqrt(A_cur) + c @ c.T / math.sqrt(rotation_weight * I_cur)
                Bs = B @ S
                du = S @ _least_distance(Bs, h)
                max_violation = max(max_violation, float((B @ du - h).max() / max(np.abs(h).max(), 1e-30)))
        du = du.reshape(G, 4)
        s = s_star + du[:, 0]
        om = du[:, 1:]
        vel = s[b_owner][:, None] * sdir + np.cross(om[b_owner], cur)
        dt = min(dt_step, T - t, 0.5 / kappa)
        idx = np.flatnonzero(near_j >= 0)
        if len(idx):
            nrm = (cur[near_j[idx]] - cur[idx]) / np.maximum(near_d[idx], 1e-15)[:, None]
            closing = np.einsum("ij,ij->i", vel[idx] - vel[near_j[idx]], nrm)
            outside = near_d[idx] >= witness_radius
            lim = np.where(outside, np.maximum(near_d[idx] - 0.5 * witness_radius, 0.25 * witness_radius),
                           0.5 * np.maximum(near_d[idx] - spacing, 0.05 * spacing))
            ok = closing > 0
            if ok.any():
                dt = min(dt, float(np.min(lim[ok] / closing[ok])))
        dt = max(dt, 1e-6)
        f *= np.exp(s * dt)
        for g in range(G):
            Q[g] = _rodrigues(om[g] * dt) @ Q[g]
        t += dt
        n_sub += 1
    # apply to the rings
    new_rings = []
    for r in range(len(rings.ring_off) - 1):
        a, b = rings.ring_off[r], rings.ring_off[r + 1]
        g = ring_group[r]
        q = _scale_about(p_all[a:b], c0[g], f[g]) @ Q[g].T
        xy = np.column_stack([RADIUS * np.arctan2(q[:, 1], q[:, 0]), RADIUS * np.clip(q[:, 2], -1, 1)])
        cleaned = SphereRings._clean(xy, bool(rings.exterior[r]))
        if cleaned is None:
            raise ValueError(f"region {int(rings.ring_geom[r])} reduced to a point")
        new_rings.append(cleaned)
    rings.ring_off = np.concatenate([[0], np.cumsum([len(r) for r in new_rings])]).astype(np.int64)
    rings.coords = np.vstack(new_rings)
    return dict(geometries=rings.geometries(), scale=f, target_scale=target, seconds=time.perf_counter() - t_start,
                n_substeps=n_sub, n_constraints_max=m_max, max_violation=max_violation, min_gap_ratio=min_gap_ratio,
                shift_km=[float(np.arccos(np.clip(c0[g] @ (Q[g] @ c0[g]), -1, 1)) * RADIUS / 1e3) for g in range(G)],
                spin_deg=[_spin(Q[g], c0[g]) for g in range(G)])


def _spin(Qg, c):
    """Angle of the rotation left after moving c to Qg c along the great circle (the spin about the center)."""
    c1 = Qg @ c
    axis = np.cross(c, c1)
    n = np.linalg.norm(axis)
    R = _rodrigues(axis / n * math.atan2(n, c @ c1)) if n > 1e-15 else np.eye(3)
    S = Qg @ R.T
    return float(np.degrees(np.arccos(np.clip((np.trace(S) - 1) / 2, -1, 1))))
