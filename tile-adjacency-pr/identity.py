"""Tiles of every harness input under 250 regions without a supplied matrix, for comparing two checkouts.

    python identity.py out.pkl             # once per checkout (select with PYTHONPATH=<checkout>/src:...)
    python identity.py --compare a.pkl b.pkl
"""
import pickle
import sys
import warnings

import numpy as np

import harness as H

warnings.simplefilter("ignore")
if sys.argv[1] == "--compare":
    a, b = (pickle.load(open(f, "rb")) for f in sys.argv[2:4])
    assert a.keys() == b.keys()
    differ = [k for k in a if not (np.array_equal(a[k][0], b[k][0]) and np.array_equal(a[k][1], b[k][1]) and a[k][2] == b[k][2])]
    print(len(a), "inputs; differing:", differ)
else:
    out = {}
    for case in H.PLAIN + H.GROUPED + H.COUNTED:
        data = H.load(case)
        if len(data["gdf"]) <= 250:
            got, tr, _, messages = H.run(data)
            out[case] = (got, np.asarray(tr.centers), messages)
            print(case, flush=True)
    pickle.dump(out, open(sys.argv[1], "wb"))
