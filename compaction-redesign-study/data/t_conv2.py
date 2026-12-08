"""Default vs strict stop criteria of the descent, current algorithm, any case."""
import sys

import lib2

import carto_flow.compaction.engine as E
import carto_flow.compaction.solver as S

case = sys.argv[1]
orig = S.solve


def strict(problem, max_iterations=600, **kw):
    return orig(problem, max_iterations=6000, energy_tol=1e-5, move_tol=0.005)


for mode in ("default", "strict"):
    E.solve = strict if mode == "strict" else orig
    for s, c in [(0.05, 30), (0.1, 30), (0.2, 30), (0.3, 0), (0.3, 3)]:
        g, dt, _ = lib2.run_current(case, strength=s, coast_weight=c)
        m = lib2.metrics(case, g, dt)
        print(mode, s, c, f"t={dt:.1f} comp={m['comp']:.3f} B={m['borders']/1e3:.0f} C={m['coast']/1e3:.0f} "
              f"disp={m['disp']:.3f} lost={m['lost']} gain={m['gained']}", flush=True)
