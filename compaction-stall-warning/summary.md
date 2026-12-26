---
title: "A stalled compaction is reported"
description: compact_coverage warns whenever its last descent stalled, also when a very short border holds it
kind: pr
pr: 491
url: https://github.com/bright-fakl/carto-flow/pull/491
topic: compaction
project: carto-flow
branch: fix/compaction-stall-warning
base: main
date: 2026-12-26
before: a run held by a very short border ends early without a warning
after: the run warns and names the rows; results are unchanged
inputs: three regions around a very short border; US states, world, counties, congressional districts; disks, squares, grids
---

## What still reproduces

| Part of issue 460 | On main |
|---|---|
| Very short border stalls the solver | No: with a border of 2.5e-5 the map changes by 6.9 % (was 1 %); no stalled descent for lengths 1e-6 to 0.3 |
| Stall on the bundled world | No: no stalled descent at strength 0.3 and 1 in the plane |
| Inexact copies of borders stop the US states short | No: change 1.196 for exact and for shifted borders |
| No warning for a stall | Yes |

## Cause

The warning required that not a single step was accepted and that boundaries close together held back the last one.
A descent held by the length barrier of a very short border accepts a step or two, and its steps are refused because
the energy rises.

## Fix

A descent is stalled if its step size collapses before 30 steps were accepted (the number the stop tests need) and a
feature refused the last step: boundaries too close to move past each other, an arc shorter than its minimum, or an arc
whose barrier alone accounts for the rise of the energy. A collapsed step size alone is no sign of a stall: on a disk
or a square, which are at their optimum, most descents end this way.

## Measures

Results are unchanged, so there are no before and after figures: the output polygons of main and of the branch are
identical.

| Input | Stalled descents | Warning | Run time main / branch |
|---|---|---|---|
| Short border, tie of almost touching features removed | 4 of 5 | yes, rows 0, 1, 2 | |
| US states, plane, strength 0.3 | 0 | no | 2.5 s / 2.3 s |
| US states, plane, strength 1 | 0 | no | 4.9 s / 4.7 s |
| World, sphere, strength 0.3 | 0 | no | 51 s / 46 s |
| World, plane, strength 0.3 | 0 | no | 41 s / 43 s |
| Congressional districts, strength 0.3 | 0 | no | 54 s / 57 s |
| Counties of 12 states, strength 0.3 and 1 | 0 | no | |
| US states after a flow cartogram, strength 0.5 and 1 | 0 | no | |
| Disks, squares, grids, triangles, thin rectangle (70 runs) | 0 | no | |
| US states by population, strength 0.5 | 29 of 60 (main: 28) | yes, as on main | 201 s / 199 s |

## Left open

US states with target areas by population, a change of up to 96 times the area, stall because boundaries touch. The
run reported this before. All areas are met within 0.04 %.
