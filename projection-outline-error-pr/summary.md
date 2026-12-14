---
title: Warning for shapes beyond the outline of a map
description: Results with shapes off a world map now warn when they are made, and the conversion error names projection="sphere". Check the wording and when it appears.
kind: pr
pr: 284
url: https://github.com/bright-fakl/carto-flow/pull/284
related: tiles-outline-prototype
issue: 280
topic: symbol
project: carto-flow
branch: fix/projection-outline-error
base: main
date: 2026-12-13 23:00
before: main @ 61511f7
after: fix/projection-outline-error
inputs: world countries (bundled) and two constructed squares at longitude 180
---

## Change

- A planar computation can place shapes outside the outline of a world map, where there is no place on the earth.
- The flow, Voronoi, symbol, noncontiguous and compaction functions warn when a result has such shapes, for input in
  any coordinate system.
- Converting such shapes to another coordinate system raises, as before. The error names `projection="sphere"`.
- Vertices outside only by rounding are converted: an unmoved world map no longer fails for Fiji, Russia and
  Antarctica.

No figures, because no computed shape changes. Figures of the shapes outside the outline are on the
[tiles page](../tiles-outline-pr/).

## Warning

> 7 shape(s) reach beyond the outline of the map of the projection 'WGS 84 / Equal Earth Greenwich' and have no
> position on the earth. Methods with a sphere mode avoid this with projection='sphere'.

## Verification

Full test suite on the branch with the tile limit on top: 2872 passed, 2 skipped, 4 xfailed. mypy and pre-commit
pass.
