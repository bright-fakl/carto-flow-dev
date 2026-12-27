---
title: "Voronoi cells on thin shapes after premorph"
description: "How to measure a badly formed cell, which inputs are affected, why, and what the remedies cost. No library change."
kind: exploration
status: led-to
related: voronoi-thin-shapes-docs
issue: 499
url: https://github.com/bright-fakl/carto-flow/issues/499
topic: voronoi
project: carto-flow
date: 2026-12-27 00:27
related: voronoi-region-pieces, voronoi-anchor-default
after: main @ 12dce12
inputs: "US states (49, population), the same with Michigan as two rows, 73 landmass rows of Asia and Oceania (weights: square root of area), world countries in Equal Earth (176, population), congressional districts (432, population), counties (3,108, population). Planar method, RasterBackend(resolution=300), 30 iterations, premorph=True unless noted."
---

## Result

- A cell of one generator cannot follow a thin shape. That is a property of the power diagram, not a defect of the solver.
- Much of what looks like the same defect is something else: the Lloyd iterations move the generator away from its premorphed position. `generator_anchor=1.0` (an existing option) removes most of that for states and a smaller part for other inputs. It does not fix the thin shapes.
- Several generator points per region follow thin shapes much better, but the cells stop being convex and on many-region inputs break into detached pieces. With enough points the result is the premorphed flow cartogram.
- Recommendation: document the limitation for 3.0.0, decide the anchor default separately, do not add several points per region now.

## Measure

With premorph, every region has a target shape S: its morphed outline, which has the area of its weight. The cell C has the same area, so the two can be compared directly.

| Symbol | Definition | Meaning |
|---|---|---|
| c | area(C and S) / area(S) | share of the shape inside the region's own cell |
| d | share of S inside a disk of equal area at its central point | what a compact cell could cover; thin or multipart if d < 0.6 |
| s | c after moving the cell's centroid onto the shape's | shape fit with the displacement removed |

- **Badly formed cell:** c < 0.4.
- **Thin-shape case:** s < 0.5, mostly with d < 0.6. No shift of the cell would fix it.
- **Displaced cell:** c < 0.4 and s >= 0.5. The cell has a usable shape but sits elsewhere.

A median state has c = 0.63 and s = 0.71: cells do not copy shapes, and that is normal. Without premorph there is no target (weighted cells must move and resize), so only shape likeness can be compared (below).

figure: measure.png — c against d per region. Points below the red line are badly formed. Left of the dotted line the shape itself is thin.

## Affected inputs (current method)

| Input | regions | thin (d < 0.6), input | thin after premorph | median c | c < 0.4 | s < 0.5 |
|---|---|---|---|---|---|---|
| US states | 49 | 4 | 6 | 0.63 | 9 | 1 |
| States, Michigan two rows | 50 | 4 | 7 | 0.62 | 9 | 2 |
| Asia and Oceania, landmass rows | 73 | 20 | 19 | 0.71 | 17 | 12 |
| World countries | 176 | 37 | 84 | 0.52 | 71 | 72 |
| Congressional districts | 432 | 103 | 227 | 0.55 | 81 | 141 |
| Counties | 3,108 | 117 | 1,808 | 0.38 | 1,631 | 1,304 |

- States: hardly a thin-shape problem. Of the 9 badly formed cells, 8 are displaced (Idaho, Nevada, West Virginia and others) and 1 is thin (Delaware).
- Districts and counties: the premorph turns round regions into filaments. This is where the problem is large.
- World and Asia: narrow countries (Vietnam c = 0.38, Laos 0.32, Norway 0.38, Chile 0.49) and countries squeezed between heavy neighbors.
- Multipart regions: with Michigan as one row the upper peninsula is 78 % covered (lower 98 %). As its own row it is 45 % covered. The issue reports 22 %: the start point changed in PR 506, and with the old start point this run gives 22 % again.
- Island chains: Japan's two main islands are 78 % covered (current), 99 % with several points. Detached parts of one row are reached only if the single cell happens to get there.
- Counties with the default premorph do not converge (1,591 counties off their area by more than 20 %). The county numbers here use input segments of 1,000 m, `grid=1024` and `n_iter=1500` (68 counties off, 0.05 % of the area).

Without premorph, comparing shapes after aligning centroid and area (median overlap, compact / thin input regions): states 0.72 / 0.51, Michigan two rows 0.73 / 0.52, Asia 0.65 / 0.39, world 0.56 / 0.30. With premorph the compact and thin values are 0.75 / 0.54 (states) and 0.74 / 0.41 (world). Thin regions fit worse in both cases.

## Causes

1. **The premorph squeezes.** A continuous map that reaches the target areas stretches and flattens regions. Michigan's upper peninsula: d = 0.57 in the input, 0.13 after the morph. Morphs that squeeze less did not help: a coarse grid (64) and loose tolerances gave equal or worse cover; morphing to the square root of the weights gave far worse cover (states median 0.42), because the cells then have to move to reach their areas.
2. **One point per region.** A cell is the set of points nearest to one generator (shifted by an offset). It is convex before clipping.
3. **Lloyd iterations.** With the default anchor 0.25 the generator moves toward its cell's centroid, away from the shape. This is the cause of most displaced cells.
4. **Start point.** It matters for single regions (Michigan 22 % against 45 %), little overall. A pole of inaccessibility was not better (states 7 badly formed at anchor 0.25 but 6 against 2 at anchor 1; world 67 against 57).
5. **Weights are not the cause.** Plain Voronoi cells of the morphed centroids, without offsets, cover less (states median 0.57 against 0.74) and miss the areas.

## Options

