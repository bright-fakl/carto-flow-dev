---
title: Tile layout on the sphere accepts point input
description: Main failed after the merge of point input on the sphere and tiles on the sphere; the tile layout now reads the point polygons on the sphere.
kind: pr
pr: 377
url: https://github.com/bright-fakl/carto-flow/pull/377
topic: sphere, tiles, point input
project: carto-flow
branch: fix/tiles-sphere-point-input
base: main
date: 2026-12-21
before: none (no figures: a missing combination, not a change of results)
after: none
inputs: two points in a box boundary on the sphere
---

# What failed

Tests on main failed after the merge of the point input on the sphere (#348), which came after the tile layout on the
sphere (#370). Each pull request had passed on its own. The test of #348 that runs every layout and point shape on the
sphere includes the tile layout, and the tile layout on the sphere raised `ValueError` for point input.

# Change

The tile layout reads polygons for point input (cells or disks, `point_shapes`), on the sphere as on the plane. The
entry for point input is removed from the options that the tile layout does not support on the sphere, the docstring and
the CHANGELOG entry no longer list it, and the test that expected the error now checks one tile per point for both
shapes.

```python
result = create_symbol_cartogram(
    points, "v", layout="tiles", projection="sphere", boundary=box(-20, -20, 20, 20), point_shapes="disk"
)
```

# Checked

The point shape and point input tests and the tile layout tests on the sphere pass, with mypy and pre-commit.
