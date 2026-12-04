"""Time the parts of Problem.prepare against a sparse saddle-point factorization on the first mesh of a case."""
import sys
import time
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent / "v2")]
import experiment as E  # noqa: E402
import st3  # noqa: E402

for case in sys.argv[1:]:
    flow = E.geoms_of(case, "flow")
    m = st3.ST.build_mesh(list(flow))
    prob = st3.Problem(m, E.CASES[case]["values"], m.X.copy(), m.outline.copy())
    X = m.X
    pr = prob.near_pairs(X, 2 * prob.h)
    cv, _ = st3.K.clearance(X, *pr, prob.h)
    Mi = prob.metric(X, cv)
    t = [time.perf_counter()]
    J = prob.area_jac(X)
    Jd = (sp.diags(1 / prob.Tp) @ J).tocsr()
    B = Jd.T.toarray().reshape(prob.n, 2, -1)
    t.append(time.perf_counter())
    HJ = Mi.apply(B)
    t.append(time.perf_counter())
    S = Jd @ HJ.reshape(2 * prob.n, -1)
    t.append(time.perf_counter())
    np.linalg.pinv(S, rcond=1e-10, hermitian=True)
    t.append(time.perf_counter())
    np.linalg.inv(S)
    t.append(time.perf_counter())
    # saddle point, free vertices only, x and y interleaved
    H = Mi.lu
    free = Mi.free
    Hm = (Mi.lu.L @ Mi.lu.U)
    Pr = sp.csc_matrix((np.ones(len(free)), (Mi.lu.perm_r, np.arange(len(free)))))
    Pc = sp.csc_matrix((np.ones(len(free)), (np.arange(len(free)), Mi.lu.perm_c)))
    H0 = (Pr.T @ Hm @ Pc.T).tocsc()
    Hxy = sp.kron(H0, sp.eye(2))
    cols = (2 * free[:, None] + np.arange(2)).ravel()
    Jf = Jd.tocsc()[:, cols]
    D = sp.diags(1 / np.sqrt(np.asarray(Jf.multiply(Jf).sum(axis=1)).ravel()))
    sig = prob.h**2
    DJ = D @ Jf
    A = sp.bmat([[sig * Hxy, DJ.T], [DJ, None]], format="csc")
    res = []
    for spec, kw in (("COLAMD", {}), ("MMD_AT_PLUS_A", dict(diag_pivot_thresh=0.01))):
        t0 = time.perf_counter()
        lu = spla.splu(A, permc_spec=spec, **kw)
        t1 = time.perf_counter()
        b = np.random.default_rng(0).random(A.shape[0])
        x = lu.solve(b)
        t2 = time.perf_counter()
        res.append(f"{spec}: factor {1e3 * (t1 - t0):.1f} ms, solve {1e3 * (t2 - t1):.2f} ms, fill {lu.nnz}, residual {np.abs(A @ x - b).max():.1e}")
    d = np.diff(t) * 1e3
    print(case, "vertices", prob.n, "parts", len(prob.Tp), f"rhs setup {d[0]:.1f} ms, solves {d[1]:.1f}, S {d[2]:.1f}, pinv {d[3]:.1f}, inv {d[4]:.1f}")
    print("  " + "\n  ".join(res))
