---
title: Warning when pre-scaling makes components overlap
description: Pre-scaling now warns when geometries of different components overlap afterwards. No result changes. Look at whether each warning matches a red overlap and whether silent cases have none.
kind: pr
pr: 283
url: https://github.com/bright-fakl/carto-flow/pull/283
related: flow-combined-prescale-study
topic: flow
project: carto-flow
branch: feat/prescale-overlap-warning
base: feat/component-scaling-option
issue: 272
date: 2026-12-13 20:52
before: feat/component-scaling-option @ 84db23f (no warning)
after: feat/prescale-overlap-warning @ 67b3cdc
inputs: US states and counties, world countries (bundled) and subsets, constructed squares; flow cartogram, Voronoi with and without pre-morph, symbols with pre_scale
---

## Change

A `UserWarning` when geometries of different components overlap after pre-scaling by more than before it, by over 1 %
of the smaller geometry. It names the number of pairs and the rows of the largest. It is issued on the plane and on the
sphere (also across longitude 180). Results are unchanged.

## Judgement

- The warnings match the red overlaps in the figure. The US states (with and without Alaska and Hawaii), the three
  separate squares, South America with France and the world on the sphere have no added overlap and no warning.
- US counties warn (14 pairs), although the input is the common US case.
- Southeast Asia and Oceania in the plane warns on the flow path by 2 % of a geometry. The script measures single
  polygons, the library whole geometries, so the two shares differ (9 % and 2 %).
- The world in Mollweide warns (17 pairs), and its morph does not converge.
- The threshold of 1 % is a choice; overlaps below it are not reported.

## Figures

figure: overlap.png — Input beside the pre-scaled state for every input; overlap added by pre-scaling in red.

## Runs

The largest added overlap is measured in the script, apart from the library's check.

| input | path | warnings | what the warning says | largest added overlap, measured here | seconds |
|---|---|---|---|---|---|
| US states | flow | 0 | none | 0% | 1.1 |
| US states | Voronoi | 0 | none | | 0.1 |
| US states | Voronoi with pre-morph | 0 | none | | 0.2 |
| US states | symbols | 0 | none | | 0.4 |
| US states without Alaska and Hawaii | flow | 0 | none | 0% | 0.4 |
| US states without Alaska and Hawaii | Voronoi | 0 | none | | 0.1 |
| US states without Alaska and Hawaii | Voronoi with pre-morph | 0 | none | | 0.2 |
| US states without Alaska and Hawaii | symbols | 0 | none | | 0.3 |
| US counties | flow | 1 | 14 pair(s) of geometries from different components, the largest by 100% of the smaller one (rows 1137 and 1151) | 100% | 2.0 |
| three squares far apart | flow | 0 | none | 0% | 0.0 |
| three squares far apart | Voronoi | 0 | none | | 0.0 |
| three squares far apart | Voronoi with pre-morph | 0 | none | | 0.0 |
| three squares far apart | symbols | 0 | none | | 0.1 |
| two squares close together | flow | 1 | 1 pair(s) of geometries from different components, the largest by 54% of the smaller one (rows 0 and 1) | 54% | 0.0 |
| two squares close together | Voronoi | 1 | 1 warning(s) | | 0.0 |
| two squares close together | Voronoi with pre-morph | 1 | 1 warning(s) | | 0.0 |
| two squares close together | symbols | 1 | warning | | 0.2 |
| South America and France | flow | 0 | none | 0% | 0.6 |
| South America and France | Voronoi | 0 | none | | 0.1 |
| South America and France | Voronoi with pre-morph | 0 | none | | 0.1 |
| South America and France | symbols | 0 | none | | 0.2 |
| Southeast Asia and Oceania | flow | 1 | 1 pair(s) of geometries from different components, the largest by 2% of the smaller one (rows 2 and 13) | 9% | 0.5 |
| Southeast Asia and Oceania | Voronoi | 1 | 1 warning(s) | | 0.1 |
| Southeast Asia and Oceania | Voronoi with pre-morph | 2 | 2 warning(s) | | 0.3 |
| Southeast Asia and Oceania | symbols | 1 | warning | | 0.2 |
| World on the sphere | flow | 0 | none | 0% | 0.3 |
| World in Mollweide without Antarctica | flow | 1 | 17 pair(s) of geometries from different components, the largest by 100% of the smaller one (rows 129 and 143) | 100% | 0.2 |

`make_figures.py` writes the figure and the table.
