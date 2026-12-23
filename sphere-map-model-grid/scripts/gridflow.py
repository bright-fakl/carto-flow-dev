"""The map model (points and directed borders) with the grid solver of the library, on the plane and on the sphere."""
import time, numpy as np
from numba import njit
from model import *
from carto_flow import MorphOptions
from carto_flow.flow_cartogram.velocity import VelocityComputerFFTW
from carto_flow.flow_cartogram._sphere import SphereVelocityComputer, sphere_grid
from carto_flow.flow_cartogram.sphere_rings import _interpolate
from carto_flow.flow_cartogram.displacement import displace_coords_numba, max_abs_velocity
from carto_flow.flow_cartogram.stepsize import StepController, DEAD_BAND_FRACTION
from carto_flow.flow_cartogram.stall import StallMonitor, cycle_length, region_size
from carto_flow.flow_cartogram.errors import compute_error_metrics, floor_areas, lagging_error
from carto_flow.flow_cartogram.recompute import score_rose, should_recompute
from carto_flow.geo_utils.plane import RADIUS as RE

@njit(cache=True)
def _piece(acc, u0, v0, u1, v1, w, col):
    """one straight piece inside column col: w times the part of every cell above the piece"""
    ny = acc.shape[0] - 1; du = (u1 - u0) * w
    if du == 0.: return
    v0 = min(max(v0, 0.), float(ny)); v1 = min(max(v1, 0.), float(ny))
    lo, hi = (v0, v1) if v0 <= v1 else (v1, v0); r = min(int(lo), ny - 1); last = min(int(hi), ny - 1)
    if r == last:
        t = .5 * (lo + hi) - r; acc[r, col] += du * (1. - t); acc[r + 1, col] += du * t; return
    s = du / (hi - lo)
    while r <= last:
        a = max(lo, float(r)); b = min(hi, r + 1.); f = s * (b - a); t = .5 * (a + b) - r
        acc[r, col] += f * (1. - t); acc[r + 1, col] += f * t; r += 1
@njit(cache=True)
def _circle(lam, m0, m1, m2, d, dy):
    """row at which the great circle with normal m passes longitude lam, heading east if d > 0"""
    return (np.arctan2(-(m0 * np.cos(lam) + m1 * np.sin(lam)) * (1. if d > 0 else -1.), abs(m2)) + .5 * np.pi) / dy
@njit(cache=True)
def raster(P, a, b, w, nx, ny, x0, y0, dx, dy, sphere, base, great):
    """density on the grid from the jumps w (left minus right) across the borders; accumulated from the bottom row up.
    This function is the only place that knows longitude 180 and the poles."""
    acc = np.zeros((ny + 1, nx)); pi = np.pi
    for e in range(len(a)):
        if w[e] == 0.: continue
        p, q = P[a[e]], P[b[e]]
        if not sphere:
            u0, v0, u1, v1 = (p[0] - x0) / dx, (p[1] - y0) / dy, (q[0] - x0) / dx, (q[1] - y0) / dy; m0 = m1 = m2 = d = 0.; curved = False
        else:
            cp, cq = np.hypot(p[0], p[1]), np.hypot(q[0], q[1])
            l0 = np.arctan2(p[1], p[0]) if cp > 1e-12 else 0.; l1 = np.arctan2(q[1], q[0]) if cq > 1e-12 else 0.   # a pole gets longitude 0
            v0, v1 = (np.arctan2(p[2], cp) + .5 * pi) / dy, (np.arctan2(q[2], cq) + .5 * pi) / dy
            d = (l1 - l0 + pi) % (2 * pi) - pi; u0 = (l0 + pi) / dx; u1 = u0 + d / dx; curved = False
            if cp <= 1e-12 or cq <= 1e-12:   # along the pole to the meridian of the other point
                v0 = v1 = 0. if p[2] + q[2] < 0 else float(ny)
            elif great:
                s0, s1, s2, t0, t1, t2 = q[0] - p[0], q[1] - p[1], q[2] - p[2], .5 * (p[0] + q[0]), .5 * (p[1] + q[1]), .5 * (p[2] + q[2])
                m0, m1, m2 = t1 * s2 - t2 * s1, t2 * s0 - t0 * s2, t0 * s1 - t1 * s0; curved = True
        n = int(np.floor(u0))
        if n == int(np.floor(u1)): _piece(acc, u0, v0, u1, v1, w[e], n % nx if sphere else min(max(n, 0), nx - 1)); continue
        step = 1 if u1 > u0 else -1; ua, va, c = u0, v0, n
        while True:
            end = float(c + 1 if step > 0 else c); done = end >= u1 if step > 0 else end <= u1
            if done: ub, vb = u1, v1
            else:
                ub = end
                if curved: vb = v0 if abs(ub - u0) < 1e-9 else _circle(ub * dx - pi, m0, m1, m2, d, dy)
                else: vb = v0 + (ub - u0) / (u1 - u0) * (v1 - v0)
            k = min(int(abs(vb - va)), 64) if curved else 0   # a steep great circle is followed in smaller parts
            if k > 1 and abs(ub - ua) > 1e-9:
                ur, vr = ua, va
                for h in range(1, k + 1):
                    us = ua + h * (ub - ua) / k; vs = vb if h == k else _circle(us * dx - pi, m0, m1, m2, d, dy); _piece(acc, ur, vr, us, vs, w[e], c % nx); ur, vr = us, vs
            else: _piece(acc, ua, va, ub, vb, w[e], c % nx if sphere else min(max(c, 0), nx - 1))
            if done: break
            ua, va = ub, vb; c += step
    out = np.empty((ny, nx))
    for j in range(nx):
        run = base
        for i in range(ny): run += acc[i, j]; out[i, j] = run
    return out
