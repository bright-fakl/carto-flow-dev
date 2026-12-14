"""The component flow as planned for the library, on the flat map, inside the library's own morph loop.

Differences from gstep.py: components from the polygon rule with island linking; the blend width from the typical region
size; coasts sampled at a fixed spacing along the rings (the input is not densified); zero values floored like the
library's error_floor; optional bound on a component's log size change."""

import math
import time

import numpy as np
import shapely

import gfast
from carto_flow.flow_cartogram import MorphOptions, algorithm
from carto_flow.flow_cartogram.algorithm import field_divergence
from carto_flow.flow_cartogram.density import compute_density_field_from_geometries as raster
from carto_flow.flow_cartogram.velocity import VelocityComputerFFTW
from carto_flow.geo_utils.adjacency import contact_tolerance, find_bordering_pairs
from scipy.spatial import cKDTree


class Union:
    def __init__(self, n):
        self.parent = np.arange(n)

    def find(self, i):
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def join(self, i, j):
        self.parent[self.find(i)] = self.find(j)


def block_width(geoms, rule):
    """Blend width. "region": 0.44 x sqrt(median region area); "total": test 31's, from the total land area."""
    if rule == "region":
        return 0.44 * math.sqrt(np.median(shapely.area(geoms)))
    if rule == "total":
        return 0.773 * 0.02 * math.sqrt(shapely.area(geoms).sum())
    return float(rule)


def components(geoms, width, cutoff, small="attach"):
    """Component number of every polygon, and the region of every polygon.

    1. Polygons that share a border are one landmass. 2. A region's other polygons join the polygon of that region they
    are nearest to, chain by chain, while the gap is below ``cutoff``, starting from those on a landmass with another
    region and from its largest; this never merges two landmasses. What is left links among itself. 3. A component of
    one region's loose polygons with less area than ``width**2`` stays with the region's largest polygon
    (small="attach"), at any distance; with small="own" it is a component of its own, as a larger one is."""
    geoms = np.array(geoms, dtype=object)
    parts, region = shapely.get_parts(geoms, return_index=True)
    tol = contact_tolerance(list(geoms))
    union = Union(len(parts))
    shared = np.zeros(len(parts), bool)  # on a landmass with another region
    for i, j, _ in find_bordering_pairs(list(parts), buffer=tol, min_length=tol):
        union.join(i, j)
        if region[i] != region[j]:
            shared[i] = shared[j] = True
    area = shapely.area(parts)
    loose = np.zeros(len(parts), bool)
    for r in range(len(geoms)):
        mine = np.flatnonzero(region == r)
        if len(mine) < 2:
            continue
        largest = mine[np.argmax(area[mine])]
        anchored = [i for i in mine if shared[i] or i == largest]
        free = [i for i in mine if i not in anchored]
        if not free:
            continue
        gap = np.array([shapely.distance(parts[f], parts[mine]) for f in free])  # free x own polygons
        column = {p: c for c, p in enumerate(mine)}
        best = gap[:, [column[a] for a in anchored]]
        near, at = best.min(1), np.array(anchored)[best.argmin(1)]
        todo = np.ones(len(free), bool)
        while todo.any():
            k = np.flatnonzero(todo)[np.argmin(near[todo])]
            if near[k] >= cutoff:
                break
            union.join(free[k], at[k])
            todo[k] = False
            closer = gap[:, column[free[k]]] < near
            near[closer], at[closer] = gap[closer, column[free[k]]], free[k]
        rest = np.flatnonzero(todo)
        for a in rest:
            for b in rest[rest > a]:
                if gap[a, column[free[b]]] < cutoff:
                    union.join(free[a], free[b])
        loose[[free[k] for k in rest]] = True
    for r in np.unique(region[loose]) if small == "attach" else []:
        mine = np.flatnonzero(region == r)
        largest = mine[np.argmax(area[mine])]
        roots = np.array([union.find(i) for i in mine])
        for root in np.unique(roots):
            members = mine[roots == root]
            if loose[members].all() and area[members].sum() < width**2:
                union.join(members[0], largest)
    roots = np.array([union.find(i) for i in range(len(parts))])
    return np.unique(roots, return_inverse=True)[1], region


