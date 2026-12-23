"""Prototype grids on the unit sphere: longitude-latitude, cubed sphere (equiangular) and icosahedral hexagonal.

Not library code. The Poisson solver for the cubed sphere and the icosahedral grid is the cotangent (P1 finite element)
Laplacian on the Delaunay triangulation of the cell centers, with the exact cell areas as the lumped mass, so one solver
serves both grids and no face edge needs special treatment. The velocity is recovered by a weighted least-squares
quadratic fit on the nine nearest cell centers.
"""

import numpy as np
import scipy.sparse as sp
from numba import njit
from scipy.sparse.linalg import splu
from scipy.spatial import ConvexHull, SphericalVoronoi, cKDTree


def unit(p):
    return p / np.linalg.norm(p, axis=-1, keepdims=True)


def solid_angle(a, b, c):
    """Signed solid angle of the spherical triangles (a, b, c)."""
    num = np.einsum("...i,...i", a, np.cross(b, c))
    den = 1 + np.einsum("...i,...i", a, b) + np.einsum("...i,...i", b, c) + np.einsum("...i,...i", c, a)
    return 2 * np.arctan2(num, den)


def arc(a, b):
    return np.arctan2(np.linalg.norm(np.cross(a, b), axis=-1), np.einsum("...i,...i", a, b))


# ---------------------------------------------------------------- longitude-latitude
def lonlat(nx, ny, equal_area=False):
    lon_f = -np.pi + np.arange(nx + 1) * 2 * np.pi / nx
    if equal_area:
        lat_f = np.arcsin(np.linspace(-1, 1, ny + 1))
    else:
        lat_f = np.linspace(-np.pi / 2, np.pi / 2, ny + 1)
    lat = 0.5 * (lat_f[1:] + lat_f[:-1])
    lon = 0.5 * (lon_f[1:] + lon_f[:-1])
    lo, la = np.meshgrid(lon, lat)
    centers = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1).reshape(-1, 3)
    area = np.repeat((2 * np.pi / nx) * np.diff(np.sin(lat_f)), nx)
    height = np.repeat(np.diff(lat_f), nx)
    width = np.repeat((2 * np.pi / nx) * np.cos(lat), nx)
    return {
        "centers": centers,
        "area": area,
        "spacing": np.maximum(height, width),
        "short": np.minimum(height, width),
        "aspect": np.maximum(height, width) / np.minimum(height, width),
        "skew": np.zeros(nx * ny),
        "lat_f": lat_f,
    }


# ---------------------------------------------------------------- cubed sphere
# (normal, a axis, b axis), right-handed seen from outside
FACES = np.array(
    [
        [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
        [[0, 1, 0], [-1, 0, 0], [0, 0, 1]],
        [[-1, 0, 0], [0, -1, 0], [0, 0, 1]],
        [[0, -1, 0], [1, 0, 0], [0, 0, 1]],
        [[0, 0, 1], [0, 1, 0], [-1, 0, 0]],
        [[0, 0, -1], [0, 1, 0], [1, 0, 0]],
    ],
    dtype=float,
)


def face_points(face, a, b):
    n, u, v = FACES[face]
    return unit(n + np.tan(a)[..., None] * u + np.tan(b)[..., None] * v)


def cubed(n):
    d = np.pi / 2 / n
    edges = -np.pi / 4 + np.arange(n + 1) * d
    mids = edges[:-1] + d / 2
    centers, area, spacing, short, aspect, skew = [], [], [], [], [], []
    for f in range(6):
        a, b = np.meshgrid(edges, edges)
        q = face_points(f, a, b)
        p00, p10, p11, p01 = q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]
        area.append((solid_angle(p00, p10, p11) + solid_angle(p00, p11, p01)).ravel())
        am, bm = np.meshgrid(mids, mids)
        c = face_points(f, am, bm)
        centers.append(c.reshape(-1, 3))
        # the two mid-lines of every cell
        west, east = face_points(f, am - d / 2, bm), face_points(f, am + d / 2, bm)
        south, north = face_points(f, am, bm - d / 2), face_points(f, am, bm + d / 2)
        w, h = arc(west, east), arc(south, north)
        spacing.append(np.maximum(w, h).ravel())
        short.append(np.minimum(w, h).ravel())
        t1, t2 = unit(east - west), unit(north - south)
        cos = np.einsum("...i,...i", t1, t2)
        skew.append(np.degrees(np.arcsin(np.clip(np.abs(cos), 0, 1))).ravel())
        # aspect ratio of the parallelogram: ratio of the singular values of its two edge vectors
        e = np.stack([east - west, north - south], -1)
        s = np.linalg.svd(e, compute_uv=False)
        aspect.append((s[..., 0] / s[..., 1]).ravel())
    out = {
        "centers": np.concatenate(centers),
        "area": np.concatenate(area),
        "spacing": np.concatenate(spacing),
        "short": np.concatenate(short),
        "aspect": np.concatenate(aspect),
        "skew": np.concatenate(skew),
        "n": n,
    }
    return out