@njit(cache=True, fastmath=True)
def move_sphere(P, ve, vn, trig, dt):
    O = np.empty_like(P)
    for i in range(len(P)):
        x, y, z = P[i]; v0, v1, v2 = _interpolate(np.arctan2(y, x) if abs(z) < 1. else 0., np.arcsin(min(max(z, -1.), 1.)), ve, vn, trig)
        x += dt * v0 / RE; y += dt * v1 / RE; z += dt * v2 / RE; r = 1 / np.sqrt(x * x + y * y + z * z); O[i, 0], O[i, 1], O[i, 2] = x * r, y * r, z * r
    return O
class Surface:
    """grid, solver and steps of one surface"""
    def __init__(s, sphere, grid, o):
        s.sphere, s.g = sphere, grid; s.solver = SphereVelocityComputer(grid, threads=1) if sphere else VelocityComputerFFTW(grid, Dx=o.Dx, Dy=o.Dy, threads=1)
        s.geo = (0., 0., 2 * np.pi / grid.sx, np.pi / grid.sy) if sphere else (grid.x_coords[0] - .5 * grid.dx, grid.y_coords[0] - .5 * grid.dy, grid.dx, grid.dy)
    def density(s, m, P, rho, mean, great=True):
        return raster(P, m.lo, m.hi, m.jump(rho - mean), s.g.sx, s.g.sy, *s.geo, s.sphere, mean, great)
    def step(s, P, V, dt):
        if s.sphere: return move_sphere(P, *V, s.solver.trig, dt)
        return displace_coords_numba(P, s.g.x_coords, s.g.y_coords, *V, dt, s.g.dx, s.g.dy, use_parallel=False)
