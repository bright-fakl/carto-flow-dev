"""``python make_figures.py run before.pkl`` on main, the same with ``after.pkl`` on the branch, then
``python make_figures.py draw before.pkl after.pkl``."""

import pickle
import sys
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shapely

from carto_flow.geo_utils import geodesic_area, to_lonlat

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
ring = shapely.Point(0, 0).buffer(2e6).difference(shapely.Point(0, 0).buffer(5e5))

if sys.argv[1] == "run":
    out = to_lonlat(gpd.GeoSeries([ring], crs="+proj=laea +lat_0=90 +R=6371007"), split=False)
    pickle.dump((out.iloc[0], geodesic_area(out)[0]), open(sys.argv[2], "wb"))
else:
    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    axes[0].fill(*ring.exterior.xy, color="C0")
    axes[0].fill(*ring.interiors[0].xy, color="white")
    axes[0].set_aspect("equal")
    axes[0].set_title(f"input, seen from above the pole: {ring.area:.4g} m²")
    for ax, path, label in zip(axes[1:], sys.argv[2:4], ["main", "this pull request"]):
        geometry, area = pickle.load(open(path, "rb"))
        for part in shapely.get_parts(geometry):
            ax.fill(*part.exterior.xy, color="C0")
            for hole in part.interiors:
                ax.fill(*hole.xy, color="white")
        ax.set_ylim(60, 92)
        ax.set_title(f"{label}: {area:.4g} m²")
        ax.set_xlabel("longitude")
    fig.tight_layout()
    fig.savefig(HERE / "pole.png", dpi=90)
