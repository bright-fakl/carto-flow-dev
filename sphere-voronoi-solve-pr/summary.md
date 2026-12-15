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
after: fix/voronoi-solve @ a9eea73
inputs: the twelve most populous countries; random subsets of 8 to 45 countries
---

## Changes

Area moves between cells only where their common boundary runs over land. Land between regions that are not in the data therefore splits the cells into groups whose total area cannot change, and a region with a weight far below its land needs neighbors whose cells reach that land.

| case | before | after |
|---|---|---|
| twelve most populous countries, `boundary="union"` | cells of one group 16 % too large, warned as not converged without a reason | same cells; the warning says the cells fall into groups with no shared boundary on the land, and what to do |
| 12 random subsets of 8 to 45 countries that do not converge | no cause given | all 12 name the groups; 6 also name regions with land more than 20 times larger than their weight (Antarctica, Greenland) |

- The suggestions are to add the regions missing between the groups, to morph the regions first (for example with a flow cartogram), or to use `boundary="bbox"`.
- A solver that moves the groups together reaches the areas, but a cell then holds land on another continent. That is not done.
- A rejected solver step now raises the regularization of the next one. On its own this changes little: 22 of 24 random subsets still do not converge, against 23 before.

## Figures

![groups](groups.png)

Left: the input. Right: the cells of the twelve most populous countries; the colors show the area error. Both groups of cells keep their total area: the cells of the United States, Mexico and Brazil are 16 % too large, those of Eurasia too small.
