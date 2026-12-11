"""Pole study prototype: geometry on the sphere, test cases, the lat-lon solver and the measurements.

Regions are kept as rings of unit vectors on the authalic sphere (no seam, no pole edge). The plane of the library is
x = R * longitude (unwrapped), y = R * sin(authalic latitude).
"""

from __future__ import annotations

import time

import numpy as np
import shapely
from numba import njit
from scipy.spatial import SphericalVoronoi, cKDTree

import carto_flow.flow_cartogram.algorithm as ALG
import carto_flow.flow_cartogram.sphere as SPH
from carto_flow.flow_cartogram.density import _exact_fields
from carto_flow.flow_cartogram.grid import Grid
from carto_flow.flow_cartogram.options import MorphOptions
from carto_flow.flow_cartogram.sphere import RADIUS, _solve_modes, to_plane

R = RADIUS
TWO_PI = 2 * np.pi
EARTH = 4 * np.pi * R**2

# ----------------------------------------------------------------------------- conversions


def plane_to_3d(xy):
    lam = xy[:, 0] / R
    z = np.clip(xy[:, 1] / R, -1.0, 1.0)
    z = np.where(np.abs(z) > 1 - 1e-12, np.sign(z), z)  # points on a pole line are the pole
    c = np.sqrt(1.0 - z**2)
    return np.column_stack([c * np.cos(lam), c * np.sin(lam), z])


def lonlat_of(p):
    """Longitude and authalic latitude in radians."""
    return np.arctan2(p[:, 1], p[:, 0]), np.arcsin(np.clip(p[:, 2], -1, 1))


def _clean_ring(p, eps=1e-9):
    """Remove duplicates, pole runs and out-and-back seams from a closed ring of unit vectors (no repeated end)."""
    start = int(np.argmin(np.abs(p[:, 2])))  # a vertex far from the poles is not part of a seam
    p = np.roll(p, -start, axis=0)
    st = []
    for q in p:
        if st and np.linalg.norm(st[-1] - q) < eps:
            continue
        if len(st) >= 2 and np.linalg.norm(st[-2] - q) < eps:
            st.pop()
            continue
        st.append(q)
    changed = True
    while changed and len(st) > 3:
        changed = False
        if np.linalg.norm(st[0] - st[-1]) < eps:
            st.pop()
            changed = True
        elif np.linalg.norm(st[1] - st[-1]) < eps:
            st.pop(0)
            st.pop()  # spike at the start
            changed = True
    return np.array(st)


def regions_from_plane(geoms):
    """Plane geometries of the library -> list of regions; region = list of polygons; polygon = [exterior, *holes]."""
    out = []
    for g in geoms:
        polys = []
        for part in getattr(g, "geoms", [g]):
            if part.is_empty:
                continue
            rings = []
            for ring in [part.exterior, *part.interiors]:
                c = np.asarray(ring.coords)[:-1]
                rings.append(_clean_ring(plane_to_3d(c)))
            polys.append(rings)
        out.append(polys)
    return out


def regions_from_gdf(gdf):
    """GeoDataFrame in longitude/latitude -> regions (exteriors counter-clockwise)."""
    plane = to_plane(gdf)
    geoms = [shapely.orient_polygons(g) for g in plane.geometry]
    return regions_from_plane(geoms)


def rotate_regions(regions, Q):
    return [[[r @ Q.T for r in poly] for poly in reg] for reg in regions]


def rotation(alpha, beta, gamma):
    """Rz(alpha) Ry(beta) Rz(gamma), degrees."""
    a, b, g = np.radians([alpha, beta, gamma])

    def rz(t):
        return np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])

    ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    return rz(a) @ ry @ rz(g)


def rotation_to_north(a):
    """Smallest rotation taking unit vector a to the north pole."""
    a = a / np.linalg.norm(a)
    n = np.array([0.0, 0.0, 1.0])
    v = np.cross(a, n)
    s, c = np.linalg.norm(v), a @ n
    if s < 1e-12:
        return np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    k = v / s
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K


# ----------------------------------------------------------------------------- unwrapping and pole closure


def unwrap_ring(p):
    """Unwrapped longitude, sin(latitude), and the winding number around the axis of a ring (no repeated end)."""
    lam, _ = lonlat_of(p)
    d = np.diff(np.append(lam, lam[0]))
    d = (d + np.pi) % TWO_PI - np.pi
    lu = lam[0] + np.concatenate([[0.0], np.cumsum(d)])  # length n + 1, last = closing vertex
    k = int(round((lu[-1] - lu[0]) / TWO_PI))
    lu[-1] = lu[0] + TWO_PI * k  # exact closure
    return lu, np.append(p[:, 2], p[0, 2]), k


