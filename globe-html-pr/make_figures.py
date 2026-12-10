"""Example pages of the report. Run from a carto-flow checkout: uv run python make_figures.py."""
import warnings
from pathlib import Path
warnings.filterwarnings("ignore")
from carto_flow import to_globe_html, create_flow_cartogram, MorphOptions, create_symbol_cartogram, partition_geometries
from carto_flow.data import load_world
from carto_flow.geo_utils import equal_area_crs
from carto_flow.proportional_cartogram import generate_dot_density
OUT = Path(__file__).parent
w = load_world()
r = create_flow_cartogram(w, "pop_est", options=MorphOptions(domain="sphere", grid=512, show_progress=False))
af = w[w.continent == "Africa"].to_crs(equal_area_crs("laea", lon_0=20))
pages = {
 "flow": dict(data=r, facecolor="continent", view=(20,10), tooltip=["name","pop_est"], title="Flow cartogram by population"),
 "symbols": dict(data=create_symbol_cartogram(af, "pop_est"), facecolor="pop_est", title="Symbols, Africa", style="dark"),
 "dots": dict(data=generate_dot_density(w, "pop_est", n_dots=2000, local_equal_area=True, seed=0), facecolor="crimson", view=(80,20)),
}
for name, args in pages.items():
    page = to_globe_html(path=f"{OUT}/globe_{name}.html", **args)
    print(name, len(page)//1024, "kB")
