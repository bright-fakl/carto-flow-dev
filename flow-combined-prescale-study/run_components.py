"""Test 39: the component rule on the world, US states and US counties, at several cut-offs. Draws components.png."""

import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

import cases
import gcomp


def describe(name, geoms, names, width, cutoff):
    t = time.perf_counter()
    group_of, region = gcomp.components(geoms, width, cutoff)
    seconds = time.perf_counter() - t
    split = [r for r in range(len(geoms)) if len(np.unique(group_of[region == r])) > 1]
    print(
        f"{name:9s} width {width / 1000:6.1f} km cut-off {cutoff / 1000:6.0f} km: {len(shapely.get_parts(geoms))} polygons, "
        f"{group_of.max() + 1} components, {len(split)} split regions, {seconds:.1f} s",
        flush=True,
    )
    if len(split) <= 12:
        for r in split:
            parts = shapely.get_parts(geoms[r])
            ids = group_of[region == r]
            main = ids[np.argmax(shapely.area(parts))]
            text = []
            for k in np.unique(ids[ids != main]):
                others = sorted({str(names[x]) for x in region[group_of == k]} - {str(names[r])})
                sel = parts[ids == k]
                c = shapely.centroid(shapely.union_all(sel))
                text.append(f"{len(sel)} polygons {shapely.area(sel).sum() / 1e9:.0f}e3 km2 at ({c.x / 1e3:.0f},{c.y / 1e3:.0f}) with {others[:3] or 'no other region'}")
            print(f"    {names[r]}: {'; '.join(text)}")
    return group_of, region


def draw(ax, geoms, group_of, title):
    parts = shapely.get_parts(geoms)
    order = np.argsort(-np.bincount(group_of, weights=shapely.area(parts)))
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    colors = plt.get_cmap("tab20")
    for p, g in zip(parts, group_of):
        ax.fill(*np.array(p.exterior.coords).T, color=colors(rank[g] % 20), lw=0.2, ec="k")
    ax.set_title(title, fontsize=9)
    ax.set_aspect("equal")
    ax.axis("off")


def old_rule(geoms, width):  # tests 33 to 38: every polygon of at least width^2 is grouped by contact only
    group_of, region = gcomp.components(geoms, width, 0.0)
    return group_of


if __name__ == "__main__" and "extent" not in __import__("sys").argv:
    data = {n: cases.load(n) for n in ("world", "us")}
    fig, axs = plt.subplots(2, 3, figsize=(18, 8))
    for row, (name, (geoms, values, names)) in enumerate(data.items()):
        w = gcomp.block_width(np.array(geoms, dtype=object), "region")
        print(f"{name}: width from region size {w / 1000:.0f} km, from total area {gcomp.block_width(np.array(geoms, dtype=object), 'total') / 1000:.0f} km")
        _, regions_only = __import__("carto_flow.geo_utils.prescale", fromlist=["x"]).compute_connected_components(geoms)
        by_region = np.empty(len(shapely.get_parts(geoms)), int)
        _, region = shapely.get_parts(geoms, return_index=True)
        for k, idx in enumerate(regions_only):
            by_region[np.isin(region, idx)] = k
        draw(axs[row, 0], geoms, by_region, f"{name}: today's components (whole regions), {len(regions_only)}")
        g0 = old_rule(geoms, w)
        draw(axs[row, 1], geoms, g0, f"polygons by contact only (no linking), {g0.max() + 1}")
        for cut in (100e3, 250e3, 2.66 * w, 1000e3):
            g, _ = describe(name, geoms, names, w, cut)
            if cut == 2.66 * w:
                draw(axs[row, 2], geoms, g, f"planned rule, cut-off {cut / 1000:.0f} km, {g.max() + 1}")
    fig.tight_layout()
    fig.savefig("components.png", dpi=130)
    geoms, values, names = cases.load("counties")
    w = gcomp.block_width(np.array(geoms, dtype=object), "region")
    print(f"counties: width from region size {w / 1000:.1f} km, from total area {gcomp.block_width(np.array(geoms, dtype=object), 'total') / 1000:.0f} km")
    for cut in (2.66 * w, 250e3):
        g, region = describe("counties", geoms, names, w, cut)
        sizes = np.bincount(g, weights=shapely.area(shapely.get_parts(geoms)))
        print("    largest component areas, e3 km2:", [int(a / 1e9) for a in np.sort(sizes)[::-1][:12]])


def extent_cutoff():
    """A cut-off from the map's extent (0.04 x sqrt(total land area)), and the county components in Hawaii."""
    for name in ("world", "us", "counties"):
        geoms, values, names = cases.load(name)
        arr = np.array(geoms, dtype=object)
        w, cut = gcomp.block_width(arr, "region"), 0.04 * np.sqrt(shapely.area(arr).sum())
        g, region = gcomp.components(arr, w, cut)
        print(f"{name}: cut-off {cut / 1000:.0f} km, {g.max() + 1} components")
        if name == "counties":
            hawaii = [i for i, p in enumerate(arr) if p.centroid.x < -100e3 and p.centroid.y < -1900e3 and p.centroid.x > -7000e3]
            print(f"    counties in Hawaii: {len(hawaii)}, in {len({int(k) for i in hawaii for k in g[region == i]})} components")


if __name__ == "__main__" and "extent" in __import__("sys").argv:
    extent_cutoff()