def ring_to_plane(p, densify_deg=None):
    """Closed planar ring in (x, y); a ring around a pole is closed along the pole line on its left side."""
    lu, s, k = unwrap_ring(p)
    if k != 0:  # start at the vertex closest to the pole, so that the seam meridian does not cross the ring
        p = np.roll(p, -int(np.argmax(p[:, 2] * k)), axis=0)
        lu, s, k = unwrap_ring(p)
    x, y = R * lu, R * s
    if k != 0:
        pole = R if k > 0 else -R
        ys = [y[-1], pole]
        if densify_deg:
            b0 = np.arcsin(s[-1])
            n = max(int(abs(np.sign(pole) * np.pi / 2 - b0) / np.radians(densify_deg)), 1)
            down = R * np.sin(np.linspace(b0, np.sign(pole) * np.pi / 2, n + 1))
        else:
            down = np.array(ys)
        x = np.concatenate([x, np.full(len(down) - 1, x[-1]), np.full(len(down) - 1, x[0])])
        y = np.concatenate([y, down[1:], down[::-1][:-1]])
        x = np.append(x, x[0])
        y = np.append(y, y[0])
    shift = TWO_PI * R * np.round(np.mean(x[:-1]) / (TWO_PI * R)) if k == 0 else TWO_PI * R * np.round(x[0] / (TWO_PI * R))
    return np.column_stack([x - shift, y]), k


def region_to_plane(reg, densify_deg=None):
    polys = []
    for poly in reg:
        ext, k = ring_to_plane(poly[0], densify_deg)
        holes = []
        for h in poly[1:]:
            hc, kh = ring_to_plane(h, densify_deg)
            if kh != 0:
                raise NotImplementedError("hole around a pole")
            holes.append(hc)
        polys.append(shapely.Polygon(ext, holes))
    return shapely.MultiPolygon(polys) if len(polys) > 1 else polys[0]


def wrap_plane(g):
    """Planar geometry with unwrapped x -> pieces inside [-pi R, pi R]."""
    W = np.pi * R
    pieces = []
    for j in (-2, -1, 0, 1, 2):
        box = shapely.box(-W + 2 * W * j, -R - 1, W + 2 * W * j, R + 1)
        piece = shapely.intersection(g, box)
        if not piece.is_empty and piece.area > 0:
            pieces.append(shapely.transform(piece, lambda c, j=j: c - np.array([2 * W * j, 0.0])))
    if not pieces:
        return shapely.Polygon()
    return shapely.union_all(pieces)


# ----------------------------------------------------------------------------- measurements on the sphere


def ring_area(p, c=np.array([0.3197, -0.5113, 0.7977])):
    """Signed area (unit sphere) of the region left of a ring with great-circle edges, modulo 4 pi."""
    c = c / np.linalg.norm(c)
    a, b = p, np.roll(p, -1, axis=0)
    num = np.einsum("ij,ij->i", np.cross(a, b), np.broadcast_to(c, a.shape))
    den = 1 + np.einsum("ij,ij->i", a, b) + b @ c + a @ c
    return float(np.sum(2 * np.arctan2(num, den)))


def ext_area(a):
    """Area of the region left of a ring from its signed fan sum; a degenerate ring (rounding below 0) has area 0."""
    a = np.mod(a, 4 * np.pi)
    return np.where(a > 4 * np.pi - 1e-9, a - 4 * np.pi, a)


def region_area(reg):
    tot = 0.0
    for poly in reg:
        tot += ext_area(ring_area(poly[0]))
        for h in poly[1:]:
            tot -= ext_area(-ring_area(h))
    return tot * R**2


