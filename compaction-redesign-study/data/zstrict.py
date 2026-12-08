"""Variant ZS: prototype Z with a descent that runs to convergence (stricter stop criteria, more iterations)."""

import carto_flow.compaction.solver as S
import zengine

_orig = S.solve


def strict_solve(problem, max_iterations=600, **kw):
    return _orig(problem, max_iterations=6000, energy_tol=1e-5, move_tol=0.005)


def run_zs(case, **kw):
    zengine.solve = strict_solve
    try:
        return zengine.run_z(case, **kw)
    finally:
        zengine.solve = _orig