**A. Anchor 1.0 with premorph.** The generators stay at the morphed centroids; only the offsets are fitted.

**B. Several points per region, one offset per region.** Points are k-means centers of samples of the morphed shape. k is the smallest number for which the pieces are compact (tau = second moment relative to a disk; smaller tau gives more points; at most 12). The cell is the union of the power cells of its points. All points of a region share one offset, which the existing power-diagram kernel and Newton solve fit, so areas stay exact and borders straight segments. The points are fixed.

| Input | variant | points | median c | c < 0.4 | s < 0.5 | input neighbors still touching |
|---|---|---|---|---|---|---|
| States | current (0.25) | 49 | 0.63 | 9 | 1 | 0.78 |
| | A, anchor 1 | 49 | 0.74 | 2 | 1 | 0.83 |
| | B, tau 2.0 | 63 | 0.77 | 3 | 1 | 0.85 |
| | B, tau 1.3 | 173 | 0.84 | 1 | 1 | 0.97 |
| | B, tau 1.1 | 473 | 0.92 | 0 | 0 | 0.99 |
| Michigan two rows | current | 50 | 0.62 | 9 | 2 | 0.77 |
| | A | 50 | 0.74 | 2 | 2 | 0.83 |
| | B, tau 1.3 | 183 | 0.84 | 1 | 2 | 0.97 |
| Asia rows | current | 73 | 0.71 | 17 | 12 | 0.78 |
| | A | 73 | 0.77 | 9 | 9 | 0.80 |
| | B, tau 1.3 | 299 | 0.93 | 1 | 0 | 0.96 |
| World | current | 176 | 0.52 | 71 | 72 | 0.69 |
| | A | 176 | 0.61 | 57 | 66 | 0.74 |
| | B, tau 1.3 | 923 | 0.80 | 28 | 39 | 0.91 |
| Districts | current | 432 | 0.55 | 81 | 141 | 0.60 |
| | A | 432 | 0.60 | 52 | 131 | 0.64 |
| | B, tau 1.3 | 3,179 | 0.84 | 0 | 10 | 0.96 |
| Counties | current | 3,108 | 0.38 | 1,631 | 1,304 | 0.54 |
| | A | 3,108 | 0.50 | 1,225 | 1,210 | 0.60 |
| | B, tau 1.3 | 20,551 | 0.75 | 493 | 630 | 0.86 |

Mean area error is at most about 0.1 % in all rows.

Michigan's upper peninsula as its own row: 45 % (current), 48 % (A), 38 % (tau 2.0), 47 % (tau 1.3), 74 % (tau 1.1).

Time of the Voronoi step (premorph not included) and peak memory of the whole process:

| Input | current | A | B, tau 1.3 |
|---|---|---|---|
| States | 1 s, 0.3 GB | 0.7 s, 0.3 GB | 1 s, 0.3 GB |
| World | 1.5 to 5 s, 0.3 GB | 4 to 6 s, 0.3 GB | 12 to 22 s, 0.3 GB |
| Districts | 5 s, 0.3 GB | 5 s, 0.3 GB | 20 s, 0.3 GB |
| Counties | 190 s, 1.8 GB | 134 s, 1.8 GB | 128 s, 0.5 GB |

B runs without the raster relaxation loop, hence the lower county memory. A still runs the loop, which has no effect at anchor 1 and could be skipped.

What B costs:

- **Cells are no longer convex.** Median area over convex hull area: states 0.98 (current), 0.74 (tau 1.3), 0.77 (flow cartogram). Districts 1.00 against 0.61.
- **Detached pieces.** 147 of 432 district cells have more than 5 % of their area outside their main parts (tau 1.3); denser points reduce this to 92, not to zero. States: 2.
- **It approaches the flow cartogram.** Borders between a large region with one point and small regions with many become round arcs.
- Prototype only: no elastic boundary, contiguity repair, sphere or history. The sphere method would need its own work.

**C. Several points only for thin regions** (d < 0.6). Little gain (states median 0.73, against 0.74 for A): the neighbors' single cells still take the thin region's ends.

**D. A morph that squeezes less.** No variant helped (cause 1).

**E. Document the limitation.** With premorph, a cell follows the position and area of its morphed region, not its outline. For thin or small multipart regions, the flow cartogram shows the shape; `premorph` with many small regions (counties) gives thin morphed shapes that no Voronoi cell follows.

## Decisions for the owner

1. **Anchor default with premorph:** keep 0.25 or change to 1.0. 1.0 covers more (states 0.74 against 0.63; badly formed 2 against 9) and keeps more neighbors (0.83 against 0.78). Cells are slightly less round (perimeter over that of a circle of equal area: 1.69 against 1.64 for states, 1.38 against 1.31 for districts). PR 118 chose 0.25 for roundness. Not tested at 1.0: elastic boundary, `group_by`, contiguity repair, sphere.
2. **Should cells follow shapes at all?** If yes, B is the principled way, after 3.0.0, with the detached pieces as the open problem. If no, close 499 with E.
3. Whether the county premorph that does not converge with default settings needs its own issue.

## Figures

figure: states.png — US states. The input, the premorphed target shapes and the variants.
figure: states_zoom.png — Zooms. Black: the morphed outline of the named states. Percentages: share covered, in the order West (Oregon, Idaho, Nevada), Northeast (Delaware, Vermont), South (Oklahoma, Arkansas, West Virginia).
figure: michigan.png — Michigan as two rows. Black: the upper peninsula.
figure: asia_zoom.png — Vietnam and Laos; Japan and North Korea.
figure: world_zoom.png — Chile and Argentina; Norway and Sweden.
figure: districts.png — The district with the most area in detached pieces under B. The morphed districts are filaments.
