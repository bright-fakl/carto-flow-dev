"""Accuracy of the three velocity solvers against harmonic polynomials (exact spherical harmonics)."""
import numpy as np
from spherelib import R, LatLonSolver, lonlat_of, rotation
import carto_flow.flow_cartogram.sphere as SPH
from carto_flow.flow_cartogram.sphere import SphereVelocityComputer, sphere_grid, displace_periodic

rng = np.random.default_rng(3)

def harmonic(l, Q):
    u = Q[:, 0] + 1j * Q[:, 1]  # null vector a = u + i w, rotated by Q
    f = lambda p: np.real((p @ u) ** l)
    def v(p):
        ap = p @ u
        grad = np.real(l * (ap ** (l - 1))[:, None] * u[None, :])
        fs = np.real(ap ** l)
        return -(grad - l * fs[:, None] * p) / (l * (l + 1))
    return f, v

def pts(beta, lam):
    B, L = np.meshgrid(beta, lam, indexing="ij")
    return np.column_stack([(np.cos(B) * np.cos(L)).ravel(), (np.cos(B) * np.sin(L)).ravel(), np.sin(B).ravel()]), B

def cell_mean(f, s_edges, lam_edges, k=8):
    """Cell averages of f: uniform sub-samples in s = sin(latitude) and longitude are equal-area sub-cells."""
    t = (np.arange(k) + 0.5) / k
    out = 0
    for a in t:
        s = s_edges[:-1] + a * np.diff(s_edges)
        for b in t:
            lam = lam_edges[:-1] + b * np.diff(lam_edges)
            P, _ = pts(np.arcsin(s), lam)
            out = out + f(P).reshape(len(s), len(lam))
    return out / k**2


def stats(err, ex, B, polar=75):
    m = np.abs(np.degrees(B.ravel())) > polar
    scale = np.linalg.norm(ex, axis=1).max()
    e = np.linalg.norm(err, axis=1) / scale
    return e[m].max(), e[~m].max()

rows = []
cases = [(1, np.eye(3)), (2, rotation(0, 90, 0)), (3, rotation(20, 35, 0)), (5, rotation(70, 60, 10)), (8, rotation(10, 80, 40))]
for nx in (128, 256, 512):
    for l, Q in cases:
        f, vex = harmonic(l, Q)
        # CEA grid (library), original and fixed
        g = sphere_grid(nx)
        s = g.y_coords / R
        beta = np.arcsin(s); lam = g.x_coords / R
        P, B = pts(beta, lam)
        rho = cell_mean(f, np.linspace(-1, 1, len(beta) + 1), np.linspace(-np.pi, np.pi, len(lam) + 1))
        ex = vex(P)
        res = {}
        for fix in (False, True):
            SPH.POLE_FIX = fix
            vx, vy = SphereVelocityComputer(g).compute(rho)
            c = np.cos(B)
            ue, un = (c * vx).ravel() / R, (vy / c).ravel() / R
            Lm = np.repeat(lam[None], len(beta), 0).ravel(); Bm = B.ravel()
            e_l = np.column_stack([-np.sin(Lm), np.cos(Lm), 0 * Lm])
            e_b = np.column_stack([-np.sin(Bm) * np.cos(Lm), -np.sin(Bm) * np.sin(Lm), np.cos(Bm)])
            num = ue[:, None] * e_l + un[:, None] * e_b
            res["cea_fix" if fix else "cea"] = stats(num - ex, ex, B)
            # velocity used for vertices at the exact poles (interpolated, as in displace_periodic)
            lamp = np.linspace(-np.pi, np.pi, 37)[:-1]
            pole_xy = np.column_stack([np.r_[R * lamp, R * lamp], np.r_[np.full(36, R), np.full(36, -R)]])
            dt = 1e-6
            moved = displace_periodic(pole_xy, g, vx, vy, dt)
            # a vertex on a pole line cannot leave it: its velocity on the earth is zero
            Pp = np.array([[0, 0, 1.0]] * 36 + [[0, 0, -1.0]] * 36)
            exp = vex(Pp); sc = np.linalg.norm(ex, axis=1).max()
            res[("cea_fix" if fix else "cea") + "_pole"] = np.linalg.norm(exp, axis=1).max() / sc  # error = |v_exact|
        SPH.POLE_FIX = False
        # lat-lon FV
        S = LatLonSolver(nx)
        P2, B2 = pts(S.beta, S.lam)
        V = S.solve(cell_mean(f, np.sin(np.linspace(-np.pi / 2, np.pi / 2, S.ny + 1)), np.linspace(-np.pi, np.pi, S.nx + 1)))
        num = np.stack([V[c].ravel() for c in range(3)], 1)
        ex2 = vex(P2)
        res["ll"] = stats(num - ex2, ex2, B2)
        Pp = np.array([[0, 0, 1.0], [0, 0, -1.0]])
        sc = np.linalg.norm(ex2, axis=1).max()
        res["ll_pole"] = np.linalg.norm(S.at(V, Pp) - vex(Pp), axis=1).max() / sc
        rows.append((nx, l, res))
        print(nx, l, {k: (np.round(v, 4) if not isinstance(v, tuple) else tuple(np.round(v, 4))) for k, v in res.items()}, flush=True)

import json
json.dump([(nx, l, {k: list(v) if isinstance(v, tuple) else v for k, v in r.items()}) for nx, l, r in rows], open("out/solver_accuracy.json", "w"), indent=1)