def sample(part, spacing):
    """Points along every ring of a polygon, evenly spaced, at most ``spacing`` apart (at least 8 per ring)."""
    out = []
    for ring in shapely.get_rings(part):
        xy = shapely.get_coordinates(ring)
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(xy, axis=0).T))])
        n = max(int(math.ceil(s[-1] / spacing)), 8)
        t = np.linspace(0, s[-1], n, endpoint=False)
        out.append(np.column_stack([np.interp(t, s, xy[:, 0]), np.interp(t, s, xy[:, 1])]))
    return np.concatenate(out) if out else shapely.get_coordinates(part)


def coast_points(parts, group_of, G, spacing):
    """Points at equal distances along each component's coast: the ring edges that no other polygon shares."""
    rings, part_of = shapely.get_rings(parts, return_index=True)
    xy, ring_of = shapely.get_coordinates(rings, return_index=True)
    i = np.flatnonzero(ring_of[:-1] == ring_of[1:])
    key = np.unique(np.round(xy, 3), axis=0, return_inverse=True)[1].ravel()
    ends = np.sort(np.column_stack([key[i], key[i + 1]]), axis=1)
    _, at, times = np.unique(ends, axis=0, return_inverse=True, return_counts=True)
    i = i[times[at.ravel()] == 1]
    group = group_of[part_of[ring_of[i]]]
    out = []
    for k in range(G):
        e = i[group == k]
        a, b = xy[e], xy[e + 1]
        length = np.hypot(*(b - a).T)
        total = length.sum()
        if not total > 0:
            out.append(shapely.get_coordinates(parts[group_of == k]))
            continue
        n = max(int(math.ceil(total / spacing)), 8)
        t = (np.arange(n) + 0.5) * total / n
        end = np.cumsum(length)
        j = np.minimum(np.searchsorted(end, t), len(end) - 1)
        frac = 1 - (end[j] - t) / np.maximum(length[j], 1e-300)
        out.append(a[j] + (b[j] - a[j]) * frac[:, None])
    return out


def fit_shifts(points, c, A, rate, reach, width):
    """One shift per component: between facing coast points q (component a) and p (component b) the water should stretch
    at the area-weighted rate of the two. Misfit per unit of gap, fading with the gap; each component is also held in
    place as strongly as a coast one reach away would hold it."""
    G = len(points)
    trees = [cKDTree(x) for x in points]
    low, high = np.array([x.min(0) for x in points]), np.array([x.max(0) for x in points])
    N, rhs = np.zeros((G, G)), np.zeros((G, 2))
    for a in range(G):
        for b in range(G):
            if a == b or np.linalg.norm(np.maximum(0, np.maximum(low[a] - high[b], low[b] - high[a]))) > 3 * reach:
                continue
            gap, j = trees[b].query(points[a], distance_upper_bound=3 * reach)
            hit = np.isfinite(gap)
            if not hit.any():
                continue
            q, p, gap = points[a][hit], points[b][j[hit]], gap[hit]
            w = np.exp(-((gap / reach) ** 2)) / (gap + width) ** 2 / len(points[a])
            w *= A[a] * A[b] / (A[a] + A[b])
            rho = (A[a] * rate[a] + A[b] * rate[b]) / (A[a] + A[b])
            e = rate[b] * (p - c[b]) - rate[a] * (q - c[a]) - rho * (p - q)
            W, we = w.sum(), (w[:, None] * e).sum(0)
            N[a, a] += W
            N[b, b] += W
            N[a, b] -= W
            N[b, a] -= W
            rhs[b] -= we
            rhs[a] += we
    N[np.diag_indices(G)] += A * math.exp(-1) / (reach + width) ** 2
    N[np.diag_indices(G)] += 1e-9 * max(np.trace(N) / G, 1e-300)
    return np.linalg.solve(N, rhs)


