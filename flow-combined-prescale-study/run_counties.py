"""Counties and archipelagos with the fit and the width floor (plan.md, "Before implementation", check 5).

    uv run python run_counties.py case grid [variant ...]

Cases: county sets (bundled US census, EPSG:9311; also "contiguous" and "all" counties) and two island groups of the bundled world data, in an equal-area
projection centered on the group. Component variants: blend width from the total land area, at least 1.5 cells, full
share. Writes counties_<case>_<grid>.png and .pkl (runs already in the .pkl are kept unless named again).
"""

import math
import os
import pickle
import sys
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

import cases
import gcomp
from carto_flow.data import load_us_census, load_world
from carto_flow.geo_utils import densify_coverage
from run_synth import overlap

warnings.filterwarnings("ignore")
BASE = dict(width="total", floor_cells=1.5)
FIT = dict(BASE, motion="fit")
VARIANTS = {
    "plain": dict(off=True),
    "fit 0.163": FIT,
    "fit 0.65": dict(FIT, fit_reach=0.65),
    "push": BASE,
    "fit 0.163, delivered": dict(FIT, delivered=True),
    "fit 0.163, small own": dict(FIT, small="own"),
    "one component, log input": dict(FIT),  # no component scaling: only the solver input of the component modes
}
STATES = {
    "hawaii": ["15"],
    "newengland": ["09", "23", "25", "33", "44", "50"],
    "pacificnw": ["53", "41"],
    "greatlakes": ["26", "55"],
    "alaska": ["02"],
}
COUNTRIES = {
    "caribbean": (["Cuba", "Haiti", "Dominican Rep.", "Jamaica", "Puerto Rico", "Bahamas", "Trinidad and Tobago"], 18, -73),
    "seasia": (["Indonesia", "Malaysia", "Philippines", "Brunei", "Timor-Leste", "Papua New Guinea", "Thailand", "Vietnam",
                "Cambodia", "Laos", "Myanmar", "Taiwan", "Japan"], 8, 118),
}


def load(case):
    if case in COUNTRIES:
        names, lat, lon = COUNTRIES[case]
        df = load_world()
        df = df.set_index("name").loc[names].reset_index()
        df = densify_coverage(df.to_crs(f"+proj=laea +lat_0={lat} +lon_0={lon}"), 25_000)
        return list(df.geometry), df["pop_est"].values.astype(float), names
    df = load_us_census(level="county", contiguous_only=False).to_crs("EPSG:9311")
    states = STATES.get(case, [s for s in df["STATE"].unique() if s not in ("02", "15", "72")] if case == "contiguous" else None)
    if states is not None:
        df = df[df["STATE"].isin(states)]
    names = [f"{a} {b}" for a, b in zip(df["County Name"], df["State Abbreviation"])]
    return list(df.geometry), df["Population"].values.astype(float), names


def draw(ax, geoms, color, title):
    for g, k in zip(geoms, color):
        for p in shapely.get_parts(shapely.make_valid(g)):
            if p.geom_type == "Polygon":
                ax.fill(*np.array(p.exterior.coords).T, color=plt.get_cmap("tab20")(k % 20), lw=0.15 if len(geoms) > 500 else 0.3, ec="black")
    ax.set_title(title, fontsize=10)
    ax.set_aspect("equal")
    ax.axis("off")


if __name__ == "__main__":
    case, grid = sys.argv[1], int(sys.argv[2])
    todo = sys.argv[3:] or list(VARIANTS)[:4]
    geoms, values, names = load(case)
    path = f"counties_{case}_{grid}.pkl"
    keep = pickle.load(open(path, "rb")) if os.path.exists(path) else {}
    width = gcomp.block_width(geoms, "total")
    comp_of, region_of = gcomp.components(geoms, width, 2.66 * width)
    part_area = shapely.area(shapely.get_parts(np.array(geoms, dtype=object)))
    # color of a region: the component of its largest polygon
    color = [comp_of[np.flatnonzero(region_of == r)][np.argmax(part_area[region_of == r])] for r in range(len(geoms))]
    keep["input"] = dict(out=geoms, color=color, components=int(comp_of.max() + 1))
    print(f"{case}: {len(geoms)} regions, {len(comp_of)} polygons, {comp_of.max() + 1} components, "
          f"{shapely.get_num_coordinates(np.array(geoms, dtype=object)).sum()} vertices, "
          f"sqrt(land area) {math.sqrt(part_area.sum()) / 1000:.0f} km, width before the floor {width / 1000:.1f} km", flush=True)
    for label in todo:
        try:
            kw = dict(VARIANTS[label])
            if label.startswith("one component"):
                kw["comps"] = (np.zeros(len(comp_of), int), region_of)
            cart, info = gcomp.morph(geoms, values, grid=grid, n_iter=2000, **kw)
        except Exception as ex:
            print(f"{case} {grid} {label:22s} FAILED {type(ex).__name__}: {ex}"[:300], flush=True)
            keep.pop(label, None)
            continue
        out = list(cart.get_geometry())
        errors = cart.get_errors()
        scores = np.array([cases.score(a, b) for a, b in zip(geoms, out)])
        row = dict(status=cart.status.name.lower(), it=cart.niterations, max=float(errors.max_error_pct),
                   mean=float(errors.mean_error_pct), invalid=sum(not g.is_valid for g in out), overlap=float(overlap(out)),
                   seconds=info["seconds"], field=info.get("field_seconds", 0.0), shape=float(scores.mean()),
                   poor=int((scores < 0.4).sum()), scores=scores, width=info.get("width"))
        print(f"{case} {grid} {label:22s} {row['status']}, {row['it']} it, max {row['max']:.3g}%, mean {row['mean']:.3g}%, "
              f"invalid {row['invalid']}, overlap {row['overlap']:.2g}%, mean shape {row['shape']:.3f}, below 0.4: {row['poor']}, "
              f"{row['seconds']:.0f} s ({row['field']:.0f} s field)", flush=True)
        keep[label] = dict(row, out=out)
        pickle.dump(keep, open(path, "wb"))

    shown = [x for x in VARIANTS if x in keep]
    rows = math.ceil(len(shown) / 2)
    xmin, ymin, xmax, ymax = shapely.total_bounds(np.array(geoms, dtype=object))
    aspect = min(max((ymax - ymin) / (xmax - xmin), 0.45), 1.6)
    fig, axes = plt.subplots(rows, 3, figsize=(21, 7 * aspect * rows), squeeze=False, constrained_layout=True)
    for ax in axes.ravel():
        ax.axis("off")
    for r in range(rows):  # the input outlines in the first column of every row
        draw(axes[r, 0], geoms, color, "input")
        for c, label in enumerate(shown[2 * r : 2 * r + 2], 1):
            v = keep[label]
            draw(axes[r, c], v["out"], color,
                 f"{label}: {v['status']}, max {v['max']:.3g}%, invalid {v['invalid']}, mean shape {v['shape']:.3f}")
    fig.suptitle(f"{case}, {grid} cells; color: component")
    fig.savefig(f"counties_{case}_{grid}.png", dpi=90)
