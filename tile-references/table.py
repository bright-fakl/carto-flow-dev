import pickle, sys
import numpy as np
import common_ref as C
S = pickle.load(open(C.HERE / "scores.pkl", "rb"))
names = sys.argv[1:] or list(S)
for n in names:
    for k, o in S[n].items():
        d = o["d"]
        print(f"{n:9s} {k:7s} Eb {o['b'][0]:6.1f} Er {o['r'][0]:7.1f} | touch {d['touch']:.2f} false {d['false']} far {d['far']} rules {d['rules']} holes {d['enclosed']} boxed {d['boxed']} side {d['side_lost']} tips {d['tip_lost']}/{d['n_tips']} order {d['order']:.0f} resid {d['resid']:.2f}/{d['resid_max']:.1f} scale {d['scale']:.2f} reach1 {o['within1']:.2f}")
