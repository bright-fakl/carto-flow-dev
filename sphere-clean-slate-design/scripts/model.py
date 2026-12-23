"""Prototype of the clean-slate model: one map on a surface (plane or sphere), a gridless flow, a view."""
import numpy as np, shapely, pyproj, geopandas as gpd
from numba import njit, prange

E2 = pyproj.Geod(ellps="WGS84").es
R = 6371007.1809  # authalic radius of WGS 84, m
_e = np.sqrt(E2)
def _q(s): return (1 - E2) * (s / (1 - E2 * s * s) + np.arctanh(_e * s) / _e)
_qp = _q(1.0)

def lonlat_to_unit(ll):
    lon, lat = np.radians(ll[:, 0]), np.radians(ll[:, 1])
    s = np.clip(_q(np.sin(lat)) / _qp, -1, 1)
    c = np.sqrt((1 - s) * (1 + s))
    c[np.abs(ll[:, 1]) >= 90] = 0.0
    return np.column_stack([c * np.cos(lon), c * np.sin(lon), s])

def unit_to_lonlat(p):
    beta = np.arctan2(p[:, 2], np.hypot(p[:, 0], p[:, 1])); target = np.sin(beta) * _qp
    phi = beta.copy()
    for _ in range(6):
        s = np.sin(phi); c = np.maximum(np.cos(phi), 1e-12)
        phi += np.clip((1 - E2 * s * s) ** 2 / (2 * (1 - E2) * c) * (target - _q(s)), -.01, .01)
    return np.column_stack([np.degrees(np.arctan2(p[:, 1], p[:, 0])), np.degrees(phi)])

class Map:
    """points (n, 2) or (n, 3); directed edges a -> b with the region on the left."""
    def __init__(s, sphere, points, a, b, reg, n):
        s.sphere, s.points, s.a, s.b, s.reg, s.n = sphere, points, a, b, reg, n
        lo, hi = np.minimum(a, b), np.maximum(a, b); sg = np.where(a < b, 1., -1.)
        key = lo * len(points) + hi
        u, inv = np.unique(key, return_inverse=True)
        s.lo, s.hi, s.inv, s.sg, s.ne = u // len(points), u % len(points), inv, sg, len(u)
    def areas(s, P=None):
        P = s.points if P is None else P
        ref = np.zeros((s.n, P.shape[1])); L = np.bincount(s.reg, minlength=s.n)
        for k in range(P.shape[1]): ref[:, k] = np.bincount(s.reg, P[s.a, k], s.n) / L
        if s.sphere: ref /= np.linalg.norm(ref, axis=1)[:, None]
        r = ref[s.reg]; A, B = P[s.a], P[s.b]; u, v = A - r, B - r
        if not s.sphere: t = .5 * (u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0])
        else:
            trip = np.einsum("ij,ij->i", r, np.cross(u, v))
            t = 2 * np.arctan2(trip, 1 + np.einsum("ij,ij->i", r, A) + np.einsum("ij,ij->i", A, B) + np.einsum("ij,ij->i", B, r))
        return np.bincount(s.reg, t, s.n)
    def jumps(s, d): return np.bincount(s.inv, s.sg * d[s.reg], s.ne)

