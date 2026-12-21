---
title: Voronoi on the sphere - land that only one generator reaches
description: Why continents miss their areas without premorph on the sphere, and what the warning now says.
kind: pr
pr: 373
url: https://github.com/bright-fakl/carto-flow/pull/373
topic: voronoi-sphere
project: carto-flow
branch: fix/voronoi-sphere-targets
base: main
date: 2026-12-21
before: continents.png
after: continents.png
inputs: world continents by population
---

Part of #355.

## What was wrong

A Voronoi cartogram on the sphere without `premorph` misses its areas for the continents of the world (mean error 118 %, Oceania 666 %), and the warning did not say why.

The cells are bounded by great circles; a place goes to the generator with the largest `factor * cos(distance)`. A place more than 90 degrees from every generator but one has a positive value for that one and negative values for all others, so it goes to that one whatever the factors are. For the continents, Australia is more than 90 degrees from the generators of Asia, Africa and the Americas, so the Oceania cell keeps 7.7 times its target whatever its factor does (the factor runs to e^-236 and the share does not move). This is a limit of hemispheric cells, not a defect in the solve or the kernels: the same land converges in an equal-area plane (a planar power diagram is monotone in its weights) and with `premorph=True` (0.12 %). More iterations (n_iter=300) reach the areas by permuting the cells over the earth, so they do not help. Regions that need no such shrinking (Europe, Africa, Asia, South America, countries of a continent) converge without a premorph.

## What changed

The warning for a result that misses its areas now adds a sentence when land that only one generator reaches is more than a region's target (exact: share of the land with exactly one positive cosine), names the rows, and without `premorph` suggests `premorph=True`. Cells and metrics do not change. `SphereBackend` documents the limit. Tests, CHANGELOG entry.

## Not covered

- Without `premorph` the result for such input is still not usable; this only explains it. Whether `premorph` should start automatically when this land is detected is open.
- World countries (176) miss two cells with or without premorph: the Falkland Islands (target 1/270 of its land, 3.5 times target left) and the French Southern and Antarctic Lands (1/5000). The solve oscillates on these tiny cells; this is not the cause above and not changed here.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

## Code

```python
create_voronoi_cartogram(continents, weights="pop_est", projection="sphere")                 # warns, names row of Oceania
create_voronoi_cartogram(continents, weights="pop_est", projection="sphere", premorph=True)  # 0.12 %
```

Figure (input, no premorph, premorph): continents.png. Results do not change in this PR; only the warning does.
