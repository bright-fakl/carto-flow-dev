"""Peak resident memory of one run: python memory.py OUT_DIR CASE"""

import resource
import sys
import warnings

import pandas as pd

from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

warnings.simplefilter("ignore")
out, case = sys.argv[1], sys.argv[2]
name, column, grid = {"states": ("states", "Population", 256), "world": ("world", "pop_est", 512)}[case]
frame = pd.read_pickle(f"{out}/{name}.pkl")
create_flow_cartogram(frame, column, projection="sphere", options=MorphOptions(show_progress=False, grid=grid))
print(case, f"{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MB")
