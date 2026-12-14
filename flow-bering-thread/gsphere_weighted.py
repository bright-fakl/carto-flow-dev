"""Copy of the sphere prototype (flow-combined-prescale-study/gsphere.py), updated to the current library, with two
additions: source="ratio" (target / area over exp(share), less 1) and comps (components given from outside)."""

import math
import time
from types import SimpleNamespace

import numpy as np
from scipy.ndimage import map_coordinates
import shapely
from scipy.spatial import cKDTree

from carto_flow.flow_cartogram import MorphOptions, algorithm
from carto_flow.flow_cartogram.sphere import RADIUS as R, SphereVelocityComputer
from carto_flow.flow_cartogram.sphere_prescale import _ring_vectors
from carto_flow.geo_utils.components import periodic_components
from carto_flow.flow_cartogram.sphere_rings import SphereRings, _ring_areas, _unit

ELL, SPACING = 0.02, 0.0025


def _components(units, n=None):
    return periodic_components(units, 2 * math.pi * R)


OWN_LAND_ONLY = False
POWER = 0


def divergence(east, north):
    """Divergence of a field at the cell centers of the sphere grid, by fluxes through the cell faces."""
    ny, nx = east.shape
    dlon, dlat = 2 * np.pi / nx, np.pi / ny
    lat = -np.pi / 2 + (np.arange(ny) + 0.5) * dlat
    faces = np.cos(-np.pi / 2 + np.arange(ny + 1) * dlat)
    faces[[0, -1]] = 0.0
    up = np.zeros((ny + 1, nx))
    up[1:-1] = 0.5 * (north[1:] + north[:-1])
    right = 0.5 * (east + np.roll(east, -1, axis=1))
    area = dlon * (np.sin(lat + dlat / 2) - np.sin(lat - dlat / 2))
    flux = (right - np.roll(right, 1, axis=1)) * dlat + (faces[1:, None] * up[1:] - faces[:-1, None] * up[:-1]) * dlon
    return flux / area[:, None] / R


