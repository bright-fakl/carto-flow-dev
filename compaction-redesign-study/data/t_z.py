import sys

import draw
import lib2
import zengine

case = sys.argv[1] if len(sys.argv) > 1 else "sa"
settings = [dict(strength=0.3, coast_weight=30), dict(strength=1.0, coast_weight=30), dict(strength=1.0, coast_weight=0),
            dict(strength=0.3, coast_weight=30, stickiness=0.0), dict(strength=0.3, coast_weight=30, release=0.15),
            dict(strength=0.6, coast_weight=10)]
P = []
for kw in settings:
    log = []
    g, dt, st = zengine.run_z(case, log=log, **kw)
    m = lib2.metrics(case, g, dt)
    print(kw, f"t={dt:.1f} B={m['borders']/1e3:.0f} C={m['coast']/1e3:.0f} comp={m['comp']:.3f} lost={m['lost']} "
          f"gain={m['gained']} err={m['err']:.1e} valid={m['valid']} holes={m['holes']} parts={m['nparts']} "
          f"int_dev={m['int_dev']:.1f} cw={m['coast_water']:.0f}", st, flush=True)
    P.append((f"{kw}\ncomp {m['comp']:.2f} lost {m['lost']} gain {m['gained']}".replace("'", ""), g))
draw.grid(lib2.H + f"/figs/t_z_{case}.png", P, case, w=2.6)
