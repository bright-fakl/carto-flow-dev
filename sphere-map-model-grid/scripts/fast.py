"""Faster field: points and edges in trees whose order is kept between steps, one interaction list per group of points, simple loops."""
import numpy as np
from numba import njit, prange
from model import build, near, TAU
@njit(fastmath=True, parallel=True, cache=True)
def moments2(P, ea, eb, w, lo, hi, left, dim):
    """monopole, first and second moments of w*dl per node, bottom up only for the radius; direct sums per node"""
    k = len(lo); C = np.zeros((k, 3)); rad = np.zeros(k); Q = np.zeros((k, 3, 10))
    for i in prange(k):
        a, b = lo[i], hi[i]; c0 = c1 = c2 = 0.
        for e in range(a, b):
            p, q = ea[e], eb[e]; c0 += P[p, 0] + P[q, 0]; c1 += P[p, 1] + P[q, 1]; c2 += P[p, 2] + P[q, 2]
        n = 2. * (b - a); c0 /= n; c1 /= n; c2 /= n; r = 0.; M = np.zeros((3, 10))
        for e in range(a, b):
            p, q = ea[e], eb[e]
            dx, dy, dz = P[q, 0] - P[p, 0], P[q, 1] - P[p, 1], P[q, 2] - P[p, 2]
            x, y, z = .5 * (P[q, 0] + P[p, 0]) - c0, .5 * (P[q, 1] + P[p, 1]) - c1, .5 * (P[q, 2] + P[p, 2]) - c2
            r = max(r, np.sqrt(x*x + y*y + z*z) + .5 * np.sqrt(dx*dx + dy*dy + dz*dz))
            xx, yy, zz, xy, xz, yz = x*x + dx*dx/12, y*y + dy*dy/12, z*z + dz*dz/12, x*y + dx*dy/12, x*z + dx*dz/12, y*z + dy*dz/12
            for j in range(3):
                f = w[e] * (dx if j == 0 else dy if j == 1 else dz)
                M[j, 0] += f; M[j, 1] += f*x; M[j, 2] += f*y; M[j, 3] += f*z; M[j, 4] += f*xx; M[j, 5] += f*yy; M[j, 6] += f*zz; M[j, 7] += f*xy; M[j, 8] += f*xz; M[j, 9] += f*yz
        C[i, 0], C[i, 1], C[i, 2] = c0, c1, c2; rad[i] = r; Q[i] = M
    return C, rad, Q
@njit(fastmath=True, cache=True, inline="always")
def vlog(b, bi, l, n):
    """half the natural log of b[:n] (float32), written so that the compiler can vectorize it; error below 1e-6"""
    for i in range(n):
        k = bi[i]; e = (k - 0x3f3504f3) >> 23; bi[i] = k - (e << 23); l[i] = e
    for i in range(n):
        f = (b[i] - np.float32(1)) / (b[i] + np.float32(1)); g = f * f
        l[i] = np.float32(.34657359) * l[i] + f * (np.float32(1) + g * (np.float32(.33333333) + g * (np.float32(.2) + g * (np.float32(.14285714) + g * np.float32(.11111111)))))
