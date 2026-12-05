"""Inputs of the tile_count and group_by comparison."""
import sys
from pathlib import Path

import numpy as np
import shapely

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "tile-layout-pr"))
import compare as C  # noqa: E402

from carto_flow.data import load_us_census, load_world  # noqa: E402

NEW_ENGLAND = ["Connecticut", "Maine", "Massachusetts", "New Hampshire", "Rhode Island", "Vermont"]


def shares(values, total):
    """Whole tile counts proportional to values, at least 1 each, summing to total (largest remainder)."""
    v = np.asarray(values, float)
    exact = v / v.sum() * total
    n = np.maximum(np.floor(exact).astype(int), 1)
    while n.sum() < total:
        n[np.argmax(exact - n)] += 1
    while n.sum() > total:
        n[np.argmax(np.where(n > 1, n - exact, -np.inf))] -= 1
    return n


def load(case):
    """gdf, mode ('tile_count' or 'group_by'), column, group index of each row, group labels, member labels."""
    if case == "seats":
        d = C.load_case("districts")
        g = d["states"].copy()
        return dict(gdf=g, mode="tile_count", col="nd", labels=list(g["State Abbreviation"]))
    if case == "europe-pop":
        d = C.load_case("europe")
        g = d["gdf"].copy(); g["n"] = shares(g.pop_est, 150)
        return dict(gdf=g, mode="tile_count", col="n", labels=d["labels"])
    if case == "samerica-pop":
        w = load_world()
        g = w[w.continent == "South America"].to_crs("ESRI:102033").reset_index(drop=True)
        g["n"] = shares(g.pop_est, 70)
        return dict(gdf=g, mode="tile_count", col="n", labels=C.short_labels(g["name"]))
    if case == "districts":
        g = C.load_case("districts")["gdf"]
        col, member = "State Name", None
    elif case == "divisions":
        g = load_us_census(population=True, contiguous_only=True).reset_index(drop=True)
        col, member = "Division", list(g["State Abbreviation"])
    else:  # new-england counties by state
        g = load_us_census(level="county", population=True, contiguous_only=True, simplify=1000)
        g = g[g["State Name"].isin(NEW_ENGLAND)].to_crs("ESRI:102003").reset_index(drop=True)
        col, member = "State Name", [n[:4] for n in g["County Name"]]
    names = list(dict.fromkeys(g[col]))
    group = np.array([names.index(v) for v in g[col]])
    if col == "State Name":
        ab = dict(zip(g["State Name"], g["State Abbreviation"]))
        glabels = [ab[n] for n in names]
    else:
        glabels = [str(n)[:10] for n in names]
    return dict(gdf=g, mode="group_by", col=col, group=group, labels=glabels, member=member)


CASES = ["seats", "europe-pop", "samerica-pop", "districts", "divisions", "newengland"]


def geometries(gdf):
    return list(shapely.make_valid(np.asarray(list(gdf.geometry), dtype=object)))
