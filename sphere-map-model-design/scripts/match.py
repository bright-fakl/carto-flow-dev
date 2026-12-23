"""The input with the points that the library adds has the vertices of the result."""
import warnings, shapely
warnings.filterwarnings("ignore")
from carto_flow.data import load_world
from carto_flow.flow_cartogram import create_flow_cartogram, MorphOptions
w = load_world()
for name, gdf in [("Africa", w[w.continent == "Africa"]), ("Europe", w[w.continent == "Europe"])]:
    m = create_flow_cartogram(gdf, "pop_est", options=MorphOptions(show_progress=False))
    r = m._resolution
    if r.sphere:
        print(name, "computed on the sphere"); continue
    matched = r.backward(r.forward(gdf))
    a = [shapely.get_num_coordinates(g) for g in matched.geometry.values]
    b = [shapely.get_num_coordinates(g) for g in m.get_geometry()]
    print(name, "input", shapely.get_num_coordinates(gdf.geometry.values).sum(), "matched", sum(a), "result", sum(b), "regions that differ", sum(x != y for x, y in zip(a, b)))
