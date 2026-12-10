---
title: "Voronoi: landmarks"
description: create_voronoi_cartogram places landmarks in the cells of their regions, keeping the orientation of the region; positions are approximate.
kind: pr
pr: 251
url: https://github.com/bright-fakl/carto-flow/pull/251
topic: voronoi
project: carto-flow
branch: feat/voronoi-landmarks
base: feat/compaction-zero-target
date: 2026-12-10 20:00
before: the branch of PR 244
after: feat/voronoi-landmarks
related: compaction-zero-target-pr, voronoi-zero-weight-pr
inputs: US states (bundled) with cells by population; random points per state; southern Africa from the bundled world data.
---

## Figures

figure: fig_states.png — Six states and their cells. Red grows eastward and blue northward in the input. New argument, so there is no before.
figure: fig_maps.png — The whole US map by population, and southern Africa with enclaves.

## Result

200 points per state, 49 states, cells by population.

| measure | value |
|---|---|
| points outside their cell | 0 |
| direction between two points of a state, median change, averaged over states | 14° |
| the same, worst state | 45° |
| pairs keeping west-east and south-north order | 82 % |
| largest overall turn of a state's points, without / with the 10° limit | 23° / 15° |

## Alternatives tried

| method | direction change, median / 90th percentile | stays inside |
|---|---|---|
| disk maps (used) | 14° / 32° | all cells |
| harmonic coordinates on a mesh | 14° / 33° | convex cells only (24 of 49) |
| mean value coordinates | 14° / 33° | no guarantee |
| equal shares west of and below the point | 17° / 47° | all cells |
| region shrunk to fit its cell | 0° | all cells; uses 27 % of the cell |
| outlines pinned at extreme points (4 / 8 directions) | 20° / 22° median | order kept 76 % / 73 % |

## Limits

- Points crowd at cell edges where the region outline is long and intricate (Maryland).
- Cells do not keep borders: points close to each other on both sides of a border can end far apart.
- Parts other than the largest do not take part.

## Verification

2314 passed, 2 skipped, 4 xfailed; the two removed-layout module tests fail locally only. mypy, pre-commit and deptry are clean.
