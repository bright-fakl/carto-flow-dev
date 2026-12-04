"""Fill and timing of the saddle-point factorization for several orderings: uv run python lutest.py <case>"""
import sys
import time
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent / "v2")]
import experiment as E  # noqa: E402
import st4  # noqa: E402

case = sys.argv[1]
flow = E.geoms_of(case, "flow")
m0 = st4.ST.build_mesh(flow)
prob = st4.Problem(m0, E.CASES[case]["values"], m0.X.copy(), m0.outline.copy(), lam=1.0)
X = m0.X
cv = np.full(len(X), prob.h)
H, free = prob.metric(X, cv)
cols = (2 * free[:, None] + np.arange(2)).ravel()
Jf = (sp.diags(1 / prob.Tp) @ prob.area_jac(X)).tocsc()[:, cols].tocsr()
nrm = np.sqrt(np.asarray(Jf.multiply(Jf).sum(axis=1)).ravel())
J = sp.diags(1 / nrm) @ Jf
sig = prob.h**2
A = sp.bmat([[sig * sp.kron(H, sp.eye(2)), J.T], [J, -1e-12 * sp.eye(J.shape[0])]], format="csc")
print("n", A.shape, "nnz", A.nnz, "parts", J.shape[0])
b = np.random.default_rng(0).standard_normal(A.shape[0])
for spec in ["MMD_AT_PLUS_A", "COLAMD", "MMD_ATA", "NATURAL"]:
    for dpt in [0.01, 0.0]:
        t = time.perf_counter()
        for _ in range(10):
            lu = spla.splu(A, permc_spec=spec, diag_pivot_thresh=dpt)
        tf = (time.perf_counter() - t) / 10
        t = time.perf_counter()
        for _ in range(50):
            x = lu.solve(b)
        ts = (time.perf_counter() - t) / 50
        print(f"{spec:14s} dpt {dpt}: factor {tf*1e3:.2f} ms solve {ts*1e3:.3f} ms fill {lu.L.nnz + lu.U.nnz} "
              f"res {np.linalg.norm(A @ x - b):.1e}")
# block x/y: H alone (SPD), with 2 right-hand sides
Hs = (sig * H).tocsc()
for spec in ["MMD_AT_PLUS_A", "COLAMD"]:
    t = time.perf_counter()
    for _ in range(10):
        lu = spla.splu(Hs, permc_spec=spec, diag_pivot_thresh=0.0, options=dict(SymmetricMode=True))
    tf = (time.perf_counter() - t) / 10
    B = np.random.default_rng(0).standard_normal((Hs.shape[0], 2))
    t = time.perf_counter()
    for _ in range(50):
        lu.solve(B)
    print(f"H only {spec}: factor {tf*1e3:.2f} ms solve2 {(time.perf_counter()-t)/50*1e3:.3f} ms fill {lu.L.nnz + lu.U.nnz}")
import kernels as K  # noqa: E402

lu = spla.splu(A, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.01)
t = time.perf_counter()
L, U = lu.L.tocsc(), lu.U.tocsc()
L.sort_indices(); U.sort_indices()
print("extract", (time.perf_counter() - t) * 1e3, "ms")
args = (L.indptr, L.indices, L.data, U.indptr, U.indices, U.data, lu.perm_r, lu.perm_c)
x1 = lu.solve(b)
x2 = K.lu_solve(*args, b)
print("diff", np.abs(x1 - x2).max() / np.abs(x1).max())
t = time.perf_counter()
for _ in range(200):
    K.lu_solve(*args, b)
print("numba solve", (time.perf_counter() - t) / 200 * 1e3, "ms")
# fast assembly against the reference
prob.Tp = prob.Tp.copy()
cv = np.full(len(X), prob.h)
cv[::7] = 1e-9 * prob.h
ref = prob.prepare(X, prob.metric(X, cv))
t = time.perf_counter()
fast = prob.prepare_fast(X, cv)
print("fast prepare", (time.perf_counter() - t) * 1e3, "ms")
t = time.perf_counter()
ref = prob.prepare(X, prob.metric(X, cv))
print("ref prepare", (time.perf_counter() - t) * 1e3, "ms")
b = np.random.default_rng(1).standard_normal(len(ref[2]) + len(ref[3]))
print("same free", np.array_equal(ref[1], fast[1]), np.array_equal(ref[3], fast[3]))
x1, x2 = ref[0].solve(b), fast[0].solve(b)
print("solution diff", np.abs(x1 - x2).max() / np.abs(x1).max())
t = time.perf_counter()
for _ in range(20):
    prob.prepare_fast(X, cv)
print("fast prepare", (time.perf_counter() - t) / 20 * 1e3, "ms")
t = time.perf_counter()
for _ in range(20):
    prob.prepare(X, prob.metric(X, cv))
print("ref prepare", (time.perf_counter() - t) / 20 * 1e3, "ms")