def elongation(ring):
    """sqrt(largest / smallest eigenvalue) of the second moment of the ring's area, in a LAEA around its center."""
    c = ring.mean(axis=0)
    c /= np.linalg.norm(c)
    e1 = np.cross(c, [0.0, 0.0, 1.0] if abs(c[2]) < 0.9 else [1.0, 0.0, 0.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(c, e1)
    cosang = np.clip(ring @ c, -1, 1)
    rho = 2 * np.sin(np.arccos(cosang) / 2)
    t = ring - cosang[:, None] * c
    n = np.linalg.norm(t, axis=1)
    n[n == 0] = 1
    X, Y = rho * (t @ e1) / n, rho * (t @ e2) / n
    x0, y0, x1, y1 = X, Y, np.roll(X, -1), np.roll(Y, -1)
    cr = x0 * y1 - x1 * y0
    A = cr.sum() / 2
    if abs(A) < 1e-15:
        return np.inf
    cx = ((x0 + x1) * cr).sum() / (6 * A)
    cy = ((y0 + y1) * cr).sum() / (6 * A)
    ixx = ((y0**2 + y0 * y1 + y1**2) * cr).sum() / 12 - A * cy**2
    iyy = ((x0**2 + x0 * x1 + x1**2) * cr).sum() / 12 - A * cx**2
    ixy = ((x0 * y1 + 2 * x0 * y0 + 2 * x1 * y1 + x1 * y0) * cr).sum() / 24 - A * cx * cy
    ev = np.linalg.eigvalsh(np.array([[ixx, ixy], [ixy, iyy]]))
    if ev[0] <= 0:
        return np.inf
    return float(np.sqrt(ev[1] / ev[0]))


def compactness(ring):
    """Polsby-Popper 4 pi A / P^2 of a ring on the unit sphere (1 for a small disk)."""
    q = np.roll(ring, -1, axis=0)
    per = np.sum(2 * np.arcsin(np.clip(np.linalg.norm(q - ring, axis=1) / 2, 0, 1)))
    area = ext_area(ring_area(ring))
    return 4 * np.pi * area / per**2


def largest_part(reg):
    return int(np.argmax([ext_area(ring_area(poly[0])) for poly in reg]))


def is_polar(reg, lat=66.5):
    zmax = max(np.abs(r[:, 2]).max() for poly in reg for r in poly)
    if zmax > np.sin(np.radians(lat)):
        return True
    return any(unwrap_ring(poly[0])[2] != 0 for poly in reg)


# ----------------------------------------------------------------------------- test cases


def slerp_densify(p, step_deg=1.0):
    out = []
    q = np.roll(p, -1, axis=0)
    for a, b in zip(p, q):
        ang = np.arccos(np.clip(a @ b, -1, 1))
        n = max(int(np.ceil(ang / np.radians(step_deg))), 1)
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        if ang < 1e-12:
            out.append(a[None])
            continue
        out.append((np.sin((1 - t) * ang) * a + np.sin(t * ang) * b) / np.sin(ang))
    return np.vstack(out)


def voronoi_case(n=80, seed=1, step_deg=1.0):
    rng = np.random.default_rng(seed)
    pts = rng.normal(size=(n, 3))
    pts /= np.linalg.norm(pts, axis=1)[:, None]
    pts = np.vstack([[0, 0, 1.0], [0, 0, -1.0], pts])
    sv = SphericalVoronoi(pts, 1.0)
    sv.sort_vertices_of_regions()
    regions = []
    for i, reg in enumerate(sv.regions):
        ring = sv.vertices[reg]
        if np.cross(ring[1] - ring[0], ring[2] - ring[0]) @ pts[i] < 0:
            ring = ring[::-1]
        regions.append([[slerp_densify(ring, step_deg)]])
    return regions


# ----------------------------------------------------------------------------- run helpers


def regions_to_geoms(regions, densify_deg=1.0):
    return [region_to_plane(reg, densify_deg) for reg in regions]


def morph(geoms, values, grid=256, backend=None, pole_fix=False, n_iter=500):
    """Run the library loop; returns (output plane geometries, seconds, iterations, status)."""
    SPH.POLE_FIX = pole_fix
    ALG._BACKEND = backend
    opts = MorphOptions(domain="sphere", grid=grid, show_progress=False, n_iter=n_iter)
    t0 = time.perf_counter()
    try:
        res = ALG.morph_geometries(list(geoms), np.asarray(values, float), options=opts)
    finally:
        ALG._BACKEND = None
        SPH.POLE_FIX = False
    sec = time.perf_counter() - t0
    snap = res.snapshots.get_snapshot(res.snapshots.best_iteration)
    return list(snap.geometry), sec, res.niterations, res.status.value


# ----------------------------------------------------------------------------- latitude-longitude backend


@njit(cache=True)
def _interp3(lam, beta, V, nx, ny):
    """Bilinear interpolation in (longitude, latitude) of a 3-vector field at cell centers, with rows across the poles."""
    n = lam.shape[0]
    out = np.empty((n, 3))
    dl = 2 * np.pi / nx
    db = np.pi / ny
    half = nx // 2
    for k in range(n):
        u = (lam[k] + np.pi) / dl - 0.5
        v = (beta[k] + np.pi / 2) / db - 0.5
        i0 = int(np.floor(u))
        j0 = int(np.floor(v))
        tu = u - i0
        tv = v - j0
        for c in range(3):
            acc = 0.0
            for dj in range(2):
                j = j0 + dj
                wj = tv if dj else 1 - tv
                for di in range(2):
                    i = (i0 + di) % nx
                    wi = tu if di else 1 - tu
                    jj = j
                    ii = i
                    if j < 0:
                        jj = 0
                        ii = (i + half) % nx
                    elif j >= ny:
                        jj = ny - 1
                        ii = (i + half) % nx
                    acc += wi * wj * V[c, jj, ii]
            out[k, c] = acc
    return out


class LatLonSolver:
    """Finite-volume Laplace-Beltrami Poisson solver on an equal-angle grid; returns the 3-D surface gradient."""

    def __init__(self, nx, ny=None):
        ny = ny or nx // 2
        assert nx % 2 == 0
        self.nx, self.ny = nx, ny
        self.dl, self.db = TWO_PI / nx, np.pi / ny
        self.beta = -np.pi / 2 + (np.arange(ny) + 0.5) * self.db
        self.lam = -np.pi + (np.arange(nx) + 0.5) * self.dl
        bf = -np.pi / 2 + np.arange(ny + 1) * self.db
        cf = np.cos(bf)
        cf[0] = cf[-1] = 0.0
        self.area = self.dl * (np.sin(bf[1:]) - np.sin(bf[:-1]))  # per cell, unit sphere
        a = self.dl / self.db
        self.lower = cf[1:-1] * a
        self.diagonal = -(cf[1:] + cf[:-1]) * a
        modes = 2.0 - 2.0 * np.cos(np.arange(nx // 2 + 1) * self.dl)
        self.shift = modes[None, :] * (self.db / (np.cos(self.beta)[:, None] * self.dl))
        self.shift[:, 0] = 1e-9
        cb, sb = np.cos(self.beta)[:, None], np.sin(self.beta)[:, None]
        cl, sl = np.cos(self.lam)[None, :], np.sin(self.lam)[None, :]
        self.e_lam = np.stack([-sl + 0 * cb, cl + 0 * cb, 0 * cl + 0 * cb])
        self.e_beta = np.stack([-sb * cl, -sb * sl, cb + 0 * cl])

    def potential(self, rho):
        mean = (rho * self.area[:, None]).sum() / (self.area.sum() * self.nx)
        rhs = np.fft.rfft((rho - mean) * self.area[:, None], axis=1)
        sol = _solve_modes(self.lower, self.diagonal, self.shift, rhs)
        return np.fft.irfft(sol, n=self.nx, axis=1)

    def gradient(self, phi):
        """3-D surface gradient (unit sphere) at the cell centers; the rows across a pole are the far side."""
        half = self.nx // 2
        ghost_s = np.roll(phi[:1], half, axis=1)
        ghost_n = np.roll(phi[-1:], half, axis=1)
        ext = np.vstack([ghost_s, phi, ghost_n])
        g_b = (ext[2:] - ext[:-2]) / (2 * self.db)
        g_l = (np.roll(phi, -1, axis=1) - np.roll(phi, 1, axis=1)) / (2 * self.dl * np.cos(self.beta)[:, None])
        return g_b[None] * self.e_beta + g_l[None] * self.e_lam

    def solve(self, rho):
        return self.gradient(self.potential(rho))

    def at(self, V, p):
        lam, beta = lonlat_of(p)
        return _interp3(lam, beta, V, self.nx, self.ny)


class LatLonBackend:
    """(b): equal-angle grid, pole-safe solver, vertices moved on the sphere, rings closed at the poles every time."""

    def __init__(self, nx=256):
        self.solver = LatLonSolver(nx)
        s = self.solver
        self.grid = Grid((-np.pi * R, -np.pi / 2 * R, np.pi * R, np.pi / 2 * R), (s.nx, s.ny))

    def attach(self, flat):
        ring_off, poly_off, geom_off = (np.asarray(o, dtype=np.int64) for o in flat.ragged_offsets)
        self.ring_off = ring_off
        self.ring_geom = np.searchsorted(poly_off[geom_off], np.arange(len(ring_off) - 1), side="right") - 1
        self.geom_rings = poly_off[geom_off]
        self.exterior = np.zeros(len(ring_off) - 1, bool)
        self.exterior[poly_off[:-1]] = True

    def initial_areas(self, geoms):
        from carto_flow.geo_utils.geometry import unpack_geometries

        flat = unpack_geometries(list(geoms), precompute_ring_info=False)
        self.attach(flat)
        return self.areas(flat.coords)

    def _rings(self, coords):
        p = plane_to_3d(coords)
        return [p[a : b - 1] for a, b in zip(self.ring_off[:-1], self.ring_off[1:])]

    def _ring_terms(self, coords):
        p = plane_to_3d(coords)
        a, b = p[:-1], p[1:]
        c = np.array([0.3197, -0.5113, 0.7977])
        c /= np.linalg.norm(c)
        num = np.cross(a, b) @ c
        den = 1 + np.einsum("ij,ij->i", a, b) + b @ c + a @ c
        t = 2 * np.arctan2(num, den)
        t[self.ring_off[1:-1] - 1] = 0.0  # no edge between rings
        return p, np.append(t, 0.0)

    def areas(self, coords):
        _, t = self._ring_terms(coords)
        ring = np.add.reduceat(t, self.ring_off[:-1])
        ring = np.where(self.exterior, ext_area(ring), -ext_area(-ring))
        return np.bincount(self.ring_geom, ring, minlength=len(self.geom_rings) - 1) * R**2

    def density(self, coords, values, mean_density):
        s = self.solver
        p = plane_to_3d(coords)
        lam = np.arctan2(p[:, 1], p[:, 0])
        beta = np.arcsin(np.clip(p[:, 2], -1, 1))
        d = np.diff(lam)
        d = (d + np.pi) % TWO_PI - np.pi
        d[self.ring_off[1:-1] - 1] = 0.0
        cs = np.concatenate([[0.0], np.cumsum(d)])
        starts, ends = self.ring_off[:-1], self.ring_off[1:] - 1
        lu = lam[np.repeat(starts, np.diff(self.ring_off))] + cs - np.repeat(cs[starts], np.diff(self.ring_off))
        k = np.round((lu[ends] - lu[starts]) / TWO_PI).astype(int)
        lu[ends] = lu[starts] + TWO_PI * k
        u, v = (lu + np.pi) / s.dl, (beta + np.pi / 2) / s.db
        ring_starts = self.ring_off.copy()
        wind = np.nonzero(k)[0]
        if len(wind):  # close rings around a pole along the pole line on their left side
            pole = np.where(k[wind] > 0, s.ny, 0.0)
            pos = np.repeat(ends[wind] + 1, 3)
            uu = np.column_stack([u[ends[wind]], u[starts[wind]], u[starts[wind]]]).ravel()
            vv = np.column_stack([pole, pole, v[starts[wind]]]).ravel()
            u, v = np.insert(u, pos, uu), np.insert(v, pos, vv)
            add = np.zeros(len(ring_starts), np.int64)
            add[wind + 1] = 3
            ring_starts = ring_starts + np.cumsum(add)
        areas = self.areas(coords)
        dens = np.where(areas > 0, np.asarray(values, float) / np.where(areas > 0, areas, 1), 0.0)
        rho = np.zeros((s.ny, s.nx))
        cover, best = np.zeros_like(rho), np.zeros_like(rho)
        mask = np.full(rho.shape, -1, dtype=np.int64)
        _exact_fields(u, v, ring_starts.astype(np.int64), self.exterior, self.geom_rings.astype(np.int64), dens,
                      s.nx, s.ny, rho, cover, best, mask, True)
        rho += np.clip(1 - cover, 0, 1) * mean_density
        mask[best < 0.5] = -1
        return rho, mask

    def compute(self, rho):
        return R * self.solver.solve(rho), np.zeros(1)

    def max_speed(self, V, _unused):
        return float(np.sqrt((V**2).sum(axis=0)).max())

    def displace(self, coords, V, _unused, dt):
        p = plane_to_3d(coords)
        q = p + dt * self.solver.at(V, p) / R
        q /= np.linalg.norm(q, axis=1)[:, None]
        lam0 = coords[:, 0] / R
        lam1 = np.arctan2(q[:, 1], q[:, 0])
        d = (lam1 - lam0 + np.pi) % TWO_PI - np.pi
        return np.column_stack([coords[:, 0] + R * d, R * np.clip(q[:, 2], -1, 1)])


def latlon_geoms(regions):
    """Input geometries for the lat-lon backend: the rings themselves, in the plane, as multipolygons."""
    out = []
    for reg in regions:
        polys = []
        for poly in reg:
            rings = []
            for r in poly:
                lu, z, _ = unwrap_ring(r)
                rings.append(np.column_stack([R * lu[:-1], R * z[:-1]]))
            polys.append(shapely.Polygon(rings[0], rings[1:]))
        out.append(shapely.MultiPolygon(polys))
    return out


# ----------------------------------------------------------------------------- (a): pole placement


def choose_axis(regions, n=6000):
    """Axis whose two ends are farthest from the data; returns (axis, clearance in degrees; 0 = no free placement)."""
    verts = np.vstack([r for reg in regions for poly in reg for r in poly])
    tree = cKDTree(verts)
    i = np.arange(n) + 0.5
    zc = 1 - i / n  # upper hemisphere only: a and -a are the same axis
    th = np.pi * (1 + 5**0.5) * i
    cand = np.column_stack([np.sqrt(1 - zc**2) * np.cos(th), np.sqrt(1 - zc**2) * np.sin(th), zc])
    polys = [wrap_plane(region_to_plane(reg)) for reg in regions]
    from shapely.strtree import STRtree

    tr = STRtree(polys)

    def clearance(pts):
        d, _ = tree.query(pts)
        ang = 2 * np.arcsin(np.clip(d / 2, 0, 1))
        lam, beta = lonlat_of(pts)
        xy = shapely.points(R * lam, R * np.sin(beta))
        inside = np.zeros(len(pts), bool)
        hit = tr.query(xy, predicate="intersects")
        inside[hit[0]] = True
        return np.where(inside, 0.0, ang)

    score = np.minimum(clearance(cand), clearance(-cand))
    if score.max() > 0:
        k = int(np.argmax(score))
        return cand[k], float(np.degrees(score[k]))
    d1, _ = tree.query(cand)
    d2, _ = tree.query(-cand)
    k = int(np.argmax(np.minimum(d1, d2)))  # fallback: poles as far from any border as possible, inside regions
    return cand[k], 0.0


# ----------------------------------------------------------------------------- evaluation


def evaluate(in_regions, out_regions, values):
    """Area errors on the sphere, shape change, validity, overlap."""
    values = np.asarray(values, float)
    a_in = np.array([region_area(r) for r in in_regions])
    a_out = np.array([region_area(r) for r in out_regions])
    target = a_in.sum() * values / values.sum()
    floor = 1e-3 * target.mean()
    err = np.abs(np.log2(np.maximum(a_out, floor) / np.maximum(target, floor)))
    err_pct = (2**err - 1) * 100
    polar = np.array([is_polar(r) for r in in_regions])
    el_in, el_out = [], []
    for ri, ro in zip(in_regions, out_regions):
        k = largest_part(ri)
        el_in.append(elongation(ri[k][0]))
        el_out.append(elongation(ro[k][0]))
    shape = np.array(el_out) / np.array(el_in)
    pp_in = np.array([compactness(r[largest_part(r)][0]) for r in in_regions])
    pp_out = np.array([compactness(ro[largest_part(ri)][0]) for ri, ro in zip(in_regions, out_regions)])
    compact = pp_in / pp_out  # > 1: less compact than the input
    raw = [region_to_plane(r) for r in out_regions]
    invalid = int(sum(not g.is_valid for g in raw))
    fixed = [wrap_plane(g if g.is_valid else shapely.make_valid(g)) for g in raw]
    overlap = (sum(g.area for g in fixed) - shapely.union_all(fixed).area) / EARTH * 100
    return dict(err_pct=err_pct, polar=polar, shape=shape, compact=compact, invalid=invalid, overlap_pct=overlap, a_out=a_out,
                target=target, planes=fixed)


def iou_change(planes_a, planes_b):
    out = []
    for a, b in zip(planes_a, planes_b):
        u = shapely.union(a, b).area
        out.append(1 - shapely.intersection(a, b).area / u if u > 0 else 0.0)
    return np.array(out)


def boundary_shift(regs_a, regs_b):
    """Per region: mean and max distance (km) from each boundary vertex to the nearest vertex of the other result."""
    mean, hmax = [], []
    for a, b in zip(regs_a, regs_b):
        pa = np.vstack([r for poly in a for r in poly])
        pb = np.vstack([r for poly in b for r in poly])
        dab, _ = cKDTree(pb).query(pa)
        dba, _ = cKDTree(pa).query(pb)
        d = 2 * np.arcsin(np.clip(np.concatenate([dab, dba]) / 2, 0, 1)) * R / 1e3
        mean.append(d.mean())
        hmax.append(d.max())
    return np.array(mean), np.array(hmax)
