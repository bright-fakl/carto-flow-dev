---
title: "Globe views for every cartogram type of a continent (globe views, stage S3)"
description: equal_area_crs centers itself on the data; a how-to and tests cover every cartogram type.
kind: pr
pr: 254
url: https://github.com/bright-fakl/carto-flow/pull/254
issue: 89
topic: infra
project: carto-flow
branch: feat/globe-continent
base: feat/plot-globe
date: 2026-12-10 21:00
before: lon_0 and lat_0 chosen by hand
after: feat/globe-continent
related: globe-visualization-proposal, plot-globe-pr
inputs: Natural Earth world countries (bundled).
---

## Figures

figure: fig_continents.png — Each continent projected with equal_area_crs("laea", data=...) and drawn with plot_globe, with its population symbols below. The center is the middle of all parts of the data, so Europe, which here includes all of Russia, is centered far to the east.

## Code

```python
africa = africa.to_crs(equal_area_crs("laea", data=africa))
plot_globe(create_symbol_cartogram(africa, "pop_est"), "pop_est")
```

## Update 2026-12-10: merge blockers

Main (with PR 240) is merged into the branch through the stack below it. The full test suite passes on all nine sphere branches merged together (2539 passed, 2 skipped, 4 xfailed).
