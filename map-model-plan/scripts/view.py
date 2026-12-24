"""The other special place: a view cuts the sphere open. One closing rule for a map edge and for a horizon."""
import numpy as np, shapely
from model import *
def rings(m, P, r):
    k = np.flatnonzero(m.reg == r); out = {}
    for e in k: out.setdefault(m.a[e], []).append(e)
    done = []
    while out:
        s = next(iter(out)); seq = [s]; v = s
        while True:
            e = out[v].pop();
            if not out[v]: del out[v]
            v = m.b[e]
            if v == s: break
            seq.append(v)
        done.append(P[np.array(seq)])
    return done
def close(frags, whole, frame, start, end, total):
    """walk counterclockwise along the frame from the end of a fragment to the next start (region on the left)"""
    res = list(whole)
    st = np.array([start(f) for f in frags]); en = np.array([end(f) for f in frags]); left = set(range(len(frags)))
    while left:
        i0 = i = left.pop(); ring = [frags[i]]
        while True:
            g = (st - en[i]) % total; free = np.array(sorted(left | {i0})); j = int(free[np.argmin(g[free])]); ring.append(frame(en[i], g[j]))
            if j == i0: break
            left.discard(j); ring.append(frags[j]); i = j
        res.append(np.vstack(ring))
    return res
def polygons(rs):
    rs = [r for r in rs if len(r) > 2]; pol = [shapely.Polygon(r) for r in rs]
    sg = np.array([.5 * np.sum(r[:, 0] * np.roll(r[:, 1], -1) - r[:, 1] * np.roll(r[:, 0], -1)) for r in rs])
    g = shapely.unary_union([shapely.make_valid(p) for p, s in zip(pol, sg) if s > 0]); h = [shapely.make_valid(p) for p, s in zip(pol, sg) if s < 0]
    return shapely.difference(g, shapely.unary_union(h)) if h else g
def lonlat_view(m, P=None, lon0=0., step=.5):
    """regions as lon/lat polygons (longitude relative to lon0), cut at lon0+180"""
    P = m.points if P is None else P; c, s = np.cos(np.radians(-lon0)), np.sin(np.radians(-lon0)); P = P @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T
    out = []; AR = m.areas(P)
    def frame(e, g):  # perimeter: 0 at (180,-90) up to 180, top 360 long, west down 180, bottom 360 = 1080
        cor = [q for q in (0, 180, 540, 720, 1080, 1260, 1620, 1800) if e < q < e + g]
        return np.array([pos(q % 1080) for q in cor]).reshape(-1, 2)
    def pos(q): return (180, q - 90) if q <= 180 else (180 - (q - 180), 90) if q <= 540 else (-180, 90 - (q - 540)) if q <= 720 else (-180 + (q - 720), -90)
    def par(p): return p[1] + 90 if p[0] > 0 else 540 + (90 - p[1])
    for r in range(m.n):
        whole, frags = [], []
        for q in rings(m, P, r):
            nx = np.roll(q, -1, 0); ll = unit_to_lonlat(q); y0, y1 = q[:, 1], nx[:, 1]
            t = np.where((y0 >= 0) != (y1 >= 0), y0 / np.where(y0 == y1, 1, y0 - y1), np.nan); X = q + np.nan_to_num(t)[:, None] * (nx - q)
            cut = np.flatnonzero(~np.isnan(t) & (X[:, 0] < 0))
            if not len(cut): whole.append(ll); continue
            xp = unit_to_lonlat(X[cut] / np.linalg.norm(X[cut], axis=1)[:, None])
            for k in range(len(cut)):
                i, j = cut[k], cut[(k + 1) % len(cut)]; idx = np.arange(i + 1, j + 1 + (len(q) if j <= i else 0)) % len(q)
                east0 = y1[i] >= 0; f = np.vstack([[180 if east0 else -180, xp[k, 1]], ll[idx], [180 if y0[j] >= 0 else -180, xp[(k + 1) % len(cut), 1]]]); frags.append(f)
        rs = close(frags, whole, frame, lambda f: par(f[0]), lambda f: par(f[-1]), 1080) if frags else whole
        if not frags and AR[r] > 6.3 and sum(.5 * np.sum(f[:, 0] * np.roll(f[:, 1], -1) - f[:, 1] * np.roll(f[:, 0], -1)) for f in rs) < 0: rs = rs + [np.array([[-180, -90], [180, -90], [180, 90], [-180, 90.]])]
        out.append(polygons(rs))
    return out
def globe_view(m, P, lon, lat):
    """orthographic: the same closing rule with the horizon as frame"""
    c = lonlat_to_unit(np.array([[lon, lat]], float))[0]; a = np.radians(lon); e = np.array([-np.sin(a), np.cos(a), 0.]); n = np.cross(c, e); Q = P @ np.stack([e, n, c]).T; out = []
    def frame(a, g): k = max(int(g / .05), 2); u = a + g * np.arange(1, k) / k; return np.column_stack([np.cos(u), np.sin(u)])
    ang = lambda p: np.arctan2(p[1], p[0]) % TAU
    for r in range(m.n):
        whole, frags = [], []
        for q in rings(m, Q, r):
            z = q[:, 2]; nx = np.roll(q, -1, 0); vis = z > 0
            if vis.all(): whole.append(q[:, :2]); continue
            if not vis.any(): continue
            X = q + (z / np.where(z == nx[:, 2], 1, z - nx[:, 2]))[:, None] * (nx - q); X /= np.maximum(np.linalg.norm(X[:, :2], axis=1), 1e-300)[:, None]
            ins = np.flatnonzero(~vis & np.roll(vis, -1))
            for i in ins:
                j = i + 1
                while vis[(j + 1) % len(q)]: j += 1
                frags.append(np.vstack([X[i, :2], q[np.arange(i + 1, j + 1) % len(q), :2], X[j % len(q), :2]]))
        rs = close(frags, whole, frame, lambda f: ang(f[0]), lambda f: ang(f[-1]), TAU) if frags else whole
        out.append(polygons(rs) if rs else shapely.Polygon())
    return out
