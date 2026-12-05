"""Side-by-side figures of the tiles layout without and with a supplied adjacency matrix.

Same environment as measure.py.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon as MP

import harness as H
from lib import HAND, SEA, borders, key, matrix_of, pairs_of, random_edit, run, touching
from carto_flow.symbol_cartogram.adjacency import compute_adjacency

HERE = Path(__file__).resolve().parent
ADDED, REMOVED = "#007a1f", "#d4001a"


def labels(case, gdf):
    if "State Abbreviation" in gdf and case in ("states", "divisions", "regions"):
        return list(gdf["State Abbreviation"])
    if "County Name" in gdf:
        return [n.replace(" County", "").replace(" Planning Region", "")[:5] for n in gdf["County Name"]]
    return [n[:5] for n in gdf["name"]]


def colors(data):
    gdf = data["gdf"]
    if data["mode"] == "group_by":
        cmap = plt.get_cmap("tab10" if data["unit"].max() < 10 else "tab20")
        return [matplotlib.colors.to_hex(np.array(cmap(int(u))[:3]) * 0.45 + 0.55) for u in data["unit"]]
    c = np.array([g.centroid.coords[0] for g in gdf.geometry])
    c = (c - c.min(0)) / np.ptp(c, axis=0)
    return [matplotlib.colors.hsv_to_rgb(((np.arctan2(y - 0.5, x - 0.5) / (2 * np.pi)) % 1, 0.15 + 0.5 * min(np.hypot(x - 0.5, y - 0.5), 0.7), 0.97)) for x, y in c]


def line(ax, p, q, color, dashed):
    ax.plot([p[0], q[0]], [p[1], q[1]], color=color, lw=2.2, ls=(0, (3, 1.5)) if dashed else "-", zorder=3, alpha=0.85)
    ax.plot([p[0], q[0]], [p[1], q[1]], "o", color=color, ms=4, zorder=3)


def original_panel(ax, data, lab, col, marks, title):
    gdf = data["gdf"]
    geoms = list(shapely.make_valid(np.asarray(list(gdf.geometry), dtype=object)))
    for i, g in enumerate(geoms):
        for p in shapely.get_parts(g):
            if p.geom_type == "Polygon":
                ax.add_patch(MP(np.asarray(p.exterior.coords), fc=col[i], ec="#555555", lw=0.4))
    at = np.array([max(shapely.get_parts(g), key=lambda p: p.area).representative_point().coords[0] for g in geoms])
    for i, p in enumerate(at):
        ax.text(*p, lab[i], ha="center", va="center", fontsize=6.5, zorder=4)
    for pairs, color, dashed in marks:
        for a, b in pairs:
            line(ax, at[a], at[b], color, dashed)
    x0, y0, x1, y1 = shapely.total_bounds(geoms)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_title(title, fontsize=12)


def tile_panel(ax, data, lab, col, r, marks, title, limits):
    tr, centers = r["tr"], np.asarray(r["tr"].centers)
    for i, t in enumerate(r["where"]):
        ax.add_patch(MP(np.asarray(tr.polygons[t].exterior.coords), fc=col[i], ec="#555555", lw=0.6))
    for pairs, color, dashed in marks:
        for a, b in pairs:
            line(ax, centers[r["where"][a]], centers[r["where"][b]], color, dashed)
    for i, t in enumerate(r["where"]):
        # below the center, so that the lines between centers leave the label readable
        ax.text(centers[t][0], centers[t][1], lab[i], ha="center", va="center", fontsize=6.5, zorder=4,
                bbox=dict(fc=col[i], ec="none", pad=0.4, alpha=0.9))
    ax.set_xlim(limits[0], limits[2])
    ax.set_ylim(limits[1], limits[3])
    ax.set_title(title, fontsize=12)


def figure(name, data, panels, legend, suptitle, ncol=2):
    case = name.split("__")[0].replace("-", ":", 1) if name.startswith(("co-", "group-")) else name.split("__")[0]
    lab, col = labels(case, data["gdf"]), colors(data)
    runs = [p[1] for p in panels if p[1] is not None]
    pts = np.concatenate([np.asarray(r["tr"].centers)[r["where"]] for r in runs])
    step = np.sqrt(runs[0]["tr"].polygons[0].area)
    limits = [*(pts.min(0) - step), *(pts.max(0) + step)]
    nrow = int(np.ceil(len(panels) / ncol))
    aspect = np.clip((limits[3] - limits[1]) / (limits[2] - limits[0]), 0.6, 1.3)
    fig, axes = plt.subplots(nrow, ncol, figsize=(8 * ncol, 8 * aspect * nrow + 1), squeeze=False)
    for ax in axes.flat:
        ax.axis("off")
    for ax, (title, r, marks) in zip(axes.flat, panels):
        if r is None:
            original_panel(ax, data, lab, col, marks, title)
        else:
            tile_panel(ax, data, lab, col, r, marks, title, limits)
        ax.set_aspect("equal")
    fig.legend(handles=[Line2D([], [], color=c, lw=2.2, ls=(0, (3, 1.5)) if d else "-", label=t) for t, c, d in legend],
               loc="lower center", ncol=len(legend), fontsize=11, frameon=False)
    fig.suptitle(suptitle, fontsize=14)
    fig.tight_layout(rect=(0, 0.03, 1, 0.97))
    fig.savefig(HERE / f"fig_{name}.png", dpi=90)
    plt.close(fig)
    print(name, flush=True)


def count(r, pairs):
    return f"{len(touching(r, set(pairs)))}/{len(pairs)}"


def edit_figure(name, data, original, add, drop, suptitle, show_removed=True):
    """Original map, no matrix, unedited binary matrix, edited binary matrix; the edited links in every panel."""
    n = len(data["gdf"])
    add, drop = set(add), set(drop)
    supplied = (original - drop) | add
    runs = [("without matrix", run(data)), ("binary matrix of the borders, unedited", run(data, matrix_of(n, original))),
            ("binary matrix with the edits", run(data, matrix_of(n, supplied)))]
    marks = [(add, ADDED, False), (drop, REMOVED, True)]
    parts = lambda r: (f"added touching {count(r, add)}" + (f", removed touching {count(r, drop)}" if drop else "")
                       + f", other borders {count(r, original - drop)}")
    panels = [("original with the edited links", None, marks)] + [(f"{t}\n{parts(r)}", r, marks) for t, r in runs]
    legend = [("added link", ADDED, False)] + ([("removed link", REMOVED, True)] if drop else [])
    figure(name, data, panels, legend, suptitle)


def compare_figure(name, data, original, variants, suptitle):
    """Original map, no matrix, and each variant with the borders gained and lost against no matrix."""
    base = run(data)
    panels = [("original", None, []), (f"without matrix\nborders touching {count(base, original)}", base, [])]
    for title, mat in variants:
        r = run(data, mat)
        gained = touching(r, original) - touching(base, original)
        lost = touching(base, original) - touching(r, original)
        marks = [(gained, ADDED, False), (lost, REMOVED, True)]
        panels.append((f"{title}\nborders touching {count(r, original)} (gained {len(gained)}, lost {len(lost)})", r, marks))
    legend = [("border that touches only with the matrix", ADDED, False), ("border that touches only without it", REMOVED, True)]
    figure(name, data, panels, legend, suptitle)


run(H.load("pa"))  # compile once
states = H.load("states")
original, n = borders(states["gdf"]), len(states["gdf"])
names = list(states["gdf"]["State Name"])
idx = lambda pairs: [key(names.index(a), names.index(b)) for a, b in pairs]
edit_figure("states__hand-edits", states, original, idx(HAND["add"]), idx(HAND["remove"]), "US states, named links added and removed")
edit_figure("states__random-edits", states, original, *random_edit(n, original, 10, 0), "US states, 10 random links added and 10 removed (seed 0)")
compare_figure("states__geometric", states, original,
               [(f"geometric {m} matrix supplied unchanged", compute_adjacency(states["gdf"], mode=m)) for m in ("binary", "weighted")],
               "US states, the geometric adjacency supplied as the matrix")
for case, slug in (("co:Washington", "co-Washington"), ("co:South Carolina", "co-SouthCarolina")):
    data = H.load(case)
    o, m = borders(data["gdf"]), len(data["gdf"])
    edit_figure(f"{slug}__random-edits", data, o, *random_edit(m, o, 8, 0), f"{case[3:]} counties, 8 random links added and 8 removed (seed 0)")
europe = H.load("europe")
o = borders(europe["gdf"])
names_e = list(europe["gdf"]["name"])
sea = [key(names_e.index(a), names_e.index(b)) for a, b in SEA["all three"]]
edit_figure("europe__sea-links", europe, o, sea, [], "Europe, three links between separate land masses added")
for case, slug, title in (("divisions", "divisions", "US states grouped by division"), ("regions", "regions", "US states grouped by region"),
                          ("group:newengland", "group-newengland", "New England counties grouped by state"),
                          ("group:midatlantic", "group-midatlantic", "Mid-Atlantic counties grouped by state"),
                          ("group:southwest", "group-southwest", "Southwest counties grouped by state")):
    data = H.load(case)
    o = borders(data["gdf"])
    compare_figure(slug, data, o, [(f"geometric {m} matrix supplied", compute_adjacency(data["gdf"], mode=m)) for m in ("binary", "weighted")], title)

# the weight rule against the median rule used before, on matrices that are not binary
from carto_flow.symbol_cartogram.layouts.tiles import _links

used = _links.link_strengths


def median_rule(adjacency, n):
    m = np.maximum(adjacency, adjacency.T).astype(float)
    np.fill_diagonal(m, 0)
    values = m[np.triu(m, 1) > 0]
    return np.minimum(m / np.median(values), 1) if len(values) else m


for case, slug, mode, title in (("europe", "europe", "weighted", "Europe, weighted geometric matrix"),
                                ("states", "states", "area_weighted", "US states, area-weighted geometric matrix"),
                                ("africa", "africa", "area_weighted", "Africa, area-weighted geometric matrix")):
    data = H.load(case)
    o, mat = borders(data["gdf"]), compute_adjacency(data["gdf"], mode=mode)
    base = run(data)
    panels = [("original", None, []), (f"without matrix\nborders touching {count(base, o)}", base, [])]
    for name, rule in (("full weight at the median value", median_rule), ("full weight from 0.25 (used)", used)):
        _links.link_strengths = rule
        r = run(data, mat)
        marks = [(touching(r, o) - touching(base, o), ADDED, False), (touching(base, o) - touching(r, o), REMOVED, True)]
        panels.append((f"{name}\nborders touching {count(r, o)} (gained {len(marks[0][0])}, lost {len(marks[1][0])})", r, marks))
    _links.link_strengths = used
    legend = [("border that touches only with the matrix", ADDED, False), ("border that touches only without it", REMOVED, True)]
    figure(f"{slug}__rule", data, panels, legend, title)
