---
title: "Map model, step 8: documentation"
description: Migration guide and how-to entries for edges, exported points and passing results on
kind: pr
pr: 458
url: https://github.com/bright-fakl/carto-flow/pull/458
topic: infra
project: carto-flow
branch: docs/map-model
base: main
date: 2026-12-24
related: map-model-plan, map-model-step8-crossed-pr
before: the migration guide says nothing on edges, exported points or passing results on
after: it does
inputs: Africa, US states, world countries; files saved by carto-flow 2.0.0
---

## The change

The migration guide to 3.0 has new sections on:

- what an edge of the input means in a projection and on the sphere, and the added points that a result keeps;
- the points of an export on the sphere, and `line_tolerance`;
- passing a result on:

```python
flow = create_flow_cartogram(states, "Population")
cells = create_voronoi_cartogram(flow)
symbols = smb.create_symbol_cartogram(flow, "Population")
compacted = compact_coverage(flow)
```

- saved flow cartograms of 2.x (they load) and saved workflows (they do not).

The how-to on global data has a section on continuing from a result. Merge after pull request 457: that example raises
without it.

## Checked

The new code blocks run. Files written with `Cartogram.save` by 2.0.0 load. Africa in longitude and latitude goes from
2,756 points to 8,411 with `projection="auto"` and stays at 2,756 with `projection=None`.
