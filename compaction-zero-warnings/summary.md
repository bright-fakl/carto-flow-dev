---
title: "Compaction: overflow warnings with zero targets, warning for flow results"
description: compact_coverage stops an area correction that diverges instead of running it into overflow, and the large-change warning names the flow cartogram when the areas come from its result; before/after figure and area errors.
kind: pr
pr: 551
url: https://github.com/bright-fakl/carto-flow/pull/551
topic: compaction
project: carto-flow
branch: fix/compaction-zero-warnings
base: main
date: 2027-01-02
related: compaction-zero-values
---
US states in EPSG:5070. Flow cartogram with default options, then `compact_coverage(cartogram)`. Each row shows
the input outlines, the flow cartogram, the result on `main` and the result with the pull request.

![Input, flow cartogram, main and fix](before_after.png)

## Cause

The area correction reuses the factorization of its start. Far from the start it can diverge, with an error that
grows quadratically, until it overflowed. Where it stopped short of overflow, its result was shortened to a
fraction of the mesh spacing and often taken as a step. It now stops when a correction moves a vertex further than
the mesh is wide, and the step is halved.

## Results

| zero targets | borders | largest area error, nonzero states: main / pull request |
|---|---|---|
| none | identical | 0.0002 % / 0.0002 % |
| 4 | differ | 0.0055 % / 0.0002 % |
| 5 | differ | 0.000001 % / 0.0002 % |
| 12 | differ | 0.000002 % / 0.000004 % |
| 12, reproduction of the issue (all 51 states) | differ | 0.30 % / 0.30 % |

Compacting the input without targets gives identical borders. All outputs are valid and no region is empty.

Not compared: explicit `target_areas` with zeros on unmorphed input, the sphere, and run times under equal load.
