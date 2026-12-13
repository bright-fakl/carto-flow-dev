"""World map: B with push, plus a coast scaling field of their own for Canada and Russia. Arguments: distance_km islands(morph|follow)."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import bench as b, gfield_region as gfield
from run_strength import report

D, islands = float(sys.argv[1]), sys.argv[2]
C = next(iter(b.load("world")))
gfield.GRID, gfield.FIXED, gfield.WIDTH, gfield.REFRESH = 1024, 0.0, 1, 0
gfield.REGIONS = (C["names"].index("Canada"), C["names"].index("Russia"))
gfield.REGION_D, gfield.ISLANDS = 1000 * D, islands
out, info = gfield.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=2000, push=True)
report(f"D {D:g} km islands {islands}", C, out, info)
pickle.dump((out, info), open(f"region_{D:g}_{islands}.pkl", "wb"))
