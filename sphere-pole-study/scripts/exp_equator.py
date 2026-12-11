"""Is the remaining error of Antarctica and Greenland a pole effect? Same input moved to the equator, and longer runs."""
import pickle, warnings, numpy as np
warnings.filterwarnings("ignore")
from spherelib import *
from cases import load
from run_cases import run
import spherelib

regs, values, names = load("T1")
ia, ig = names.index("Antarctica"), names.index("Greenland")
Q = rotation(0, 90, 0)  # south pole -> equator at longitude 180; Greenland near the equator at longitude 0
rows = []
saved = {}
for n_iter in (500, 2000):
    orig = spherelib.morph.__defaults__
    spherelib.morph.__defaults__ = (256, None, False, n_iter)
    for frame, R_ in (("as given", np.eye(3)), ("Antarctica on the equator", Q)):
        for m in ("M0", "M1", "M2"):
            out, sec, it, st, _ = run(m, rotate_regions(regs, R_), values)
            out = rotate_regions(out, R_.T)
            ev = evaluate(regs, out, values)
            e = ev["err_pct"]
            if frame == "as given" and n_iter == 2000:
                saved[m] = dict(out=out, ev=ev)
            rows.append((n_iter, frame, m, st, it, sec, e[ia], e[ig], np.mean(e), ev["compact"][ia], ev["compact"][ig]))
            print(rows[-1], flush=True)
    spherelib.morph.__defaults__ = orig
pickle.dump(rows, open("out/equator.pkl", "wb"))
pickle.dump(dict(case="T1", regs=regs, values=values, names=names, res=saved, grid=256), open("out/T1long_g256.pkl", "wb"))
