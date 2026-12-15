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
after: fix/voronoi-solve @ 7f26039
inputs: the twelve most populous countries; random subsets of 8 to 45 countries
---

## Changes

Area moves between cells only where their common boundary runs over land. The cells tile the boundary: the union of the regions, the whole earth (`"bbox"`), or a polygon. When the boundary has several parts, such as the land of regions that do not touch, and the weight of a part differs from its share of the area, cells take land across the water and a cell may hold land on another continent.

- **Before the run** (warns and continues): the share of the land that must change hands between parts of the boundary, the part with the largest difference, and the options: add the regions between the parts, morph first (for example with a flow cartogram), or a boundary in one piece such as `"bbox"`. A region that meets two parts links them. It fires above 5 %. It does not predict convergence: converging runs trigger it as often as failing ones.
- **After the run**: a result that does not converge because its cells fall into groups with no shared boundary on the land says so, and refers back to the first warning when it was given.
- **Stall rule:** the exact area solve stops when its error has not fallen by 1 % in 20 iterations. Runs that do not converge end in 3 to 22 s instead of up to 180 s; the world by population is unchanged (65 s, mean error 0.12 %).
- No cell is pushed over land that belongs to another landmass.

| input | land that changes hands | warning |
|---|---|---|
| twelve most populous countries | 23 % | yes |
| the whole world by population | 15 % (7 % without Antarctica) | yes |
| South America | none | no |
| any input with `boundary="bbox"` | none (one part) | no |
| a polygon of two pieces with weights 3:1 on equal squares | 25 % | yes |

Tried and dropped: a damped solver step. It converged one more of the 24 random subsets, but left the world by population at 5 % error after 273 s. Also dropped: a prediction of non-convergence, either from the landmasses or from the groups of cells at the start of the exact solve. Over 24 random subsets it fired on both converging runs as well.

## Figures

![groups](groups.png)

Left: the input. Right: the cells of the twelve most populous countries; the colors show the area error. The cells of the United States, Mexico and Brazil are 16 % too large and those of Eurasia too small: each group keeps its total area.
