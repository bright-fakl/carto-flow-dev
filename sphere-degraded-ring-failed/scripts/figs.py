"""Input borders beside the returned results. Run from this directory with carto-flow of the branch on PYTHONPATH."""

import warnings

import matplotlib.pyplot as plt

from carto_flow.data import load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

warnings.simplefilter("ignore")
w = load_world()
w = w[(w.pop_est > 0) & (w.continent != "Seven seas (open ocean)") & (w.gdp_md_est > 0)].reset_index(drop=True)
CRS = "EPSG:8857"


def run(data, **options):
    r = create_flow_cartogram(data, "gdp_md_est", projection="sphere",
                              options=MorphOptions(show_progress=False, **options))
    e = r.get_errors()
    label = f"{r.status.value}, iterate {r.best_iteration}: mean {e.mean_error_pct:.3g} %, max {e.max_error_pct:.3g} %"
    print(options, r.niterations, label)
    return r.to_geodataframe(), label


def figure(name, data, rows):
    colors = [plt.get_cmap("tab20")(i % 20) for i in range(len(data))]
    borders = data.geometry.to_crs(CRS)
    fig, axes = plt.subplots(len(rows), 3, figsize=(16, 3.1 * len(rows)), squeeze=False)
    for row, (title, options) in enumerate(rows):
        panels = [(data, "input"),
                  run(data, stall_patience=None, n_iter=5000, **options),
                  run(data, **options)]
        heads = ["", f"{title}, 5000 iterations\n", f"{title}, default stop\n"]
        for ax, (frame, label), head in zip(axes[row], panels, heads, strict=True):
            frame.geometry.to_crs(CRS).plot(ax=ax, color=colors, edgecolor="k", linewidth=0.25)
            if label != "input":
                borders.boundary.plot(ax=ax, color="0.45", linewidth=0.3, zorder=3)
            ax.set_title(head + label, fontsize=10)
            ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(name, dpi=100)
    plt.close(fig)


figure("world.png", w, [(f"grid {g}, {c}", {"grid": g, "component_scaling": c})
                        for g, c in ((32, "none"), (64, "none"), (64, "flow"), (128, "none"))])
figure("asia.png", w[w.continent == "Asia"].reset_index(drop=True), [("Asia, grid 16", {"grid": 16})])
