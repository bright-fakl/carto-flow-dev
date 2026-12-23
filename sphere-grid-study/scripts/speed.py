"""Time of one velocity solve: the current FFT and tridiagonal solver against solvers for the cubed sphere.

Usage: python speed.py EXTLIB OUT.json    (EXTLIB holds pyamg)
"""

import json
import sys
import time

sys.path.append(sys.argv[1])

import numpy as np
import pyamg
from scipy.sparse.linalg import cg

import grids
from solver import Current, exact


def best_of(f, k=7):
    times = []
    for _ in range(k):
        start = time.perf_counter()
        f()
        times.append(time.perf_counter() - start)
    return 1e3 * min(times)


rows = []
for n in (32, 64, 128, 256):
    nx = 4 * n
    current = Current(nx, nx // 2)
    rng = np.random.default_rng(0)
    rho_current = rng.random(len(current.g["area"]))
    record = {"N": n, "lonlat_cells": len(rho_current), "cubed_cells": 6 * n * n,
              "lonlat_ms": best_of(lambda: current.c.compute(rho_current.reshape(current.shape)))}  # fmt: skip
    g = grids.cubed(n)
    start = time.perf_counter()
    solver = grids.MeshSolver(g["centers"], g["area"], factor=False)
    record["assemble_s"] = time.perf_counter() - start
    start = time.perf_counter()
    lu = solver.factorize()
    record["factor_s"] = time.perf_counter() - start
    record["factor_MB"] = (lu.L.nnz + lu.U.nnz) * 12 / 1e6
    rho = exact(g["centers"], grids.unit(np.array([0.3, 0.5, 0.8])), 8)[0] + 0.3 * rng.random(6 * n * n)
    b = solver.rhs(rho)
    phi = np.concatenate([[0.0], lu.solve(b)])
    record["direct_solve_ms"] = best_of(lambda: lu.solve(b))
    record["gradient_ms"] = best_of(lambda: [m @ phi for m in solver.G])
    ml = pyamg.smoothed_aggregation_solver(solver.A.tocsr(), symmetry="symmetric")
    record["amg_setup_s"] = best_of(lambda: pyamg.smoothed_aggregation_solver(solver.A.tocsr()), 1) / 1e3
    M = ml.aspreconditioner()
    exact_x = lu.solve(b)
    for tol in (1e-4, 1e-8):
        count = []
        x, _ = cg(solver.A, b, rtol=tol, M=M, callback=lambda _: count.append(1))
        record[f"amg_cg_{tol:g}_iterations"] = len(count)
        record[f"amg_cg_{tol:g}_ms"] = best_of(lambda: cg(solver.A, b, rtol=tol, M=M), 3)
    # Jacobi-preconditioned conjugate gradients, as a solver without a dependency
    D = 1 / solver.A.diagonal()
    from scipy.sparse.linalg import LinearOperator

    J = LinearOperator(solver.A.shape, matvec=lambda v: D * v)
    if n <= 128:
        count = []
        cg(solver.A, b, rtol=1e-4, M=J, callback=lambda _: count.append(1))
        record["jacobi_cg_iterations"] = len(count)
        record["jacobi_cg_ms"] = best_of(lambda: cg(solver.A, b, rtol=1e-4, M=J), 3)
    print(json.dumps(record), flush=True)
    rows.append(record)
json.dump(rows, open(sys.argv[2], "w"), indent=1)
