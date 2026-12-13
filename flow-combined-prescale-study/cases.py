"""Inputs and measures shared by the runs of tests 39 on."""

import sys
import warnings

sys.path.insert(0, "../flow-prescale-study")
sys.path.insert(0, ".")
import numpy as np
import shapely

import make_figures as M
from carto_flow.data import load_us_census, load_world
from carto_flow.geo_utils import densify_coverage

warnings.filterwarnings("ignore", category=UserWarning)

WATCH = {
    "world": ["Antarctica", "Greenland", "Australia", "Canada", "Russia", "Argentina", "South Africa", "Japan"],
    "us": ["Alaska", "Hawaii", "Texas", "California", "Michigan"],
}


def load(name):
    """geometries, values, names"""
    if name == "counties":
        df = load_us_census(level="county", contiguous_only=False).to_crs("EPSG:9311")
        return list(df.geometry.values), df["Population"].values.astype(float), list(df["County Name" if "County Name" in df else "NAME"].values)
    C = M.load_case(name)
    return list(C["geoms"]), np.asarray(C["values"], float), list(C["names"])


def big(g):
    return max(shapely.get_parts(shapely.make_valid(g)), key=lambda p: p.area)


def score(before, after):
    """Shape score of the largest polygon (1: unchanged)."""
    a, b = big(before), big(after)
    return round(float(M.iou_similarity(M.normalize(a), M.normalize(b))), 2) if b.area > 0 else 0.0


def measures(case, geoms, names, cart, info, overlap=True):
    out = list(cart.get_geometry())
    row = dict(
        it=cart.niterations,
        status=cart.status.name.lower(),
        max_err=float(f"{cart.get_errors().max_error_pct:.3g}"),
        invalid=sum(not g.is_valid for g in out),
        groups=info.get("groups"),
        width_km=info.get("width") and round(info["width"] / 1000, 2),
        seconds=round(info["seconds"], 1),
    )
    if overlap:
        row["overlap_pct"] = float(f"{100 * M.overlap(out)[0]:.2g}")
    row["shape"] = {n: score(geoms[names.index(n)], out[names.index(n)]) for n in WATCH.get(case, []) if n in names}
    return out, row
