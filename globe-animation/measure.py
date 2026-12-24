"""Build and GIF-save time of the globe animation and of the map animation of the same cartogram, and with landmarks."""
import sys, time, warnings
warnings.simplefilter("ignore")
import geopandas as gpd, shapely, matplotlib.pyplot as plt
import carto_flow.data as data
from carto_flow import animate_globe
from carto_flow.flow_cartogram import create_flow_cartogram, MorphOptions
from carto_flow.flow_cartogram.animation import animate_morph_history, save_animation
S = sys.argv[1]
world = data.load_world()
cities = gpd.GeoDataFrame(geometry=[shapely.Point(p) for p in [(2, 49), (77, 29), (116, 40), (-74, 41), (151, -34), (-46, -23)]], crs=4326)
route = gpd.GeoDataFrame(geometry=[shapely.LineString([(-75, 40), (0, 51), (77, 29), (140, 36)])], crs=4326)
c = create_flow_cartogram(world, "pop_est", options=MorphOptions(snapshot_every=10, show_progress=False), landmarks={"cities": cities, "route": route})
kw = dict(duration=3.0, fps=8, interpolation="linear", facecolor="pop_est", norm="log", figsize=(5, 5), title="iteration {iteration:.0f}")
for name, make in (
    ("map", lambda: animate_morph_history(c, show_axes=False, **{**kw, "figsize": (8, 4.5)})),
    ("fixed", lambda: animate_globe(c, view=(70, 20), **kw)),
    ("turning", lambda: animate_globe(c, view=(world[world.name == "Brazil"], (110, 30)), **kw)),
):
    t = time.time(); anim = make(); built = time.time() - t
    t = time.time(); save_animation(anim, f"{S}/{name}.gif", fps=8, dpi=90)
    print(f"{name}: build {built:.1f} s, save {time.time() - t:.1f} s (24 frames)")
    plt.close("all")
