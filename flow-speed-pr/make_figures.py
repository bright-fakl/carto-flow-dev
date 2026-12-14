"""Outline sampling of the component field at a sixth (as now) and a third of the blend width, on complete morphs.

``python make_figures.py`` draws ``sampling.png``."""

import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shapely

from carto_flow.data import load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.flow_cartogram import component_flow, sphere_component_flow

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
colors = {"Russia": "#17becf", "United States of America": "#2ca02c", "Canada": "#bcbd22", "Greenland": "#e377c2",
          "Australia": "#ff7f0e", "Brazil": "#9467bd", "India": "#d62728", "China": "#8c564b"}
world = load_world()
names = list(world[next(c for c in world.columns if c.lower() in ("name", "admin"))])
column = next(c for c in world.columns if "pop" in c.lower())

fig, axes = plt.subplots(3, 2, figsize=(17, 13))
for side, (domain, frame) in enumerate((("sphere", world), ("plane", world.to_crs("ESRI:54030")))):
    runs = [("input", frame)]
    for label, spacing in (("width / 6 (as now)", 1 / 6), ("width / 3", 1 / 3)):
        component_flow._SPACING = sphere_component_flow._SPACING = spacing
        r = create_flow_cartogram(frame, column, projection="sphere" if domain == "sphere" else None,
                                  options=MorphOptions(component_scaling="flow", grid=512, n_iter=2000, show_progress=False))
        e = r.get_errors()
        runs.append((f"{domain}, {label}: {r.niterations} iterations, max error {e.max_error_pct:.1f} %", r.to_geodataframe()))
        print(domain, label, r.status.name, r.niterations, round(e.max_error_pct, 2), round(e.mean_log_error, 4))
    for ax, (title, gdf) in zip(axes[:, side], runs):
        for name, geometry in zip(names, gdf.geometry):
            for part in shapely.get_parts(geometry):
                ax.fill(*part.exterior.xy, color=colors.get(name, "#ccc"), ec="#333", lw=0.3)
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=11)
fig.tight_layout()
fig.savefig(HERE / "sampling.png", dpi=90)