@njit(fastmath=True, parallel=True, cache=True)
def field(X, tl, th, P, ea, eb, w, lo, hi, left, C, rad, Q, theta, sphere, eps2):
    """X sorted so that X[tl:th] are the groups"""
    ne = len(ea); n = len(X); out = np.empty((n, 3)); mx = np.empty(ne); my = np.empty(ne); mz = np.empty(ne); fx = np.empty(ne); fy = np.empty(ne); fz = np.empty(ne); L2 = np.empty(ne)
    for e in prange(ne):
        p, q = ea[e], eb[e]; mx[e], my[e], mz[e] = .5*(P[p, 0]+P[q, 0]), .5*(P[p, 1]+P[q, 1]), .5*(P[p, 2]+P[q, 2])
        a, b, c = P[q, 0]-P[p, 0], P[q, 1]-P[p, 1], P[q, 2]-P[p, 2]; fx[e], fy[e], fz[e] = w[e]*a, w[e]*b, w[e]*c; L2[e] = 16*(a*a+b*b+c*c)
    cnt = np.zeros(len(tl), np.int64); cnf = np.zeros(len(tl), np.int64)
    for g in prange(len(tl)):
        a, b = tl[g], th[g]; m = b - a; c0 = X[a:b, 0].mean(); c1 = X[a:b, 1].mean(); c2 = X[a:b, 2].mean(); r = 0.
        for i in range(a, b): r = max(r, (X[i, 0]-c0)**2 + (X[i, 1]-c1)**2 + (X[i, 2]-c2)**2)
        r = np.sqrt(r); s = np.zeros((3, m)); tx = X[a:b, 0].copy(); ty = X[a:b, 1].copy(); tz = X[a:b, 2].copy(); nb = max(m, 64); buf = np.empty(nb, np.float32); bi = buf.view(np.int32); lg = np.empty(nb, np.float32)
        st = np.empty(128, np.int64); st[0] = 0; top = 1
        while top:
            top -= 1; k = st[top]; dx, dy, dz = c0-C[k, 0], c1-C[k, 1], c2-C[k, 2]; d = np.sqrt(dx*dx+dy*dy+dz*dz)
            if rad[k] + .5 * r < theta * (d - .5 * r):
                M = Q[k]; k0, k1, k2 = C[k, 0], C[k, 1], C[k, 2]; cnf[g] += 1
                for i in range(m): buf[i] = (tx[i]-k0)**2+(ty[i]-k1)**2+(tz[i]-k2)**2+eps2
                vlog(buf, bi, lg, m)
                for i in range(m):
                    x, y, z = tx[i]-k0, ty[i]-k1, tz[i]-k2; r2 = x*x+y*y+z*z+eps2; l = lg[i]; i2 = 1/r2
                    u, v, q = x*i2, y*i2, z*i2; h = .5*i2; a4, a5, a6, a7, a8, a9 = h-u*u, h-v*v, h-q*q, -2*u*v, -2*u*q, -2*v*q
                    s[0, i] += M[0, 0]*l-u*M[0, 1]-v*M[0, 2]-q*M[0, 3]+a4*M[0, 4]+a5*M[0, 5]+a6*M[0, 6]+a7*M[0, 7]+a8*M[0, 8]+a9*M[0, 9]
                    s[1, i] += M[1, 0]*l-u*M[1, 1]-v*M[1, 2]-q*M[1, 3]+a4*M[1, 4]+a5*M[1, 5]+a6*M[1, 6]+a7*M[1, 7]+a8*M[1, 8]+a9*M[1, 9]
                    s[2, i] += M[2, 0]*l-u*M[2, 1]-v*M[2, 2]-q*M[2, 3]+a4*M[2, 4]+a5*M[2, 5]+a6*M[2, 6]+a7*M[2, 7]+a8*M[2, 8]+a9*M[2, 9]
            elif left[k] >= 0: st[top] = left[k]; st[top+1] = left[k]+1; top += 2
            else:
                l0, h0 = lo[k], hi[k]; cnt[g] += h0-l0
                for i in range(m):
                    x, y, z = tx[i], ty[i], tz[i]; s0 = s1 = s2 = 0.; close = 0
                    ex, ey, ez, eL = mx[l0:h0], my[l0:h0], mz[l0:h0], L2[l0:h0]; gx, gy, gz = fx[l0:h0], fy[l0:h0], fz[l0:h0]; ln = h0-l0
                    for e in range(ln):
                        r2 = (x-ex[e])**2+(y-ey[e])**2+(z-ez[e])**2+eps2; ok = r2 > eL[e]; close += 0 if ok else 1; buf[e] = r2 if ok else 1.
                    vlog(buf, bi, lg, ln)
                    for e in range(ln):
                        s0 += lg[e]*gx[e]; s1 += lg[e]*gy[e]; s2 += lg[e]*gz[e]
                    if close:
                        for e in range(l0, h0):
                            r2 = (x-mx[e])**2+(y-my[e])**2+(z-mz[e])**2+eps2
                            if r2 <= L2[e]:
                                p, q = ea[e], eb[e]; l = near(x-mx[e], y-my[e], z-mz[e], P[q, 0]-P[p, 0], P[q, 1]-P[p, 1], P[q, 2]-P[p, 2], L2[e]/16, r2)
                                s0 += l*fx[e]; s1 += l*fy[e]; s2 += l*fz[e]
                    s[0, i] += s0; s[1, i] += s1; s[2, i] += s2
        for i in range(m):
            x, y, z = tx[i], ty[i], tz[i]
            if sphere: out[a+i, 0] = (y*s[2, i]-z*s[1, i])/TAU; out[a+i, 1] = (z*s[0, i]-x*s[2, i])/TAU; out[a+i, 2] = (x*s[1, i]-y*s[0, i])/TAU
            else: out[a+i, 0] = -s[1, i]/TAU; out[a+i, 1] = s[0, i]/TAU; out[a+i, 2] = 0.
    return out, cnt.mean(), cnf.mean()
class Field:
    def __init__(s, X, nb, ea, eb, sphere, theta=.6, leaf=16, tleaf=24):
        """X[:nb] are border points, the rest are passengers"""
        s.sphere, s.theta = sphere, theta; s.eo, s.lo, s.hi, s.left = build(.5*(X[ea]+X[eb]), leaf); s.ea, s.eb = ea[s.eo], eb[s.eo]
        s.to, tl, th, tleft = build(X, tleaf); k = tleft < 0; s.tl, s.th = tl[k], th[k]
    def __call__(s, X, w):
        w = w[s.eo]; C, rad, Q = moments2(X, s.ea, s.eb, w, s.lo, s.hi, s.left, 3); o, s.near, s.far = field(X[s.to], s.tl, s.th, X, s.ea, s.eb, w, s.lo, s.hi, s.left, C, rad, Q, s.theta, s.sphere, 0.)
        V = np.empty_like(o); V[s.to] = o; return V
