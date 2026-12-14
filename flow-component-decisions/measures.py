"""What the island rules do to the pieces they treat differently, and to St. Lawrence Island."""
import math

import numpy as np
import shapely

from common import RADIUS, RULES, flat_case, from_plane, rules, so, sphere_case
from figures import load


def center(part, sphere):
    """Centroid; on the sphere as a unit vector."""
    if not sphere:
        return np.array(part.centroid.coords[0])
    lon, lat = np.radians(from_plane([part])[0].representative_point().coords[0])
    return np.array([math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)])


def distance(a, b, sphere):
    if sphere:
        return RADIUS * math.acos(np.clip(a @ b, -1, 1))
    return float(np.hypot(*(a - b)))


def parts_of(geoms):
    return shapely.get_parts(np.asarray(geoms, dtype=object), return_index=True)


def pieces_table(domain, case, grid, form):
    """For the pieces that rule 3 attaches: distance to the region's largest polygon, after over before, the largest
    polygon's change of length scale taken out."""
    sphere = domain == "sphere"
    geoms = (sphere_case if sphere else flat_case)(case)[0]
    found = rules.pieces(geoms, RADIUS if sphere else None)[0]
    if not found:
        return
    before, region = parts_of(geoms)
    for rule in RULES:
        r = load(domain, case, grid, form, rule)
        if r is None:
            continue
        after = parts_of(r["plane"])[0]
        if len(after) != len(before):
            print(f"  {domain} {case} {grid} {rule}: polygon count {len(before)} -> {len(after)}, not measured")
            continue
        stretch = []
        for members, _, big, _ in found:
            p = max(members, key=lambda i: before[i].area)
            scale = math.sqrt(after[big].area / before[big].area)
            d0 = distance(center(before[p], sphere), center(before[big], sphere), sphere)
            d1 = distance(center(after[p], sphere), center(after[big], sphere), sphere)
            stretch.append(d1 / (d0 * scale))
        s = np.array(stretch)
        print(f"  {domain} {case} {grid} {form} {str(rule):6s}: {len(s)} pieces, distance ratio median {np.median(s):.2f}, "
              f"range {s.min():.2f} to {s.max():.2f}", flush=True)


def elongation(polygon):
    """Long over short side of the smallest rectangle around a polygon."""
    xy = np.array(shapely.minimum_rotated_rectangle(polygon).exterior.coords)
    sides = np.hypot(*np.diff(xy, axis=0).T)[:2]
    return float(sides.max() / max(sides.min(), 1e-9))


def island(grid):
    """St. Lawrence Island in the sphere world runs."""
    names, geoms, _ = so.load("world")
    before, region = parts_of(geoms)
    at = np.array([from_plane([p])[0].representative_point().coords[0] for p in before])
    i = np.flatnonzero((region == names.index("United States of America")) & (np.mod(at[:, 0], 360) > 187)
                       & (np.mod(at[:, 0], 360) < 193) & (at[:, 1] > 62) & (at[:, 1] < 64.5))[0]
    local = lambda p: so.local(from_plane([p])[0])
    print(f"island input: elongation {elongation(local(before[i])):.1f}")
    for rule in RULES:
        r = load("sphere", "world", grid, "ratio", rule)
        if r is None:
            continue
        after = parts_of(r["plane"])[0]
        if len(after) != len(before):
            print(f"  {rule}: polygon count changed")
            continue
        lab = r["labels"]
        same = [names[k] for k in np.unique(region[lab == lab[i]])]
        print(f"  island {grid} {str(rule):6s}: component of {len(same)} regions ({', '.join(same[:3])}), "
              f"elongation {elongation(local(after[i])):.1f}", flush=True)


if __name__ == "__main__":
    for spec in (("flat", "hawaii", 256), ("flat", "hawaii", 512), ("flat", "alaska", 512), ("flat", "greatlakes", 512),
                 ("flat", "us", 512), ("flat", "us", 256), ("flat", "world", 512), ("flat", "world", 256),
                 ("sphere", "world", 512), ("sphere", "world", 256), ("sphere", "us", 512), ("sphere", "us", 256)):
        pieces_table(*spec, "ratio")
    island(512)
    island(256)
