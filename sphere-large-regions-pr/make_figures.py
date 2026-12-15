"""``python make_figures.py run before.pkl`` on main, then ``python make_figures.py draw before.pkl`` on the branch."""

import pickle
import sys
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shapely

from carto_flow.noncontiguous_cartogram import create_noncontiguous_cartogram

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent


def box(*bounds):
    return shapely.segmentize(shapely.box(*bounds), 5.0)


land = [box(x, y, x + 60, y + 40) for x in (-60, 0) for y in (-40, 0)]
ocean = box(-180, -90, 180, 90).difference(shapely.union_all(land))
data = gpd.GeoDataFrame({"v": [4.0, 1.0, 1.0, 1.0, 1.0]}, geometry=[ocean, *land], crs=4326)
colors = ["C0", "C1", "C2", "C3", "C4"]

if sys.argv[1] == "run":
    result = create_noncontiguous_cartogram(data, "v", projection="sphere").to_geodataframe()
    pickle.dump(result, open(sys.argv[2], "wb"))
else:
    from carto_flow.geo_utils import equal_area_crs

    before = pickle.load(open(sys.argv[2], "rb"))
    try:
        create_noncontiguous_cartogram(data, "v", projection="sphere")
    except ValueError as error:
        print(error)
    other = create_noncontiguous_cartogram(data, "v", projection=equal_area_crs()).to_geodataframe()
    fig, axes = plt.subplots(1, 3, figsize=(16, 3.6))
    for ax, frame, title in zip(
        axes,
        [data, before, other.to_crs(4326)],
        ["input", "main, projection='sphere'", "this pull request: the suggested projection=equal_area_crs()"],
    ):
        frame.plot(ax=ax, color=colors, edgecolor="black", linewidth=0.5)
        ax.set_title(title)
        ax.set_xlim(-180, 180)
        ax.set_ylim(-90, 90)
    fig.tight_layout()
    fig.savefig(HERE / "ocean.png", dpi=90)
