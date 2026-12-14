"""Plain morph, "prescale" and "flow" on several inputs: runs, measures and figures.

    python run.py run CASE [CASE ...]     run the three modes of each case, at each of its grids
    python run.py figures                 draw figures/ and write table.md and results.json from the runs

The runs are cached in results/ beside this script, or in the folder named by the environment variable RESULTS.
"""

import json
import math
import os
import pathlib
import pickle
import sys
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
import shapely.affinity

from carto_flow.data import load_us_census, load_world
from carto_flow.flow_cartogram import MorphOptions, morph_geometries
from carto_flow.geo_utils import densify_coverage
from carto_flow.geo_utils.components import compute_polygon_components

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = pathlib.Path(os.environ.get("RESULTS", HERE / "results"))
FIGURES = HERE / "figures"
MODES = {"plain": "none", "prescale": "prescale", "flow": "flow"}
STATES = {
    "hawaii": ["15"],
    "alaska": ["02"],
    "newengland": ["09", "23", "25", "33", "44", "50"],
    "pacificnw": ["53", "41"],
    "greatlakes": ["26", "55"],
    "iowa": ["19"],
}
COUNTRIES = {
    "caribbean": (["Cuba", "Haiti", "Dominican Rep.", "Jamaica", "Puerto Rico", "Bahamas", "Trinidad and Tobago"], 18, -73),
    "seasia": (["Indonesia", "Malaysia", "Philippines", "Brunei", "Timor-Leste", "Papua New Guinea", "Thailand",
                "Vietnam", "Cambodia", "Laos", "Myanmar", "Taiwan", "Japan"], 8, 118),
}  # fmt: skip
CASES = {  # label, grids
    "world": ("World countries", (256, 512)),
    "us": ("US states with Alaska, Hawaii, Puerto Rico", (256, 512)),
    "conus": ("Contiguous US states", (256, 512)),
    "caribbean": ("Caribbean countries", (512,)),
    "seasia": ("South-East Asian countries", (512,)),
    "hawaii": ("Counties of Hawaii", (256, 512)),
    "alaska": ("Boroughs of Alaska", (512,)),
    "newengland": ("Counties of New England", (512,)),
    "pacificnw": ("Counties of Washington and Oregon", (512,)),
    "greatlakes": ("Counties of Michigan and Wisconsin", (512,)),
    "iowa": ("Counties of Iowa (one landmass)", (512,)),
}
FIGURE_GROUPS = {
    "world": ["world"],
    "us": ["us", "conus"],
    "island_countries": ["caribbean", "seasia"],
    "counties_islands": ["hawaii", "alaska"],
    "counties_mainland": ["newengland", "pacificnw", "greatlakes", "iowa"],
}


def load(case):
    """geometries, values"""
    if case == "world":
        df = densify_coverage(load_world().to_crs("ESRI:54009"), 50_000)
        return list(df.geometry), df["pop_est"].values.astype(float)
    if case in ("us", "conus"):
        df = load_us_census(population=True, contiguous_only=case == "conus").to_crs("EPSG:9311")
        return list(df.geometry), df["Population"].values.astype(float)
    if case in COUNTRIES:
        names, lat, lon = COUNTRIES[case]
        df = load_world().set_index("name").loc[names].reset_index()
        df = densify_coverage(df.to_crs(f"+proj=laea +lat_0={lat} +lon_0={lon}"), 25_000)
        return list(df.geometry), df["pop_est"].values.astype(float)
    df = load_us_census(level="county", contiguous_only=False).to_crs("EPSG:9311")
    df = df[df["STATE"].isin(STATES[case])]
    return list(df.geometry), df["Population"].values.astype(float)


def largest(geometry):
    return max(shapely.get_parts(shapely.make_valid(geometry)), key=lambda p: p.area)


def normalized(g):
    c, k = g.centroid, 1 / math.sqrt(g.area)
    return shapely.affinity.affine_transform(g, [k, 0, 0, k, -k * c.x, -k * c.y])


def shape_score(before, after):
    """Intersection over union of the largest polygons after the best similarity alignment (1: unchanged)."""
    before, after = largest(before), largest(after)
    if not after.area > 0:
        return 0.0
    a = shapely.simplify(normalized(before), 0.002)
    b = shapely.simplify(normalized(after), 0.002)

    def iou(angle):
        turned = shapely.affinity.rotate(b, angle, origin=(0, 0))
        common = shapely.make_valid(a).intersection(shapely.make_valid(turned)).area
        return common / (a.area + turned.area - common)

    best = max((iou(t), t) for t in np.arange(0, 360, 5))
    for step in (1.0, 0.2):
        best = max([best] + [(iou(best[1] + d), best[1] + d) for d in np.arange(-5, 5.01, 1) * step])
    return float(best[0])


def overlap(geometries):
    """Overlapping area as a percentage of the total area."""
    g = shapely.make_valid(np.array(geometries, dtype=object))
    a, b = shapely.STRtree(g).query(g, predicate="intersects")
    keep = a < b
    return float(100 * shapely.area(shapely.intersection(g[a[keep]], g[b[keep]])).sum() / shapely.area(g).sum())


