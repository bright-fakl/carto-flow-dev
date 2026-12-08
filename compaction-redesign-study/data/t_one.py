import sys

import lib2
import sweep2

method, case = sys.argv[1], sys.argv[2]
kw = dict(sweep2.DEFAULT)
kw.update(eval("dict(" + (sys.argv[3] if len(sys.argv) > 3 else "") + ")"))
if method == "cur":
    kw.pop("release")
g, dt, st = sweep2.run(method, case, kw)
m = lib2.metrics(case, g, dt)
print(method, case, kw, f"t={dt:.1f} B={m['borders']/1e3:.0f} C={m['coast']/1e3:.0f} comp={m['comp']:.3f} "
      f"lost={m['lost']} gain={m['gained']} err={m['err']:.1e} valid={m['valid']} holes={m['holes']} "
      f"parts={m['nparts']} ov={m['overlap']:.1e} int_dev={m['int_dev']:.1f}", st)
