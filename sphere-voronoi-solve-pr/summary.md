---
title: "Voronoi on the sphere: the warning names why cell areas cannot follow the weights (#304)"
description: Groups of cells without a shared boundary on the land, and weights far below the land of a region, are named in the warning.
kind: pr
pr: 306
url: https://github.com/bright-fakl/carto-flow/pull/306
topic: voronoi
project: carto-flow
branch: fix/voronoi-solve
base: fix/voronoi-sphere
date: 2026-12-15 23:00
before: fix/voronoi-sphere @ 79be2b5
after: fix/voronoi-solve @ 3959e1b
inputs: the twelve most populous countries; random subsets of 8 to 45 countries
---

## Changes

Area moves between cells only where their common boundary runs over land. With `boundary="union"`, regions that do not touch form separate landmasses; when the weight of a landmass differs from its share of the land, cells take land across the water and a cell may hold land on another continent.

- **Before the run** (warns and continues): the share of the land that must change hands between landmasses, the landmass with the largest difference, and the options: add the regions between the landmasses, morph first (for example with a flow cartogram), or `boundary="bbox"`. It fires above 5 %. It does not predict convergence: converging runs trigger it as often as failing ones.
- **After the run**: a result that does not converge because its cells fall into groups with no shared boundary on the land says so, and refers back to the first warning when it was given.
- A rejected solver step raises the damping of the next one. On its own this changes little: 22 of 24 random subsets still do not converge, against 23 before.
- No cell is pushed over land that belongs to another landmass.

| input, `boundary="union"` | land that changes hands | warning |
|---|---|---|
| twelve most populous countries | 23 % | yes |
| the whole world by population | 15 % (7 % without Antarctica) | yes |
| South America | none | no |
| any input with `boundary="bbox"` | not checked | no |

Tried and dropped: a prediction of non-convergence, either from the landmasses or from the groups of cells at the start of the exact solve. Over 24 random subsets it fired on both converging runs as well.

## Figures

![groups](groups.png)

Left: the input. Right: the cells of the twelve most populous countries; the colors show the area error. The cells of the United States, Mexico and Brazil are 16 % too large and those of Eurasia too small: each group keeps its total area.