def read(gdf, sphere, snap=None):
    """Read polygons; edges along longitude 180 and the poles cancel by themselves."""
    g = shapely.orient_polygons(np.asarray(gdf.geometry))
    parts, pi = shapely.get_parts(g, return_index=True); rings, ri = shapely.get_rings(parts, return_index=True)
    xy, ci = shapely.get_coordinates(rings, return_index=True)
    if sphere:
        ll = xy if gdf.crs.is_geographic else np.column_stack(pyproj.Transformer.from_crs(gdf.crs, 4326, always_xy=True).transform(*xy.T))
        P = lonlat_to_unit(ll)
    else: P = xy.copy()
    tol = snap or (1e-9 if sphere else 1e-9 * np.ptp(xy))
    _, first, idx = np.unique(np.round(P / tol).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    P = P[first]; idx = idx.ravel()
    ok = ci[1:] == ci[:-1]; a, b, reg = idx[:-1][ok], idx[1:][ok], pi[ri[ci[:-1][ok]]]
    k = a != b; a, b, reg = a[k], b[k], reg[k]
    # chain cancellation: an edge walked both ways by one region is not a border
    n = len(P); K = reg.astype(np.int64) * n * n
    f, r = K + a * n + b, K + b * n + a
    keep = ~np.isin(f, r); a, b, reg = a[keep], b[keep], reg[keep]
    used = np.unique(np.r_[a, b]); new = np.full(n, -1); new[used] = np.arange(len(used))
    m = Map(sphere, P[used], new[a], new[b], reg, len(gdf)); m.n_input = len(xy); m.n_cancel = int((~keep).sum())
    return m

TAU = 2 * np.pi
@njit(fastmath=True, parallel=True, cache=True)
def direct(X, A, B, w, sphere):
    """v(x) = n(x) x sum_e w_e int_e ln|x-y|/(2 pi) dy, the same for both surfaces (z = 0 in the plane)."""
    n, m = len(X), len(A); out = np.empty((n, 3))
    M = .5 * (A + B); D = B - A; L2 = D[:, 0]**2 + D[:, 1]**2 + D[:, 2]**2
    for i in prange(n):
        x, y, z = X[i]; s0 = s1 = s2 = 0.
        for e in range(m):
            dx, dy, dz = x - M[e, 0], y - M[e, 1], z - M[e, 2]
            r2 = dx * dx + dy * dy + dz * dz
            if r2 > 16 * L2[e]: g = .5 * np.log(r2)
            else: g = near(dx, dy, dz, D[e, 0], D[e, 1], D[e, 2], L2[e], r2)
            g *= w[e]; s0 += g * D[e, 0]; s1 += g * D[e, 1]; s2 += g * D[e, 2]
        if sphere: out[i] = (y * s2 - z * s1) / TAU, (z * s0 - x * s2) / TAU, (x * s1 - y * s0) / TAU
        else: out[i] = -s1 / TAU, s0 / TAU, 0.
    return out

@njit(fastmath=True, cache=True)
def near(dx, dy, dz, ex, ey, ez, L2, r2):
    """mean of ln|x-y| over a segment, closed form."""
    if L2 == 0: return 0.
    L = np.sqrt(L2); s = (dx * ex + dy * ey + dz * ez) / L; h2 = max(r2 - s * s, 0.)
    u, v = -.5 * L - s, .5 * L - s; h = np.sqrt(h2); t = -L
    a, b = v * v + h2, u * u + h2
    if a > 0: t += .5 * v * np.log(a)
    if b > 0: t -= .5 * u * np.log(b)
    if h > 1e-14 * L: t += h * (np.arctan(v / h) - np.arctan(u / h))
    return t / L

# ---- treecode -------------------------------------------------------------
@njit(cache=True)
def build(M, leaf):
    n = len(M); order = np.arange(n); lo = [0]; hi = [n]; left = [-1]; i = 0
    while i < len(lo):
        a, b = lo[i], hi[i]
        if b - a > leaf:
            P = M[order[a:b]]; ext = np.array([P[:, k].max() - P[:, k].min() for k in range(3)])
            o = np.argsort(P[:, np.argmax(ext)]); order[a:b] = order[a:b][o]; mid = (a + b) // 2
            left[i] = len(lo); lo += [a, mid]; hi += [mid, b]; left += [-1, -1]
        i += 1
    return order, np.array(lo), np.array(hi), np.array(left)

@njit(parallel=True, fastmath=True, cache=True)
def moments(A, B, w, lo, hi):
    k = len(lo); C = np.zeros((k, 3)); rad = np.zeros(k); Q = np.zeros((k, 3, 10))
    for i in prange(k):
        a, b = lo[i], hi[i]; c = np.zeros(3)
        for e in range(a, b):
            for q in range(3): c[q] += A[e, q] + B[e, q]
        c /= 2 * (b - a); r = 0.
        for e in range(a, b):
            m0, m1, m2 = [.5 * (A[e, q] + B[e, q]) - c[q] for q in range(3)]
            h = .5 * np.sqrt(((A[e] - B[e])**2).sum()); r = max(r, np.sqrt(m0*m0+m1*m1+m2*m2) + h)
            for q in range(3):
                f = w[e] * (B[e, q] - A[e, q])
                d0, d1, d2 = [(B[e, p] - A[e, p]) for p in range(3)]
                Q[i, q, 0] += f; Q[i, q, 1] += f*m0; Q[i, q, 2] += f*m1; Q[i, q, 3] += f*m2
                Q[i, q, 4] += f*(m0*m0+d0*d0/12); Q[i, q, 5] += f*(m1*m1+d1*d1/12); Q[i, q, 6] += f*(m2*m2+d2*d2/12)
                Q[i, q, 7] += f*(m0*m1+d0*d1/12); Q[i, q, 8] += f*(m0*m2+d0*d2/12); Q[i, q, 9] += f*(m1*m2+d1*d2/12)
        C[i] = c; rad[i] = r
    return C, rad, Q

@njit(parallel=True, fastmath=True, cache=True)
def walk(X, A, B, w, lo, hi, left, C, rad, Q, theta, sphere):
    n = len(X); out = np.empty((n, 3)); D = B - A; M = .5 * (A + B); L2 = (D[:, 0]**2 + D[:, 1]**2 + D[:, 2]**2)
    for i in prange(n):
        x, y, z = X[i]; s = np.zeros(3); st = np.empty(128, np.int64); st[0] = 0; top = 1
        while top:
            top -= 1; k = st[top]
            dx, dy, dz = x - C[k, 0], y - C[k, 1], z - C[k, 2]; r2 = dx*dx + dy*dy + dz*dz
            if rad[k]**2 < theta * theta * r2:
                g = .5 * np.log(r2); i2 = 1 / r2; i4 = i2 * i2
                for q in range(3):
                    m = Q[k, q]
                    s[q] += (m[0]*g - (dx*m[1] + dy*m[2] + dz*m[3])*i2 + .5*(m[4]+m[5]+m[6])*i2
                        - (dx*dx*m[4] + dy*dy*m[5] + dz*dz*m[6] + 2*(dx*dy*m[7] + dx*dz*m[8] + dy*dz*m[9]))*i4)
            elif left[k] >= 0: st[top] = left[k]; st[top+1] = left[k] + 1; top += 2
            else:
                for e in range(lo[k], hi[k]):
                    ex, ey, ez = x - M[e, 0], y - M[e, 1], z - M[e, 2]; q2 = ex*ex + ey*ey + ez*ez
                    if q2 > 16 * L2[e]: g = .5 * np.log(q2)
                    else: g = near(ex, ey, ez, D[e, 0], D[e, 1], D[e, 2], L2[e], q2)
                    g *= w[e]; s[0] += g*D[e, 0]; s[1] += g*D[e, 1]; s[2] += g*D[e, 2]
        if sphere: out[i] = (y*s[2] - z*s[1])/TAU, (z*s[0] - x*s[2])/TAU, (x*s[1] - y*s[0])/TAU
        else: out[i] = -s[1]/TAU, s[0]/TAU, 0.
    return out

def tree_velocity(X, A, B, w, sphere, theta=.5, leaf=24, tree=None):
    order, lo, hi, left = tree or build(.5 * (A + B), leaf)
    A, B, w = A[order], B[order], w[order]
    return walk(X, A, B, w, lo, hi, left, *moments(A, B, w, lo, hi), theta, sphere)

def flow(m, values, tol=1e-3, dmax=.3, maxstep=80, passengers=None, theta=.5, use_tree=True, floor=1e-3, keep=False):
    """Every region is given the divergence ln(target/area): all areas arrive together."""
    P3 = lambda p: p if m.sphere else np.column_stack([p, np.zeros(len(p))])
    X = P3(m.points); scale = 1. if m.sphere else np.ptp(X[:, :2]); X = X / scale; X0 = X.copy(); nb = len(X)
    if passengers is not None: X = np.vstack([X, P3(passengers) / scale])
    dim = m.points.shape[1]; A0 = m.areas(X[:nb, :dim]); v = np.asarray(values, float); T = v / v.sum() * A0.sum()
    T = np.maximum(T, floor * T.mean()); hist = []; states = [X[:nb, :dim].copy()]
    for it in range(maxstep):
        A = m.areas(X[:nb, :dim]); err = np.abs(A / T - 1); hist.append((err.mean(), err.max()))
        if err.max() < tol: break
        e = np.log(T / np.maximum(A, 1e-3 * T)); w = m.jumps(np.clip(e, -dmax, dmax)); k = w != 0
        def vel(Y):
            a, b = Y[m.lo[k]], Y[m.hi[k]]
            return tree_velocity(Y, a, b, w[k], m.sphere, theta) if use_tree else direct(Y, a, b, w[k], m.sphere)
        def ret(Y): return Y / np.linalg.norm(Y, axis=1)[:, None] if m.sphere else Y
        k1 = vel(X); X = ret(X + vel(ret(X + .5 * k1)))
        if keep: states.append(X[:nb, :dim].copy())
    return X[:, :dim] * scale, np.array(hist), [s * scale for s in states]
