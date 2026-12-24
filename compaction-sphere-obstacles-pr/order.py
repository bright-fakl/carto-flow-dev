"""Variants of the landmass order, for the table of the report. Run from a checkout of the branch:

    python order.py           # patches compaction/sphere.py (revert with git afterwards)
    ORDER=asc python ...      # desc (default), asc, input, twice, nosmall
"""
from pathlib import Path

path = Path("src/carto_flow/compaction/sphere.py")
text = path.read_text()
start = text.index('    for k in np.argsort([-areas[group].sum()')
end = text.index("    errors = np.abs(np.bincount(rows")
loop = '''    import os

    mode = os.environ.get("ORDER", "desc")
    original = results.copy()
    order = np.argsort([-areas[group].sum() for _, group in groups], kind="stable")
    order = {"asc": order[::-1], "input": np.arange(len(groups)), "twice": np.tile(order, 2)}.get(mode, order)

    def kept(k):
        group = groups[k][1]
        first = pieces[group[0]][1]
        alone = len(group) == 1 and first.geom_type == "Polygon"
        return alone and values is None and first.area < _SMALL_PART * of_region[rows[group[0]]]

    for k in order:
        projection, group = groups[k]
        if kept(k):
            continue
        spacing = np.sqrt(of_region[np.unique(rows[group])].mean()) / 20
        near = [
            other
            for j, other in enumerate(land)
            if j != k and land[k].near(other, _REACH * spacing) and not (mode == "nosmall" and kept(j))
        ]
        polygons = [p for other in near for p in other.seen_in(projection)]
        obstacles = Obstacles(polygons, spacing) if polygons else None
        compacted = compact(read_polygons(original[group]), targets[group], *parameters, obstacles=obstacles)
        results[group] = compacted.geometries
        land[k] = _Land(projection, results[group])

'''
path.write_text(text[:start] + loop + text[end:])