# ---------------------------------------------------------------- icosahedral (hexagonal cells)
def icosahedron():
    g = (1 + 5**0.5) / 2
    v = unit(np.array([p for i in (-1, 1) for j in (-g, g) for p in ((0, i, j), (i, j, 0), (j, 0, i))], float))
    return v, ConvexHull(v).simplices


def icosahedral(n):
    """Cells around the points of the icosahedron's faces divided in n x n triangles and put on the sphere."""
    v, faces = icosahedron()
    points = []
    for f in faces:
        a, b, c = v[f]
        points += [a + (b - a) * i / n + (c - a) * j / n for i in range(n + 1) for j in range(n + 1 - i)]
    p = unit(np.array(points))
    _, index = np.unique(np.round(p, 9), axis=0, return_index=True)
    p = p[np.sort(index)]
    sv = SphericalVoronoi(p)
    sv.sort_vertices_of_regions()
    area = sv.calculate_areas()
    tree = cKDTree(p)
    near = tree.query(p, 7)[1][:, 1:]
    d = arc(p[:, None, :], p[near])
    twelve = d[:, 5] > 1.5 * d[:, 0]  # a pentagon has five neighbors
    d[twelve, 5] = d[twelve, 4]
    return {
        "centers": p,
        "area": area,
        "spacing": d.max(1),
        "short": d.min(1),
        "aspect": d.max(1) / d.min(1),
        "skew": np.zeros(len(p)),
    }


# ---------------------------------------------------------------- solver on any set of cell centers
class MeshSolver:
    def __init__(self, centers, area, factor=True):
        p = self.p = centers
        hull = ConvexHull(p)
        tri = hull.simplices.copy()
        flip = np.einsum("ij,ij->i", p[tri[:, 0]], np.cross(p[tri[:, 1]], p[tri[:, 2]])) < 0
        tri[flip] = tri[flip][:, ::-1]
        rows, cols, vals = [], [], []
        for k in range(3):
            i, j, o = tri[:, (k + 1) % 3], tri[:, (k + 2) % 3], tri[:, k]
            a, b = p[i] - p[o], p[j] - p[o]
            cot = np.einsum("ij,ij->i", a, b) / np.linalg.norm(np.cross(a, b), axis=1)
            w = 0.5 * cot
            rows += [i, j, i, j]
            cols += [j, i, i, j]
            vals += [w, w, -w, -w]
        n = len(p)
        self.K = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
        self.area = area
        self.A = (-self.K).tocsr()[1:, 1:].tocsc()  # symmetric positive definite, value 0 at cell 0
        self.lu = self.factorize() if factor else None
        self.G = self._gradient()

    def factorize(self):
        return splu(self.A, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.0, options={"SymmetricMode": True})

    def _gradient(self, k=9):
        p = self.p
        n = len(p)
        near = cKDTree(p).query(p, k)[1]
        helper = np.where(np.abs(p[:, 2:3]) < 0.9, [[0.0, 0.0, 1.0]], [[1.0, 0.0, 0.0]])
        e1 = unit(np.cross(helper, p))
        e2 = np.cross(p, e1)
        q = p[near]
        # azimuthal equidistant coordinates in the tangent plane
        x = np.einsum("nki,ni->nk", q, e1)
        y = np.einsum("nki,ni->nk", q, e2)
        r = np.hypot(x, y)
        scale = np.where(r > 0, arc(p[:, None, :], q) / np.where(r > 0, r, 1), 0)
        x, y = x * scale, y * scale
        h = np.sqrt((x**2 + y**2).max(1))[:, None]
        x, y = x / h, y / h
        V = np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], -1)
        w = 1 / (0.1 + x**2 + y**2)
        pinv = np.linalg.pinv(V * w[..., None]) * w[:, None, :]  # (n, 6, k)
        gx, gy = pinv[:, 1] / h, pinv[:, 2] / h
        rows = np.repeat(np.arange(n), k)
        out = []
        for c in range(3):
            values = (gx * e1[:, c : c + 1] + gy * e2[:, c : c + 1]).ravel()
            out.append(sp.csr_matrix((values, (rows, near.ravel())), shape=(n, n)))
        return out

    def rhs(self, rho):
        rho = rho - (rho * self.area).sum() / self.area.sum()
        return (-rho * self.area)[1:]

    def potential(self, rho):
        return np.concatenate([[0.0], self.lu.solve(self.rhs(rho))])

    def velocity(self, rho):
        phi = self.potential(rho)
        return np.stack([g @ phi for g in self.G], -1)


