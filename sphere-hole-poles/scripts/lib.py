import json, warnings, numpy as np, shapely
warnings.simplefilter("ignore")
from carto_flow.data import load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.flow_cartogram import sphere_rings as sr
from carto_flow.geo_utils.plane import RADIUS, to_plane

SPHERE = 4 * np.pi * RADIUS**2
THIN = 0.05  # isoperimetric quotient 4 pi A / P^2 below which a ring counts as a sliver


def world(weights="gdp"):
    w = load_world()
    w = w[(w.pop_est > 0) & (w.continent != "Seven seas (open ocean)") & (w.gdp_md_est > 0)].reset_index(drop=True)
    rng = np.random.default_rng(1)
    z = rng.standard_normal(len(w))
    w["v"] = {"gdp": w.gdp_md_est, "pop": w.pop_est, "equal": np.ones(len(w)),
              "logn1": np.exp(z), "logn2": np.exp(2 * z), "logn3": np.exp(3 * z)}[weights]
    return w


def overlap_percent(geoms):
    valid = shapely.make_valid(np.asarray(geoms, dtype=object))
    total = shapely.area(valid).sum()
    return float(100 * (total - shapely.area(shapely.union_all(valid))) / total)


def ring_thinness(rings):
    """Isoperimetric quotient of every exterior ring on the sphere."""
    p = sr._unit(rings.coords)
    out = []
    area = rings._ring_area + rings.whole * sr._SPHERE
    for r in np.flatnonzero(rings.exterior):
        a, b = rings.ring_off[r], rings.ring_off[r + 1]
        u = p[a:b]
        v = np.roll(u, -1, axis=0)
        per = RADIUS * np.arccos(np.clip((u * v).sum(1), -1, 1)).sum()
        out.append(4 * np.pi * abs(area[r]) / per**2 if per > 0 else 1.0)
    return np.array(out)


def state(rings, overlap=False):
    geoms = rings.geometries()
    area = rings._ring_area + rings.whole * sr._SPHERE
    out = {
        "invalid_regions": int((~shapely.is_valid(np.asarray(geoms, dtype=object))).sum()),
        "reversed_rings": int((rings.exterior & (area < 0)).sum()),
        "regions_no_area": int((rings.compute_areas() <= 0).sum()),
        "thin_rings": int((ring_thinness(rings) < THIN).sum()),
        "longest_edge_deg": float(np.degrees(rings.longest_edge() / RADIUS)),
    }
    if overlap:
        out["overlap_pct"] = overlap_percent(geoms)
    return out


class Probe:
    """Follows the rings of a sphere run: state every *every* iterations, first occurrences, raise."""

    def __init__(self, every=100, overlap=False, neutral=False):
        self.every, self.overlap, self.neutral = every, overlap, neutral
        self.it = 0
        self.first = {}
        self.series = []
        self.raised = None

    def __enter__(self):
        self.coords, self.density = sr.SphereRings.coords, sr.SphereRings.density
        probe, orig = self, self.coords

        def setter(rings, value):
            probe.it += 1
            try:
                orig.fset(rings, value)
            except ValueError:
                probe.raised = probe.it
                area_, turns = sr._ring_areas(value[:, 0], value[:, 1], rings.ring_off, rings.exterior)
                delta = (area_ - rings._ring_area) / sr._SPHERE
                whole = rings.whole - np.round(delta).astype(int)
                bad = (whole != 0) & ~(rings.exterior & (whole == 1)) & ~rings._closed_other_way(whole, turns)
                i = int(np.argmax(bad))
                probe.first["at_raise"] = {"turns": int(turns[i]), "whole": int(whole[i]), "exterior": bool(rings.exterior[i]),
                                           "signed_area": float(area_[i] / sr._SPHERE + whole[i]), "jump": float(delta[i])}
                raise
            area = rings.compute_areas()
            if "no_area" not in probe.first and (area <= 0).any():
                probe.first["no_area"] = probe.it
            if "reversed_ring" not in probe.first and (rings.exterior & (rings._ring_area + rings.whole * sr._SPHERE < 0)).any():
                probe.first["reversed_ring"] = probe.it
            if probe.it % probe.every == 0:
                s = state(rings, probe.overlap)
                probe.series.append({"it": probe.it, **s})
                if "invalid" not in probe.first and s["invalid_regions"]:
                    probe.first["invalid"] = probe.it

        sr.SphereRings.coords = property(orig.fget, setter)
        if self.neutral:  # a region without area takes the mean density instead of zero
            def density(rings, values, mean_density, grid):
                real = rings.compute_areas
                fixed = real()
                values = np.where(fixed > 0, values, mean_density * 1.0)
                rings.compute_areas = lambda *a, **k: np.where(fixed > 0, fixed, 1.0)
                try:
                    return probe.density(rings, values, mean_density, grid)
                finally:
                    del rings.compute_areas

            sr.SphereRings.density = density
        return self

    def __exit__(self, *a):
        sr.SphereRings.coords, sr.SphereRings.density = self.coords, self.density


def run(gdf, probe, **options):
    o = MorphOptions(show_progress=False, **options)
    with probe:
        try:
            r = create_flow_cartogram(gdf, "v", projection="sphere", options=o)
        except ValueError as e:
            return None, {"raised_at": probe.raised, "error": str(e)[:80], "first": probe.first, "series": probe.series}
    e = r.get_errors()
    hist = r.convergence
    return r, {"status": r.status.value, "iterations": probe.it, "best": r.snapshots.best_iteration,
               "mean_pct": e.mean_error_pct, "max_pct": e.max_error_pct, "first": probe.first, "series": probe.series}
