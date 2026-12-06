---
pr: 213
url: https://github.com/bright-fakl/carto-flow/pull/213
title: compact_coverage makes regions rounder at unchanged areas
description: A new subpackage, carto_flow.compaction, applies surface tension to any polygon coverage while every region keeps its area. Ported from the surface tension prototype, with four defects fixed and a switch for the cutting of thin arms.
kind: pr
topic: flow
project: carto-flow
base: main
branch: feat/compact-coverage
date: 2026-12-04 16:00
related: surface-tension-speed-2, surface-tension-foam
before: surface tension prototype (surface-tension-prototype/v4)
after: feat/compact-coverage @ 9585553
inputs: equal-area flow cartograms and input maps of South America, Asia, Europe, Africa; population flow cartograms and input maps of Europe and the US; population flow cartogram of the 254 Texas counties. Default settings unless stated.
---

figure: flow_cartograms_1.png — Equal-area South America, Asia, Europe: flow cartogram, prototype, compact_coverage.
figure: flow_cartograms_2.png — Equal-area Africa, population Europe, population US: same columns.
figure: input_maps.png — Input maps compacted with areas unchanged: input, strength 0.3, strength 0.95.
figure: settings_eq-s-america.png — South America input: strength 0.05, 0.3, 0.95 (columns) by coast_weight 0, 30, 300 (rows).
figure: settings_pop-us.png — US input: same grid.
figure: thin_arms_gentle.png — US input at two weak settings and the default, with cut_thin_arms True and False.
figure: islands.png — Defect fixed: island placement on the population US cartogram; zoom on Maine before and after.
figure: straight_borders.png — Defect fixed: borders with few vertices could not bend (square, bar, Europe input).
figure: target_areas_pop-us.png — target_areas moving from the input areas toward population, US.
figure: target_areas_eq-s-america.png — target_areas moving from the input areas toward equal areas, South America.
figure: counties_tx.png — 254 Texas counties: flow cartogram and compact_coverage.

Red dashed lines mark neighbor pairs that part, blue lines pairs that meet. Scripts: `figures.py`,
`counties.py` and `islands.py` in this folder.

## Compared with the prototype

On the same targets the mesh, energy and gradient are identical. After many iterations the vertex positions differ
by up to 0.6 mesh spacings; the prototype differs from itself by 0.4 to 0.9 spacings when its start is perturbed by
1e-13. The table is for flow cartograms, with the final code (including the densification fix).

| Map | Compactness: flow / prototype / compact_coverage | Parted, met: prototype / compact_coverage | Time |
|---|---|---|---|
| South America (equal) | 0.44 / 0.74 / 0.76 | 7, 4 / 7, 4 | 3 s |
| Asia (equal) | 0.35 / 0.63 / 0.62 | 11, 10 / 10, 10 | 14 s |
| Europe (equal) | 0.44 / 0.66 / 0.65 | 6, 4 / 4, 2 | 5 s |
| Africa (equal) | 0.43 / 0.69 / 0.69 | 5, 5 / 5, 5 | 7 s |
| Europe (population) | 0.43 / 0.68 / 0.68 | 3, 1 / 3, 1 | 3 s |
| US (population) | 0.31 / 0.60 / 0.60 | 3, 2 / 3, 2 | 12 s |

No holes are created on these maps (the prototype creates 1 on the population US map).

## Defects fixed

- Arcs with fewer source vertices than the mesh spacing calls for were not densified. A square stayed a square.
  The flow cartograms used for the prototype were dense, which hid it; the Europe input map was affected.
- A region made only of small parts divided by zero or missed its area.
- Target areas were based on the areas of the resampled mesh; they are now based on the input areas.
- Islands were pushed away from obstacles step by step, which often failed in crowded water. On the population US
  cartogram (771 islands) the remaining overlaps caused 2 specks of enclosed water and area errors up to 0.06 %.
  Islands now go to the nearest free position: no holes, overlap 1e-15, largest area error 5e-8, placement 1.3 s
  instead of 2.5 s. Their mean distance from the position that follows the land rises from 0.003 to 0.008 region
  widths; the largest stays 0.18.

## target_areas

On the US map no neighbor pair changes and no hole appears while no region is asked to change by more than 1.7
times. At 2.7 times 2 pairs part and 1 meets; at 17 times 13 part, 13 meet and 4 holes open. Other maps behave
similarly (South America and Europe: no additional changes up to 1.7 and 1.8 times; Africa: one at 1.2 to 2.3). The
function warns beyond a factor of 1.5. An earlier version of this page reported holes from a factor of 1.3; those
came from the island defect.

## Thin arms

With `strength=0.05` or `coast_weight=300` the US map loses 3 to 4 neighbor pairs, more than at the default
settings, which lose none. The traced pairs at `strength=0.05, coast_weight=30` and `strength=0.3,
coast_weight=300` are all releases by the thin-arm test of borders still at 94 to 103 % of their original length:
the Oklahoma panhandle, southwest Virginia and western North Carolina. At the default settings tension widens these
parts before the test runs. The keyword `cut_thin_arms` (default True) switches the test off: no pair changes, and
mean compactness is lower by 0.04 to 0.05.

## County scale

254 Texas counties: 140 s, 33 rounds, finished, mean compactness 0.23 to 0.45, all areas matched. Thin strips
remain. The nine-state set (869 counties) was not run with this code.

## Documentation pass

Module docstrings (problem, idea, steps, terms, worked numbers), a docstring for every function and class, and comments
at the non-obvious steps were added to all modules of `carto_flow.compaction` (`api`, `mesh`, `problem`, `solver`,
`surgery`, `engine`, `islands`, `_kernels`). `docs/explanations/compaction.md` was rewritten in the structure of the
tile layout page: overview, terms table, the mesh, the energy with a worked example, stickiness, the minimization step by
step, changes of neighbors (release rule, thin-arm test with its ratio, borders that are never released), islands, a
parameter table, limits. No behavior changed. Every statement was checked against the code; small examples (two squares,
an island, the stickiness weights) confirmed the numbers used.

Corrections to the old text:

- The release rule also requires the border to be shorter than half of its length at the start of the round; the old
  page gave only the 1/20 limit.
- The step test: the old page said boundaries may not move toward each other "by as much as their distance"; the code
  rejects a relative displacement of 0.9 of the distance, for pairs closer than twice the spacing, and slows down the
  vertices involved.
- `E_coast` is the mean over all vertices (zero for vertices off the coast), not over the coast only.
- Islands: a part is an island only if it shares no border, is not the largest part of its region and is below 1 % of
  its region; the old text gave only the 1 % criterion.
- The spacing is 1/20 of the root of the mean area, finer for small rings (about 24 vertices) and halved where chords
  of an arc would cross another arc.
- "Borders that were released and would have to be restored" is a rule against undoing an earlier release; it also
  protects a border where no valid change was found.
- Thin arms are only examined on exterior rings of parts that share a border; an arm with water on both sides is not
  retracted.
- An island keeps a twentieth of the gap (not the full gap) from land of its own region.

Open points (not changed):

- `allow_split` is described as "the last land connection": the code protects every border with open water at both ends.
- The run-time statements ("faster than linearly", "hundreds of regions take minutes") were not re-measured.
- The coast term is a mean over all vertices, so the effect of `coast_weight` depends on the share of vertices on the
  coast.