def flow(m, values, grid, options=None, passengers=None, repair=False, great=True, hook=None, rhomod=None, total=None, prof=None, cap=.5):
    """the loop of the library (steps, stopping, stall rule, best state) on the points of the model"""
    from overlap_measures import crossing_pairs
    from repair import grow
    o = options or MorphOptions(); s = Surface(m.sphere, grid, o); unit = RE**2 if m.sphere else 1.; v = np.asarray(values, float); m0 = m
    P0 = m.points; X = P0.copy(); nb = len(X); Z = passengers; A = m.areas(X) * unit; T = v / v.sum() * (A.sum() if total is None else total * unit); mean = v.sum() / T.sum(); fl = floor_areas(T, o.error_floor)
    J = m.jump_matrix(); m.jump = lambda d: J @ d
    lm, lx = np.log2(1 + o.mean_tol), np.log2(1 + o.max_tol); er = compute_error_metrics(A, T, eps=fl); ctl = StepController(cycle_length(o.recompute_every), max(er.mean_log_error / lm, er.max_log_error / lx), DEAD_BAND_FRACTION * lx, enabled=o.adaptive_dt)
    stall = StallMonitor(o.stall_patience, o.stall_min_efficiency, cycle_length(o.recompute_every)); size = region_size(T); best = (np.inf,); rec = []; since = 0; rose = False; prev = np.inf; status = "completed"; log = []; t = dict(density=0., solve=0., move=0., areas=0., repair=0.); clock = time.perf_counter
    def fix():
        nonlocal m, P0, X, J
        c = crossing_pairs(m, X); first = len(c); keep = (len(c), m, P0, X); bad = 0
        while len(c) and len(X) < (1 + cap) * nb:
            e = np.unique(c); e = e[np.linalg.norm(P0[m.lo[e]] - P0[m.hi[e]], axis=1) > 1e-7 * (1 if m.sphere else np.ptp(P0))]
            if not len(e): break
            m, P0 = grow(m, e, P0); Y = P0[len(X):]
            for V, dts in rec:
                for d in dts: Y = s.step(Y, V, d)
            X = np.vstack([X, Y]); c = crossing_pairs(m, X)
            if len(c) < keep[0]: keep = (len(c), m, P0, X); bad = 0
            else:
                bad += 1
                if bad == 3: break
        _, m, P0, X = keep; J = m.jump_matrix(); m.jump = lambda d, J=J: J @ d; log.append((first, keep[0], len(X) - nb))
    for it in range(o.n_iter):
        if should_recompute(it, since, rose, o.recompute_every, o.recompute_on_rise):
            since = 0
            if repair and it: c0 = clock(); fix(); t["repair"] += clock() - c0
            c0 = clock(); A = m.areas(X) * unit; rho = np.where(A > 0, v / np.where(A > 0, A, 1), 0.); R_ = s.density(m, X, rho, mean, great); R_ = rhomod(R_, m, X, s, mean) if rhomod else R_; c1 = clock(); V = s.solver.compute(R_); 
            if hook: V = hook(V, R_, m, X, s)
            V = tuple(np.array(k) for k in V); vm = max(s.solver.max_speed(*V) if m.sphere else max_abs_velocity(*V), 1e-8); rec.append((V, [])); t["density"] += c1 - c0; t["solve"] += clock() - c1
        c0 = clock(); f = o.dt * ctl.current(it) * min(grid.dx, grid.dy); dt = f / vm; rec[-1][1].append(dt); X = s.step(X, V, dt); since += 1
        if Z is not None: Z = s.step(Z, V, dt)
        c1 = clock(); A = m.areas(X) * unit; er = compute_error_metrics(A, T, eps=fl); t["move"] += c1 - c0; t["areas"] += clock() - c1
        a, b = er.mean_log_error, er.max_log_error; score = max(a / lm, b / lx); done = a < lm and b < lx; rose = score_rose(score, prev, o.recompute_on_rise); prev = score; ctl.update(er.log_errors, score)
        lag = lagging_error(er.log_errors, lx, lm) if o.wait_for_lagging_regions else None; key = score if lag is None else lag
        if key < best[0]: best = (key, X.copy(), it + 1, er, Z, len(rec), len(rec[-1][1]))
        if done: status = "converged"; break
        if stall.update(it, a / lm, b / lx, f / size, lag): status = "stalled"; break
    if status != "converged":
        _, X, n, er, Z, i, j = best; rec = rec[:i]; rec[-1] = (rec[-1][0], rec[-1][1][:j])
        if len(X) < len(P0):   # points added after the best state are replayed to it
            Y = P0[len(X):]
            for V, dts in rec:
                for d in dts: Y = s.step(Y, V, d)
            X = np.vstack([X, Y])
    if repair: c0 = clock(); fix(); t["repair"] += clock() - c0
    if repair: er = compute_error_metrics(m.areas(X) * unit, T, eps=fl)
    if prof is not None: prof.update(t)
    m.points = P0
    return m, X, dict(status=status, n=it + 1, err=er, added=len(X) - nb, log=log, passengers=Z, rec=rec, surface=s)
from quick import jump_matrix
Map.jump_matrix = jump_matrix
@njit(cache=True, fastmath=True)
def _areas(P, a, b, reg, n, sphere):
    """areas from triangles to the first point of each region (shoelace, or half-angle formula on the sphere)"""
    A = np.zeros(n); k = np.full(n, -1)
    for e in range(len(a)):
        r = reg[e]; p, q = P[a[e]], P[b[e]]
        if k[r] < 0: k[r] = a[e]
        c = P[k[r]]
        if not sphere: A[r] += .5 * ((p[0] - c[0]) * (q[1] - c[1]) - (p[1] - c[1]) * (q[0] - c[0]))
        else:
            u0, u1, u2, v0, v1, v2 = p[0] - c[0], p[1] - c[1], p[2] - c[2], q[0] - c[0], q[1] - c[1], q[2] - c[2]
            t = c[0] * (u1 * v2 - u2 * v1) + c[1] * (u2 * v0 - u0 * v2) + c[2] * (u0 * v1 - u1 * v0)
            d = 1 + c[0] * p[0] + c[1] * p[1] + c[2] * p[2] + p[0] * q[0] + p[1] * q[1] + p[2] * q[2] + q[0] * c[0] + q[1] * c[1] + q[2] * c[2]
            z = t / d if d > 0 else 9.; A[r] += 2 * (z - z * z * z / 3) if abs(z) < 1e-3 else 2 * np.arctan2(t, d)
    return A
Map.areas0 = Map.areas
def areas(m, P=None):
    A = _areas(m.points if P is None else P, m.a, m.b, m.reg, m.n, m.sphere)
    return np.where(A < -1e-9, A + 4 * np.pi, A) if m.sphere and getattr(m, "big", True) else A
Map.areas = areas