# ---------------------------------------------------------------- velocity at points of the cubed sphere
def ghost_matrix(n):
    """Cell values of the six faces (6 n^2) to six (n + 2) x (n + 2) arrays with one row of ghost cells around."""
    d = np.pi / 2 / n
    mids = -np.pi / 4 + (np.arange(n + 2) - 0.5) * d
    rows, cols, vals = [], [], []
    m = n + 2
    for f in range(6):
        a, b = np.meshgrid(mids, mids)
        ta, tb = np.tan(a), np.tan(b)
        normal, ua, ub = FACES[f]
        q = unit(normal + ta[..., None] * ua + tb[..., None] * ub)
        for j in range(m):
            for i in range(m):
                me = f * m * m + j * m + i
                outside_i, outside_j = i in (0, n + 1), j in (0, n + 1)
                if not outside_i and not outside_j:
                    rows.append(me)
                    cols.append(f * n * n + (j - 1) * n + (i - 1))
                    vals.append(1.0)
                    continue
                g, ga, gb = locate_face(q[j, i])
                u = (ga + np.pi / 4) / d - 0.5
                v = (gb + np.pi / 4) / d - 0.5
                u, v = np.clip(u, 0, n - 1), np.clip(v, 0, n - 1)
                i0, j0 = min(int(u), n - 2), min(int(v), n - 2)
                tu, tv = u - i0, v - j0
                for dj, wj in ((0, 1 - tv), (1, tv)):
                    for di, wi in ((0, 1 - tu), (1, tu)):
                        rows.append(me)
                        cols.append(g * n * n + (j0 + dj) * n + i0 + di)
                        vals.append(wi * wj)
    return sp.csr_matrix((vals, (rows, cols)), shape=(6 * m * m, 6 * n * n))


def locate_face(q):
    f = int(np.argmax([q @ FACES[k, 0] for k in range(6)]))
    w = q @ FACES[f, 0]
    return f, np.arctan(q @ FACES[f, 1] / w), np.arctan(q @ FACES[f, 2] / w)