def morph(
    geometries,
    values,
    *,
    width="region",
    cutoff=None,
    reach=10.6,
    strength=1.0,
    floor=True,
    clip=None,
    comps=None,
    off=False,
    remove=1.0,
    dead=0.0,
    push=True,
    delivered=False,
    motion="addons",
    fit_reach=0.163,
    floor_cells=0.0,
    small="attach",
    inputs="log",
    **options,
):
    """``reach`` in blend widths (0: no riding along); ``cutoff`` in map units (None: 2.66 blend widths). ``inputs`` is the
    solver input: "log", log(target / area) less the share, or "ratio", target / area over exp(share), less 1, which is
    the library's own input when there is one component."""
    values = np.asarray(values, float)
    geoms = np.array(geometries, dtype=object)
    opts = MorphOptions(show_progress=False, **options)
    if off:
        t = time.perf_counter()
        cart = algorithm.morph_geometries(list(geoms), values, options=opts)
        return cart, dict(seconds=time.perf_counter() - t)
    n = len(geoms)
    width = block_width(geoms, width)
    cutoff = 2.66 * width if cutoff is None else cutoff
    ell, spacing = width / 0.773, width / 6
    group_of, unit_region = components(geoms, width, cutoff, small) if comps is None else comps
    G = group_of.max() + 1
    groups = [list(np.flatnonzero(group_of == k)) for k in range(G)]
    target = values * shapely.area(geoms).sum() / values.sum()
    if floor:
        target = np.maximum(target, opts.error_floor * target.mean())
    state, seconds = {}, [0.0]
    base_width = width
    info = dict(width=width, cutoff=cutoff, groups=G)

    def density(current, _values, grid, *args, **kwargs):
        cur = np.array(current, dtype=object)
        areas = shapely.area(cur)
        part = shapely.area(shapely.get_parts(cur))
        fraction = part / np.maximum(areas, 1e-300)[unit_region]
        A = np.maximum(np.bincount(group_of, weights=part, minlength=G), 1e-12 * base_width**2)
        At = np.bincount(group_of, weights=fraction * target[unit_region], minlength=G)
        change = np.log(np.maximum(At, 1e-12 * width**2) / A)
        if clip:
            change = np.clip(change, -clip, clip)
        # the part of the size change that is taken out of the morph's input: all of it, unless remove or dead say less
        taken = remove * np.sign(change) * np.maximum(np.abs(change) - dead, 0)
        state.update(cur=cur, A=A, rate=0.5 * strength * change, grid=grid, width=max(width, floor_cells * max(grid.dx, grid.dy)))
        info["width"] = state["width"]
        if delivered:  # only what the blended field delivers: its mean divergence over each component's land
            sx, sy = scaling_field()
            state["field"] = sx, sy
            div = field_divergence(sx, sy, grid.dx, grid.dy)
            parts = shapely.get_parts(cur)
            size = shapely.area(parts)
            cover = raster(parts, size, grid, 0.0)
            number = raster(parts, (group_of + 1) * size, grid, 0.0)
            label = np.where(cover > 0.5, np.rint(number / np.maximum(cover, 1e-9)), 0).astype(int).ravel()
            cells = np.bincount(label, minlength=G + 1)[1:]
            got = np.bincount(label, weights=div.ravel(), minlength=G + 1)[1:] / np.maximum(cells, 1)
            wanted = strength * change
            part_done = np.where(np.abs(wanted) > 1e-9, got / np.where(wanted == 0, 1, wanted), 1.0)
            taken = taken * np.where(cells > 0, np.clip(part_done, 0, 1), 0.0)
            info["delivery"] = np.clip(part_done, -9, 9)
            info.setdefault("delivery0", (info["delivery"], A.copy(), change.copy()))
        share = np.bincount(unit_region, weights=fraction * taken[group_of], minlength=n)
        good = target > 0
        if inputs == "ratio":
            src = target / np.maximum(areas, 1e-12 * width**2) * np.exp(-strength * share) - 1
        else:
            src = np.where(good, np.log(np.maximum(target, 1e-300) / np.maximum(areas, 1e-12 * width**2)) - strength * share, 0.0)
        rho, mask = raster(cur, src * areas, grid, 0.0, return_geometry_mask=True)
        state.update(cur=cur, A=A, rate=0.5 * strength * change, grid=grid, src=src)
        info.setdefault("change", change)
        return rho, mask

    def scaling_field():
        cur, A, rate, grid, width = (state[k] for k in ("cur", "A", "rate", "grid", "width"))
        ell, spacing = width / 0.773, width / 6
        cur = shapely.get_parts(cur)
        areas = shapely.area(cur)
        samples = [sample(p, spacing) for p in cur]
        X = [np.concatenate([samples[i] for i in idx]) for idx in groups]
        cen = shapely.get_coordinates(shapely.centroid(cur))
        c = np.column_stack([np.bincount(group_of, weights=areas * cen[:, j], minlength=G) for j in (0, 1)]) / A[:, None]
        S = [x[::4] for x in X]
        lead = np.zeros((G, 2))
        if reach and motion == "addons":
            follow = reach * width
            trees = [cKDTree(x) for x in S]
            low, high = np.array([x.min(0) for x in S]), np.array([x.max(0) for x in S])
            order = np.argsort(-A)
            for pos, k in enumerate(order):
                total_w, shift = 0.0, np.zeros(2)
                for j in order[:pos]:
                    if np.linalg.norm(np.maximum(0, np.maximum(low[j] - high[k], low[k] - high[j]))) > 3 * follow:
                        continue
                    d, at = trees[j].query(S[k])
                    w = np.exp(-((d / follow) ** 2))
                    weight = w.mean()
                    if weight < 1e-3:
                        continue
                    v = rate[j] * (S[j][at] - c[j]) + lead[j]
                    shift += weight * (w[:, None] * v).sum(0) / w.sum()
                    total_w += weight
                lead[k] = shift / max(total_w, 1.0)
        drift = np.zeros((G, 2))
        P = np.concatenate(S)
        po = np.concatenate([np.full(len(q), k) for k, q in enumerate(S)])
        near_d = 2 * ell
        rows = {}
        for b in range(G):
            near = ((P >= S[b].min(0) - near_d) & (P <= S[b].max(0) + near_d)).all(1)
            other = np.flatnonzero((po != b) & near)
            d, j = cKDTree(S[b]).query(P[other], distance_upper_bound=near_d)
            hit = np.isfinite(d)
            for a in np.unique(po[other][hit]):
                sel = hit & (po[other] == a)
                q, gap = P[other[sel]], np.maximum(d[sel], 1e-12)
                r = S[b][j[sel]]
                nrm = (r - q) / gap[:, None]
                closing = ((rate[a] * (q - c[a]) + lead[a]) * nrm).sum(1) - ((rate[b] * (r - c[b]) + lead[b]) * nrm).sum(1)
                rows[a, b] = (nrm, closing - 3.0 * np.maximum(gap - ell, 0))
        for _ in range(10 if push and motion == "addons" else 0):
            for (a, b), (nrm, ex) in rows.items():
                v = ex + nrm @ (drift[a] - drift[b])
                i = int(np.argmax(v))
                if v[i] > 0:
                    wa = A[b] / (A[a] + A[b])
                    drift[a] -= v[i] * wa * nrm[i]
                    drift[b] += v[i] * (1 - wa) * nrm[i]
        if motion == "fit":
            drift = fit_shifts(coast_points(cur, group_of, G, spacing), c, A, rate, fit_reach * math.sqrt(A.sum()), width)
        return gfast.field("cut", cur, areas, groups, X, rate, c, drift + lead, grid, None, width)

    solve, library_density = VelocityComputerFFTW.compute, algorithm.compute_density_field_from_geometries

    def compute(self, rho):
        vx, vy = solve(self, rho)
        t = time.perf_counter()
        sx, sy = state["field"] if delivered else scaling_field()
        seconds[0] += time.perf_counter() - t
        vx += sx
        vy += sy
        return vx, vy

    algorithm.compute_density_field_from_geometries, VelocityComputerFFTW.compute = density, compute
    try:
        t = time.perf_counter()
        cart = algorithm.morph_geometries(list(geoms), values, options=opts)
        total = time.perf_counter() - t
    finally:
        algorithm.compute_density_field_from_geometries, VelocityComputerFFTW.compute = library_density, solve
    info.update(seconds=total, field_seconds=seconds[0], comps=(group_of, unit_region))
    return cart, info