def morph(geometries, values, source="log", by_polygon=False, shape_keeping=False, watch=(), follow=None, strength=1.0, push=True, project=False,
          capture=False, motion="addons", fit_reach=2000e3, width_rule="total", country=0.0, weighting="vertex", spread_rule="area", comps=None, **options):
    values = np.asarray(values, float)
    geoms = np.array(geometries, dtype=object)
    n = len(geoms)
    L = math.sqrt(SphereRings(list(geoms)).compute_areas().sum())
    geoms = shapely.segmentize(geoms, SPACING * L)
    # the units that are grouped and scaled: regions, or their polygons (a polygon per region of SphereRings)
    if by_polygon:
        units, unit_region = shapely.get_parts(geoms, return_index=True)
    else:
        units, unit_region = geoms, np.arange(n)
    groups = _components(list(units), len(units))
    if by_polygon:  # a polygon smaller than the blend width squared stays with the largest polygon of its region
        parent = np.arange(len(units))
        def find(i):
            while parent[i] != i:
                i = parent[i]
            return i
        for idx in groups:
            for i in idx[1:]:
                parent[find(i)] = find(idx[0])
        size = SphereRings(list(units)).compute_areas()
        for r in range(n):
            mine = np.flatnonzero(unit_region == r)
            for i in mine:
                if size[i] < (0.773 * ELL * L) ** 2:
                    parent[find(i)] = find(mine[np.argmax(size[mine])])
        roots = np.array([find(i) for i in range(len(units))])
        groups = [list(np.flatnonzero(roots == k)) for k in np.unique(roots)]
    if comps is not None:  # a component number per unit, from outside
        groups = [list(np.flatnonzero(np.asarray(comps) == k)) for k in range(int(np.max(comps)) + 1)]
    G = len(groups)
    group_of = np.empty(len(units), int)
    for k, idx in enumerate(groups):
        group_of[idx] = k

    def unit_view(rings):  # the rings with their polygon (or region) as the owner
        owner = np.repeat(np.arange(len(rings.poly_off) - 1), np.diff(rings.poly_off)) if by_polygon else rings.ring_geom
        assert owner.max() + 1 == len(units)
        return SimpleNamespace(coords=rings.coords, ring_off=rings.ring_off, exterior=rings.exterior, ring_geom=owner,
                               geom_off=np.arange(len(units) + 1))

    def unit_areas(view):
        return np.bincount(view.ring_geom, _ring_areas(view.coords[:, 0], view.coords[:, 1], view.ring_off, view.exterior)[0], minlength=len(units))
    ell, width = ELL * L, 0.773 * ELL * L
    if width_rule == "region":  # the planned design: from the typical region size, and at least one and a half cells
        cell = 2 * math.pi * R / options.get("grid", 1024)
        width = max(0.44 * math.sqrt(np.median(SphereRings(list(geoms)).compute_areas())), 1.5 * cell)
        ell = width / 0.773
    elif width_rule == "floor":  # the total-area width, but at least one and a half cells
        width = max(width, 1.5 * 2 * math.pi * R / options.get("grid", 1024))
        ell = width / 0.773
    width_km = width / 1000
    chord = lambda arc: 2 * math.sin(min(arc / R, math.pi) / 2)  # on the unit sphere
    state, seconds, info = {}, [0.0], dict(groups=sorted((len(g) for g in groups), reverse=True), group_of=group_of, unit_region=unit_region)
    info["width_km"] = width_km

    solve, density0 = SphereVelocityComputer.compute, SphereRings.density

    def density(self, vals, mean_density, grid):
        areas = self.compute_areas()
        part = np.maximum(unit_areas(unit_view(self)), 0) if by_polygon else areas
        fraction = part / np.maximum(np.bincount(unit_region, weights=part, minlength=n), 1.0)[unit_region]
        A = np.bincount(group_of, weights=part, minlength=G)
        At = np.bincount(group_of, weights=fraction * (values / mean_density)[unit_region], minlength=G)
        ratio = values / mean_density / np.maximum(areas, 1.0)
        group_ratio = np.maximum(At, 1.0) / A
        if source == "full":
            src, rate = ratio - 1, 0.5 * (group_ratio - 1)
        elif source == "ratio":  # target / area over exp(share), less 1
            share = np.bincount(unit_region, weights=fraction * np.log(group_ratio)[group_of], minlength=n)
            src = ratio * np.exp(-strength * share) - 1
            rate = 0.5 * strength * np.log(group_ratio)
        else:
            share = np.bincount(unit_region, weights=fraction * np.log(group_ratio)[group_of], minlength=n)
            src = np.where(values > 0, np.log(np.maximum(ratio, 1e-12)) - strength * share, 0.0)
            rate = 0.5 * strength * np.log(group_ratio)
        rho, mask = density0(self, src * areas, 0.0, grid)
        state.update(rings=self, areas=areas, A=A, rate=rate, mask=mask, grid=grid,
                     wanted=np.where(values > 0, 0.5 * strength * np.log(np.maximum(ratio, 1e-12)), 0.0))
        return rho, mask

    def scaling_field():
        rings, areas, A, rate, mask, grid = (state[k] for k in ("rings", "areas", "A", "rate", "mask", "grid"))
        p = _unit(rings.coords)
        view = unit_view(rings)
        ring_of_vertex = np.repeat(np.arange(len(rings.ring_off) - 1), np.diff(rings.ring_off))
        vertex_group = group_of[view.ring_geom][ring_of_vertex]
        X = [p[vertex_group == k] for k in range(G)]
        vectors = _ring_vectors(view, view.ring_geom, len(units))
        c = np.array([vectors[idx].sum(0) for idx in groups])
        c /= np.linalg.norm(c, axis=1)[:, None]
        if "angle" not in info:
            info["angle"] = [round(float(np.degrees(np.arccos(np.clip(X[k] @ c[k], -1, 1).min())))) for k in range(G) if len(groups[k]) == max(info["groups"])]

        # So the group's area grows at about 2 r: the scaling's area growth at angle t from the center is 2 r cos t, and
        # the mean of cos t over the group's area is the integral of the unit vector over it, along c, per its area.
        if spread_rule == "area":
            steradians = unit_areas(view) / R**2
            spread = [2 / max(vectors[idx].sum(0) @ c[k] / max(steradians[idx].sum(), 1e-12), 0.5) for k, idx in enumerate(groups)]
        else:
            spread = [2 / max(np.mean(X[k] @ c[k]), 0.5) for k in range(G)]
        info.setdefault("spread", np.array(spread))
        info.setdefault("centers", c)

        def scaling(k, q):  # the velocity of group k's own scaling at the unit vectors q
            cos = q @ c[k]
            if shape_keeping:  # R r sin(t): stretches equally in all directions, areas grow less far from the center
                return R * rate[k] * spread[k] * (cos[:, None] * q - c[k])
            return 2 * R * rate[k] * (cos[:, None] * q - c[k]) / np.maximum(1 + cos, 0.02)[:, None]

        if country:
            # Each region also scales about its own center, at its own rate less its landmass's, fading to nothing over
            # `country` toward the borders it shares with other regions. Small polygons go with the region's largest one.
            ua = unit_areas(view)
            vertex_unit = view.ring_geom[ring_of_vertex]
            anchor = np.arange(len(units))
            for r in range(n):
                for k in range(G):
                    mine = np.flatnonzero((unit_region == r) & (group_of == k))
                    if len(mine):
                        anchor[mine[ua[mine] < (0.773 * ELL * L) ** 2]] = mine[np.argmax(ua[mine])]
            centers = vectors / np.maximum(np.linalg.norm(vectors, axis=1), 1e-300)[:, None]
            _, same = np.unique(np.round(rings.coords, 0), axis=0, return_inverse=True)
            vr = unit_region[vertex_unit]
            pairs_ = np.unique(np.column_stack([same.ravel(), vr]), axis=0)
            shared = (np.bincount(pairs_[:, 0]) > 1)[same.ravel()]
            border = [cKDTree(p[shared & (vr == r)]) if (shared & (vr == r)).any() else None for r in range(n)]
            spread_u = np.ones(len(units))
            for u in np.unique(anchor):
                spread_u[u] = 2 / max(vectors[u] @ centers[u] / max(ua[u] / R**2, 1e-12), 0.5)
            own_vertices = [np.flatnonzero(vertex_group == k) for k in range(G)]
            own_tree = [cKDTree(p[v]) for v in own_vertices]
            landmass_scaling = scaling

            def scaling(k, q):
                out = landmass_scaling(k, q)
                u = vertex_unit[own_vertices[k][own_tree[k].query(q, workers=4)[1]]]
                r, a_ = unit_region[u], anchor[u]
                fade = np.ones(len(q))
                for i in np.unique(r):
                    if border[i] is not None:
                        at = r == i
                        d = 2 * R * np.arcsin(np.clip(border[i].query(q[at])[0] / 2, 0, 1))
                        fade[at] = 1 - np.exp(-((d / country) ** 2))
                e = (state["wanted"][r] - rate[k]) * spread_u[a_] * fade
                cos = np.einsum("ij,ij->i", q, centers[a_])
                return out + R * e[:, None] * (cos[:, None] * q - centers[a_])

        # follow: a smaller group is also carried, rigidly, by what a larger group does at its facing coast. The weight
        # is the mean over the group's own coast of exp(-(distance / follow)^2), so one near point does not drag it.
        lead = np.zeros((G, 3))
        if follow and motion == "addons":
            S = [x[::4] for x in X]
            trees = [cKDTree(x) for x in S]
            low, high = np.array([x.min(0) for x in S]), np.array([x.max(0) for x in S])
            order = np.argsort(-A)
            for pos, k in enumerate(order):  # larger groups first, so that a follower of a follower is carried too
                total_w, turn = 0.0, np.zeros(3)
                for j in order[:pos]:
                    if R * np.linalg.norm(np.maximum(0, np.maximum(low[j] - high[k], low[k] - high[j]))) > 3 * follow:
                        continue
                    d, at = trees[j].query(S[k])
                    w = np.exp(-((R * d / follow) ** 2))
                    weight = w.mean()
                    if weight < 1e-3:
                        continue
                    q = S[j][at]
                    v = scaling(j, q) + R * np.cross(lead[j], q)
                    turn += weight * (w[:, None] * np.cross(S[k], v)).sum(0) / w.sum() / R
                    total_w += weight
                lead[k] = turn / max(total_w, 1.0)
                lead[k] -= (lead[k] @ c[k]) * c[k]
            info["followed"] = lead

        def fit_motions(S, share_of, c, A, rate, scaling, G):
            # One least-squares fit instead of push and riding along. Every group scales about its center and may also
            # move rigidly (a rotation of the sphere). Between facing coast points q (group a) and p (group b) the water
            # should stretch as the surroundings do: v_b(p) - v_a(q) = R rho (p - q), rho the area-weighted rate of the two.
            # The misfit counts per unit of gap (a strain), and less for coasts far apart.
            trees = [cKDTree(x) for x in S]
            N, g0 = np.zeros((3 * G, 3 * G)), width
            rhs = np.zeros(3 * G)
            low, high = np.array([x.min(0) for x in S]), np.array([x.max(0) for x in S])

            def cross(u):  # matrices M with M w = w x u
                M_ = np.zeros((len(u), 3, 3))
                M_[:, 0, 1], M_[:, 0, 2], M_[:, 1, 2] = u[:, 2], -u[:, 1], u[:, 0]
                M_[:, 1, 0], M_[:, 2, 0], M_[:, 2, 1] = -u[:, 2], u[:, 1], -u[:, 0]
                return M_

            for a in range(G):
                for b in range(G):
                    if a == b or np.linalg.norm(np.maximum(0, np.maximum(low[a] - high[b], low[b] - high[a]))) > chord(3 * fit_reach):
                        continue
                    d, j = trees[b].query(S[a], distance_upper_bound=chord(3 * fit_reach))
                    hit = np.isfinite(d)
                    if not hit.any():
                        continue
                    q, p_, gap = S[a][hit], S[b][j[hit]], 2 * R * np.arcsin(np.clip(d[hit] / 2, 0, 1))
                    w = np.exp(-((gap / fit_reach) ** 2)) / (gap + g0) ** 2 * share_of[a][hit]
                    w *= A[a] * A[b] / (A[a] + A[b])  # small groups follow large ones
                    rho_ab = (A[a] * rate[a] + A[b] * rate[b]) / (A[a] + A[b])
                    e = scaling(b, p_) - scaling(a, q) - R * rho_ab * (p_ - q)
                    Ja, Jb = -R * cross(q), R * cross(p_)
                    for J1, i1 in ((Ja, a), (Jb, b)):
                        rhs[3 * i1 : 3 * i1 + 3] -= np.einsum("n,nij,ni->j", w, J1, e)
                        for J2, i2 in ((Ja, a), (Jb, b)):
                            N[3 * i1 : 3 * i1 + 3, 3 * i2 : 3 * i2 + 3] += np.einsum("n,nij,nik->jk", w, J1, J2)
            # Every group is also held in place, as strongly as a coast one reach away would hold it: coupling to
            # neighbors much farther than that fades out. No spin about the group's center.
            for k in range(G):
                J = R * cross(S[k])
                hold = A[k] * math.exp(-1) / (fit_reach + g0) ** 2 * np.einsum("n,nij,nik->jk", share_of[k], J, J)
                block = slice(3 * k, 3 * k + 3)
                N[block, block] += hold + 10 * max(np.trace(N[block, block]), np.trace(hold)) * np.outer(c[k], c[k])
            N += 1e-9 * max(np.trace(N) / (3 * G), 1e-30) * np.eye(3 * G)  # a landmass collapsed to nothing has no equations
            return np.linalg.solve(N, rhs).reshape(G, 3)

        # push: a rotation for groups whose scalings would close the water between them
        omega = np.zeros((G, 3))
        S = [x[::4] for x in X]
        P = np.concatenate(S)
        po = np.concatenate([np.full(len(q), k) for k, q in enumerate(S)])
        rows = {}
        near_chord = chord(0.04 * L)
        for b in range(G):
            near = ((P >= S[b].min(0) - near_chord) & (P <= S[b].max(0) + near_chord)).all(1)
            other = np.flatnonzero((po != b) & near)
            d, j = cKDTree(S[b]).query(P[other], distance_upper_bound=near_chord)
            hit = np.isfinite(d)
            for a in np.unique(po[other][hit]):
                sel = hit & (po[other] == a)
                q, r = P[other[sel]], S[b][j[sel]]
                gap = np.maximum(R * d[sel], 1.0)
                nrm = (r - q) / np.maximum(d[sel], 1e-12)[:, None]
                closing = ((scaling(a, q) + R * np.cross(lead[a], q)) * nrm).sum(1) - ((scaling(b, r) + R * np.cross(lead[b], r)) * nrm).sum(1)
                ga, gb = R * np.cross(q, nrm), R * np.cross(r, nrm)
                ga -= (ga @ c[a])[:, None] * c[a]  # no spin about the group's center
                gb -= (gb @ c[b])[:, None] * c[b]
                rows[a, b] = (ga, gb, closing - 3.0 * np.maximum(gap - ell, 0))
        if motion == "fit":
            if weighting == "coast":  # coast vertices only, each standing for the coast length next to it
                if "coast_edge" not in state:
                    first = np.ones(len(rings.coords) - 1, bool)
                    first[rings.ring_off[1:-1] - 1] = False  # no edge from one ring to the next
                    i = np.flatnonzero(first)
                    key = np.unique(np.round(rings.coords, 0), axis=0, return_inverse=True)[1].ravel()
                    ends = np.sort(np.column_stack([key[i], key[i + 1]]), axis=1)
                    _, at, times = np.unique(ends, axis=0, return_inverse=True, return_counts=True)
                    state["coast_edge"] = i[times[at.ravel()] == 1]
                i = state["coast_edge"]
                length = np.zeros(len(p))
                half = R * np.arccos(np.clip(np.einsum("ij,ij->i", p[i], p[i + 1]), -1, 1)) / 2
                np.add.at(length, i, half)
                np.add.at(length, i + 1, half)
                points = [p[(vertex_group == k) & (length > 0)] for k in range(G)]
                lengths = [length[(vertex_group == k) & (length > 0)] for k in range(G)]
                points = [x if len(x) else X[k] for k, x in enumerate(points)]
                share_of = [l / l.sum() if len(l) else np.full(len(X[k]), 1 / len(X[k])) for k, l in enumerate(lengths)]
            else:
                points = [x[::4] for x in X]
                share_of = [np.full(len(x), 1 / len(x)) for x in points]
            rows, omega = {}, fit_motions(points, share_of, c, A, rate * np.asarray(spread), scaling, G)
            info.setdefault("fit", (omega.copy(), np.asarray(A), c.copy()))
        for _ in range(10 if push and motion == "addons" else 0):
            for (a, b), (ga, gb, ex) in rows.items():
                v = ex + ga @ omega[a] - gb @ omega[b]
                i = int(np.argmax(v))
                if v[i] > 0:
                    wa = A[b] / (A[a] + A[b])
                    omega[a] -= v[i] * wa * ga[i] / max(ga[i] @ ga[i], 0.01 * R**2)
                    omega[b] += v[i] * (1 - wa) * gb[i] / max(gb[i] @ gb[i], 0.01 * R**2)

        nx, ny = grid.sx, grid.sy
        lon = -np.pi + (np.arange(nx) + 0.5) * 2 * np.pi / nx
        lat = -np.pi / 2 + (np.arange(ny) + 0.5) * np.pi / ny
        lo, la = np.meshgrid(lon, lat)
        nodes = np.column_stack([(np.cos(la) * np.cos(lo)).ravel(), (np.cos(la) * np.sin(lo)).ravel(), np.sin(la).ravel()])
        region_group = np.full(n, -1)
        region_group[unit_region] = group_of
        label = np.where(mask >= 0, region_group[np.maximum(mask, 0)], -1).ravel()
        split = [r for r in range(n) if len(np.unique(group_of[unit_region == r])) > 1]
        vertex_region = rings.ring_geom[ring_of_vertex]
        for r in split:  # a land cell of a region in several groups gets the group of the nearest vertex of the region
            at = np.flatnonzero(mask.ravel() == r)
            mine = np.flatnonzero(vertex_region == r)
            label[at] = vertex_group[mine[cKDTree(p[mine]).query(nodes[at])[1]]]
        total, weight = np.zeros_like(nodes), np.zeros(len(nodes))
        k_of = [int(group_of[np.flatnonzero(unit_region == r)[0]]) for r in watch]  # group of each watched region
        parts = [[np.zeros_like(nodes), np.zeros_like(nodes)] for _ in watch]  # its own scaling, its own push
        reach = chord(5 * width)
        near_of, dmin = [], np.full(len(nodes), np.inf)
        for k in range(G):
            own = label == k
            box = ((nodes >= X[k].min(0) - reach) & (nodes <= X[k].max(0) + reach)).all(1)
            i = np.flatnonzero(box & ~own)
            d = cKDTree(X[k]).query(nodes[i], distance_upper_bound=reach, workers=4)[0]
            hit = np.isfinite(d)
            arc = 2 * R * np.arcsin(np.clip(d[hit] / 2, 0, 1))
            i = np.concatenate([i[hit], np.flatnonzero(own)])
            arc = np.concatenate([arc, np.zeros(own.sum())])
            near_of.append((i, arc))
            dmin[i] = np.minimum(dmin[i], arc)
        for k in range(G):
            i, arc = near_of[k]
            w = np.exp(-((arc / width) ** 2))
            if POWER:  # a landmass other than the nearest counts less the closer the nearest one is
                w = w * ((dmin[i] + 0.1 * width) / (arc + 0.1 * width)) ** POWER
            total[i] += w[:, None] * (scaling(k, nodes[i]) + R * np.cross(omega[k] + lead[k], nodes[i]))
            for m in np.flatnonzero(np.array(k_of) == k) if watch else ():
                parts[m][0][i] = w[:, None] * scaling(k, nodes[i])
                parts[m][1][i] = w[:, None] * R * np.cross(omega[k] + lead[k], nodes[i])
            weight[i] += w
        v = total / np.maximum(weight, 0.5)[:, None]
        lo, la = lo.ravel(), la.ravel()
        def split(u):
            east = -np.sin(lo) * u[:, 0] + np.cos(lo) * u[:, 1]
            north = -np.sin(la) * (np.cos(lo) * u[:, 0] + np.sin(lo) * u[:, 1]) + np.cos(la) * u[:, 2]
            return east.reshape(ny, nx), north.reshape(ny, nx)

        den = np.maximum(weight, 0.5)[:, None]
        state["components"] = [dict(own=split(a / den), push=split(b / den), other=split((total - a - b) / den)) for a, b in parts]
        return split(v)

    def compute(self, rho):
        east, north = solve(self, rho)
        t = time.perf_counter()
        se, sn = scaling_field()
        if capture and "first_field" not in info:
            info["first_field"] = (se.copy(), sn.copy(), state["mask"].copy())
        if project:  # only the part a density can carry: the field of the scaling field's divergence
            se, sn = solve(self, divergence(se, sn))
        for comp in state["components"]:
            comp["morph"] = (east.copy(), north.copy())
        seconds[0] += time.perf_counter() - t
        east += se
        north += sn
        return east, north

    displace0 = SphereRings.displace
    moved = info.setdefault("moved", {r: {} for r in watch})

    def displace(self, ve, vn, trig, dt):  # add up, per component, how far the watched regions are carried
        ring_of_vertex = np.repeat(np.arange(len(self.ring_off) - 1), np.diff(self.ring_off))
        ny, nx = ve.shape
        if state.get("components"):  # the library rescales the field before the move: the same factor for every part
            raw = sum(state["components"][0][name][0] for name in ("own", "push", "other", "morph"))
            factor = np.vdot(ve, raw) / np.vdot(raw, raw)
        else:
            factor = 0.0
        for r, comp in zip(watch, state.get("components", ()), strict=False):
            at = self.ring_geom[ring_of_vertex] == r
            q = self.coords[at]
            col = (q[:, 0] / R + np.pi) * nx / (2 * np.pi) - 0.5
            row = np.clip((np.arcsin(np.clip(q[:, 1] / R, -1, 1)) + np.pi / 2) * ny / np.pi - 0.5, 0, ny - 1)
            for name, (e, north) in comp.items():
                step = factor * dt * np.column_stack([map_coordinates(f, [row, col], order=1, mode="grid-wrap") for f in (e, north)])
                moved[r][name] = moved[r].get(name, 0) + step
            moved[r].setdefault("trace", []).append(q.copy())
            moved[r]["at"] = at
        displace0(self, ve, vn, trig, dt)

    if watch:
        SphereRings.displace = displace
    if source != "off":
        SphereRings.density, SphereVelocityComputer.compute = density, compute
    try:
        t = time.perf_counter()
        cart = algorithm.morph_geometries(list(geoms), values, options=MorphOptions(domain="sphere", show_progress=False, **options))
        total = time.perf_counter() - t
    finally:
        SphereRings.density, SphereVelocityComputer.compute = density0, solve
        SphereRings.displace = displace0
    info.update(seconds=total, field_seconds=seconds[0])
    return cart, list(geoms), info
