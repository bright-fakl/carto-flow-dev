"""Is the output of the current algorithm a minimizer? Rerun with much stricter stop criteria of the descent."""
import sys

import draw
import lib2

import carto_flow.compaction.engine as E
import carto_flow.compaction.solver as S

orig = S.solve
mode = sys.argv[1] if len(sys.argv) > 1 else "strict"


def strict(problem, max_iterations=600, **kw):
    return orig(problem, max_iterations=20000, energy_tol=1e-6, move_tol=0.002)


if mode == "strict":
    E.solve = strict
P = []
for s, c, cut in [(0.3, 30, False), (1.0, 30, False), (1.0, 0, False), (1.0, 0, True)]:
    g, dt, _ = lib2.run_current("sa", strength=s, coast_weight=c, cut=cut)
    m = lib2.metrics("sa", g, dt)
    print(mode, s, c, cut, f"t={dt:.1f} B={m['borders']/1e3:.0f} C={m['coast']/1e3:.0f} comp={m['comp']:.3f} "
          f"lost={m['lost']} gain={m['gained']} int_dev={m['int_dev']:.1f}/{m['n_int']} cw={m['coast_water']:.0f}",
          flush=True)
    P.append((f"{mode} s={s} cw={c} cut={cut}\ncomp {m['comp']:.2f} lost {m['lost']} gain {m['gained']}", g))
draw.grid(lib2.H + f"/figs/t_conv_{mode}.png", P)