@njit(cache=True)
def cubed_interpolate(points, ghost, faces):
    """Bilinear interpolation of 3-D vectors in face coordinates; *ghost* is (6, n + 2, n + 2, 3)."""
    n = ghost.shape[1] - 2
    d = np.pi / 2 / n
    out = np.empty((len(points), 3))
    for k in range(len(points)):
        x, y, z = points[k, 0], points[k, 1], points[k, 2]
        ax, ay, az = abs(x), abs(y), abs(z)
        if az >= ax and az >= ay:
            f = 4 if z > 0 else 5
        elif ax >= ay:
            f = 0 if x > 0 else 2
        else:
            f = 1 if y > 0 else 3
        w = x * faces[f, 0, 0] + y * faces[f, 0, 1] + z * faces[f, 0, 2]
        a = np.arctan((x * faces[f, 1, 0] + y * faces[f, 1, 1] + z * faces[f, 1, 2]) / w)
        b = np.arctan((x * faces[f, 2, 0] + y * faces[f, 2, 1] + z * faces[f, 2, 2]) / w)
        u = (a + np.pi / 4) / d + 0.5
        v = (b + np.pi / 4) / d + 0.5
        i = min(int(u), n)
        j = min(int(v), n)
        tu, tv = u - i, v - j
        for c in range(3):
            out[k, c] = (1 - tv) * ((1 - tu) * ghost[f, j, i, c] + tu * ghost[f, j, i + 1, c]) + tv * (
                (1 - tu) * ghost[f, j + 1, i, c] + tu * ghost[f, j + 1, i + 1, c]
            )
    return out


# ---------------------------------------------------------------- coverage of the cubed-sphere cells by rings
@njit(cache=True)
def clip_to_face(ring, frame):
    """Sutherland-Hodgman clipping of a ring of unit vectors against the four planes of a face, in homogeneous
    coordinates (w, a, b) of the face; returns the ring in face angles."""
    m = len(ring)
    size = 2 * m + 16
    src = np.empty((size, 3))
    dst = np.empty((size, 3))
    for i in range(m):
        for c in range(3):
            src[i, c] = ring[i, 0] * frame[c, 0] + ring[i, 1] * frame[c, 1] + ring[i, 2] * frame[c, 2]
    for axis, sign in ((1, 1.0), (1, -1.0), (2, 1.0), (2, -1.0)):
        o = 0
        for i in range(m):
            j = (i + 1) % m
            di = src[i, 0] - sign * src[i, axis]
            dj = src[j, 0] - sign * src[j, axis]
            if di >= 0:
                dst[o] = src[i]
                o += 1
            if (di >= 0) != (dj >= 0):
                t = di / (di - dj)
                for c in range(3):
                    dst[o, c] = src[i, c] + t * (src[j, c] - src[i, c])
                o += 1
        m = o
        if m == 0:
            break
        src[:m] = dst[:m]
    out = np.empty((m, 2))
    for i in range(m):
        out[i, 0] = np.arctan(src[i, 1] / src[i, 0])
        out[i, 1] = np.arctan(src[i, 2] / src[i, 0])
    return out


def fan_area(ring, apex):
    return float(solid_angle(apex[None, :], ring, np.roll(ring, -1, axis=0)).sum())


def cubed_coverage(rings, exterior, areas, n, kernel):
    """Fraction of every cell (6, n, n) covered by *rings* (unit vectors, not closed, region on their exterior or hole
    side by orientation); *areas* are the areas the rings enclose in steradians, in [0, 4 pi]."""
    d = np.pi / 2 / n
    cover = np.zeros((6, n, n))
    for ring, outer, area in zip(rings, exterior, areas, strict=True):
        for f in range(6):
            clipped = clip_to_face(ring, FACES[f])
            sign = 1.0 if outer else -1.0
            if len(clipped) < 3:
                # no boundary on the face: all of it is inside the ring or none. The fan area from the antipode of the
                # face center is off by 4 pi from the true area exactly when the face center is inside.
                inside = abs(fan_area(ring, -FACES[f, 0]) - area) > 2 * np.pi
                if inside:
                    cover[f] += sign
                continue
            u = (clipped[:, 0] + np.pi / 4) / d
            v = (clipped[:, 1] + np.pi / 4) / d
            u, v = np.append(u, u[0]), np.append(v, v[0])
            c0, r0 = max(int(np.floor(u.min())), 0), max(int(np.floor(v.min())), 0)
            c1, r1 = min(int(np.ceil(u.max())), n), min(int(np.ceil(v.max())), n)
            c1, r1 = max(c1, c0 + 1), max(r1, r0 + 1)
            starts = np.array([0, len(u)], dtype=np.int64)
            frac = kernel(u, v, starts, r1 - r0, c1 - c0, float(c0), float(r0), np.array([sign]))
            cover[f, r0:r1, c0:c1] += sign * frac[: r1 - r0, : c1 - c0]
    return cover
