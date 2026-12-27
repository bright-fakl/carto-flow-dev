---
title: "Compaction: memory and time on detailed coastlines"
description: compact_coverage splits only the mesh pieces that would cross and searches vertex-edge pairs in chunks; figures, numbers, and what changes in results.
kind: pr
pr: 523
url: https://github.com/bright-fakl/carto-flow/pull/523
topic: compaction
project: carto-flow
branch: fix/compaction-memory-520
base: main
date: 2026-12-27
related: compaction-memory-fine-detail
---
Fixes issue [520](https://github.com/bright-fakl/carto-flow/issues/520). All figures: red is the input outline; "before" is `main`.

## Cause

Where one piece of the resampled mesh crossed another, the spacing of the **whole arc** was halved, up to 12 times. Vertex-edge pairs grow steeply with that. The pair search also built all candidates at once.

## Fix

- Only the chords that cross are split, when the mesh is built and when arcs are divided again (one shared function).
- An arc with split chords is divided evenly again before the next of the five continuation steps. Without this, the split spots stayed crumpled and showed as notches in Norway and elsewhere. The arcs of small rings keep 24 vertices here.
- Pairs are searched vertex by vertex in chunks of 1024. The pair lists and results are identical to `main` on all 9 cases tried.
- A related defect, also on `main`: two closed outlines that touch in one point could swap arcs when divided again, and a region lost most of its area (75 % in the two-square test; 83 % on Canada during this work).

## Time and memory

One run each, other runs in parallel, so times are rough (within about 20 %).

| Input | vertices | pairs | time | peak memory |
|---|---|---|---|---|
| Canada (10 m) | 9798 to 603 | 5.0 million to 16 thousand | 225 s to 4 s | 1551 to 466 MB |
| Canada, lakes removed | 20530 to 9995 | 13.3 to 4.6 million | 234 s to 131 s | 3628 to 959 MB |
| Norway | 4576 to 723 | 857 to 17 thousand | 18 s to 3 s | 606 to 381 MB |
| Finland, lakes removed | 2601 to 1125 | 1.0 million to 58 thousand | 38 s to 3 s | 652 to 405 MB |
| Chile | 3441 to 503 | 535 to 9 thousand | 32 s to 3 s | 522 to 385 MB |
| United Kingdom | 1222 to 335 | 101 to 5 thousand | 5 s to 1 s | 389 to 368 MB |
| 121 holes of 2 km | unchanged | unchanged | 38 s to 26 s | 1687 to 936 MB |
| US states | 3836 to 3675 | 46 to 40 thousand | 6.5 to 5.2 s | 421 to 396 MB |
| US congressional districts | 26420 to 26371 | unchanged | 64 to 53 s | 537 to 561 MB |
| US counties | unchanged | unchanged | 907 to 809 s | 1046 to 1007 MB |

The chunked search alone lowers peak memory by up to 50 % (Canada 1551 to 975 MB, without lakes 3628 to 1833 MB, 121 holes 1687 to 936 MB).

## What changes in results

Difference between the outputs of a region, as a share of its area:

| Input | median | 95 % | max | regions above 1 % | neighbor pairs |
|---|---|---|---|---|---|
| US states (49) | 0.8 % | 4.9 % | 39 % (District of Columbia) | 20 | unchanged |
| US congressional districts (432) | 0.4 % | 3.5 % | 14 % | 93 | unchanged |
| US counties (3108) | 0.05 % | 0.16 % | 2.9 % | 13 | unchanged |
| World, bundled (projected and on the sphere) | identical | | | | |

Greece, Indonesia and the sliver cases are identical. Single detailed countries change visibly: Canada 34 % of its area, Norway 32 %, Chile 30 %, Canada without lakes 21 %, United Kingdom 16 %, Finland without lakes 10 %.

### US states

![US states](state.png)

### US congressional districts

![Congressional districts](congressional_district.png)

### US counties

![Counties](county.png)

## Which Canada result is right

Today Hudson Bay stays open; with the fix it is filled.

**Today's open bay is a run that stops early or stalls**, not a converged shape.

- On `main`, each descent ends after 70 to 160 steps because 95 % of the vertices moved less than 0.1 spacing over 30 steps. Steps are tiny there because vertices lie 1/32 of a spacing apart. In the first step the energy stops at 0.181; with that stop test off it goes on to 0.135.
- With the test off, `main` still does not converge: the step size collapses to its minimum (stall) and the last step hits 4,000 iterations. The bay stays open.

**Filled is the usual outcome, but not the only one.** Runs that do not stall:

| Code | input outline | normal run | run to 40,000 iterations |
|---|---|---|---|
| fix | full | filled | filled |
| fix | full, mesh 4 times finer | filled | not run |
| fix | simplified to 5 km | filled | not run |
| fix | simplified to 10 km | filled | filled (a notch remains) |
| fix | simplified to 20 km | open | filled |
| fix | simplified to 40 km | open | open |
| `main` | simplified to 10, 20, 40 km | filled | not run |

All simplifications are far below the 158 km mesh spacing. So Canada at `strength=0.3` has two shapes of similar energy, and small differences in the input or the stop can select one. The explanation page already describes this for high strength. The fix gives the filled one, which is what a converged run of the full outline gives.

**Safety rules.** No neighbor change or arm cut is involved: the coast moves there continuously. Every step passes the same crossing test as before, areas are held, and the output is valid.

![Hudson Bay, before and after](hudson.png)

![Canada](canada.png)

![Canada without lakes](canada_lakes.png)

## Norway needs a look

The north end is pulled in further than today. A run of the new code to 40,000 iterations pulls it in further still, so "after" lies between today and the energy minimum. `main` on the outline simplified to 10 km keeps the north end, but it also stops on the movement test. Whether a map should reach that minimum is a matter of `coast_weight` and of the stop rule, not of the mesh.

![Norway against reference runs](norway_reference.png)

![Norway](norway.png)

![Finland without lakes](finland_lakes.png)

![Chile](chile.png)

## Small holes

Holes are not affected by this fix at the start: each ring still gets at least 24 vertices.

| Case | holes | pairs | run |
|---|---|---|---|
| 121 holes of 2 km in a 1,000 km square | 121 | 8.4 million | 26 s, 0.94 GB (chunked search) |
| Canada, lakes removed | | 4.6 million | 131 s, 0.96 GB |
| Virginia counties simplified one by one (2 km), dissolved | 136 | 0.52 million | 16 s, 0.46 GB |
| Texas, same | 200 | 1.1 million | 20 s, 0.53 GB |
| All US counties, same (not run) | 3,458 | about 370 million | would need tens of GB |

So lakes are now affordable, and slivers of one state are fine. Slivers of a whole country are not. What is left is to keep holes much smaller than the spacing out of the mesh and move them as rigid shapes, as small islands are.

## Still open

- **Stop rule.** The descent can end before it has converged on long outlines (Norway, Canada above), so results can depend on input detail below the mesh spacing.
- **Finland without lakes:** 0.6 % of the area is lost because the main island of Åland finds no free position within the search distance and stays on the mainland. The placement code is unchanged; the mainland now reaches further.
- **Uneven spacing in outputs.** Vertices slide during a descent, so some coasts show long straight pieces. `main` does this too.
- **Small holes,** see above.
