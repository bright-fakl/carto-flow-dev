"""SuperLU option timings on the saddle-point system: uv run python lutest2.py <case>"""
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
m0 = st4.ST.build_mesh(E.geoms_of(case, "flow"))
prob = st4.Problem(m0, E.CASES[case]["values"], m0.X.copy(), m0.outline.copy(), lam=1.0)
X = m0.X
cv = np.full(len(X), prob.h)
r, c, v, size, free, act, row = st4.K.kkt_coo(X, cv, prob.mask, prob.h, 1.0, prob.ua, prob.ub, prob.Av, prob.ei,
                                              prob.eprev, prob.ej, prob.ep, prob.Tp, m0.n_parts, prob.h**2,
                                              np.zeros(len(X)), 0.0)
A = sp.csc_matrix((v, (r, c)), shape=(size, size))
b = np.random.default_rng(0).standard_normal(size)
for name, kw in [(f"relax {r} panel {pn}", dict(permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.01, relax=r, panel_size=pn))
                 for r in (1, 2, 4) for pn in (1, 2, 4, 8)]:
    t = time.perf_counter()
    for _ in range(20):
        lu = spla.splu(A, **kw)
    tf = (time.perf_counter() - t) / 20
    x = lu.solve(b)
    print(f"{name:10s} factor {tf*1e3:.2f} ms fill {lu.L.nnz + lu.U.nnz} res {np.linalg.norm(A @ x - b):.1e}")
lu = spla.splu(A, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.01, relax=1, panel_size=1)
q = np.argsort(lu.perm_c)
t = time.perf_counter()
for _ in range(20):
    B = A[q][:, q].tocsc()
tp = (time.perf_counter() - t) / 20
t = time.perf_counter()
for _ in range(20):
    lu2 = spla.splu(B, permc_spec="NATURAL", diag_pivot_thresh=0.01, relax=1, panel_size=1)
tf = (time.perf_counter() - t) / 20
y = lu2.solve(b[q])
x = np.empty_like(y)
x[q] = y
print(f"cached order: permute {tp*1e3:.2f} ms factor {tf*1e3:.2f} ms fill {lu2.L.nnz + lu2.U.nnz} res {np.linalg.norm(A @ x - b):.1e}")
