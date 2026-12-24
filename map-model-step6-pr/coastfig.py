"""Share of each US state's outline that counts as coast, with the code on PYTHONPATH: python coastfig.py out.pkl"""

import pickle
import sys
import warnings

from run import us
from carto_flow.symbol_cartogram.layouts.tiles import _on_sphere as T

warnings.simplefilter("ignore")
d = us()
if hasattr(T, "_boundary_points"):
    from carto_flow.geo_utils.plane import to_plane

    g = list(to_plane(d).geometry.values)
else:
    from carto_flow.symbol_cartogram.layouts._shapes import read_shapes

    g = read_shapes(d)[0]
p = T._SphereProblem.__new__(T._SphereProblem)
p._vectors = T._centers_of(g)
pickle.dump(p._coasts(g, 0.095)[0], open(sys.argv[1], "wb"))
