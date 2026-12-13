"""World map with least-squares translations. Arguments: mode (full, within) free_scaling(0/1) floor."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import bench as b, ls
from run_strength import report

mode, free, floor = sys.argv[1], bool(int(sys.argv[2])), float(sys.argv[3])
C = next(iter(b.load("world")))
ls.FLOOR = floor
out, info = ls.morph(list(C["geoms"]), C["values"], C["comps"], mode=mode, free_s=free)
report(f"ls {mode}{' free' if free else ''} floor {floor:g} {info['seconds']:.0f}s", C, out, info)
pickle.dump((out, info), open(f"ls_world_{mode}_{int(free)}_{floor:g}.pkl", "wb"))
