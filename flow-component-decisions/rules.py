"""Variants of rule 3 (a small separate piece) on top of the library's polygon components."""

import numpy as np
import shapely
from scipy.spatial import cKDTree

from carto_flow.geo_utils import components as C

SMALL = C._SMALL_WIDTH


def library_labels(geometries, sphere_radius=None, small=SMALL):
    C._SMALL_WIDTH = small
    try:
        return C.compute_polygon_components(geometries, sphere_radius=sphere_radius)[0]
    finally:
        C._SMALL_WIDTH = SMALL


def pieces(geometries, sphere_radius=None):
    """The small pieces that rule 3 moves to the region's largest polygon: (members, region, largest, gap)."""
    geometries = list(geometries)
    parts, region = shapely.get_parts(np.asarray(geometries, dtype=object), return_index=True)
    own = library_labels(geometries, sphere_radius, 0.0)
    attach = library_labels(geometries, sphere_radius)
    area = shapely.area(parts)
    largest = {r: max(np.flatnonzero(region == r), key=lambda i: area[i]) for r in np.unique(region)}
    out = []
    for k in np.unique(own):
        members = np.flatnonzero(own == k)
        if len(np.unique(region[members])) != 1:
            continue
        big = largest[region[members[0]]]
        if own[big] == k or attach[members[0]] != attach[big]:
            continue
        host = np.flatnonzero((own == own[big]) & (region == region[members[0]]))
        out.append((members, int(region[members[0]]), int(big), gap(parts[members], parts[host], sphere_radius)))
    return out, own, attach


def gap(a, b, sphere_radius=None):
    """Distance between two sets of polygons."""
    if sphere_radius is None:
        return float(shapely.distance(shapely.union_all(a), shapely.union_all(b)))
    spacing = 5e3 / sphere_radius
    p = np.concatenate([C._outline_on_sphere(x, sphere_radius, spacing) for x in a])
    q = np.concatenate([C._outline_on_sphere(x, sphere_radius, spacing) for x in b])
    chord = cKDTree(q).query(p)[0].min()
    return 2.0 * sphere_radius * float(np.arcsin(min(chord / 2.0, 1.0)))


def near_split(geometries, sphere_radius=None):
    """"own", and every small polygon that another component is nearer to than the rest of its own leaves it."""
    geometries = list(geometries)
    parts, region = shapely.get_parts(np.asarray(geometries, dtype=object), return_index=True)
    own = labels(geometries, "own", sphere_radius)
    area = shapely.area(parts)
    total = shapely.area(np.asarray(geometries, dtype=object)).sum()
    tolerance = C.contact_tolerance(geometries)
    if sphere_radius is None:
        borders = C.find_bordering_pairs(list(parts), buffer=tolerance, min_length=tolerance)
        borders = [(i, j) for i, j, _ in borders]
    else:
        borders = C._periodic_pairs(list(parts), tolerance, 2.0 * np.pi * sphere_radius)
        points = [C._outline_on_sphere(p, sphere_radius, 2e4 / sphere_radius) for p in parts]
    shared = np.zeros(len(parts), bool)
    for i, j in borders:
        if region[i] != region[j]:
            shared[i] = shared[j] = True
    largest = {max(np.flatnonzero(region == r), key=lambda i: area[i]) for r in np.unique(region)}
    out = own.copy()
    for i in np.flatnonzero((area < SMALL**2 * total) & ~shared):
        same = own == own[i]
        if i in largest or same.sum() == 1:
            continue
        same[i] = False
        if sphere_radius is None:
            d = shapely.distance(parts[i], parts)
        else:
            tree = cKDTree(points[i])
            d = np.array([tree.query(p)[0].min() for p in points])
            d[i] = np.inf
        other = own != own[i]
        if other.any() and d[other].min() < d[same].min():
            out[i] = out.max() + 1
    return np.unique(out, return_inverse=True)[1]


def labels(geometries, rule, sphere_radius=None):
    """Component of every polygon. rule: "attach", "own", or a number: attach below that gap, as a fraction of
    sqrt(total land area)."""
    if rule == "attach":
        return library_labels(geometries, sphere_radius)
    if rule == "near":
        return near_split(geometries, sphere_radius)
    found, own, _ = pieces(geometries, sphere_radius)
    if rule != "own":
        limit = rule * np.sqrt(shapely.area(np.asarray(list(geometries), dtype=object)).sum())
        own = own.copy()
        for members, _, big, distance in found:
            if distance < limit:
                own[members] = own[big]
    return np.unique(own, return_inverse=True)[1]
