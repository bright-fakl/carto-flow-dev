"""Run the cases of the figure with the carto-flow on the path and pickle the outlines: run.py out.pkl"""
import pickle
import sys
import warnings

from carto_flow import create_flow_cartogram
from carto_flow.data import load_us_census, load_world
from carto_flow.flow_cartogram import LadderSpec, MorphOptions

warnings.filterwarnings("ignore")
states = load_us_census(population=True)
counties = load_us_census(population=True, level="county")
world = load_world().to_crs("ESRI:54009")
ladder = dict(grid=LadderSpec(64, 3), component_scaling="flow")
cases = [
    ("US states, default", states, "Population", {}),
    ("US states, component_scaling='flow'", states, "Population", dict(component_scaling="flow")),
    ("US states, repair-crossings", states, "Population", dict(validity="repair-crossings", grid=128)),
    ("US states, repair-quadtree", states, "Population", dict(validity="repair-quadtree", grid=128)),
    ("US counties, default", counties, "Population", {}),
    ("World, default", world, "pop_est", {}),
    ("World, ladder from 64, component_scaling='flow'", world, "pop_est", ladder),
]
out = []
for label, gdf, column, options in cases:
    result = create_flow_cartogram(gdf, column, projection=None, options=MorphOptions(show_progress=False, **options))
    errors = result.get_errors()
    out.append((label, gdf.geometry, result.to_geodataframe().geometry, errors.mean_error_pct, errors.max_error_pct))
    print(label, flush=True)
with open(sys.argv[1], "wb") as file:
    pickle.dump(out, file)
