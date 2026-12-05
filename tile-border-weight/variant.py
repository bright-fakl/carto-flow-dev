"""Run a script with another border weight: VARIANT=shorter|mean|geometric python variant.py script.py args...

shorter: share of the shorter outline (carto-flow#215). mean: mean of the shares of both outlines.
geometric: shared length over the geometric mean of both outlines.
longer: share of the longer outline.
"""
import os
import runpy
import sys

import numpy as np

import carto_flow.symbol_cartogram.layouts.tiles._single as S
from carto_flow.geo_utils.adjacency import find_bordering_pairs

VARIANT = os.environ.get("VARIANT", "shorter")
_init = S._Problem.__init__


def init(self, geometries, *args):
    _init(self, geometries, *args)
    outline = [g.length for g in geometries]
    combine = dict(shorter=lambda w, a, b: w / min(a, b),
                   mean=lambda w, a, b: (w / a + w / b) / 2,
                   geometric=lambda w, a, b: w / np.sqrt(a * b),
                   longer=lambda w, a, b: w / max(a, b))[VARIANT]
    self.share = [combine(w, outline[a], outline[b]) for a, b, w in find_bordering_pairs(geometries)]


S._Problem.__init__ = init
sys.argv = sys.argv[1:]
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
runpy.run_path(sys.argv[0], run_name="__main__")
