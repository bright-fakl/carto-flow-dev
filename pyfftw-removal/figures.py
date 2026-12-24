"""Before/after figures for the pyFFTW to scipy.fft change.

Run once with PYTHONPATH set to the sources before the change and once after:
    python figures.py run before.pkl ; python figures.py run after.pkl
    python figures.py plot before.pkl after.pkl
"""

import pickle
import sys

import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.data import load_us_census
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.voronoi_cartogram import ElasticBoundary, RasterBackend, VoronoiOptions, create_voronoi_cartogram

def run(path):
    gdf = load_us_census()  # contiguous states, equal-area
    flow = create_flow_cartogram(gdf, "Population", options=MorphOptions(grid=256, show_progress=False))
    backend = RasterBackend(resolution=256, boundary=ElasticBoundary(strength=0.02), adjacency_spring=0.2)
    voronoi = create_voronoi_cartogram(
        gdf, weights="Population", backend=backend, options=VoronoiOptions(n_iter=100, show_progress=False)
    )
    out = {
        "input": list(gdf.geometry),
        "flow": list(flow.to_geodataframe().geometry),
        "voronoi": list(voronoi.to_geodataframe().geometry),
    }
    with open(path, "wb") as f:
        pickle.dump(out, f)


def plot(before_path, after_path):
    with open(before_path, "rb") as f:
        before = pickle.load(f)
    with open(after_path, "rb") as f:
        after = pickle.load(f)
    minx, miny, maxx, maxy = shapely.total_bounds(before["input"])
    width = max(maxx - minx, maxy - miny)
    titles = {"flow": "Flow cartogram, grid 256", "voronoi": "Voronoi, raster, elastic boundary, 100 iterations"}
    for key, title in titles.items():
        diff = max(
            shapely.hausdorff_distance(a, b, densify=0.1) for a, b in zip(before[key], after[key], strict=True)
        )
        print(f"{key}: largest region difference {diff / width:.2e} of the map width")
        fig, axes = plt.subplots(1, 3, figsize=(15, 4))
        for ax, data, label in zip(
            axes, [before["input"], before[key], after[key]], ["input", "before (pyFFTW)", "after (scipy.fft)"]
        ):
            for geom in data:
                for part in shapely.get_parts(geom):
                    ax.fill(*np.asarray(part.exterior.coords).T, facecolor="#dbe7f3", edgecolor="#33506e", lw=0.6)
            ax.set_title(label)
            ax.set_aspect("equal")
            ax.set_axis_off()
        fig.suptitle(title)
        fig.tight_layout()
        fig.savefig(f"{key}.png", dpi=110)


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(sys.argv[2])
    else:
        plot(sys.argv[2], sys.argv[3])