def run(case):
    geometries, values = load(case)
    labels, components = compute_polygon_components(geometries)
    for grid in CASES[case][1]:
        for mode, scaling in MODES.items():
            path = RESULTS / f"{case}_{grid}_{mode}.pkl"
            if path.exists():
                continue
            options = MorphOptions(grid=grid, n_iter=2000, component_scaling=scaling, show_progress=False)
            result = morph_geometries(geometries, values, options=options)
            out = list(result.get_geometry())
            errors = result.get_errors()
            scores = [shape_score(a, b) for a, b in zip(geometries, out, strict=True)]
            record = dict(
                case=case, grid=grid, mode=mode, components=len(components), regions=len(geometries),
                status=result.status.name.lower(), iterations=result.niterations,
                max_error=float(errors.max_error_pct), mean_error=float(errors.mean_error_pct),
                invalid=int(sum(not g.is_valid for g in out)), overlap=overlap(out),
                shape=float(np.mean(scores)), poor=int(sum(s < 0.4 for s in scores)), out=out,
            )  # fmt: skip
            path.write_bytes(pickle.dumps(record))
            print({k: v for k, v in record.items() if k != "out"}, flush=True)


def draw(ax, geometries, title, extent):
    colors = plt.get_cmap("tab20")
    for k, g in enumerate(geometries):
        for p in shapely.get_parts(g):
            if p.geom_type == "Polygon" and not p.is_empty:
                x, y = np.array(p.exterior.coords).T
                ax.fill(x, y, color=colors(k % 20), lw=0.15 if len(geometries) > 150 else 0.3, ec="black")
    ax.set_title(title, fontsize=9)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])


def figures():
    FIGURES.mkdir(exist_ok=True)
    records = {p.stem: pickle.loads(p.read_bytes()) for p in sorted(RESULTS.glob("*.pkl"))}
    width = 4.8
    for name, cases in FIGURE_GROUPS.items():
        rows = []
        for case in cases:
            for grid in CASES[case][1]:
                row = [records.get(f"{case}_{grid}_{mode}") for mode in MODES]
                if all(row):
                    rows.append((case, grid, load(case)[0], row))
        # the Hawaiian islets reach 2000 km from the main islands: the same rows again, cropped to the main islands
        rows = [(*row, False) for row in rows] + [(*row, True) for row in rows if row[0] == "hawaii"]
        extents, heights = [], []
        for _, _, geometries, row, zoom in rows:
            everything = np.array(geometries + [g for r in row for g in r["out"]], dtype=object)
            if zoom:
                parts = shapely.get_parts(np.array(geometries, dtype=object))
                everything = parts[np.argsort(shapely.area(parts))[-7:]]
            x0, y0, x1, y1 = shapely.total_bounds(everything)
            margin = 0.02 * max(x1 - x0, y1 - y0)
            extents.append((x0 - margin, x1 + margin, y0 - margin, y1 + margin))
            heights.append(min(max((y1 - y0) / (x1 - x0), 0.35), 1.4) * width + 0.6)
        fig, axes = plt.subplots(len(rows), 4, figsize=(4 * width, sum(heights)), squeeze=False,
                                 constrained_layout=True, gridspec_kw=dict(height_ratios=heights))  # fmt: skip
        for i, (case, grid, geometries, row, zoom) in enumerate(rows):
            label = CASES[case][0] + (", main islands" if zoom else "")
            draw(axes[i, 0], geometries, f"{label}\ninput, grid {grid}", extents[i])
            for j, r in enumerate(row, 1):
                title = (f"{r['mode']}: {r['status']}, {r['iterations']} it\nerror max {r['max_error']:.3g}% mean "
                         f"{r['mean_error']:.2g}%, invalid {r['invalid']}, shape {r['shape']:.3f}")  # fmt: skip
                draw(axes[i, j], r["out"], title, extents[i])
        fig.savefig(FIGURES / f"{name}.png", dpi=90)
        plt.close(fig)

    table = ["| input | grid | components | mode | status | it | max error % | mean error % | invalid | overlap % | "
             "mean shape | shape below 0.4 |", "|---" * 12 + "|"]  # fmt: skip
    data = []
    for case, (label, grids) in CASES.items():
        for grid in grids:
            for mode in MODES:
                r = records.get(f"{case}_{grid}_{mode}")
                if r is None:
                    continue
                data.append({k: v for k, v in r.items() if k != "out"})
                table.append(
                    f"| {label} | {grid} | {r['components']} | {mode} | {r['status']} | {r['iterations']} "
                    f"| {r['max_error']:.3g} | {r['mean_error']:.3g} | {r['invalid']} | {r['overlap']:.2g} "
                    f"| {r['shape']:.3f} | {r['poor']} |"
                )
    (HERE / "table.md").write_text("\n".join(table) + "\n")
    (HERE / "results.json").write_text(json.dumps(data, indent=1) + "\n")


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    RESULTS.mkdir(exist_ok=True)
    if sys.argv[1] == "figures":
        figures()
    else:
        for case in sys.argv[2:]:
            run(case)
